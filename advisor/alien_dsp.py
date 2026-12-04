#!/usr/bin/env python3
"""Shared studio alien vocal DSP transformations (Split, Teladi, Paranid, Boron, Droid).

Used by both local Kokoro TTS worker and Edge Neural server synthesis so all
engines share identical formant shifting, multi-pitch triads, and modulation.
"""

from __future__ import annotations

import io

FORMANT_FACTOR_BY_FILTER = {
    "split_gravel": 1.24,      # -3.7 semitones chest + pitch (giant warrior larynx)
    "teladi_sibilant": 0.87,   # +2.4 semitones taut reptilian larynx
    "paranid_triad": 1.12,     # -2.0 semitones solemn priest base + harmonic triad
    "boron_aquatic": 0.90,     # +1.8 semitones liquid throat
    "droid_vocoder": 1.00,
}


def load_audio_dsp():
    import numpy as np  # type: ignore
    from scipy import signal  # type: ignore
    import soundfile as sf  # type: ignore

    return np, signal, sf


def _biquad_sos(signal, sr: int, btype: str, freq: float, order: int = 2):
    nyq = 0.5 * sr
    wn = max(0.01, min(0.98, freq / nyq))
    return signal.butter(order, wn, btype=btype, output="sos")


def _peaking_eq(np, signal, x, sr: int, freq: float, gain_db: float, q: float = 1.4):
    w0 = 2.0 * np.pi * freq / sr
    alpha = np.sin(w0) / (2.0 * q)
    a_amp = 10.0 ** (gain_db / 40.0)
    cos_w0 = np.cos(w0)
    b0 = 1.0 + alpha * a_amp
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * a_amp
    a0 = 1.0 + alpha / a_amp
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / a_amp
    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return signal.lfilter(b, a, x.astype(np.float64)).astype(np.float32)


def _voice_gate(np, signal, x, sr: int):
    sos = signal.butter(2, 24.0 / (0.5 * sr), btype="lowpass", output="sos")
    env = signal.sosfilt(sos, np.abs(x)).astype(np.float32)
    ref = float(np.percentile(env, 92)) * 0.25 + 1e-5
    return np.clip(env / ref, 0.0, 1.0).astype(np.float32)


