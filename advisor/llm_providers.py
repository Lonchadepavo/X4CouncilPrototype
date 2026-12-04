#!/usr/bin/env python3
"""Provider-agnostic LLM transport for X4 Council Prototype.

Supports any model via pure stdlib HTTP/SSE or CLI subprocesses:
- openai_compat: Ollama, LM Studio, OpenAI, OpenRouter, Groq, DeepSeek, vLLM, llama.cpp
- gemini_api: Google Gemini REST API (API Key)
- anthropic: Anthropic Claude Messages API (API Key)
- antigravity_cli: Optional Antigravity CLI (agy) stream-json
- custom_cli: Any external CLI reading prompt on stdin -> stdout
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

PROVIDER_PRESETS: list[dict[str, Any]] = [
    {
        "id": "ollama",
        "label": "Ollama (Local, gratis, sin API key)",
        "provider": "openai_compat",
        "base_url": "http://127.0.0.1:11434/v1",
        "default_model": "llama3.1:8b",
        "api_key_env": "",
        "suggested_models": ["llama3.1:8b", "qwen2.5:14b", "qwen2.5:7b", "mistral-nemo", "gemma3:12b"],
    },
    {
        "id": "lmstudio",
        "label": "LM Studio (Local, servidor OpenAI)",
        "provider": "openai_compat",
        "base_url": "http://127.0.0.1:1234/v1",
        "default_model": "local-model",
        "api_key_env": "",
        "suggested_models": ["local-model"],
    },
    {
        "id": "openai",
        "label": "OpenAI (ChatGPT API)",
        "provider": "openai_compat",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4.1-mini",
        "api_key_env": "OPENAI_API_KEY",
        "suggested_models": ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini", "gpt-4o", "o4-mini"],
    },
    {
        "id": "openrouter",
        "label": "OpenRouter (Cualquier modelo)",
        "provider": "openai_compat",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "anthropic/claude-3.5-haiku",
        "api_key_env": "OPENROUTER_API_KEY",
        "suggested_models": [
            "anthropic/claude-3.5-haiku",
            "openai/gpt-4.1-mini",
            "google/gemini-2.5-flash",
            "meta-llama/llama-3.3-70b-instruct",
            "deepseek/deepseek-chat",
        ],
    },
    {
        "id": "deepseek",
        "label": "DeepSeek API",
        "provider": "openai_compat",
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat",
        "api_key_env": "DEEPSEEK_API_KEY",
        "suggested_models": ["deepseek-chat", "deepseek-reasoner"],
    },
    {
        "id": "groq",
        "label": "Groq API (Ultra rápido)",
        "provider": "openai_compat",
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
        "api_key_env": "GROQ_API_KEY",
        "suggested_models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
    },
    {
        "id": "gemini_api",
        "label": "Google Gemini API (API Key)",
        "provider": "gemini_api",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "default_model": "gemini-2.5-flash",
        "api_key_env": "GEMINI_API_KEY",
        "suggested_models": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
    },
    {
        "id": "anthropic",
        "label": "Anthropic Claude API",
        "provider": "anthropic",
        "base_url": "https://api.anthropic.com/v1",
        "default_model": "claude-3-5-haiku-latest",
        "api_key_env": "ANTHROPIC_API_KEY",
        "suggested_models": ["claude-3-5-haiku-latest", "claude-sonnet-4-0", "claude-3-7-sonnet-latest"],
    },
    {
        "id": "antigravity_cli",
        "label": "Antigravity CLI (agy, opcional con herramientas)",
        "provider": "antigravity_cli",
        "base_url": "",
        "default_model": "gemini-4-hydrogen-medium",
        "api_key_env": "",
        "suggested_models": [
            "gemini-4-hydrogen-medium",
            "gemini-4-hydrogen-low",
            "gemini-4-hydrogen-high",
            "gemini-4-neon-low",
            "gemini-4-neon-medium",
            "gemini-4-neon-high",
            "gemini-4-carbon-low",
            "gemini-4-carbon-medium",
            "gemini-4-carbon-high",
            "claude-sonnet-5-5-low",
            "claude-sonnet-5-5-medium",
            "claude-opus-5-5-medium",
        ],
    },
    {
        "id": "custom_cli",
        "label": "CLI personalizado (stdin -> stdout)",
        "provider": "custom_cli",
        "base_url": "",
        "default_model": "custom",
        "api_key_env": "",
        "suggested_models": ["custom"],
    },
]


def resolve_api_key(llm_cfg: dict[str, Any], provider: str | None = None) -> str:
    direct = str(llm_cfg.get("api_key") or "").strip()
    if direct:
        return direct
    env_name = str(llm_cfg.get("api_key_env") or "").strip()
    if env_name and os.environ.get(env_name):
        return str(os.environ.get(env_name) or "").strip()
    prov = (provider or llm_cfg.get("provider") or "").lower()
    fallback_envs = {
        "gemini_api": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "anthropic": ("ANTHROPIC_API_KEY",),
        "openai_compat": ("LLM_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY", "DEEPSEEK_API_KEY", "GROQ_API_KEY"),
    }.get(prov, ("LLM_API_KEY",))
    for k in fallback_envs:
        val = os.environ.get(k)
        if val:
            return val.strip()
    return ""


def get_suggested_models(llm_cfg: dict[str, Any] | None = None) -> list[dict[str, str]]:
    preset_id = str((llm_cfg or {}).get("preset") or "").strip().lower()
    provider = str((llm_cfg or {}).get("provider") or "openai_compat").strip().lower()
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for p in PROVIDER_PRESETS:
        if preset_id and p["id"] == preset_id:
            for m in p.get("suggested_models") or []:
                if m not in seen:
                    seen.add(m)
                    out.append({"id": m, "label": f"{m} ({p['id']})"})
    for p in PROVIDER_PRESETS:
        if p["provider"] == provider:
            for m in p.get("suggested_models") or []:
                if m not in seen:
                    seen.add(m)
                    out.append({"id": m, "label": f"{m} ({p['id']})"})
    return out


def _read_http_error(exc: urllib.error.HTTPError) -> str:
    try:
        raw = exc.read().decode("utf-8", errors="replace").strip()
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                err = obj.get("error")
                if isinstance(err, dict) and err.get("message"):
                    return f"HTTP {exc.code}: {err['message']}"
                if isinstance(err, str):
                    return f"HTTP {exc.code}: {err}"
                if obj.get("message"):
                    return f"HTTP {exc.code}: {obj['message']}"
        except Exception:
            pass
        return f"HTTP {exc.code}: {raw[:300]}"
    except Exception:
        return f"HTTP {exc.code}: {exc.reason}"


def list_remote_models(llm_cfg: dict[str, Any], agy_resolver: Callable[[], str] | None = None) -> dict[str, Any]:
    provider = str(llm_cfg.get("provider") or "openai_compat").strip().lower()
    preset = str(llm_cfg.get("preset") or "").strip().lower()
    timeout = min(15.0, float(llm_cfg.get("timeout_seconds") or 12))

    if provider == "antigravity_cli":
        cli = str(llm_cfg.get("cli_path") or "").strip() or (agy_resolver() if agy_resolver else "")
        found = bool(cli and (Path(cli).exists() or shutil.which(cli)))
        models = get_suggested_models(llm_cfg)
        return {
            "ok": found,
            "provider": provider,
            "models": models,
            "message": f"Antigravity CLI encontrado en {cli}" if found else f"No se encontró CLI agy en: {cli or 'PATH'}",
            "error": None if found else f"No se encontró CLI agy ({cli or 'PATH'}).",
        }

    if provider == "custom_cli":
        cmd_raw = str(llm_cfg.get("cli_path") or "").strip()
        exe = shlex.split(cmd_raw)[0] if cmd_raw else ""
        found = bool(exe and (Path(exe).exists() or shutil.which(exe)))
        return {
            "ok": found,
            "provider": provider,
            "models": get_suggested_models(llm_cfg),
            "message": f"CLI configurado: {cmd_raw}" if found else "Indica un comando/ruta CLI válido.",
            "error": None if found else "Comando CLI no encontrado.",
        }

    if provider == "openai_compat":
        base = str(llm_cfg.get("base_url") or "http://127.0.0.1:11434/v1").rstrip("/")
        url = f"{base}/models"
        headers = {"Accept": "application/json", "User-Agent": "X4-Council-Prototype/1.0"}
        api_key = resolve_api_key(llm_cfg, provider)
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            raw_list = data.get("data") or data.get("models") or []
            models: list[dict[str, str]] = []
            for item in raw_list:
                mid = str(item.get("id") or item.get("name") or "").strip() if isinstance(item, dict) else str(item).strip()
                if mid:
                    models.append({"id": mid, "label": mid})
            if not models:
                models = get_suggested_models(llm_cfg)
            return {
                "ok": True,
                "provider": provider,
                "preset": preset,
                "models": models,
                "message": f"Conexión OK ({len(models)} modelo(s) disponibles en {base}).",
            }
        except urllib.error.HTTPError as exc:
            msg = _read_http_error(exc)
            return {"ok": False, "provider": provider, "models": get_suggested_models(llm_cfg), "error": msg}
        except Exception as exc:
            return {
                "ok": False,
                "provider": provider,
                "models": get_suggested_models(llm_cfg),
                "error": f"No se pudo conectar con {url}: {exc}",
            }

    if provider == "gemini_api":
        api_key = resolve_api_key(llm_cfg, provider)
        if not api_key:
            return {"ok": False, "provider": provider, "models": get_suggested_models(llm_cfg), "error": "Falta API Key de Gemini (o variable GEMINI_API_KEY)."}
        base = str(llm_cfg.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        url = f"{base}/models?key={urllib.parse.quote(api_key)}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url), timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            models = []
            for item in data.get("models") or []:
                methods = item.get("supportedGenerationMethods") or []
                if methods and "generateContent" not in methods:
                    continue
                mid = str(item.get("name") or "").removeprefix("models/").strip()
                if mid:
                    models.append({"id": mid, "label": str(item.get("displayName") or mid)})
            if not models:
                models = get_suggested_models(llm_cfg)
            return {"ok": True, "provider": provider, "models": models[:40], "message": f"Gemini API OK ({len(models)} modelos)."}
        except urllib.error.HTTPError as exc:
            return {"ok": False, "provider": provider, "models": get_suggested_models(llm_cfg), "error": _read_http_error(exc)}
        except Exception as exc:
            return {"ok": False, "provider": provider, "models": get_suggested_models(llm_cfg), "error": str(exc)}

    if provider == "anthropic":
        api_key = resolve_api_key(llm_cfg, provider)
        if not api_key:
            return {"ok": False, "provider": provider, "models": get_suggested_models(llm_cfg), "error": "Falta API Key de Anthropic (o variable ANTHROPIC_API_KEY)."}
        return {"ok": True, "provider": provider, "models": get_suggested_models(llm_cfg), "message": "API Key de Anthropic detectada."}

    return {"ok": False, "provider": provider, "models": [], "error": f"Proveedor desconocido: {provider}"}


def _build_openai_messages(
    system_prompt: str,
    history_messages: list[dict[str, str]],
    user_prompt: str,
) -> list[dict[str, str]]:
    msgs: list[dict[str, str]] = []
    if system_prompt.strip():
        msgs.append({"role": "system", "content": system_prompt.strip()})
    for h in history_messages:
        r = str(h.get("role") or "user")
        c = str(h.get("content") or "").strip()
        if r in ("user", "assistant") and c:
            msgs.append({"role": r, "content": c})
    msgs.append({"role": "user", "content": user_prompt})
    return msgs


def _iter_sse_lines(resp, cancel_event: threading.Event):
    while not cancel_event.is_set():
        raw = resp.readline()
        if not raw:
            break
        yield raw.decode("utf-8", errors="replace").strip()


def stream_http_turn(
    provider: str,
    llm_cfg: dict[str, Any],
    model: str,
    system_prompt: str,
    history_messages: list[dict[str, str]],
    user_prompt: str,
    on_delta: Callable[[str], None],
    cancel_event: threading.Event,
) -> dict[str, Any]:
    """Executes one streaming chat completion over OpenAI-compatible, Gemini API, or Anthropic."""
    prov = provider.strip().lower()
    timeout = max(15.0, float(llm_cfg.get("timeout_seconds") or 120))
    temp = max(0.0, min(1.5, float(llm_cfg.get("temperature") if llm_cfg.get("temperature") is not None else 0.45)))
    api_key = resolve_api_key(llm_cfg, prov)

    text_parts: list[str] = []
    usage_out: dict[str, int] | None = None

    if prov == "openai_compat":
        base = str(llm_cfg.get("base_url") or "http://127.0.0.1:11434/v1").rstrip("/")
        url = f"{base}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream, application/json",
            "User-Agent": "X4-Council-Prototype/1.0",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        payload = {
            "model": model,
            "messages": _build_openai_messages(system_prompt, history_messages, user_prompt),
            "temperature": temp,
            "stream": True,
        }
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                ctype = str(resp.headers.get("Content-Type") or "").lower()
                if "event-stream" in ctype or "text/plain" in ctype:
                    for line in _iter_sse_lines(resp, cancel_event):
                        if not line or not line.startswith("data:"):
                            continue
                        data_str = line[5:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue
                        if isinstance(chunk.get("usage"), dict):
                            u = chunk["usage"]
                            usage_out = {
                                "input_tokens": int(u.get("prompt_tokens") or 0),
                                "output_tokens": int(u.get("completion_tokens") or 0),
                                "total_tokens": int(u.get("total_tokens") or 0),
                            }
                        choices = chunk.get("choices") or []
                        if choices:
                            delta_obj = choices[0].get("delta") or {}
                            tok = delta_obj.get("content") or ""
                            if tok:
                                text_parts.append(tok)
                                on_delta(tok)
                else:
                    body = json.loads(resp.read().decode("utf-8", errors="replace"))
                    choices = body.get("choices") or []
                    msg_txt = ((choices[0].get("message") or {}).get("content") or "") if choices else ""
                    if msg_txt:
                        text_parts.append(msg_txt)
                        on_delta(msg_txt)
                    if isinstance(body.get("usage"), dict):
                        u = body["usage"]
                        usage_out = {
                            "input_tokens": int(u.get("prompt_tokens") or 0),
                            "output_tokens": int(u.get("completion_tokens") or 0),
                            "total_tokens": int(u.get("total_tokens") or 0),
                        }
        except urllib.error.HTTPError as exc:
            raise RuntimeError(_read_http_error(exc)) from exc
        except Exception as exc:
            raise RuntimeError(f"Error conectando a {url}: {exc}") from exc

    elif prov == "anthropic":
        if not api_key:
            raise RuntimeError("Falta API Key para Anthropic Claude (configúrala en Ajustes o ANTHROPIC_API_KEY).")
        base = str(llm_cfg.get("base_url") or "https://api.anthropic.com/v1").rstrip("/")
        url = f"{base}/messages"
        anth_msgs = [
            {"role": ("assistant" if h.get("role") == "assistant" else "user"), "content": str(h.get("content") or "")}
            for h in history_messages
            if str(h.get("content") or "").strip()
        ]
        anth_msgs.append({"role": "user", "content": user_prompt})
        payload = {
            "model": model,
            "system": system_prompt.strip(),
            "messages": anth_msgs,
            "max_tokens": 1200,
            "temperature": temp,
            "stream": True,
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Accept": "text/event-stream",
        }
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        in_tok, out_tok = 0, 0
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                for line in _iter_sse_lines(resp, cancel_event):
                    if not line.startswith("data:"):
                        continue
                    try:
                        chunk = json.loads(line[5:].strip())
                    except json.JSONDecodeError:
                        continue
                    ctype = chunk.get("type")
                    if ctype == "content_block_delta":
                        delta_obj = chunk.get("delta") or {}
                        tok = delta_obj.get("text") or ""
                        if tok:
                            text_parts.append(tok)
                            on_delta(tok)
                    elif ctype == "message_start":
                        u = (chunk.get("message") or {}).get("usage") or {}
                        in_tok = int(u.get("input_tokens") or 0)
                    elif ctype == "message_delta":
                        u = chunk.get("usage") or {}
                        out_tok = int(u.get("output_tokens") or out_tok)
        except urllib.error.HTTPError as exc:
            raise RuntimeError(_read_http_error(exc)) from exc
        if in_tok or out_tok:
            usage_out = {"input_tokens": in_tok, "output_tokens": out_tok, "total_tokens": in_tok + out_tok}

    elif prov == "gemini_api":
        if not api_key:
            raise RuntimeError("Falta API Key para Google Gemini (configúrala en Ajustes o GEMINI_API_KEY).")
        base = str(llm_cfg.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        url = f"{base}/models/{urllib.parse.quote(model, safe='')}:streamGenerateContent?alt=sse&key={urllib.parse.quote(api_key)}"
        contents = []
        for h in history_messages:
            c = str(h.get("content") or "").strip()
            if c:
                role = "model" if h.get("role") == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": c}]})
        contents.append({"role": "user", "parts": [{"text": user_prompt}]})
        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": temp},
        }
        if system_prompt.strip():
            payload["systemInstruction"] = {"parts": [{"text": system_prompt.strip()}]}
        headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                for line in _iter_sse_lines(resp, cancel_event):
                    if not line.startswith("data:"):
                        continue
                    try:
                        chunk = json.loads(line[5:].strip())
                    except json.JSONDecodeError:
                        continue
                    for cand in chunk.get("candidates") or []:
                        for part in ((cand.get("content") or {}).get("parts") or []):
                            tok = part.get("text") or ""
                            if tok:
                                text_parts.append(tok)
                                on_delta(tok)
                    um = chunk.get("usageMetadata")
                    if isinstance(um, dict):
                        usage_out = {
                            "input_tokens": int(um.get("promptTokenCount") or 0),
                            "output_tokens": int(um.get("candidatesTokenCount") or 0),
                            "total_tokens": int(um.get("totalTokenCount") or 0),
                        }
        except urllib.error.HTTPError as exc:
            raise RuntimeError(_read_http_error(exc)) from exc

    else:
        raise RuntimeError(f"Proveedor LLM HTTP no soportado: {prov}")

    if cancel_event.is_set():
        raise InterruptedError("Cancelado por el usuario")

    return {
        "response": "".join(text_parts).strip(),
        "conversation_id": None,
        "tools": [],
        "duration_seconds": None,
        "usage": usage_out,
    }


def run_custom_cli_turn(
    llm_cfg: dict[str, Any],
    model: str,
    system_prompt: str,
    history_messages: list[dict[str, str]],
    user_prompt: str,
    on_delta: Callable[[str], None],
    cancel_event: threading.Event,
    cwd: Path,
) -> dict[str, Any]:
    """Runs an arbitrary CLI executable accepting the rendered prompt on stdin and writing reply to stdout."""
    cmd_tpl = str(llm_cfg.get("cli_path") or "").strip()
    if not cmd_tpl:
        raise RuntimeError("No hay comando CLI configurado en Ajustes -> Proveedor IA.")
    parts = [p.replace("{model}", model) for p in shlex.split(cmd_tpl)]
    hist_txt = "\n\n".join(
        f"[{h.get('role', 'user').upper()}]: {h.get('content', '')}" for h in history_messages[-6:]
    )
    combined = (
        (f"[SYSTEM]\n{system_prompt.strip()}\n\n" if system_prompt.strip() else "")
        + (f"[HISTORIAL]\n{hist_txt}\n\n" if hist_txt else "")
        + f"[MENSAJE ACTUAL]\n{user_prompt}"
    )
    proc = subprocess.Popen(
        parts,
        cwd=str(cwd),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    assert proc.stdin is not None and proc.stdout is not None
    proc.stdin.write(combined)
    proc.stdin.close()

    chunks: list[str] = []
    while not cancel_event.is_set():
        chunk = proc.stdout.read(64)
        if not chunk:
            break
        chunks.append(chunk)
        on_delta(chunk)

    if cancel_event.is_set():
        try:
            proc.terminate()
        except Exception:
            pass
        raise InterruptedError("Cancelado por el usuario")

    rc = proc.wait()
    if rc != 0:
        err = (proc.stderr.read() if proc.stderr else "") or f"Código {rc}"
        raise RuntimeError(f"CLI falló ({rc}): {err.strip()[:300]}")
    return {
        "response": "".join(chunks).strip(),
        "conversation_id": None,
        "tools": [],
        "duration_seconds": None,
        "usage": None,
    }
