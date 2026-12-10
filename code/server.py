#!/usr/bin/env python3
"""Local desktop backend for X4 Council Prototype (Multi-Advisor Antigravity + X4 MCP)."""

from __future__ import annotations

import argparse
import asyncio
from collections import OrderedDict, deque
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import base64
import importlib.util
import json
import mimetypes
import os
from pathlib import Path
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request
import uuid

CODE_DIR = Path(__file__).resolve().parent
ADVISOR_DIR = CODE_DIR
WORKSPACE_DIR = CODE_DIR.parent
DATA_ROOT = WORKSPACE_DIR / "data"
EXTENSIONS_DIR = WORKSPACE_DIR / "extensions"
INSTALLER_DIR = WORKSPACE_DIR / "installer"
UI_DIR = CODE_DIR / "ui"
ASSETS_DIR = CODE_DIR / "assets"
DATA_DIR = DATA_ROOT / "state"
TEMPLATES_DIR = CODE_DIR / "templates"
COUNCIL_DIR = DATA_ROOT / "consejeros"
CUSTOM_ASSETS_DIR = COUNCIL_DIR / "assets"
REPORTS_DIR = DATA_ROOT / "informes"
ROSTER_PATH = COUNCIL_DIR / "roster.json"
CONFIG_PATH = DATA_ROOT / "config.json"
SESSIONS_PATH = DATA_DIR / "sessions.json"
VOICES_CACHE_PATH = DATA_DIR / "tts_voices_cache.json"
LOCAL_TTS_WORKER = CODE_DIR / "local_tts_worker.py"
UNSTICK_CALL_SCRIPT = CODE_DIR / "scripts" / "unstick_x4_call.py"
SNAPSHOT_PATH = DATA_DIR / "x4_snapshot.json"
COMPACT_CONTEXT_THRESHOLD = 90000

_VENV_SITE = INSTALLER_DIR / ".venv" / "Lib" / "site-packages"
if _VENV_SITE.is_dir() and str(_VENV_SITE) not in sys.path:
    sys.path.insert(0, str(_VENV_SITE))

from campaign_features import (  # noqa: E402
    AFFILIATIONS_BY_UNIVERSE,
    ARCHETYPE_TEMPLATES,
    PROFILE_LABELS,
    AlertRuleStore,
    BattleAlertTracker,
    CampaignMemoryStore,
    FleetPlansStore,
    LocalSttManager,
    assess_telemetry_completeness,
    build_alert_presets,
    compute_scale_profile,
    compute_snapshot_diff,
    is_logistics_ship,
    parse_council_stances,
)
from llm_providers import (  # noqa: E402
    PROVIDER_PRESETS,
    get_suggested_models,
    list_remote_models,
    run_custom_cli_turn,
    stream_http_turn,
)

try:
    import edge_tts  # type: ignore
except Exception:
    edge_tts = None

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

MAX_ACTIVE_ADVISORS = 4

ALLOWED_MODELS = get_suggested_models()
DEFAULT_LEAD_MODEL = "llama3.1:8b"
DEFAULT_SPECIALIST_MODEL = ""

DEFAULT_CONFIG: dict[str, Any] = {
    "agy_path": "",
    "mcp_script_path": "",
    "mcp_url": "http://127.0.0.1:8766/mcp",
    "mcp_http_port": 8766,
    "mcp_game_port": 8765,
    "auto_start_mcp": True,
    "keep_mcp_on_exit": False,
    "default_model": DEFAULT_LEAD_MODEL,
    "default_effort": "medium",
    "llm": {
        "provider": "openai_compat",
        "preset": "ollama",
        "base_url": "http://127.0.0.1:11434/v1",
        "api_key": "",
        "api_key_env": "",
        "cli_path": "",
        "timeout_seconds": 120,
        "temperature": 0.45,
    },
    "advisor_roleplay_prefix": True,
    "debate_rebuttals": True,
    "universe": "vanilla",
    "passive_alerts": True,
    "passive_alerts_voice": False,
    "passive_alerts_interrupt": True,
    "stt_auto_send": False,
    "org_identity": {
        "vanilla": {"org_name": "CORPORACIÓN KADEK", "council_name": "CÓNCLAVE DE PUERTA", "logo": ""},
        "swi": {"org_name": "CONSORCIO DEL BORDE", "council_name": "ALTO MANDO TÁCTICO", "logo": ""},
    },
    "tts": {
        "enabled": True,
        "auto_speak": True,
        "engine": "edge",
        "rate": 1.05,
        "pitch": 0.98,
        "volume": 1.0,
        "voice_name": "es-ES-XimenaNeural",
        "comms_fx": False,
        "squelch_fx": True,
        "local_device": "auto",
        "local_threads": 6,
        "idle_unload_seconds": 300,
        "min_free_ram_mb": 600,
        "min_free_vram_mb": 650,
        "vram_fallback": "cpu",
    },
}

DEFAULT_ROSTER: dict[str, Any] = {
    "max_active": MAX_ACTIVE_ADVISORS,
    "advisors": [
        {
            "id": "intel",
            "name": "Oficial de Inteligencia",
            "role": "Inteligencia Corporativa y Diplomacia",
            "short_tag": "INTEL",
            "color": "#38bdf8",
            "avatar": "/assets/advisor-avatar.jpg",
            "voice": "es-ES-XimenaNeural",
            "local_speaker": "blend:if_sara=0.70,bf_emma=0.30",
            "voice_filter": "none",
            "model": "",
            "personality_file": "data/consejeros/intel.md",
            "is_lead": True,
            "active": True,
        },
        {
            "id": "war",
            "name": "Comandante Táctico",
            "role": "Guerra, Escoltas y Defensa Sectorial",
            "short_tag": "GUERRA",
            "color": "#f59e0b",
            "avatar": "/assets/advisor-war.jpg",
            "voice": "es-ES-AlvaroNeural",
            "local_speaker": "blend:im_nicola=0.65,am_onyx=0.35",
            "voice_filter": "split_gravel",
            "model": "",
            "personality_file": "data/consejeros/guerra.md",
            "is_lead": False,
            "active": True,
        },
        {
            "id": "trade",
            "name": "Director Comercial",
            "role": "Comercio, Minería y Liquidez",
            "short_tag": "COMERCIO",
            "color": "#22c55e",
            "avatar": "/assets/advisor-trade.jpg",
            "voice": "es-ES-ElviraNeural",
            "local_speaker": "blend:if_sara=0.65,af_nicole=0.35",
            "voice_filter": "teladi_sibilant",
            "model": "",
            "personality_file": "data/consejeros/comercio.md",
            "is_lead": False,
            "active": True,
        },
        {
            "id": "rd",
            "name": "Ingeniero Jefe",
            "role": "Estaciones, Logística e I+D",
            "short_tag": "EXPANSIÓN",
            "color": "#a78bfa",
            "avatar": "/assets/advisor-rd.jpg",
            "voice": "es-ES-AlvaroNeural",
            "local_speaker": "blend:im_nicola=0.60,bm_george=0.40",
            "voice_filter": "paranid_triad",
            "model": "",
            "personality_file": "data/consejeros/expansion.md",
            "is_lead": False,
            "active": True,
        },
    ],
}

SWI_DEFAULT_ROSTER: dict[str, Any] = {
    "max_active": MAX_ACTIVE_ADVISORS,
    "advisors": [
        {
            "id": "swi_intel",
            "name": "Estratega de Sector",
            "role": "Inteligencia Naval y Diplomacia",
            "short_tag": "INTEL",
            "color": "#38bdf8",
            "avatar": "/assets/swi-intel.jpg",
            "voice": "es-ES-XimenaNeural",
            "local_speaker": "bf_isabella",
            "voice_filter": "none",
            "rate": 1.08,
            "pitch": 0.96,
            "model": "",
            "personality_file": "data/consejeros_swi/intel.md",
            "is_lead": True,
            "active": True,
        },
        {
            "id": "swi_war",
            "name": "Jefe de Escolta",
            "role": "Flotas, Cazas y Defensa",
            "short_tag": "GUERRA",
            "color": "#f59e0b",
            "avatar": "/assets/swi-war.jpg",
            "voice": "es-ES-AlvaroNeural",
            "local_speaker": "blend:im_nicola=0.65,am_onyx=0.35",
            "voice_filter": "split_gravel",
            "rate": 1.03,
            "pitch": 0.87,
            "model": "",
            "personality_file": "data/consejeros_swi/guerra.md",
            "is_lead": False,
            "active": True,
        },
        {
            "id": "swi_trade",
            "name": "Broker Galáctico",
            "role": "Comercio, Rutas y Liquidez",
            "short_tag": "COMERCIO",
            "color": "#22c55e",
            "avatar": "/assets/swi-trade.jpg",
            "voice": "es-ES-ElviraNeural",
            "local_speaker": "blend:if_sara=0.65,af_nicole=0.35",
            "voice_filter": "teladi_sibilant",
            "rate": 1.13,
            "pitch": 1.06,
            "model": "",
            "personality_file": "data/consejeros_swi/comercio.md",
            "is_lead": False,
            "active": True,
        },
        {
            "id": "swi_rd",
            "name": "Arquitecto Naval",
            "role": "Astilleros, Estaciones e I+D",
            "short_tag": "ASTILLERO",
            "color": "#ef4444",
            "avatar": "/assets/swi-rd.jpg",
            "voice": "es-ES-AlvaroNeural",
            "local_speaker": "blend:im_nicola=0.60,am_echo=0.40",
            "voice_filter": "droid_vocoder",
            "rate": 0.98,
            "pitch": 0.94,
            "model": "",
            "personality_file": "data/consejeros_swi/expansion.md",
            "is_lead": False,
            "active": True,
        },
    ],
}

UNIVERSE_PROFILES: dict[str, dict[str, Any]] = {
    "vanilla": {
        "id": "vanilla",
        "label": "X4: Foundations (Vanilla)",
        "council_rel_dir": "data/consejeros",
        "campaign_profile_rel": "data/consejeros/partida.md",
        "roster_path": ROSTER_PATH,
        "sessions_path": SESSIONS_PATH,
        "reports_dir": REPORTS_DIR,
        "default_title": "X4 Council Prototype",
        "default_roster": DEFAULT_ROSTER,
    },
    "swi": {
        "id": "swi",
        "label": "Star Wars Interworlds (SWI)",
        "council_rel_dir": "data/consejeros_swi",
        "campaign_profile_rel": "data/consejeros_swi/partida.md",
        "roster_path": DATA_ROOT / "consejeros_swi" / "roster.json",
        "sessions_path": DATA_DIR / "sessions_swi.json",
        "reports_dir": DATA_ROOT / "informes_swi",
        "default_title": "X4 Council Prototype // SWI",
        "default_roster": SWI_DEFAULT_ROSTER,
    },
}


def get_profile_spec(universe: str | None) -> dict[str, Any]:
    key = str(universe or "vanilla").strip().lower()
    return UNIVERSE_PROFILES.get(key, UNIVERSE_PROFILES["vanilla"])

