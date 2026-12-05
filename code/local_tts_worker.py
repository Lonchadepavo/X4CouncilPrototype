#!/usr/bin/env python3
"""Isolated Kokoro-82M ONNX CPU TTS worker with low RAM & below-normal priority.

Runs in a dedicated subprocess using ~450 MB RAM and 0 MB VRAM so X4: Foundations
keeps 100% of GPU memory. Speaks JSON-line commands on stdin/stdout.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
from pathlib import Path
import sys
import time
import traceback
from typing import Any


KOKORO_DIR = Path(__file__).resolve().parent.parent / "data" / "kokoro"

LEGACY_XTTS_FALLBACK = {
    "Alma María": "blend:if_sara=0.70,bf_emma=0.30",
    "Claribel Dervla": "blend:if_sara=0.70,bf_emma=0.30",
    "Sofia Hellen": "bf_emma",
    "Brenda Stern": "blend:if_sara=0.65,af_nicole=0.35",
    "Ana Florence": "if_sara",
    "Tammy Grit": "bf_isabella",
    "Gracie Wise": "bf_isabella",
    "Damien Black": "blend:im_nicola=0.65,am_onyx=0.35",
    "Craig Gutsy": "im_nicola",
    "Kazuhiko Atallah": "blend:im_nicola=0.60,bm_george=0.40",
    "Ferran Simen": "bm_george",
    "Luis Moray": "im_nicola",
    "Marcos Rudaski": "bm_daniel",
    "Xavier Hayasaka": "bm_daniel",
    "Dionisio Schuyler": "bm_george",
    "Baldur Sanjin": "bm_george",
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    p.add_argument("--threads", type=int, default=6)
    p.add_argument("--model-dir", default=str(KOKORO_DIR))
    return p.parse_args()


def _apply_process_limits(threads: int) -> None:
    t = str(max(1, min(12, int(threads))))
    os.environ["OMP_NUM_THREADS"] = t
    os.environ["MKL_NUM_THREADS"] = t
    os.environ["NUMEXPR_NUM_THREADS"] = t
    os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")


def _short_path_win32(path_str: str) -> str:
    if sys.platform != "win32":
        return path_str
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(1024)
        n = ctypes.windll.kernel32.GetShortPathNameW(path_str, buf, 1024)
        return buf.value if n > 0 else path_str
    except Exception:
        return path_str


def _install_espeak_short_path_shim() -> None:
    """Fix phonemizer passing UTF-8 non-ASCII Windows paths (e.g. accented usernames) to espeak-ng.dll."""
    if sys.platform != "win32":
        return
    try:
        from phonemizer.backend.espeak.api import EspeakAPI  # type: ignore

        if getattr(EspeakAPI._data_path_argument, "_x4_short_patched", False):
            return
        orig_fn = EspeakAPI._data_path_argument

        @staticmethod
        def _ascii_safe_data_path(data_path, version, tempdir=None) -> bytes:
            return orig_fn(_short_path_win32(str(data_path)), version, tempdir)

        _ascii_safe_data_path._x4_short_patched = True  # type: ignore[attr-defined]
        EspeakAPI._data_path_argument = _ascii_safe_data_path  # type: ignore[method-assign]
    except Exception:
        pass


def _get_rss_mb() -> int:
    try:
        import psutil  # type: ignore

        return int(round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)))
    except Exception:
        return 0


def _setup_cuda_dll_paths() -> None:
    """Expose bundled NVIDIA CUDA/cuDNN wheels (and optional PyTorch lib) to onnxruntime-gpu."""
    if sys.platform != "win32":
        return
    try:
        site_pkg = Path(sys.prefix) / "Lib" / "site-packages"
        candidate_dirs: list[Path] = []
        nv_root = site_pkg / "nvidia"
        if nv_root.is_dir():
            for d in nv_root.rglob("*"):
                if d.is_dir() and d.name in ("bin", "x64", "lib"):
                    candidate_dirs.append(d)
        torch_lib = site_pkg / "torch" / "lib"
        if torch_lib.is_dir():
            candidate_dirs.append(torch_lib)
        cur_path = os.environ.get("PATH", "")
        for d in candidate_dirs:
            d_str = str(d)
            try:
                os.add_dll_directory(d_str)
            except Exception:
                pass
            if d_str not in cur_path:
                cur_path = d_str + os.pathsep + cur_path
        os.environ["PATH"] = cur_path
    except Exception:
        pass


def _query_gpu_used_mb() -> int:
    try:
        import subprocess

        flags = 0x08000000 if sys.platform == "win32" else 0
        cp = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=1.5,
            creationflags=flags,
            check=False,
        )
        if cp.returncode == 0 and cp.stdout.strip():
            return int(float(cp.stdout.strip().splitlines()[0]))
    except Exception:
        pass
    return 0


def _resolve_kokoro_files(model_dir: Path) -> tuple[Path, Path]:
    voices_path = model_dir / "voices-v1.0.bin"
    if not voices_path.is_file():
        raise FileNotFoundError(f"No se encuentra voices-v1.0.bin en {model_dir}")
    for fname in ("kokoro-v1.0.onnx", "kokoro-v1.0.int8.onnx", "kokoro-v1.0.fp16.onnx"):
        candidate = model_dir / fname
        if candidate.is_file():
            return candidate, voices_path
    raise FileNotFoundError(f"No se encuentra ningún modelo Kokoro .onnx en {model_dir}")


from alien_dsp import (
    FORMANT_FACTOR_BY_FILTER as _FORMANT_FACTOR_BY_FILTER,
    apply_alien_dsp as _apply_alien_dsp,
    encode_wav_bytes as _encode_wav_bytes,
    load_audio_dsp as _load_audio_dsp,
)


def main() -> None:
    args = parse_args()
    n_threads = max(1, min(12, int(args.threads or 6)))
    _apply_process_limits(n_threads)
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True, errors="replace")
    except Exception:
        pass

    _install_espeak_short_path_shim()
    if args.device in ("auto", "cuda"):
        _setup_cuda_dll_paths()

    import espeakng_loader  # type: ignore
    import onnxruntime as ort  # type: ignore
    from kokoro_onnx import Kokoro  # type: ignore
    from kokoro_onnx.config import EspeakConfig  # type: ignore

    ort.set_default_logger_severity(3)
    t0 = time.time()

    want_cuda = args.device in ("auto", "cuda") and "CUDAExecutionProvider" in ort.get_available_providers()
    if want_cuda and hasattr(ort, "preload_dlls"):
        try:
            ort.preload_dlls()
        except Exception:
            pass
    if want_cuda:
        cuda_opts = {
            "arena_extend_strategy": "kSameAsRequested",
            "cudnn_conv_algo_search": "HEURISTIC",
            "do_copy_in_default_stream": True,
        }
        providers: list[Any] = [("CUDAExecutionProvider", cuda_opts), "CPUExecutionProvider"]
    else:
        providers = ["CPUExecutionProvider"]
    vram_before = _query_gpu_used_mb() if want_cuda else 0

    model_path, voices_path = _resolve_kokoro_files(Path(args.model_dir or KOKORO_DIR))
    sess_opts = ort.SessionOptions()
    sess_opts.intra_op_num_threads = n_threads
    sess_opts.inter_op_num_threads = 1
    sess_opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    session = ort.InferenceSession(
        str(model_path),
        sess_options=sess_opts,
        providers=providers,
    )
    active_device = "cuda" if "CUDAExecutionProvider" in session.get_providers() else "cpu"
    espeak_cfg = EspeakConfig(
        lib_path=_short_path_win32(espeakng_loader.get_library_path()),
        data_path=_short_path_win32(espeakng_loader.get_data_path()),
    )
    kokoro = Kokoro.from_session(session, str(voices_path), espeak_config=espeak_cfg)
    _load_audio_dsp()

    # Warm up first tiny inference on CUDA during startup so sentence 1 plays instantaneously
    if active_device == "cuda":
        try:
            kokoro.create("Hola.", voice="ef_dora", speed=1.05, lang="es")
        except Exception:
            pass
    vram_est_mb = max(0, _query_gpu_used_mb() - vram_before) if active_device == "cuda" else 0
    if active_device == "cuda" and vram_est_mb == 0:
        vram_est_mb = 600

    speakers = sorted(list(kokoro.get_voices()))
    speaker_set = set(speakers)
    style_cache: dict[str, Any] = {}

    def _resolve_voice_style(speaker_spec: str):
        raw_spec = (speaker_spec or "").strip() or "ef_dora"
        spec = LEGACY_XTTS_FALLBACK.get(raw_spec, raw_spec)
        if spec in style_cache:
            return style_cache[spec]

        if spec.startswith("blend:"):
            parts_raw = spec[len("blend:") :].strip()
            acc = None
            total_w = 0.0
            for item in parts_raw.split(","):
                item = item.strip()
                if not item:
                    continue
                if "=" in item:
                    name_part, w_part = item.split("=", 1)
                    try:
                        weight = float(w_part.strip())
                    except ValueError:
                        weight = 0.5
                else:
                    name_part, weight = item, 0.5
                v_name = name_part.strip()
                if v_name in speaker_set and weight > 0:
                    vec = kokoro.get_voice_style(v_name)
                    acc = vec * weight if acc is None else (acc + vec * weight)
                    total_w += weight
            if acc is not None and total_w > 0:
                blended = acc / total_w
                style_cache[spec] = blended
                return blended

        chosen = spec if spec in speaker_set else ("ef_dora" if "ef_dora" in speaker_set else speakers[0])
        vec = kokoro.get_voice_style(chosen)
        style_cache[spec] = vec
        return vec

    ram_mb = _get_rss_mb()
    sys.stdout.write(
        json.dumps(
            {
                "event": "ready",
                "engine": "kokoro",
                "device": active_device,
                "fp16": False,
                "load_seconds": round(time.time() - t0, 2),
                "vram_allocated_mb": vram_est_mb,
                "ram_allocated_mb": ram_mb,
                "speakers": speakers,
            },
            ensure_ascii=False,
        )
        + "\n"
    )
    sys.stdout.flush()

    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        req: dict[str, Any] = {}
        try:
            req = json.loads(line)
            cmd = req.get("cmd")
            req_id = req.get("id")
            if cmd == "shutdown":
                sys.stdout.write(json.dumps({"id": req_id, "ok": True}) + "\n")
                sys.stdout.flush()
                break
            if cmd == "ping":
                sys.stdout.write(
                    json.dumps(
                        {"id": req_id, "ok": True, "vram_allocated_mb": vram_est_mb, "ram_allocated_mb": _get_rss_mb()}
                    )
                    + "\n"
                )
                sys.stdout.flush()
                continue
            if cmd == "speak":
                text = str(req.get("text") or "").strip()
                speaker = str(req.get("speaker") or "ef_dora")
                language = str(req.get("language") or "es")
                speed = max(0.65, min(1.55, float(req.get("speed") or 1.05)))
                voice_filter = str(req.get("voice_filter") or "none")
                t_syn = time.time()
                voice_style = _resolve_voice_style(speaker)
                # Compensate Kokoro synthesis speed so formant resampling preserves natural cadence
                formant_f = _FORMANT_FACTOR_BY_FILTER.get(voice_filter.strip().lower(), 1.0)
                gen_speed = max(0.70, min(1.50, speed * formant_f))
                samples, sr = kokoro.create(text, voice=voice_style, speed=gen_speed, lang=language)
                wav_arr = _apply_alien_dsp(samples, sr, voice_filter)
                wav_bytes = _encode_wav_bytes(wav_arr, sr)
                sys.stdout.write(
                    json.dumps(
                        {
                            "id": req_id,
                            "ok": True,
                            "audio_b64": base64.b64encode(wav_bytes).decode("ascii"),
                            "mime": "audio/wav",
                            "synth_seconds": round(time.time() - t_syn, 2),
                            "vram_allocated_mb": vram_est_mb,
                            "ram_allocated_mb": _get_rss_mb(),
                        }
                    )
                    + "\n"
                )
                sys.stdout.flush()
                continue
            sys.stdout.write(json.dumps({"id": req_id, "ok": False, "error": f"Comando desconocido: {cmd}"}) + "\n")
            sys.stdout.flush()
        except Exception as exc:
            sys.stdout.write(
                json.dumps(
                    {
                        "id": req.get("id"),
                        "ok": False,
                        "error": f"{exc}",
                        "trace": traceback.format_exc(limit=3),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            sys.stdout.flush()


if __name__ == "__main__":
    main()