def _pitch_shift_fast(np, x, sr: int, semitones: float):
    """Vectorized overlap-add pitch shift keeping tempo intact (~8 ms per clip)."""
    if abs(semitones) < 0.05 or x.size < 256:
        return x.copy()
    factor = 2.0 ** (semitones / 12.0)
    grain = max(256, int(0.038 * sr) & ~1)
    hop_out = grain // 2
    hop_in = max(32, int(round(hop_out / factor)))
    win = np.hanning(grain).astype(np.float32)
    n_frames = max(1, (x.size - grain) // hop_in + 1)
    stretched_len = (n_frames - 1) * hop_out + grain
    acc = np.zeros(stretched_len, dtype=np.float32)
    wsum = np.zeros(stretched_len, dtype=np.float32)
    idx_in = np.arange(n_frames)[:, None] * hop_in + np.arange(grain)[None, :]
    idx_in = np.clip(idx_in, 0, x.size - 1)
    frames = x[idx_in] * win[None, :]
    for i in range(n_frames):
        s = i * hop_out
        acc[s : s + grain] += frames[i]
        wsum[s : s + grain] += win
    stretched = acc / np.maximum(wsum, 1e-4)
    t_old = np.linspace(0.0, 1.0, stretched.size, dtype=np.float64)
    t_new = np.linspace(0.0, 1.0, x.size, dtype=np.float64)
    return np.interp(t_new, t_old, stretched).astype(np.float32)


def _resample_formants(np, x, factor: float):
    """Shifts pitch & vocal-tract formants cleanly (combined with synthesis speed comp)."""
    if abs(factor - 1.0) < 0.01 or x.size < 64:
        return x
    new_len = max(64, int(round(x.size * factor)))
    t_old = np.linspace(0.0, 1.0, x.size, dtype=np.float64)
    t_new = np.linspace(0.0, 1.0, new_len, dtype=np.float64)
    return np.interp(t_new, t_old, x).astype(np.float32)


def apply_alien_dsp(audio, sr: int, voice_filter: str):
    flt = (voice_filter or "none").strip().lower()
    if flt in ("", "none"):
        return audio

    np, signal, _ = load_audio_dsp()
    x = np.asarray(audio, dtype=np.float32).flatten()
    if x.size < 64:
        return x

    f_factor = FORMANT_FACTOR_BY_FILTER.get(flt, 1.0)
    if abs(f_factor - 1.0) >= 0.01:
        x = _resample_formants(np, x, f_factor)

    gate = _voice_gate(np, signal, x, sr)
    t = np.arange(x.size, dtype=np.float32) / float(sr)

    if flt == "split_gravel":
        y0 = _peaking_eq(np, signal, x, sr, 140.0, 6.0, q=0.9)
        y0 = _peaking_eq(np, signal, y0, sr, 420.0, 3.0, q=1.2)
        sub_rumble = _pitch_shift_fast(np, y0, sr, -8.0)
        sos_sub = _biquad_sos(signal, sr, "lowpass", 340.0, order=2)
        sub_rumble = signal.sosfilt(sos_sub, sub_rumble).astype(np.float32)
        growl_mod = 1.0 - 0.28 * gate * (0.5 - 0.5 * np.sin(2.0 * np.pi * 54.0 * t))
        grit = np.tanh(y0 * 2.1) / np.tanh(2.1)
        y = (0.58 * y0 + 0.36 * grit) * growl_mod + 0.38 * sub_rumble
    elif flt == "teladi_sibilant":
        sos_hp = _biquad_sos(signal, sr, "highpass", 230.0, order=2)
        y0 = signal.sosfilt(sos_hp, x).astype(np.float32)
        y0 = _peaking_eq(np, signal, y0, sr, 1450.0, 3.5, q=1.8)
        y0 = _peaking_eq(np, signal, y0, sr, 3300.0, 6.0, q=2.0)
        rattle = 1.0 - 0.38 * gate * (0.5 - 0.5 * np.sin(2.0 * np.pi * 46.0 * t))
        sos_s = _biquad_sos(signal, sr, "highpass", 2100.0, order=2)
        hiss = signal.sosfilt(sos_s, y0).astype(np.float32)
        d1 = max(1, int(0.006 * sr))
        d2 = max(1, int(0.0115 * sr))
        fork = np.zeros_like(y0)
        if y0.size > d1:
            fork[d1:] += 0.34 * hiss[:-d1]
        if y0.size > d2:
            fork[d2:] += 0.22 * hiss[:-d2]
        y = y0 * rattle + fork
    elif flt == "paranid_triad":
        y0 = _peaking_eq(np, signal, x, sr, 950.0, 4.5, q=1.5)
        y_low = _pitch_shift_fast(np, y0, sr, -6.5)
        y_high = _pitch_shift_fast(np, y0, sr, +4.5)
        triad = 0.54 * y0 + 0.36 * y_low + 0.26 * y_high
        ring = 1.0 + 0.22 * gate * np.sin(2.0 * np.pi * 108.0 * t)
        d1 = max(1, int(0.0092 * sr))
        d2 = max(1, int(0.0168 * sr))
        res = triad * ring
        chamber = res.copy()
        if chamber.size > d1:
            chamber[d1:] += 0.24 * res[:-d1]
        if chamber.size > d2:
            chamber[d2:] += 0.16 * res[:-d2]
        y = chamber
    elif flt == "boron_aquatic":
        y0 = _peaking_eq(np, signal, x, sr, 620.0, 4.5, q=2.0)
        y0 = _peaking_eq(np, signal, y0, sr, 1480.0, 4.0, q=2.0)
        idx = np.arange(y0.size, dtype=np.float64)
        swirl = idx - (0.004 * sr) - (0.0022 * sr) * np.sin(2.0 * np.pi * 3.8 * idx / sr)
        wet = np.interp(np.clip(swirl, 0, y0.size - 1), idx, y0).astype(np.float32)
        d1 = max(1, int(0.022 * sr))
        echo = np.zeros_like(y0)
        if y0.size > d1:
            echo[d1:] = 0.26 * y0[:-d1]
        y = 0.62 * y0 + 0.42 * wet + echo
    elif flt == "droid_vocoder":
        sos_bp = signal.butter(3, [380.0 / (0.5 * sr), min(0.95, 3100.0 / (0.5 * sr))], btype="bandpass", output="sos")
        y0 = signal.sosfilt(sos_bp, x).astype(np.float32)
        y0 = y0 * (1.0 + 0.30 * gate * np.sin(2.0 * np.pi * 145.0 * t))
        d = max(1, int(0.0072 * sr))
        comb = y0.copy()
        for k in range(1, 4):
            off = d * k
            if comb.size > off:
                comb[off:] += (0.45**k) * y0[:-off]
        y = np.tanh(comb * 1.45)
    else:
        return x

    peak = float(np.max(np.abs(y))) if y.size else 0.0
    if peak > 0.96:
        y = y * (0.94 / peak)
    return y.astype(np.float32)


def encode_wav_bytes(audio, sr: int, target_rms: float = 0.14) -> bytes:
    np, _, sf = load_audio_dsp()
    arr = np.asarray(audio, dtype=np.float32).flatten()
    if arr.size:
        rms = float(np.sqrt(np.mean(arr * arr)))
        if rms > 1e-4:
            arr = arr * min(2.4, target_rms / rms)
        peak = float(np.max(np.abs(arr)))
        if peak > 0.94:
            arr = arr * (0.94 / peak)
    buf = io.BytesIO()
    sf.write(buf, arr, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def apply_alien_dsp_to_mp3_bytes(mp3_bytes: bytes, voice_filter: str) -> bytes:
    np, _, sf = load_audio_dsp()
    samples, sr = sf.read(io.BytesIO(mp3_bytes), dtype="float32")
    if getattr(samples, "ndim", 1) > 1:
        samples = np.mean(samples, axis=1)
    processed = apply_alien_dsp(samples, int(sr), voice_filter)
    return encode_wav_bytes(processed, int(sr))