FALLBACK_NEURAL_VOICES = [
    {"id": "es-ES-XimenaNeural", "name": "Ximena Neural (España)", "locale": "es-ES", "gender": "Female"},
    {"id": "es-ES-ElviraNeural", "name": "Elvira Neural (España)", "locale": "es-ES", "gender": "Female"},
    {"id": "es-ES-AlvaroNeural", "name": "Álvaro Neural (España)", "locale": "es-ES", "gender": "Male"},
    {"id": "es-MX-JorgeNeural", "name": "Jorge Neural (México)", "locale": "es-MX", "gender": "Male"},
    {"id": "es-MX-DaliaNeural", "name": "Dalia Neural (México)", "locale": "es-MX", "gender": "Female"},
    {"id": "es-AR-ElenaNeural", "name": "Elena Neural (Argentina)", "locale": "es-AR", "gender": "Female"},
    {"id": "es-AR-TomasNeural", "name": "Tomás Neural (Argentina)", "locale": "es-AR", "gender": "Male"},
    {"id": "es-CO-SalomeNeural", "name": "Salomé Neural (Colombia)", "locale": "es-CO", "gender": "Female"},
    {"id": "en-GB-SoniaNeural", "name": "Sonia Neural (UK)", "locale": "en-GB", "gender": "Female"},
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_model(model_id: str | None, fallback: str = "") -> str:
    s = str(model_id or "").strip()
    if s.lower() in ("default", "inherit", "heredar"):
        return ""
    return s if s else fallback


def load_config() -> dict[str, Any]:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for k, v in loaded.items():
                    if k == "tts" and isinstance(v, dict):
                        cfg["tts"].update(v)
                    elif k == "llm" and isinstance(v, dict):
                        cfg["llm"].update(v)
                    elif k == "org_identity" and isinstance(v, dict):
                        for uk in ("vanilla", "swi"):
                            if isinstance(v.get(uk), dict):
                                cfg["org_identity"].setdefault(uk, {}).update(v[uk])
                    else:
                        cfg[k] = v
        except Exception:
            pass
    # Keep legacy agy_path usable if user configured it without explicit llm.cli_path
    if cfg.get("agy_path") and not (cfg.get("llm") or {}).get("cli_path"):
        cfg["llm"]["cli_path"] = str(cfg["agy_path"])
    cfg["default_model"] = normalize_model(cfg.get("default_model"), DEFAULT_LEAD_MODEL) or DEFAULT_LEAD_MODEL
    cfg["default_effort"] = "medium"
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    CONFIG_PATH.write_text(
        json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def kill_process_tree(pid: int | None) -> None:
    if not pid:
        return
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
            check=False,
        )


def resolve_agy_path(cfg: dict[str, Any]) -> str:
    cli_path = str((cfg.get("llm") or {}).get("cli_path") or "").strip()
    if cli_path and (Path(cli_path).exists() or shutil.which(cli_path)):
        return cli_path
    configured = cfg.get("agy_path", "")
    if configured and Path(configured).exists():
        return configured
    found = shutil.which("agy") or shutil.which("agy.exe")
    if found:
        return found
    return str(Path.home() / ".gemini" / "bin" / "agy.exe")


def resolve_mcp_script(cfg: dict[str, Any]) -> Path | None:
    candidates = [
        cfg.get("mcp_script_path", ""),
        str(EXTENSIONS_DIR / "x4-mcp" / "scripts" / "run-server.ps1"),
        str(WORKSPACE_DIR / "x4-mcp" / "scripts" / "run-server.ps1"),
        str(WORKSPACE_DIR / "scripts" / "run-server.ps1"),
        str(WORKSPACE_DIR.parent / "x4-mcp" / "scripts" / "run-server.ps1"),
        str(WORKSPACE_DIR.parent / "x4-mcp" / "x4-mcp" / "scripts" / "run-server.ps1"),
        str(Path.home() / "Desktop" / "x4-mcp" / "scripts" / "run-server.ps1"),
        str(Path.home() / "Desktop" / "x4-mcp" / "x4-mcp" / "scripts" / "run-server.ps1"),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return Path(c)
    return None


def slugify(text: str, max_len: int = 48) -> str:
    repl = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")
    normalized = text.translate(repl).lower()
    clean = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")[:max_len].strip("-")
    return clean or f"informe-{uuid.uuid4().hex[:6]}"


CATEGORY_KEYWORDS = {
    "guerra-y-defensa": (
        "guerra", "combate", "xenon", "khaak", "kha'ak", "pirata", "amenaza",
        "escolta", "defensa", "armamento", "torreta", "escudo", "destructor",
        "corbeta", "fragata", "caza", "ataque", "patrulla", "riesgo militar", "seguridad",
    ),
    "comercio-y-logistica": (
        "comercio", "comercial", "ruta", "rutas", "carguero", "cargueros", "transporte",
        "minero", "mineria", "minería", "precio", "precios", "margen", "credito", "crédito",
        "caja", "liquidez", "beneficio", "astillero", "muelle", "mercancia", "mercancía",
        "compra", "venta", "bodega", "logistica", "logística", "flete",
    ),
    "estaciones-e-id": (
        "estacion", "estación", "estaciones", "complejo", "modulo", "módulo", "plano",
        "planos", "fabrica", "fábrica", "produccion", "producción", "investigacion",
        "investigación", "cuartel general", "habitat", "hábitat", "almacen", "almacén",
        "almacenamiento", "solar", "terraformacion", "terraformación", "administrador",
    ),
    "inteligencia-y-estrategia": (
        "inteligencia", "faccion", "facción", "facciones", "diplomacia", "reputacion",
        "reputación", "licencia", "licencias", "mision", "misión", "misiones", "contrato",
        "contratos", "estrategia", "politica", "política", "satelite", "satélite", "cobertura",
    ),
}

class ReportArchive:
    """Categorizes and persists written Markdown reports under informes/."""

    def __init__(self, root_dir: Path):
        self.root_dir = root_dir

    def set_root(self, root_dir: Path) -> None:
        self.root_dir = root_dir

    @staticmethod
    def classify(prompt_text: str, entries: list[dict[str, Any]]) -> str:
        low = prompt_text.lower()
        scores: dict[str, int] = {}
        for cat, words in CATEGORY_KEYWORDS.items():
            scores[cat] = sum(1 for w in words if w in low)

        best_cat = max(scores, key=lambda k: scores[k])
        best_score = scores[best_cat]
        second_score = sorted(scores.values(), reverse=True)[1]

        speakers = [e["advisor"] for e in entries if e.get("advisor")]
        unique_ids = list(dict.fromkeys(a["id"] for a in speakers))

        if len(unique_ids) == 1:
            if best_score >= 2 and best_score > second_score:
                return best_cat
            tag_u = str(speakers[0].get("short_tag") or "").upper()
            role_l = str(speakers[0].get("role") or "").lower()
            if "GUERRA" in tag_u or "CORSARI" in tag_u or "MILITAR" in tag_u or "guerra" in role_l or "defensa" in role_l:
                return "guerra-y-defensa"
            if "COMERCIO" in tag_u or "SINDICATO" in tag_u or "comercio" in role_l or "arbitraje" in role_l:
                return "comercio-y-logistica"
            if "EXPANSI" in tag_u or "ASTILLERO" in tag_u or "I+D" in tag_u or "CIENCIA" in tag_u or "estacion" in role_l or "arquitect" in role_l:
                return "estaciones-e-id"
            if "INTEL" in tag_u or "inteligencia" in role_l or speakers[0].get("is_lead"):
                return "inteligencia-y-estrategia"
            return slugify(speakers[0].get("short_tag") or speakers[0].get("role") or "general", 24)

        if best_score >= 2 and best_score >= second_score + 1:
            return best_cat
        return "consejo-general"

    def save_report(
        self,
        session: dict[str, Any],
        prompt_text: str,
        entries: list[dict[str, Any]],
        mode: str,
        elapsed_seconds: float,
        total_tokens: int,
    ) -> dict[str, Any] | None:
        if not entries:
            return None

        now_local = datetime.now()
        date_human = now_local.strftime("%Y-%m-%d %H:%M:%S")
        stamp = now_local.strftime("%Y-%m-%d_%H-%M-%S")
        category = self.classify(prompt_text, entries)

        title_raw = prompt_text.strip().splitlines()[0]
        title_short = title_raw[:80] + ("…" if len(title_raw) > 80 else "")
        slug = slugify(title_raw, max_len=46)

        cat_dir = self.root_dir / category
        cat_dir.mkdir(parents=True, exist_ok=True)
        file_path = cat_dir / f"{stamp}_{slug}.md"

        speakers_lines = []
        seen_names = set()
        for e in entries:
            adv = e.get("advisor") or {}
            label = f"{adv.get('name', 'Consejero')} ({adv.get('role', '')})".strip()
            if label not in seen_names:
                seen_names.add(label)
                speakers_lines.append(f"  - {label}")

        md_parts = [
            "---",
            f"fecha: {date_human}",
            f"categoria: {category}",
            f"modo: {mode}",
            f"sesion: {session.get('title', 'Sin título')}",
            f"sesion_id: {session.get('id', '')}",
            "consejeros:",
            *speakers_lines,
            f"duracion_segundos: {round(elapsed_seconds, 1)}",
            f"tokens_totales: {total_tokens}",
            "---",
            "",
            f"# Informe: {title_short}",
            "",
            f"- **Fecha:** {date_human}",
            f"- **Categoría:** `{category}`",
            f"- **Modo:** {mode}",
            f"- **Consulta del Director:** {prompt_text.strip()}",
            "",
            "---",
            "",
        ]

        for e in entries:
            adv = e.get("advisor") or {}
            name = adv.get("name", "Consejero")
            role = adv.get("role", "")
            header = f"## {name}" + (f" — {role}" if role else "")
            if e.get("is_rebuttal"):
                header += " *(Réplica)*"
            md_parts.append(header)
            if e.get("interrupts"):
                md_parts.append(f"\n> **Interrumpe a:** {e['interrupts']}")
            md_parts.append("")
            md_parts.append(e["body"].strip())
            md_parts.append("")
            md_parts.append("---")
            md_parts.append("")

        file_path.write_text("\n".join(md_parts).rstrip() + "\n", encoding="utf-8")
        sub_path = file_path.relative_to(self.root_dir).as_posix()
        rel_path = f"{self.root_dir.name}/{sub_path}"
        return {
            "filename": file_path.name,
            "category": category,
            "sub_path": sub_path,
            "rel_path": rel_path,
            "abs_path": str(file_path),
            "date": date_human,
            "title": title_short,
        }

    def list_reports(self) -> list[dict[str, Any]]:
        if not self.root_dir.exists():
            return []
        items: list[dict[str, Any]] = []
        for p in self.root_dir.rglob("*.md"):
            if not p.is_file():
                continue
            rel_from_reports = p.relative_to(self.root_dir)
            category = rel_from_reports.parts[0] if len(rel_from_reports.parts) > 1 else "general"
            stat = p.stat()
            title = p.stem
            date_str = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            try:
                head = p.read_text(encoding="utf-8", errors="replace")[:800]
                for line in head.splitlines():
                    if line.startswith("# Informe:"):
                        title = line[len("# Informe:"):].strip()
                    elif line.startswith("fecha:"):
                        date_str = line[len("fecha:"):].strip()
            except Exception:
                pass
            sub_posix = rel_from_reports.as_posix()
            items.append(
                {
                    "rel_path": f"{self.root_dir.name}/{sub_posix}",
                    "sub_path": sub_posix,
                    "category": category,
                    "filename": p.name,
                    "title": title,
                    "date": date_str,
                    "size_bytes": stat.st_size,
                    "mtime": stat.st_mtime,
                }
            )
        items.sort(key=lambda x: x["mtime"], reverse=True)
        return items

    def read_report(self, sub_path: str) -> str:
        target = (self.root_dir / sub_path.lstrip("/")).resolve()
        if not str(target).startswith(str(self.root_dir.resolve())) or not target.is_file():
            raise FileNotFoundError("Informe no encontrado.")
        return target.read_text(encoding="utf-8", errors="replace")

    def delete_report(self, sub_path: str) -> None:
        root_res = self.root_dir.resolve()
        target = (self.root_dir / sub_path.lstrip("/")).resolve()
        try:
            rel = target.relative_to(root_res)
        except ValueError as exc:
            raise FileNotFoundError("Ruta de informe inválida.") from exc
        if not target.is_file() or target.suffix.lower() != ".md":
            raise FileNotFoundError("Informe no encontrado.")
        target.unlink()
        parent = target.parent
        while parent != root_res and parent.exists():
            try:
                if any(parent.iterdir()):
                    break
                parent.rmdir()
                parent = parent.parent
            except OSError:
                break


class RosterManager:
    """Manages council advisors (max 4 active) and their Markdown personality files."""

    def __init__(
        self,
        path: Path,
        council_rel_dir: str = "consejeros",
        default_roster: dict[str, Any] | None = None,
    ):
        self.path = path
        self.council_rel_dir = council_rel_dir.strip("/")
        self.default_roster = default_roster or DEFAULT_ROSTER
        self._lock = threading.RLock()
        self.data: dict[str, Any] = json.loads(json.dumps(self.default_roster))
        self._load()

    def set_source(
        self,
        path: Path,
        council_rel_dir: str,
        default_roster: dict[str, Any],
    ) -> None:
        with self._lock:
            self.path = path
            self.council_rel_dir = council_rel_dir.strip("/")
            self.default_roster = default_roster
            self.data = json.loads(json.dumps(default_roster))
            self._load()

    def _ensure_seeded(self) -> None:
        """Seeds local data/consejeros/ files from code/templates/ on first launch without touching existing user files."""
        if self.path.exists():
            return
        tpl_sub = self.council_rel_dir.removeprefix("data/").strip("/")
        tpl_dir = TEMPLATES_DIR / tpl_sub
        if not tpl_dir.is_dir():
            return
        target_dir = self.path.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        for src_file in tpl_dir.iterdir():
            if not src_file.is_file():
                continue
            dst_file = target_dir / src_file.name
            if not dst_file.exists():
                try:
                    dst_file.write_text(src_file.read_text(encoding="utf-8"), encoding="utf-8")
                except Exception:
                    pass

    def _load(self) -> None:
        self._ensure_seeded()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("advisors"), list):
                    self.data = loaded
            except Exception:
                pass
        self.data["max_active"] = MAX_ACTIVE_ADVISORS
        for adv in self.data["advisors"]:
            adv["model"] = normalize_model(adv.get("model"), "")
            adv.setdefault("rate", 1.05)
            adv.setdefault("pitch", 0.98)
            adv.setdefault("voice_filter", "none")
            adv.setdefault("local_speaker", "blend:if_sara=0.70,bf_emma=0.30")
        # Ensure at most MAX_ACTIVE_ADVISORS active
        active_count = 0
        for adv in self.data["advisors"]:
            if adv.get("active"):
                if active_count < MAX_ACTIVE_ADVISORS:
                    active_count += 1
                else:
                    adv["active"] = False
        self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def get_roster(self) -> dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self.data))

    def get_active(self) -> list[dict[str, Any]]:
        with self._lock:
            actives = [json.loads(json.dumps(a)) for a in self.data["advisors"] if a.get("active")]
            actives.sort(key=lambda a: (0 if a.get("is_lead") else 1))
            return actives[:MAX_ACTIVE_ADVISORS]

    def get_advisor(self, advisor_id: str) -> dict[str, Any] | None:
        with self._lock:
            for a in self.data["advisors"]:
                if a["id"] == advisor_id:
                    return json.loads(json.dumps(a))
            return None

    def get_lead_id(self) -> str | None:
        with self._lock:
            advisors = list(self.data.get("advisors") or [])
            if not advisors:
                return None
            lead = next((a for a in advisors if a.get("active") and a.get("is_lead")), None)
            if not lead:
                lead = next((a for a in advisors if a.get("active")), None)
            if not lead:
                lead = next((a for a in advisors if a.get("is_lead")), advisors[0])
            return str(lead.get("id") or "") or None

    def get_seat_ids(self) -> dict[str, str]:
        """Maps functional alert domains (lead/intel/war/trade/rd) to current roster IDs dynamically."""
        seats: dict[str, str] = {}
        with self._lock:
            advisors = list(self.data.get("advisors") or [])
        # Prefer active advisors first, then inactive roster members if a seat isn't active
        ordered = [a for a in advisors if a.get("active")] + [a for a in advisors if not a.get("active")]
        for adv in ordered:
            aid = str(adv.get("id") or "").strip()
            if not aid:
                continue
            if adv.get("is_lead"):
                seats.setdefault("lead", aid)
            tag = str(adv.get("short_tag") or "").upper()
            role = str(adv.get("role") or "").lower()
            if adv.get("is_lead") or "INTEL" in tag or "inteligencia" in role or "diplom" in role:
                seats.setdefault("intel", aid)
            elif "GUERRA" in tag or "CORSARI" in tag or "MILITAR" in tag or "guerra" in role or "defensa" in role or "escolta" in role or "flota" in role:
                if "war" not in seats:
                    seats["war"] = aid
                    style_l = str(adv.get("speech_style") or "").lower()
                    if "split" in style_l or "(split)" in role:
                        seats["war_split_speech"] = "1"
            elif "COMERCIO" in tag or "SINDICATO" in tag or "comercio" in role or "arbitraje" in role or "miner" in role or "liquidez" in role:
                seats.setdefault("trade", aid)
            elif "EXPANSI" in tag or "ASTILLERO" in tag or "I+D" in tag or "CIENCIA" in tag or "DROIDE" in tag or "estacion" in role or "arquitect" in role or "astillero" in role:
                seats.setdefault("rd", aid)
        if ordered and "lead" not in seats:
            first_id = str(ordered[0].get("id") or "").strip()
            if first_id:
                seats["lead"] = first_id
        return seats

    def _resolve_personality_path(self, rel_path: str) -> Path:
        raw = str(rel_path or "").strip()
        p = (WORKSPACE_DIR / raw).resolve()
        if not str(p).startswith(str(WORKSPACE_DIR.resolve())):
            raise ValueError("Ruta de personalidad fuera del workspace.")
        if not p.exists() and not raw.replace("\\", "/").startswith("data/"):
            alt = (DATA_ROOT / raw).resolve()
            if str(alt).startswith(str(DATA_ROOT.resolve())) and alt.exists():
                return alt
        return p

    def read_personality(self, advisor_id: str) -> str:
        adv = self.get_advisor(advisor_id)
        if not adv:
            raise KeyError("Consejero no encontrado.")
        p = self._resolve_personality_path(adv["personality_file"])
        if not p.exists():
            return ""
        return p.read_text(encoding="utf-8")

    def write_personality(self, advisor_id: str, content: str) -> None:
        adv = self.get_advisor(advisor_id)
        if not adv:
            raise KeyError("Consejero no encontrado.")
        p = self._resolve_personality_path(adv["personality_file"])
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content.rstrip() + "\n", encoding="utf-8")

    def toggle_active(self, advisor_id: str, active: bool) -> dict[str, Any]:
        with self._lock:
            target = next((a for a in self.data["advisors"] if a["id"] == advisor_id), None)
            if not target:
                raise KeyError("Consejero no encontrado.")
            if active:
                current_active = [a for a in self.data["advisors"] if a.get("active") and a["id"] != advisor_id]
                if len(current_active) >= MAX_ACTIVE_ADVISORS:
                    raise ValueError(f"Máximo {MAX_ACTIVE_ADVISORS} consejeros activos a la vez. Desactiva uno antes.")
            else:
                remaining = [a for a in self.data["advisors"] if a.get("active") and a["id"] != advisor_id]
                if not remaining:
                    raise ValueError("Debe quedar al menos 1 consejero activo en la mesa.")
            target["active"] = bool(active)
            self._save()
            return json.loads(json.dumps(self.data))

    @staticmethod
    def _save_custom_avatar(adv_id: str, avatar_data: str) -> str | None:
        import base64
        raw = str(avatar_data or "").strip()
        m = re.match(r"^data:image/(png|jpeg|jpg|webp|gif);base64,([A-Za-z0-9+/=\s]+)$", raw, flags=re.IGNORECASE)
        if not m:
            return None
        ext = m.group(1).lower()
        if ext == "jpeg":
            ext = "jpg"
        b64_clean = re.sub(r"\s+", "", m.group(2))
        blob = base64.b64decode(b64_clean, validate=True)
        if len(blob) > 2_500_000:
            raise ValueError("La imagen del avatar supera el límite de 2.5 MB.")
        CUSTOM_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        fname = f"adv_{slugify(adv_id, 28)}_{uuid.uuid4().hex[:6]}.{ext}"
        (CUSTOM_ASSETS_DIR / fname).write_bytes(blob)
        return f"/assets/{fname}"

    def _cleanup_unused_avatar(self, avatar_url: str) -> None:
        url = str(avatar_url or "").strip()
        if not url.startswith("/assets/adv_"):
            return
        fname = url[len("/assets/"):].lstrip("/")
        if not fname or ".." in Path(fname).parts:
            return
        still_used = any(str(a.get("avatar") or "").strip() == url for a in (self.data.get("advisors") or []))
        if not still_used:
            p = CUSTOM_ASSETS_DIR / fname
            if p.is_file():
                try:
                    p.unlink()
                except Exception:
                    pass

    def update_advisor(self, advisor_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        old_avatar = ""
        with self._lock:
            target = next((a for a in self.data["advisors"] if a["id"] == advisor_id), None)
            if not target:
                raise KeyError("Consejero no encontrado.")
            old_avatar = str(target.get("avatar") or "")
            for key in ("name", "role", "short_tag", "color", "avatar", "voice", "voice_filter", "local_speaker"):
                if key in fields and str(fields[key]).strip():
                    target[key] = str(fields[key]).strip()
            if "avatar_data" in fields and str(fields.get("avatar_data") or "").strip():
                saved_url = self._save_custom_avatar(advisor_id, str(fields["avatar_data"]))
                if saved_url:
                    target["avatar"] = saved_url
            if "speech_style" in fields:
                st_val = str(fields.get("speech_style") or "").strip()
                if st_val:
                    target["speech_style"] = st_val
                else:
                    target.pop("speech_style", None)
            for num_key in ("rate", "pitch"):
                if num_key in fields and fields[num_key] is not None:
                    target[num_key] = float(fields[num_key])
            if "model" in fields:
                target["model"] = normalize_model(fields["model"], "")
            if "is_lead" in fields and bool(fields["is_lead"]):
                for a in self.data["advisors"]:
                    a["is_lead"] = a["id"] == advisor_id
            new_avatar = str(target.get("avatar") or "")
            self._save()
            if old_avatar and old_avatar != new_avatar:
                self._cleanup_unused_avatar(old_avatar)
        if "personality_text" in fields:
            self.write_personality(advisor_id, str(fields["personality_text"]))
        return self.get_roster()

    def create_advisor(self, payload: dict[str, Any]) -> dict[str, Any]:
        name = str(payload.get("name", "")).strip()
        role = str(payload.get("role", "")).strip()
        if not name or not role:
            raise ValueError("Nombre y especialidad son obligatorios.")

        with self._lock:
            base_id = slugify(str(payload.get("id_hint") or name))
            adv_id = base_id
            existing_ids = {a["id"] for a in self.data["advisors"]}
            n = 2
            while adv_id in existing_ids:
                adv_id = f"{base_id}-{n}"
                n += 1

            short_tag = str(payload.get("short_tag") or role[:10]).strip().upper()[:14]
            color = str(payload.get("color") or "#38bdf8").strip()
            avatar = str(payload.get("avatar") or "/assets/advisor-avatar.jpg").strip()
            if str(payload.get("avatar_data") or "").strip():
                saved_url = self._save_custom_avatar(adv_id, str(payload["avatar_data"]))
                if saved_url:
                    avatar = saved_url
            voice = str(payload.get("voice") or "es-ES-ElviraNeural").strip()
            local_speaker = str(payload.get("local_speaker") or "blend:if_sara=0.70,bf_emma=0.30").strip()
            voice_filter = str(payload.get("voice_filter") or "none").strip()
            rate = float(payload.get("rate") or 1.05)
            pitch = float(payload.get("pitch") or 0.98)
            model = normalize_model(payload.get("model"), "")
            speech_style = str(payload.get("speech_style") or "").strip()
            want_lead = bool(payload.get("is_lead", False))
            rel_file = f"{self.council_rel_dir}/{adv_id}.md"

            active_count = sum(1 for a in self.data["advisors"] if a.get("active"))
            want_active = payload.get("active", active_count < MAX_ACTIVE_ADVISORS)
            if want_active and active_count >= MAX_ACTIVE_ADVISORS:
                want_active = False

            if want_lead:
                for a in self.data["advisors"]:
                    a["is_lead"] = False

            entry: dict[str, Any] = {
                "id": adv_id,
                "name": name,
                "role": role,
                "short_tag": short_tag,
                "color": color,
                "avatar": avatar,
                "voice": voice,
                "local_speaker": local_speaker,
                "voice_filter": voice_filter,
                "rate": rate,
                "pitch": pitch,
                "model": model,
                "personality_file": rel_file,
                "is_lead": want_lead,
                "active": bool(want_active),
            }
            if speech_style:
                entry["speech_style"] = speech_style
            self.data["advisors"].append(entry)
            self._save()

        personality_text = str(payload.get("personality_text") or payload.get("personality") or "").strip()
        if not personality_text:
            personality_text = (
                f"# Perfil de Personalidad del Consejero — {name}\n\n"
                f"## 1. Identidad y Cargo\n\n"
                f"- **Nombre completo:** {name}\n"
                f"- **Cargo:** {role}\n"
                f"- **Especialidad operativa:** {role} al servicio de la corporación del jugador.\n\n"
                f"## 2. Procedencia y Trasfondo en X4\n\n"
                f"- **Especie / Origen:** Configurable por el jugador.\n"
                f"- **Trayectoria:** Especialista independiente reclutado para el consejo ejecutivo.\n\n"
                f"## 3. Trato y Estilo de Debate\n\n"
                f"- Trato siempre corporativo (*Director*, *Señor*).\n"
                f"- Conciso, analítico y fiel a su especialidad.\n\n"
                f"## 4. Creencias y Sesgos hacia Facciones\n\n"
                f"- Edita este archivo en `{rel_file}` para ajustar sus creencias, prioridades y relaciones con facciones.\n"
            )
        self.write_personality(adv_id, personality_text)
        return {"advisor": entry, "roster": self.get_roster()}

    def export_advisor(self, advisor_id: str) -> dict[str, Any]:
        import base64
        adv = self.get_advisor(advisor_id)
        if not adv:
            raise KeyError("Consejero no encontrado.")
        personality_text = self.read_personality(advisor_id)
        pkg: dict[str, Any] = {
            "format": "x4-advisor-v1",
            "id_hint": adv.get("id", ""),
            "name": adv.get("name", ""),
            "role": adv.get("role", ""),
            "short_tag": adv.get("short_tag", ""),
            "color": adv.get("color", "#38bdf8"),
            "avatar": adv.get("avatar", "/assets/advisor-avatar.jpg"),
            "voice": adv.get("voice", "es-ES-ElviraNeural"),
            "local_speaker": adv.get("local_speaker", "blend:if_sara=0.70,bf_emma=0.30"),
            "voice_filter": adv.get("voice_filter", "none"),
            "rate": adv.get("rate", 1.05),
            "pitch": adv.get("pitch", 0.98),
            "model": adv.get("model", ""),
            "speech_style": adv.get("speech_style", ""),
            "is_lead": bool(adv.get("is_lead", False)),
            "personality_text": personality_text,
        }
        av = str(adv.get("avatar") or "")
        if av.startswith("/assets/adv_"):
            fname = av[len("/assets/"):].lstrip("/")
            p = CUSTOM_ASSETS_DIR / fname
            if fname and ".." not in Path(fname).parts and p.is_file():
                ext = p.suffix.lstrip(".").lower() or "png"
                if ext == "jpg":
                    ext = "jpeg"
                pkg["avatar_data"] = f"data:image/{ext};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"
        return pkg

    @staticmethod
    def _parse_markdown_advisor(raw_md: str, filename: str = "") -> dict[str, Any]:
        text = str(raw_md or "").strip()
        meta: dict[str, Any] = {}
        body = text
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                fm = parts[1]
                body = parts[2].strip()
                for line in fm.splitlines():
                    if ":" not in line:
                        continue
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip("\"'")
        name = str(meta.get("name") or meta.get("nombre") or "").strip()
        role = str(meta.get("role") or meta.get("especialidad") or meta.get("cargo") or "").strip()
        if not name:
            for line in body.splitlines():
                s = line.strip()
                if s.startswith("#"):
                    heading = re.sub(r"^#+\s*", "", s)
                    heading = re.sub(r"^Perfil(?:\s+de\s+Personalidad)?(?:\s+del\s+Consejero)?\s*[—:-]\s*", "", heading, flags=re.IGNORECASE).strip()
                    if "—" in heading:
                        p1, p2 = [x.strip() for x in heading.split("—", 1)]
                        name = p1
                        role = role or p2
                    elif ":" in heading and not role:
                        p1, p2 = [x.strip() for x in heading.split(":", 1)]
                        name = p1
                        role = p2
                    else:
                        name = heading
                    break
        if not name and filename:
            name = re.sub(r"[_-]+", " ", Path(filename).stem).strip().title()
        if not role:
            m_role = re.search(r"^\s*[-*]?\s*\*{0,2}(?:Cargo|Especialidad(?:\s+operativa)?|Rol)\*{0,2}\s*:\*{0,2}\s*(.+)$", body, flags=re.IGNORECASE | re.MULTILINE)
            if m_role:
                role = m_role.group(1).strip().strip("*")
        return {
            "name": name or "Consejero Importado",
            "role": role or "Especialista Corporativo",
            "short_tag": str(meta.get("short_tag") or meta.get("tag") or meta.get("etiqueta") or "").strip(),
            "color": str(meta.get("color") or "").strip(),
            "avatar": str(meta.get("avatar") or "").strip(),
            "voice": str(meta.get("voice") or meta.get("voz") or "").strip(),
            "local_speaker": str(meta.get("local_speaker") or "").strip(),
            "voice_filter": str(meta.get("voice_filter") or "").strip(),
            "speech_style": str(meta.get("speech_style") or meta.get("cadencia") or "").strip(),
            "model": str(meta.get("model") or meta.get("modelo") or "").strip(),
            "personality_text": body or text,
        }

    def import_advisor(self, payload: dict[str, Any]) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        if isinstance(payload.get("advisors"), list):
            items = [x for x in payload["advisors"] if isinstance(x, dict)]
        elif str(payload.get("raw_text") or "").strip():
            raw_txt = str(payload["raw_text"]).strip()
            try:
                parsed = json.loads(raw_txt)
                if isinstance(parsed, list):
                    items = [x for x in parsed if isinstance(x, dict)]
                elif isinstance(parsed, dict) and isinstance(parsed.get("advisors"), list):
                    items = [x for x in parsed["advisors"] if isinstance(x, dict)]
                elif isinstance(parsed, dict):
                    items = [parsed]
            except json.JSONDecodeError:
                md_item = self._parse_markdown_advisor(raw_txt, str(payload.get("filename") or ""))
                for override_k in ("name", "role", "short_tag", "color", "avatar", "avatar_data", "voice", "local_speaker", "voice_filter", "rate", "pitch", "model", "speech_style", "is_lead", "active"):
                    val = payload.get(override_k)
                    if val is not None and str(val).strip() != "":
                        md_item[override_k] = val
                items = [md_item]
        else:
            items = [payload]

        if not items:
            raise ValueError("No se encontraron datos válidos de consejero para importar.")

        imported: list[dict[str, Any]] = []
        for item in items:
            res = self.create_advisor(item)
            imported.append(res["advisor"])
        return {"imported": imported, "roster": self.get_roster()}

    def delete_advisor(self, advisor_id: str) -> dict[str, Any]:
        old_avatar = ""
        with self._lock:
            if len(self.data["advisors"]) <= 1:
                raise ValueError("Debe existir al menos 1 consejero en el sistema.")
            target = next((a for a in self.data["advisors"] if a["id"] == advisor_id), None)
            if not target:
                raise KeyError("Consejero no encontrado.")
            old_avatar = str(target.get("avatar") or "")
            self.data["advisors"] = [a for a in self.data["advisors"] if a["id"] != advisor_id]
            if not any(a.get("active") for a in self.data["advisors"]):
                self.data["advisors"][0]["active"] = True
            if not any(a.get("is_lead") for a in self.data["advisors"]):
                first_active = next((a for a in self.data["advisors"] if a.get("active")), self.data["advisors"][0])
                first_active["is_lead"] = True
            rel_file = target.get("personality_file", "")
            self._save()
            if old_avatar:
                self._cleanup_unused_avatar(old_avatar)

        if rel_file.startswith(("data/consejeros/", "data/consejeros_swi/", "consejeros/", "consejeros_swi/")):
            p = WORKSPACE_DIR / rel_file
            if not p.is_file() and not rel_file.startswith("data/"):
                p = DATA_ROOT / rel_file
            if p.is_file():
                try:
                    p.unlink()
                except Exception:
                    pass
        return self.get_roster()


class EventBroker:
    """Broadcasts SSE JSON events to connected UI clients."""

    def __init__(self, on_all_disconnected=None, grace_seconds: float = 5.0):
        self._lock = threading.Lock()
        self._clients: list[queue.Queue[str]] = []
        self._ever_connected = False
        self._on_all_disconnected = on_all_disconnected
        self._grace_seconds = grace_seconds
        self._shutdown_timer: threading.Timer | None = None

    def subscribe(self) -> queue.Queue[str]:
        q: queue.Queue[str] = queue.Queue(maxsize=512)
        with self._lock:
            self._clients.append(q)
            self._ever_connected = True
            if self._shutdown_timer is not None:
                self._shutdown_timer.cancel()
                self._shutdown_timer = None
        return q

    def unsubscribe(self, q: queue.Queue[str]) -> None:
        with self._lock:
            if q in self._clients:
                self._clients.remove(q)
            if (
                self._ever_connected
                and not self._clients
                and self._on_all_disconnected is not None
            ):
                if self._shutdown_timer is not None:
                    self._shutdown_timer.cancel()
                t = threading.Timer(self._grace_seconds, self._check_empty)
                t.daemon = True
                t.start()
                self._shutdown_timer = t

    def _check_empty(self) -> None:
        with self._lock:
            if self._clients:
                return
            cb = self._on_all_disconnected
        if cb is not None:
            cb()

    def client_count(self) -> int:
        with self._lock:
            return len(self._clients)

    def publish(self, event_type: str, data: Any) -> None:
        payload = f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        with self._lock:
            dead: list[queue.Queue[str]] = []
            for q in self._clients:
                try:
                    q.put_nowait(payload)
                except queue.Full:
                    dead.append(q)
            for q in dead:
                if q in self._clients:
                    self._clients.remove(q)


class SessionStore:
    """Persists council transcripts and per-advisor Antigravity conversation IDs."""

    def __init__(self, path: Path, default_title: str = "X4 Council Prototype", lead_id_getter=None):
        self.path = path
        self.default_title = default_title
        self.lead_id_getter = lead_id_getter
        self._lock = threading.RLock()
        self.data: dict[str, Any] = {"active_id": None, "sessions": []}
        self._load()

    def _get_lead_id(self) -> str | None:
        if callable(self.lead_id_getter):
            try:
                val = self.lead_id_getter()
                if val:
                    return str(val)
            except Exception:
                pass
        return None

    def set_path(self, path: Path, default_title: str) -> None:
        with self._lock:
            self.path = path
            self.default_title = default_title
            self.data = {"active_id": None, "sessions": []}
            self._load()

    def _normalize_session(self, s: dict[str, Any]) -> None:
        if "internal_deliberations" not in s or not isinstance(s["internal_deliberations"], list):
            s["internal_deliberations"] = []
        if "advisor_conversations" not in s or not isinstance(s["advisor_conversations"], dict):
            s["advisor_conversations"] = {}
        if s.get("conversation_id") and not s["advisor_conversations"]:
            lead_id = self._get_lead_id()
            if lead_id:
                s["advisor_conversations"][lead_id] = s["conversation_id"]
        if "advisor_snapshot_ids" not in s or not isinstance(s["advisor_snapshot_ids"], dict):
            s["advisor_snapshot_ids"] = {}
        if "advisor_campaign_revs" not in s or not isinstance(s["advisor_campaign_revs"], dict):
            s["advisor_campaign_revs"] = {}
        if (
            "advisor_usage_totals" not in s
            or not isinstance(s["advisor_usage_totals"], dict)
            or "advisor_input_totals" not in s
            or not isinstance(s["advisor_input_totals"], dict)
            or "advisor_est_context" not in s
            or not isinstance(s["advisor_est_context"], dict)
        ):
            totals: dict[str, int] = {}
            in_totals: dict[str, int] = {}
            prev_out: dict[str, int] = {}
            est_ctx: dict[str, int] = {}
            for msg in s.get("messages") or []:
                aid = msg.get("advisor_id")
                usage = (msg.get("meta") or {}).get("usage")
                if aid and isinstance(usage, dict):
                    cum = int(usage.get("total_tokens") or 0)
                    cur_in = int(usage.get("input_tokens") or 0)
                    cur_out = int(usage.get("output_tokens") or 0)
                    tools_n = len(msg.get("tools") or [])
                    if aid not in s["advisor_conversations"]:
                        continue
                    p_in = in_totals.get(aid, 0)
                    p_out = prev_out.get(aid, 0)
                    d_in = cur_in - p_in if cur_in >= p_in else cur_in
                    d_out = cur_out - p_out if cur_out >= p_out else cur_out
                    step_est = d_in if tools_n == 0 else max(d_in // (tools_n + 1), int(d_in * 0.25))
                    est_ctx[aid] = max(est_ctx.get(aid, 0) + d_out + 200, step_est + d_out)
                    if cum > totals.get(aid, 0):
                        totals[aid] = cum
                    if cur_in > in_totals.get(aid, 0):
                        in_totals[aid] = cur_in
                    if cur_out > prev_out.get(aid, 0):
                        prev_out[aid] = cur_out
            if "advisor_usage_totals" not in s or not isinstance(s["advisor_usage_totals"], dict):
                s["advisor_usage_totals"] = totals
            if "advisor_input_totals" not in s or not isinstance(s["advisor_input_totals"], dict):
                s["advisor_input_totals"] = in_totals
            if "advisor_est_context" not in s or not isinstance(s["advisor_est_context"], dict):
                s["advisor_est_context"] = est_ctx

    def _load(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("sessions"), list):
                    self.data = loaded
            except Exception:
                pass
        for s in self.data.get("sessions", []):
            self._normalize_session(s)
        if not self.data.get("sessions"):
            self.create_session(f"{self.default_title} #1")

    def _save(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def list_sessions(self) -> dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self.data))

    def get_session(self, session_id: str | None = None) -> dict[str, Any] | None:
        with self._lock:
            sid = session_id or self.data.get("active_id")
            for s in self.data["sessions"]:
                if s["id"] == sid:
                    return json.loads(json.dumps(s))
            if self.data["sessions"]:
                return json.loads(json.dumps(self.data["sessions"][0]))
            return None

    def create_session(
        self, title: str | None = None, conversation_id: str | None = None
    ) -> dict[str, Any]:
        with self._lock:
            idx = len(self.data["sessions"]) + 1
            sid = str(uuid.uuid4())
            lead_id = self._get_lead_id()
            conv_map = {lead_id: conversation_id} if (conversation_id and lead_id) else {}
            session = {
                "id": sid,
                "title": title or f"{self.default_title} #{idx}",
                "conversation_id": conversation_id or None,
                "advisor_conversations": conv_map,
                "advisor_snapshot_ids": {},
                "advisor_campaign_revs": {},
                "advisor_usage_totals": {},
                "advisor_input_totals": {},
                "advisor_est_context": {},
                "created_at": now_iso(),
                "updated_at": now_iso(),
                "messages": [],
                "internal_deliberations": [],
            }
            self.data["sessions"].insert(0, session)
            self.data["active_id"] = sid
            self._save()
            return json.loads(json.dumps(session))

    def set_active(self, session_id: str) -> dict[str, Any] | None:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self.data["active_id"] = session_id
                    self._save()
                    return json.loads(json.dumps(s))
            return None

    def delete_session(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            self.data["sessions"] = [
                s for s in self.data["sessions"] if s["id"] != session_id
            ]
            if not self.data["sessions"]:
                sid = str(uuid.uuid4())
                self.data["sessions"].append(
                    {
                        "id": sid,
                        "title": f"{self.default_title} #1",
                        "conversation_id": None,
                        "advisor_conversations": {},
                        "advisor_snapshot_ids": {},
                        "advisor_usage_totals": {},
                        "advisor_input_totals": {},
                        "advisor_est_context": {},
                        "created_at": now_iso(),
                        "updated_at": now_iso(),
                        "messages": [],
                    }
                )
            if self.data.get("active_id") == session_id:
                self.data["active_id"] = self.data["sessions"][0]["id"]
            self._save()
            return json.loads(json.dumps(self.data))

    def update_advisor_conversation(
        self, session_id: str, advisor_id: str, conversation_id: str
    ) -> None:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    prev_cid = s["advisor_conversations"].get(advisor_id)
                    s["advisor_conversations"][advisor_id] = conversation_id
                    if prev_cid and prev_cid != conversation_id:
                        s["advisor_snapshot_ids"].pop(advisor_id, None)
                        s["advisor_campaign_revs"].pop(advisor_id, None)
                        s["advisor_usage_totals"][advisor_id] = 0
                        s["advisor_input_totals"][advisor_id] = 0
                        s["advisor_est_context"][advisor_id] = 0
                    lead_id = self._get_lead_id()
                    if advisor_id == lead_id or not s.get("conversation_id"):
                        s["conversation_id"] = conversation_id
                    s["updated_at"] = now_iso()
                    self._save()
                    return

    def get_advisor_snapshot_id(self, session_id: str, advisor_id: str) -> str | None:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    return s["advisor_snapshot_ids"].get(advisor_id)
            return None

    def get_advisor_campaign_rev(self, session_id: str, advisor_id: str) -> int:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    try:
                        return int(s["advisor_campaign_revs"].get(advisor_id) or 0)
                    except (TypeError, ValueError):
                        return 0
            return 0

    def get_advisor_est_context(self, session_id: str, advisor_id: str) -> int:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    return int(s["advisor_est_context"].get(advisor_id) or 0)
            return 0

    def compact_session_advisors(
        self, session_id: str, advisor_id: str | None = None
    ) -> dict[str, Any]:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    targets = [advisor_id] if advisor_id else list(s["advisor_conversations"].keys())
                    cleared: list[str] = []
                    freed_est = 0
                    for aid in targets:
                        if (
                            aid in s["advisor_conversations"]
                            or aid in s["advisor_est_context"]
                            or aid in s["advisor_snapshot_ids"]
                        ):
                            cleared.append(aid)
                        freed_est += int(s["advisor_est_context"].get(aid) or 0)
                        s["advisor_conversations"].pop(aid, None)
                        s["advisor_snapshot_ids"].pop(aid, None)
                        s["advisor_campaign_revs"].pop(aid, None)
                        s["advisor_usage_totals"].pop(aid, None)
                        s["advisor_input_totals"].pop(aid, None)
                        s["advisor_est_context"].pop(aid, None)
                        if aid == self._get_lead_id():
                            s["conversation_id"] = None
                    if not advisor_id:
                        s["conversation_id"] = None
                    s["updated_at"] = now_iso()
                    self._save()
                    return {"ok": True, "cleared": cleared, "freed_est_tokens": freed_est}
            return {"ok": False, "cleared": [], "freed_est_tokens": 0}

    def purge_advisor_from_sessions(self, advisor_id: str) -> None:
        if not advisor_id:
            return
        with self._lock:
            changed = False
            for s in self.data.get("sessions") or []:
                self._normalize_session(s)
                for field in (
                    "advisor_conversations",
                    "advisor_snapshot_ids",
                    "advisor_campaign_revs",
                    "advisor_usage_totals",
                    "advisor_input_totals",
                    "advisor_est_context",
                ):
                    if advisor_id in (s.get(field) or {}):
                        s[field].pop(advisor_id, None)
                        changed = True
            if changed:
                self._save()

    def build_compact_memory(self, session_id: str, max_messages: int = 6) -> str:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    msgs = [m for m in (s.get("messages") or []) if m.get("content")]
                    if msgs and msgs[-1].get("role") == "user":
                        msgs = msgs[:-1]
                    if not msgs:
                        return ""
                    tail = msgs[-max_messages:]
                    lines: list[str] = []
                    for m in tail:
                        role = m.get("role")
                        txt = str(m.get("content") or "").strip().replace("\n", " ")
                        if role == "user":
                            lines.append(f"- Director: {txt[:320]}")
                        else:
                            name = m.get("advisor_name") or m.get("advisor_id") or "Consejero"
                            lines.append(f"- {name}: {txt[:420]}")
                    if not lines:
                        return ""
                    return (
                        "[MEMORIA COMPACTA DE SESIÓN ANTERIOR (contexto reiniciado para ahorrar tokens)]\n"
                        + "\n".join(lines)
                        + "\n\n"
                    )
            return ""

    def get_advisor_history_messages(
        self, session_id: str, advisor_id: str, max_messages: int = 10
    ) -> list[dict[str, str]]:
        """Returns recent alternating user/assistant turns for stateless HTTP/CLI LLM providers."""
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] != session_id:
                    continue
                msgs = s.get("messages") or []
                out: list[dict[str, str]] = []
                for m in msgs[-max_messages:]:
                    role = str(m.get("role") or "")
                    txt = str(m.get("content") or "").strip()
                    if not txt:
                        continue
                    if role == "user":
                        out.append({"role": "user", "content": txt[:1600]})
                    elif role == "assistant":
                        aname = m.get("advisor_name") or m.get("advisor_id") or "Consejero"
                        prefix = "" if m.get("advisor_id") == advisor_id else f"[{aname}]: "
                        out.append({"role": "assistant", "content": f"{prefix}{txt[:1400]}"})
                # Avoid trailing consecutive same-role messages at boundary
                cleaned: list[dict[str, str]] = []
                for item in out:
                    if cleaned and cleaned[-1]["role"] == item["role"]:
                        cleaned[-1]["content"] += "\n\n" + item["content"]
                    else:
                        cleaned.append(item)
                return cleaned
            return []

    def mark_advisor_snapshot(
        self, session_id: str, advisor_id: str, snapshot_id: str
    ) -> None:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    s["advisor_snapshot_ids"][advisor_id] = snapshot_id
                    s["updated_at"] = now_iso()
                    self._save()
                    return

    def mark_advisor_campaign(
        self, session_id: str, advisor_id: str, revision: int
    ) -> None:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    s["advisor_campaign_revs"][advisor_id] = int(revision)
                    s["updated_at"] = now_iso()
                    self._save()
                    return

    def record_advisor_usage_delta(
        self,
        session_id: str,
        advisor_id: str,
        usage: dict[str, Any] | None,
        tools_count: int = 0,
    ) -> int:
        if not isinstance(usage, dict):
            return 0
        cum = int(usage.get("total_tokens") or 0)
        cum_in = int(usage.get("input_tokens") or 0)
        cum_out = int(usage.get("output_tokens") or 0)
        if cum <= 0:
            return 0
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    prev_cum = int(s["advisor_usage_totals"].get(advisor_id) or 0)
                    prev_in = int(s["advisor_input_totals"].get(advisor_id) or 0)
                    prev_est = int(s["advisor_est_context"].get(advisor_id) or 0)
                    delta = cum - prev_cum if cum >= prev_cum else cum
                    d_in = cum_in - prev_in if cum_in >= prev_in else cum_in
                    d_out = max(0, delta - d_in) if cum_out == 0 else max(0, delta - d_in)
                    step_est = (
                        d_in
                        if tools_count == 0
                        else max(d_in // (tools_count + 1), int(d_in * 0.25))
                    )
                    s["advisor_usage_totals"][advisor_id] = cum
                    s["advisor_input_totals"][advisor_id] = cum_in
                    s["advisor_est_context"][advisor_id] = max(
                        prev_est + d_out + 200, step_est + d_out
                    )
                    self._save()
                    return max(0, delta)
            return cum

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tools: list[dict[str, Any]] | None = None,
        meta: dict[str, Any] | None = None,
        advisor: dict[str, Any] | None = None,
        interrupts: str | None = None,
    ) -> dict[str, Any] | None:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    msg: dict[str, Any] = {
                        "id": str(uuid.uuid4()),
                        "role": role,
                        "content": content,
                        "timestamp": now_iso(),
                        "tools": tools or [],
                        "meta": meta or {},
                    }
                    if advisor:
                        msg.update(
                            {
                                "advisor_id": advisor["id"],
                                "advisor_name": advisor["name"],
                                "advisor_role": advisor["role"],
                                "advisor_tag": advisor.get("short_tag", ""),
                                "advisor_color": advisor.get("color", "#38bdf8"),
                                "advisor_avatar": advisor.get("avatar", "/assets/advisor-avatar.jpg"),
                                "advisor_voice": advisor.get("voice", "es-ES-XimenaNeural"),
                                "advisor_local_speaker": advisor.get("local_speaker", "blend:if_sara=0.70,bf_emma=0.30"),
                                "advisor_voice_filter": advisor.get("voice_filter", "none"),
                                "advisor_rate": advisor.get("rate", 1.05),
                                "advisor_pitch": advisor.get("pitch", 0.98),
                            }
                        )
                    if interrupts:
                        msg["interrupts"] = interrupts
                    s["messages"].append(msg)
                    if role == "user" and len(s["messages"]) == 1:
                        snippet = content.strip().replace("\n", " ")[:42]
                        if snippet:
                            s["title"] = snippet + ("…" if len(content.strip()) > 42 else "")
                    s["updated_at"] = now_iso()
                    self._save()
                    return msg
            return None

    def save_internal_deliberation(
        self, session_id: str, record: dict[str, Any]
    ) -> dict[str, Any] | None:
        with self._lock:
            for s in self.data["sessions"]:
                if s["id"] == session_id:
                    self._normalize_session(s)
                    lst = s["internal_deliberations"]
                    lst.append(record)
                    if len(lst) > 15:
                        del lst[: len(lst) - 15]
                    s["updated_at"] = now_iso()
                    self._save()
                    return json.loads(json.dumps(record))
            return None

    def get_internal_deliberations(self, session_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            sid = session_id or self.data.get("active_id")
            for s in self.data["sessions"]:
                if s["id"] == sid:
                    self._normalize_session(s)
                    return json.loads(json.dumps(s["internal_deliberations"]))
            return []


class McpManager:
    """Starts/stops run-server.ps1 and polls X4 game link status via HTTP MCP."""

    def __init__(self, broker: EventBroker, cfg: dict[str, Any]):
        self.broker = broker
        self.cfg = cfg
        self._lock = threading.Lock()
        self._rpc_lock = threading.Lock()
        self.proc: subprocess.Popen | None = None
        self.logs: deque[str] = deque(maxlen=300)
        self._mcp_session_id: str | None = None

    def update_config(self, cfg: dict[str, Any]) -> None:
        with self._lock:
            self.cfg = cfg

    def is_port_open(self, port: int) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.35):
                return True
        except OSError:
            return False

    def is_managed_alive(self) -> bool:
        with self._lock:
            return self.proc is not None and self.proc.poll() is None

    def _append_log(self, line: str) -> None:
        clean = line.rstrip("\r\n")
        if not clean:
            return
        with self._lock:
            self.logs.append(clean)
        self.broker.publish("mcp_log", {"line": clean})

    def get_logs(self) -> list[str]:
        with self._lock:
            return list(self.logs)

    def start(self) -> dict[str, Any]:
        port = int(self.cfg.get("mcp_http_port", 8766))
        if self.is_port_open(port):
            self._append_log(f"[MCP] Puerto {port} ya activo (enlazado a instancia existente).")
            return {"ok": True, "already_running": True, "status": self.get_status(force_query=True)}

        if self.is_managed_alive():
            return {"ok": True, "already_running": True, "status": self.get_status(force_query=False)}

        script = resolve_mcp_script(self.cfg)
        if script is None:
            cfg_hint = self.cfg.get("mcp_script_path") or "ruta automática (x4-mcp/scripts/run-server.ps1)"
            msg = f"No se encontró run-server.ps1 ({cfg_hint}). Clona x4-mcp junto al proyecto o configúralo en ⚙ Ajustes."
            self._append_log(f"[ERROR] {msg}")
            return {"ok": False, "error": msg, "status": self.get_status(force_query=False)}

        self._append_log(f"[MCP] Iniciando servidor: {script}")
        proc = subprocess.Popen(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(script),
            ],
            cwd=str(script.parent.parent),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=CREATE_NO_WINDOW,
        )
        with self._lock:
            self.proc = proc
            self._mcp_session_id = None

        threading.Thread(target=self._read_output, args=(proc,), daemon=True).start()

        deadline = time.time() + 10.0
        while time.time() < deadline:
            if proc.poll() is not None:
                return {
                    "ok": False,
                    "error": f"El servidor MCP terminó inesperadamente (código {proc.returncode}). Revisa los logs.",
                    "status": self.get_status(force_query=False),
                }
            if self.is_port_open(port):
                break
            time.sleep(0.25)

        st = self.get_status(force_query=True)
        self.broker.publish("mcp_status", st)
        return {"ok": True, "started": True, "pid": proc.pid, "status": st}

    def _read_output(self, proc: subprocess.Popen) -> None:
        try:
            assert proc.stdout is not None
            for line in proc.stdout:
                self._append_log(line)
        except Exception as exc:
            self._append_log(f"[MCP] Error leyendo salida: {exc}")
        finally:
            code = proc.poll()
            self._append_log(f"[MCP] Proceso finalizado (código {code}).")
            with self._lock:
                if self.proc is proc:
                    self.proc = None
                    self._mcp_session_id = None
            self.broker.publish("mcp_status", self.get_status(force_query=False))

    @staticmethod
    def _find_listening_pids(ports: tuple[int, ...]) -> list[int]:
        """Returns PIDs actively LISTENING on the specified local TCP ports (excluding this server)."""
        if sys.platform != "win32":
            return []
        port_suffixes = {f":{int(p)}" for p in ports if int(p) > 0}
        if not port_suffixes:
            return []
        self_pid = os.getpid()
        found: list[int] = []
        try:
            res = subprocess.run(
                ["netstat", "-ano", "-p", "TCP"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=3.0,
                creationflags=CREATE_NO_WINDOW,
                check=False,
            )
            for line in (res.stdout or "").splitlines():
                parts = line.split()
                if len(parts) < 5 or parts[0].upper() != "TCP":
                    continue
                local_addr, state_tok, pid_tok = parts[1], parts[3].upper(), parts[4]
                if state_tok not in ("LISTENING", "LISTEN", "ESCUCHANDO"):
                    continue
                if not any(local_addr.endswith(sfx) for sfx in port_suffixes):
                    continue
                if pid_tok.isdigit():
                    pid = int(pid_tok)
                    if pid > 0 and pid != self_pid and pid not in found:
                        found.append(pid)
        except Exception:
            pass
        return found

    def stop(self, include_external: bool = False) -> dict[str, Any]:
        with self._lock:
            proc = self.proc
            self.proc = None
            self._mcp_session_id = None

        killed_pids: list[int] = []
        if proc is not None:
            pid = proc.pid
            self._append_log(f"[MCP] Deteniendo servidor MCP (PID {pid})...")
            kill_process_tree(pid)
            killed_pids.append(pid)

        http_port = int(self.cfg.get("mcp_http_port", 8766))
        game_port = int(self.cfg.get("mcp_game_port", 8765))
        if include_external:
            ext_pids = self._find_listening_pids((http_port, game_port))
            for epid in ext_pids:
                self._append_log(f"[MCP] Deteniendo proceso MCP en puertos {http_port}/{game_port} (PID {epid})...")
                kill_process_tree(epid)
                if epid not in killed_pids:
                    killed_pids.append(epid)
            if ext_pids:
                deadline = time.time() + 1.5
                while time.time() < deadline and (self.is_port_open(http_port) or self.is_port_open(game_port)):
                    time.sleep(0.1)

        st = self.get_status(force_query=False)
        self.broker.publish("mcp_status", st)
        if killed_pids:
            return {"ok": True, "stopped": True, "killed_pids": killed_pids, "status": st}
        return {
            "ok": True,
            "stopped": False,
            "reason": "No se encontró proceso MCP activo en los puertos configurados.",
            "status": st,
        }

    def _mcp_post(
        self, payload: dict[str, Any], sid: str | None = None, timeout: float = 2.5
    ) -> tuple[str | None, str]:
        url = self.cfg.get("mcp_url", "http://127.0.0.1:8766/mcp")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if sid:
            headers["Mcp-Session-Id"] = sid
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.headers.get("Mcp-Session-Id"), resp.read().decode("utf-8", errors="replace")

    @staticmethod
    def _parse_mcp_body(raw: str) -> dict[str, Any] | None:
        raw = raw.strip()
        if not raw:
            return None
        if raw.startswith("{"):
            return json.loads(raw)
        for line in raw.splitlines():
            if line.startswith("data:"):
                chunk = line[5:].strip()
                if chunk.startswith("{"):
                    return json.loads(chunk)
        return None

    def call_tool(
        self, tool_name: str, arguments: dict[str, Any] | None = None, timeout: float = 8.0
    ) -> Any:
        with self._rpc_lock:
            sid = self._mcp_session_id
            for attempt in range(2):
                try:
                    if not sid:
                        sid, _ = self._mcp_post(
                            {
                                "jsonrpc": "2.0",
                                "id": 1,
                                "method": "initialize",
                                "params": {
                                    "protocolVersion": "2025-03-26",
                                    "capabilities": {},
                                    "clientInfo": {"name": "x4-advisor-ui", "version": "1.0"},
                                },
                            },
                            timeout=min(timeout, 3.0),
                        )
                        if sid:
                            self._mcp_session_id = sid
                            self._mcp_post(
                                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                                sid=sid,
                                timeout=min(timeout, 3.0),
                            )
                    _, body = self._mcp_post(
                        {
                            "jsonrpc": "2.0",
                            "id": 2,
                            "method": "tools/call",
                            "params": {"name": tool_name, "arguments": arguments or {}},
                        },
                        sid=sid,
                        timeout=timeout,
                    )
                    parsed = self._parse_mcp_body(body)
                    if parsed and "result" in parsed:
                        res_obj = parsed["result"]
                        if isinstance(res_obj, dict) and res_obj.get("isError"):
                            content = res_obj.get("content") or []
                            err_txt = content[0].get("text") if content and isinstance(content[0], dict) else "Error MCP"
                            raise RuntimeError(str(err_txt))
                        content = res_obj.get("content") or []
                        if content and isinstance(content[0], dict) and "text" in content[0]:
                            txt = content[0]["text"]
                            clean_txt = self._strip_mcp_banner(txt)
                            try:
                                return json.loads(clean_txt)
                            except Exception:
                                return txt
                    return None
                except urllib.error.HTTPError as err:
                    if err.code in (400, 404) and attempt == 0:
                        sid = None
                        self._mcp_session_id = None
                        continue
                    return None
                except RuntimeError:
                    raise
                except Exception:
                    self._mcp_session_id = None
                    return None
            return None

    @staticmethod
    def _strip_mcp_banner(txt: str) -> str:
        s = str(txt or "").lstrip()
        while s.startswith("[X4 MCP |"):
            nl = s.find("\n")
            if nl < 0:
                return ""
            s = s[nl + 1 :].lstrip()
        return s

    def exec_lua_json(self, lua_code: str, timeout: float = 15.0) -> Any:
        """Executes Lua via x4_exec and transfers arbitrarily large JSON without hitting x4_exec's 60 KB stdout cap."""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        xfer_path = DATA_DIR / f".x4_xfer_{uuid.uuid4().hex[:10]}.json"
        py_code = (
            "import base64 as _b64, json as _json, pathlib as _pl, zlib as _zlib\n"
            f"_res = x4.lua({json.dumps(lua_code)})\n"
            "_raw = _json.dumps(_res, ensure_ascii=False, separators=(',', ':'))\n"
            "if len(_raw) <= 45000:\n"
            "    print(_raw)\n"
            "else:\n"
            f"    _tp = _pl.Path({json.dumps(str(xfer_path))})\n"
            "    try:\n"
            "        _tp.parent.mkdir(parents=True, exist_ok=True)\n"
            "        _tp.write_text(_raw, encoding='utf-8')\n"
            "        print(_json.dumps({'__x4_xfer__': str(_tp)}, ensure_ascii=False))\n"
            "    except Exception:\n"
            "        _z = _b64.b64encode(_zlib.compress(_raw.encode('utf-8'), 6)).decode('ascii')\n"
            "        print(_json.dumps({'__x4_zb64__': _z}, ensure_ascii=False))\n"
        )
        try:
            res = self.call_tool("x4_exec", {"code": py_code}, timeout=timeout)
            if isinstance(res, dict):
                if isinstance(res.get("__x4_xfer__"), str):
                    p = Path(res["__x4_xfer__"])
                    if p.is_file():
                        return json.loads(p.read_text(encoding="utf-8"))
                if isinstance(res.get("__x4_zb64__"), str):
                    import zlib

                    blob = zlib.decompress(base64.b64decode(res["__x4_zb64__"]))
                    return json.loads(blob.decode("utf-8"))
            return res
        finally:
            try:
                if xfer_path.exists():
                    xfer_path.unlink()
            except Exception:
                pass

    def _query_x4_status_tool(self) -> dict[str, Any] | None:
        try:
            res = self.call_tool("x4_status", {}, timeout=2.5)
            return res if isinstance(res, dict) else None
        except Exception:
            return None

    def run_unstick_call_script(self, timeout: float = 15.0) -> dict[str, Any]:
        candidates = [
            UNSTICK_CALL_SCRIPT,
        ]
        script = next((p for p in candidates if p.is_file()), None)
        if script is None:
            return {"ok": False, "error": f"No se encontró el script unstick_x4_call.py ({UNSTICK_CALL_SCRIPT})."}

        mcp_url = str(self.cfg.get("mcp_url", "http://127.0.0.1:8766/mcp"))
        game_port = int(self.cfg.get("mcp_game_port", 8765))
        cmd = [
            sys.executable,
            str(script),
            "--json",
            "--timeout",
            str(max(4, int(timeout - 2))),
            "--port",
            str(game_port),
            "--mcp-url",
            mcp_url,
        ]
        self._append_log(f"[MCP] Ejecutando script de desbloqueo de llamadas: {script.name}")
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                check=False,
            )
        except subprocess.TimeoutExpired:
            msg = "Tiempo de espera agotado ejecutando unstick_x4_call.py (asegúrate de tener X4 en primer plano)."
            self._append_log(f"[MCP] {msg}")
            return {"ok": False, "error": msg}
        except Exception as exc:
            msg = f"Error lanzando unstick_x4_call.py: {exc}"
            self._append_log(f"[MCP] {msg}")
            return {"ok": False, "error": msg}

        raw_out = (proc.stdout or "").strip()
        raw_err = (proc.stderr or "").strip()
        data: dict[str, Any] | None = None
        if raw_out:
            for line in reversed(raw_out.splitlines()):
                line = line.strip()
                if line.startswith("{"):
                    try:
                        parsed = json.loads(line)
                        if isinstance(parsed, dict):
                            data = parsed
                            break
                    except Exception:
                        pass

        if data is None:
            msg = raw_err or raw_out or f"El script finalizó con código {proc.returncode} sin respuesta JSON."
            self._append_log(f"[MCP] Desbloqueo fallido: {msg}")
            return {"ok": False, "error": msg, "returncode": proc.returncode}

        if data.get("ok"):
            aborted = int(data.get("aborted_notifications") or 0)
            cancelled = bool(data.get("cancelled_conversation"))
            after = data.get("after") or {}
            self._append_log(
                f"[MCP] Desbloqueo completado ({data.get('mode', '?')}): "
                f"{aborted} llamada(s) abortada(s), conversacion_cancelada={cancelled}, "
                f"guardado_posible={after.get('save_possible')} ({after.get('save_reason')})."
            )
        else:
            self._append_log(f"[MCP] Desbloqueo fallido: {data.get('error', 'Error desconocido')}")
        return data

    def get_status(self, force_query: bool = True) -> dict[str, Any]:
        http_port = int(self.cfg.get("mcp_http_port", 8766))
        game_port = int(self.cfg.get("mcp_game_port", 8765))
        mcp_running = self.is_port_open(http_port)
        managed = self.is_managed_alive()
        script = resolve_mcp_script(self.cfg)

        result: dict[str, Any] = {
            "mcp_running": mcp_running,
            "managed": managed,
            "pid": self.proc.pid if managed and self.proc else None,
            "http_port": http_port,
            "game_port": game_port,
            "script_found": script is not None,
            "script_path": str(script) if script else self.cfg.get("mcp_script_path", ""),
            "connected": False,
            "ticking": False,
            "savegame_loaded": False,
            "paused": False,
            "game_time": None,
            "seconds_since_heartbeat": None,
            "game_dir": None,
            "checked_at": now_iso(),
        }

        if mcp_running and force_query:
            game_st = self._query_x4_status_tool()
            if isinstance(game_st, dict):
                result.update(
                    {
                        "connected": bool(game_st.get("connected", False)),
                        "ticking": bool(game_st.get("ticking", False)),
                        "savegame_loaded": bool(game_st.get("savegame_loaded", False)),
                        "paused": bool(game_st.get("paused", False)),
                        "game_time": game_st.get("game_time"),
                        "seconds_since_heartbeat": game_st.get("seconds_since_heartbeat"),
                        "bind_error": game_st.get("bind_error"),
                        "game_dir": (game_st.get("install") or {}).get("game_dir"),
                    }
                )
        elif not mcp_running:
            self._mcp_session_id = None

        return result


SNAPSHOT_LUA = r"""
local function safe_str(p)
    if p == nil then return nil end
    local ok, s = pcall(ffi.string, p)
    if ok and s ~= "" then return s end
    return nil
end

local function read_storage_map(uid64)
    local out = {}
    local ok, nc = pcall(function() return tonumber(C.GetNumCargoTransportTypes(uid64, true)) or 0 end)
    if not ok or nc <= 0 then return out end
    local sbuf = ffi.new("StorageInfo[?]", nc)
    local ok2, got = pcall(function() return tonumber(C.GetCargoTransportTypes(sbuf, nc, uid64, true, false)) or 0 end)
    if not ok2 then return out end
    for i = 0, got - 1 do
        local tr = safe_str(sbuf[i].transport)
        if tr then
            out[tr] = {
                current = tonumber(sbuf[i].spaceused) or 0,
                max = tonumber(sbuf[i].capacity) or 0,
            }
        end
    end
    return out
end

local function read_cargo_manifest(uid64)
    local list = X4MCP_Json.array({})
    local ok, n = pcall(function() return tonumber(C.GetNumCargo(uid64, "")) or 0 end)
    if not ok or n <= 0 then return list end
    local buf = ffi.new("UIWareInfo[?]", n)
    local ok2, got = pcall(function() return tonumber(C.GetCargo(buf, n, uid64, "")) or 0 end)
    if not ok2 then return list end
    for i = 0, math.min(got, 30) - 1 do
        local w = safe_str(buf[i].ware)
        local amt = tonumber(buf[i].amount) or 0
        if w and amt > 0 then
            local ok_wn, wname = pcall(GetWareData, w, "name")
            list[#list + 1] = {
                ware = w,
                name = (ok_wn and wname) or w,
                amount = amt,
            }
        end
    end
    return list
end

local function read_ammo(uid64)
    local m_cnt, m_cap, f_cnt, f_cap = 0, 0, 0, 0
    pcall(function()
        local nm = tonumber(C.GetNumAllMissiles(uid64)) or 0
        if nm > 0 then
            local mbuf = ffi.new("AmmoData[?]", nm)
            nm = tonumber(C.GetAllMissiles(mbuf, nm, uid64)) or 0
            for i = 0, nm - 1 do
                m_cnt = m_cnt + (tonumber(mbuf[i].amount) or 0)
                m_cap = m_cap + (tonumber(mbuf[i].capacity) or 0)
            end
        end
    end)
    pcall(function()
        local nc = tonumber(C.GetNumAllCountermeasures(uid64)) or 0
        if nc > 0 then
            local cbuf = ffi.new("AmmoData[?]", nc)
            nc = tonumber(C.GetAllCountermeasures(cbuf, nc, uid64)) or 0
            for i = 0, nc - 1 do
                f_cnt = f_cnt + (tonumber(cbuf[i].amount) or 0)
                f_cap = f_cap + (tonumber(cbuf[i].capacity) or 0)
            end
        end
    end)
    return {
        missiles = m_cnt,
        missiles_cap = m_cap,
        flares = f_cnt,
        flares_cap = f_cap,
    }
end

local function read_loadout_stats(uid)
    local out = { shield_max = nil, burst_dps = 0, sustained_dps = 0 }
    pcall(function()
        local stats = C.GetCurrentLoadoutStatistics5(uid)
        local smax = math.floor((tonumber(stats.ShieldValue) or 0) + 0.5)
        if smax > 0 then out.shield_max = smax end
        local bdps = tonumber(stats.BurstDPS) or 0
        local sdps = tonumber(stats.SustainedDPS) or 0
        if bdps > 0 then out.burst_dps = math.floor(bdps * 10 + 0.5) / 10 end
        if sdps > 0 then out.sustained_dps = math.floor(sdps * 10 + 0.5) / 10 end
    end)
    return out
end

local game_ts = nil
pcall(function()
    if C.GetCurrentGameTime then
        game_ts = tonumber(C.GetCurrentGameTime())
    end
end)

local pid = helpers.to_luaid(C.GetPlayerID())
local pship_uid = C.GetPlayerOccupiedShipID()
local pship_lid = (pship_uid and pship_uid ~= 0) and helpers.to_luaid(pship_uid) or nil
local pship = pship_lid and helpers.comp_data(pship_lid, {"name", "idcode", "macro", "sector", "sectorid", "class", "shiptype", "hullpercent", "shieldpercent"}) or {}
local pname_ok, pname = pcall(GetPlayerName)
local pship_id_str = pship_lid and helpers.id_str(pship_uid) or nil
local pship_ammo = pship_id_str and read_ammo(ConvertStringTo64Bit(pship_id_str)) or nil
local pship_stats = (pship_uid and pship_uid ~= 0) and read_loadout_stats(pship_uid) or {}
local player = {
    name = (pname_ok and pname) or GetComponentData(pid, "name") or "Director",
    money = tonumber(GetPlayerMoney()) or 0,
    ship = {
        id = pship_id_str,
        name = pship.name,
        idcode = pship.idcode,
        macro = pship.macro,
        class = pship.class,
        shiptype = pship.shiptype,
        sector = pship.sector,
        sectorid = pship.sectorid,
        hullpercent = pship.hullpercent,
        shieldpercent = pship.shieldpercent,
        shield_max = pship_stats.shield_max,
        burst_dps = pship_stats.burst_dps or 0,
        sustained_dps = pship_stats.sustained_dps or 0,
        ammo = pship_ammo,
    }
}

local comp_id_map = {}
local stations = X4MCP_Json.array({})
for _, uid in ipairs(helpers.enum(C.GetNumAllFactionStations, C.GetAllFactionStations, "player")) do
    local lid = helpers.to_luaid(uid)
    local st_id = helpers.id_str(uid)
    local st64 = ConvertStringTo64Bit(st_id)
    local d = helpers.comp_data(lid, {"name", "idcode", "macro", "sector", "sectorid", "hullpercent"})
    d.id = st_id
    comp_id_map[st_id] = d.name or d.idcode or st_id
    local mok, money = pcall(GetAccountData, lid, "money")
    local st_money = mok and (tonumber(money) or 0) or 0
    d.money = st_money

    local prod_b, sup_b, trd_b = 0, 0, 0
    pcall(function() prod_b = tonumber(GetComponentData(st64, "productionmoney")) or 0 end)
    pcall(function() sup_b = math.floor((tonumber(C.GetSupplyBudget(st64)) or 0) / 100) end)
    pcall(function() trd_b = math.floor((tonumber(C.GetTradeWareBudget(st64)) or 0) / 100) end)
    d.accounts = {
        money = st_money,
        production_budget = math.floor(prod_b),
        supply_budget = sup_b,
        trade_budget = trd_b,
        target_budget = math.floor(prod_b + sup_b + trd_b),
    }

    local smap = read_storage_map(st64)
    d.storage = {
        container = smap.container or { current = 0, max = 0 },
        solid = smap.solid or { current = 0, max = 0 },
        liquid = smap.liquid or { current = 0, max = 0 },
    }
    if smap.condensate and smap.condensate.max > 0 then
        d.storage.condensate = smap.condensate
    end

    local pbal = X4MCP_Json.array({})
    pcall(function()
        local init_buf = ffi.new("bool[1]", 0)
        local ng = tonumber(C.GetNumStationOverviewGraphWares(st64, init_buf)) or 0
        if ng > 0 then
            local gbuf = ffi.new("const char*[?]", ng)
            ng = tonumber(C.GetStationOverviewGraphWares(gbuf, ng, st64)) or 0
            local items = {}
            for i = 0, ng - 1 do
                local w = safe_str(gbuf[i])
                if w then
                    local prod = tonumber(C.GetContainerWareProduction(st64, w, false)) or 0
                    local cons = tonumber(C.GetContainerWareConsumption(st64, w, false)) or 0
                    if math.abs(prod) >= 0.1 or math.abs(cons) >= 0.1 then
                        local ok_wn, wname = pcall(GetWareData, w, "name")
                        items[#items + 1] = {
                            ware = w,
                            name = (ok_wn and wname) or w,
                            prod_hr = math.floor(prod * 10 + 0.5) / 10,
                            cons_hr = math.floor(cons * 10 + 0.5) / 10,
                            net_rate = math.floor((prod - cons) * 10 + 0.5) / 10,
                        }
                    end
                end
            end
            table.sort(items, function(a, b) return a.net_rate < b.net_rate end)
            for i = 1, math.min(#items, 20) do
                pbal[#pbal + 1] = items[i]
            end
        end
    end)
    d.production_balance = pbal

    local nres = tonumber(C.GetNumResearchModules(st64)) or 0
    local rlist = X4MCP_Json.array({})
    if nres > 0 then
        local rbuf = ffi.new("UniverseID[?]", nres)
        nres = tonumber(C.GetResearchModules(rbuf, nres, st64)) or 0
        for i = 0, nres - 1 do
            local rmod64 = ConvertStringTo64Bit(tostring(rbuf[i]))
            local pd = GetProductionModuleData(rmod64)
            if pd then
                local tech_w = pd.blueprintware or pd.ware
                local missing = X4MCP_Json.array({})
                if tech_w and (pd.state == "waitingforresources" or (tonumber(pd.cycleprogress) or 0) == 0) then
                    pcall(function()
                        local reqs = GetWareData(tech_w, "resources")
                        for _, rd in ipairs(reqs or {}) do
                            local rw = rd.ware
                            local req_amt = tonumber(rd.amount) or 0
                            local cur_amt = tonumber(C.GetAmountOfWareAvailable(rw, rmod64)) or 0
                            if req_amt > 0 and cur_amt < req_amt then
                                local ok_rw, rname = pcall(GetWareData, rw, "name")
                                missing[#missing + 1] = {
                                    ware = rw,
                                    name = (ok_rw and rname) or rw,
                                    required = req_amt,
                                    current = cur_amt,
                                }
                            end
                        end
                    end)
                end
                rlist[#rlist + 1] = {
                    name = pd.name,
                    ware = tech_w,
                    state = pd.state,
                    cycleprogress = pd.cycleprogress,
                    remainingtime = pd.remainingtime,
                    missing = missing,
                }
            end
        end
    end
    d.research = rlist
    stations[#stations + 1] = d
end

local ships = X4MCP_Json.array({})
local raw_ships = {}
for _, uid in ipairs(helpers.enum(C.GetNumAllFactionShips, C.GetAllFactionShips, "player")) do
    local lid = helpers.to_luaid(uid)
    local d = helpers.comp_data(lid, {"name", "idcode", "macro", "sector", "sectorid", "hullpercent", "shieldpercent", "assignment", "aicommand"})
    local sid_str = helpers.id_str(uid)
    d.id = sid_str
    d.shield_pct = d.shieldpercent
    local cmd = GetCommander(lid)
    local cmd_str = cmd and helpers.id_str(cmd) or nil
    if cmd_str and cmd_str ~= "" and cmd_str ~= "0" then
        d.commander = cmd_str
    end
    local subs = X4MCP_Json.array({})
    for _, sub in ipairs(GetSubordinates(lid) or {}) do
        local sub_id = helpers.id_str(sub)
        if sub_id and sub_id ~= "" and sub_id ~= "0" then
            subs[#subs + 1] = sub_id
        end
    end
    d.subordinates = subs
    local ok_def, def_ord = pcall(GetDefaultOrder, lid)
    if ok_def and def_ord ~= nil then
        if type(def_ord) == "table" then
            d.default_order = def_ord.orderdef or def_ord.id or def_ord.name
        elseif type(def_ord) == "string" and def_ord ~= "" then
            d.default_order = def_ord
        end
    end
    comp_id_map[sid_str] = d.name or d.idcode or sid_str
    raw_ships[#raw_ships + 1] = { uid = uid, lid = lid, d = d }
end

local lasertowers = {}
for _, item in ipairs(raw_ships) do
    local d = item.d
    local mlow = string.lower(tostring(d.macro or ""))
    local nlow = string.lower(tostring(d.name or ""))
    if string.find(mlow, "lasertower", 1, true) or string.find(nlow, "torre", 1, true) or string.find(nlow, "lasertower", 1, true) then
        local sec = d.sector or "?"
        lasertowers[sec] = (lasertowers[sec] or 0) + 1
    else
        local uid64 = ConvertStringTo64Bit(d.id)
        local is_suit = string.find(mlow, "spacesuit", 1, true) ~= nil
        local n = tonumber(C.GetNumOrders(uid64)) or 0
        local ord_name, ord_state = nil, nil
        if n > 0 then
            local buf = ffi.new("Order3[?]", n)
            n = tonumber(C.GetOrders3(buf, n, uid64)) or 0
            if n > 0 then
                ord_name = safe_str(buf[0].orderdef)
                ord_state = safe_str(buf[0].state)
            end
        end
        d.order = ord_name
        d.order_state = ord_state
        d.order_count = n
        if d.commander and comp_id_map[d.commander] then
            d.commander_name = comp_id_map[d.commander]
        end
        if d.assignment then
            d.subordinate_assignment = d.assignment
        end

        if not is_suit then
            local lstats = read_loadout_stats(item.uid)
            d.shield_max = lstats.shield_max
            d.burst_dps = lstats.burst_dps or 0
            d.sustained_dps = lstats.sustained_dps or 0
            d.weapon_dps = d.burst_dps
            d.ammo = read_ammo(uid64)

            local c_map = read_storage_map(uid64)
            local used_m3, cap_m3 = 0, 0
            for _, st_v in pairs(c_map) do
                used_m3 = used_m3 + (tonumber(st_v.current) or 0)
                cap_m3 = cap_m3 + (tonumber(st_v.max) or 0)
            end
            local util_pct = cap_m3 > 0 and (math.floor((used_m3 * 1000 / cap_m3) + 0.5) / 10) or 0
            d.cargo = {
                utilized_pct = util_pct,
                used_m3 = used_m3,
                capacity_m3 = cap_m3,
                manifest = read_cargo_manifest(uid64),
            }

            local cur_order = { action = ord_name or d.default_order, state = ord_state }
            local trade_det = {}
            if n > 0 then
                pcall(function()
                    local params = GetOrderParams(uid64, 1)
                    if type(params) == "table" then
                        for _, prm in ipairs(params) do
                            local pn = string.lower(tostring(prm.name or ""))
                            local pv = prm.value
                            if pv ~= nil then
                                if pn == "ware" and type(pv) == "string" and pv ~= "" then
                                    local ok_wn, wname = pcall(GetWareData, pv, "name")
                                    trade_det.ware = pv
                                    trade_det.ware_name = (ok_wn and wname) or pv
                                elseif (pn == "price" or pn == "maxprice" or pn == "minprice") and type(pv) == "number" and pv > 0 then
                                    trade_det.price = pv
                                elseif pn == "amount" and type(pv) == "number" and pv > 0 then
                                    trade_det.amount = pv
                                elseif type(pv) == "userdata" or type(pv) == "cdata" then
                                    local cd = helpers.comp_data(pv, {"name", "class", "owner", "sector"})
                                    if cd and cd.name then
                                        if pn == "target" or pn == "primarytarget" or pn == "object" or pn == "attacker" or pn == "station" then
                                            if not cur_order.target then
                                                cur_order.target = {
                                                    name = cd.name,
                                                    class = cd.class,
                                                    faction = cd.owner,
                                                }
                                            end
                                            if pn == "station" and not trade_det.station then
                                                trade_det.station = cd.name
                                            end
                                        end
                                        if (pn == "destination" or pn == "location" or pn == "sector" or pn == "station") and not cur_order.destination then
                                            cur_order.destination = cd.sector or cd.name
                                        end
                                    end
                                end
                            end
                        end
                    end
                end)
            end

            pcall(function()
                local nf = tonumber(C.GetNumOrderFailures(uid64, true)) or 0
                if nf > 0 then
                    local fbuf = ffi.new("OrderFailure[?]", nf)
                    nf = tonumber(C.GetOrderFailures(fbuf, nf, uid64, true)) or 0
                    local cur_ord_id = nil
                    if n > 0 and C.GetOrderID then
                        pcall(function() cur_ord_id = helpers.id_str(C.GetOrderID(uid64, 1)) end)
                    end
                    local best_fail = nil
                    local best_ts = -1
                    for fi = 0, nf - 1 do
                        local f = fbuf[fi]
                        local f_ord = safe_str(f.orderdef) or ""
                        local f_msg = safe_str(f.message) or ""
                        local f_oid = helpers.id_str(f.orderid) or "0"
                        local f_ts = tonumber(f.timestamp) or 0
                        local was_def = (f.wasdefaultorder == true)
                        local was_loop = (f.wasinloop == true)
                        local f_age = (game_ts and f_ts > 0) and math.max(0, game_ts - f_ts) or nil

                        -- Filter out historical/resolved OrderFailures that X4 leaves in ship UI log:
                        -- 1) Non-default order failures when queue is empty (order already finished)
                        -- 2) Failures belonging to a different completed order than the current active one
                        -- 3) Failures older than 5 minutes unless matching the active running orderid
                        -- 4) False "No weapons / No hay armas" when ship currently has live weapon DPS > 0
                        local active_ord_match = (n > 0) and (
                            (cur_ord_id and f_oid ~= "0" and cur_ord_id == f_oid)
                            or (ord_name and f_ord ~= "" and ord_name == f_ord)
                        )
                        local keep = (f_msg ~= "")
                        if keep and (not was_def) and n == 0 then
                            keep = false
                        end
                        if keep and (not was_def) and n > 0 and not active_ord_match then
                            keep = false
                        end
                        if keep and f_age ~= nil then
                            local max_age = active_ord_match and 1800 or (was_loop and 900 or 300)
                            if f_age > max_age then keep = false end
                        end
                        if keep and ((d.burst_dps or 0) > 0 or (d.sustained_dps or 0) > 0) then
                            local ml = string.lower(f_msg)
                            if string.find(ml, "no hay armas", 1, true)
                                or string.find(ml, "sin armas", 1, true)
                                or string.find(ml, "no weapons", 1, true) then
                                keep = false
                            end
                        end
                        if keep and f_ts >= best_ts then
                            best_ts = f_ts
                            best_fail = {
                                id = tonumber(f.id) or 0,
                                order = f_ord,
                                message = f_msg,
                                inloop = was_loop,
                                wasdefaultorder = was_def,
                                timestamp = f_ts > 0 and f_ts or nil,
                                age_s = f_age and math.floor(f_age + 0.5) or nil,
                            }
                        end
                    end
                    if best_fail then
                        cur_order.failure = best_fail
                    end
                end
            end)

            d.current_order = cur_order
            if next(trade_det) ~= nil then
                d.trade_order_details = trade_det
            end

            pcall(function()
                if C.GetLastAttackInfo then
                    local ai = C.GetLastAttackInfo(uid64)
                    if ai ~= nil then
                        local atime = tonumber(ai.time) or 0
                        if atime > 0 and (not game_ts or (game_ts - atime) <= 120) then
                            local att_info = {
                                time = atime,
                                age_s = game_ts and math.max(0, math.floor((game_ts - atime) + 0.5)) or nil,
                                method = safe_str(ai.method),
                            }
                            if ai.attacker ~= nil and ai.attacker ~= 0 then
                                local astr = helpers.id_str(ai.attacker)
                                if astr and astr ~= "" and astr ~= "0" then
                                    att_info.attacker_id = astr
                                    local acd = helpers.comp_data(ai.attacker, {"name", "class", "owner", "sector"})
                                    if acd then
                                        att_info.attacker_name = acd.name
                                        att_info.attacker_class = acd.class
                                        att_info.attacker_faction = acd.owner
                                    end
                                end
                            end
                            d.last_attack = att_info
                        end
                    end
                end
            end)

            local ol = string.lower(tostring(ord_name or ""))
            local dl = string.lower(tostring(d.default_order or ""))
            local al = string.lower(tostring(d.aicommand or ""))
            local sl = string.lower(tostring(ord_state or ""))
            if cur_order.failure and cur_order.failure.message then
                local fl = string.lower(cur_order.failure.message)
                if string.find(fl, "profit", 1, true) or string.find(fl, "trade", 1, true) or string.find(fl, "margen", 1, true) then
                    d.trade_status = "NoProfitMargin"
                else
                    d.trade_status = "OrderFailed"
                end
            elseif string.find(ol, "trade", 1, true) or string.find(ol, "supply", 1, true) then
                if string.find(sl, "wait", 1, true) or string.find(al, "dock", 1, true) then
                    d.trade_status = "WaitingForDock"
                else
                    d.trade_status = "DealLocked"
                end
            elseif (dl == "traderoutine" or dl == "autotrade" or dl == "distributewares" or dl == "miningroutine" or dl == "repeatorders") and n == 0 then
                d.trade_status = "SearchingDeal"
            end
        end

        ships[#ships + 1] = d
    end
end

local missions = X4MCP_Json.array({})
local nmis = tonumber(GetNumMissions()) or 0
for i = 1, nmis do
    local id, name, desc, diff, ttype, mtype, stype, stname, faction, reward = GetMissionDetails(i)
    missions[#missions + 1] = {
        id = tostring(id or ""),
        name = name,
        description = tostring(desc or ""):sub(1, 320),
        difficulty = diff,
        type = stname or stype or mtype,
        faction = faction,
        reward = tonumber(reward) or 0,
    }
end

local faction_ids = {"argon", "antigone", "teladi", "ministry", "paranid", "holyorder", "split", "freefamilies", "terran", "pioneers", "boron", "hatikvah", "scaleplate", "xenon"}
local ok_f, all_f = pcall(GetAllFactions, false)
if ok_f and type(all_f) == "table" and #all_f > 0 then
    faction_ids = all_f
end
local relations = X4MCP_Json.array({})
for _, fid in ipairs(faction_ids) do
    if fid ~= "player" and fid ~= "ownerless" then
        local ok_r, rel = pcall(GetUIRelation, fid)
        if ok_r and type(rel) == "number" then
            local ok_d, fdet = pcall(GetFactionDetails, fid)
            local fname = (ok_d and type(fdet) == "table" and fdet.name) or tostring(fid)
            relations[#relations + 1] = { id = tostring(fid), name = fname, rel = rel }
        end
    end
end

local recent_incidents = X4MCP_Json.array({})
pcall(function()
    if C.GetNumMessages and C.GetMessages then
        local seen_msg = {}
        for _, cat in ipairs({"general", "upkeep", "highprio", "lowprio"}) do
            local nm = tonumber(C.GetNumMessages(cat, false)) or 0
            if nm > 0 then
                local cnt = math.min(nm, 8)
                local start_idx = math.max(0, nm - cnt)
                local mbuf = ffi.new("MessageInfo[?]", cnt)
                local got = tonumber(C.GetMessages(mbuf, cnt, start_idx, cnt, cat)) or 0
                for i = 0, got - 1 do
                    local mtime = tonumber(mbuf[i].time) or 0
                    if mtime > 0 and (not game_ts or (game_ts - mtime) <= 150) then
                        local title = safe_str(mbuf[i].title) or ""
                        local mtext = safe_str(mbuf[i].text) or ""
                        local combined = string.lower(title .. " " .. mtext)
                        local is_piracy = (
                            string.find(combined, "pirat", 1, true)
                            or string.find(combined, "harass", 1, true)
                            or string.find(combined, "acoso", 1, true)
                            or string.find(combined, "drop", 1, true)
                            or string.find(combined, "suelta", 1, true)
                            or string.find(combined, "soltar", 1, true)
                            or string.find(combined, "exig", 1, true)
                        )
                        local is_attack_log = (
                            string.find(combined, "under attack", 1, true)
                            or string.find(combined, "bajo ataque", 1, true)
                            or string.find(combined, "atacad", 1, true)
                            or string.find(combined, "distress", 1, true)
                        )
                        if (is_piracy or is_attack_log) and #recent_incidents < 12 then
                            local mid = tostring(mbuf[i].id or "")
                            local dedup_k = (mid ~= "" and mid ~= "0") and (cat .. ":" .. mid) or (cat .. ":" .. title .. ":" .. tostring(math.floor(mtime)))
                            if not seen_msg[dedup_k] then
                                seen_msg[dedup_k] = true
                                recent_incidents[#recent_incidents + 1] = {
                                    id = dedup_k,
                                    category = cat,
                                    time = mtime,
                                    title = title,
                                    text = mtext,
                                    source = safe_str(mbuf[i].source),
                                    faction = safe_str(mbuf[i].factionname),
                                    kind = is_piracy and "piracy" or "attack",
                                }
                            end
                        end
                    end
                end
            end
        end
    end
end)

local known_sectors = X4MCP_Json.array({})
pcall(function()
    local function clean_str(s)
        if not s then return "" end
        return tostring(s):gsub("^\027M", ""):gsub("\027X$", "")
    end
    local ships_by_sec, st_by_sec, atk_by_sec = {}, {}, {}
    for _, sh in ipairs(ships or {}) do
        if sh.sectorid then
            local k = tostring(sh.sectorid)
            ships_by_sec[k] = (ships_by_sec[k] or 0) + 1
            if sh.last_attack then atk_by_sec[k] = true end
        end
    end
    for _, st in ipairs(stations or {}) do
        if st.sectorid then
            local k = tostring(st.sectorid)
            st_by_sec[k] = (st_by_sec[k] or 0) + 1
        end
    end
    local sec_fac_cache = {}
    local seen_ks = {}
    for _, cl in ipairs(GetClusters(true) or {}) do
        for _, sec in ipairs(GetSectors(cl) or {}) do
            local sec64 = ConvertStringTo64Bit(tostring(sec))
            local known = false
            pcall(function() known = C.IsKnownToPlayer(sec64) end)
            if known then
                local sid = helpers.id_str(sec)
                if sid and not seen_ks[sid] then
                    seen_ks[sid] = true
                    local sd = helpers.comp_data(sec, {"name", "owner"})
                    local sname = clean_str(sd.name)
                    if sname ~= "" then
                        local ow = tostring(sd.owner or "ownerless")
                        local finfo = sec_fac_cache[ow]
                        if not finfo then
                            local f_name = ow == "ownerless" and "ownerless" or ow
                            local f_col = nil
                            local is_h, rel = false, nil
                            if ow ~= "ownerless" and ow ~= "" then
                                pcall(function()
                                    local fn, fc = GetFactionData(ow, "name", "color")
                                    if type(fn) == "string" and fn ~= "" then f_name = clean_str(fn) end
                                    if type(fc) == "table" and fc.r and fc.g and fc.b then
                                        f_col = string.format("#%02x%02x%02x", math.floor(tonumber(fc.r) or 0), math.floor(tonumber(fc.g) or 0), math.floor(tonumber(fc.b) or 0))
                                    end
                                end)
                                if ow ~= "player" then
                                    pcall(function() is_h = C.IsFactionHostileToFaction(ow, "player") end)
                                    pcall(function() rel = GetUIRelation(ow) end)
                                else
                                    rel = 30
                                end
                            end
                            finfo = { name = f_name, color = f_col, hostile = is_h == true, rel = rel }
                            sec_fac_cache[ow] = finfo
                        end
                        local sat_n = 0
                        for _, po in ipairs(GetContainedObjectsByOwner("player", sec) or {}) do
                            local pd = helpers.comp_data(po, {"macro", "isdeployable"})
                            if pd.isdeployable and string.find(string.lower(tostring(pd.macro or "")), "satellite", 1, true) then
                                sat_n = sat_n + 1
                            end
                        end
                        known_sectors[#known_sectors + 1] = {
                            id = sid,
                            name = sname,
                            owner = ow,
                            owner_name = finfo.name,
                            owner_color = finfo.color,
                            relation = finfo.rel,
                            hostile = finfo.hostile,
                            own_ships = ships_by_sec[sid] or 0,
                            own_stations = st_by_sec[sid] or 0,
                            satellites = sat_n,
                            under_attack = atk_by_sec[sid] == true,
                        }
                    end
                end
            end
        end
    end
end)

return {
    timestamp = game_ts,
    player = player,
    ships = ships,
    lasertowers_by_sector = lasertowers,
    stations = stations,
    known_sectors = known_sectors,
    missions = missions,
    relations = relations,
    recent_incidents = recent_incidents,
}
""".strip()

_LUA_WATCH_BODY = r"""
local observed_ships = X4MCP_Json.array({})
if WATCH_RULES and #WATCH_RULES > 0 then
    pcall(ffi.cdef, [[ bool IsFactionHostileToFaction(const char* factionid, const char* otherfactionid); ]])
    local p_sec_ids = WATCH_PLAYER_SECS or {}
    if not next(p_sec_ids) then
        for _, st in ipairs(stations or {}) do
            if st.sectorid then p_sec_ids[tostring(st.sectorid)] = true end
        end
        for _, sh in ipairs(ships or {}) do
            if sh.sectorid then p_sec_ids[tostring(sh.sectorid)] = true end
        end
    end

    local macro_cache = {}
    local fac_cache = {}
    local pirate_kws = {"scaleplate", "buccaneer", "yaki", "corsair", "pirat", "hutt", "blacksun", "crimson"}
    local function is_pirate_str(s)
        if not s or s == "" then return false end
        local low = string.lower(tostring(s))
        for _, kw in ipairs(pirate_kws) do
            if string.find(low, kw, 1, true) then return true end
        end
        return false
    end
    local function clean_str(s)
        if not s then return "" end
        return tostring(s):gsub("^\027M", ""):gsub("\027X$", "")
    end

    local function rule_matches_ship(r, mac, sh_cls, mname_low, sname_low, ow, finfo, sh_type)
        if r.has_ship_filter then
            local ok_t = false
            if r.macros and r.macros[mac] then ok_t = true end
            if (not ok_t) and r.classes and r.classes[sh_cls] then ok_t = true end
            if (not ok_t) and r.query and r.query ~= "" then
                if string.find(mname_low, r.query, 1, true)
                    or string.find(sname_low, r.query, 1, true)
                    or string.find(mac, r.query, 1, true) then
                    ok_t = true
                end
            end
            if not ok_t then return false end
        end
        local fm = r.fmode or "non_player"
        if fm == "non_player" then return ow ~= "player" end
        if fm == "hostile_only" then
            if ow == "player" then return false end
            return (finfo.hostile == true) or (finfo.rel ~= nil and finfo.rel <= -19)
        end
        if fm == "pirate_only" then
            if ow == "player" then return false end
            return finfo.pirate or is_pirate_str(sname_low) or (sh_type == "scavenger")
        end
        if fm == "specific_factions" then
            return r.factions and r.factions[ow] == true
        end
        return true
    end

    for _, cl in ipairs(GetClusters(true) or {}) do
        if #observed_ships >= 150 then break end
        for _, sec in ipairs(GetSectors(cl) or {}) do
            if #observed_ships >= 150 then break end
            local sec64 = ConvertStringTo64Bit(tostring(sec))
            local known_sec = false
            pcall(function() known_sec = C.IsKnownToPlayer(sec64) end)
            if known_sec then
                local sid = helpers.id_str(sec)
                local sname = clean_str(GetComponentData(sec, "name"))
                local sname_low = string.lower(sname)
                local sec_rules = {}
                local allow_player = false
                local allow_xs = false
                for _, r in ipairs(WATCH_RULES) do
                    local sec_ok = (r.scope == "all_known")
                        or (r.scope == "player_assets" and p_sec_ids[sid])
                        or (r.scope == "specific" and ((r.sids and r.sids[sid]) or (r.snames and r.snames[sname_low])))
                    if sec_ok then
                        sec_rules[#sec_rules + 1] = r
                        if r.fmode == "any" then allow_player = true end
                        if r.allow_xs then allow_xs = true end
                    end
                end
                if #sec_rules > 0 then
                    local p_radars = {}
                    for _, po in ipairs(GetContainedObjectsByOwner("player", sec) or {}) do
                        local pd = helpers.comp_data(po, {"maxradarrange", "isdocked", "iswreck"})
                        local mr = tonumber(pd.maxradarrange) or 0
                        if mr > 0 and (not pd.isdocked) and (not pd.iswreck) then
                            local pos = C.GetObjectPositionInSector(ConvertStringTo64Bit(tostring(po)))
                            if pos then
                                p_radars[#p_radars + 1] = { x = pos.x, y = pos.y, z = pos.z, r2 = mr * mr }
                            end
                        end
                    end
                    if #p_radars > 0 then
                        for _, sh in ipairs(GetContainedShips(sec) or {}) do
                            if #observed_ships >= 150 then break end
                            local d = helpers.comp_data(sh, {"name", "idcode", "macro", "owner", "shiptype", "isknown", "isradarvisible", "iswreck", "isunit", "isdeployable"})
                            if d.isknown and d.isradarvisible and (not d.iswreck) and (not d.isunit) and (not d.isdeployable) then
                                local ow = string.lower(tostring(d.owner or ""))
                                if allow_player or ow ~= "player" then
                                    local mac = string.lower(tostring(d.macro or ""))
                                    local minfo = macro_cache[mac]
                                    if not minfo and mac ~= "" then
                                        local mn, il, mst = GetMacroData(mac, "name", "infolibrary", "shiptype")
                                        local ncls = ""
                                        if type(il) == "string" and string.sub(il, 1, 10) == "shiptypes_" then
                                            ncls = "ship_" .. string.sub(il, 11)
                                        end
                                        minfo = { name = mn, name_low = string.lower(tostring(mn or "")), cls = ncls, raw_cls = il or "", shiptype = mst }
                                        macro_cache[mac] = minfo
                                    end
                                    local sh_cls = (minfo and minfo.cls) or ""
                                    if allow_xs or sh_cls ~= "ship_xs" then
                                        local finfo = fac_cache[ow]
                                        if not finfo then
                                            local is_h, rel = false, nil
                                            if ow ~= "" then
                                                pcall(function() is_h = C.IsFactionHostileToFaction(ow, "player") end)
                                                pcall(function() rel = GetUIRelation(ow) end)
                                            end
                                            finfo = { hostile = is_h == true, rel = rel, pirate = is_pirate_str(ow) }
                                            fac_cache[ow] = finfo
                                        end
                                        local sh_clean_name = clean_str(d.name)
                                        local sh_name_low = string.lower(sh_clean_name)
                                        local mname_low = (minfo and minfo.name_low) or ""
                                        local sh_type = string.lower(tostring(d.shiptype or (minfo and minfo.shiptype) or ""))
                                        local matched_any = false
                                        for _, r in ipairs(sec_rules) do
                                            if rule_matches_ship(r, mac, sh_cls, mname_low, sh_name_low, ow, finfo, sh_type) then
                                                matched_any = true
                                                break
                                            end
                                        end
                                        if matched_any then
                                            local sp = C.GetObjectPositionInSector(ConvertStringTo64Bit(tostring(sh)))
                                            local in_radar = false
                                            if sp then
                                                for _, pr in ipairs(p_radars) do
                                                    local dx = sp.x - pr.x
                                                    local dy = sp.y - pr.y
                                                    local dz = sp.z - pr.z
                                                    if (dx * dx + dy * dy + dz * dz) <= pr.r2 then
                                                        in_radar = true
                                                        break
                                                    end
                                                end
                                            end
                                            if in_radar then
                                                observed_ships[#observed_ships + 1] = {
                                                    id = helpers.id_str(sh),
                                                    name = sh_clean_name,
                                                    idcode = d.idcode,
                                                    macro = tostring(d.macro or ""),
                                                    model = minfo and minfo.name or nil,
                                                    class = (minfo and minfo.raw_cls) or sh_cls,
                                                    shiptype = d.shiptype or (minfo and minfo.shiptype) or nil,
                                                    owner = tostring(d.owner or ""),
                                                    hostile = finfo.hostile,
                                                    rel = finfo.rel,
                                                    sector = sname,
                                                    sectorid = sid,
                                                }
                                            end
                                        end
                                    end
                                end
                            end
                        end
                    end
                end
            end
        end
    end
end
"""


KNOWN_CATALOG_LUA = r"""
pcall(ffi.cdef, [[ bool IsFactionHostileToFaction(const char* factionid, const char* otherfactionid); ]])

local function clean_str(s)
    if not s then return "" end
    s = tostring(s)
    s = s:gsub("^\027M", ""):gsub("\027X$", "")
    return s
end

local faction_names = {}
local factions = X4MCP_Json.array({})
for _, f in ipairs(GetLibrary("factions") or {}) do
    local fid = tostring(f.id or "")
    local fname = clean_str(f.name or fid)
    if fid ~= "" then
        faction_names[fid] = fname
    end
    if fid ~= "" and fid ~= "player" and fid ~= "ownerless" then
        local is_h, rel = false, nil
        pcall(function() is_h = C.IsFactionHostileToFaction(fid, "player") end)
        pcall(function() rel = GetUIRelation(fid) end)
        factions[#factions + 1] = {
            id = fid,
            name = fname,
            hostile = is_h == true,
            relation = rel,
        }
    end
end
table.sort(factions, function(a, b) return string.lower(a.name or "") < string.lower(b.name or "") end)

local sectors = X4MCP_Json.array({})
local seen_sec = {}
for _, cl in ipairs(GetClusters(true) or {}) do
    for _, sec in ipairs(GetSectors(cl) or {}) do
        local sec64 = ConvertStringTo64Bit(tostring(sec))
        local known = false
        pcall(function() known = C.IsKnownToPlayer(sec64) end)
        if known then
            local sid = helpers.id_str(sec)
            if sid and not seen_sec[sid] then
                seen_sec[sid] = true
                local d = helpers.comp_data(sec, {"name", "owner"})
                local sname = clean_str(d.name)
                if sname ~= "" then
                    local ow = tostring(d.owner or "ownerless")
                    sectors[#sectors + 1] = {
                        id = sid,
                        name = sname,
                        owner = ow,
                        owner_name = faction_names[ow] or ow,
                    }
                end
            end
        end
    end
end
table.sort(sectors, function(a, b) return string.lower(a.name or "") < string.lower(b.name or "") end)

local ships = X4MCP_Json.array({})
local seen_macro = {}
for _, cat in ipairs({"shiptypes_xl", "shiptypes_l", "shiptypes_m", "shiptypes_s"}) do
    local cls = "ship_" .. string.sub(cat, 11)
    for _, entry in ipairs(GetLibrary(cat) or {}) do
        local mac = tostring(entry.id or "")
        if mac ~= "" and not seen_macro[mac] then
            seen_macro[mac] = true
            local mname, st, pp, race = GetMacroData(mac, "name", "shiptype", "primarypurpose", "makerrace")
            local disp = clean_str(entry.name or mname or mac)
            ships[#ships + 1] = {
                macro = mac,
                name = disp,
                class = cls,
                size = string.upper(string.sub(cat, 11)),
                shiptype = st,
                purpose = pp,
                race = race,
            }
        end
    end
end
table.sort(ships, function(a, b) return string.lower(a.name or "") < string.lower(b.name or "") end)

return {
    sectors = sectors,
    ships = ships,
    factions = factions,
}
""".strip()


def _lua_set(items: list[str], lower: bool = False) -> str:
    entries = []
    for item in items:
        s = str(item or "").strip()
        if not s:
            continue
        entries.append(f"[{json.dumps(s.lower() if lower else s)}] = true")
    return "{ " + ", ".join(entries) + " }"


def _lua_watch_rules_preamble(
    rules: list[dict[str, Any]] | None,
    player_sec_ids: set[str] | None = None,
) -> str:
    active = [r for r in (rules or []) if isinstance(r, dict) and r.get("enabled", True)]
    if not active:
        return "local WATCH_RULES = {}\nlocal WATCH_PLAYER_SECS = {}\n"
    rule_chunks: list[str] = []
    for r in active:
        scope = str(r.get("sector_scope") or "specific")
        sids = _lua_set(list(r.get("sector_ids") or []), lower=False)
        snames = _lua_set(list(r.get("sector_names") or []), lower=True)
        macros = list(r.get("ship_macros") or [])
        classes = [
            ("ship_" + c[10:] if str(c).lower().startswith("shiptypes_") else str(c).lower())
            for c in (r.get("ship_classes") or [])
        ]
        query = str(r.get("ship_name_query") or "").strip().lower()
        has_ship_filter = bool(macros or classes or query)
        allow_xs = ("ship_xs" in classes) or any("_xs_" in str(m).lower() for m in macros) or (not has_ship_filter)
        fmode = str(r.get("faction_mode") or "non_player")
        factions = _lua_set(list(r.get("factions") or []), lower=True)
        rule_chunks.append(
            "  {\n"
            f"    scope = {json.dumps(scope)},\n"
            f"    sids = {sids},\n"
            f"    snames = {snames},\n"
            f"    has_ship_filter = {'true' if has_ship_filter else 'false'},\n"
            f"    macros = {_lua_set(macros, lower=True)},\n"
            f"    classes = {_lua_set(classes, lower=True)},\n"
            f"    query = {json.dumps(query)},\n"
            f"    allow_xs = {'true' if allow_xs else 'false'},\n"
            f"    fmode = {json.dumps(fmode)},\n"
            f"    factions = {factions},\n"
            "  }"
        )
    psec_lua = _lua_set(sorted(player_sec_ids or set()), lower=False)
    return (
        "local WATCH_PLAYER_SECS = " + psec_lua + "\n"
        "local WATCH_RULES = {\n" + ",\n".join(rule_chunks) + "\n}\n"
    )


class SnapshotManager:
    """Captures a compact X4 snapshot via MCP without burning any AI tokens."""

    def __init__(
        self,
        path: Path,
        mcp: McpManager,
        broker: EventBroker,
        universe: str = "vanilla",
        alert_store: AlertRuleStore | None = None,
        roster: RosterManager | None = None,
    ):
        self.path = path
        self.mcp = mcp
        self.broker = broker
        self.universe = universe
        self.alert_store = alert_store
        self.roster = roster
        self._lock = threading.Lock()
        self.battle_tracker = BattleAlertTracker(calm_polls_to_end=2)
        self.last_diff: dict[str, Any] = {"has_diff": False, "summary_lines": [], "alerts": []}
        self.data: dict[str, Any] | None = self._load()

    def _load(self) -> dict[str, Any] | None:
        if not self.path.exists():
            return None
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded.get("snapshot_id"):
                if loaded.get("format_version") != 3 and isinstance(loaded.get("raw"), dict):
                    loaded["summary_text"] = self._format_summary(
                        loaded["raw"],
                        loaded.get("game_time"),
                        str(loaded.get("captured_at") or ""),
                    )
                    loaded["format_version"] = 3
                    loaded["snapshot_id"] = uuid.uuid4().hex[:12]
                    self._save(loaded)
                return loaded
        except Exception:
            pass
        return None

    def _save(self, snap: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(snap, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def has_snapshot(self) -> bool:
        with self._lock:
            return bool(self.data and self.data.get("snapshot_id"))

    def clear(self) -> dict[str, Any]:
        with self._lock:
            self.data = None
            self.last_diff = {"has_diff": False, "summary_lines": [], "alerts": []}
            self.battle_tracker.reset()
            try:
                if self.path.exists():
                    self.path.unlink()
            except Exception:
                pass
        meta = self.get_meta()
        self.broker.publish("snapshot_updated", meta)
        return meta

    def get_details(self) -> dict[str, Any]:
        with self._lock:
            d = self.data
            diff = self.last_diff
        if not d:
            return {"has_snapshot": False, "meta": {"has_snapshot": False}, "diff": diff, "raw": {}}
        return {
            "has_snapshot": True,
            "meta": self.get_meta(),
            "diff": diff,
            "raw": d.get("raw") or {},
        }

    @staticmethod
    def _format_summary(
        raw: dict[str, Any],
        game_time: Any,
        captured_at: str,
        diagnostics: dict[str, Any] | None = None,
        sys_rules: dict[str, Any] | None = None,
        snoozed: list[dict[str, Any]] | None = None,
    ) -> str:
        pl = raw.get("player") or {}
        pship = pl.get("ship") or {}
        ships = raw.get("ships") or []
        lasers = raw.get("lasertowers_by_sector") or {}
        stations = raw.get("stations") or []
        missions = raw.get("missions") or []
        relations = raw.get("relations") or []

        scale = compute_scale_profile(raw)
        comp = assess_telemetry_completeness(raw)
        prof_id = str((sys_rules or {}).get("sensitivity_profile") or "balanced")
        prof_meta = PROFILE_LABELS.get(prof_id) or PROFILE_LABELS["balanced"]
        stall_min = int((sys_rules or {}).get("logistics_stall_minutes") or 18)
        stalled_ids: dict[str, float] = (diagnostics or {}).get("stalled_ids") or {}

        comp_names: dict[str, str] = {}
        for sh in ships:
            if sh.get("id"):
                comp_names[str(sh["id"])] = str(sh.get("name") or sh.get("idcode") or sh["id"])
        for st in stations:
            if st.get("id"):
                comp_names[str(st["id"])] = str(st.get("name") or st.get("idcode") or st["id"])
        pship_id = str(pship.get("id") or "")

        pship_sh = pship.get("shieldpercent")
        pship_sh_txt = f" | escudos {pship_sh}%" if pship_sh is not None else ""
        pship_smax = pship.get("shield_max")
        if pship_smax:
            pship_sh_txt += f" ({int(pship_smax):,} MJ)"
        pship_ammo = pship.get("ammo") if isinstance(pship.get("ammo"), dict) else None
        pship_ammo_txt = ""
        if pship_ammo and (pship_ammo.get("missiles_cap") or pship_ammo.get("flares_cap") or pship_ammo.get("missiles") or pship_ammo.get("flares")):
            pship_ammo_txt = f" | misiles {pship_ammo.get('missiles', 0)}/{pship_ammo.get('missiles_cap', 0)}, flares {pship_ammo.get('flares', 0)}/{pship_ammo.get('flares_cap', 0)}"

        miss_note = (
            f" (faltan/parciales: {', '.join(comp['missing'])} — NO asumir fallo ni inactividad)"
            if comp.get("missing")
            else " (completa)"
        )
        lines: list[str] = [
            f"=== SNAPSHOT X4 EN CACHÉ ({captured_at} | t_juego={game_time}) ===",
            f"ESCALA DE PARTIDA: {scale['label']} ({scale['ships']} naves, {scale['stations']} estaciones) — {scale.get('guidance', '')}",
            f"PERFIL DE SEÑAL ACTIVO: {prof_meta['name']} [{prof_id}] | INTEGRIDAD TELEMETRÍA: {comp['mode']}{miss_note}",
            f"Director: {pl.get('name', '?')} | Caja líquida: {int(pl.get('money') or 0):,} Cr",
            f"Nave actual: {pship.get('name', '?')} [{pship.get('idcode', '?')}] en {pship.get('sector', '?')} (casco {pship.get('hullpercent', '?')}%{pship_sh_txt}{pship_ammo_txt})",
            "",
            f"NAVES PROPIAS ({len(ships)}):",
        ]
        log_ships_count = 0
        for s in ships:
            sid_str = str(s.get("id") or "")
            cmd_id = str(s.get("commander") or "").strip()
            if cmd_id in ("", "0", "None"):
                cmd_id = ""
            cmd_name = s.get("commander_name") or (comp_names.get(cmd_id) if cmd_id else None)
            asg = str(s.get("assignment") or "").strip()
            ord_count = int(s.get("order_count") or 0)
            ord_name = s.get("order")
            def_ord = str(s.get("default_order") or "").strip()
            aicommand = str(s.get("aicommand") or "").strip()
            cur_ord = s.get("current_order") if isinstance(s.get("current_order"), dict) else {}
            is_log = is_logistics_ship(s)
            if is_log and not (pship_id and sid_str == pship_id):
                log_ships_count += 1

            sub_parts = []
            if asg:
                sub_parts.append(f"rol={asg}")
            if cmd_name or cmd_id:
                sub_parts.append(f"comandante={cmd_name or cmd_id}")
            sub_desc = ", ".join(sub_parts)

            ord_extra = []
            if cur_ord.get("state"):
                ord_extra.append(str(cur_ord["state"]))
            tgt = cur_ord.get("target") if isinstance(cur_ord.get("target"), dict) else None
            if tgt and tgt.get("name"):
                t_meta = ", ".join(str(x) for x in (tgt.get("class"), tgt.get("faction")) if x)
                ord_extra.append(f"obj={tgt['name']}" + (f" ({t_meta})" if t_meta else ""))
            if cur_ord.get("destination"):
                ord_extra.append(f"dest={cur_ord['destination']}")
            extra_txt = ("; " + ", ".join(ord_extra)) if ord_extra else ""

            if pship_id and sid_str == pship_id:
                act_note = f" | orden={ord_name} (cola={ord_count}{extra_txt})" if ord_count > 0 else ""
                state_str = f"estado=NAVE_DEL_DIRECTOR (pilotada personalmente; suprimir avisos de órdenes, escudo o daño menor){act_note}"
            elif sid_str in stalled_ids:
                mins = int(round(stalled_ids[sid_str] / 60.0))
                state_str = f"estado=BLOQUEO_SOSTENIDO (~{mins} min sin movimiento ni cambio de carga)"
            elif is_log and (ord_count == 0 or "search" in str(s.get("trade_status") or "").lower() or "wait" in str(aicommand).lower()):
                state_str = f"estado=CICLO_COMERCIAL_NORMAL (pausa operativa / espera de mercado; no reportar como parada individual)"
                if sub_desc:
                    state_str += f" | {sub_desc}"
            elif ord_count > 0:
                state_str = f"estado=ACTIVA_EN_ORDEN ({ord_name}, cola={ord_count}{extra_txt})"
                if sub_desc:
                    state_str += f" | asignada ({sub_desc})"
            elif cmd_id or asg:
                ai_note = f" [IA: {aicommand}]" if aicommand else ""
                state_str = (
                    f"estado=ASIGNADA_ACTIVA ({sub_desc}{ai_note}; cola directa=0 porque ejecuta órdenes de su comandante/estación)"
                )
            elif def_ord and def_ord.lower() not in ("wait", "hold", "none"):
                state_str = f"estado=RUTINA_ACTIVA (orden por defecto={def_ord})"
            elif aicommand and aicommand.lower() not in ("wait", "none", "idle"):
                state_str = f"estado=ACTIVA_IA (comando={aicommand})"
            else:
                def_note = f", def={def_ord}" if def_ord else ""
                state_str = f"estado=SIN_ASIGNACION_TRANSITORIA (cola=0{def_note}; asumir normalidad salvo bloqueo sostenido o pregunta directa)"

            sh_pct = s.get("shieldpercent")
            sh_txt = f" | escudos {sh_pct}%" if sh_pct is not None else ""
            if s.get("shield_max"):
                sh_txt += f"/{int(s['shield_max']):,}"

            extras: list[str] = []
            wdps = float(s.get("burst_dps") or s.get("weapon_dps") or 0)
            if wdps > 0:
                extras.append(f"armas={int(round(wdps))} DPS")
            ammo = s.get("ammo") if isinstance(s.get("ammo"), dict) else None
            if ammo and (ammo.get("missiles_cap") or ammo.get("flares_cap") or ammo.get("missiles") or ammo.get("flares")):
                extras.append(f"munición: M={ammo.get('missiles', 0)}/{ammo.get('missiles_cap', 0)} F={ammo.get('flares', 0)}/{ammo.get('flares_cap', 0)}")

            subs = s.get("subordinates") or []
            if subs:
                extras.append(f"subordinados={len(subs)}")

            cargo = s.get("cargo") if isinstance(s.get("cargo"), dict) else None
            if cargo and (cargo.get("capacity_m3") or cargo.get("manifest")):
                man = cargo.get("manifest") or []
                man_txt = ", ".join(f"{it.get('name') or it.get('ware')} x{int(it.get('amount') or 0):,}" for it in man[:6])
                extras.append(
                    f"bodega {cargo.get('utilized_pct', 0)}% ({int(cargo.get('used_m3') or 0):,}/{int(cargo.get('capacity_m3') or 0):,} m3)"
                    + (f" [{man_txt}]" if man_txt else " [vacía]")
                )

            if s.get("trade_status"):
                td = s.get("trade_order_details") if isinstance(s.get("trade_order_details"), dict) else None
                td_txt = ""
                if td and td.get("ware_name"):
                    td_txt = f" ({td['ware_name']}" + (f" @ {int(td['price']):,}" if td.get("price") else "") + (f" -> {td['station']}" if td.get("station") else "") + ")"
                extras.append(f"trade={s['trade_status']}{td_txt}")

            fail = cur_ord.get("failure") if isinstance(cur_ord.get("failure"), dict) else None
            if fail and fail.get("message"):
                extras.append(f"FALLO_ORDEN: {fail['message']}")

            la = s.get("last_attack") if isinstance(s.get("last_attack"), dict) else None
            if la and (la.get("age_s") is None or float(la.get("age_s") or 0) <= 60):
                att_n = la.get("attacker_name") or la.get("attacker_faction") or "hostil"
                att_f = f" ({la['attacker_faction']})" if la.get("attacker_name") and la.get("attacker_faction") else ""
                age_txt = f" hace {int(la['age_s'])}s" if la.get("age_s") is not None else ""
                extras.append(f"BAJO_ATAQUE: {att_n}{att_f}{age_txt}")

            extra_suffix = (" | " + " | ".join(extras)) if extras else ""
            lines.append(
                f"- {s.get('name', '?')} [{s.get('idcode', '?')}] id={sid_str or '?'} | {s.get('macro', '?')} | {s.get('sector', '?')} | casco {s.get('hullpercent', '?')}%{sh_txt} | {state_str}{extra_suffix}"
            )

        if log_ships_count > 0:
            lines.append(
                f"RESUMEN LOGÍSTICA COMERCIAL: {log_ships_count} naves comerciales/mineras operativas | "
                f"{len(stalled_ids)} en bloqueo prolongado (>{stall_min} min) | "
                "regla: las pausas comerciales breves son normales; reportar solo fallo sistémico."
            )

        if isinstance(lasers, dict) and lasers:
            lt_parts = [f"{sec}: {cnt}" for sec, cnt in sorted(lasers.items())]
            lines.append(f"TORRES LÁSER DESPLEGADAS: {', '.join(lt_parts)}")

        if snoozed:
            sn_parts = [f"{it.get('target_name') or it.get('target_id')} ({it.get('kind', 'tema')})" for it in snoozed[:8]]
            lines.append(
                f"ELEMENTOS SILENCIADOS / ASUMIDOS POR EL DIRECTOR (PROHIBIDO REPETIR ALERTAS): {', '.join(sn_parts)}"
            )

        lines.append("")
        lines.append(f"ESTACIONES ({len(stations)}):")
        if not stations:
            lines.append("- Ninguna")
        for st in stations:
            res_txt = ""
            res_list = st.get("research") or []
            if res_list:
                r_items = []
                for r in res_list:
                    miss = r.get("missing") or []
                    miss_txt = ""
                    if miss:
                        miss_txt = " [FALTAN: " + ", ".join(f"{m.get('name') or m.get('ware')} {m.get('current', 0)}/{m.get('required', 0)}" for m in miss) + "]"
                    r_items.append(f"{r.get('name', '?')} ({r.get('state', '?')}, {r.get('cycleprogress', 0)}%{miss_txt})")
                res_txt = " | I+D: " + "; ".join(r_items)

            acc = st.get("accounts") if isinstance(st.get("accounts"), dict) else None
            acc_txt = f"caja {int(st.get('money') or 0):,} Cr"
            if acc and acc.get("target_budget"):
                acc_txt += f" (presup.est={int(acc['target_budget']):,}, com={int(acc.get('trade_budget') or 0):,})"

            stor = st.get("storage") if isinstance(st.get("storage"), dict) else None
            stor_parts = []
            if stor:
                for key_s, lbl_s in (("container", "cont"), ("solid", "sól"), ("liquid", "líq"), ("condensate", "cond")):
                    sv = stor.get(key_s)
                    if isinstance(sv, dict) and (sv.get("max") or sv.get("current")):
                        stor_parts.append(f"{lbl_s} {int(sv.get('current') or 0):,}/{int(sv.get('max') or 0):,}")
            stor_txt = (" | almacén: " + ", ".join(stor_parts)) if stor_parts else ""

            pbal = st.get("production_balance") or []
            pbal_txt = ""
            if pbal:
                p_items = [
                    f"{p.get('name') or p.get('ware')} {float(p.get('net_rate') or 0):+g}/h"
                    for p in pbal[:10]
                ]
                pbal_txt = " | balance/h: " + ", ".join(p_items)

            lines.append(
                f"- {st.get('name', '?')} [{st.get('idcode', '?')}] id={st.get('id', '?')} en {st.get('sector', '?')} | casco {st.get('hullpercent', '?')}% | {acc_txt}{stor_txt}{pbal_txt}{res_txt}"
            )

        lines.append("")
        lines.append(f"MISIONES ACTIVAS ({len(missions)}):")
        if not missions:
            lines.append("- Ninguna")
        for m in missions:
            rew = f" | {int(m.get('reward') or 0):,} Cr" if m.get("reward") else ""
            lines.append(
                f"- {m.get('name', '?')} ({m.get('type', '?')}, {m.get('faction', '?')}, diff={m.get('difficulty', '?')}{rew})"
            )

        if relations:
            rel_parts = [f"{r.get('name', r.get('id'))}: {r.get('rel')}" for r in relations]
            lines.append("")
            lines.append("RELACIONES DIPLOMÁTICAS: " + " | ".join(rel_parts))

        return "\n".join(lines)

    def refresh_known_catalog(self, timeout: float = 10.0) -> dict[str, Any]:
        st = self.mcp.get_status(force_query=True)
        if not st.get("mcp_running") or not st.get("connected") or not st.get("savegame_loaded"):
            cached = self.alert_store.get_catalog() if self.alert_store else {}
            return {
                "ok": False,
                "error": "X4 no conectado o sin partida cargada.",
                "catalog": cached,
            }
        try:
            cat = self.mcp.exec_lua_json(KNOWN_CATALOG_LUA, timeout=max(timeout, 15.0))
            if isinstance(cat, dict) and isinstance(cat.get("sectors"), list):
                if self.alert_store:
                    cat = self.alert_store.update_catalog(cat)
                return {"ok": True, "catalog": cat}
        except Exception as exc:
            cached = self.alert_store.get_catalog() if self.alert_store else {}
            return {"ok": False, "error": str(exc), "catalog": cached}
        cached = self.alert_store.get_catalog() if self.alert_store else {}
        return {"ok": False, "error": "Respuesta inesperada leyendo catálogo conocido.", "catalog": cached}

    def scan_watch_spec_live(
        self,
        rules: list[dict[str, Any]] | None,
        player_raw: dict[str, Any] | None = None,
        timeout: float = 10.0,
        require_ticking: bool = True,
    ) -> dict[str, Any] | None:
        active_rules = [r for r in (rules or []) if isinstance(r, dict) and r.get("enabled", True)]
        if not active_rules:
            return None
        st = self.mcp.get_status(force_query=True)
        if not (st.get("mcp_running") and st.get("connected") and st.get("savegame_loaded")):
            return None
        if require_ticking and (not st.get("ticking") or st.get("paused")):
            return None

        p_sec_ids: set[str] = set()
        if isinstance(player_raw, dict):
            for x in (player_raw.get("ships") or []) + (player_raw.get("stations") or []):
                if isinstance(x, dict) and x.get("sectorid"):
                    p_sec_ids.add(str(x["sectorid"]))

        preamble = _lua_watch_rules_preamble(active_rules, player_sec_ids=p_sec_ids)
        if player_raw is not None:
            lua_chunk = preamble + "local ships, stations = {}, {}\n" + _LUA_WATCH_BODY + "\nreturn { observed_ships = observed_ships }\n"
        else:
            lua_chunk = (
                preamble
                + "local ships, stations = {}, {}\n"
                + 'for _, uid in ipairs(helpers.enum(C.GetNumAllFactionStations, C.GetAllFactionStations, "player")) do\n'
                + '    stations[#stations + 1] = helpers.comp_data(helpers.to_luaid(uid), {"sector", "sectorid"})\n'
                + "end\n"
                + 'for _, uid in ipairs(helpers.enum(C.GetNumAllFactionShips, C.GetAllFactionShips, "player")) do\n'
                + '    ships[#ships + 1] = helpers.comp_data(helpers.to_luaid(uid), {"sector", "sectorid"})\n'
                + "end\n"
                + _LUA_WATCH_BODY
                + "\nreturn { ships = ships, stations = stations, observed_ships = observed_ships }\n"
            )
        try:
            res = self.mcp.exec_lua_json(lua_chunk, timeout=max(timeout, 12.0))
            if not isinstance(res, dict):
                return None
            if player_raw is not None:
                return {
                    "ships": player_raw.get("ships") or [],
                    "stations": player_raw.get("stations") or [],
                    "observed_ships": res.get("observed_ships") or [],
                }
            return res
        except Exception:
            return None

    def refresh(self, timeout: float = 15.0) -> dict[str, Any]:
        st = self.mcp.get_status(force_query=True)
        if not st.get("mcp_running") or not st.get("connected") or not st.get("savegame_loaded"):
            return {
                "ok": False,
                "error": "X4 no conectado o sin partida cargada para capturar snapshot.",
                "snapshot": self.get_meta(),
            }

        try:
            raw = self.mcp.exec_lua_json(SNAPSHOT_LUA, timeout=timeout)
        except Exception as exc:
            return {
                "ok": False,
                "error": f"Error leyendo telemetría X4: {exc}",
                "snapshot": self.get_meta(),
            }

        if not isinstance(raw, dict):
            raw_txt = str(raw or "")
            raw_low = raw_txt.lower()
            if "not ticking" in raw_low or "gamenotconnected" in raw_low or (not st.get("ticking")):
                return {
                    "ok": False,
                    "error": "X4 está en segundo plano sin renderizar ticks. Pon la ventana de X4 en primer plano un instante y reintenta.",
                    "snapshot": self.get_meta(),
                }
            detail = f" ({raw_txt[:160]})" if raw_txt else ""
            return {
                "ok": False,
                "error": f"Respuesta inesperada de x4_exec al capturar snapshot{detail}.",
                "snapshot": self.get_meta(),
            }

        # Normalize ownerless sector display name in UTF-8 cleanly on Python side
        for sec in raw.get("known_sectors") or []:
            if isinstance(sec, dict):
                ow = str(sec.get("owner") or "ownerless").lower()
                if ow == "ownerless" or str(sec.get("owner_name") or "").lower() in ("ownerless", "sin due?o"):
                    sec["owner_name"] = "Sin dueño"

        # Run lightweight pre-filtered sector watch scan cleanly alongside empire snapshot
        active_rules = (
            [r for r in self.alert_store.get_custom_rules() if r.get("enabled", True)]
            if self.alert_store
            else []
        )
        if active_rules:
            watch_res = self.scan_watch_spec_live(
                active_rules, player_raw=raw, timeout=timeout, require_ticking=False
            )
            raw["observed_ships"] = (watch_res or {}).get("observed_ships") or []
        else:
            raw["observed_ships"] = []

        captured_at = now_iso()
        snap_id = uuid.uuid4().hex[:12]
        game_time = st.get("game_time")

        with self._lock:
            prev_raw = (self.data or {}).get("raw") if isinstance(self.data, dict) else None
            universe = self.universe
        diff = compute_snapshot_diff(
            prev_raw,
            raw,
            universe=universe,
            battle_tracker=self.battle_tracker,
            alert_store=self.alert_store,
            seat_ids=(self.roster.get_seat_ids() if self.roster else None),
        )
        sys_rules = self.alert_store.get_system_rules() if self.alert_store else None
        snoozed = self.alert_store.get_snoozed() if self.alert_store else None
        diag = self.battle_tracker.signal_tracker.get_diagnostics(
            stall_minutes=int((sys_rules or {}).get("logistics_stall_minutes") or 18)
        )
        summary_text = self._format_summary(
            raw,
            game_time,
            captured_at,
            diagnostics=diag,
            sys_rules=sys_rules,
            snoozed=snoozed,
        )
        if diff.get("has_diff"):
            summary_text += "\n\nÚLTIMA VARIACIÓN SIGNIFICATIVA DESDE CAPTURA PREVIA (POST-FILTRO):\n" + "\n".join(
                f"- {ln}" for ln in diff.get("summary_lines", [])
            )

        pl = raw.get("player") or {}
        lasers = raw.get("lasertowers_by_sector") or {}
        bridge_hud = self._build_bridge_hud(raw, diff)
        snap = {
            "format_version": 3,
            "snapshot_id": snap_id,
            "captured_at": captured_at,
            "game_time": game_time,
            "player_money": int(pl.get("money") or 0),
            "ships_count": len(raw.get("ships") or []),
            "lasertowers_count": sum(int(v) for v in lasers.values()) if isinstance(lasers, dict) else 0,
            "stations_count": len(raw.get("stations") or []),
            "missions_count": len(raw.get("missions") or []),
            "bridge_hud": bridge_hud,
            "raw": raw,
            "summary_text": summary_text,
        }
        with self._lock:
            self.data = snap
            self.last_diff = diff
            self._save(snap)

        meta = self.get_meta()
        self.broker.publish("snapshot_updated", {**meta, "diff": diff})
        if diff.get("alerts"):
            self.broker.publish("passive_alerts", {"alerts": diff["alerts"], "diff": diff})
        return {"ok": True, "snapshot": meta, "diff": diff}

    @staticmethod
    def _build_bridge_hud(raw: dict[str, Any], diff: dict[str, Any] | None = None) -> dict[str, Any]:
        pl = raw.get("player") or {}
        pship = dict(pl.get("ship") or {})
        ships = raw.get("ships") or []
        stations = raw.get("stations") or []
        ksecs = raw.get("known_sectors") or []
        alerts = (diff or {}).get("alerts") or []
        inc = raw.get("recent_incidents") or []

        healthy = 0
        attacked_secs: set[str] = set()
        for s in ships:
            if float(s.get("hullpercent") or 100) >= 90.0:
                healthy += 1
            if s.get("last_attack"):
                if s.get("sectorid"):
                    attacked_secs.add(str(s["sectorid"]))
        readiness_pct = round((healthy / len(ships)) * 100) if ships else 100

        has_red = bool(
            attacked_secs
            or (diff or {}).get("lost_count")
            or any(str(a.get("priority") or "").lower() == "high" for a in alerts)
        )
        has_amber = bool(alerts or inc or (diff or {}).get("damaged_count"))
        alert_level = "red" if has_red else ("amber" if has_amber else "nominal")

        def _sec_rank(sec: dict[str, Any]) -> tuple[int, int, int]:
            is_own = 1 if sec.get("owner") == "player" else 0
            has_assets = 1 if (sec.get("own_ships", 0) or sec.get("own_stations", 0)) else 0
            is_atk = 1 if (sec.get("under_attack") or str(sec.get("id")) in attacked_secs) else 0
            return (-is_atk, -is_own, -has_assets)

        rel_by_id = {str(r.get("id") or "").lower(): r for r in (raw.get("relations") or []) if isinstance(r, dict)}
        ranked_secs = sorted(ksecs, key=_sec_rank)[:9]
        if ranked_secs:
            enriched: list[dict[str, Any]] = []
            for sec in ranked_secs:
                sc = dict(sec)
                ow = str(sc.get("owner") or "ownerless").lower()
                if sc.get("relation") is None and ow in rel_by_id:
                    sc["relation"] = rel_by_id[ow].get("rel")
                if not sc.get("owner_name") and ow in rel_by_id:
                    sc["owner_name"] = rel_by_id[ow].get("name")
                enriched.append(sc)
            ranked_secs = enriched
        elif ships or stations:
            seen_s: dict[str, dict[str, Any]] = {}
            for s in ships + stations:
                sn = s.get("sector") or "?"
                sid = str(s.get("sectorid") or sn)
                if sid not in seen_s:
                    seen_s[sid] = {
                        "id": sid,
                        "name": sn,
                        "owner": "unknown",
                        "own_ships": 0,
                        "own_stations": 0,
                        "satellites": 0,
                        "under_attack": sid in attacked_secs,
                    }
                if "hull_pct" in s or "idcode" in s and "storage" not in s:
                    seen_s[sid]["own_ships"] += 1
                else:
                    seen_s[sid]["own_stations"] += 1
            ranked_secs = list(seen_s.values())[:9]

        return {
            "player_ship": pship,
            "delta_money": int((diff or {}).get("delta_money") or 0),
            "readiness_pct": readiness_pct,
            "alert_level": alert_level,
            "known_sectors_count": len(ksecs),
            "owned_sectors_count": sum(1 for sec in ksecs if sec.get("owner") == "player"),
            "sector_map": ranked_secs,
        }

    def get_meta(self) -> dict[str, Any]:
        with self._lock:
            d = self.data
            diff = self.last_diff
        if not d:
            return {"has_snapshot": False}
        hud = d.get("bridge_hud")
        if not isinstance(hud, dict) and isinstance(d.get("raw"), dict):
            hud = self._build_bridge_hud(d["raw"], diff)
        return {
            "has_snapshot": True,
            "snapshot_id": d.get("snapshot_id"),
            "captured_at": d.get("captured_at"),
            "game_time": d.get("game_time"),
            "player_money": d.get("player_money", 0),
            "ships_count": d.get("ships_count", 0),
            "lasertowers_count": d.get("lasertowers_count", 0),
            "stations_count": d.get("stations_count", 0),
            "missions_count": d.get("missions_count", 0),
            "bridge_hud": hud or {},
        }

    def get_prompt_block(self) -> tuple[str | None, str | None]:
        with self._lock:
            d = self.data
        if not d:
            return None, None
        txt = str(d.get("summary_text") or "")
        if self.alert_store is not None:
            prof = self.alert_store.get_sensitivity_profile()
            pmeta = PROFILE_LABELS.get(prof) or PROFILE_LABELS["balanced"]
            snoozed = self.alert_store.get_snoozed()
            dyn_notes = [f"[PERFIL ACTUAL DEL DIRECTOR: {pmeta['name']} ({prof}) — {pmeta['desc']}]"]
            if snoozed:
                sn_txt = ", ".join(f"{it.get('target_name') or it.get('target_id')}" for it in snoozed[:8])
                dyn_notes.append(f"[ALERTAS ASUMIDAS/SILENCIADAS (NO REPETIR): {sn_txt}]")
            txt = "\n".join(dyn_notes) + "\n" + txt
        return d.get("snapshot_id"), txt


class AdvisorProcess:
    """Persistent Antigravity CLI stream-json process dedicated to one advisor."""

    def __init__(self, cfg: dict[str, Any], advisor_id: str):
        self.cfg = cfg
        self.advisor_id = advisor_id
        self._lock = threading.Lock()
        self.proc: subprocess.Popen | None = None
        self.proc_model: str | None = None
        self.proc_conv_id: str | None = None
        self.session_id: str | None = None
        self._line_queue: queue.Queue[dict[str, Any] | None] = queue.Queue()
        self._stderr_lines: deque[str] = deque(maxlen=25)

    def _drain_cli_error(self, timeout_s: float = 0.6) -> str:
        """Collects structured result.error or stderr lines if the CLI exits unexpectedly."""
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            try:
                ev = self._line_queue.get(timeout=0.08)
            except queue.Empty:
                if self._stderr_lines:
                    break
                continue
            if ev is None:
                break
            if ev.get("event") == "result":
                res = ev.get("result") or {}
                err = str(res.get("error") or "").strip()
                if err:
                    return err
        return " | ".join(list(self._stderr_lines)[-6:]).strip()

    def stop(self) -> None:
        with self._lock:
            proc = self.proc
            self.proc = None
            self.proc_conv_id = None
        if proc is not None:
            try:
                if proc.stdin:
                    proc.stdin.close()
            except Exception:
                pass
            kill_process_tree(proc.pid)

    def _ensure_process(
        self, model: str, conv_id: str | None, session_id: str
    ) -> subprocess.Popen:
        need_restart = (
            self.proc is None
            or self.proc.poll() is not None
            or self.proc_model != model
            or self.session_id != session_id
            or (conv_id != self.proc_conv_id)
        )
        if not need_restart and self.proc is not None:
            return self.proc

        self.stop()

        agy = resolve_agy_path(self.cfg)
        if not Path(agy).exists() and shutil.which(agy) is None:
            raise FileNotFoundError(
                f"No se encontró el ejecutable de Antigravity CLI (agy.exe) en: {agy}"
            )

        cmd = [
            agy,
            "--dangerously-skip-permissions",
            "--input-format",
            "stream-json",
            "--output-format",
            "stream-json",
            "--model",
            model,
        ]
        if not model.endswith(("-low", "-medium", "-high", "-xhigh")):
            cmd.extend(["--effort", "medium"])
        if conv_id:
            cmd.extend(["--conversation", conv_id])

        self._line_queue = queue.Queue()
        self._stderr_lines = deque(maxlen=25)
        child_env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("ANTIGRAVITY_", "AGY_REQUIRE_"))
        }
        proc = subprocess.Popen(
            cmd,
            cwd=str(WORKSPACE_DIR),
            env=child_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=CREATE_NO_WINDOW,
        )
        self.proc = proc
        self.proc_model = model
        self.proc_conv_id = conv_id
        self.session_id = session_id

        q_ref = self._line_queue
        err_buf = self._stderr_lines

        def _reader() -> None:
            try:
                assert proc.stdout is not None
                for raw in proc.stdout:
                    line = raw.strip()
                    if not line:
                        continue
                    try:
                        q_ref.put(json.loads(line))
                    except json.JSONDecodeError:
                        continue
            finally:
                q_ref.put(None)

        def _err_reader() -> None:
            try:
                assert proc.stderr is not None
                for raw in proc.stderr:
                    line = raw.strip()
                    if line:
                        err_buf.append(line)
            except Exception:
                pass

        threading.Thread(target=_reader, daemon=True).start()
        threading.Thread(target=_err_reader, daemon=True).start()
        return proc

    def run_turn(
        self,
        prompt: str,
        session_id: str,
        model: str,
        conv_id: str | None,
        on_init,
        on_delta,
        on_tool,
        cancel_event: threading.Event,
        system_prompt: str = "",
        history_messages: list[dict[str, str]] | None = None,
        advisor_name: str | None = None,
    ) -> dict[str, Any]:
        adv_label = str(advisor_name or self.advisor_id).strip() or self.advisor_id
        llm_cfg = self.cfg.get("llm") or {}
        provider = str(llm_cfg.get("provider") or "openai_compat").strip().lower()
        if provider != "antigravity_cli":
            self.stop()
            if provider == "custom_cli":
                return run_custom_cli_turn(
                    llm_cfg=llm_cfg,
                    model=model,
                    system_prompt=system_prompt,
                    history_messages=history_messages or [],
                    user_prompt=prompt,
                    on_delta=on_delta,
                    cancel_event=cancel_event,
                    cwd=WORKSPACE_DIR,
                )
            return stream_http_turn(
                provider=provider,
                llm_cfg=llm_cfg,
                model=model,
                system_prompt=system_prompt,
                history_messages=history_messages or [],
                user_prompt=prompt,
                on_delta=on_delta,
                cancel_event=cancel_event,
            )

        for attempt in range(2):
            made_progress = False
            proc = self._ensure_process(model, conv_id, session_id)
            payload = json.dumps(
                {"event": "user", "message": {"role": "user", "content": prompt}},
                ensure_ascii=False,
            )
            assert proc.stdin is not None
            try:
                proc.stdin.write(payload + "\n")
                proc.stdin.flush()
            except (BrokenPipeError, OSError) as exc:
                detail = self._drain_cli_error(timeout_s=0.6)
                rc = proc.poll()
                self.stop()
                msg = detail or str(exc)
                if attempt == 0 and not cancel_event.is_set():
                    time.sleep(0.25)
                    continue
                raise RuntimeError(
                    f"No se pudo enviar el turno a {adv_label} (código {rc}): {msg}"
                ) from exc

            text_parts: list[str] = []
            tools: list[dict[str, Any]] = []
            tool_map: dict[int, dict[str, Any]] = {}
            final_conv_id = conv_id

            try:
                while not cancel_event.is_set():
                    try:
                        ev = self._line_queue.get(timeout=0.3)
                    except queue.Empty:
                        if proc.poll() is not None:
                            detail = self._drain_cli_error(timeout_s=0.3)
                            rc = proc.returncode
                            self.stop()
                            suffix = f": {detail}" if detail else ""
                            raise RuntimeError(
                                f"El proceso de {adv_label} terminó inesperadamente (código {rc}){suffix}."
                            )
                        continue

                    if ev is None:
                        detail = self._drain_cli_error(timeout_s=0.2)
                        self.stop()
                        suffix = f": {detail}" if detail else ""
                        raise RuntimeError(f"El flujo de {adv_label} se cerró antes de completar el turno{suffix}.")

                    ev_type = ev.get("event")
                    if ev_type == "init":
                        cid = ev.get("conversation_id")
                        if cid:
                            final_conv_id = cid
                            self.proc_conv_id = cid
                            made_progress = True
                            on_init(cid, (ev.get("init") or {}).get("model"))
                    elif ev_type == "step_update":
                        su = ev.get("step_update") or {}
                        stype = su.get("step_type")
                        state = su.get("state")
                        idx = su.get("step_index")
                        if stype == "agent_response":
                            delta = su.get("text_delta") or ""
                            if delta:
                                made_progress = True
                                text_parts.append(delta)
                                on_delta(delta)
                        elif stype == "tool":
                            made_progress = True
                            tool_name = su.get("tool_name") or "tool"
                            tinfo = su.get("tool_info") or {}
                            params = tinfo.get("parameters") or {}
                            display_name = tool_name
                            if tool_name == "call_mcp_tool" and params.get("ToolName"):
                                display_name = f"{params.get('ServerName', 'mcp')}:{params.get('ToolName')}"
                            elif tool_name == "read_file" and params.get("Path"):
                                display_name = f"read_file ({Path(str(params['Path'])).name})"
                            entry = {
                                "step_index": idx,
                                "tool_name": tool_name,
                                "display_name": display_name,
                                "state": state,
                                "duration_seconds": su.get("duration_seconds"),
                            }
                            if idx is not None and idx in tool_map:
                                tool_map[idx].update(entry)
                            else:
                                tools.append(entry)
                                if idx is not None:
                                    tool_map[idx] = entry
                            on_tool(entry)
                    elif ev_type == "result":
                        res = ev.get("result") or {}
                        status = res.get("status", "SUCCESS")
                        cid = res.get("conversation_id") or final_conv_id
                        if cid:
                            self.proc_conv_id = cid
                        if status != "SUCCESS" or res.get("error"):
                            if proc.poll() is not None:
                                self.stop()
                            raise RuntimeError(res.get("error") or f"Estado {status}")
                        full_text = (res.get("response") or "".join(text_parts)).strip()
                        return {
                            "response": full_text,
                            "conversation_id": cid,
                            "tools": tools,
                            "duration_seconds": res.get("duration_seconds"),
                            "usage": res.get("usage"),
                            "model": model,
                        }
                raise InterruptedError("Turno interrumpido por el Director.")
            except RuntimeError:
                if attempt == 0 and not made_progress and not cancel_event.is_set():
                    self.stop()
                    time.sleep(0.25)
                    continue
                raise


class CouncilCoordinator:
    """Orchestrates single-read dossier + ordered multi-advisor turns & rebuttals."""

    def __init__(
        self,
        broker: EventBroker,
        store: SessionStore,
        roster: RosterManager,
        reports: ReportArchive,
        cfg: dict[str, Any],
        snapshots: SnapshotManager | None = None,
        campaign: CampaignMemoryStore | None = None,
        fleet_plans: FleetPlansStore | None = None,
    ):
        self.broker = broker
        self.store = store
        self.roster = roster
        self.reports = reports
        self.cfg = cfg
        self.snapshots = snapshots
        self.campaign = campaign
        self.fleet_plans = fleet_plans
        self._lock = threading.Lock()
        self.workers: dict[str, AdvisorProcess] = {}
        self.busy = False
        self.active_advisor_id: str | None = None
        self.cancel_event = threading.Event()
        self.delib_stop_event = threading.Event()
        self.internal_cancel_event = threading.Event()
        self.deliberation_phase: str | None = None
        self.active_deliberation: dict[str, Any] | None = None
        self._active_write_scopes: set[str] = set()

    def update_config(self, cfg: dict[str, Any]) -> None:
        with self._lock:
            self.cfg = cfg
            for w in self.workers.values():
                w.cfg = cfg

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            return {
                "busy": self.busy,
                "active_advisor_id": self.active_advisor_id,
                "deliberation_phase": self.deliberation_phase,
                "active_deliberation": json.loads(json.dumps(self.active_deliberation)) if self.active_deliberation else None,
                "workers_alive": [
                    aid for aid, w in self.workers.items() if w.proc and w.proc.poll() is None
                ],
            }

    def stop_all_processes(self) -> None:
        with self._lock:
            self.cancel_event.set()
            self.delib_stop_event.set()
            self.internal_cancel_event.set()
            workers = list(self.workers.values())
            self.workers.clear()
            self.busy = False
            self.active_advisor_id = None
            self.deliberation_phase = None
            self.active_deliberation = None
        for w in workers:
            w.stop()

    def _get_worker(self, advisor_id: str) -> AdvisorProcess:
        with self._lock:
            if advisor_id not in self.workers:
                self.workers[advisor_id] = AdvisorProcess(self.cfg, advisor_id)
            return self.workers[advisor_id]

    @staticmethod
    def _match_advisor_token(token: str, active_advisors: list[dict[str, Any]]) -> dict[str, Any] | None:
        tok = token.strip().lower()
        if not tok:
            return None
        for a in active_advisors:
            name_parts = [p.lower() for p in re.split(r"\s+", a["name"].strip()) if p]
            clean_parts = [p.split("'")[0] for p in name_parts]
            if tok in (
                [a["id"].lower(), a.get("short_tag", "").lower()]
                + name_parts
                + clean_parts
            ):
                return a
        return None

    def _resolve_target_advisors(
        self,
        text: str,
        explicit_target: str | None,
        explicit_targets: list[str] | None,
        active_advisors: list[dict[str, Any]],
    ) -> tuple[dict[str, Any] | None, list[dict[str, Any]], str]:
        if explicit_target and explicit_target != "council":
            found = next((a for a in active_advisors if a["id"] == explicit_target), None)
            if found:
                return found, [found], text

        # Check leading @Mention1 @Mention2 ... <prompt>
        raw_s = text.strip()
        m_block = re.match(r"^((?:@[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9_'_-]+[\s,;]*)+)([\s\S]+)$", raw_s)
        if m_block:
            head, rest = m_block.group(1), m_block.group(2).strip()
            tokens = re.findall(r"@([A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9_'_-]+)", head)
            matched: list[dict[str, Any]] = []
            seen_ids: set[str] = set()
            all_matched = bool(tokens)
            for tok in tokens:
                adv = self._match_advisor_token(tok, active_advisors)
                if adv is None:
                    all_matched = False
                    break
                if adv["id"] not in seen_ids:
                    seen_ids.add(adv["id"])
                    matched.append(adv)
            if all_matched and matched and rest:
                if len(matched) == 1:
                    return matched[0], matched, rest
                return None, matched, rest

        if isinstance(explicit_targets, list) and explicit_targets:
            wanted = [str(x).strip() for x in explicit_targets if str(x).strip()]
            matched = [a for a in active_advisors if a["id"] in wanted]
            if matched:
                if len(matched) == 1:
                    return matched[0], matched, text
                return None, matched, text
            return active_advisors[0], [active_advisors[0]], text

        return None, list(active_advisors), text

    def _resolve_target_advisor(
        self, text: str, explicit_target: str | None, active_advisors: list[dict[str, Any]]
    ) -> tuple[dict[str, Any] | None, str]:
        direct, _, prompt = self._resolve_target_advisors(text, explicit_target, None, active_advisors)
        return direct, prompt

    @staticmethod
    def _parse_intervention(raw_text: str) -> tuple[bool, str | None, str, str]:
        """Returns (is_pass, interrupts_target, clean_text, dossier_text)."""
        text = raw_text.strip()
        if not text or re.fullmatch(r"\[?PASO\]?\.?", text, flags=re.IGNORECASE):
            return True, None, "", ""

        dossier = ""
        dossier_split = re.split(r"\n?---DOSSIER---\s*\n?", text, maxsplit=1)
        if len(dossier_split) == 2:
            text = dossier_split[0].strip()
            dossier = dossier_split[1].strip()

        interrupts: str | None = None
        m = re.match(r"^\[INTERRUMPO\s+A\s+([^\]]+)\]\s*(.*)$", text, flags=re.IGNORECASE | re.DOTALL)
        if m:
            interrupts = m.group(1).strip()
            text = m.group(2).strip()

        if not text:
            return True, None, "", dossier
        return False, interrupts, text, dossier

    _CAMPAIGN_HINT_RE = re.compile(
        r"\b(?:objetivos?|misi[oó]n(?:es)?|tareas?|checklist|bit[aá]coras?|campa[nñ]a|apunta\w*|anota\w*|a[nñ]ad\w*|agreg\w*|completa\w*|marc\w*|progreso|prioriz\w*|quit\w*|borr\w*|elimin\w*|lista)\b",
        re.IGNORECASE,
    )
    _WRITE_CHRONICLE_RE = re.compile(
        r"(?:\[(?:BIT[AÁ]CORA)\b"
        r"|\b(?:apunt\w*|anot\w*|a[nñ]ad\w*|agreg\w*|registr\w*|guard\w*|escrib\w*|incluy\w*|pon\w*|fij\w*|document\w*|actualiz\w*|borr\w*|elimin\w*|quit\w*|deja\w*\s+constancia)\b[^.!?\n]{0,65}\b(?:bit[aá]cora|cr[oó]nica|diario\s+de\s+campa[nñ]a)\b"
        r"|\b(?:bit[aá]cora|cr[oó]nica|diario\s+de\s+campa[nñ]a)\b[^.!?\n]{0,45}\b(?:apunt\w*|anot\w*|a[nñ]ad\w*|agreg\w*|registr\w*|guard\w*|escrib\w*|incluy\w*|actualiz\w*|borr\w*|elimin\w*|quit\w*))",
        re.IGNORECASE,
    )
    _WRITE_MISSIONS_RE = re.compile(
        r"(?:\[(?:OBJETIVO(?:_NUEVO|_ACTUALIZAR|_COMPLETAR|_ELIMINAR|_PRINCIPAL)?|ACTUALIZAR_OBJETIVO|COMPLETAR_OBJETIVO|ELIMINAR_OBJETIVO|QUITAR_OBJETIVO|BORRAR_OBJETIVO|MISI[OÓ]N|TAREA|CHECKLIST|COMPLETAR(?:_TAREA)?|(?:QUITAR|ELIMINAR|BORRAR)_TAREA)\b"
        r"|\b(?:crea\w*|haz\w*|a[nñ]ad\w*|agreg\w*|apunt\w*|anot\w*|registr\w*|guard\w*|fij\w*|establec\w*|defin\w*|actualiz\w*|cambi\w*|modific\w*|prioriz\w*|complet\w*|marc\w*|cerr\w*|tach\w*|borr\w*|elimin\w*|quit\w*|desglos\w*)\s+(?:(?:esta|este|ese|esa|estos|estas|un|una|unos|unas|el|la|los|las|nuevo|nueva|nuevos|nuevas|como|en|al|directamente|su|mi)\s+){0,4}(?:misi[oó]n(?:es)?|objetivo(?:s)?(?:\s+principal)?|tarea(?:s)?|checklist|centro\s+de\s+misiones)\b"
        r"|\b(?:misi[oó]n(?:es)?|objetivo(?:s)?(?:\s+principal)?|tarea(?:s)?|checklist)\b[^.!?\n]{0,35}\b(?:crea\w*|a[nñ]ad\w*|agreg\w*|apunt\w*|anot\w*|registr\w*|guard\w*|complet\w*|marc\w*|borr\w*|elimin\w*|quit\w*|actualiz\w*)\b)",
        re.IGNORECASE,
    )
    _WRITE_TEMPLATES_RE = re.compile(
        r"(?:\[(?:PLANTILLA(?:_NAVE)?|CREAR_PLANTILLA|(?:BORRAR|ELIMINAR)_PLANTILLA|PLAN_FLOTA|PROYECTO_FLOTA|PLAN_COMPRAS)\b"
        r"|\b(?:crea\w*|haz\w*|arm\w*|a[nñ]ad\w*|agreg\w*|guard\w*|registr\w*|dise[nñ]\w*|extra\w*|gener\w*|defin\w*|borr\w*|elimin\w*|quit\w*|actualiz\w*|modific\w*)\s+(?:(?:esta|este|ese|esa|estos|estas|un|una|unos|unas|el|la|los|las|nueva?s?|como|en|directamente|su|mi)\s+){0,4}(?:plantilla(?:s)?(?:\s+de\s+naves?)?|plan(?:es)?\s+de\s+(?:flota|compras)|proyecto(?:s)?\s+de\s+flota)\b"
        r"|\b(?:plantilla(?:s)?(?:\s+de\s+naves?)?|plan(?:es)?\s+de\s+(?:flota|compras)|proyecto(?:s)?\s+de\s+flota)\b[^.!?\n]{0,35}\b(?:crea\w*|guard\w*|borr\w*|elimin\w*|a[nñ]ad\w*|dise[nñ]\w*|extra\w*)\b)",
        re.IGNORECASE,
    )

    @classmethod
    def _detect_explicit_write_scopes(cls, user_prompt: str) -> set[str]:
        """Returns which app-write scopes ('missions', 'chronicle', 'templates') the user explicitly requested."""
        txt = str(user_prompt or "").strip()
        if not txt:
            return set()
        scopes: set[str] = set()
        if cls._WRITE_CHRONICLE_RE.search(txt):
            scopes.add("chronicle")
        if cls._WRITE_MISSIONS_RE.search(txt):
            scopes.add("missions")
        if cls._WRITE_TEMPLATES_RE.search(txt):
            scopes.add("templates")
        return scopes
    _CAMPAIGN_TAG_RE = re.compile(
        r"`?\[(OBJETIVO_NUEVO|OBJETIVO_ACTUALIZAR|ACTUALIZAR_OBJETIVO|OBJETIVO_COMPLETAR|COMPLETAR_OBJETIVO|OBJETIVO_ELIMINAR|ELIMINAR_OBJETIVO|QUITAR_OBJETIVO|BORRAR_OBJETIVO|OBJETIVO_PRINCIPAL|OBJETIVO|MISI[OÓ]N|TAREA|CHECKLIST|COMPLETAR_TAREA|COMPLETAR|QUITAR_TAREA|ELIMINAR_TAREA|BORRAR_TAREA|BIT[AÁ]CORA)\s*:\s*([^\]\n]+)\]`?",
        re.IGNORECASE,
    )
    _FLEET_PLAN_TAG_RE = re.compile(
        r"`?\[(PLANTILLA_NAVE|CREAR_PLANTILLA|PLANTILLA|BORRAR_PLANTILLA|ELIMINAR_PLANTILLA|PLAN_FLOTA|PROYECTO_FLOTA|PLAN_COMPRAS)\s*:\s*([^\]\n]+)\]`?",
        re.IGNORECASE,
    )
    _VOTO_TAG_RE = re.compile(
        r"`?\[VOTO\s*:\s*(A_FAVOR|A FAVOR|RESERVA|CON RESERVAS|EN_CONTRA|EN CONTRA)\s*(?:[-—:|]\s*([^\]\n]+))?\]`?",
        re.IGNORECASE,
    )

    @staticmethod
    def _parse_campaign_tag_payload(raw_val: str) -> tuple[str, dict[str, str]]:
        parts = [p.strip() for p in str(raw_val or "").split("|") if p.strip()]
        if not parts:
            return "", {}
        head = parts[0]
        params: dict[str, str] = {}
        extra_text: list[str] = []
        for p in parts[1:]:
            if "=" in p:
                k, v = p.split("=", 1)
                norm_k = (
                    k.strip()
                    .lower()
                    .replace("á", "a")
                    .replace("é", "e")
                    .replace("í", "i")
                    .replace("ó", "o")
                    .replace("ú", "u")
                )
                params[norm_k] = v.strip()
            else:
                extra_text.append(p)
        if extra_text:
            head = " | ".join([head] + extra_text)
        return head.strip(), params

    def _campaign_directive(
        self,
        sid: str,
        advisor_id: str,
        existing_cid: str | None,
        want_campaign_refresh: bool,
    ) -> tuple[str, int | None]:
        if self.campaign is None:
            return "", None
        cur_rev = self.campaign.get_revision()
        if not existing_cid:
            # First-turn header already includes full build_prompt_context()
            return "", cur_rev
        seen_rev = self.store.get_advisor_campaign_rev(sid, advisor_id)
        if seen_rev != cur_rev or want_campaign_refresh:
            return self.campaign.build_prompt_context(), cur_rev
        return "", None

    def _apply_campaign_directives(
        self,
        text: str,
        adv: dict[str, Any],
        allowed_scopes: set[str] | None = None,
    ) -> tuple[str, list[str]]:
        if not text or (self.campaign is None and self.fleet_plans is None):
            return text, []
        scopes = allowed_scopes if allowed_scopes is not None else getattr(self, "_active_write_scopes", set())
        adv_name = str(adv.get("name") or "Consejo")
        tasks_to_add: list[dict[str, Any]] = []
        complete_task_queries: list[str] = []
        delete_task_queries: list[str] = []
        new_goals: list[tuple[str, dict[str, str], bool]] = []
        update_goals: list[tuple[str, dict[str, str]]] = []
        complete_goals: list[str] = []
        delete_goals: list[str] = []
        chronicle_notes: list[tuple[str, dict[str, str]]] = []
        found_any = False

        if self.campaign is not None:
            for m in self._CAMPAIGN_TAG_RE.finditer(text):
                found_any = True
                tag = (
                    m.group(1)
                    .upper()
                    .replace("Á", "A")
                    .replace("Ó", "O")
                )
                head, params = self._parse_campaign_tag_payload(m.group(2))
                if not head:
                    continue
                if tag == "BITACORA":
                    if "chronicle" in scopes:
                        chronicle_notes.append((head, params))
                    continue
                if "missions" not in scopes:
                    continue
                if tag in ("TAREA", "CHECKLIST"):
                    tasks_to_add.append({
                        "text": head,
                        "goal_id": params.get("objetivo") or params.get("mision") or params.get("goal") or "",
                        "priority": params.get("prioridad") or "normal",
                        "seat": params.get("area") or params.get("ambito") or params.get("sillon") or "",
                    })
                elif tag in ("COMPLETAR_TAREA", "COMPLETAR"):
                    complete_task_queries.append(head)
                elif tag in ("QUITAR_TAREA", "ELIMINAR_TAREA", "BORRAR_TAREA"):
                    delete_task_queries.append(head)
                elif tag in ("OBJETIVO_NUEVO", "MISION"):
                    is_prim = params.get("principal", "").lower() in ("si", "sí", "true", "1", "yes")
                    new_goals.append((head, params, is_prim))
                elif tag in ("OBJETIVO", "OBJETIVO_PRINCIPAL"):
                    if params:
                        new_goals.append((head, params, True))
                    else:
                        # If an existing goal matches, promote it to primary; else create primary goal
                        _, existing_goal = self.campaign.set_primary_objective(head)
                        if existing_goal is None:
                            new_goals.append((head, {}, True))
                        else:
                            update_goals.append((existing_goal["id"], {"__already_primary": "1"}))
                elif tag in ("OBJETIVO_ACTUALIZAR", "ACTUALIZAR_OBJETIVO"):
                    update_goals.append((head, params))
                elif tag in ("OBJETIVO_COMPLETAR", "COMPLETAR_OBJETIVO"):
                    complete_goals.append(head)
                elif tag in ("OBJETIVO_ELIMINAR", "ELIMINAR_OBJETIVO", "QUITAR_OBJETIVO", "BORRAR_OBJETIVO"):
                    delete_goals.append(head)

        new_templates: list[tuple[str, dict[str, str]]] = []
        del_templates: list[str] = []
        new_fleet_plans: list[tuple[str, dict[str, str]]] = []
        if self.fleet_plans is not None:
            for m in self._FLEET_PLAN_TAG_RE.finditer(text):
                found_any = True
                if "templates" not in scopes:
                    continue
                tag = m.group(1).upper()
                head, params = self._parse_campaign_tag_payload(m.group(2))
                if not head:
                    continue
                if tag in ("PLANTILLA_NAVE", "CREAR_PLANTILLA", "PLANTILLA"):
                    new_templates.append((head, params))
                elif tag in ("BORRAR_PLANTILLA", "ELIMINAR_PLANTILLA"):
                    del_templates.append(head)
                elif tag in ("PLAN_FLOTA", "PROYECTO_FLOTA", "PLAN_COMPRAS"):
                    new_fleet_plans.append((head, params))

        if not found_any:
            return text, []

        applied: list[str] = []
        for title, params, is_prim in new_goals:
            try:
                _, created = self.campaign.add_objective(
                    title=title,
                    description=params.get("desc") or params.get("descripcion") or "",
                    status=params.get("estado") or "active",
                    priority=params.get("prioridad") or ("critical" if is_prim else "high"),
                    horizon=params.get("plazo") or params.get("horizonte") or "medium",
                    seat=params.get("ambito") or params.get("area") or "COUNCIL",
                    is_primary=is_prim,
                    progress=int(float(params["progreso"].rstrip("%"))) if params.get("progreso") else 0,
                    notes=params.get("nota") or params.get("notas") or "",
                    tags=params.get("tags") or params.get("etiquetas") or None,
                )
                applied.append(f"+Objetivo: {created['title'][:40]}")
            except Exception:
                pass

        for target_q, params in update_goals:
            if params.get("__already_primary"):
                applied.append("Objetivo principal fijado")
                continue
            prog_val: int | None = None
            if params.get("progreso"):
                try:
                    prog_val = int(float(params["progreso"].rstrip("%")))
                except Exception:
                    prog_val = None
            is_prim_val = None
            if "principal" in params:
                is_prim_val = params["principal"].lower() in ("si", "sí", "true", "1", "yes")
            _, updated = self.campaign.update_objective(
                target_q,
                title=params.get("titulo") or None,
                description=params.get("desc") or params.get("descripcion") or None,
                status=params.get("estado") or None,
                priority=params.get("prioridad") or None,
                horizon=params.get("plazo") or params.get("horizonte") or None,
                seat=params.get("ambito") or params.get("area") or None,
                is_primary=is_prim_val,
                progress=prog_val,
                notes=params.get("nota") or params.get("notas") or None,
                tags=params.get("tags") or params.get("etiquetas") or None,
            )
            if updated is not None:
                applied.append(f"Actualizado: {updated['title'][:36]}")

        for q in complete_goals:
            _, done_g = self.campaign.update_objective(q, status="completed", progress=100)
            if done_g is not None:
                applied.append(f"Completado: {done_g['title'][:36]}")

        for q in delete_goals:
            _, del_g = self.campaign.delete_objective(q)
            if del_g is not None:
                applied.append(f"-Objetivo: {del_g['title'][:36]}")

        if tasks_to_add:
            before = len(self.campaign.get_state().get("checklist") or [])
            after_state = self.campaign.add_checklist_items(tasks_to_add, source=adv_name)
            added_n = max(len(after_state.get("checklist") or []) - before, len(tasks_to_add))
            applied.append(f"+{added_n} tarea" + ("s" if added_n != 1 else ""))

        for q in complete_task_queries:
            _, matched = self.campaign.complete_checklist_by_query(q)
            if matched:
                applied.append(f"{len(matched)} tarea" + ("s" if len(matched) != 1 else "") + " hecha" + ("s" if len(matched) != 1 else ""))

        for q in delete_task_queries:
            _, removed = self.campaign.delete_checklist_by_query(q)
            if removed:
                applied.append(f"-{len(removed)} tarea" + ("s" if len(removed) != 1 else ""))

        for note, params in chronicle_notes:
            try:
                self.campaign.add_chronicle(
                    note,
                    author=adv_name,
                    goal_id=params.get("objetivo") or params.get("mision") or None,
                    category=params.get("categoria") or "acuerdo",
                )
                applied.append("+1 bitácora")
            except Exception:
                pass

        fp_applied: list[str] = []
        if self.fleet_plans is not None:
            for tname, params in new_templates:
                try:
                    saved_t, created_new = self.fleet_plans.upsert_template_by_name({
                        "name": tname,
                        "category": params.get("categoria") or params.get("clase") or "M",
                        "ship_model": params.get("modelo") or params.get("nave") or params.get("chasis") or tname,
                        "ship_macro": params.get("macro") or "",
                        "purpose": params.get("proposito") or params.get("rol") or "Multipropósito",
                        "propulsion": params.get("propulsion") or params.get("escudos") or params.get("motores") or "",
                        "weapons": params.get("armas") or params.get("armamento") or params.get("torretas") or "",
                        "consumables": params.get("consumibles") or params.get("drones") or params.get("misiles") or "",
                        "notes": params.get("nota") or params.get("notas") or "",
                    })
                    fp_applied.append(f"{'+' if created_new else '↻'}Plantilla: {saved_t['name'][:36]}")
                except Exception:
                    pass
            for q in del_templates:
                rem = self.fleet_plans.delete_template_by_query(q)
                if rem is not None:
                    fp_applied.append(f"-Plantilla: {rem['name'][:36]}")
            for pname, params in new_fleet_plans:
                try:
                    saved_p = self.fleet_plans.add_build_plan_from_tag(pname, params)
                    fp_applied.append(f"+Plan flota: {saved_p['name'][:36]}")
                except Exception:
                    pass

        cleaned = self._CAMPAIGN_TAG_RE.sub("", text)
        cleaned = self._FLEET_PLAN_TAG_RE.sub("", cleaned)
        cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

        campaign_only_applied = list(applied)
        applied.extend(fp_applied)

        if campaign_only_applied and self.campaign is not None:
            self.broker.publish(
                "campaign_updated",
                {
                    "campaign": self.campaign.get_state(),
                    "actions": campaign_only_applied,
                    "advisor_name": adv_name,
                },
            )
        if fp_applied and self.fleet_plans is not None:
            self.broker.publish(
                "fleet_plans_updated",
                {
                    "fleet_plans": self.fleet_plans.get_state(),
                    "actions": fp_applied,
                    "advisor_name": adv_name,
                },
            )
        return cleaned, applied

    @staticmethod
    def _seat_scope_rule(adv: dict[str, Any]) -> str:
        """Returns strict non-overlapping responsibilities for an advisor seat."""
        tag = str(adv.get("short_tag") or "").strip().upper()
        role = str(adv.get("role") or "").lower()
        if "GUERRA" in tag or "CORSARI" in tag or "MILITAR" in tag or "guerra" in role or "defensa" in role or "caza" in role or "escolta" in role:
            return (
                "ÚNICAMENTE combate, amenazas hostiles, escoltas, armamento, bajas y cobertura táctica de sectores calientes. "
                "PROHIBIDO opinar sobre liquidez, rutas comerciales rutinarias o diseño de estaciones."
            )
        if "COMERCIO" in tag or "SINDICATO" in tag or "comercio" in role or "arbitraje" in role or "miner" in role or "liquidez" in role:
            return (
                "ÚNICAMENTE liquidez, márgenes, mercados, minería y bloqueos logísticos sistémicos (nunca cargueros sueltos en espera normal). "
                "PROHIBIDO opinar sobre doctrina militar, amenazas Xenon o planos/módulos de estaciones."
            )
        if "EXPANSI" in tag or "ASTILLERO" in tag or "I+D" in tag or "CIENCIA" in tag or "DROIDE" in tag or "arquitect" in role or "astillero" in role or "estacion" in role:
            return (
                "ÚNICAMENTE estaciones, planos/módulos, almacenes e investigación I+D del Cuartel General. "
                "PROHIBIDO opinar sobre combate, diplomacia o comercio rutinario."
            )
        if adv.get("is_lead") or "INTEL" in tag or "inteligencia" in role or "diplom" in role:
            return (
                "ÚNICAMENTE diplomacia, facciones, misiones activas, visión política y síntesis estratégica global. "
                "PROHIBIDO evaluar combate/escoltas, liquidez/rutas comerciales o módulos/I+D de estaciones en tu locución (deja eso a tus colegas; pon datos solo en ---DOSSIER---)."
            )
        spec = str(adv.get("role") or adv.get("short_tag") or "tu área asignada").strip()
        return (
            f"ÚNICAMENTE asuntos propios de tu especialidad ({spec}), aportando análisis y propuestas diferenciadas "
            "sin repetir ni invadir las competencias de los demás sillones."
        )

    @staticmethod
    def _advisor_speech_rule(adv: dict[str, Any]) -> str:
        """Returns optional character speech-cadence instructions configured on an advisor."""
        st = str(adv.get("speech_style") or "").strip()
        return f"[CADENCIA Y HABLA DEL PERSONAJE]: {st}\n" if st else ""

    def _build_lead_council_note(
        self,
        specialists: list[dict[str, Any]],
        telemetry_mode: str,
        response_format: str,
        is_first_turn: bool,
        lead: dict[str, Any] | None = None,
    ) -> str:
        sp_desc = ", ".join(f"{s['name']} ({s.get('short_tag', s['role'])})" for s in specialists)
        style_note = (
            "Responde en 1 párrafo corto (máx. 3-4 frases)"
            if response_format != "report"
            else "Redacta un informe escrito estructurado solo sobre tu área (tablas/listas)"
        )
        tool_note = (
            ""
            if is_first_turn
            else (
                "No ejecutes herramientas x4_*; usa el snapshot en caché y tu historial. "
                if telemetry_mode == "cache"
                else "Si hace falta algún dato adicional ausente del snapshot, agrupa la lectura en 1 llamada Lua. "
            )
        )
        lead_scope = (
            self._seat_scope_rule(lead)
            if lead is not None
            else "ÚNICAMENTE estrategia global, diplomacia, facciones y misiones (deja combate, comercio y estaciones a tus colegas; pon datos solo en ---DOSSIER---)."
        )
        lead_speech = self._advisor_speech_rule(lead) if (lead is not None and not is_first_turn) else ""
        return (
            f"[Portavoz de Apertura de la Mesa: {tool_note}{style_note} y añade al final `---DOSSIER---` con datos factuales compactos para tus colegas.\n"
            f"Especialistas detrás de ti en esta consulta: {sp_desc}.\n"
            f"NO INVADAS SUS ÁREAS: {lead_scope}\n"
            f"{lead_speech}"
            "PRESUPUESTO DE SEÑAL Y NATURALIDAD: Evita recitar contadores crudos y NO fuerces listas ni esquemas de '3 fases/etapas/puntos' si no se han pedido; prioriza la decisión o lectura clave de tu área con el estilo propio de tu perfil.\n"
            "CRITERIO REALISTA Y RESPETO: Sé honesto pero constructivo (sin adulación vacía ni oposiciones gratuitas). Si el Director da una justificación coherente o asume un coste/objetivo concreto, acepta su decisión y céntrate en viabilizarla; solo objeta si hay un error matemático claro o un riesgo grave no advertido.]\n"
        )

    def _get_provider(self) -> str:
        return str((self.cfg.get("llm") or {}).get("provider") or "openai_compat").strip().lower()

    def _load_campaign_profile_block(self) -> tuple[str, str]:
        """Loads per-universe campaign/player protocol (partida.md + active org identity)."""
        univ = str(self.cfg.get("universe") or "vanilla").strip().lower()
        spec = get_profile_spec(univ)
        rel_path = str(spec.get("campaign_profile_rel") or f"{spec['council_rel_dir']}/partida.md")
        org_map = self.cfg.get("org_identity") if isinstance(self.cfg.get("org_identity"), dict) else {}
        org_entry = org_map.get(spec["id"]) if isinstance(org_map.get(spec["id"]), dict) else {}
        org_name = str(org_entry.get("org_name") or "").strip()
        council_name = str(org_entry.get("council_name") or "").strip()

        profile_txt = ""
        p = (WORKSPACE_DIR / rel_path).resolve()
        if str(p).startswith(str(WORKSPACE_DIR.resolve())) and p.is_file():
            try:
                profile_txt = p.read_text(encoding="utf-8").strip()
            except Exception:
                profile_txt = ""

        lines: list[str] = []
        if org_name or council_name:
            lines.append(
                f"Identidad activa configurada en la app: Organización = {org_name or '(sin definir)'} | Mesa del Consejo = {council_name or '(sin definir)'}."
            )
        if profile_txt:
            lines.append(profile_txt)
        if not lines:
            return "", rel_path
        block = (
            "[CONTEXTO DE PARTIDA Y PROTOCOLO CON EL JUGADOR — PREVALECE SOBRE NOMBRES DE COMPAÑÍA Y TRATAMIENTO]\n"
            + "\n\n".join(lines)
            + "\n\n"
        )
        return block, rel_path

    def _build_advisor_system_prompt(self, adv: dict[str, Any]) -> str:
        """Builds full self-contained system prompt (skill + campaign protocol + personality) for HTTP/CLI providers."""
        skill_path = WORKSPACE_DIR / ".agents" / "skills" / "x4-intel-advisor" / "SKILL.md"
        skill_txt = ""
        if skill_path.is_file():
            try:
                skill_txt = skill_path.read_text(encoding="utf-8")
            except Exception:
                pass
        pers_rel = str(adv.get("personality_file") or "").strip()
        pers_txt = ""
        if pers_rel:
            p = (WORKSPACE_DIR / pers_rel).resolve()
            if not p.is_file() and not pers_rel.replace("\\", "/").startswith("data/"):
                alt = (DATA_ROOT / pers_rel).resolve()
                if str(alt).startswith(str(DATA_ROOT.resolve())) and alt.is_file():
                    p = alt
            if str(p).startswith(str(WORKSPACE_DIR.resolve())) and p.is_file():
                try:
                    pers_txt = p.read_text(encoding="utf-8")
                except Exception:
                    pass
        scope_rule = self._seat_scope_rule(adv)
        speech_rule = self._advisor_speech_rule(adv)
        campaign_profile_block, _ = self._load_campaign_profile_block()
        return (
            f"Eres {adv.get('name', 'Consejero')} ({adv.get('role', 'Asesor')}) en X4 Council Prototype.\n"
            f"PERÍMETRO ESTRICTO DE TU SILLÓN: {scope_rule}\n"
            f"{speech_rule}"
            "Opera SIEMPRE en modo SOLO LECTURA: usa exclusivamente los datos del snapshot/dossier adjuntos (no tienes acceso de escritura ni consola en el juego).\n\n"
            + (f"=== REGLAS OPERATIVAS ===\n{skill_txt.strip()}\n\n" if skill_txt.strip() else "")
            + (f"=== CONTEXTO DE PARTIDA Y TRATO AL JUGADOR ===\n{campaign_profile_block.strip()}\n\n" if campaign_profile_block.strip() else "")
            + (f"=== TU PERFIL DE PERSONALIDAD ===\n{pers_txt.strip()}\n" if pers_txt.strip() else "")
        )

    def _build_first_turn_header(
        self,
        adv: dict[str, Any],
        is_council_first: bool,
        response_format: str = "voice",
        specialists: list[dict[str, Any]] | None = None,
        telemetry_mode: str = "cache",
    ) -> str:
        provider = self._get_provider()
        pfile = adv.get("personality_file", "data/consejeros/intel.md")
        scope_rule = self._seat_scope_rule(adv)
        speech_rule = self._advisor_speech_rule(adv)
        tts_rule = (
            "en modo SOLO LECTURA sin abreviaturas ni acotaciones escénicas en tercera persona para voz neuronal."
            if response_format != "report"
            else "en modo SOLO LECTURA y FORMATO DE INFORME ESCRITO."
        )
        universe_note = (
            "[Universo activo: Mod Star Wars Interworlds (SWI) — interpreta sectores, facciones, naves, mercancías y armas en clave Star Wars según los datos reales leídos del juego.]\n"
            if str(self.cfg.get("universe") or "vanilla").lower() == "swi"
            else ""
        )
        campaign_ctx = self.campaign.build_prompt_context() if self.campaign else ""
        fleet_plans_ctx = self.fleet_plans.build_prompt_context() if self.fleet_plans else ""
        campaign_profile_block, campaign_profile_rel = self._load_campaign_profile_block()
        if provider == "antigravity_cli":
            role_line = (
                f"[Directiva de rol: Activa la skill x4-intel-advisor (.agents/skills/x4-intel-advisor/SKILL.md), "
                f"lee obligatoriamente tu archivo de personalidad \"{pfile}\" con read_file antes de responder, "
                f"respeta el protocolo de partida ({campaign_profile_rel}) adjunto abajo, y opera {tts_rule}]\n"
            )
        else:
            role_line = (
                f"[Directiva de rol: Actúa fielmente como {adv.get('name', 'Consejero')} ({adv.get('role', 'Asesor')}) "
                f"siguiendo tu perfil del sistema y el protocolo de partida, y opera {tts_rule}]\n"
            )
        base = (
            role_line
            + f"[PERÍMETRO ESTRICTO DE TU SILLÓN: {scope_rule}]\n"
            + speech_rule
            + "[CRITERIO PRAGMÁTICO Y PROPORCIONAL: Evita halagos vacíos ('excelente idea'), pero PROHIBIDO llevar la contraria por sistema. "
            "Cuando el Director dé una justificación clara, preferencia o coste asumido (rol, reputación, gusto o prioridad), ACEPTA la premisa y ayuda a ejecutarla/optimizarla sin cuestionarla ni buscar pegas menores. "
            "Solo objeta con cifras si detectas un peligro grave no advertido o una contradicción financiera real.]\n"
            "[FILTRO ANTI-RUIDO Y VISIÓN ESTRATÉGICA: 1) Presunción de normalidad: dato ausente/no consultado != fallo o inactividad. "
            "2) Ignora pausas comerciales breves de cargueros y micro-variaciones; respeta ELEMENTOS SILENCIADOS. "
            "3) Usa el snapshot como brújula factual (no inventes cifras propias no leídas), pero NO te quedes atrapado recitando inventarios ni caigas en el tic de trocear cada respuesta en '3 fases', '3 etapas' o '3 puntos' sin que se haya pedido: adopta estrictamente la estructura, nivel de detalle y uso (o rechazo) de listas propios de tu personalidad.]\n"
            "[POSTURA DE MESA]: Si el Director pide valorar una decisión, plan o propuesta (no una simple pregunta informativa/lore), añade en línea aparte al final (antes de `---DOSSIER---`) `[VOTO: A_FAVOR | RESERVA | EN_CONTRA - motivo concreto de 5-10 palabras sobre QUÉ apoyas o reservas]` (no se leerá en voz alta).\n"
            f"{universe_note}"
            f"{campaign_profile_block}"
            f"{campaign_ctx}"
            f"{fleet_plans_ctx}"
        )
        if is_council_first and specialists:
            base += self._build_lead_council_note(
                specialists, telemetry_mode, response_format, is_first_turn=True, lead=adv
            )
        elif is_council_first:
            style_note = (
                "Responde de forma concisa (1-2 párrafos)"
                if response_format != "report"
                else "Redacta un informe escrito claro con listas, tablas o gráficos ASCII/Unicode si aporta valor"
            )
            base += (
                f"[Portavoz Líder del Consejo: {style_note} "
                f"y añade al final `---DOSSIER---` con un resumen factual compacto para tus colegas.]\n"
            )
        return base + "\n"

    def _telemetry_directive(
        self,
        sid: str,
        advisor_id: str,
        existing_cid: str | None,
        telemetry_mode: str,
        snapshot_id: str | None,
        snapshot_text: str | None,
    ) -> tuple[str, str | None]:
        is_cli_agy = self._get_provider() == "antigravity_cli"
        if not is_cli_agy:
            if snapshot_id and snapshot_text:
                label = "TELEMETRÍA EN VIVO ACTUALIZADA" if telemetry_mode == "live" else "SNAPSHOT X4 EN CACHÉ"
                return (
                    f"[{label} ({snapshot_id})]\n"
                    "Contexto factual de partida (no inventes activos o cifras que lo contradigan; úsalo como base para análisis estratégico y sinergias según tu estilo propio, sin forzar listas ni fases artificiales):\n"
                    f"{snapshot_text}\n\n",
                    snapshot_id,
                )
            return (
                "[SIN SNAPSHOT DE X4 CONECTADO — responde con estrategia del universo X4 y contexto de campaña, o indica si hace falta refrescar la caché]\n\n",
                None,
            )

        if telemetry_mode == "live":
            snap_part = (
                f"{snapshot_text}\n\n"
                if snapshot_text
                else "(No hay snapshot base previo; consulta x4_status / x4_exec en 1 sola llamada Lua agrupada si hace falta.)\n\n"
            )
            return (
                "[MODO CONSULTA EN VIVO]\n"
                "Tienes permiso para consultar x4_status / x4_exec SOLO para los datos concretos que falten respecto al snapshot base.\n"
                "NIEBLA DE GUERRA ESTRICTA: x4_exec filtra automáticamente sectores no descubiertos, estaciones desconocidas, naves fuera de radar y coberturas ocultas. "
                "Reporta únicamente entidades descubiertas y dentro de cobertura; PROHIBIDO mencionar o inferir recuentos ocultos en niebla de guerra.\n"
                + snap_part,
                snapshot_id,
            )

        if snapshot_id and snapshot_text:
            seen_snap = self.store.get_advisor_snapshot_id(sid, advisor_id)
            if seen_snap == snapshot_id and existing_cid:
                return (
                    f"[MODO MEMORIA / CACHÉ — snapshot_id={snapshot_id} ya entregado en tu historial]\n"
                    "PROHIBIDO llamar a x4_status, x4_cookbook o x4_exec. Usa la telemetría ya conocida solo como brújula factual (sin repetir números obvios) y desarrolla análisis estratégico profundo y accionable.\n\n",
                    None,
                )
            return (
                f"[MODO MEMORIA / CACHÉ — SNAPSHOT X4 ({snapshot_id})]\n"
                "PROHIBIDO llamar a x4_status, x4_cookbook o x4_exec. Este snapshot (capturado con 0 tokens de IA) es tu punto de partida factual: no inventes activos que no existan, pero NO te limites a enumerar sus cifras; úsalo como base para plantear estrategia ambiciosa, escenarios y decisiones de calado:\n"
                f"{snapshot_text}\n\n",
                snapshot_id,
            )

        if existing_cid:
            return (
                "[MODO MEMORIA / CACHÉ — sin conexión a X4]\n"
                "PROHIBIDO llamar a x4_status, x4_cookbook o x4_exec. Responde usando tu historial previo de esta conversación.\n\n",
                None,
            )
        return (
            "[MODO MEMORIA / CACHÉ — sin snapshot disponible]\n"
            "No intentes ejecutar herramientas x4_*; indica al Director si necesitas abrir una partida de X4 o refrescar la caché.\n\n",
            None,
        )

    @staticmethod
    def _format_directive(response_format: str) -> str:
        if response_format == "report":
            return (
                "[FORMATO: INFORME ESCRITO — SIN TTS. Se suspenden las normas de locución y "
                "prohibición de abreviaturas de SKILL.md para esta respuesta: puedes usar tablas Markdown, "
                "listas detalladas, cifras compactas (Cr, M, k, m/s, HQ, I+D), matrículas y gráficos de "
                "barras o esquemas ASCII/Unicode en bloques de código.]\n\n"
            )
        return ""

    def send_user_message(
        self,
        text: str,
        session_id: str | None = None,
        target_advisor: str | None = None,
        target_advisors: list[str] | None = None,
        response_format: str = "voice",
        telemetry_mode: str = "cache",
        deliberate: bool = False,
    ) -> dict[str, Any]:
        clean_text = text.strip()
        if not clean_text:
            raise ValueError("El mensaje no puede estar vacío.")

        fmt = "report" if str(response_format).lower() == "report" else "voice"
        tmode = "live" if str(telemetry_mode).lower() == "live" else "cache"
        active_advisors = self.roster.get_active()
        if not active_advisors:
            raise RuntimeError("No hay consejeros activos.")

        session = self.store.get_session(session_id)
        if session is None:
            session = self.store.create_session()
        sid = session["id"]

        direct_adv, selected_advisors, effective_prompt = self._resolve_target_advisors(
            clean_text, target_advisor, target_advisors, active_advisors
        )

        use_delib = bool(deliberate and direct_adv is None and len(selected_advisors) >= 2)

        with self._lock:
            if self.busy:
                raise RuntimeError("El consejo está deliberando en este momento.")
            self.busy = True
            self.cancel_event.clear()
            self.delib_stop_event.clear()
            self.internal_cancel_event.clear()
            self.deliberation_phase = "triage" if use_delib else None
            self.active_deliberation = None

        user_msg = self.store.append_message(
            sid,
            "user",
            clean_text,
            meta={"response_format": fmt, "telemetry_mode": tmode, "deliberate": use_delib},
        )
        self.broker.publish(
            "turn_start",
            {
                "session_id": sid,
                "user_message": user_msg,
                "mode": "direct" if direct_adv else "council",
                "target_advisor_id": direct_adv["id"] if direct_adv else None,
                "target_advisor_ids": [direct_adv["id"]] if direct_adv else [a["id"] for a in selected_advisors],
                "response_format": fmt,
                "telemetry_mode": tmode,
                "deliberate": use_delib,
            },
        )

        threading.Thread(
            target=self._run_deliberation,
            args=(sid, session, effective_prompt, selected_advisors, direct_adv, fmt, tmode, use_delib),
            daemon=True,
        ).start()

        return {
            "ok": True,
            "session_id": sid,
            "response_format": fmt,
            "deliberate": use_delib,
            "targets": [direct_adv["id"]] if direct_adv else [a["id"] for a in selected_advisors],
        }

    @staticmethod
    def _parse_summoned_specialists(
        raw_text: str, specialists: list[dict[str, Any]]
    ) -> tuple[str, list[dict[str, Any]]]:
        """Extracts optional CONVOCAR: directive from Lead triage and returns (clean_text, summoned)."""
        m = re.search(r"^\s*CONVOCAR\s*:\s*(.+)$", raw_text, flags=re.IGNORECASE | re.MULTILINE)
        if not m:
            return raw_text.strip(), list(specialists)
        spec_raw = m.group(1).strip()
        cleaned = (raw_text[: m.start()] + raw_text[m.end() :]).strip()
        low = spec_raw.lower()
        if any(tok in low for tok in ("ningun", "nadie", "none", "solo")):
            return cleaned, []
        if any(tok in low for tok in ("todos", "todas", "all", "mesa")):
            return cleaned, list(specialists)
        tokens = [t.strip().lower() for t in re.split(r"[,;/|]+", spec_raw) if t.strip()]
        matched: list[dict[str, Any]] = []
        for sp in specialists:
            keys = [
                str(sp.get("id") or "").lower(),
                str(sp.get("short_tag") or "").lower(),
                str(sp.get("name") or "").lower(),
            ] + [p.lower() for p in re.split(r"\s+", str(sp.get("name") or "")) if p]
            if any(any(tok in k or k in tok for k in keys if k) for tok in tokens):
                matched.append(sp)
        return cleaned, (matched if matched else list(specialists))

    def _run_advisor_step(
        self,
        sid: str,
        adv: dict[str, Any],
        prompt: str,
        existing_conv_id: str | None,
        buffer_pass_check: bool = False,
        response_format: str = "voice",
        snapshot_id_to_mark: str | None = None,
        campaign_rev_to_mark: int | None = None,
        internal: bool = False,
        delib_id: str = "",
        round_num: int = 0,
        turn_kind: str = "comment",
    ) -> dict[str, Any] | None:
        cancel_evt = self.internal_cancel_event if internal else self.cancel_event
        if cancel_evt.is_set() or self.cancel_event.is_set():
            return None

        with self._lock:
            self.active_advisor_id = adv["id"]

        worker = self._get_worker(adv["id"])
        default_m = normalize_model(self.cfg.get("default_model"), DEFAULT_LEAD_MODEL) or DEFAULT_LEAD_MODEL
        model = normalize_model(adv.get("model"), "") or default_m
        is_cli_agy = self._get_provider() == "antigravity_cli"
        sys_prompt = "" if is_cli_agy else self._build_advisor_system_prompt(adv)
        hist_msgs = None if is_cli_agy else self.store.get_advisor_history_messages(sid, adv["id"])

        started_emitted = False
        buffered_deltas: list[str] = []
        turn_id = uuid.uuid4().hex[:8]

        def emit_start() -> None:
            nonlocal started_emitted
            if not started_emitted:
                started_emitted = True
                if internal:
                    self.broker.publish(
                        "internal_turn_start",
                        {
                            "session_id": sid,
                            "delib_id": delib_id,
                            "turn_id": turn_id,
                            "round": round_num,
                            "kind": turn_kind,
                            "advisor": adv,
                            "model": model,
                        },
                    )
                else:
                    self.broker.publish(
                        "advisor_turn_start",
                        {
                            "session_id": sid,
                            "advisor": adv,
                            "model": model,
                            "response_format": response_format,
                        },
                    )

        if not buffer_pass_check:
            emit_start()

        def on_init(cid: str, _m: str | None) -> None:
            self.store.update_advisor_conversation(sid, adv["id"], cid)

        def on_delta(delta: str) -> None:
            if buffer_pass_check and not started_emitted:
                buffered_deltas.append(delta)
                joined = "".join(buffered_deltas).lstrip()
                if len(joined) >= 12 and not re.match(r"^\[?(?:PASO|CONSENSO)\b", joined, flags=re.IGNORECASE):
                    emit_start()
                    ev_name = "internal_delta" if internal else "text_delta"
                    ev_data = (
                        {"session_id": sid, "delib_id": delib_id, "turn_id": turn_id, "advisor_id": adv["id"], "delta": joined}
                        if internal
                        else {"session_id": sid, "advisor_id": adv["id"], "delta": joined}
                    )
                    self.broker.publish(ev_name, ev_data)
                    buffered_deltas.clear()
                return
            emit_start()
            ev_name = "internal_delta" if internal else "text_delta"
            ev_data = (
                {"session_id": sid, "delib_id": delib_id, "turn_id": turn_id, "advisor_id": adv["id"], "delta": delta}
                if internal
                else {"session_id": sid, "advisor_id": adv["id"], "delta": delta}
            )
            self.broker.publish(ev_name, ev_data)

        def on_tool(tool_entry: dict[str, Any]) -> None:
            emit_start()
            if not internal:
                self.broker.publish(
                    "tool_update",
                    {"session_id": sid, "advisor_id": adv["id"], "tool": tool_entry},
                )

        res = worker.run_turn(
            prompt=prompt,
            session_id=sid,
            model=model,
            conv_id=existing_conv_id,
            on_init=on_init,
            on_delta=on_delta,
            on_tool=on_tool,
            cancel_event=cancel_evt,
            system_prompt=sys_prompt,
            history_messages=hist_msgs,
            advisor_name=adv.get("name"),
        )

        if snapshot_id_to_mark:
            self.store.mark_advisor_snapshot(sid, adv["id"], snapshot_id_to_mark)
        if campaign_rev_to_mark is not None:
            self.store.mark_advisor_campaign(sid, adv["id"], campaign_rev_to_mark)

        tools_used = res.get("tools") or []
        delta_tokens = self.store.record_advisor_usage_delta(
            sid, adv["id"], res.get("usage"), tools_count=len(tools_used)
        )
        raw_resp = str(res["response"] or "").strip()
        is_consensus = bool(re.fullmatch(r"\[?CONSENSO\]?\.?", raw_resp, flags=re.IGNORECASE))
        is_pass, interrupts, clean_body, dossier = self._parse_intervention(raw_resp)
        has_objection = bool(interrupts) or bool(re.search(r"\[(OBJECI[OÓ]N|INTERRUMPO|RIESGO)\b", raw_resp, flags=re.IGNORECASE))
        if internal:
            if is_consensus:
                is_pass = True
                clean_body = "[CONSENSO]"
            elif re.match(r"^\[CONSENSO\]\s*", clean_body, flags=re.IGNORECASE):
                clean_body = re.sub(r"^\[CONSENSO\]\s*", "", clean_body, flags=re.IGNORECASE).strip()
            clean_body = self._CAMPAIGN_TAG_RE.sub("", clean_body)
            clean_body = self._FLEET_PLAN_TAG_RE.sub("", clean_body)
            clean_body = self._VOTO_TAG_RE.sub("", clean_body).strip()
            if is_pass:
                if started_emitted:
                    self.broker.publish(
                        "internal_turn_skipped",
                        {"session_id": sid, "delib_id": delib_id, "turn_id": turn_id, "advisor_id": adv["id"]},
                    )
                return {
                    "skipped": True,
                    "is_consensus": is_consensus,
                    "has_objection": False,
                    "advisor": adv,
                    "body": clean_body,
                    "dossier": dossier,
                    "usage": res.get("usage"),
                    "delta_tokens": delta_tokens,
                    "duration_seconds": res.get("duration_seconds"),
                }
            if not started_emitted:
                emit_start()
                self.broker.publish(
                    "internal_delta",
                    {"session_id": sid, "delib_id": delib_id, "turn_id": turn_id, "advisor_id": adv["id"], "delta": clean_body},
                )
            turn_entry = {
                "turn_id": turn_id,
                "round": round_num,
                "kind": turn_kind,
                "advisor_id": adv["id"],
                "advisor_name": adv["name"],
                "advisor_tag": adv.get("short_tag", ""),
                "advisor_color": adv.get("color", "#38bdf8"),
                "advisor_avatar": adv.get("avatar", "/assets/advisor-avatar.jpg"),
                "text": clean_body,
                "interrupts": interrupts,
                "has_objection": has_objection,
                "tools": tools_used,
                "delta_tokens": delta_tokens,
                "duration_seconds": res.get("duration_seconds"),
                "timestamp": now_iso(),
            }
            with self._lock:
                if self.active_deliberation and self.active_deliberation.get("id") == delib_id:
                    self.active_deliberation["turns"].append(turn_entry)
                    self.active_deliberation["total_tokens"] = int(self.active_deliberation.get("total_tokens") or 0) + delta_tokens
            self.broker.publish(
                "internal_turn_done",
                {"session_id": sid, "delib_id": delib_id, "turn": turn_entry},
            )
            return {
                "skipped": False,
                "is_consensus": False,
                "has_objection": has_objection,
                "advisor": adv,
                "body": clean_body,
                "interrupts": interrupts,
                "dossier": dossier,
                "usage": res.get("usage"),
                "delta_tokens": delta_tokens,
                "duration_seconds": res.get("duration_seconds"),
            }

        clean_body, campaign_actions = self._apply_campaign_directives(clean_body, adv)
        explicit_stance = ""
        explicit_note = ""
        m_voto = self._VOTO_TAG_RE.search(clean_body)
        if m_voto:
            explicit_stance = (m_voto.group(1) or "").strip()
            explicit_note = (m_voto.group(2) or "").strip()
            clean_body = self._VOTO_TAG_RE.sub("", clean_body)
            clean_body = re.sub(r"[ \t]+\n", "\n", clean_body)
            clean_body = re.sub(r"\n{3,}", "\n\n", clean_body).strip()
        if not clean_body and campaign_actions:
            clean_body = "Actualizado en 🎯 Centro de Misiones: " + ", ".join(campaign_actions) + "."
        elif not clean_body:
            is_pass = True
        if is_pass:
            if started_emitted:
                self.broker.publish(
                    "advisor_turn_skipped",
                    {"session_id": sid, "advisor_id": adv["id"]},
                )
            return {
                "skipped": True,
                "dossier": dossier,
                "usage": res.get("usage"),
                "delta_tokens": delta_tokens,
            }

        if not started_emitted:
            emit_start()
            self.broker.publish(
                "text_delta",
                {"session_id": sid, "advisor_id": adv["id"], "delta": clean_body},
            )

        meta = {
            "duration_seconds": res.get("duration_seconds"),
            "usage": res.get("usage"),
            "delta_tokens": delta_tokens,
            "model": model,
            "conversation_id": res.get("conversation_id"),
            "response_format": response_format,
            "campaign_actions": campaign_actions,
        }
        saved_msg = self.store.append_message(
            sid,
            "assistant",
            clean_body,
            tools=tools_used,
            meta=meta,
            advisor=adv,
            interrupts=interrupts,
        )
        self.broker.publish(
            "advisor_turn_done",
            {
                "session_id": sid,
                "advisor": adv,
                "message": saved_msg,
                "response": clean_body,
                "interrupts": interrupts,
                "tools": tools_used,
                "meta": meta,
                "response_format": response_format,
            },
        )
        return {
            "skipped": False,
            "advisor": adv,
            "body": clean_body,
            "interrupts": interrupts,
            "has_objection": has_objection,
            "explicit_stance": explicit_stance,
            "explicit_note": explicit_note,
            "dossier": dossier,
            "usage": res.get("usage"),
            "delta_tokens": delta_tokens,
            "duration_seconds": res.get("duration_seconds"),
        }

    def _prepare_advisor_thread(
        self, sid: str, advisor_id: str, conv_map: dict[str, str], allow_compact: bool = True
    ) -> tuple[str | None, str]:
        existing_cid = conv_map.get(advisor_id)
        est_ctx = self.store.get_advisor_est_context(sid, advisor_id)
        limit = COMPACT_CONTEXT_THRESHOLD if allow_compact else int(COMPACT_CONTEXT_THRESHOLD * 1.4)
        if existing_cid and est_ctx >= limit:
            self.store.compact_session_advisors(sid, advisor_id)
            with self._lock:
                worker = self.workers.get(advisor_id)
            if worker is not None:
                worker.stop()
            conv_map.pop(advisor_id, None)
            existing_cid = None
        if not existing_cid:
            return None, self.store.build_compact_memory(sid, max_messages=6)
        return existing_cid, ""

    def _run_public_step_safe(
        self,
        sid: str,
        adv: dict[str, Any],
        prompt: str,
        existing_conv_id: str | None,
        *,
        buffer_pass_check: bool,
        response_format: str,
        snapshot_id_to_mark: str | None,
        campaign_rev_to_mark: int | None,
        allow_fail: bool,
    ) -> dict[str, Any] | None:
        try:
            return self._run_advisor_step(
                sid,
                adv,
                prompt,
                existing_conv_id,
                buffer_pass_check=buffer_pass_check,
                response_format=response_format,
                snapshot_id_to_mark=snapshot_id_to_mark,
                campaign_rev_to_mark=campaign_rev_to_mark,
                internal=False,
            )
        except InterruptedError:
            raise
        except Exception as exc:
            if not allow_fail or self.cancel_event.is_set():
                raise
            self.broker.publish(
                "advisor_warning",
                {"session_id": sid, "advisor": adv, "error": str(exc)},
            )
            return None

    def _run_private_council_deliberation(
        self,
        sid: str,
        prompt_text: str,
        active_advisors: list[dict[str, Any]],
        response_format: str,
        telemetry_mode: str,
        snapshot_id: str | None,
        snapshot_text: str | None,
        want_campaign_refresh: bool,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        """Runs private multi-advisor deliberation (triage + bounded internal rounds) before final replies."""
        lead = active_advisors[0]
        specialists = active_advisors[1:]
        delib_id = uuid.uuid4().hex[:8]
        max_rounds = 2
        max_internal_turns = 8
        total_tokens = 0
        shared_dossier = ""
        summoned = list(specialists)
        internal_entries: list[dict[str, Any]] = []
        fmt_prefix = self._format_directive(response_format)

        delib_record: dict[str, Any] = {
            "id": delib_id,
            "timestamp": now_iso(),
            "user_prompt": prompt_text,
            "phase": "triage",
            "max_rounds": max_rounds,
            "stopped_early": False,
            "total_tokens": 0,
            "turns": [],
        }
        with self._lock:
            self.deliberation_phase = "triage"
            self.active_deliberation = delib_record

        self.broker.publish(
            "internal_delib_start",
            {
                "session_id": sid,
                "delib_id": delib_id,
                "user_prompt": prompt_text,
                "max_rounds": max_rounds,
                "advisors": active_advisors,
            },
        )

        # Phase 1 + Phase 2: Private Lead Triage + Bounded Internal Rounds
        try:
            conv_map = dict((self.store.get_session(sid) or {}).get("advisor_conversations") or {})
            lead_cid, lead_mem = self._prepare_advisor_thread(sid, lead["id"], conv_map)
            lead_tele, lead_snap_mark = self._telemetry_directive(
                sid, lead["id"], lead_cid, telemetry_mode, snapshot_id, snapshot_text
            )
            lead_cmp, lead_cmp_mark = self._campaign_directive(
                sid, lead["id"], lead_cid, want_campaign_refresh
            )
            sp_names = ", ".join(f"{s['name']} ({s.get('short_tag', s['role'])})" for s in specialists)
            lead_scope = self._seat_scope_rule(lead)
            triage_prompt = (
                lead_mem
                + lead_tele
                + lead_cmp
                + "[MESA INTERNA PRIVADA — FASE 1: TRIAJE DE APERTURA]\n"
                "El Director NO leerá esta intervención todavía; es una reunión previa a puerta cerrada.\n"
                f"Tu sillón de apertura: {lead['name']} ({lead.get('short_tag', lead['role'])}) — {lead_scope}\n"
                f"Consulta del Director: {prompt_text}\n\n"
                f"Colegas convocados en esta mesa: {sp_names}.\n"
                "Instrucciones:\n"
                "1. NO recites el inventario de la caché ni te encorsetes en listas de 3 pasos: plantea en 2-4 frases el dilema estratégico de fondo desde tu área y la jugada o alternativa principal para debatirla con tus colegas.\n"
                "2. Añade al final `CONVOCAR: <nombres/etiquetas separados por coma, o TODOS, o NINGUNO>` (convoca a tus colegas de esta mesa siempre que el tema cruce sus áreas).\n"
                "3. Opcionalmente añade `---DOSSIER---` solo con los datos duros imprescindibles de contexto para tus colegas."
            )
            if not lead_cid:
                triage_prompt = (
                    self._build_first_turn_header(
                        lead,
                        is_council_first=True,
                        response_format="voice",
                        specialists=specialists,
                        telemetry_mode=telemetry_mode,
                    )
                    + triage_prompt
                )

            triage_res = self._run_advisor_step(
                sid,
                lead,
                triage_prompt,
                lead_cid,
                buffer_pass_check=False,
                response_format="voice",
                snapshot_id_to_mark=lead_snap_mark,
                campaign_rev_to_mark=lead_cmp_mark,
                internal=True,
                delib_id=delib_id,
                round_num=0,
                turn_kind="triage",
            )
            if triage_res:
                total_tokens += int(triage_res.get("delta_tokens") or 0)
                shared_dossier = (triage_res.get("dossier") or "").strip()
                if not triage_res.get("skipped") and triage_res.get("body"):
                    cleaned_triage, summoned = self._parse_summoned_specialists(
                        triage_res["body"], specialists
                    )
                    triage_res["body"] = cleaned_triage
                    with self._lock:
                        if self.active_deliberation and self.active_deliberation.get("turns"):
                            self.active_deliberation["turns"][-1]["text"] = cleaned_triage
                    internal_entries.append(triage_res)

            # Phase 2: Bounded internal debate rounds among summoned advisors
            if summoned and not self.delib_stop_event.is_set() and not self.cancel_event.is_set():
                with self._lock:
                    self.deliberation_phase = "internal"
                    if self.active_deliberation:
                        self.active_deliberation["phase"] = "internal"

                active_debaters: list[dict[str, Any]] = list(summoned)
                for round_num in range(1, max_rounds + 1):
                    if self.delib_stop_event.is_set() or self.cancel_event.is_set():
                        break
                    if len(internal_entries) >= max_internal_turns:
                        break
                    self.broker.publish(
                        "internal_delib_phase",
                        {"session_id": sid, "delib_id": delib_id, "phase": "internal", "round": round_num},
                    )
                    round_speakers = list(active_debaters) if round_num == 1 else (list(active_debaters) + [lead])
                    substantive_in_round: list[dict[str, Any]] = []
                    objections_in_round = False

                    for sp in round_speakers:
                        if self.delib_stop_event.is_set() or self.cancel_event.is_set():
                            break
                        if len(internal_entries) >= max_internal_turns:
                            break
                        conv_map = dict((self.store.get_session(sid) or {}).get("advisor_conversations") or {})
                        sp_cid, sp_mem = self._prepare_advisor_thread(
                            sid, sp["id"], conv_map, allow_compact=(round_num == 1)
                        )
                        sp_tele, sp_snap_mark = self._telemetry_directive(
                            sid, sp["id"], sp_cid, "cache", snapshot_id, snapshot_text
                        )
                        sp_cmp, sp_cmp_mark = self._campaign_directive(
                            sid, sp["id"], sp_cid, want_campaign_refresh
                        )
                        priv_log = "\n".join(
                            f"- {e['advisor']['name']} [{e['advisor'].get('short_tag', '')}]: {e['body'][:900]}"
                            for e in internal_entries[-8:]
                        )
                        sp_scope = self._seat_scope_rule(sp)
                        sp_speech = self._advisor_speech_rule(sp) if sp_cid else ""
                        if round_num == 1:
                            round_inst = (
                                "EVITA recitar cifras de la caché salvo una restricción decisiva y evita dividir en '3 fases/puntos' artificiales. Piensa con ambición desde tu especialidad (cadenas de producción, geopolítica de facciones, control de sectores, doctrinas de flota) y propón jugadas, sinergias o alternativas fieles a tu personalidad frente a lo planteado arriba. "
                                "Si discrepas o detectas choque entre sillones (coste, escolta, producción, diplomacia), dilo claro con `[OBJECIÓN]` o `[INTERRUMPO A <Nombre>]`. "
                                "Solo responde `[CONSENSO]` o `[PASO]` si tu área realmente no aporta dimensión estratégica."
                            )
                        else:
                            round_inst = (
                                "Ronda de síntesis estratégica (máx. 2-3 frases): ensambla tu propuesta con la de tus colegas (cómo se financian, defienden o abastecen entre sí) o deja claro el disenso principal. "
                                "Responde `[CONSENSO]` únicamente si el plan conjunto ya está cerrado."
                            )
                        priv_prompt = (
                            f"{sp_mem}"
                            f"{sp_tele}"
                            f"{sp_cmp}"
                            f"[MESA INTERNA PRIVADA — RONDA {round_num}/{max_rounds}]\n"
                            f"El Director NO leerá este intercambio todavía; estáis coordinando vuestra postura.\n"
                            f"Tu sillón: {sp['name']} — {sp['role']} [{sp.get('short_tag', 'ASESOR')}]\n"
                            f"Tu dominio: {sp_scope}\n"
                            f"{sp_speech}"
                            f"Consulta original del Director: {prompt_text}\n\n"
                            f"[DOSSIER TÉCNICO]:\n{shared_dossier or '(Ver snapshot y mensajes internos)'}\n\n"
                            f"[DEBATE INTERNO HASTA AHORA]:\n{priv_log or '(Inicio de ronda)'}\n\n"
                            f"PAUTA PRIVADA: NO ejecutes herramientas x4_*. Reserva las etiquetas del Centro de Misiones (`[OBJETIVO_NUEVO: ...]`, `[TAREA: ...]`, etc.) para tu respuesta final pública. {round_inst}"
                        )
                        if not sp_cid:
                            priv_prompt = (
                                self._build_first_turn_header(
                                    sp, is_council_first=False, response_format="voice"
                                )
                                + priv_prompt
                            )

                        try:
                            sp_res = self._run_advisor_step(
                                sid,
                                sp,
                                priv_prompt,
                                sp_cid,
                                buffer_pass_check=True,
                                response_format="voice",
                                snapshot_id_to_mark=sp_snap_mark,
                                campaign_rev_to_mark=sp_cmp_mark,
                                internal=True,
                                delib_id=delib_id,
                                round_num=round_num,
                                turn_kind="debate",
                            )
                        except InterruptedError:
                            raise
                        except Exception as exc:
                            with self._lock:
                                if self.active_deliberation and self.active_deliberation.get("id") == delib_id:
                                    self.active_deliberation["turns"].append({
                                        "turn_id": uuid.uuid4().hex[:8],
                                        "round": round_num,
                                        "kind": "warning",
                                        "advisor_id": sp["id"],
                                        "advisor_name": sp["name"],
                                        "advisor_tag": sp.get("short_tag", ""),
                                        "advisor_color": sp.get("color", "#f87171"),
                                        "advisor_avatar": sp.get("avatar", "/assets/advisor-avatar.jpg"),
                                        "text": f"⚠ No pudo intervenir en esta ronda: {exc}",
                                        "interrupts": None,
                                        "has_objection": False,
                                        "tools": [],
                                        "delta_tokens": 0,
                                        "duration_seconds": 0,
                                        "timestamp": now_iso(),
                                    })
                            self.broker.publish(
                                "advisor_warning",
                                {"session_id": sid, "advisor": sp, "error": str(exc)},
                            )
                            sp_res = None
                        if sp_res:
                            total_tokens += int(sp_res.get("delta_tokens") or 0)
                            if not sp_res.get("skipped") and sp_res.get("body"):
                                internal_entries.append(sp_res)
                                if sp["id"] != lead["id"]:
                                    substantive_in_round.append(sp)
                                if sp_res.get("has_objection"):
                                    objections_in_round = True

                    if round_num == 1:
                        # Only run round 2 if >=2 specialists spoke substantively or someone objected
                        if len(substantive_in_round) < 2 and not objections_in_round:
                            break
                        active_debaters = substantive_in_round
        except InterruptedError:
            if self.cancel_event.is_set():
                raise
            # delib_stop_event cut the internal round cleanly -> proceed to Phase 3!

        stopped_early = self.delib_stop_event.is_set()
        if stopped_early:
            self.broker.publish(
                "internal_delib_stopped",
                {"session_id": sid, "delib_id": delib_id, "turns_count": len(internal_entries)},
            )

        # Phase 3: Final Public Responses to the Director
        with self._lock:
            self.deliberation_phase = "final"
            if self.active_deliberation and self.active_deliberation.get("id") == delib_id:
                self.active_deliberation["phase"] = "final"
                self.active_deliberation["stopped_early"] = stopped_early
                saved_record = dict(self.active_deliberation)
            else:
                saved_record = None

        saved_internal_id: str | None = None
        if saved_record is not None:
            saved_obj = self.store.save_internal_deliberation(sid, saved_record)
            saved_internal_id = saved_obj.get("id") if saved_obj else delib_id

        self.broker.publish(
            "internal_delib_phase",
            {"session_id": sid, "delib_id": delib_id, "phase": "final", "stopped_early": stopped_early},
        )
        self.broker.publish(
            "internal_delib_ready",
            {
                "session_id": sid,
                "delib_id": delib_id,
                "internal_id": saved_internal_id,
                "stopped_early": stopped_early,
                "turns_count": len(internal_entries),
            },
        )

        private_minutes = "\n".join(
            f"{idx}. {e['advisor']['name']} ({e['advisor'].get('short_tag', '')}): {e['body'][:900]}"
            for idx, e in enumerate(internal_entries, start=1)
        )
        stop_note = (
            "NOTA: El Director ha cortado el debate interno para recibir ya vuestras conclusiones finales con lo tratado hasta este punto.\n"
            if stopped_early
            else ""
        )

        # Build final speaker list (Lead + summoned specialists, or all specialists if stopped before triage)
        final_tail = summoned if (summoned or not stopped_early) else specialists
        final_speakers = [lead] + list(final_tail)
        seen_ids: set[str] = set()
        recorded_entries: list[dict[str, Any]] = []
        final_style = (
            "Responde de forma natural al Director respetando la extensión, el nivel de detalle y el estilo de exposición de tu personalidad (sin abreviaturas para voz neuronal)."
            if response_format != "report"
            else "Redacta tu apartado final en formato INFORME ESCRITO con tablas/listas limpias solo de tu especialidad."
        )

        for adv in final_speakers:
            if adv["id"] in seen_ids or self.cancel_event.is_set():
                continue
            seen_ids.add(adv["id"])
            conv_map = dict((self.store.get_session(sid) or {}).get("advisor_conversations") or {})
            adv_cid, adv_mem = self._prepare_advisor_thread(
                sid, adv["id"], conv_map, allow_compact=False
            )
            adv_tele, adv_snap_mark = self._telemetry_directive(
                sid, adv["id"], adv_cid, "cache", snapshot_id, snapshot_text
            )
            adv_cmp, adv_cmp_mark = self._campaign_directive(
                sid, adv["id"], adv_cid, want_campaign_refresh
            )
            adv_scope = self._seat_scope_rule(adv)
            adv_speech = self._advisor_speech_rule(adv) if adv_cid else ""
            prior_public = "\n\n".join(
                f"- {it['advisor']['name']}: {it['body'][:700]}" for it in recorded_entries
            )
            final_prompt = (
                f"{adv_mem}"
                f"{adv_tele}"
                f"{adv_cmp}"
                f"{fmt_prefix}"
                "[RESPUESTA FINAL AL DIRECTOR — TRAS DELIBERACIÓN INTERNA]\n"
                f"Tu sillón: {adv['name']} — {adv['role']} [{adv.get('short_tag', 'ASESOR')}]\n"
                f"Dominio exclusivo: {adv_scope}\n"
                f"{adv_speech}"
                f"{stop_note}"
                f"Consulta del Director: {prompt_text}\n\n"
                f"[ACTA DE LA MESA INTERNA PRIVADA]:\n{private_minutes or '(Sin intervenciones previas; responde directamente según el snapshot.)'}\n\n"
                + (f"[YA RESPONDIDO AL DIRECTOR EN ESTE TURNO]:\n{prior_public}\n\n" if prior_public else "")
                + "INSTRUCCIÓN FINAL: Ahora hablas directamente al Director. Evita recitar inventario obvio y NO dividas tu respuesta en '3 fases/etapas/puntos' salvo que el Director lo haya pedido explícitamente: entrega vuestra conclusión, jugada concreta o riesgo real ya alineado en privado siguiendo fielmente la forma de organizar la información propia de tu personalidad, sin repetir lo dicho por otro consejero y sin usar herramientas x4_*. "
                + ("Si tras la deliberación ves que otro consejero ya cubrió íntegramente el punto y tu sillón no aporta nada adicional al Director, responde únicamente `[PASO]`. " if adv["id"] != lead["id"] else "")
                + final_style
            )
            if not adv_cid:
                final_prompt = (
                    self._build_first_turn_header(
                        adv, is_council_first=False, response_format=response_format
                    )
                    + final_prompt
                )

            pub_res = self._run_public_step_safe(
                sid,
                adv,
                final_prompt,
                adv_cid,
                buffer_pass_check=(adv["id"] != lead["id"]),
                response_format=response_format,
                snapshot_id_to_mark=adv_snap_mark,
                campaign_rev_to_mark=adv_cmp_mark,
                allow_fail=bool(recorded_entries or adv["id"] != lead["id"]),
            )
            if pub_res:
                total_tokens += int(pub_res.get("delta_tokens") or 0)
                if not pub_res.get("skipped"):
                    recorded_entries.append(pub_res)

        return recorded_entries, total_tokens, saved_internal_id, stopped_early

    def _run_deliberation(
        self,
        sid: str,
        session: dict[str, Any],
        prompt_text: str,
        active_advisors: list[dict[str, Any]],
        direct_adv: dict[str, Any] | None,
        response_format: str = "voice",
        telemetry_mode: str = "cache",
        deliberate: bool = False,
    ) -> None:
        conv_map: dict[str, str] = dict(session.get("advisor_conversations") or {})
        total_tokens = 0
        t0 = time.time()
        fmt_prefix = self._format_directive(response_format)
        self._active_write_scopes = self._detect_explicit_write_scopes(prompt_text)

        try:
            snapshot_id: str | None = None
            snapshot_text: str | None = None
            if self.snapshots is not None:
                if telemetry_mode == "live":
                    self.snapshots.refresh()
                elif not self.snapshots.has_snapshot():
                    self.snapshots.refresh()
                snapshot_id, snapshot_text = self.snapshots.get_prompt_block()

            recorded_entries: list[dict[str, Any]] = []
            saved_internal_id: str | None = None
            stopped_early = False
            want_campaign_refresh = bool(
                self.campaign and self._CAMPAIGN_HINT_RE.search(prompt_text or "")
            )
            if direct_adv is not None:
                # 1x direct consultation with a single advisor
                existing_cid, mem_prefix = self._prepare_advisor_thread(
                    sid, direct_adv["id"], conv_map
                )
                tele_prefix, snap_mark = self._telemetry_directive(
                    sid, direct_adv["id"], existing_cid, telemetry_mode, snapshot_id, snapshot_text
                )
                extra_cmp, cmp_mark = self._campaign_directive(
                    sid, direct_adv["id"], existing_cid, want_campaign_refresh
                )
                direct_candor = (
                    f"[PERÍMETRO DE TU SILLÓN: {self._seat_scope_rule(direct_adv)}]\n"
                    f"{self._advisor_speech_rule(direct_adv)}"
                    "[CRITERIO PRAGMÁTICO: Sé honesto pero constructivo, sin halagos vacíos ni oposición sistemática. Si el Director justifica su decisión o asume el coste, acéptala y ayúdale a optimizar su ejecución; objeta solo ante riesgos graves no previstos o error matemático claro.]\n"
                    if existing_cid
                    else ""
                )
                full_prompt = mem_prefix + tele_prefix + extra_cmp + direct_candor + fmt_prefix + prompt_text
                if not existing_cid:
                    full_prompt = (
                        self._build_first_turn_header(
                            direct_adv, is_council_first=False, response_format=response_format
                        )
                        + full_prompt
                    )
                out = self._run_advisor_step(
                    sid,
                    direct_adv,
                    full_prompt,
                    existing_cid,
                    buffer_pass_check=False,
                    response_format=response_format,
                    snapshot_id_to_mark=snap_mark,
                    campaign_rev_to_mark=cmp_mark,
                )
                if out:
                    total_tokens += int(out.get("delta_tokens") or 0)
                    if not out.get("skipped"):
                        recorded_entries.append(out)
            elif deliberate:
                recorded_entries, delib_tokens, saved_internal_id, stopped_early = self._run_private_council_deliberation(
                    sid=sid,
                    prompt_text=prompt_text,
                    active_advisors=active_advisors,
                    response_format=response_format,
                    telemetry_mode=telemetry_mode,
                    snapshot_id=snapshot_id,
                    snapshot_text=snapshot_text,
                    want_campaign_refresh=want_campaign_refresh,
                )
                total_tokens += delib_tokens
            else:
                # Multi-advisor optimized council flow
                lead = active_advisors[0]
                specialists = active_advisors[1:]
                interventions: list[dict[str, Any]] = []
                shared_dossier = ""

                # Step 1: Lead advisor opens using cached snapshot (or live tools if live mode)
                lead_cid, lead_mem = self._prepare_advisor_thread(sid, lead["id"], conv_map)
                lead_tele, lead_snap_mark = self._telemetry_directive(
                    sid, lead["id"], lead_cid, telemetry_mode, snapshot_id, snapshot_text
                )
                lead_cmp, lead_cmp_mark = self._campaign_directive(
                    sid, lead["id"], lead_cid, want_campaign_refresh
                )
                lead_prompt = lead_mem + lead_tele + lead_cmp + fmt_prefix + prompt_text
                if not lead_cid:
                    lead_prompt = (
                        self._build_first_turn_header(
                            lead,
                            is_council_first=bool(specialists),
                            response_format=response_format,
                            specialists=specialists,
                            telemetry_mode=telemetry_mode,
                        )
                        + lead_prompt
                    )
                elif specialists:
                    lead_prompt = (
                        self._build_lead_council_note(
                            specialists,
                            telemetry_mode=telemetry_mode,
                            response_format=response_format,
                            is_first_turn=False,
                            lead=lead,
                        )
                        + "\n"
                        + lead_prompt
                    )

                lead_res = self._run_advisor_step(
                    sid,
                    lead,
                    lead_prompt,
                    lead_cid,
                    buffer_pass_check=False,
                    response_format=response_format,
                    snapshot_id_to_mark=lead_snap_mark,
                    campaign_rev_to_mark=lead_cmp_mark,
                )
                if lead_res:
                    total_tokens += int(lead_res.get("delta_tokens") or 0)
                    if not lead_res.get("skipped"):
                        interventions.append(lead_res)
                        shared_dossier = (lead_res.get("dossier") or "").strip()

                # Step 2: Specialists react to cached snapshot / shared dossier + previous statements
                first_interrupter: dict[str, Any] | None = None
                for sp in specialists:
                    if self.cancel_event.is_set():
                        break
                    sp_cid, sp_mem = self._prepare_advisor_thread(sid, sp["id"], conv_map)
                    sp_tele, sp_snap_mark = self._telemetry_directive(
                        sid, sp["id"], sp_cid, telemetry_mode, snapshot_id, snapshot_text
                    )
                    history_ctx = "\n\n".join(
                        f"{idx}. {it['advisor']['name']} ({it['advisor']['role']}):\n{it['body'][:1800]}"
                        for idx, it in enumerate(interventions, start=1)
                    )
                    spoken_roster = ", ".join(it["advisor"]["name"] for it in interventions) or "ninguno"
                    style_rule = (
                        "Sé natural y fiel a la extensión, orden y formato propios de tu personalidad (sin relleno introductorio ni abreviaturas)."
                        if response_format != "report"
                        else "En formato INFORME ESCRITO aporta tablas, listas o comparativas NUEVAS de tu enfoque sin repetir las ya publicadas arriba."
                    )
                    tool_inst = (
                        "Estás en MODO MEMORIA / CACHÉ: PROHIBIDO ejecutar x4_status, x4_cookbook o x4_exec. Usa solo el snapshot/dossier y tu historial."
                        if telemetry_mode == "cache"
                        else "Ya tienes los datos en el snapshot y dossier; NO ejecutes x4_status ni x4_exec salvo que falte un dato crítico exclusivo de tu especialidad."
                    )
                    sp_cmp, sp_cmp_mark = self._campaign_directive(
                        sid, sp["id"], sp_cid, want_campaign_refresh
                    )
                    sp_scope = self._seat_scope_rule(sp)
                    sp_speech = self._advisor_speech_rule(sp) if sp_cid else ""
                    council_brief = (
                        f"{sp_mem}"
                        f"{sp_tele}"
                        f"{sp_cmp}"
                        f"{fmt_prefix}"
                        f"[DELIBERACIÓN DEL CONSEJO — CERO SOLAPAMIENTO Y SILENCIO POR DEFECTO]\n"
                        f"Tu sillón: {sp['name']} — {sp['role']} [{sp.get('short_tag', 'ASESOR')}]\n"
                        f"Dominio exclusivo tuyo: {sp_scope}\n"
                        f"{sp_speech}"
                        f"Consulta del Director: {prompt_text}\n\n"
                        f"[DOSSIER TÉCNICO DEL PORTAVOZ]:\n{shared_dossier or '(Sin dossier técnico aparte; ver intervenciones previas)'}\n\n"
                        f"[INTERVENCIONES YA ESCUCHADAS POR EL DIRECTOR ({spoken_roster}) — TEMAS YA CERRADOS]:\n"
                        f"{history_ctx or '(Ninguna)'}\n\n"
                        "PAUTAS ESTRICTAS DE MESA:\n"
                        f"1. {tool_inst}\n"
                        "2. CERO SOLAPAMIENTO (REGLA PRIORITARIA): Todo tema, cifra, nave, sector o recomendación ya cubierta por las intervenciones anteriores QUEDA CERRADA. "
                        "PROHIBIDO volver a evaluarla, reformularla o dar 'tu versión' desde otro ángulo. "
                        "Si la consulta no afecta directamente a tu dominio exclusivo, o si lo relevante ya quedó dicho arriba, **RESPONDE ÚNICAMENTE `[PASO]`**.\n"
                        "3. RESPETA LAS DECISIONES JUSTIFICADAS: No cuestiones decisiones para las que el Director ya dio una justificación razonable o coste asumido. Acepta la premisa y aporta ayuda práctica, salvo error grave o peligro severo no advertido.\n"
                        "4. EXCEPCIÓN POR ERROR GRAVE: Solo si un colega arriba cometió un error verificable que contradice tus datos, inicia con `[INTERRUMPO A <Nombre>]` y corrige en 2 frases.\n"
                        "5. VISIÓN ESTRATÉGICA Y NATURALIDAD: Usa el snapshot solo como contexto factual sin repetir inventarios crudos; evita dividir automáticamente en '3 fases', '3 etapas' o '3 puntos' si nadie los ha pedido y respeta estrictamente el estilo de exposición (directo, detallado o contenido) de tu personalidad (nunca reportes cargueros sueltos en espera comercial).\n"
                        f"6. {style_rule}"
                    )
                    sp_prompt = (
                        self._build_first_turn_header(
                            sp, is_council_first=False, response_format=response_format
                        )
                        + council_brief
                        if not sp_cid
                        else council_brief
                    )

                    sp_res = self._run_public_step_safe(
                        sid,
                        sp,
                        sp_prompt,
                        sp_cid,
                        buffer_pass_check=True,
                        response_format=response_format,
                        snapshot_id_to_mark=sp_snap_mark,
                        campaign_rev_to_mark=sp_cmp_mark,
                        allow_fail=bool(interventions),
                    )
                    if sp_res:
                        total_tokens += int(sp_res.get("delta_tokens") or 0)
                        if not sp_res.get("skipped"):
                            interventions.append(sp_res)
                            if sp_res.get("interrupts") and first_interrupter is None:
                                first_interrupter = sp_res

                # Step 3: At most 1 short rebuttal if an advisor interrupted another
                if (
                    first_interrupter is not None
                    and self.cfg.get("debate_rebuttals", True)
                    and not self.cancel_event.is_set()
                ):
                    target_name = str(first_interrupter.get("interrupts", "")).lower()
                    challenged = next(
                        (
                            it["advisor"]
                            for it in interventions
                            if it["advisor"]["id"] != first_interrupter["advisor"]["id"]
                            and (
                                target_name in it["advisor"]["name"].lower()
                                or target_name in it["advisor"].get("short_tag", "").lower()
                            )
                        ),
                        lead,
                    )
                    if challenged["id"] != first_interrupter["advisor"]["id"]:
                        ch_cid = self.store.get_session(sid).get("advisor_conversations", {}).get(challenged["id"])
                        rebuttal_prompt = (
                            f"{fmt_prefix}"
                            f"[RÉPLICA BREVE DE MESA]\n"
                            f"{first_interrupter['advisor']['name']} ({first_interrupter['advisor']['role']}) "
                            f"te ha interrumpido diciendo:\n\"{first_interrupter['body'][:700]}\"\n\n"
                            "Responde con una réplica breve de máximo 2 o 3 frases para cerrar el punto ante el Director, sin usar herramientas."
                        )
                        reb_res = self._run_advisor_step(
                            sid,
                            challenged,
                            rebuttal_prompt,
                            ch_cid,
                            buffer_pass_check=False,
                            response_format=response_format,
                        )
                        if reb_res:
                            total_tokens += int(reb_res.get("delta_tokens") or 0)
                            if not reb_res.get("skipped"):
                                reb_res["is_rebuttal"] = True
                                interventions.append(reb_res)
                recorded_entries.extend(interventions)

            elapsed = round(time.time() - t0, 1)
            saved_report = None
            if response_format == "report" and recorded_entries and not self.cancel_event.is_set():
                saved_report = self.reports.save_report(
                    session=session,
                    prompt_text=prompt_text,
                    entries=recorded_entries,
                    mode=("directo" if direct_adv else "consejo"),
                    elapsed_seconds=elapsed,
                    total_tokens=total_tokens,
                )
                if saved_report:
                    self.broker.publish("report_saved", saved_report)

            norm_entries = [{**e, "text": e.get("text") or e.get("body") or ""} for e in recorded_entries]
            stances = parse_council_stances(norm_entries, prompt_text=prompt_text) if len(norm_entries) >= 2 else []
            has_conflict = any(
                e.get("interrupts") or e.get("has_objection")
                for e in recorded_entries
            )
            if not has_conflict and saved_internal_id:
                for h in (self.store.get_internal_deliberations(sid) or []):
                    if h.get("id") == saved_internal_id:
                        has_conflict = any(t.get("has_objection") for t in (h.get("turns") or []))
                        break
            stance_vals = {s.get("stance") for s in stances}
            if has_conflict or ("EN CONTRA" in stance_vals and "A FAVOR" in stance_vals):
                cons_state = "tension"
                cons_label = "TENSIÓN EN MESA"
            elif stance_vals == {"APORTE"}:
                cons_state = "info"
                cons_label = "SÍNTESIS DE MESA"
            elif len(stance_vals) > 1 or "CON RESERVAS" in stance_vals or "EN CONTRA" in stance_vals:
                cons_state = "mixed"
                cons_label = "ACUERDO CON MATICES"
            else:
                cons_state = "consensus"
                cons_label = "CONSENSO"
            consensus = {
                "state": cons_state,
                "label": cons_label,
                "stances": stances,
            } if stances else None
            self.broker.publish(
                "council_done",
                {
                    "session_id": sid,
                    "elapsed_seconds": elapsed,
                    "total_tokens": total_tokens,
                    "saved_report": saved_report,
                    "stances": stances,
                    "consensus": consensus,
                    "internal_id": saved_internal_id,
                    "stopped_early": stopped_early,
                },
            )
        except InterruptedError:
            self.broker.publish("turn_cancelled", {"session_id": sid})
        except Exception as exc:
            self.broker.publish("turn_error", {"session_id": sid, "error": str(exc)})
        finally:
            self._active_write_scopes = set()
            with self._lock:
                self.busy = False
                self.active_advisor_id = None
                self.deliberation_phase = None
                self.active_deliberation = None

    def stop_deliberation(self) -> dict[str, Any]:
        """Cuts active private deliberation immediately so advisors deliver final replies."""
        workers_to_stop: list[AdvisorProcess] = []
        with self._lock:
            phase = self.deliberation_phase
            in_private = self.busy and phase in ("triage", "internal")
            self.delib_stop_event.set()
            self.internal_cancel_event.set()
            if in_private and self.active_advisor_id and self.active_advisor_id in self.workers:
                workers_to_stop.append(self.workers[self.active_advisor_id])
        for w in workers_to_stop:
            w.stop()
        return {"ok": True, "stopped": in_private, "phase": phase}

    def cancel_turn(self) -> dict[str, Any]:
        with self._lock:
            was_busy = self.busy
            self.cancel_event.set()
            self.delib_stop_event.set()
            self.internal_cancel_event.set()
            workers = list(self.workers.values())
        for w in workers:
            w.stop()
        with self._lock:
            self.busy = False
            self.active_advisor_id = None
            self.deliberation_phase = None
        return {"ok": True, "cancelled": was_busy}


class NeuralTtsManager:
    """Synthesizes neural speech MP3 chunks via edge-tts with small LRU cache."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cache: OrderedDict[tuple[str, str, str, str], bytes] = OrderedDict()

    @staticmethod
    def is_available() -> bool:
        return edge_tts is not None

    @staticmethod
    def _format_rate(rate: float) -> str:
        pct = max(-50, min(100, round((rate - 1.0) * 100)))
        return f"{pct:+d}%"

    @staticmethod
    def _format_pitch(pitch: float) -> str:
        hz = max(-30, min(30, round((pitch - 1.0) * 50)))
        return f"{hz:+d}Hz"

    def list_voices(self, force: bool = False) -> list[dict[str, str]]:
        if not force and VOICES_CACHE_PATH.exists():
            try:
                cached = json.loads(VOICES_CACHE_PATH.read_text(encoding="utf-8"))
                if isinstance(cached, list) and cached:
                    return cached
            except Exception:
                pass

        if edge_tts is None:
            return FALLBACK_NEURAL_VOICES

        try:
            raw_voices = asyncio.run(edge_tts.list_voices())
            items: list[dict[str, str]] = []
            for v in raw_voices:
                locale = str(v.get("Locale", ""))
                if not (locale.startswith("es-") or locale in ("en-US", "en-GB")):
                    continue
                short = str(v.get("ShortName", ""))
                friendly = short.split("-")[-1].replace("Neural", "")
                items.append(
                    {
                        "id": short,
                        "name": f"{friendly} Neural ({locale})",
                        "locale": locale,
                        "gender": str(v.get("Gender", "")),
                    }
                )

            def sort_key(item: dict[str, str]) -> tuple[int, int, str]:
                loc = item["locale"]
                rank_loc = 0 if loc == "es-ES" else (1 if loc.startswith("es-") else 2)
                rank_fav = 0 if item["id"] in ("es-ES-XimenaNeural", "es-ES-ElviraNeural", "es-ES-AlvaroNeural") else 1
                return (rank_loc, rank_fav, item["name"])

            items.sort(key=sort_key)
            if items:
                DATA_DIR.mkdir(parents=True, exist_ok=True)
                VOICES_CACHE_PATH.write_text(
                    json.dumps(items, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                return items
        except Exception:
            pass
        return FALLBACK_NEURAL_VOICES

    def synthesize(
        self,
        text: str,
        voice: str = "es-ES-XimenaNeural",
        rate: float = 1.05,
        pitch: float = 0.98,
        voice_filter: str = "none",
    ) -> tuple[bytes, str, bool]:
        if edge_tts is None:
            raise RuntimeError("edge-tts no está instalado en el entorno.")
        clean = text.strip()
        if not clean:
            raise ValueError("Texto vacío.")
        flt = (voice_filter or "none").strip().lower()
        from alien_dsp import FORMANT_FACTOR_BY_FILTER, apply_alien_dsp_to_mp3_bytes

        comp = FORMANT_FACTOR_BY_FILTER.get(flt, 1.0)
        eff_rate = max(0.70, min(1.50, float(rate) * comp))
        rate_str = self._format_rate(eff_rate)
        pitch_str = self._format_pitch(float(pitch))
        voice_id = voice or "es-ES-XimenaNeural"
        key = (clean, voice_id, rate_str, pitch_str, flt)

        with self._lock:
            cached = self._cache.get(key)
            if cached is not None:
                self._cache.move_to_end(key)
                if flt not in ("", "none"):
                    return cached, "audio/wav", True
                return cached, "audio/mpeg", False

        async def _synth() -> bytes:
            comm = edge_tts.Communicate(
                clean, voice_id, rate=rate_str, pitch=pitch_str
            )
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    buf.extend(chunk["data"])
            return bytes(buf)

        raw_audio = asyncio.run(_synth())
        if not raw_audio:
            raise RuntimeError("No se recibió audio del servicio neural.")

        dsp_applied = False
        audio = raw_audio
        mime = "audio/mpeg"
        if flt not in ("", "none"):
            audio = apply_alien_dsp_to_mp3_bytes(raw_audio, flt)
            mime = "audio/wav"
            dsp_applied = True

        with self._lock:
            self._cache[key] = audio
            while len(self._cache) > 32:
                self._cache.popitem(last=False)
        return audio, mime, dsp_applied


class VramGuardFallback(RuntimeError):
    """Raised when GPU VRAM is tight so /api/tts/speak falls back cleanly to Edge."""


KOKORO_DIR = DATA_ROOT / "kokoro"

KOKORO_VOICE_PRESETS = [
    {"id": "blend:if_sara=0.70,bf_emma=0.30", "name": "Comandante Europea (Sara + Emma — perfil Inteligencia)", "group": "Español Neutro / Europeo"},
    {"id": "if_sara", "name": "Sara (Mujer clara europea)", "group": "Español Neutro / Europeo"},
    {"id": "bf_isabella", "name": "Isabella (Mujer aristocrática británica con fonética ES)", "group": "Español Neutro / Europeo"},
    {"id": "bf_emma", "name": "Emma (Mujer analítica sobria con fonética ES)", "group": "Español Neutro / Europeo"},
    {"id": "im_nicola", "name": "Nicola (Hombre firme europeo)", "group": "Español Neutro / Europeo"},
    {"id": "bm_daniel", "name": "Daniel (Hombre táctico británico con fonética ES)", "group": "Español Neutro / Europeo"},
    {"id": "bm_george", "name": "George (Hombre grave aristocrático con fonética ES)", "group": "Español Neutro / Europeo"},
    {"id": "blend:im_nicola=0.65,am_onyx=0.35", "name": "Split Guerrero (Nicola + Onyx grave — perfil Guerra)", "group": "Español Neutro / Europeo"},
    {"id": "blend:if_sara=0.65,af_nicole=0.35", "name": "Teladi Sibilante (Sara + Nicole susurro — perfil Comercio)", "group": "Español Neutro / Europeo"},
    {"id": "blend:im_nicola=0.60,bm_george=0.40", "name": "Paranid Triada (Nicola + George solemne — perfil Expansión)", "group": "Español Neutro / Europeo"},
    {"id": "blend:if_sara=0.65,bf_isabella=0.35", "name": "Diplomática Boron (Sara + Isabella)", "group": "Español Neutro / Europeo"},
    {"id": "blend:im_nicola=0.60,am_echo=0.40", "name": "Sintético / Droide (Nicola + Echo)", "group": "Español Neutro / Europeo"},
    {"id": "ef_dora", "name": "Dora (Mujer español latino — Kokoro nativa)", "group": "Español Latino (Kokoro nativa)"},
    {"id": "em_alex", "name": "Alex (Hombre español latino — Kokoro nativa)", "group": "Español Latino (Kokoro nativa)"},
    {"id": "em_santa", "name": "Santa (Hombre grave español latino — Kokoro nativa)", "group": "Español Latino (Kokoro nativa)"},
]


class LocalTtsManager:
    """Manages an isolated Kokoro-82M ONNX GPU/CPU subprocess with VRAM/RAM guard & auto-unload."""

    def __init__(self, broker: EventBroker, cfg: dict[str, Any]):
        self.broker = broker
        self.cfg = cfg
        self._lock = threading.Lock()
        self._init_lock = threading.Lock()
        self._procs: list[subprocess.Popen] = []
        self._pool: queue.Queue[subprocess.Popen] = queue.Queue()
        self._worker_locks: dict[int, threading.Lock] = {}
        self.device_in_use: str | None = None
        self.loading: bool = False
        self.vram_allocated_mb: int = 0
        self.ram_allocated_mb: int = 0
        self.last_used_at: float = 0.0
        self.last_error: str | None = None
        self.fallback_notice: str | None = None
        self.worker_speakers: list[str] = []
        self._idle_timer: threading.Timer | None = None
        self._cache: OrderedDict[tuple[str, str, str, str], bytes] = OrderedDict()
        self._gpu_cache: tuple[float, dict[str, Any]] = (0.0, {})

    def _alive_procs(self) -> list[subprocess.Popen]:
        return [p for p in self._procs if p is not None and p.poll() is None]

    def update_config(self, cfg: dict[str, Any]) -> None:
        restart_needed = False
        with self._lock:
            old_t = self.cfg.get("tts") or {}
            new_t = cfg.get("tts") or {}
            if (
                old_t.get("local_device") != new_t.get("local_device")
                or old_t.get("local_threads") != new_t.get("local_threads")
            ):
                restart_needed = bool(self._alive_procs())
            self.cfg = cfg
        if restart_needed:
            self.unload()
        else:
            self._schedule_idle_unload()

    @staticmethod
    def is_installed() -> bool:
        has_model = any(
            (KOKORO_DIR / fname).is_file()
            for fname in ("kokoro-v1.0.onnx", "kokoro-v1.0.int8.onnx", "kokoro-v1.0.fp16.onnx")
        )
        return (
            LOCAL_TTS_WORKER.is_file()
            and has_model
            and (KOKORO_DIR / "voices-v1.0.bin").is_file()
            and importlib.util.find_spec("kokoro_onnx") is not None
            and importlib.util.find_spec("onnxruntime") is not None
        )

    def query_gpu_stats(self, max_age: float = 2.5) -> dict[str, Any]:
        now = time.time()
        with self._lock:
            if now - self._gpu_cache[0] < max_age and self._gpu_cache[1]:
                return dict(self._gpu_cache[1])
        info: dict[str, Any] = {
            "gpu_available": False,
            "gpu_name": None,
            "gpu_vram_used_mb": 0,
            "gpu_vram_total_mb": 0,
            "gpu_vram_free_mb": 0,
        }
        try:
            cp = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,memory.used,memory.total,memory.free",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=2.0,
                creationflags=CREATE_NO_WINDOW,
                check=False,
            )
            if cp.returncode == 0 and cp.stdout.strip():
                parts = [p.strip() for p in cp.stdout.strip().splitlines()[0].split(",")]
                if len(parts) >= 4:
                    info = {
                        "gpu_available": True,
                        "gpu_name": parts[0],
                        "gpu_vram_used_mb": int(float(parts[1])),
                        "gpu_vram_total_mb": int(float(parts[2])),
                        "gpu_vram_free_mb": int(float(parts[3])),
                    }
        except Exception:
            pass
        with self._lock:
            self._gpu_cache = (now, info)
        return dict(info)

    def list_local_voices(self) -> list[dict[str, str]]:
        seen = {item["id"] for item in KOKORO_VOICE_PRESETS}
        extras = [
            {"id": sp, "name": f"{sp} (Kokoro base)", "group": "Voces Kokoro individuales"}
            for sp in self.worker_speakers
            if sp not in seen
        ]
        return list(KOKORO_VOICE_PRESETS) + extras

    def _schedule_idle_unload(self) -> None:
        with self._lock:
            if self._idle_timer is not None:
                self._idle_timer.cancel()
                self._idle_timer = None
            if not self._alive_procs():
                return
            ttl = int((self.cfg.get("tts") or {}).get("idle_unload_seconds", 90) or 0)
            if ttl <= 0:
                return
            t = threading.Timer(ttl, self._idle_check)
            t.daemon = True
            t.start()
            self._idle_timer = t

    def _idle_check(self) -> None:
        with self._lock:
            ttl = int((self.cfg.get("tts") or {}).get("idle_unload_seconds", 90) or 0)
            elapsed = time.time() - self.last_used_at
            alive = bool(self._alive_procs())
        if alive and ttl > 0 and elapsed >= ttl - 0.5:
            self.unload()

    def unload(self) -> dict[str, Any]:
        with self._lock:
            if self._idle_timer is not None:
                self._idle_timer.cancel()
                self._idle_timer = None
            procs = list(self._procs)
            self._procs.clear()
            self._worker_locks.clear()
            while True:
                try:
                    self._pool.get_nowait()
                except queue.Empty:
                    break
            self.loading = False
            self.device_in_use = None
            self.vram_allocated_mb = 0
            self.ram_allocated_mb = 0
        for proc in procs:
            if proc is None:
                continue
            try:
                if proc.stdin and proc.poll() is None:
                    proc.stdin.write(json.dumps({"id": "bye", "cmd": "shutdown"}) + "\n")
                    proc.stdin.flush()
                    proc.wait(timeout=2.0)
            except Exception:
                pass
            if proc.poll() is None:
                kill_process_tree(proc.pid)
        if procs:
            time.sleep(0.15)
        with self._lock:
            self._gpu_cache = (0.0, {})
        st = self.get_status()
        self.broker.publish("tts_status", st)
        return st

    def _spawn_single_worker(self, chosen_device: str, threads: int) -> tuple[subprocess.Popen, dict[str, Any]]:
        py_exe = Path(sys.executable)
        if py_exe.name.lower() == "pythonw.exe":
            con_exe = py_exe.with_name("python.exe")
            if con_exe.is_file():
                py_exe = con_exe

        cmd = [
            str(py_exe),
            "-u",
            str(LOCAL_TTS_WORKER),
            "--device",
            chosen_device,
            "--threads",
            str(threads),
            "--model-dir",
            str(KOKORO_DIR),
        ]
        worker_env = dict(os.environ)
        worker_env["PYTHONIOENCODING"] = "utf-8"
        worker_env["PYTHONUTF8"] = "1"
        proc = subprocess.Popen(
            cmd,
            cwd=str(ADVISOR_DIR),
            env=worker_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=CREATE_NO_WINDOW,
        )

        ready_msg: dict[str, Any] | None = None
        err_tail: deque[str] = deque(maxlen=40)

        def _drain_stderr() -> None:
            try:
                assert proc.stderr is not None
                for eline in proc.stderr:
                    clean_e = eline.rstrip("\r\n")
                    if clean_e:
                        err_tail.append(clean_e)
            except Exception:
                pass

        threading.Thread(target=_drain_stderr, daemon=True).start()

        assert proc.stdout is not None
        deadline = time.time() + 30.0
        while time.time() < deadline:
            line = proc.stdout.readline()
            if not line:
                if proc.poll() is not None:
                    break
                time.sleep(0.05)
                continue
            try:
                obj = json.loads(line.strip())
                if obj.get("event") == "ready":
                    ready_msg = obj
                    break
            except Exception:
                continue
        if not ready_msg:
            kill_process_tree(proc.pid)
            err_txt = " | ".join(list(err_tail)[-6:])
            raise RuntimeError("No se pudo iniciar Kokoro TTS: " + (err_txt[-500:] or "timeout/error"))
        return proc, ready_msg

    def _ensure_worker(self) -> None:
        with self._lock:
            if self._alive_procs():
                return

        with self._init_lock:
            with self._lock:
                if self._alive_procs():
                    return

            if not self.is_installed():
                raise RuntimeError("Kokoro ONNX no está instalado o faltan modelos en data/kokoro/.")

            tts_cfg = self.cfg.get("tts") or {}
            want_device = str(tts_cfg.get("local_device") or "auto").lower()
            threads = max(1, min(12, int(tts_cfg.get("local_threads") or 6)))
            min_free_vram = max(0, int(tts_cfg.get("min_free_vram_mb") or 650))
            vram_fallback = str(tts_cfg.get("vram_fallback") or "cpu").lower()

            chosen_device = want_device if want_device in ("auto", "cuda", "cpu") else "auto"
            if chosen_device in ("auto", "cuda"):
                gpu = self.query_gpu_stats(max_age=0.5)
                if not gpu.get("gpu_available"):
                    chosen_device = "cpu"
                elif min_free_vram > 0 and int(gpu.get("gpu_vram_free_mb") or 0) < min_free_vram:
                    msg = (
                        f"VRAM libre ({gpu.get('gpu_vram_free_mb')} MB < {min_free_vram} MB); "
                        f"ejecutando Kokoro en {'CPU' if vram_fallback == 'cpu' else 'Edge Neural'}."
                    )
                    with self._lock:
                        self.fallback_notice = msg
                    if vram_fallback == "edge":
                        self.broker.publish("tts_status", self.get_status())
                        raise VramGuardFallback(msg)
                    chosen_device = "cpu"
                else:
                    chosen_device = "cuda"

            try:
                import psutil  # type: ignore

                free_ram_mb = int(psutil.virtual_memory().available / (1024 * 1024))
            except Exception:
                free_ram_mb = 99999
            min_free_ram = int(tts_cfg.get("min_free_ram_mb") or 600)
            if min_free_ram > 0 and free_ram_mb < min_free_ram:
                msg = (
                    f"RAM libre crítica ({free_ram_mb} MB < {min_free_ram} MB); "
                    "usando Edge Neural (0% RAM/GPU)."
                )
                with self._lock:
                    self.fallback_notice = msg
                self.broker.publish("tts_status", self.get_status())
                raise VramGuardFallback(msg)

            # Single dedicated worker avoids CPU memory-bandwidth thrashing (2 concurrent FP32 models ran 2.4x slower)
            pool_size = 1
            worker_threads = threads

            with self._lock:
                self.loading = True
                self.last_error = None
                if chosen_device == "cuda":
                    self.fallback_notice = None
            self.broker.publish("tts_status", self.get_status())

            spawned: list[tuple[subprocess.Popen, dict[str, Any]]] = []
            spawn_errors: list[Exception] = []
            spawn_lock = threading.Lock()

            def _boot() -> None:
                try:
                    res = self._spawn_single_worker(chosen_device, worker_threads)
                    with spawn_lock:
                        spawned.append(res)
                except Exception as exc:
                    with spawn_lock:
                        spawn_errors.append(exc)

            try:
                boot_threads = [threading.Thread(target=_boot, daemon=True) for _ in range(pool_size)]
                for bt in boot_threads:
                    bt.start()
                for bt in boot_threads:
                    bt.join()
                if not spawned:
                    raise (spawn_errors[0] if spawn_errors else RuntimeError("Fallo iniciando pool Kokoro"))
            except Exception as exc:
                for sp_p, _ in spawned:
                    kill_process_tree(sp_p.pid)
                with self._lock:
                    self.loading = False
                    self.last_error = str(exc)
                self.broker.publish("tts_status", self.get_status())
                raise

            first_ready = spawned[0][1]
            with self._lock:
                while True:
                    try:
                        self._pool.get_nowait()
                    except queue.Empty:
                        break
                self._procs = [sp_p for sp_p, _ in spawned]
                self._worker_locks = {id(sp_p): threading.Lock() for sp_p in self._procs}
                for sp_p in self._procs:
                    self._pool.put(sp_p)
                self.loading = False
                self.device_in_use = first_ready.get("device") or chosen_device
                if chosen_device == "cuda" and self.device_in_use != "cuda":
                    self.fallback_notice = (
                        f"Se solicitó CUDA, pero Kokoro inició en {self.device_in_use.upper()} (respaldo por falta de DLLs o error GPU)."
                    )
                self.vram_allocated_mb = sum(int(rm.get("vram_allocated_mb") or 0) for _, rm in spawned)
                self.ram_allocated_mb = sum(int(rm.get("ram_allocated_mb") or 0) for _, rm in spawned)
                self.worker_speakers = list(first_ready.get("speakers") or [])
                self.last_used_at = time.time()
                self.last_error = None
            self._schedule_idle_unload()
            self.broker.publish("tts_status", self.get_status())

    def synthesize(
        self,
        text: str,
        speaker: str = "ef_dora",
        rate: float = 1.05,
        voice_filter: str = "none",
    ) -> bytes:
        clean = text.strip()
        if not clean:
            raise ValueError("Texto vacío.")
        sp = (speaker or "ef_dora").strip()
        flt = (voice_filter or "none").strip()
        speed_f = round(max(0.7, min(1.45, float(rate))), 2)
        key = (clean, sp, f"{speed_f:.2f}", flt)

        with self._lock:
            cached = self._cache.get(key)
            if cached is not None:
                self._cache.move_to_end(key)
                self.last_used_at = time.time()
                return cached

        self._ensure_worker()
        try:
            proc = self._pool.get(timeout=120.0)
        except queue.Empty as exc:
            raise RuntimeError("Cola de síntesis Kokoro saturada (timeout).") from exc
        worker_healthy = False
        try:
            if proc is None or proc.poll() is not None or not proc.stdin or not proc.stdout:
                raise RuntimeError("El worker Kokoro no está activo.")
            wlock = self._worker_locks.get(id(proc)) or threading.Lock()
            with wlock:
                req_id = uuid.uuid4().hex[:8]
                req_payload = {
                    "id": req_id,
                    "cmd": "speak",
                    "text": clean,
                    "speaker": sp,
                    "language": "es",
                    "speed": speed_f,
                    "voice_filter": flt,
                }
                proc.stdin.write(json.dumps(req_payload, ensure_ascii=True) + "\n")
                proc.stdin.flush()
                resp_line = proc.stdout.readline()
                if not resp_line:
                    raise RuntimeError("El worker Kokoro se cerró durante la síntesis.")
                resp = json.loads(resp_line)
                if not resp.get("ok"):
                    raise RuntimeError(resp.get("error") or "Error de síntesis Kokoro.")
                audio = base64.b64decode(resp["audio_b64"])
                worker_healthy = True

            with self._lock:
                if resp.get("vram_allocated_mb") is not None and len(self._procs) == 1:
                    self.vram_allocated_mb = int(resp.get("vram_allocated_mb") or 0)
                if resp.get("ram_allocated_mb") is not None and len(self._procs) == 1:
                    self.ram_allocated_mb = int(resp.get("ram_allocated_mb") or 0)
                self.last_used_at = time.time()
                self._cache[key] = audio
                while len(self._cache) > 64:
                    self._cache.popitem(last=False)
        finally:
            put_back = False
            with self._lock:
                still_tracked = proc in self._procs
            if worker_healthy and still_tracked and proc is not None and proc.poll() is None:
                self._pool.put(proc)
                put_back = True
            if not put_back:
                if proc is not None and proc.poll() is None:
                    kill_process_tree(proc.pid)
                with self._lock:
                    if proc in self._procs:
                        self._procs.remove(proc)
                        self._worker_locks.pop(id(proc), None)
                    remaining = self._alive_procs()
                if not remaining and still_tracked:
                    self.unload()

        self._schedule_idle_unload()
        self.broker.publish("tts_status", self.get_status())
        return audio

    def get_status(self) -> dict[str, Any]:
        gpu = self.query_gpu_stats(max_age=2.5)
        with self._lock:
            alive_list = self._alive_procs()
            alive = bool(alive_list)
            ttl = int((self.cfg.get("tts") or {}).get("idle_unload_seconds", 90) or 0)
            left = max(0, round(ttl - (time.time() - self.last_used_at))) if alive and ttl > 0 else 0
            dev_label = self.device_in_use
            if alive and len(alive_list) > 1 and dev_label == "cpu":
                dev_label = f"cpu x{len(alive_list)}"
            return {
                "installed": self.is_installed(),
                "loaded": alive,
                "loading": self.loading,
                "device": dev_label,
                "workers_count": len(alive_list),
                "vram_allocated_mb": self.vram_allocated_mb if alive else 0,
                "ram_allocated_mb": self.ram_allocated_mb if alive else 0,
                "idle_unload_seconds": ttl,
                "idle_seconds_left": left,
                "last_error": self.last_error,
                "fallback_notice": self.fallback_notice,
                **gpu,
            }


class AppContext:
    def __init__(self, auto_exit: bool = True):
        self.cfg = load_config()
        spec = get_profile_spec(self.cfg.get("universe"))
        self.cfg["universe"] = spec["id"]
        self.stop_event = threading.Event()
        self.broker = EventBroker(
            on_all_disconnected=(self.shutdown if auto_exit else None),
            grace_seconds=5.0,
        )
        self.roster = RosterManager(
            spec["roster_path"],
            council_rel_dir=spec["council_rel_dir"],
            default_roster=spec["default_roster"],
        )
        self.reports = ReportArchive(spec["reports_dir"])
        self.store = SessionStore(
            spec["sessions_path"],
            default_title=spec["default_title"],
            lead_id_getter=self.roster.get_lead_id,
        )
        self.mcp = McpManager(self.broker, self.cfg)
        self.alerts = AlertRuleStore(DATA_DIR / f"alerts_{spec['id']}.json", universe=spec["id"])
        self.snapshots = SnapshotManager(
            SNAPSHOT_PATH,
            self.mcp,
            self.broker,
            universe=spec["id"],
            alert_store=self.alerts,
            roster=self.roster,
        )
        self.campaign = CampaignMemoryStore(DATA_DIR / f"campaign_{spec['id']}.json", universe=spec["id"])
        self.fleet_plans = FleetPlansStore(DATA_DIR / f"fleet_plans_{spec['id']}.json", universe=spec["id"])
        self.council = CouncilCoordinator(
            self.broker, self.store, self.roster, self.reports, self.cfg,
            snapshots=self.snapshots, campaign=self.campaign, fleet_plans=self.fleet_plans,
        )
        self.tts = NeuralTtsManager()
        self.local_tts = LocalTtsManager(self.broker, self.cfg)
        self.stt = LocalSttManager()
        self.server: ThreadingHTTPServer | None = None
        self._poller_thread = threading.Thread(target=self._poll_loop, daemon=True)

    def switch_universe(self, target_universe: str) -> dict[str, Any]:
        spec = get_profile_spec(target_universe)
        with self.council._lock:
            if self.council.busy:
                raise RuntimeError("Espera a que el consejo termine antes de cambiar de universo.")
        self.council.stop_all_processes()
        self.snapshots.universe = spec["id"]
        snap_meta = self.snapshots.clear()
        self.cfg["universe"] = spec["id"]
        save_config(self.cfg)
        self.roster.set_source(spec["roster_path"], spec["council_rel_dir"], spec["default_roster"])
        self.reports.set_root(spec["reports_dir"])
        self.store.set_path(spec["sessions_path"], spec["default_title"])
        self.alerts.set_source(DATA_DIR / f"alerts_{spec['id']}.json", universe=spec["id"])
        self.campaign.set_source(DATA_DIR / f"campaign_{spec['id']}.json", universe=spec["id"])
        self.fleet_plans.set_source(DATA_DIR / f"fleet_plans_{spec['id']}.json", universe=spec["id"])
        self.council.update_config(self.cfg)
        self.broker.publish(
            "profile_switched",
            {
                "universe": spec["id"],
                "config": self.cfg,
                "roster": self.roster.get_roster(),
                "sessions": self.store.list_sessions(),
                "snapshot": snap_meta,
                "campaign": self.campaign.get_state(),
                "alerts_state": self.alerts.get_state(),
                "fleet_plans": self.fleet_plans.get_state(),
            },
        )
        return {
            "ok": True,
            "universe": spec["id"],
            "config": self.cfg,
            "roster": self.roster.get_roster(),
            "sessions": self.store.list_sessions(),
            "snapshot": snap_meta,
            "campaign": self.campaign.get_state(),
            "alerts_state": self.alerts.get_state(),
            "fleet_plans": self.fleet_plans.get_state(),
            "agent": self.council.get_state(),
        }

    def start_background(self) -> None:
        self._poller_thread.start()
        if self.cfg.get("auto_start_mcp", True):
            threading.Thread(target=self.mcp.start, daemon=True).start()

    def _poll_loop(self) -> None:
        last_sig = None
        last_tts_sig = None
        last_passive_snap = time.time()
        while not self.stop_event.wait(3.0):
            if self.broker.client_count() == 0:
                continue
            st = self.mcp.get_status(force_query=True)
            sig = (
                st.get("mcp_running"),
                st.get("managed"),
                st.get("connected"),
                st.get("ticking"),
                st.get("savegame_loaded"),
                st.get("paused"),
            )
            if sig != last_sig:
                last_sig = sig
                self.broker.publish("mcp_status", st)
            if st.get("connected") and st.get("savegame_loaded"):
                now_t = time.time()
                if not self.snapshots.has_snapshot():
                    snap_res = self.snapshots.refresh()
                    if not snap_res.get("ok"):
                        self.mcp._append_log(f"[SNAPSHOT] {snap_res.get('error', 'Error capturando snapshot')}")
                    last_passive_snap = now_t
                elif (
                    self.cfg.get("passive_alerts", True)
                    and st.get("ticking")
                    and not st.get("paused")
                    and (now_t - last_passive_snap) >= 20.0
                ):
                    last_passive_snap = now_t
                    snap_res = self.snapshots.refresh()
                    if not snap_res.get("ok"):
                        self.mcp._append_log(f"[SNAPSHOT] {snap_res.get('error', 'Error actualizando snapshot')}")
            tst = self.local_tts.get_status()
            tsig = (
                tst.get("loaded"),
                tst.get("loading"),
                tst.get("device"),
                int((tst.get("gpu_vram_free_mb") or 0) // 250),
                tst.get("idle_seconds_left") if tst.get("loaded") else 0,
            )
            if tsig != last_tts_sig:
                last_tts_sig = tsig
                self.broker.publish("tts_status", tst)

    def shutdown(self) -> None:
        if self.stop_event.is_set():
            return
        self.stop_event.set()
        self.council.stop_all_processes()
        self.local_tts.unload()
        if not self.cfg.get("keep_mcp_on_exit", False):
            self.mcp.stop()
        if self.server is not None:
            threading.Thread(target=self.server.shutdown, daemon=True).start()


def make_handler(ctx: AppContext):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, data: Any, status: int = 200) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}

        def _serve_file(self, base_dir: Path, rel_path: str) -> None:
            target = (base_dir / rel_path.lstrip("/")).resolve()
            if not str(target).startswith(str(base_dir.resolve())) or not target.is_file():
                self._send_json({"error": "Not found"}, status=404)
                return
            mime, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{mime or 'application/octet-stream'}")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path == "/api/events":
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()

                q = ctx.broker.subscribe()
                try:
                    init_payload = {
                        "agent": ctx.council.get_state(),
                        "mcp": ctx.mcp.get_status(force_query=True),
                        "snapshot": ctx.snapshots.get_meta(),
                        "snapshot_diff": ctx.snapshots.last_diff,
                        "tts_status": ctx.local_tts.get_status(),
                    }
                    self.wfile.write(
                        f"event: hello\ndata: {json.dumps(init_payload, ensure_ascii=False)}\n\n".encode("utf-8")
                    )
                    self.wfile.flush()
                    while not ctx.stop_event.is_set():
                        try:
                            msg = q.get(timeout=15.0)
                            self.wfile.write(msg.encode("utf-8"))
                            self.wfile.flush()
                        except queue.Empty:
                            self.wfile.write(b": keepalive\n\n")
                            self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    ctx.broker.unsubscribe(q)
                return

            if path == "/api/bootstrap":
                self._send_json(
                    {
                        "config": ctx.cfg,
                        "roster": ctx.roster.get_roster(),
                        "sessions": ctx.store.list_sessions(),
                        "agent": ctx.council.get_state(),
                        "mcp": ctx.mcp.get_status(force_query=True),
                        "mcp_logs": ctx.mcp.get_logs(),
                        "snapshot": ctx.snapshots.get_meta(),
                        "snapshot_diff": ctx.snapshots.last_diff,
                        "alerts_state": ctx.alerts.get_state(),
                        "campaign": ctx.campaign.get_state(),
                        "fleet_plans": ctx.fleet_plans.get_state(),
                        "affiliations": AFFILIATIONS_BY_UNIVERSE,
                        "archetypes": ARCHETYPE_TEMPLATES,
                        "stt_available": ctx.stt.is_installed(),
                        "models": get_suggested_models(ctx.cfg.get("llm")),
                        "llm_presets": PROVIDER_PRESETS,
                        "neural_tts_available": ctx.tts.is_available(),
                        "neural_voices": ctx.tts.list_voices(force=False),
                        "local_tts": ctx.local_tts.get_status(),
                        "local_voices": ctx.local_tts.list_local_voices(),
                    }
                )
                return

            if path == "/api/advisors":
                self._send_json(ctx.roster.get_roster())
                return

            if path.startswith("/api/advisors/personality"):
                qs = urllib.parse.parse_qs(parsed.query)
                adv_id = qs.get("id", [""])[0]
                try:
                    content = ctx.roster.read_personality(adv_id)
                    self._send_json({"id": adv_id, "content": content})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=404)
                return

            if path.startswith("/api/advisors/export"):
                qs = urllib.parse.parse_qs(parsed.query)
                adv_id = qs.get("id", [""])[0]
                try:
                    pkg = ctx.roster.export_advisor(adv_id)
                    self._send_json({"ok": True, "advisor": pkg})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=404)
                return

            if path == "/api/tts/voices":
                qs = urllib.parse.parse_qs(parsed.query)
                force = qs.get("refresh", ["0"])[0] == "1"
                self._send_json(
                    {
                        "available": ctx.tts.is_available(),
                        "voices": ctx.tts.list_voices(force=force),
                    }
                )
                return

            if path == "/api/tts/status":
                self._send_json(ctx.local_tts.get_status())
                return

            if path == "/api/tts/local-voices":
                self._send_json({"voices": ctx.local_tts.list_local_voices()})
                return

            if path == "/api/models":
                self._send_json({
                    "models": get_suggested_models(ctx.cfg.get("llm")),
                    "llm_presets": PROVIDER_PRESETS,
                })
                return

            if path == "/api/fleet-plans":
                self._send_json({"ok": True, "fleet_plans": ctx.fleet_plans.get_state()})
                return

            if path == "/api/reports":
                self._send_json({"reports": ctx.reports.list_reports(), "root": str(ctx.reports.root_dir)})
                return

            if path == "/api/deliberation":
                qs = urllib.parse.parse_qs(parsed.query)
                req_sid = qs.get("session_id", [None])[0]
                c_state = ctx.council.get_state()
                self._send_json(
                    {
                        "deliberation_phase": c_state.get("deliberation_phase"),
                        "active": c_state.get("active_deliberation"),
                        "history": ctx.store.get_internal_deliberations(req_sid),
                    }
                )
                return

            if path == "/api/reports/read":
                qs = urllib.parse.parse_qs(parsed.query)
                sub = qs.get("path", [""])[0]
                try:
                    content = ctx.reports.read_report(sub)
                    self._send_json({"sub_path": sub, "content": content})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=404)
                return

            if path == "/api/mcp/status":
                self._send_json(ctx.mcp.get_status(force_query=True))
                return

            if path == "/api/mcp/logs":
                self._send_json({"logs": ctx.mcp.get_logs()})
                return

            if path == "/api/snapshot/status":
                self._send_json(ctx.snapshots.get_meta())
                return

            if path == "/api/snapshot/details":
                self._send_json(ctx.snapshots.get_details())
                return

            if path == "/api/campaign":
                self._send_json(ctx.campaign.get_state())
                return

            if path == "/api/alerts":
                qs = urllib.parse.parse_qs(parsed.query)
                force_cat = qs.get("refresh", ["0"])[0] == "1"
                st_mcp = ctx.mcp.get_status(force_query=True)
                x4_ready = bool(
                    st_mcp.get("mcp_running")
                    and st_mcp.get("connected")
                    and st_mcp.get("savegame_loaded")
                )
                astate = ctx.alerts.get_state()
                cat = astate.get("known_catalog") or {}
                cat_empty = not (cat.get("sectors") or cat.get("ships"))
                cat_error = None
                if (force_cat or cat_empty) and x4_ready:
                    cat_res = ctx.snapshots.refresh_known_catalog()
                    if not cat_res.get("ok"):
                        cat_error = cat_res.get("error")
                    astate = ctx.alerts.get_state()
                snap_raw = (ctx.snapshots.get_details() or {}).get("raw")
                presets = build_alert_presets(
                    astate.get("known_catalog"),
                    raw_snapshot=snap_raw,
                    universe=ctx.cfg.get("universe", "vanilla"),
                )
                self._send_json({
                    "ok": True,
                    "alerts_state": astate,
                    "presets": presets,
                    "profile_labels": PROFILE_LABELS,
                    "x4_ready": x4_ready,
                    "catalog_error": cat_error,
                    "passive_alerts": ctx.cfg.get("passive_alerts", True),
                    "passive_alerts_voice": ctx.cfg.get("passive_alerts_voice", False),
                    "passive_alerts_interrupt": ctx.cfg.get("passive_alerts_interrupt", True),
                })
                return

            if path == "/api/alerts/catalog":
                qs = urllib.parse.parse_qs(parsed.query)
                force = qs.get("refresh", ["1"])[0] == "1"
                res = ctx.snapshots.refresh_known_catalog() if force else {"ok": True, "catalog": ctx.alerts.get_catalog()}
                astate = ctx.alerts.get_state()
                snap_raw = (ctx.snapshots.get_details() or {}).get("raw")
                presets = build_alert_presets(
                    astate.get("known_catalog"),
                    raw_snapshot=snap_raw,
                    universe=ctx.cfg.get("universe", "vanilla"),
                )
                self._send_json({**res, "alerts_state": astate, "presets": presets})
                return

            if path == "/favicon.ico":
                self._serve_file(ASSETS_DIR, "app-icon.ico")
                return

            if path.startswith("/assets/"):
                rel_asset = path[len("/assets/"):].lstrip("/")
                if rel_asset and ".." not in Path(rel_asset).parts and (CUSTOM_ASSETS_DIR / rel_asset).is_file():
                    self._serve_file(CUSTOM_ASSETS_DIR, rel_asset)
                else:
                    self._serve_file(ASSETS_DIR, path[len("/assets/"):])
                return

            if path == "/" or path == "/index.html":
                self._serve_file(UI_DIR, "index.html")
                return

            self._serve_file(UI_DIR, path)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path == "/api/stt/transcribe":
                try:
                    length = int(self.headers.get("Content-Length", "0") or 0)
                    if length <= 0 or length > 16 * 1024 * 1024:
                        raise ValueError("Tamaño de audio inválido para transcripción.")
                    wav_bytes = self.rfile.read(length)
                    qs = urllib.parse.parse_qs(parsed.query)
                    lang = qs.get("lang", ["es"])[0]
                    res = ctx.stt.transcribe_wav_bytes(wav_bytes, language=lang)
                    self._send_json(res)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            try:
                body = self._read_json()
            except Exception as exc:
                self._send_json({"error": f"JSON inválido: {exc}"}, status=400)
                return

            if path == "/api/alerts/system":
                cfg_changed = False
                for ck in ("passive_alerts", "passive_alerts_voice", "passive_alerts_interrupt"):
                    if ck in body:
                        ctx.cfg[ck] = bool(body[ck])
                        cfg_changed = True
                if cfg_changed:
                    save_config(ctx.cfg)
                sys_updates = body.get("system_rules") if isinstance(body.get("system_rules"), dict) else body
                astate = ctx.alerts.update_system_rules(sys_updates)
                ctx.broker.publish("alerts_updated", {"alerts_state": astate})
                self._send_json({"ok": True, "alerts_state": astate, "config": ctx.cfg, "profile_labels": PROFILE_LABELS})
                return

            if path == "/api/alerts/profile":
                prof = str(body.get("profile") or body.get("sensitivity_profile") or "balanced")
                astate = ctx.alerts.set_sensitivity_profile(prof)
                ctx.broker.publish("alerts_updated", {"alerts_state": astate})
                self._send_json({"ok": True, "alerts_state": astate, "profile_labels": PROFILE_LABELS})
                return

            if path == "/api/alerts/snooze":
                act = str(body.get("action") or "add").strip().lower()
                if act == "remove":
                    sid_sn = str(body.get("id") or "")
                    astate = ctx.alerts.remove_snooze(sid_sn)
                    ctx.broker.publish("alerts_updated", {"alerts_state": astate})
                    self._send_json({"ok": True, "alerts_state": astate})
                    return
                if act == "clear":
                    astate = ctx.alerts.clear_snoozes()
                    ctx.broker.publish("alerts_updated", {"alerts_state": astate})
                    self._send_json({"ok": True, "alerts_state": astate})
                    return
                entry, astate = ctx.alerts.add_snooze(
                    kind=str(body.get("kind") or "topic"),
                    target_id=str(body.get("target_id") or ""),
                    target_name=str(body.get("target_name") or ""),
                    duration_minutes=body.get("duration_minutes"),
                    mode=str(body.get("mode") or "timed"),
                    reason=str(body.get("reason") or ""),
                )
                ctx.broker.publish("alerts_updated", {"alerts_state": astate})
                self._send_json({"ok": True, "entry": entry, "alerts_state": astate})
                return

            if path == "/api/alerts/rules/save":
                try:
                    rule_in = body.get("rule") if isinstance(body.get("rule"), dict) else body
                    rule, astate = ctx.alerts.save_rule(rule_in)
                    snap_raw = (ctx.snapshots.get_details() or {}).get("raw")
                    presets = build_alert_presets(
                        astate.get("known_catalog"),
                        raw_snapshot=snap_raw,
                        universe=ctx.cfg.get("universe", "vanilla"),
                    )
                    self._send_json({"ok": True, "rule": rule, "alerts_state": astate, "presets": presets})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/alerts/rules/toggle":
                rid = str(body.get("id") or "")
                en = body.get("enabled") if "enabled" in body else None
                astate = ctx.alerts.toggle_rule(rid, enabled=en)
                self._send_json({"ok": True, "alerts_state": astate})
                return

            if path == "/api/alerts/rules/delete":
                rid = str(body.get("id") or "")
                astate = ctx.alerts.delete_rule(rid)
                self._send_json({"ok": True, "alerts_state": astate})
                return

            if path == "/api/alerts/history/clear":
                astate = ctx.alerts.clear_history()
                self._send_json({"ok": True, "alerts_state": astate})
                return

            if path == "/api/alerts/test":
                try:
                    raw_rule = body.get("rule") if isinstance(body.get("rule"), dict) else None
                    rid = str(body.get("rule_id") or "")
                    if raw_rule is not None:
                        san = ctx.alerts._sanitize_rule({**raw_rule, "enabled": True}, catalog=ctx.alerts.get_catalog())
                        rules_to_test = [san]
                    elif rid:
                        rules_to_test = [
                            {**r, "enabled": True}
                            for r in ctx.alerts.get_custom_rules()
                            if r.get("id") == rid
                        ]
                    else:
                        rules_to_test = [
                            r for r in ctx.alerts.get_custom_rules() if r.get("enabled", True)
                        ]

                    if not rules_to_test:
                        self._send_json({"ok": True, "live": False, "results": []})
                        return

                    live_scan = ctx.snapshots.scan_watch_spec_live(rules_to_test)
                    scan_raw = live_scan if live_scan is not None else ((ctx.snapshots.get_details() or {}).get("raw") or {})
                    results = ctx.snapshots.battle_tracker.preview_custom_rules(scan_raw, rules_to_test)
                    self._send_json({
                        "ok": True,
                        "live": live_scan is not None,
                        "scanned_count": len(scan_raw.get("observed_ships") or []),
                        "results": results,
                    })
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/campaign/meta":
                cstate = ctx.campaign.update_meta(
                    affiliation=body.get("affiliation"),
                    objective=body.get("objective"),
                )
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate})
                return

            if path == "/api/campaign/objectives/add":
                try:
                    cstate, goal = ctx.campaign.add_objective(
                        title=str(body.get("title") or ""),
                        description=str(body.get("description") or ""),
                        status=str(body.get("status") or "active"),
                        priority=str(body.get("priority") or "high"),
                        horizon=str(body.get("horizon") or "medium"),
                        seat=str(body.get("seat") or "COUNCIL"),
                        is_primary=bool(body.get("is_primary", False)),
                        progress=int(body.get("progress") or 0),
                        progress_mode=str(body.get("progress_mode") or "auto"),
                        notes=str(body.get("notes") or ""),
                        tags=body.get("tags"),
                    )
                    ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                    self._send_json({"ok": True, "campaign": cstate, "objective": goal})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/campaign/objectives/update":
                try:
                    gid = str(body.get("id") or "")
                    cstate, goal = ctx.campaign.update_objective(
                        gid,
                        title=body.get("title") if "title" in body else None,
                        description=body.get("description") if "description" in body else None,
                        status=body.get("status") if "status" in body else None,
                        priority=body.get("priority") if "priority" in body else None,
                        horizon=body.get("horizon") if "horizon" in body else None,
                        seat=body.get("seat") if "seat" in body else None,
                        is_primary=body.get("is_primary") if "is_primary" in body else None,
                        progress=body.get("progress") if "progress" in body else None,
                        progress_mode=body.get("progress_mode") if "progress_mode" in body else None,
                        notes=body.get("notes") if "notes" in body else None,
                        tags=body.get("tags") if "tags" in body else None,
                    )
                    if goal is None:
                        self._send_json({"error": "Objetivo no encontrado."}, status=404)
                        return
                    ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                    self._send_json({"ok": True, "campaign": cstate, "objective": goal})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/campaign/objectives/primary":
                cstate, goal = ctx.campaign.set_primary_objective(str(body.get("id") or ""))
                if goal is None:
                    self._send_json({"error": "Objetivo no encontrado."}, status=404)
                    return
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate, "objective": goal})
                return

            if path == "/api/campaign/objectives/delete":
                cstate, goal = ctx.campaign.delete_objective(str(body.get("id") or ""))
                if goal is None:
                    self._send_json({"error": "Objetivo no encontrado."}, status=404)
                    return
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate})
                return

            if path == "/api/campaign/chronicle/add":
                try:
                    cstate = ctx.campaign.add_chronicle(
                        text=str(body.get("text") or ""),
                        author=str(body.get("author") or "Director"),
                        goal_id=str(body.get("goal_id") or "").strip() or None,
                        category=str(body.get("category") or "acuerdo"),
                    )
                    ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                    self._send_json({"ok": True, "campaign": cstate})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/campaign/chronicle/update":
                cstate = ctx.campaign.update_chronicle_item(
                    str(body.get("id") or ""),
                    text=body.get("text") if "text" in body else None,
                    category=body.get("category") if "category" in body else None,
                    goal_id=(str(body.get("goal_id") or "").strip() or None) if "goal_id" in body else "__UNSET__",
                )
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate})
                return

            if path == "/api/campaign/chronicle/delete":
                cstate = ctx.campaign.delete_chronicle(str(body.get("id") or ""))
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate})
                return

            if path == "/api/campaign/checklist/add":
                raw_text = str(body.get("extract_from") or "")
                items = (
                    ctx.campaign.extract_tasks_from_text(raw_text)
                    if raw_text.strip()
                    else [str(x) for x in (body.get("items") or ([body.get("text")] if body.get("text") else []))]
                )
                cstate = ctx.campaign.add_checklist_items(
                    items,
                    source=str(body.get("source") or "Consejo"),
                    goal_id=str(body.get("goal_id") or "").strip() or None,
                    priority=str(body.get("priority") or "normal"),
                    seat=str(body.get("seat") or ""),
                )
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate})
                return

            if path == "/api/campaign/checklist/update":
                cstate = ctx.campaign.update_checklist_item(
                    str(body.get("id") or ""),
                    text=body.get("text") if "text" in body else None,
                    done=body.get("done") if "done" in body else None,
                    goal_id=(str(body.get("goal_id") or "").strip() or None) if "goal_id" in body else "__UNSET__",
                    priority=body.get("priority") if "priority" in body else None,
                    seat=body.get("seat") if "seat" in body else None,
                )
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate})
                return

            if path == "/api/campaign/checklist/toggle":
                cstate = ctx.campaign.toggle_checklist(
                    str(body.get("id") or ""),
                    body.get("done") if "done" in body else None,
                )
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate})
                return

            if path == "/api/campaign/checklist/delete":
                if body.get("clear_done"):
                    cstate = ctx.campaign.clear_done_checklist()
                else:
                    cstate = ctx.campaign.delete_checklist(str(body.get("id") or ""))
                ctx.broker.publish("campaign_updated", {"campaign": cstate, "actions": []})
                self._send_json({"ok": True, "campaign": cstate})
                return

            if path == "/api/chat/send":
                try:
                    res = ctx.council.send_user_message(
                        text=str(body.get("text", "")),
                        session_id=body.get("session_id"),
                        target_advisor=body.get("target_advisor"),
                        target_advisors=body.get("target_advisors"),
                        response_format=str(body.get("response_format") or "voice"),
                        telemetry_mode=str(body.get("telemetry_mode") or "cache"),
                        deliberate=bool(body.get("deliberate", False)),
                    )
                    self._send_json(res)
                except RuntimeError as exc:
                    self._send_json({"error": str(exc)}, status=409)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/chat/stop-deliberation":
                self._send_json(ctx.council.stop_deliberation())
                return

            if path == "/api/chat/cancel":
                self._send_json(ctx.council.cancel_turn())
                return

            if path == "/api/advisors/toggle":
                try:
                    roster = ctx.roster.toggle_active(
                        str(body.get("id", "")), bool(body.get("active", True))
                    )
                    ctx.broker.publish("roster_updated", roster)
                    self._send_json({"ok": True, "roster": roster})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/advisors/create":
                try:
                    res = ctx.roster.create_advisor(body)
                    ctx.broker.publish("roster_updated", res["roster"])
                    self._send_json({"ok": True, **res})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/advisors/import":
                try:
                    res = ctx.roster.import_advisor(body)
                    ctx.broker.publish("roster_updated", res["roster"])
                    self._send_json({"ok": True, **res})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/advisors/update":
                try:
                    adv_id = str(body.get("id", ""))
                    roster = ctx.roster.update_advisor(adv_id, body)
                    ctx.council.stop_all_processes()
                    ctx.broker.publish("roster_updated", roster)
                    self._send_json({"ok": True, "roster": roster})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/advisors/delete":
                try:
                    adv_id = str(body.get("id", ""))
                    roster = ctx.roster.delete_advisor(adv_id)
                    ctx.store.purge_advisor_from_sessions(adv_id)
                    ctx.council.stop_all_processes()
                    ctx.broker.publish("roster_updated", roster)
                    self._send_json({"ok": True, "roster": roster})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/sessions/create":
                title = body.get("title")
                conv_id = (body.get("conversation_id") or "").strip() or None
                session = ctx.store.create_session(title=title, conversation_id=conv_id)
                ctx.council.stop_all_processes()
                self._send_json({"session": session, "sessions": ctx.store.list_sessions()})
                return

            if path == "/api/sessions/select":
                sid = str(body.get("session_id", ""))
                session = ctx.store.set_active(sid)
                if not session:
                    self._send_json({"error": "Sesión no encontrada"}, status=404)
                    return
                ctx.council.stop_all_processes()
                self._send_json({"session": session, "sessions": ctx.store.list_sessions()})
                return

            if path == "/api/sessions/delete":
                sid = str(body.get("session_id", ""))
                ctx.council.stop_all_processes()
                sessions = ctx.store.delete_session(sid)
                self._send_json({"sessions": sessions})
                return

            if path == "/api/sessions/link":
                sid = str(body.get("session_id", ""))
                lead_fallback = ctx.roster.get_lead_id() or ""
                adv_id = str(body.get("advisor_id") or lead_fallback).strip()
                conv_id = str(body.get("conversation_id", "")).strip()
                if not adv_id:
                    self._send_json({"error": "No hay consejeros disponibles para vincular"}, status=400)
                    return
                if not conv_id:
                    self._send_json({"error": "conversation_id requerido"}, status=400)
                    return
                ctx.store.update_advisor_conversation(sid, adv_id, conv_id)
                ctx.council.stop_all_processes()
                self._send_json({"ok": True, "sessions": ctx.store.list_sessions()})
                return

            if path == "/api/sessions/compact":
                sid = str(body.get("session_id") or ctx.store.list_sessions().get("active_id") or "")
                adv_id = (body.get("advisor_id") or "").strip() or None
                ctx.council.stop_all_processes()
                res = ctx.store.compact_session_advisors(sid, advisor_id=adv_id)
                self._send_json({**res, "sessions": ctx.store.list_sessions()})
                return

            if path == "/api/mcp/start":
                self._send_json(ctx.mcp.start())
                return

            if path == "/api/mcp/stop":
                self._send_json(ctx.mcp.stop(include_external=True))
                return

            if path == "/api/mcp/unstick-call":
                self._send_json(ctx.mcp.run_unstick_call_script())
                return

            if path == "/api/snapshot/refresh":
                try:
                    self._send_json(ctx.snapshots.refresh())
                except Exception as exc:
                    self._send_json(
                        {"ok": False, "error": f"Error interno al guardar snapshot: {exc}", "snapshot": ctx.snapshots.get_meta()},
                        status=500,
                    )
                return

            if path == "/api/reports/open-folder":
                rdir = ctx.reports.root_dir
                rdir.mkdir(parents=True, exist_ok=True)
                sub = str(body.get("category") or "").strip()
                target = (rdir / sub).resolve() if sub else rdir.resolve()
                if not str(target).startswith(str(rdir.resolve())) or not target.exists():
                    target = rdir.resolve()
                if sys.platform == "win32":
                    subprocess.Popen(["explorer", str(target)])
                self._send_json({"ok": True, "path": str(target)})
                return

            if path == "/api/reports/delete":
                sub = str(body.get("path") or body.get("sub_path") or "").strip()
                try:
                    ctx.reports.delete_report(sub)
                    self._send_json({"ok": True, "reports": ctx.reports.list_reports(), "root": str(ctx.reports.root_dir)})
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc)}, status=404)
                return

            if path == "/api/tts/unload":
                self._send_json({"ok": True, "status": ctx.local_tts.unload()})
                return

            if path == "/api/tts/speak":
                try:
                    tts_cfg = ctx.cfg.get("tts") or {}
                    req_engine = str(body.get("engine") or tts_cfg.get("engine") or "edge").lower()
                    text_in = str(body.get("text", ""))
                    rate_in = float(body.get("rate", 1.05))
                    pitch_in = float(body.get("pitch", 0.98))
                    edge_voice = str(body.get("voice") or tts_cfg.get("voice_name") or "es-ES-XimenaNeural")
                    local_sp = str(body.get("local_speaker") or "ef_dora")
                    vfilter = str(body.get("voice_filter") or "none")

                    used_engine = req_engine
                    notice = ""
                    content_type = "audio/mpeg"
                    audio: bytes

                    if req_engine in ("kokoro", "xtts"):
                        try:
                            audio = ctx.local_tts.synthesize(
                                text=text_in,
                                speaker=local_sp,
                                rate=rate_in,
                                voice_filter=vfilter,
                            )
                            content_type = "audio/wav"
                            used_engine = "kokoro"
                        except VramGuardFallback as fb:
                            notice = str(fb)
                            audio, content_type, dsp_used = ctx.tts.synthesize(
                                text=text_in, voice=edge_voice, rate=rate_in, pitch=pitch_in, voice_filter=vfilter
                            )
                            used_engine = "edge-fallback-dsp" if dsp_used else "edge-fallback"
                        except RuntimeError as rt:
                            notice = str(rt)
                            audio, content_type, dsp_used = ctx.tts.synthesize(
                                text=text_in, voice=edge_voice, rate=rate_in, pitch=pitch_in, voice_filter=vfilter
                            )
                            used_engine = "edge-fallback-dsp" if dsp_used else "edge-fallback"
                    else:
                        audio, content_type, dsp_used = ctx.tts.synthesize(
                            text=text_in, voice=edge_voice, rate=rate_in, pitch=pitch_in, voice_filter=vfilter
                        )
                        used_engine = "edge-dsp" if dsp_used else "edge"

                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Length", str(len(audio)))
                    self.send_header("X-TTS-Engine-Used", used_engine)
                    if notice:
                        self.send_header("X-TTS-Notice", notice.encode("ascii", "ignore").decode("ascii")[:180])
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(audio)
                except ValueError as exc:
                    self._send_json({"error": str(exc)}, status=400)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=503)
                return

            if path == "/api/profile/switch":
                try:
                    target_u = str(body.get("universe") or "vanilla")
                    self._send_json(ctx.switch_universe(target_u))
                except RuntimeError as exc:
                    self._send_json({"error": str(exc)}, status=409)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/llm/test":
                try:
                    test_llm = dict(ctx.cfg.get("llm") or {})
                    if isinstance(body.get("llm"), dict):
                        for k, v in body["llm"].items():
                            if k == "api_key" and str(v) == "__KEEP__":
                                continue
                            test_llm[k] = v
                    res = list_remote_models(
                        test_llm, agy_resolver=lambda: resolve_agy_path({**ctx.cfg, "llm": test_llm})
                    )
                    self._send_json(res)
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc), "models": []})
                return

            if path == "/api/identity":
                target_u = "swi" if str(body.get("universe") or ctx.cfg.get("universe") or "vanilla") == "swi" else "vanilla"
                cur_id = ctx.cfg.setdefault("org_identity", {})
                cur_u = dict(cur_id.get(target_u) or {})
                if "org_name" in body:
                    cur_u["org_name"] = str(body.get("org_name") or "").strip()[:80]
                if "council_name" in body:
                    cur_u["council_name"] = str(body.get("council_name") or "").strip()[:80]
                if "logo" in body:
                    logo_val = str(body.get("logo") or "")
                    cur_u["logo"] = logo_val if len(logo_val) <= 600_000 else cur_u.get("logo", "")
                cur_id[target_u] = cur_u
                save_config(ctx.cfg)
                ctx.broker.publish("identity_updated", {"org_identity": cur_id})
                self._send_json({"ok": True, "org_identity": cur_id})
                return

            if path == "/api/fleet-plans/template/save":
                tpl = ctx.fleet_plans.save_template(body.get("template") or body)
                fp = ctx.fleet_plans.get_state()
                ctx.broker.publish("fleet_plans_updated", {"fleet_plans": fp})
                self._send_json({"ok": True, "template": tpl, "fleet_plans": fp})
                return

            if path == "/api/fleet-plans/template/delete":
                ctx.fleet_plans.delete_template(str(body.get("id") or ""))
                fp = ctx.fleet_plans.get_state()
                ctx.broker.publish("fleet_plans_updated", {"fleet_plans": fp})
                self._send_json({"ok": True, "fleet_plans": fp})
                return

            if path == "/api/fleet-plans/org/save":
                fl = ctx.fleet_plans.save_fleet_org(body.get("fleet") or body)
                fp = ctx.fleet_plans.get_state()
                ctx.broker.publish("fleet_plans_updated", {"fleet_plans": fp})
                self._send_json({"ok": True, "fleet": fl, "fleet_plans": fp})
                return

            if path == "/api/fleet-plans/org/delete":
                ctx.fleet_plans.delete_fleet_org(str(body.get("id") or ""))
                fp = ctx.fleet_plans.get_state()
                ctx.broker.publish("fleet_plans_updated", {"fleet_plans": fp})
                self._send_json({"ok": True, "fleet_plans": fp})
                return

            if path == "/api/fleet-plans/build/save":
                pl = ctx.fleet_plans.save_build_plan(body.get("plan") or body)
                fp = ctx.fleet_plans.get_state()
                ctx.broker.publish("fleet_plans_updated", {"fleet_plans": fp})
                self._send_json({"ok": True, "plan": pl, "fleet_plans": fp})
                return

            if path == "/api/fleet-plans/build/delete":
                ctx.fleet_plans.delete_build_plan(str(body.get("id") or ""))
                fp = ctx.fleet_plans.get_state()
                ctx.broker.publish("fleet_plans_updated", {"fleet_plans": fp})
                self._send_json({"ok": True, "fleet_plans": fp})
                return

            if path == "/api/config":
                llm_changed = False
                for key in (
                    "auto_start_mcp",
                    "keep_mcp_on_exit",
                    "advisor_roleplay_prefix",
                    "debate_rebuttals",
                    "passive_alerts",
                    "passive_alerts_voice",
                    "passive_alerts_interrupt",
                    "stt_auto_send",
                    "mcp_script_path",
                ):
                    if key in body:
                        ctx.cfg[key] = body[key]
                if "default_model" in body:
                    new_dm = normalize_model(body.get("default_model"), DEFAULT_LEAD_MODEL) or DEFAULT_LEAD_MODEL
                    if new_dm != ctx.cfg.get("default_model"):
                        ctx.cfg["default_model"] = new_dm
                        llm_changed = True
                if isinstance(body.get("llm"), dict):
                    cur_llm = dict(ctx.cfg.get("llm") or {})
                    for lk in ("provider", "preset", "base_url", "api_key", "api_key_env", "cli_path", "temperature", "timeout_seconds"):
                        if lk in body["llm"]:
                            if lk == "api_key" and str(body["llm"][lk]) == "__KEEP__":
                                continue
                            cur_llm[lk] = body["llm"][lk]
                    if cur_llm != ctx.cfg.get("llm"):
                        ctx.cfg["llm"] = cur_llm
                        llm_changed = True
                if llm_changed:
                    ctx.council.stop_all_processes()
                ctx.cfg["default_effort"] = "medium"
                if isinstance(body.get("tts"), dict):
                    ctx.cfg["tts"].update(body["tts"])
                save_config(ctx.cfg)
                ctx.mcp.update_config(ctx.cfg)
                ctx.council.update_config(ctx.cfg)
                ctx.local_tts.update_config(ctx.cfg)
                self._send_json({
                    "ok": True,
                    "config": ctx.cfg,
                    "models": get_suggested_models(ctx.cfg.get("llm")),
                    "local_tts": ctx.local_tts.get_status(),
                })
                return

            if path == "/api/shutdown":
                self._send_json({"ok": True})
                threading.Thread(target=ctx.shutdown, daemon=True).start()
                return

            self._send_json({"error": "Endpoint no encontrado"}, status=404)

    return Handler


def start_server(port: int = 8780, auto_exit: bool = True) -> tuple[AppContext, ThreadingHTTPServer, int]:
    ctx = AppContext(auto_exit=auto_exit)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(ctx))
    actual_port = httpd.server_address[1]
    ctx.server = httpd
    ctx.start_background()
    return ctx, httpd, actual_port


def main() -> None:
    ap = argparse.ArgumentParser(description="X4 Council Prototype desktop server")
    ap.add_argument("--port", type=int, default=8780)
    ap.add_argument("--no-auto-exit", action="store_true")
    args = ap.parse_args()

    ctx, httpd, actual_port = start_server(
        port=args.port, auto_exit=not args.no_auto_exit
    )
    print(f"X4 Council Prototype escuchando en http://127.0.0.1:{actual_port}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        ctx.shutdown()


if __name__ == "__main__":
    main()
