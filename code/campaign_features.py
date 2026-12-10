#!/usr/bin/env python3
"""Campaign chronicle, checklist, archetypes, snapshot diff alerts, stances, and offline Whisper STT."""

from __future__ import annotations

import io
import json
from pathlib import Path
import re
import threading
import time
from typing import Any
import uuid

AFFILIATIONS_BY_UNIVERSE: dict[str, list[dict[str, str]]] = {
    "vanilla": [
        {"id": "independent", "label": "Corporación Independiente", "prompt": "El jugador opera como corporación independiente neutral."},
        {"id": "argon", "label": "Aliado de Federación Argon", "prompt": "El jugador favorece alianzas e intereses estratégicos de la Federación Argon."},
        {"id": "terran", "label": "Alineado Protectorado Terran / Segaris", "prompt": "El jugador prioriza tecnología y diplomacia Terran / Pioneros de Segaris."},
        {"id": "teladi", "label": "Socio Compañía Teladi", "prompt": "El jugador prioriza acuerdos comerciales y astilleros de la Compañía Teladi."},
        {"id": "split", "label": "Clan / Corsarios Split", "prompt": "El jugador adopta doctrina agresiva pro-Split."},
        {"id": "paranid", "label": "Alineado Sacro Reino / Pontífice", "prompt": "El jugador favorece diplomacia y flotas Paranid."},
        {"id": "boron", "label": "Alineado Reino de Boron", "prompt": "El jugador prioriza cooperación con el Reino de Boron."},
    ],
    "swi": [
        {"id": "independent", "label": "Sindicato / Mercenario Independiente", "prompt": "El jugador opera como fuerza independiente / mercenaria en el Borde Exterior sin someterse a ningún bloque."},
        {"id": "empire", "label": "Imperio Galáctico / Remanente Imperial", "prompt": "El jugador sirve o colabora estrechamente con el Imperio Galáctico y su doctrina naval pesada."},
        {"id": "republic", "label": "Alianza Rebelde / Nueva República", "prompt": "El jugador apoya a la Alianza Rebelde / Nueva República y su guerra contra la tiranía imperial."},
        {"id": "mandalorian", "label": "Clanes Mandalorianos", "prompt": "El jugador sigue el código marcial mandaloriano, priorizando blindaje Beskar, cazas de élite y honor en combate."},
        {"id": "hutt", "label": "Cártel Hutt / Bajos Fondos", "prompt": "El jugador opera dentro de redes de contrabando, especia, cazarrecompensas y pactos con el Cártel Hutt."},
        {"id": "chiss", "label": "Ascendencia Chiss", "prompt": "El jugador prioriza la defensa expansionaria y precisión táctica de la Ascendencia Chiss."},
    ],
}

ARCHETYPE_TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "mandalorian",
        "universe": "swi",
        "label": "⚔ SWI: Guerrero Mandaloriano (Split Gravel)",
        "name_hint": "Vek Ordo",
        "role": "Asalto y Blindaje (Mandaloriano)",
        "short_tag": "MANDO",
        "color": "#f59e0b",
        "avatar": "/assets/swi-war.jpg",
        "voice": "es-ES-AlvaroNeural",
        "local_speaker": "blend:im_nicola=0.65,am_onyx=0.35",
        "voice_filter": "split_gravel",
        "rate": 1.03,
        "pitch": 0.88,
        "personality": (
            "# Perfil — Guerrero Mandaloriano\n\n"
            "- **Especie / Facción:** Humano Mandaloriano del Clan Ordo.\n"
            "- **Doctrina:** Blindaje sólido, cazas agresivos y cero cobardía ante escoltas hostiles.\n"
            "- **Trato:** Directo, marcial (*Comandante* / *Alor*), desprecia cargueros desarmados.\n"
        ),
    },
    {
        "id": "imperial_intel",
        "universe": "swi",
        "label": "🛰 SWI: Oficial de Inteligencia ISB / Chiss",
        "name_hint": "Comandante Kael",
        "role": "Inteligencia Naval (ISB/Chiss)",
        "short_tag": "ISB",
        "color": "#38bdf8",
        "avatar": "/assets/swi-intel.jpg",
        "voice": "es-ES-XimenaNeural",
        "local_speaker": "bf_isabella",
        "voice_filter": "none",
        "rate": 1.08,
        "pitch": 0.97,
        "personality": (
            "# Perfil — Oficial de Inteligencia Naval\n\n"
            "- **Doctrina:** Vigilancia total de hipervías, análisis frío de contrabando y superioridad logística.\n"
            "- **Trato:** Impecable, clínico y calculador.\n"
        ),
    },
    {
        "id": "hutt_broker",
        "universe": "swi",
        "label": "💰 SWI: Consigliere Falleen / Sindicato",
        "name_hint": "Kassra Vos",
        "role": "Comercio, Especia y Tibanna",
        "short_tag": "SINDICATO",
        "color": "#22c55e",
        "avatar": "/assets/swi-trade.jpg",
        "voice": "es-ES-ElviraNeural",
        "local_speaker": "blend:if_sara=0.65,af_nicole=0.35",
        "voice_filter": "teladi_sibilant",
        "rate": 1.13,
        "pitch": 1.06,
        "personality": (
            "# Perfil — Broker de Sindicato Falleen\n\n"
            "- **Doctrina:** Márgenes altos, rutas de Tibanna y especia, cero sentimentalismos.\n"
            "- **Trato:** Cortés pero incisivo sobre créditos ociosos.\n"
        ),
    },
    {
        "id": "separatist_droid",
        "universe": "swi",
        "label": "🤖 SWI: Droide Táctico / Tecno Unión",
        "name_hint": "Unidad KR-7",
        "role": "Logística de Astilleros e I+D",
        "short_tag": "DROIDE",
        "color": "#ef4444",
        "avatar": "/assets/swi-rd.jpg",
        "voice": "es-ES-AlvaroNeural",
        "local_speaker": "blend:im_nicola=0.60,am_echo=0.40",
        "voice_filter": "droid_vocoder",
        "rate": 0.99,
        "pitch": 0.94,
        "personality": (
            "# Perfil — Droide Súper Táctico\n\n"
            "- **Doctrina:** Cadenas de producción optimizadas al decimal, probabilidades de éxito y cero tolerancia a cuellos de botella.\n"
            "- **Trato:** Lógico, cínico con los errores orgánicos.\n"
        ),
    },
    {
        "id": "boron_scientist",
        "universe": "vanilla",
        "label": "🌊 X4: Científico e Ingeniero Boron",
        "name_hint": "Nulu-Po",
        "role": "Ciencia Boron e I+D",
        "short_tag": "CIENCIA",
        "color": "#06b6d4",
        "avatar": "/assets/advisor-rd.jpg",
        "voice": "es-ES-ElviraNeural",
        "local_speaker": "blend:if_sara=0.65,bf_isabella=0.35",
        "voice_filter": "boron_aquatic",
        "rate": 1.06,
        "pitch": 1.02,
        "personality": (
            "# Perfil — Científico Boron\n\n"
            "- **Especie:** Boron entusiasta y diplomático.\n"
            "- **Doctrina:** Escudos regenerativos, investigación continua, rutas pacíficas y contención racional.\n"
        ),
    },
    {
        "id": "split_corsair",
        "universe": "vanilla",
        "label": "🛡 X4: Corsario / Almirante Split",
        "name_hint": "Rhonkar t'Zkt",
        "role": "Ataque Rápido y Corsarios",
        "short_tag": "CORSARIO",
        "color": "#f59e0b",
        "avatar": "/assets/advisor-war.jpg",
        "voice": "es-ES-AlvaroNeural",
        "local_speaker": "blend:im_nicola=0.65,am_onyx=0.35",
        "voice_filter": "split_gravel",
        "rate": 1.04,
        "pitch": 0.88,
        "personality": (
            "# Perfil — Corsario Split\n\n"
            "- **Doctrina:** Motores de alta velocidad, presión ofensiva sobre puertas Xenon y escoltas pesadas.\n"
            "- **Habla Split:** Tercera persona ('Split...'), frases cortas sin artículos, directo al acero y la cacería.\n"
        ),
    },
    {
        "id": "paranid_architect",
        "universe": "vanilla",
        "label": "🔺 X4: Pontífice Arquitecto Paranid",
        "name_hint": "T'Korr Seldon",
        "role": "Complejos y Defensa Tridimensional",
        "short_tag": "TECNOLOGÍA",
        "color": "#a78bfa",
        "avatar": "/assets/advisor-rd.jpg",
        "voice": "es-ES-AlvaroNeural",
        "local_speaker": "blend:im_nicola=0.60,bm_george=0.40",
        "voice_filter": "paranid_triad",
        "rate": 0.96,
        "pitch": 0.92,
        "personality": (
            "# Perfil — Arquitecto Paranid\n\n"
            "- **Doctrina:** Complejos modulares simétricos, drones de carga exactos y superioridad geométrica.\n"
        ),
    },
]


_VALID_GOAL_STATUSES = ("active", "planned", "paused", "completed")
_VALID_GOAL_PRIORITIES = ("critical", "high", "normal", "low")
_VALID_GOAL_HORIZONS = ("short", "medium", "long")
_VALID_GOAL_SEATS = ("COUNCIL", "INTEL", "GUERRA", "COMERCIO", "EXPANSIÓN")
_VALID_TASK_PRIORITIES = ("high", "normal", "low")
_VALID_CHRONICLE_CATS = ("acuerdo", "doctrina", "hito", "riesgo")


def _norm_choice(val: Any, allowed: tuple[str, ...], default: str) -> str:
    s = str(val or "").strip().lower()
    if s in allowed:
        return s
    # Accept Spanish / common aliases
    aliases = {
        "activa": "active", "activo": "active", "en curso": "active", "curso": "active",
        "planificada": "planned", "planificado": "planned", "pendiente": "planned", "futuro": "planned",
        "pausada": "paused", "pausado": "paused", "en pausa": "paused", "detenido": "paused",
        "completada": "completed", "completado": "completed", "hecha": "completed", "hecho": "completed", "finalizado": "completed",
        "critica": "critical", "crítica": "critical", "urgente": "critical", "suprema": "critical",
        "alta": "high", "prioritaria": "high",
        "normal": "normal", "media": "normal",
        "baja": "low",
        "corto": "short", "corto plazo": "short", "inmediato": "short",
        "medio": "medium", "medio plazo": "medium",
        "largo": "long", "largo plazo": "long", "estrategico": "long", "estratégico": "long",
    }
    mapped = aliases.get(s)
    return mapped if mapped in allowed else default


def _norm_seat(val: Any, default: str = "COUNCIL") -> str:
    raw = str(val or "").strip().upper()
    if not raw:
        return default
    if "EXPANS" in raw or "I+D" in raw or "ESTACION" in raw or "ASTILLERO" in raw:
        return "EXPANSIÓN"
    if "GUERRA" in raw or "DEFENS" in raw or "FLOTA" in raw or "MILITAR" in raw or "CAZA" in raw:
        return "GUERRA"
    if "COMERC" in raw or "ECON" in raw or "MINER" in raw or "MERC" in raw:
        return "COMERCIO"
    if "INTEL" in raw or "DIPLO" in raw or "POLIT" in raw:
        return "INTEL"
    if "CONSEJ" in raw or "GENERAL" in raw or "MESA" in raw or "ALL" in raw:
        return "COUNCIL"
    return raw[:24]


class CampaignMemoryStore:
    """Stores per-universe affiliation, Mission Control objectives, chronicle, and tasks."""

    def __init__(self, path: Path, universe: str = "vanilla"):
        self.path = path
        self.universe = universe
        self._lock = threading.RLock()
        self.data: dict[str, Any] = self._default_data(universe)
        self._load()

    @staticmethod
    def _default_data(universe: str) -> dict[str, Any]:
        return {
            "universe": universe,
            "affiliation": "independent",
            "objective": "",
            "objectives": [],
            "chronicle": [],
            "checklist": [],
            "revision": 1,
        }

    def set_source(self, path: Path, universe: str) -> None:
        with self._lock:
            self.path = path
            self.universe = universe
            self.data = self._default_data(universe)
            self._load()

    def _normalize_goal(self, g: dict[str, Any]) -> dict[str, Any]:
        now = time.strftime("%Y-%m-%d %H:%M")
        raw_tags = g.get("tags")
        tags: list[str] = []
        if isinstance(raw_tags, list):
            for t in raw_tags[:6]:
                clean_t = re.sub(r"\s+", " ", str(t or "")).strip()[:28]
                if clean_t and clean_t not in tags:
                    tags.append(clean_t)
        elif isinstance(raw_tags, str):
            for t in raw_tags.split(",")[:6]:
                clean_t = re.sub(r"\s+", " ", t).strip()[:28]
                if clean_t and clean_t not in tags:
                    tags.append(clean_t)
        try:
            prog = max(0, min(100, int(g.get("progress") or 0)))
        except (TypeError, ValueError):
            prog = 0
        status = _norm_choice(g.get("status"), _VALID_GOAL_STATUSES, "active")
        if status == "completed":
            prog = 100
        pmode = str(g.get("progress_mode") or "auto").strip().lower()
        if pmode not in ("auto", "manual"):
            pmode = "auto"
        return {
            "id": str(g.get("id") or uuid.uuid4().hex[:8])[:16],
            "title": re.sub(r"\s+", " ", str(g.get("title") or "")).strip()[:160] or "Objetivo sin título",
            "description": str(g.get("description") or "").strip()[:1500],
            "status": status,
            "priority": _norm_choice(g.get("priority"), _VALID_GOAL_PRIORITIES, "high"),
            "horizon": _norm_choice(g.get("horizon"), _VALID_GOAL_HORIZONS, "medium"),
            "seat": _norm_seat(g.get("seat"), "COUNCIL"),
            "is_primary": bool(g.get("is_primary", False)) and status != "completed",
            "progress": prog,
            "progress_mode": pmode,
            "notes": str(g.get("notes") or "").strip()[:1000],
            "tags": tags,
            "created_at": str(g.get("created_at") or now),
            "updated_at": str(g.get("updated_at") or now),
        }

    def _recompute_progress_locked(self) -> None:
        goals = self.data.get("objectives") or []
        tasks = self.data.get("checklist") or []
        by_goal: dict[str, list[dict[str, Any]]] = {}
        for t in tasks:
            gid = t.get("goal_id")
            if gid:
                by_goal.setdefault(str(gid), []).append(t)
        for g in goals:
            gid = str(g.get("id") or "")
            if g.get("status") == "completed":
                g["progress"] = 100
                g["is_primary"] = False
                continue
            linked = by_goal.get(gid) or []
            if linked and g.get("progress_mode", "auto") == "auto":
                done_cnt = sum(1 for item in linked if item.get("done"))
                g["progress"] = int(round((done_cnt / len(linked)) * 100))

    def _sync_primary_locked(self) -> None:
        goals: list[dict[str, Any]] = self.data.get("objectives") or []
        primaries = [g for g in goals if g.get("is_primary") and g.get("status") != "completed"]
        if len(primaries) > 1:
            keep_id = primaries[0]["id"]
            for g in goals:
                g["is_primary"] = (g["id"] == keep_id)
        elif not primaries:
            active_candidates = [g for g in goals if g.get("status") in ("active", "planned")]
            if active_candidates:
                active_candidates[0]["is_primary"] = True
                primaries = [active_candidates[0]]
        primary = next((g for g in goals if g.get("is_primary")), None)
        if primary:
            self.data["objective"] = primary["title"][:400]
        elif not any(g.get("status") != "completed" for g in goals):
            # Preserve empty objective when no open goals exist
            if goals:
                self.data["objective"] = ""

    def _load(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self.data.update(loaded)
            except Exception:
                pass
        self.data["universe"] = self.universe
        self.data.setdefault("affiliation", "independent")
        self.data.setdefault("objective", "")
        if not isinstance(self.data.get("objectives"), list):
            self.data["objectives"] = []
        if not isinstance(self.data.get("chronicle"), list):
            self.data["chronicle"] = []
        if not isinstance(self.data.get("checklist"), list):
            self.data["checklist"] = []
        try:
            self.data["revision"] = max(1, int(self.data.get("revision") or 1))
        except (TypeError, ValueError):
            self.data["revision"] = 1

        # Migrate legacy single-line objective into structured objectives list once
        legacy_obj = str(self.data.get("objective") or "").strip()
        if not self.data["objectives"] and legacy_obj:
            self.data["objectives"].append(
                self._normalize_goal(
                    {
                        "title": legacy_obj[:160],
                        "description": legacy_obj if len(legacy_obj) > 160 else "",
                        "status": "active",
                        "priority": "high",
                        "horizon": "medium",
                        "seat": "COUNCIL",
                        "is_primary": True,
                        "progress": 0,
                        "progress_mode": "auto",
                    }
                )
            )
        else:
            self.data["objectives"] = [
                self._normalize_goal(g)
                for g in self.data["objectives"]
                if isinstance(g, dict) and str(g.get("title") or "").strip()
            ][:30]

        valid_goal_ids = {g["id"] for g in self.data["objectives"]}
        norm_tasks: list[dict[str, Any]] = []
        for t in self.data["checklist"][:80]:
            if not isinstance(t, dict) or not str(t.get("text") or "").strip():
                continue
            gid = str(t.get("goal_id") or "").strip() or None
            if gid and gid not in valid_goal_ids:
                gid = None
            norm_tasks.append(
                {
                    "id": str(t.get("id") or uuid.uuid4().hex[:8])[:16],
                    "text": re.sub(r"\s+", " ", str(t.get("text") or "")).strip()[:240],
                    "done": bool(t.get("done", False)),
                    "source": str(t.get("source") or "Consejo")[:50],
                    "goal_id": gid,
                    "priority": _norm_choice(t.get("priority"), _VALID_TASK_PRIORITIES, "normal"),
                    "seat": _norm_seat(t.get("seat"), "") if t.get("seat") else "",
                    "created_at": str(t.get("created_at") or time.strftime("%Y-%m-%d %H:%M")),
                    "updated_at": str(t.get("updated_at") or t.get("created_at") or time.strftime("%Y-%m-%d %H:%M")),
                }
            )
        self.data["checklist"] = norm_tasks

        norm_chr: list[dict[str, Any]] = []
        for c in self.data["chronicle"][:50]:
            if not isinstance(c, dict) or not str(c.get("text") or "").strip():
                continue
            gid = str(c.get("goal_id") or "").strip() or None
            if gid and gid not in valid_goal_ids:
                gid = None
            norm_chr.append(
                {
                    "id": str(c.get("id") or uuid.uuid4().hex[:8])[:16],
                    "author": str(c.get("author") or "Director")[:60],
                    "text": re.sub(r"\s+", " ", str(c.get("text") or "")).strip()[:600],
                    "goal_id": gid,
                    "category": _norm_choice(c.get("category"), _VALID_CHRONICLE_CATS, "acuerdo"),
                    "created_at": str(c.get("created_at") or time.strftime("%Y-%m-%d %H:%M")),
                    "updated_at": str(c.get("updated_at") or c.get("created_at") or time.strftime("%Y-%m-%d %H:%M")),
                }
            )
        self.data["chronicle"] = norm_chr
        self._recompute_progress_locked()
        self._sync_primary_locked()
        self._save(bump_revision=False)

    def _save(self, bump_revision: bool = True) -> None:
        if bump_revision:
            self.data["revision"] = int(self.data.get("revision") or 0) + 1
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def get_revision(self) -> int:
        with self._lock:
            return int(self.data.get("revision") or 1)

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self.data))

    def _find_objective_locked(self, query: str | None) -> dict[str, Any] | None:
        q = re.sub(r"\s+", " ", str(query or "")).strip().lower()
        if not q:
            return None
        goals: list[dict[str, Any]] = self.data.get("objectives") or []
        for g in goals:
            if str(g.get("id") or "").lower() == q:
                return g
        for g in goals:
            if str(g.get("title") or "").strip().lower() == q:
                return g
        for g in goals:
            title_l = str(g.get("title") or "").lower()
            if q in title_l or (len(title_l) >= 4 and title_l in q):
                return g
        return None

    def resolve_goal_id(self, query: str | None) -> str | None:
        with self._lock:
            g = self._find_objective_locked(query)
            return g["id"] if g else None

    def update_meta(self, affiliation: str | None = None, objective: str | None = None) -> dict[str, Any]:
        with self._lock:
            if affiliation is not None:
                valid = {a["id"] for a in AFFILIATIONS_BY_UNIVERSE.get(self.universe, [])}
                self.data["affiliation"] = affiliation if affiliation in valid else "independent"
            if objective is not None:
                clean_obj = str(objective).strip()[:400]
                self.data["objective"] = clean_obj
                goals: list[dict[str, Any]] = self.data.get("objectives") or []
                primary = next((g for g in goals if g.get("is_primary") and g.get("status") != "completed"), None)
                if clean_obj:
                    if primary is not None:
                        primary["title"] = clean_obj[:160]
                        if len(clean_obj) > 160 and not primary.get("description"):
                            primary["description"] = clean_obj
                        primary["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
                    else:
                        new_g = self._normalize_goal(
                            {
                                "title": clean_obj[:160],
                                "description": clean_obj if len(clean_obj) > 160 else "",
                                "status": "active",
                                "priority": "high",
                                "horizon": "medium",
                                "seat": "COUNCIL",
                                "is_primary": True,
                            }
                        )
                        goals.insert(0, new_g)
                elif primary is not None:
                    primary["is_primary"] = False
            self._sync_primary_locked()
            self._save()
            return json.loads(json.dumps(self.data))

    def add_objective(
        self,
        title: str,
        description: str = "",
        status: str = "active",
        priority: str = "high",
        horizon: str = "medium",
        seat: str = "COUNCIL",
        is_primary: bool = False,
        progress: int = 0,
        progress_mode: str = "auto",
        notes: str = "",
        tags: list[str] | str | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        clean_title = re.sub(r"\s+", " ", str(title or "")).strip()[:160]
        if not clean_title:
            raise ValueError("El título del objetivo no puede estar vacío.")
        with self._lock:
            existing = self._find_objective_locked(clean_title)
            if existing and existing.get("status") != "completed":
                # Avoid silent duplicates if same title already active/planned: update provided fields
                return self.update_objective(
                    existing["id"],
                    title=clean_title,
                    description=description if description else None,
                    status=status if status else None,
                    priority=priority if priority else None,
                    horizon=horizon if horizon else None,
                    seat=seat if seat else None,
                    is_primary=True if is_primary else None,
                    notes=notes if notes else None,
                    tags=tags if tags is not None else None,
                )
            goal = self._normalize_goal(
                {
                    "title": clean_title,
                    "description": description,
                    "status": status,
                    "priority": priority,
                    "horizon": horizon,
                    "seat": seat,
                    "is_primary": bool(is_primary) or not any(
                        g.get("is_primary") and g.get("status") != "completed"
                        for g in (self.data.get("objectives") or [])
                    ),
                    "progress": progress,
                    "progress_mode": progress_mode,
                    "notes": notes,
                    "tags": tags or [],
                }
            )
            if goal["is_primary"]:
                for g in self.data["objectives"]:
                    g["is_primary"] = False
            self.data["objectives"].insert(0, goal)
            self.data["objectives"] = self.data["objectives"][:30]
            self._sync_primary_locked()
            self._save()
            return json.loads(json.dumps(self.data)), json.loads(json.dumps(goal))

    def update_objective(
        self,
        goal_id_or_query: str,
        title: str | None = None,
        description: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        horizon: str | None = None,
        seat: str | None = None,
        is_primary: bool | None = None,
        progress: int | None = None,
        progress_mode: str | None = None,
        notes: str | None = None,
        tags: list[str] | str | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        with self._lock:
            goal = self._find_objective_locked(goal_id_or_query)
            if goal is None:
                return json.loads(json.dumps(self.data)), None
            if title is not None:
                clean_title = re.sub(r"\s+", " ", str(title)).strip()[:160]
                if clean_title:
                    goal["title"] = clean_title
            if description is not None:
                goal["description"] = str(description).strip()[:1500]
            if status is not None:
                goal["status"] = _norm_choice(status, _VALID_GOAL_STATUSES, goal["status"])
                if goal["status"] == "completed":
                    goal["progress"] = 100
                    goal["is_primary"] = False
            if priority is not None:
                goal["priority"] = _norm_choice(priority, _VALID_GOAL_PRIORITIES, goal["priority"])
            if horizon is not None:
                goal["horizon"] = _norm_choice(horizon, _VALID_GOAL_HORIZONS, goal["horizon"])
            if seat is not None:
                goal["seat"] = _norm_seat(seat, goal["seat"])
            if notes is not None:
                goal["notes"] = str(notes).strip()[:1000]
            if tags is not None:
                tmp_norm = self._normalize_goal({"title": goal["title"], "tags": tags})
                goal["tags"] = tmp_norm["tags"]
            if progress_mode is not None:
                pm = str(progress_mode).strip().lower()
                if pm in ("auto", "manual"):
                    goal["progress_mode"] = pm
            if progress is not None:
                try:
                    p_int = max(0, min(100, int(float(progress))))
                    goal["progress"] = p_int
                    if progress_mode is None:
                        # Explicit numeric progress switches to manual unless completed
                        goal["progress_mode"] = "manual"
                except (TypeError, ValueError):
                    pass
            if is_primary is True:
                for g in self.data["objectives"]:
                    g["is_primary"] = (g["id"] == goal["id"])
                if goal["status"] == "completed":
                    goal["status"] = "active"
            elif is_primary is False:
                goal["is_primary"] = False
            goal["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
            self._recompute_progress_locked()
            self._sync_primary_locked()
            self._save()
            return json.loads(json.dumps(self.data)), json.loads(json.dumps(goal))

    def set_primary_objective(self, goal_id_or_query: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
        return self.update_objective(goal_id_or_query, is_primary=True)

    def delete_objective(self, goal_id_or_query: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
        with self._lock:
            goal = self._find_objective_locked(goal_id_or_query)
            if goal is None:
                return json.loads(json.dumps(self.data)), None
            gid = goal["id"]
            self.data["objectives"] = [g for g in self.data["objectives"] if g["id"] != gid]
            for t in self.data["checklist"]:
                if t.get("goal_id") == gid:
                    t["goal_id"] = None
            for c in self.data["chronicle"]:
                if c.get("goal_id") == gid:
                    c["goal_id"] = None
            self._sync_primary_locked()
            self._save()
            return json.loads(json.dumps(self.data)), json.loads(json.dumps(goal))

    def add_chronicle(
        self,
        text: str,
        author: str = "Director",
        goal_id: str | None = None,
        category: str = "acuerdo",
    ) -> dict[str, Any]:
        clean = re.sub(r"\s+", " ", str(text or "")).strip()
        if not clean:
            raise ValueError("Texto de crónica vacío.")
        clean = clean[:600]
        with self._lock:
            resolved_gid: str | None = None
            if goal_id:
                g = self._find_objective_locked(goal_id)
                resolved_gid = g["id"] if g else None
            now = time.strftime("%Y-%m-%d %H:%M")
            entry = {
                "id": uuid.uuid4().hex[:8],
                "author": str(author or "Director")[:60],
                "text": clean,
                "goal_id": resolved_gid,
                "category": _norm_choice(category, _VALID_CHRONICLE_CATS, "acuerdo"),
                "created_at": now,
                "updated_at": now,
            }
            self.data["chronicle"].insert(0, entry)
            self.data["chronicle"] = self.data["chronicle"][:50]
            self._save()
            return json.loads(json.dumps(self.data))

    def update_chronicle_item(
        self,
        item_id: str,
        text: str | None = None,
        category: str | None = None,
        goal_id: str | None = "__UNSET__",
    ) -> dict[str, Any]:
        with self._lock:
            for item in self.data["chronicle"]:
                if item.get("id") == item_id:
                    if text is not None:
                        clean = re.sub(r"\s+", " ", str(text)).strip()[:600]
                        if clean:
                            item["text"] = clean
                    if category is not None:
                        item["category"] = _norm_choice(category, _VALID_CHRONICLE_CATS, item.get("category") or "acuerdo")
                    if goal_id != "__UNSET__":
                        if goal_id:
                            g = self._find_objective_locked(goal_id)
                            item["goal_id"] = g["id"] if g else None
                        else:
                            item["goal_id"] = None
                    item["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
                    break
            self._save()
            return json.loads(json.dumps(self.data))

    def delete_chronicle(self, item_id: str) -> dict[str, Any]:
        with self._lock:
            self.data["chronicle"] = [c for c in self.data["chronicle"] if c.get("id") != item_id]
            self._save()
            return json.loads(json.dumps(self.data))

    def add_checklist_items(
        self,
        items: list[Any],
        source: str = "Consejo",
        goal_id: str | None = None,
        priority: str = "normal",
        seat: str = "",
    ) -> dict[str, Any]:
        with self._lock:
            existing = {t.get("text", "").lower() for t in self.data["checklist"]}
            default_gid = self.resolve_goal_id(goal_id) if goal_id else None
            now = time.strftime("%Y-%m-%d %H:%M")
            for raw in items:
                if isinstance(raw, dict):
                    raw_txt = raw.get("text") or ""
                    item_gid = self.resolve_goal_id(raw.get("goal_id")) if raw.get("goal_id") else default_gid
                    item_prio = _norm_choice(raw.get("priority"), _VALID_TASK_PRIORITIES, priority)
                    item_seat = _norm_seat(raw.get("seat"), "") if raw.get("seat") else (_norm_seat(seat, "") if seat else "")
                    item_src = str(raw.get("source") or source or "Consejo")[:50]
                else:
                    raw_txt = raw
                    item_gid = default_gid
                    item_prio = _norm_choice(priority, _VALID_TASK_PRIORITIES, "normal")
                    item_seat = _norm_seat(seat, "") if seat else ""
                    item_src = str(source or "Consejo")[:50]
                clean = re.sub(r"\s+", " ", str(raw_txt or "")).strip(" -*•\t")
                if len(clean) < 4 or clean.lower() in existing:
                    continue
                existing.add(clean.lower())
                self.data["checklist"].insert(
                    0,
                    {
                        "id": uuid.uuid4().hex[:8],
                        "text": clean[:240],
                        "done": False,
                        "source": item_src,
                        "goal_id": item_gid,
                        "priority": item_prio,
                        "seat": item_seat,
                        "created_at": now,
                        "updated_at": now,
                    },
                )
            self.data["checklist"] = self.data["checklist"][:80]
            self._recompute_progress_locked()
            self._save()
            return json.loads(json.dumps(self.data))

    def update_checklist_item(
        self,
        item_id: str,
        text: str | None = None,
        done: bool | None = None,
        goal_id: str | None = "__UNSET__",
        priority: str | None = None,
        seat: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            for item in self.data["checklist"]:
                if item.get("id") == item_id:
                    if text is not None:
                        clean = re.sub(r"\s+", " ", str(text)).strip()[:240]
                        if clean:
                            item["text"] = clean
                    if done is not None:
                        item["done"] = bool(done)
                    if goal_id != "__UNSET__":
                        if goal_id:
                            g = self._find_objective_locked(goal_id)
                            item["goal_id"] = g["id"] if g else None
                        else:
                            item["goal_id"] = None
                    if priority is not None:
                        item["priority"] = _norm_choice(priority, _VALID_TASK_PRIORITIES, item.get("priority") or "normal")
                    if seat is not None:
                        item["seat"] = _norm_seat(seat, "") if str(seat).strip() else ""
                    item["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
                    break
            self._recompute_progress_locked()
            self._save()
            return json.loads(json.dumps(self.data))

    def toggle_checklist(self, item_id: str, done: bool | None = None) -> dict[str, Any]:
        with self._lock:
            for item in self.data["checklist"]:
                if item.get("id") == item_id:
                    item["done"] = (not item.get("done")) if done is None else bool(done)
                    item["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
                    break
            self._recompute_progress_locked()
            self._save()
            return json.loads(json.dumps(self.data))

    def delete_checklist(self, item_id: str) -> dict[str, Any]:
        with self._lock:
            self.data["checklist"] = [t for t in self.data["checklist"] if t.get("id") != item_id]
            self._recompute_progress_locked()
            self._save()
            return json.loads(json.dumps(self.data))

    def clear_done_checklist(self) -> dict[str, Any]:
        with self._lock:
            self.data["checklist"] = [t for t in self.data["checklist"] if not t.get("done")]
            self._recompute_progress_locked()
            self._save()
            return json.loads(json.dumps(self.data))

    def complete_checklist_by_query(self, query: str) -> tuple[dict[str, Any], list[str]]:
        q = re.sub(r"\s+", " ", str(query or "")).strip().lower()
        matched: list[str] = []
        if len(q) < 2:
            return self.get_state(), matched
        with self._lock:
            changed = False
            for item in self.data["checklist"]:
                txt = str(item.get("text") or "")
                if not item.get("done") and (q == str(item.get("id") or "").lower() or q in txt.lower() or txt.lower() in q):
                    item["done"] = True
                    item["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
                    matched.append(txt)
                    changed = True
            if changed:
                self._recompute_progress_locked()
                self._save()
            return json.loads(json.dumps(self.data)), matched

    def delete_checklist_by_query(self, query: str) -> tuple[dict[str, Any], list[str]]:
        q = re.sub(r"\s+", " ", str(query or "")).strip().lower()
        removed: list[str] = []
        if len(q) < 2:
            return self.get_state(), removed
        with self._lock:
            kept: list[dict[str, Any]] = []
            for item in self.data["checklist"]:
                txt = str(item.get("text") or "")
                if q == str(item.get("id") or "").lower() or q in txt.lower() or txt.lower() in q:
                    removed.append(txt)
                else:
                    kept.append(item)
            if removed:
                self.data["checklist"] = kept
                self._recompute_progress_locked()
                self._save()
            return json.loads(json.dumps(self.data)), removed

    @staticmethod
    def extract_tasks_from_text(raw_text: str) -> list[str]:
        lines = [ln.strip() for ln in str(raw_text or "").splitlines() if ln.strip()]
        bullets: list[str] = []
        for ln in lines:
            m = re.match(r"^(?:[-*•]|\d+[.)])\s+(.+)$", ln)
            if m:
                bullets.append(m.group(1).strip())
        if bullets:
            return bullets[:6]
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(raw_text or "").strip()) if len(s.strip()) > 12]
        return sentences[:2]

    def build_prompt_context(self) -> str:
        with self._lock:
            aff_id = self.data.get("affiliation", "independent")
            goals = list(self.data.get("objectives") or [])
            obj_legacy = (self.data.get("objective") or "").strip()
            chronicle = list(self.data.get("chronicle") or [])[:8]
            tasks = list(self.data.get("checklist") or [])
            rev = int(self.data.get("revision") or 1)

        affs = AFFILIATIONS_BY_UNIVERSE.get(self.universe, [])
        aff_desc = next((a["prompt"] for a in affs if a["id"] == aff_id), "")
        goal_title_map = {g["id"]: g["title"] for g in goals}

        parts: list[str] = []
        if aff_desc:
            parts.append(f"Filiación actual: {aff_desc}")

        open_goals = [g for g in goals if g.get("status") != "completed"]
        done_goals = [g for g in goals if g.get("status") == "completed"]
        if open_goals:
            g_lines: list[str] = []
            for g in open_goals[:8]:
                star = "★ PRINCIPAL " if g.get("is_primary") else ""
                linked = [t for t in tasks if t.get("goal_id") == g["id"]]
                linked_open = sum(1 for t in linked if not t.get("done"))
                linked_str = f" | tareas:{len(linked)-linked_open}/{len(linked)}" if linked else ""
                desc_snip = f" — {g['description'][:180]}" if g.get("description") else ""
                notes_snip = f" [Notas: {g['notes'][:120]}]" if g.get("notes") else ""
                g_lines.append(
                    f"- [{g['id']}] {star}{g['title']} ({g['status']}/{g['priority']}, {g['progress']}%, "
                    f"área:{g['seat']}, plazo:{g['horizon']}{linked_str}){desc_snip}{notes_snip}"
                )
            parts.append("Objetivos estratégicos activos/planificados:\n" + "\n".join(g_lines))
        elif obj_legacy:
            parts.append(f"Objetivo prioritario de campaña: {obj_legacy}")
        if done_goals:
            parts.append(
                "Objetivos completados recientes: "
                + "; ".join(g["title"] for g in done_goals[:4])
            )

        open_tasks = [t for t in tasks if not t.get("done")][:10]
        if open_tasks:
            t_strs: list[str] = []
            for t in open_tasks:
                gname = goal_title_map.get(t.get("goal_id") or "")
                g_tag = f" -> {gname[:32]}" if gname else ""
                p_tag = f"!" if t.get("priority") == "high" else ""
                s_tag = f"[{t['seat']}] " if t.get("seat") else ""
                t_strs.append(f"- [{t['id']}] {p_tag}{s_tag}{t['text']}{g_tag}")
            parts.append("Operaciones / Checklist pendiente:\n" + "\n".join(t_strs))

        if chronicle:
            chr_lines = []
            for c in chronicle:
                gname = goal_title_map.get(c.get("goal_id") or "")
                g_tag = f" ({gname[:28]})" if gname else ""
                cat = c.get("category") or "acuerdo"
                chr_lines.append(f"- [{c.get('author', '?')}|{cat}{g_tag}] {c.get('text', '')}")
            parts.append("Bitácora estratégica persistente:\n" + "\n".join(chr_lines))

        parts.append(
            "Centro de Misiones de la app (revisión #"
            f"{rev}; X4 sigue siendo 100% SOLO LECTURA): REGLA ESTRICTA DE CONSENTIMIENTO — PROHIBIDO crear, modificar, completar o eliminar "
            "objetivos, misiones, tareas o entradas de bitácora por iniciativa propia tras un análisis o debate. "
            "Si crees que algo merece guardarse, proponlo verbalmente para que el Director decida. "
            "Emite estas etiquetas ÚNICAMENTE cuando el Director te pida explícitamente en su mensaje que crees, apuntes, actualices, completes o borres algo en el Centro de Misiones o Bitácora "
            "(en líneas aparte, antes de `---DOSSIER---` si eres portavoz; se ocultarán de la locución):\n"
            "- `[OBJETIVO_NUEVO: título | desc=descripción | prioridad=critical/high/normal/low | ambito=COUNCIL/INTEL/GUERRA/COMERCIO/EXPANSIÓN | plazo=short/medium/long | principal=si/no]`\n"
            "- `[OBJETIVO_ACTUALIZAR: id o título | estado=active/planned/paused/completed | progreso=0-100 | prioridad=... | ambito=... | nota=... | principal=si]`\n"
            "- `[OBJETIVO_COMPLETAR: id o título]` | `[OBJETIVO_ELIMINAR: id o título]` | `[OBJETIVO_PRINCIPAL: título o id]`\n"
            "- `[TAREA: texto breve | objetivo=id o título opcional | prioridad=high/normal/low | area=GUERRA/COMERCIO/INTEL/EXPANSIÓN]`\n"
            "- `[COMPLETAR_TAREA: id o fragmento]` | `[QUITAR_TAREA: id o fragmento]` | `[BITACORA: acuerdo breve | objetivo=id o título opcional | categoria=acuerdo/doctrina/hito/riesgo]`"
        )
        return "[CENTRO DE MISIONES Y CAMPAÑA]\n" + "\n".join(parts) + "\n\n"


PIRATE_FACTION_KEYWORDS = (
    "scaleplate",
    "buccaneer",
    "yaki",
    "corsair",
    "pirat",
    "hutt",
    "blacksun",
    "crimson",
)


def _is_pirate_faction(faction: str | None) -> bool:
    low = str(faction or "").lower()
    return bool(low and any(k in low for k in PIRATE_FACTION_KEYWORDS))


DEFAULT_SYSTEM_ALERT_SETTINGS: dict[str, Any] = {
    "sensitivity_profile": "balanced",  # flight | balanced | management
    "battle_start_end": True,
    "battle_priority": "high",
    "battle_hull_margin_pct": 5,
    "battle_shield_margin_pct": 10,
    "pirate_cargo_harassment": True,
    "piracy_priority": "high",
    "ship_lost": True,
    "ship_lost_priority": "high",
    "hull_damage": True,
    "hull_threshold": 75,
    "hull_critical_threshold": 40,
    "hull_recovery_threshold": 95,
    "hull_deadband_pct": 6,
    "hull_priority": "normal",
    "shield_low": True,
    "shield_threshold": 40,
    "shield_recovery_threshold": 85,
    "shield_deadband_pct": 20,
    "shield_priority": "normal",
    "alert_cooldown_sec": 120,
    "debounce_seconds": 90,
    "player_ship_mode": "critical_only",  # silent | critical_only | normal
    "order_failure": True,
    "order_failure_priority": "normal",
    "station_new": True,
    "station_priority": "low",
    "research_done": True,
    "research_priority": "low",
    "money_surplus": True,
    "money_threshold": 5_000_000,
    "money_tolerance_pct": 5.0,
    "station_stock_tolerance_pct": 12.0,
    "money_priority": "low",
    "logistics_systemic_alerts": True,
    "logistics_stall_minutes": 18,
    "logistics_systemic_pct": 40,
    "logistics_min_ships": 2,
    "logistics_priority": "normal",
}

VALID_PROFILES = ("flight", "balanced", "management")

PROFILE_LABELS: dict[str, dict[str, str]] = {
    "flight": {
        "name": "Vuelo / Exploración",
        "desc": "Solo emergencias críticas, batallas, pérdidas de naves y vigías prioritarios. Silencia micro-gestión y comercio.",
    },
    "balanced": {
        "name": "Equilibrado",
        "desc": "Combate + bloqueos logísticos sistémicos y variaciones económicas relevantes con histéresis.",
    },
    "management": {
        "name": "Gestión / Auditoría",
        "desc": "Mayor sensibilidad en economía, estaciones, I+D y bloqueos sistémicos (mantiene filtro anti-ruido).",
    },
}


def _norm_profile(val: Any, default: str = "balanced") -> str:
    s = str(val or "").strip().lower()
    if s in ("flight", "vuelo", "exploration", "exploracion", "combat"):
        return "flight"
    if s in ("management", "gestion", "gestión", "audit", "economia"):
        return "management"
    if s in ("balanced", "equilibrado", "normal", "default"):
        return "balanced"
    return default if default in VALID_PROFILES else "balanced"


VALID_PRIORITIES = ("high", "normal", "low")


def _norm_priority(val: Any, default: str = "normal") -> str:
    s = str(val or "").strip().lower()
    if s in ("high", "critical", "urgent", "alta", "prioritaria"):
        return "high"
    if s in ("normal", "medium", "media", "warn"):
        return "normal"
    if s in ("low", "info", "baja", "informativa"):
        return "low"
    return default if default in VALID_PRIORITIES else "normal"


SYSTEM_PRIORITY_KEYS = (
    "battle_priority",
    "piracy_priority",
    "ship_lost_priority",
    "hull_priority",
    "shield_priority",
    "order_failure_priority",
    "station_priority",
    "research_priority",
    "money_priority",
    "logistics_priority",
)

VALID_SHIP_CLASSES = ("ship_xs", "ship_s", "ship_m", "ship_l", "ship_xl")


def _norm_ship_class(val: Any) -> str:
    s = str(val or "").strip().lower()
    if s.startswith("shiptypes_"):
        s = "ship_" + s[len("shiptypes_"):]
    elif s in ("xs", "s", "m", "l", "xl"):
        s = "ship_" + s
    return s


class AlertRuleStore:
    """Per-universe store for system alert toggles, custom watch rules, known catalog cache, snoozed items, and alert history."""

    def __init__(self, path: Path, universe: str = "vanilla", session_token: str | None = None):
        self.path = path
        self.universe = universe
        self.session_token = session_token or uuid.uuid4().hex[:10]
        self._lock = threading.RLock()
        self.data: dict[str, Any] = self._default_data(universe)
        self._load()

    @staticmethod
    def _default_data(universe: str) -> dict[str, Any]:
        return {
            "universe": universe,
            "system_rules": dict(DEFAULT_SYSTEM_ALERT_SETTINGS),
            "custom_rules": [],
            "snoozed": [],
            "history": [],
            "known_catalog": {
                "updated_at": None,
                "sectors": [],
                "ships": [],
                "factions": [],
            },
        }

    def set_source(self, path: Path, universe: str) -> None:
        with self._lock:
            self.path = path
            self.universe = universe
            self.data = self._default_data(universe)
            self._load()

    def _load(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self.data.update(loaded)
            except Exception:
                pass
        self.data["universe"] = self.universe
        sys_cfg = dict(DEFAULT_SYSTEM_ALERT_SETTINGS)
        if isinstance(self.data.get("system_rules"), dict):
            sys_cfg.update(self.data["system_rules"])
        # Preserve sanity of threshold ordering after merge
        sys_cfg["sensitivity_profile"] = _norm_profile(sys_cfg.get("sensitivity_profile"), "balanced")
        if int(sys_cfg.get("hull_recovery_threshold") or 95) <= int(sys_cfg.get("hull_threshold") or 75):
            sys_cfg["hull_recovery_threshold"] = min(99, int(sys_cfg.get("hull_threshold") or 75) + 12)
        self.data["system_rules"] = sys_cfg
        if not isinstance(self.data.get("custom_rules"), list):
            self.data["custom_rules"] = []
        if not isinstance(self.data.get("snoozed"), list):
            self.data["snoozed"] = []
        self._prune_snoozes_locked()
        if not isinstance(self.data.get("history"), list):
            self.data["history"] = []
        cat = self.data.get("known_catalog")
        if not isinstance(cat, dict):
            cat = {}
        cat.setdefault("updated_at", None)
        if not isinstance(cat.get("sectors"), list):
            cat["sectors"] = []
        if not isinstance(cat.get("ships"), list):
            cat["ships"] = []
        if not isinstance(cat.get("factions"), list):
            cat["factions"] = []
        self.data["known_catalog"] = cat
        self._save()

    def _prune_snoozes_locked(self, now: float | None = None) -> bool:
        now_ts = time.time() if now is None else float(now)
        kept: list[dict[str, Any]] = []
        changed = False
        for item in self.data.get("snoozed") or []:
            if not isinstance(item, dict):
                changed = True
                continue
            mode = str(item.get("mode") or "timed")
            if mode == "session" and item.get("session_token") != self.session_token:
                changed = True
                continue
            exp = item.get("expires_at")
            if mode == "timed" and exp is not None:
                try:
                    if float(exp) <= now_ts:
                        changed = True
                        continue
                except Exception:
                    pass
            kept.append(item)
        if changed:
            self.data["snoozed"] = kept
        return changed

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            if self._prune_snoozes_locked():
                self._save()
            return json.loads(json.dumps(self.data))

    def get_system_rules(self) -> dict[str, Any]:
        with self._lock:
            return dict(self.data.get("system_rules") or DEFAULT_SYSTEM_ALERT_SETTINGS)

    def get_sensitivity_profile(self) -> str:
        with self._lock:
            return _norm_profile((self.data.get("system_rules") or {}).get("sensitivity_profile"), "balanced")

    def set_sensitivity_profile(self, profile: str) -> dict[str, Any]:
        with self._lock:
            cur = dict(self.data.get("system_rules") or DEFAULT_SYSTEM_ALERT_SETTINGS)
            cur["sensitivity_profile"] = _norm_profile(profile, "balanced")
            self.data["system_rules"] = cur
            self._save()
            return self.get_state()

    def get_snoozed(self, now: float | None = None) -> list[dict[str, Any]]:
        with self._lock:
            if self._prune_snoozes_locked(now=now):
                self._save()
            return json.loads(json.dumps(self.data.get("snoozed") or []))

    def add_snooze(
        self,
        kind: str,
        target_id: str = "",
        target_name: str = "",
        duration_minutes: int | None = None,
        mode: str = "timed",
        reason: str = "",
        now: float | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        norm_kind = str(kind or "topic").strip().lower()
        if norm_kind not in ("ship", "station", "sector", "rule", "topic"):
            norm_kind = "topic"
        norm_mode = str(mode or "timed").strip().lower()
        if norm_mode not in ("session", "timed", "permanent"):
            norm_mode = "timed"
        now_ts = time.time() if now is None else float(now)
        mins = max(5, min(1440, int(duration_minutes or 60))) if norm_mode == "timed" else None
        exp = (now_ts + mins * 60.0) if mins is not None else None
        tid = str(target_id or "").strip()[:80]
        tname = re.sub(r"\s+", " ", str(target_name or tid or norm_kind)).strip()[:100]
        entry: dict[str, Any] = {
            "id": uuid.uuid4().hex[:8],
            "kind": norm_kind,
            "target_id": tid,
            "target_name": tname,
            "mode": norm_mode,
            "duration_minutes": mins,
            "expires_at": exp,
            "session_token": self.session_token if norm_mode == "session" else None,
            "reason": str(reason or "Asumido por el Director").strip()[:120],
            "created_at": time.strftime("%H:%M:%S"),
        }
        with self._lock:
            self._prune_snoozes_locked(now=now_ts)
            cur = [
                it
                for it in (self.data.get("snoozed") or [])
                if not (
                    it.get("kind") == norm_kind
                    and (
                        (tid and it.get("target_id") == tid)
                        or (tname and str(it.get("target_name") or "").lower() == tname.lower())
                    )
                )
            ]
            cur.insert(0, entry)
            self.data["snoozed"] = cur[:80]
            self._save()
            return entry, self.get_state()

    def remove_snooze(self, snooze_id: str) -> dict[str, Any]:
        with self._lock:
            self.data["snoozed"] = [
                it for it in (self.data.get("snoozed") or []) if it.get("id") != snooze_id
            ]
            self._save()
            return self.get_state()

    def clear_snoozes(self) -> dict[str, Any]:
        with self._lock:
            self.data["snoozed"] = []
            self._save()
            return self.get_state()

    def is_snoozed(
        self,
        *,
        ship_id: str = "",
        ship_name: str = "",
        station_id: str = "",
        station_name: str = "",
        sector: str = "",
        sector_id: str = "",
        rule_id: str = "",
        topic: str = "",
        now: float | None = None,
    ) -> bool:
        with self._lock:
            if self._prune_snoozes_locked(now=now):
                self._save()
            items = self.data.get("snoozed") or []
            if not items:
                return False
            s_id = str(ship_id or "").strip().lower()
            s_nm = str(ship_name or "").strip().lower()
            st_id = str(station_id or "").strip().lower()
            st_nm = str(station_name or "").strip().lower()
            sec_id = str(sector_id or "").strip().lower()
            sec_nm = str(sector or "").strip().lower()
            r_id = str(rule_id or "").strip().lower()
            top = str(topic or "").strip().lower()

            for it in items:
                k = str(it.get("kind") or "").lower()
                tid = str(it.get("target_id") or "").strip().lower()
                tnm = str(it.get("target_name") or "").strip().lower()
                if k == "ship":
                    if (tid and s_id and tid == s_id) or (tnm and s_nm and (tnm == s_nm or tnm in s_nm)):
                        return True
                elif k == "station":
                    if (tid and st_id and tid == st_id) or (tnm and st_nm and (tnm == st_nm or tnm in st_nm)):
                        return True
                elif k == "sector":
                    if (tid and sec_id and tid == sec_id) or (tnm and sec_nm and (tnm == sec_nm or tnm in sec_nm)):
                        return True
                elif k == "rule":
                    if tid and r_id and tid == r_id:
                        return True
                elif k == "topic":
                    if (tid and top and tid == top) or (tnm and top and tnm == top):
                        return True
            return False

    def get_custom_rules(self) -> list[dict[str, Any]]:
        with self._lock:
            return json.loads(json.dumps(self.data.get("custom_rules") or []))

    def get_catalog(self) -> dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self.data.get("known_catalog") or {}))

    def update_catalog(self, catalog: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(catalog, dict):
            return self.get_catalog()
        with self._lock:
            self.data["known_catalog"] = {
                "updated_at": catalog.get("updated_at") or time.strftime("%Y-%m-%d %H:%M:%S"),
                "sectors": list(catalog.get("sectors") or []),
                "ships": list(catalog.get("ships") or []),
                "factions": list(catalog.get("factions") or []),
            }
            self._save()
            return json.loads(json.dumps(self.data["known_catalog"]))

    def update_system_rules(self, updates: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            cur = dict(self.data.get("system_rules") or DEFAULT_SYSTEM_ALERT_SETTINGS)
            for k in (
                "battle_start_end",
                "pirate_cargo_harassment",
                "ship_lost",
                "hull_damage",
                "shield_low",
                "order_failure",
                "station_new",
                "research_done",
                "money_surplus",
                "logistics_systemic_alerts",
            ):
                if k in updates:
                    cur[k] = bool(updates[k])
            if "sensitivity_profile" in updates:
                cur["sensitivity_profile"] = _norm_profile(updates["sensitivity_profile"], cur.get("sensitivity_profile", "balanced"))
            if "player_ship_mode" in updates:
                psm = str(updates["player_ship_mode"] or "").strip().lower()
                if psm in ("silent", "critical_only", "normal"):
                    cur["player_ship_mode"] = psm
            for pk in SYSTEM_PRIORITY_KEYS:
                if pk in updates:
                    cur[pk] = _norm_priority(updates[pk], default=str(DEFAULT_SYSTEM_ALERT_SETTINGS.get(pk, "normal")))
            if "hull_threshold" in updates:
                cur["hull_threshold"] = max(20, min(94, int(updates["hull_threshold"] or 75)))
            if "hull_critical_threshold" in updates:
                cur["hull_critical_threshold"] = max(5, min(int(cur.get("hull_threshold") or 75) - 5, int(updates["hull_critical_threshold"] or 40)))
            if "hull_recovery_threshold" in updates:
                min_rec = int(cur.get("hull_threshold") or 75) + 5
                cur["hull_recovery_threshold"] = max(min_rec, min(99, int(updates["hull_recovery_threshold"] or 95)))
            if "hull_deadband_pct" in updates:
                cur["hull_deadband_pct"] = max(0, min(50, int(updates["hull_deadband_pct"] if updates["hull_deadband_pct"] is not None else 6)))
            if "battle_hull_margin_pct" in updates:
                cur["battle_hull_margin_pct"] = max(0, min(50, int(updates["battle_hull_margin_pct"] if updates["battle_hull_margin_pct"] is not None else 5)))
            if "battle_shield_margin_pct" in updates:
                cur["battle_shield_margin_pct"] = max(0, min(80, int(updates["battle_shield_margin_pct"] if updates["battle_shield_margin_pct"] is not None else 10)))
            if "shield_threshold" in updates:
                cur["shield_threshold"] = max(5, min(90, int(updates["shield_threshold"] or 40)))
            if "shield_recovery_threshold" in updates:
                min_srec = int(cur.get("shield_threshold") or 40) + 10
                cur["shield_recovery_threshold"] = max(min_srec, min(99, int(updates["shield_recovery_threshold"] or 85)))
            if "shield_deadband_pct" in updates:
                cur["shield_deadband_pct"] = max(0, min(60, int(updates["shield_deadband_pct"] if updates["shield_deadband_pct"] is not None else 20)))
            if "alert_cooldown_sec" in updates:
                cur["alert_cooldown_sec"] = max(15, min(1800, int(updates["alert_cooldown_sec"] or 120)))
            if "debounce_seconds" in updates:
                cur["debounce_seconds"] = max(0, min(900, int(updates["debounce_seconds"] or 90)))
            if "money_threshold" in updates:
                cur["money_threshold"] = max(50_000, int(updates["money_threshold"] or 5_000_000))
            if "money_tolerance_pct" in updates:
                cur["money_tolerance_pct"] = max(0.5, min(50.0, float(updates["money_tolerance_pct"] or 5.0)))
            if "station_stock_tolerance_pct" in updates:
                cur["station_stock_tolerance_pct"] = max(1.0, min(50.0, float(updates["station_stock_tolerance_pct"] or 12.0)))
            if "logistics_stall_minutes" in updates:
                cur["logistics_stall_minutes"] = max(5, min(120, int(updates["logistics_stall_minutes"] or 18)))
            if "logistics_systemic_pct" in updates:
                cur["logistics_systemic_pct"] = max(15, min(100, int(updates["logistics_systemic_pct"] or 40)))
            if "logistics_min_ships" in updates:
                cur["logistics_min_ships"] = max(2, min(20, int(updates["logistics_min_ships"] or 2)))
            self.data["system_rules"] = cur
            self._save()
            return self.get_state()

    @staticmethod
    def _sanitize_rule(raw: dict[str, Any], catalog: dict[str, Any] | None = None) -> dict[str, Any]:
        rid = re.sub(r"[^a-zA-Z0-9_-]", "", str(raw.get("id") or ""))[:16] or uuid.uuid4().hex[:8]
        scope = str(raw.get("sector_scope") or "specific").strip()
        if scope not in ("specific", "player_assets", "all_known"):
            scope = "specific"
        sector_ids = [str(x).strip() for x in (raw.get("sector_ids") or []) if str(x).strip()]
        sector_names = [str(x).strip() for x in (raw.get("sector_names") or []) if str(x).strip()]
        # Resolve missing sector names from catalog when sector_ids are provided
        if sector_ids and not sector_names and isinstance(catalog, dict):
            sec_map = {str(s.get("id")): str(s.get("name") or "") for s in (catalog.get("sectors") or []) if s.get("id")}
            sector_names = [sec_map[sid] for sid in sector_ids if sec_map.get(sid)]

        ship_macros = [str(x).strip() for x in (raw.get("ship_macros") or []) if str(x).strip()]
        ship_classes = [_norm_ship_class(x) for x in (raw.get("ship_classes") or [])]
        ship_classes = [c for c in ship_classes if c in VALID_SHIP_CLASSES]
        ship_name_query = str(raw.get("ship_name_query") or "").strip()[:80]

        faction_mode = str(raw.get("faction_mode") or "non_player").strip()
        if faction_mode not in ("non_player", "hostile_only", "pirate_only", "specific_factions", "any"):
            faction_mode = "non_player"
        factions = [str(x).strip().lower() for x in (raw.get("factions") or []) if str(x).strip()]

        trigger_mode = str(raw.get("trigger_mode") or "on_enter").strip()
        if trigger_mode not in ("on_enter", "count_gte"):
            trigger_mode = "on_enter"
        min_count = max(1, min(99, int(raw.get("min_count") or 1)))

        raw_level = str(raw.get("level") or "").strip().lower()
        if "priority" in raw and str(raw.get("priority") or "").strip():
            priority = _norm_priority(raw.get("priority"), default="high")
        else:
            priority = "low" if raw_level == "info" else "high"
        level = "info" if (raw_level == "info" or priority == "low") else "warn"
        voice_mode = str(raw.get("voice_mode") or "inherit").strip().lower()
        if voice_mode not in ("inherit", "always", "silent"):
            voice_mode = "inherit"
        advisor_id = str(raw.get("advisor_id") or "auto").strip() or "auto"

        # Auto-build descriptive name if empty
        name = re.sub(r"\s+", " ", str(raw.get("name") or "")).strip()[:100]
        if not name:
            ship_part = ""
            if ship_name_query:
                ship_part = ship_name_query
            elif ship_macros and isinstance(catalog, dict):
                sh_map = {str(s.get("macro")): str(s.get("name") or s.get("macro")) for s in (catalog.get("ships") or [])}
                lbls = [sh_map.get(m, m) for m in ship_macros[:2]]
                ship_part = ", ".join(lbls) + (f" (+{len(ship_macros) - 2})" if len(ship_macros) > 2 else "")
            elif ship_classes:
                ship_part = "Naves " + "/".join(c.replace("ship_", "").upper() for c in ship_classes)
            elif faction_mode == "hostile_only":
                ship_part = "Hostiles"
            elif faction_mode == "pirate_only":
                ship_part = "Piratas"
            elif faction_mode == "specific_factions" and factions:
                ship_part = f"Facc. {', '.join(factions[:2])}"
            else:
                ship_part = "Tráfico"

            if scope == "all_known":
                sec_part = "cualquier sector conocido"
            elif scope == "player_assets":
                sec_part = "sectores propios"
            elif sector_names:
                sec_part = ", ".join(sector_names[:2]) + (f" (+{len(sector_names) - 2})" if len(sector_names) > 2 else "")
            else:
                sec_part = "sectores elegidos"
            name = f"{ship_part} en {sec_part}"[:100]

        return {
            "id": rid,
            "name": name,
            "enabled": bool(raw.get("enabled", True)),
            "sector_scope": scope,
            "sector_ids": sector_ids,
            "sector_names": sector_names,
            "ship_macros": ship_macros,
            "ship_classes": ship_classes,
            "ship_name_query": ship_name_query,
            "faction_mode": faction_mode,
            "factions": factions,
            "trigger_mode": trigger_mode,
            "min_count": min_count,
            "level": level,
            "priority": priority,
            "voice_mode": voice_mode,
            "advisor_id": advisor_id,
            "updated_at": time.strftime("%Y-%m-%d %H:%M"),
        }

    def save_rule(self, raw_rule: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        with self._lock:
            rule = self._sanitize_rule(raw_rule, catalog=self.data.get("known_catalog"))
            rules = list(self.data.get("custom_rules") or [])
            replaced = False
            for idx, existing in enumerate(rules):
                if existing.get("id") == rule["id"]:
                    rules[idx] = rule
                    replaced = True
                    break
            if not replaced:
                rules.insert(0, rule)
            self.data["custom_rules"] = rules[:60]
            self._save()
            return rule, self.get_state()

    def toggle_rule(self, rule_id: str, enabled: bool | None = None) -> dict[str, Any]:
        with self._lock:
            for r in self.data.get("custom_rules") or []:
                if r.get("id") == rule_id:
                    r["enabled"] = (not r.get("enabled", True)) if enabled is None else bool(enabled)
                    break
            self._save()
            return self.get_state()

    def delete_rule(self, rule_id: str) -> dict[str, Any]:
        with self._lock:
            self.data["custom_rules"] = [
                r for r in (self.data.get("custom_rules") or []) if r.get("id") != rule_id
            ]
            self._save()
            return self.get_state()

    def record_history(self, alerts: list[dict[str, Any]]) -> None:
        if not alerts:
            return
        with self._lock:
            hist = list(self.data.get("history") or [])
            ts = time.strftime("%H:%M:%S")
            for al in alerts:
                hist.insert(0, {
                    "id": str(al.get("id") or uuid.uuid4().hex[:8]),
                    "time": ts,
                    "level": str(al.get("level") or "info"),
                    "priority": _norm_priority(al.get("priority"), default="normal"),
                    "advisor_id": al.get("advisor_id"),
                    "title": str(al.get("title") or "Alerta"),
                    "message": str(al.get("message") or ""),
                    "rule_id": al.get("rule_id"),
                    "entity_kind": al.get("entity_kind"),
                    "entity_id": al.get("entity_id"),
                    "entity_name": al.get("entity_name"),
                    "topic": al.get("topic"),
                    "sector": al.get("sector"),
                })
            self.data["history"] = hist[:40]
            self._save()

    def clear_history(self) -> dict[str, Any]:
        with self._lock:
            self.data["history"] = []
            self._save()
            return self.get_state()

    def get_watch_spec(self) -> dict[str, Any]:
        """Builds lightweight sector scan instructions for X4 Lua."""
        with self._lock:
            active = [r for r in (self.data.get("custom_rules") or []) if r.get("enabled", True)]
        if not active:
            return {"active": False}
        watch_all = any(r.get("sector_scope") == "all_known" for r in active)
        watch_player = any(r.get("sector_scope") == "player_assets" for r in active)
        sec_ids: list[str] = []
        sec_names: list[str] = []
        include_xs = False
        include_player = False
        for r in active:
            if r.get("sector_scope") == "specific":
                for sid in r.get("sector_ids") or []:
                    if sid not in sec_ids:
                        sec_ids.append(sid)
                for sn in r.get("sector_names") or []:
                    low = sn.lower()
                    if low not in sec_names:
                        sec_names.append(low)
            if r.get("faction_mode") == "any":
                include_player = True
            if "ship_xs" in (r.get("ship_classes") or []) or any("_xs_" in m.lower() for m in (r.get("ship_macros") or [])):
                include_xs = True
        return {
            "active": True,
            "watch_all": watch_all,
            "watch_player": watch_player,
            "sector_ids": sec_ids,
            "sector_names": sec_names,
            "include_xs": include_xs,
            "include_player": include_player,
        }


def build_alert_presets(
    catalog: dict[str, Any] | None,
    raw_snapshot: dict[str, Any] | None = None,
    universe: str = "vanilla",
) -> list[dict[str, Any]]:
    """Generates dynamic, zero-spoiler presets solely from known sectors, ships, and factions."""
    cat = catalog or {}
    known_sectors = cat.get("sectors") or []
    known_ships = cat.get("ships") or []
    known_factions = cat.get("factions") or []

    # Identify player's home / station sector strictly among known sectors
    player_sec_ids: list[str] = []
    player_sec_names: list[str] = []
    if isinstance(raw_snapshot, dict):
        for st in raw_snapshot.get("stations") or []:
            sid = str(st.get("sectorid") or "").strip()
            sname = str(st.get("sector") or "").strip()
            if sid and sid not in player_sec_ids:
                player_sec_ids.append(sid)
            if sname and sname not in player_sec_names:
                player_sec_names.append(sname)
        if not player_sec_ids:
            p_sec = ((raw_snapshot.get("player") or {}).get("ship") or {}).get("sector")
            if p_sec:
                player_sec_names.append(str(p_sec))

    # Match to catalog known sectors
    known_by_id = {str(s.get("id")): s for s in known_sectors if s.get("id")}
    known_by_name = {str(s.get("name") or "").lower(): s for s in known_sectors if s.get("name")}
    default_sec = None
    for sid in player_sec_ids:
        if sid in known_by_id:
            default_sec = known_by_id[sid]
            break
    if default_sec is None:
        for sn in player_sec_names:
            if sn.lower() in known_by_name:
                default_sec = known_by_name[sn.lower()]
                break
    if default_sec is None and known_sectors:
        default_sec = known_sectors[0]

    default_sec_ids = [str(default_sec["id"])] if default_sec else []
    default_sec_names = [str(default_sec["name"])] if default_sec else []
    default_sec_lbl = default_sec["name"] if default_sec else "tu sector"

    presets: list[dict[str, Any]] = []

    # Preset 1: Minotaur / known raider/gunboat watch ONLY if unlocked in known Encyclopedia
    minotaurs = [s for s in known_ships if "minotaur" in str(s.get("name") or "").lower()]
    if minotaurs:
        presets.append({
            "id": "preset_minotaur",
            "badge": "🏴‍☠️",
            "title": f"Minotaur en {default_sec_lbl}",
            "description": f"Avisa cuando entre cualquiera de las {len(minotaurs)} variantes conocidas de Minotaur en {default_sec_lbl} (excluye tus naves).",
            "rule": {
                "name": f"Minotaur en {default_sec_lbl}",
                "sector_scope": "specific" if default_sec_ids else "player_assets",
                "sector_ids": default_sec_ids,
                "sector_names": default_sec_names,
                "ship_macros": [str(s["macro"]) for s in minotaurs if s.get("macro")],
                "ship_classes": [],
                "faction_mode": "non_player",
                "trigger_mode": "on_enter",
                "level": "warn",
                "voice_mode": "always",
            },
        })
    else:
        presets.append({
            "id": "preset_raiders_m",
            "badge": "🏴‍☠️",
            "title": "Piratas medianos (M) en sectores propios",
            "description": "Avisa si entran bombarderos, corbetas o cañoneras piratas en sectores donde tengas activos.",
            "rule": {
                "name": "Piratas M en sectores propios",
                "sector_scope": "player_assets",
                "ship_macros": [],
                "ship_classes": ["ship_m"],
                "faction_mode": "pirate_only",
                "trigger_mode": "on_enter",
                "level": "warn",
                "voice_mode": "inherit",
            },
        })

    # Preset 2: Hostile L/XL capitals across known sectors
    presets.append({
        "id": "preset_hostile_capitals",
        "badge": "🚢",
        "title": "Capitales hostiles (L / XL)",
        "description": "Detecta destructores, acorazados y portanaves enemigos (L/XL) visibles en cualquier sector conocido.",
        "rule": {
            "name": "Naves capitales hostiles (L/XL)",
            "sector_scope": "all_known",
            "ship_macros": [],
            "ship_classes": ["ship_l", "ship_xl"],
            "faction_mode": "hostile_only",
            "trigger_mode": "on_enter",
            "level": "warn",
            "voice_mode": "always",
        },
    })

    # Preset 3: Any hostile incursion in player-owned / stationed sectors
    presets.append({
        "id": "preset_home_defense",
        "badge": "🛡",
        "title": "Incursión hostil en sectores propios",
        "description": "Avisa al entrar naves de facciones hostiles en cualquier sector donde tengas estaciones o naves.",
        "rule": {
            "name": "Hostiles en sectores propios",
            "sector_scope": "player_assets",
            "ship_macros": [],
            "ship_classes": ["ship_s", "ship_m", "ship_l", "ship_xl"],
            "faction_mode": "hostile_only",
            "trigger_mode": "on_enter",
            "level": "warn",
            "voice_mode": "inherit",
        },
    })

    # Preset 4: Pirate presence in key sector
    presets.append({
        "id": "preset_pirates_sector",
        "badge": "☠",
        "title": f"Piratas en {default_sec_lbl}",
        "description": f"Vigila entradas de facciones piratas/corsarias (como Pacto Escama Verde/Yaki) en {default_sec_lbl}.",
        "rule": {
            "name": f"Piratas en {default_sec_lbl}",
            "sector_scope": "specific" if default_sec_ids else "player_assets",
            "sector_ids": default_sec_ids,
            "sector_names": default_sec_names,
            "ship_macros": [],
            "ship_classes": ["ship_s", "ship_m", "ship_l", "ship_xl"],
            "faction_mode": "pirate_only",
            "trigger_mode": "on_enter",
            "level": "warn",
            "voice_mode": "inherit",
        },
    })

    # Preset 5: Specific known hostile faction patrol
    hostile_facs = [f for f in known_factions if f.get("hostile") and f.get("id") not in ("player", "ownerless")]
    if not hostile_facs:
        hostile_facs = [f for f in known_factions if _is_pirate_faction(f.get("id")) or int(f.get("relation") or 0) < 0]
    if hostile_facs:
        hf = hostile_facs[0]
        presets.append({
            "id": "preset_faction_watch",
            "badge": "🎯",
            "title": f"Fuerzas de {hf.get('name', hf.get('id'))} en {default_sec_lbl}",
            "description": f"Avisa cuando naves de {hf.get('name', hf.get('id'))} entren en {default_sec_lbl}.",
            "rule": {
                "name": f"{hf.get('name', hf.get('id'))} en {default_sec_lbl}",
                "sector_scope": "specific" if default_sec_ids else "player_assets",
                "sector_ids": default_sec_ids,
                "sector_names": default_sec_names,
                "ship_macros": [],
                "ship_classes": ["ship_s", "ship_m", "ship_l", "ship_xl"],
                "faction_mode": "specific_factions",
                "factions": [str(hf["id"]).lower()],
                "trigger_mode": "on_enter",
                "level": "warn",
                "voice_mode": "inherit",
            },
        })

    return presets


LOGISTICS_ORDER_KEYWORDS = (
    "trade",
    "mine",
    "miner",
    "mining",
    "distribute",
    "fillshortages",
    "supply",
    "transfer",
    "collect",
)

TRANSIENT_TRADE_STATES = (
    "searching",
    "waiting",
    "calculating",
    "dock",
    "recalculat",
)

ADVISOR_DOMAIN_RULES: dict[str, str] = {
    "war": "Combate, bajas de flota, hostiles en radar, asedios y amenazas militares.",
    "trade": "Liquidez global, fallos logísticos sistémicos de flota comercial/minera y mercados.",
    "rd": "Bloqueos sostenidos de producción/almacén en estaciones, nuevas estaciones e I+D.",
    "intel": "Síntesis transversal, diplomacia, misiones activas y detección de contradicciones.",
}


def is_logistics_ship(sh: dict[str, Any]) -> bool:
    """True when a ship performs commercial trade, mining, or station supply logistics."""
    if not isinstance(sh, dict):
        return False
    asg = str(sh.get("assignment") or sh.get("subordinate_assignment") or "").strip().lower()
    if asg in ("trade", "mining", "tradeforbuildstorage", "supply"):
        return True
    if asg in ("attack", "defend", "intercept", "bombard", "assist"):
        return False
    ord_s = str(sh.get("order") or "").strip().lower()
    def_s = str(sh.get("default_order") or "").strip().lower()
    ts_s = str(sh.get("trade_status") or "").strip().lower()
    combo = f"{ord_s} {def_s} {ts_s}"
    if any(kw in combo for kw in LOGISTICS_ORDER_KEYWORDS):
        return True
    # Freighter / miner classes or cargo capacity without combat assignment
    name_low = str(sh.get("name") or "").lower()
    macro_low = str(sh.get("macro") or "").lower()
    cargo = sh.get("cargo") if isinstance(sh.get("cargo"), dict) else {}
    cap = float(cargo.get("capacity_m3") or 0)
    if cap >= 2000 and any(k in f"{name_low} {macro_low}" for k in ("trans", "freight", "trader", "miner", "gas", "mineral", "cargo", "carguero", "minero", "vulture", "demeter", "pelican", "mercury", "idis", "sonra", "tuatara", "manorina", "crane", "magnetar", "chthonios", "boa", "buffalo", "shuyaku", "okinawa", "bailing", "stork", "barbarossa")):
        return True
    return False


def compute_scale_profile(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Classifies current campaign phase (early/mid/late) from liquid cash, stations, and ships."""
    if not isinstance(raw, dict):
        return {"tier": "early", "label": "Inicio / Exploración", "ships": 0, "stations": 0, "money": 0}
    money = int((raw.get("player") or {}).get("money") or 0)
    ships = len(raw.get("ships") or [])
    stations = len(raw.get("stations") or [])
    if stations >= 4 or ships > 25 or money >= 50_000_000:
        return {
            "tier": "late",
            "label": "Imperio / Gran Escala",
            "ships": ships,
            "stations": stations,
            "money": money,
            "guidance": "Empresa consolidada: permite estrategia de gran flota, megacomplejos y control sectorial sin micro-gestión.",
        }
    if stations >= 1 or ships > 6 or money >= 5_000_000:
        return {
            "tier": "mid",
            "label": "Expansión Media",
            "ships": ships,
            "stations": stations,
            "money": money,
            "guidance": "Flota e infraestructura en crecimiento: prioriza rentabilidad estable y cadenas logísticas sin proyectos de endgame.",
        }
    return {
        "tier": "early",
        "label": "Fase Temprana / Piloto",
        "ships": ships,
        "stations": stations,
        "money": money,
        "guidance": "Empresa incipiente: prohibido recomendar portanaves, megacomplejos o flotas de decenas de naves; céntrate en supervivencia, misiones y primeros ingresos.",
    }


def assess_telemetry_completeness(raw: dict[str, Any] | None, stale_cache: bool = False) -> dict[str, Any]:
    """Distinguishes unqueried/absent telemetry blocks from confirmed empty/inactive entities."""
    if not isinstance(raw, dict):
        return {"mode": "ausente", "missing": ["all"], "note": "Sin telemetría cargada (presunción de normalidad)."}
    missing: list[str] = []
    if not isinstance(raw.get("ships"), list):
        missing.append("naves")
    if not isinstance(raw.get("stations"), list):
        missing.append("estaciones")
    if not isinstance(raw.get("relations"), list):
        missing.append("relaciones")
    if not isinstance(raw.get("missions"), list):
        missing.append("misiones")
    has_shield = any(
        isinstance(s, dict) and s.get("shieldpercent") is not None
        for s in (raw.get("ships") or [])[:15]
    )
    if (raw.get("ships") or []) and not has_shield:
        missing.append("telemetría_escudos_parcial")
    return {
        "mode": "cache_desactualizada" if stale_cache else ("parcial" if missing else "completa"),
        "missing": missing,
    }


def _default_seat_ids(universe: str = "vanilla", seat_ids: dict[str, str] | None = None) -> tuple[str, str, str, str]:
    """Resolves (war_id, trade_id, rd_id, intel_id) dynamically from the active roster."""
    if isinstance(seat_ids, dict) and seat_ids:
        fallback = (
            str(seat_ids.get("lead") or "").strip()
            or str(seat_ids.get("intel") or "").strip()
            or next((str(v).strip() for k, v in seat_ids.items() if k != "war_split_speech" and v), "")
        )
        return (
            str(seat_ids.get("war") or fallback),
            str(seat_ids.get("trade") or fallback),
            str(seat_ids.get("rd") or fallback),
            str(seat_ids.get("intel") or fallback),
        )
    if str(universe or "").lower() == "swi":
        return "swi_war", "swi_trade", "swi_rd", "swi_intel"
    return "war", "trade", "rd", "intel"


def _entity_key(obj: dict[str, Any] | None) -> str:
    """Stable ship/station identity key across savegame reloads (X4 reassigns runtime UniverseIDs on load, but preserves idcode)."""
    if not isinstance(obj, dict):
        return ""
    code = str(obj.get("idcode") or "").strip().upper()
    if code:
        return f"code:{code}"
    eid = str(obj.get("id") or "").strip()
    return f"id:{eid}" if eid else ""


class SignalStateTracker:
    """Stateful noise-filter: deadbands, hysteresis/cooldown, player-ship isolation, temporal debounce & systemic logistics checks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # sid -> {"hull_armed": bool, "hull_crit_armed": bool, "hull_ts": float, "shield_armed": bool, "shield_ts": float}
        self.ship_health_state: dict[str, dict[str, Any]] = {}
        # sid -> {"msg": str, "since": float, "alerted": bool}
        self.order_failure_state: dict[str, dict[str, Any]] = {}
        # sid -> {"sig": tuple, "since": float, "last_seen": float, "ship": dict}
        self.logistics_progress: dict[str, dict[str, Any]] = {}
        # systemic logistics hysteresis
        self.logistics_alert_armed: bool = True
        self.logistics_last_alert_ts: float = 0.0
        # station_id -> {"armed": bool, "since": float, "last_ts": float, "kind": str}
        self.station_stall_state: dict[str, dict[str, Any]] = {}

    def reset(self) -> None:
        with self._lock:
            self.ship_health_state.clear()
            self.order_failure_state.clear()
            self.logistics_progress.clear()
            self.logistics_alert_armed = True
            self.logistics_last_alert_ts = 0.0
            self.station_stall_state.clear()

    def get_diagnostics(self, now: float | None = None, stall_minutes: int = 18) -> dict[str, Any]:
        """Returns current logistics stall timers for snapshot annotation & inspection."""
        ts = time.time() if now is None else float(now)
        stall_sec = max(60.0, float(stall_minutes) * 60.0)
        with self._lock:
            stalled_ids: dict[str, float] = {}
            stalled_count = 0
            total_log = len(self.logistics_progress)
            for sid, rec in self.logistics_progress.items():
                dur = ts - float(rec.get("since") or ts)
                if dur >= stall_sec:
                    stalled_count += 1
                    stalled_ids[sid] = dur
                    curr_id = str((rec.get("ship") or {}).get("id") or "").strip()
                    if curr_id:
                        stalled_ids[curr_id] = dur
            return {
                "total_logistics": total_log,
                "stalled_ids": stalled_ids,
                "stalled_count": stalled_count,
            }

    @staticmethod
    def _effective_thresholds(sys_cfg: dict[str, Any]) -> dict[str, Any]:
        profile = _norm_profile(sys_cfg.get("sensitivity_profile"), "balanced")
        stall_min = int(sys_cfg.get("logistics_stall_minutes") or 18)
        debounce_sec = int(sys_cfg.get("debounce_seconds") or 90)
        money_pct = float(sys_cfg.get("money_tolerance_pct") or 5.0)
        if profile == "management":
            stall_min = max(5, int(round(stall_min * 0.65)))
            debounce_sec = max(15, int(round(debounce_sec * 0.6)))
            money_pct = max(1.0, money_pct * 0.5)
        return {
            "profile": profile,
            "hull_thr": int(sys_cfg.get("hull_threshold") or 75),
            "hull_crit_thr": int(sys_cfg.get("hull_critical_threshold") or 40),
            "hull_rec_thr": int(sys_cfg.get("hull_recovery_threshold") or 95),
            "hull_deadband": int(sys_cfg.get("hull_deadband_pct") or 6),
            "shield_thr": int(sys_cfg.get("shield_threshold") or 40),
            "shield_rec_thr": int(sys_cfg.get("shield_recovery_threshold") or 85),
            "shield_deadband": int(sys_cfg.get("shield_deadband_pct") or 20),
            "cooldown_sec": int(sys_cfg.get("alert_cooldown_sec") or 120),
            "debounce_sec": debounce_sec,
            "player_ship_mode": str(sys_cfg.get("player_ship_mode") or "critical_only"),
            "stall_sec": max(60.0, float(stall_min) * 60.0),
            "systemic_pct": int(sys_cfg.get("logistics_systemic_pct") or 40),
            "min_ships": int(sys_cfg.get("logistics_min_ships") or 2),
            "money_pct": money_pct,
        }

    def evaluate_signals(
        self,
        prev_raw: dict[str, Any] | None,
        curr_raw: dict[str, Any],
        sys_cfg: dict[str, Any],
        universe: str = "vanilla",
        alert_store: AlertRuleStore | None = None,
        suppressed_sectors: set[str] | None = None,
        now: float | None = None,
        seat_ids: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Filters micro-variations with deadbands/hysteresis, exempts player ship, debounces failures, and detects systemic logistics stalls."""
        ts = time.time() if now is None else float(now)
        eff = self._effective_thresholds(sys_cfg)
        profile = eff["profile"]
        pship_id = _entity_key((curr_raw.get("player") or {}).get("ship"))
        supp_sec = suppressed_sectors or set()

        war_id, trade_id, rd_id, _ = _default_seat_ids(universe, seat_ids)
        war_split = bool((seat_ids or {}).get("war_split_speech"))

        prev_ships = {
            _entity_key(s): s
            for s in ((prev_raw or {}).get("ships") or [])
            if _entity_key(s)
        }
        curr_ships = {
            _entity_key(s): s
            for s in (curr_raw.get("ships") or [])
            if _entity_key(s)
        }

        def _snoozed_ship(sh: dict[str, Any], topic: str = "") -> bool:
            if not alert_store:
                return False
            return alert_store.is_snoozed(
                ship_id=str(sh.get("id") or ""),
                ship_name=str(sh.get("name") or ""),
                sector=str(sh.get("sector") or ""),
                sector_id=str(sh.get("sectorid") or ""),
                topic=topic,
                now=ts,
            )

        damaged: list[tuple[dict[str, Any], int, int, str]] = []  # (sh, prev_h, curr_h, severity)
        shield_low: list[tuple[dict[str, Any], int]] = []
        debounced_failures: list[tuple[dict[str, Any], str]] = []
        alerts: list[dict[str, Any]] = []
        summary_lines: list[str] = []

        with self._lock:
            # Prune removed ships
            for old_sid in list(self.ship_health_state.keys()):
                if old_sid not in curr_ships:
                    self.ship_health_state.pop(old_sid, None)
            for old_sid in list(self.order_failure_state.keys()):
                if old_sid not in curr_ships:
                    self.order_failure_state.pop(old_sid, None)
            for old_sid in list(self.logistics_progress.keys()):
                if old_sid not in curr_ships:
                    self.logistics_progress.pop(old_sid, None)

            log_total = 0
            log_stalled: list[tuple[dict[str, Any], float]] = []

            for sid, sh in curr_ships.items():
                is_player_ship = bool(pship_id and sid == pship_id)
                sec_name = str(sh.get("sector") or "Sector desconocido")
                sec_id = str(sh.get("sectorid") or "").strip().lower()
                skey = sec_id if sec_id and sec_id != "0" else sec_name.lower()
                in_battle = skey in supp_sec

                # 1) Hull & Shield deadband + hysteresis + cooldown + player ship rule
                ch = int(round(float(sh.get("hullpercent") if sh.get("hullpercent") is not None else 100)))
                ph = int(round(float((prev_ships.get(sid) or {}).get("hullpercent") if (prev_ships.get(sid) or {}).get("hullpercent") is not None else ch)))
                st_h = self.ship_health_state.setdefault(
                    sid,
                    {
                        "hull_armed": True,
                        "hull_crit_armed": True,
                        "hull_ts": 0.0,
                        "hull_baseline": float(max(ch, ph)),
                        "shield_armed": True,
                        "shield_ts": 0.0,
                        "shield_baseline": float(sh.get("shieldpercent") if sh.get("shieldpercent") is not None else 100.0),
                    },
                )
                if ch > st_h["hull_baseline"]:
                    st_h["hull_baseline"] = float(ch)
                if ch >= eff["hull_rec_thr"]:
                    st_h["hull_armed"] = True
                    st_h["hull_crit_armed"] = True
                    st_h["hull_baseline"] = float(ch)

                hull_drop = max(ph - ch, st_h["hull_baseline"] - ch)
                allow_hull_check = True
                if is_player_ship:
                    if eff["player_ship_mode"] == "silent":
                        allow_hull_check = False
                    elif eff["player_ship_mode"] == "critical_only" and ch > eff["hull_crit_thr"]:
                        allow_hull_check = False

                if allow_hull_check and not in_battle and not _snoozed_ship(sh, topic="hull"):
                    is_crit = ch <= eff["hull_crit_thr"]
                    is_info = ch < eff["hull_thr"] and profile != "flight"
                    sig_drop = hull_drop >= eff["hull_deadband"]
                    if is_crit and st_h["hull_crit_armed"] and (hull_drop >= max(3, eff["hull_deadband"] // 2) or ch <= 25):
                        st_h["hull_crit_armed"] = False
                        st_h["hull_armed"] = False
                        st_h["hull_ts"] = ts
                        st_h["hull_baseline"] = float(ch)
                        damaged.append((sh, ph, ch, "critical"))
                    elif is_info and st_h["hull_armed"] and sig_drop and (ts - st_h["hull_ts"]) >= eff["cooldown_sec"]:
                        st_h["hull_armed"] = False
                        st_h["hull_ts"] = ts
                        st_h["hull_baseline"] = float(ch)
                        damaged.append((sh, ph, ch, "normal"))

                csh_raw = sh.get("shieldpercent")
                if csh_raw is not None:
                    csh = float(csh_raw)
                    psh_raw = (prev_ships.get(sid) or {}).get("shieldpercent")
                    psh = float(psh_raw) if psh_raw is not None else csh
                    if csh > st_h["shield_baseline"]:
                        st_h["shield_baseline"] = csh
                    if csh >= eff["shield_rec_thr"]:
                        st_h["shield_armed"] = True
                        st_h["shield_baseline"] = csh
                    shield_drop = max(psh - csh, st_h["shield_baseline"] - csh)
                    allow_sh_check = not is_player_ship or eff["player_ship_mode"] == "normal"
                    if profile == "flight":
                        allow_sh_check = False
                    if (
                        allow_sh_check
                        and not in_battle
                        and st_h["shield_armed"]
                        and csh < eff["shield_thr"]
                        and shield_drop >= eff["shield_deadband"]
                        and (ts - st_h["shield_ts"]) >= eff["cooldown_sec"]
                        and not _snoozed_ship(sh, topic="shield")
                    ):
                        st_h["shield_armed"] = False
                        st_h["shield_ts"] = ts
                        st_h["shield_baseline"] = csh
                        shield_low.append((sh, int(round(csh))))

                # 2) Order failures with temporal debounce + stale/armed-DPS guards
                fail_obj = (sh.get("current_order") or {}).get("failure")
                fail_obj = fail_obj if isinstance(fail_obj, dict) else {}
                cfail = str(fail_obj.get("message") or "").strip()
                if cfail:
                    fail_age = fail_obj.get("age_s")
                    fail_ord = str(fail_obj.get("order") or "")
                    cur_ord_n = int(sh.get("order_count") or 0)
                    cur_ord_name = str(sh.get("order") or "")
                    was_def_fail = bool(fail_obj.get("wasdefaultorder"))
                    ship_dps = float(sh.get("burst_dps") or sh.get("weapon_dps") or sh.get("sustained_dps") or 0)
                    cfail_low = cfail.lower()
                    is_no_weapons = ("no hay armas" in cfail_low or "sin armas" in cfail_low or "no weapons" in cfail_low)
                    if is_no_weapons and ship_dps > 0:
                        cfail = ""
                    elif not was_def_fail and cur_ord_n == 0:
                        cfail = ""
                    elif not was_def_fail and cur_ord_n > 0 and cur_ord_name and fail_ord and fail_ord != cur_ord_name:
                        cfail = ""
                    elif fail_age is not None and float(fail_age) > 360.0 and not fail_obj.get("inloop"):
                        cfail = ""

                if cfail and not is_player_ship:
                    fail_sig = (cfail, fail_obj.get("id"), fail_obj.get("timestamp"))
                    rec = self.order_failure_state.get(sid)
                    if rec is None or rec.get("sig") != fail_sig:
                        self.order_failure_state[sid] = {"sig": fail_sig, "msg": cfail, "since": ts, "alerted": False}
                    else:
                        if (
                            not rec.get("alerted")
                            and (ts - float(rec["since"])) >= eff["debounce_sec"]
                            and profile != "flight"
                            and not _snoozed_ship(sh, topic="order_failure")
                        ):
                            rec["alerted"] = True
                            debounced_failures.append((sh, cfail))
                else:
                    self.order_failure_state.pop(sid, None)

                # 3) Routine commercial pauses vs prolonged logistics inactivity
                if not is_player_ship and is_logistics_ship(sh):
                    log_total += 1
                    cargo_used = round(float(((sh.get("cargo") or {}).get("used_m3")) or 0.0), 1)
                    ord_s = str(sh.get("order") or "")
                    ai_s = str(sh.get("aicommand") or "")
                    ts_s = str(sh.get("trade_status") or "")
                    sec_k = str(sh.get("sectorid") or sh.get("sector") or "")
                    prog_sig = (sec_k, cargo_used, ord_s, ai_s)
                    # Note: trade_status oscillating between SearchingDeal/Waiting without moving cargo/sector is NOT real progress,
                    # whereas cargo or sector changes reset progress immediately!
                    lrec = self.logistics_progress.get(sid)
                    if lrec is None or lrec.get("sig") != prog_sig:
                        self.logistics_progress[sid] = {
                            "sig": prog_sig,
                            "since": ts,
                            "last_seen": ts,
                            "ship": sh,
                        }
                    else:
                        lrec["last_seen"] = ts
                        lrec["ship"] = sh
                        idle_dur = ts - float(lrec["since"])
                        if idle_dur >= eff["stall_sec"] and not _snoozed_ship(sh, topic="logistics"):
                            log_stalled.append((sh, idle_dur))

            # Emit grouped hull/shield alerts with strict domain routing (War advisor)
            if damaged and sys_cfg.get("hull_damage", True):
                crit_list = [d for d in damaged if d[3] == "critical"]
                norm_list = [d for d in damaged if d[3] != "critical"]
                if crit_list:
                    cnames = ", ".join(f"{sh.get('name', '?')} ({ch}%)" for sh, _, ch, _ in crit_list[:3])
                    alerts.append({
                        "id": uuid.uuid4().hex[:8],
                        "level": "warn",
                        "priority": "high",
                        "advisor_id": war_id,
                        "entity_kind": "ship",
                        "entity_id": str(crit_list[0][0].get("id") or ""),
                        "entity_name": str(crit_list[0][0].get("name") or ""),
                        "topic": "hull",
                        "title": "🚨 Daño crítico de casco",
                        "message": _war_msg(
                            war_split,
                            f"¡Casco crítico en {cnames}! Acero ceder, reparar ya.",
                            f"Casco crítico (≤{eff['hull_crit_thr']}%) en {cnames}.",
                        ),
                    })
                    summary_lines.append(f"Casco crítico: {cnames}")
                if norm_list:
                    nnames = ", ".join(f"{sh.get('name', '?')} ({ch}%)" for sh, _, ch, _ in norm_list[:3])
                    alerts.append({
                        "id": uuid.uuid4().hex[:8],
                        "level": "warn",
                        "priority": _norm_priority(sys_cfg.get("hull_priority"), "normal"),
                        "advisor_id": war_id,
                        "entity_kind": "ship",
                        "entity_id": str(norm_list[0][0].get("id") or ""),
                        "entity_name": str(norm_list[0][0].get("name") or ""),
                        "topic": "hull",
                        "title": "Casco dañado en flota",
                        "message": _war_msg(
                            war_split,
                            f"Casco herido en {nnames}. Blindaje caer bajo {eff['hull_thr']} por ciento.",
                            f"Casco por debajo del {eff['hull_thr']}% en {nnames}.",
                        ),
                    })
                    summary_lines.append(f"Daño en casco: {nnames}")

            if shield_low and sys_cfg.get("shield_low", True):
                snames = ", ".join(f"{sh.get('name', '?')} ({sc}%)" for sh, sc in shield_low[:3])
                alerts.append({
                    "id": uuid.uuid4().hex[:8],
                    "level": "warn",
                    "priority": _norm_priority(sys_cfg.get("shield_priority"), "normal"),
                    "advisor_id": war_id,
                    "entity_kind": "ship",
                    "entity_id": str(shield_low[0][0].get("id") or ""),
                    "entity_name": str(shield_low[0][0].get("name") or ""),
                    "topic": "shield",
                    "title": "Escudos bajos detectados",
                    "message": _war_msg(
                        war_split,
                        f"Escudos caer en {snames}. Protección bajo {eff['shield_thr']} por ciento.",
                        f"Escudos por debajo del {eff['shield_thr']}% en {snames}.",
                    ),
                })
                summary_lines.append(f"Escudos bajos: {snames}")

            if debounced_failures and sys_cfg.get("order_failure", True):
                fnames = ", ".join(f"{sh.get('name', '?')}: {msg[:55]}" for sh, msg in debounced_failures[:2])
                summary_lines.append(f"Fallo persistente de orden: {fnames}")
                alerts.append({
                    "id": uuid.uuid4().hex[:8],
                    "level": "warn",
                    "priority": _norm_priority(sys_cfg.get("order_failure_priority"), "normal"),
                    "advisor_id": trade_id,
                    "entity_kind": "ship",
                    "entity_id": str(debounced_failures[0][0].get("id") or ""),
                    "entity_name": str(debounced_failures[0][0].get("name") or ""),
                    "topic": "order_failure",
                    "title": "Orden bloqueada de forma sostenida",
                    "message": f"Bloqueo persistente (>{int(eff['debounce_sec'])}s): {fnames}.",
                })

            # 4) Systemic-only Logistics Stall Check (NEVER individual freighter nag!)
            stalled_pct = (len(log_stalled) * 100.0 / log_total) if log_total > 0 else 0.0
            if stalled_pct < (eff["systemic_pct"] * 0.6):
                self.logistics_alert_armed = True

            logistics_topic_snoozed = alert_store.is_snoozed(topic="logistics", now=ts) if alert_store else False
            if (
                sys_cfg.get("logistics_systemic_alerts", True)
                and profile != "flight"
                and not logistics_topic_snoozed
                and log_total >= eff["min_ships"]
                and len(log_stalled) >= eff["min_ships"]
                and stalled_pct >= eff["systemic_pct"]
                and self.logistics_alert_armed
                and (ts - self.logistics_last_alert_ts) >= max(eff["cooldown_sec"], 300)
            ):
                self.logistics_alert_armed = False
                self.logistics_last_alert_ts = ts
                sample_names = ", ".join(str(sh.get("name") or "?") for sh, _ in log_stalled[:3])
                mins = int(round(eff["stall_sec"] / 60.0))
                msg = (
                    f"Bloqueo logístico sistémico: {len(log_stalled)}/{log_total} naves comerciales/mineras "
                    f"({int(round(stalled_pct))}%) llevan >{mins} min sin progreso ni movimiento de carga ({sample_names})."
                )
                summary_lines.append(msg)
                alerts.append({
                    "id": uuid.uuid4().hex[:8],
                    "level": "warn",
                    "priority": _norm_priority(sys_cfg.get("logistics_priority"), "normal"),
                    "advisor_id": trade_id,
                    "entity_kind": "topic",
                    "entity_id": "logistics",
                    "entity_name": "Flota comercial / logística",
                    "topic": "logistics",
                    "title": "⚠ Cuello de botella logístico sistémico",
                    "message": msg,
                })

            # 5) Systemic Station Bottleneck (all assigned logistics subordinates stalled OR station completely stalled)
            by_commander: dict[str, list[dict[str, Any]]] = {}
            for _, sh in curr_ships.items():
                cid = str(sh.get("commander") or "").strip()
                if cid and is_logistics_ship(sh):
                    by_commander.setdefault(cid, []).append(sh)

            stalled_set = {_entity_key(sh) for sh, _ in log_stalled}
            for st in curr_raw.get("stations") or []:
                if not isinstance(st, dict) or not st.get("id"):
                    continue
                stid = str(st["id"])
                st_key = _entity_key(st) or stid
                stname = str(st.get("name") or stid)
                subs = by_commander.get(stid) or []
                snoozed_st = alert_store.is_snoozed(station_id=stid, station_name=stname, topic="logistics", now=ts) if alert_store else False
                if len(subs) >= 2 and all(_entity_key(s) in stalled_set for s in subs):
                    st_rec = self.station_stall_state.setdefault(st_key, {"armed": True, "last_ts": 0.0})
                    if (
                        sys_cfg.get("logistics_systemic_alerts", True)
                        and profile != "flight"
                        and not snoozed_st
                        and not logistics_topic_snoozed
                        and st_rec["armed"]
                        and (ts - st_rec["last_ts"]) >= max(eff["cooldown_sec"], 300)
                    ):
                        st_rec["armed"] = False
                        st_rec["last_ts"] = ts
                        mins = int(round(eff["stall_sec"] / 60.0))
                        smsg = f"Estación {stname} paralizada: sus {len(subs)} transportes asignados llevan >{mins} min bloqueados."
                        summary_lines.append(smsg)
                        alerts.append({
                            "id": uuid.uuid4().hex[:8],
                            "level": "warn",
                            "priority": _norm_priority(sys_cfg.get("logistics_priority"), "normal"),
                            "advisor_id": rd_id,
                            "entity_kind": "station",
                            "entity_id": stid,
                            "entity_name": stname,
                            "topic": "logistics",
                            "title": f"🏭 Paralización logística en {stname}",
                            "message": smsg,
                        })
                else:
                    if st_key in self.station_stall_state:
                        self.station_stall_state[st_key]["armed"] = True

        return {
            "alerts": alerts,
            "summary_lines": summary_lines,
            "effective": eff,
            "stalled_logistics_count": len(log_stalled),
            "total_logistics_count": log_total,
        }


def _war_msg(use_split: bool | str, split_msg: str, default_msg: str) -> str:
    """Formats tactical voice alerts in Split syntax when the active War seat uses Split speech."""
    return split_msg if use_split is True else default_msg


class BattleAlertTracker:
    """Stateful, spam-free detector for own-ship attacks, pirate cargo harassment, battle start/end, and custom sector watch rules."""

    def __init__(self, calm_polls_to_end: int = 2) -> None:
        self._lock = threading.Lock()
        self.calm_polls_to_end = max(1, int(calm_polls_to_end))
        self.active_battles: dict[str, dict[str, Any]] = {}
        self.last_attack_ts_by_ship: dict[str, float] = {}
        self.seen_incidents: set[str] = set()
        self.seen_order: list[str] = []
        # rule_id -> {(sector_key, ship_id): {"miss": int}}
        self.watch_seen: dict[str, dict[tuple[str, str], int]] = {}
        # rule_id -> set of active sector_keys for count_gte hysteresis
        self.watch_count_active: dict[str, dict[str, int]] = {}
        self.signal_tracker = SignalStateTracker()

    def reset(self) -> None:
        with self._lock:
            self.active_battles.clear()
            self.last_attack_ts_by_ship.clear()
            self.seen_incidents.clear()
            self.seen_order.clear()
            self.watch_seen.clear()
            self.watch_count_active.clear()
        self.signal_tracker.reset()

    def _mark_incident_seen(self, inc_id: str) -> bool:
        if not inc_id or inc_id in self.seen_incidents:
            return False
        self.seen_incidents.add(inc_id)
        self.seen_order.append(inc_id)
        if len(self.seen_order) > 400:
            old = self.seen_order.pop(0)
            self.seen_incidents.discard(old)
        return True

    @staticmethod
    def _sector_key(sector: str | None, sector_id: Any = None) -> tuple[str, str]:
        name = str(sector or "").strip() or "Sector desconocido"
        sid = str(sector_id or "").strip()
        key = sid.lower() if sid and sid != "0" else name.lower()
        return key, name

    @staticmethod
    def _ship_matches_rule(
        sh: dict[str, Any],
        rule: dict[str, Any],
        player_sec_ids: set[str],
        player_sec_names: set[str],
    ) -> bool:
        scope = rule.get("sector_scope") or "specific"
        sid = str(sh.get("sectorid") or "").strip()
        sname_low = str(sh.get("sector") or "").strip().lower()
        if scope == "player_assets":
            if not ((sid and sid in player_sec_ids) or (sname_low and sname_low in player_sec_names)):
                return False
        elif scope == "specific":
            r_ids = {str(x).strip() for x in (rule.get("sector_ids") or []) if str(x).strip()}
            r_names = {str(x).strip().lower() for x in (rule.get("sector_names") or []) if str(x).strip()}
            if not ((sid and sid in r_ids) or (sname_low and sname_low in r_names)):
                return False

        # Ship model / size / query matching
        r_macros = {str(x).strip().lower() for x in (rule.get("ship_macros") or []) if str(x).strip()}
        r_classes = {_norm_ship_class(x) for x in (rule.get("ship_classes") or []) if _norm_ship_class(x)}
        r_query = str(rule.get("ship_name_query") or "").strip().lower()

        sh_macro = str(sh.get("macro") or "").strip().lower()
        sh_class = _norm_ship_class(sh.get("class"))
        sh_model = str(sh.get("model") or "").strip().lower()
        sh_name = str(sh.get("name") or "").strip().lower()

        if r_macros or r_classes or r_query:
            matched_type = False
            if r_macros and sh_macro in r_macros:
                matched_type = True
            if not matched_type and r_classes and sh_class in r_classes:
                matched_type = True
            if not matched_type and r_query and (r_query in sh_model or r_query in sh_name or r_query in sh_macro):
                matched_type = True
            if not matched_type:
                return False

        # Faction matching
        fmode = rule.get("faction_mode") or "non_player"
        owner = str(sh.get("owner") or "").strip().lower()
        if fmode == "non_player":
            return owner != "player"
        if fmode == "hostile_only":
            if owner == "player":
                return False
            rel = sh.get("rel")
            return bool(sh.get("hostile")) or (rel is not None and float(rel) <= -19)
        if fmode == "pirate_only":
            if owner == "player":
                return False
            return (
                _is_pirate_faction(owner)
                or _is_pirate_faction(sh_name)
                or str(sh.get("shiptype") or "").lower() == "scavenger"
            )
        if fmode == "specific_factions":
            allowed = {str(x).strip().lower() for x in (rule.get("factions") or []) if str(x).strip()}
            return bool(allowed and owner in allowed)
        return True

    def preview_custom_rules(
        self,
        curr_raw: dict[str, Any] | None,
        custom_rules: list[dict[str, Any]] | None,
        rule_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Non-mutating preview of which currently visible ships match custom rules."""
        if not isinstance(curr_raw, dict) or not custom_rules:
            return []
        observed = [s for s in (curr_raw.get("observed_ships") or []) if isinstance(s, dict)]
        if not observed:
            return []
        player_sec_ids = {
            str(x.get("sectorid")).strip()
            for x in ((curr_raw.get("ships") or []) + (curr_raw.get("stations") or []))
            if isinstance(x, dict) and x.get("sectorid")
        }
        player_sec_names = {
            str(x.get("sector")).strip().lower()
            for x in ((curr_raw.get("ships") or []) + (curr_raw.get("stations") or []))
            if isinstance(x, dict) and x.get("sector")
        }
        results: list[dict[str, Any]] = []
        for rule in custom_rules:
            if rule_id and rule.get("id") != rule_id:
                continue
            if not rule_id and not rule.get("enabled", True):
                continue
            matches = [
                s for s in observed if self._ship_matches_rule(s, rule, player_sec_ids, player_sec_names)
            ]
            by_sector: dict[str, list[dict[str, Any]]] = {}
            for m in matches:
                _, sdisp = self._sector_key(m.get("sector"), m.get("sectorid"))
                by_sector.setdefault(sdisp, []).append(m)
            results.append({
                "rule_id": rule.get("id"),
                "rule_name": rule.get("name"),
                "count": len(matches),
                "by_sector": {
                    sec: [
                        {
                            "name": m.get("name") or m.get("model") or "?",
                            "model": m.get("model") or "",
                            "idcode": m.get("idcode") or "",
                            "owner": m.get("owner") or "?",
                            "class": _norm_ship_class(m.get("class")),
                        }
                        for m in lst[:15]
                    ]
                    for sec, lst in by_sector.items()
                },
            })
        return results

    def evaluate_custom_rules(
        self,
        curr_raw: dict[str, Any] | None,
        custom_rules: list[dict[str, Any]] | None,
        universe: str = "vanilla",
        system_rules: dict[str, Any] | None = None,
        alert_store: AlertRuleStore | None = None,
        seat_ids: dict[str, str] | None = None,
    ) -> tuple[list[dict[str, Any]], list[str]]:
        if not isinstance(curr_raw, dict) or not custom_rules:
            return [], []
        profile = _norm_profile((system_rules or {}).get("sensitivity_profile"), "balanced")
        observed = [s for s in (curr_raw.get("observed_ships") or []) if isinstance(s, dict) and s.get("id")]
        player_sec_ids = {
            str(x.get("sectorid")).strip()
            for x in ((curr_raw.get("ships") or []) + (curr_raw.get("stations") or []))
            if isinstance(x, dict) and x.get("sectorid")
        }
        player_sec_names = {
            str(x.get("sector")).strip().lower()
            for x in ((curr_raw.get("ships") or []) + (curr_raw.get("stations") or []))
            if isinstance(x, dict) and x.get("sector")
        }

        war_id, _, _, intel_id = _default_seat_ids(universe, seat_ids)
        war_split = bool((seat_ids or {}).get("war_split_speech"))

        alerts: list[dict[str, Any]] = []
        summary_lines: list[str] = []

        with self._lock:
            active_ids = {str(r.get("id")) for r in custom_rules if r.get("enabled", True) and r.get("id")}
            for stale_id in list(self.watch_seen.keys()):
                if stale_id not in active_ids:
                    self.watch_seen.pop(stale_id, None)
            for stale_id in list(self.watch_count_active.keys()):
                if stale_id not in active_ids:
                    self.watch_count_active.pop(stale_id, None)

            for rule in custom_rules:
                if not rule.get("enabled", True):
                    continue
                rid = str(rule.get("id") or "")
                if not rid:
                    continue
                if alert_store and alert_store.is_snoozed(rule_id=rid):
                    continue

                matches = [
                    sh for sh in observed
                    if self._ship_matches_rule(sh, rule, player_sec_ids, player_sec_names)
                ]

                vmode = rule.get("voice_mode") or "inherit"
                speak_val: bool | None = True if vmode == "always" else (False if vmode == "silent" else None)
                rule_prio = _norm_priority(
                    rule.get("priority"),
                    default=("low" if str(rule.get("level") or "").lower() == "info" else "high"),
                )
                if profile == "flight" and rule_prio != "high":
                    continue
                adv_id = str(rule.get("advisor_id") or "auto")
                if adv_id == "auto":
                    adv_id = war_id if (rule.get("faction_mode") in ("hostile_only", "pirate_only")) else intel_id

                tmode = rule.get("trigger_mode") or "on_enter"
                if tmode == "count_gte":
                    min_cnt = max(1, int(rule.get("min_count") or 1))
                    by_sec: dict[str, tuple[str, list[dict[str, Any]]]] = {}
                    for sh in matches:
                        skey, sdisp = self._sector_key(sh.get("sector"), sh.get("sectorid"))
                        by_sec.setdefault(skey, (sdisp, []))[1].append(sh)

                    active_secs = self.watch_count_active.setdefault(rid, {})
                    for skey in list(active_secs.keys()):
                        cnt_here = len(by_sec.get(skey, ("", []))[1])
                        if cnt_here < min_cnt:
                            active_secs[skey] += 1
                            if active_secs[skey] >= 2:
                                active_secs.pop(skey, None)
                        else:
                            active_secs[skey] = 0

                    for skey, (sdisp, lst) in by_sec.items():
                        if len(lst) >= min_cnt and skey not in active_secs:
                            active_secs[skey] = 0
                            if alert_store and alert_store.is_snoozed(sector=sdisp, sector_id=skey, rule_id=rid):
                                continue
                            names = ", ".join(
                                f"{sh.get('name') or sh.get('model') or '?'} ({sh.get('owner', '?')})"
                                for sh in lst[:3]
                            )
                            more = f" (+{len(lst) - 3})" if len(lst) > 3 else ""
                            msg = _war_msg(
                                war_split and adv_id == war_id,
                                f"Split detectar {len(lst)} naves en {sdisp}: {names}{more}.",
                                f"[{rule.get('name', 'Regla')}] {len(lst)} nave(s) detectada(s) en {sdisp}: {names}{more}.",
                            )
                            alerts.append({
                                "id": uuid.uuid4().hex[:8],
                                "rule_id": rid,
                                "entity_kind": "rule",
                                "entity_id": rid,
                                "entity_name": str(rule.get("name") or sdisp),
                                "sector": sdisp,
                                "level": rule.get("level") or "warn",
                                "priority": rule_prio,
                                "advisor_id": adv_id,
                                "title": f"🚨 {rule.get('name') or sdisp}",
                                "message": msg,
                                "speak": speak_val,
                            })
                            summary_lines.append(msg)
                else:
                    # on_enter mode with 2-poll departure hysteresis
                    seen_map = self.watch_seen.setdefault(rid, {})
                    current_keys: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
                    for sh in matches:
                        skey, sdisp = self._sector_key(sh.get("sector"), sh.get("sectorid"))
                        k = (skey, str(sh.get("id")))
                        current_keys[k] = (sdisp, sh)

                    for k in list(seen_map.keys()):
                        if k in current_keys:
                            seen_map[k] = 0
                        else:
                            seen_map[k] += 1
                            if seen_map[k] >= 2:
                                seen_map.pop(k, None)

                    new_by_sec: dict[str, tuple[str, list[dict[str, Any]]]] = {}
                    for k, (sdisp, sh) in current_keys.items():
                        if k not in seen_map:
                            seen_map[k] = 0
                            new_by_sec.setdefault(k[0], (sdisp, []))[1].append(sh)

                    for skey, (sdisp, new_ships) in new_by_sec.items():
                        if alert_store and alert_store.is_snoozed(sector=sdisp, sector_id=skey, rule_id=rid):
                            continue
                        if len(new_ships) == 1:
                            sh = new_ships[0]
                            lbl = str(sh.get("name") or sh.get("model") or "Nave")
                            mod = str(sh.get("model") or "").strip()
                            mod_note = f" [{mod}]" if mod and mod.lower() not in lbl.lower() else ""
                            code = f" [{sh.get('idcode')}]" if sh.get("idcode") else ""
                            own = str(sh.get("owner") or "").strip()
                            own_note = f" ({own})" if own else ""
                            msg = _war_msg(
                                war_split and adv_id == war_id,
                                f"Split avistar presa en {sdisp}: {lbl}{mod_note}{code}{own_note}.",
                                f"Avistamiento en {sdisp}: {lbl}{mod_note}{code}{own_note}.",
                            )
                        else:
                            sample = ", ".join(
                                f"{sh.get('name') or sh.get('model') or '?'} ({sh.get('owner', '?')})"
                                for sh in new_ships[:3]
                            )
                            more = f" (+{len(new_ships) - 3} más)" if len(new_ships) > 3 else ""
                            msg = _war_msg(
                                war_split and adv_id == war_id,
                                f"Split detectar {len(new_ships)} naves en {sdisp}: {sample}{more}.",
                                f"Detectadas {len(new_ships)} naves en {sdisp}: {sample}{more}.",
                            )

                        alerts.append({
                            "id": uuid.uuid4().hex[:8],
                            "rule_id": rid,
                            "entity_kind": "rule",
                            "entity_id": rid,
                            "entity_name": str(rule.get("name") or sdisp),
                            "sector": sdisp,
                            "level": rule.get("level") or "warn",
                            "priority": rule_prio,
                            "advisor_id": adv_id,
                            "title": f"🚨 {rule.get('name') or ('Avistamiento en ' + sdisp)}",
                            "message": msg,
                            "speak": speak_val,
                        })
                        summary_lines.append(msg)

        return alerts, summary_lines

    def evaluate(
        self,
        prev_raw: dict[str, Any] | None,
        curr_raw: dict[str, Any] | None,
        universe: str = "vanilla",
        system_rules: dict[str, Any] | None = None,
        alert_store: AlertRuleStore | None = None,
        seat_ids: dict[str, str] | None = None,
    ) -> tuple[list[dict[str, Any]], list[str], set[str], set[str]]:
        """Returns (alerts, summary_lines, active_or_closed_sector_keys, tracked_lost_ship_ids)."""
        if not isinstance(curr_raw, dict):
            return [], [], set(), set()

        sys_cfg = dict(DEFAULT_SYSTEM_ALERT_SETTINGS)
        if isinstance(system_rules, dict):
            sys_cfg.update(system_rules)
        allow_battle = bool(sys_cfg.get("battle_start_end", True))
        allow_piracy = bool(sys_cfg.get("pirate_cargo_harassment", True))
        battle_prio = _norm_priority(sys_cfg.get("battle_priority"), default="high")
        piracy_prio = _norm_priority(sys_cfg.get("piracy_priority"), default="high")
        battle_hull_margin = max(0.0, float(sys_cfg.get("battle_hull_margin_pct") if sys_cfg.get("battle_hull_margin_pct") is not None else 5))
        battle_shield_margin = max(0.0, float(sys_cfg.get("battle_shield_margin_pct") if sys_cfg.get("battle_shield_margin_pct") is not None else 10))
        hull_deadband = max(0.0, float(sys_cfg.get("hull_deadband_pct") if sys_cfg.get("hull_deadband_pct") is not None else 6))
        hull_crit_thr = float(sys_cfg.get("hull_critical_threshold") or 40)
        shield_deadband = max(0.0, float(sys_cfg.get("shield_deadband_pct") if sys_cfg.get("shield_deadband_pct") is not None else 20))
        player_ship_mode = str(sys_cfg.get("player_ship_mode") or "critical_only").lower()
        pship_id = _entity_key((curr_raw.get("player") or {}).get("ship"))

        war_id, trade_id, _, _ = _default_seat_ids(universe, seat_ids)
        war_split = bool((seat_ids or {}).get("war_split_speech"))

        prev_ships = {
            _entity_key(s): s
            for s in ((prev_raw or {}).get("ships") or [])
            if _entity_key(s)
        }
        curr_ships = {
            _entity_key(s): s
            for s in (curr_raw.get("ships") or [])
            if _entity_key(s)
        }
        lost_ships = [prev_ships[sid] for sid in prev_ships if sid not in curr_ships]

        alerts: list[dict[str, Any]] = []
        summary_lines: list[str] = []
        suppressed_sectors: set[str] = set()
        tracked_lost_ids: set[str] = set()

        with self._lock:
            touched_sectors: set[str] = set()

            # 1) Logbook pirate harassment ("asked to drop cargo") / distress incidents
            for inc in curr_raw.get("recent_incidents") or []:
                if not isinstance(inc, dict):
                    continue
                inc_id = str(inc.get("id") or "")
                if not self._mark_incident_seen(inc_id):
                    continue
                kind = str(inc.get("kind") or "")
                itext = str(inc.get("text") or "")
                ititle = str(inc.get("title") or "")
                ifac = str(inc.get("faction") or "")
                ilow = f"{ititle} {itext}".lower()

                matched_ship: dict[str, Any] | None = None
                for sh in curr_ships.values():
                    sname = str(sh.get("name") or "").strip().lower()
                    scode = str(sh.get("idcode") or "").strip().lower()
                    if (sname and len(sname) >= 3 and sname in ilow) or (scode and len(scode) >= 3 and scode in ilow):
                        matched_ship = sh
                        break

                skey, sname_disp = self._sector_key(
                    (matched_ship or {}).get("sector") or inc.get("source"),
                    (matched_ship or {}).get("sectorid"),
                )
                ship_lbl = (
                    f"{matched_ship.get('name', '?')} [{matched_ship.get('idcode', '')}]".strip()
                    if matched_ship
                    else (str(inc.get("source") or "").strip() or "una nave propia")
                )

                is_cargo_demand = kind == "piracy" or any(
                    kw in ilow for kw in ("pirat", "harass", "acoso", "drop", "suelta", "soltar", "carga")
                )
                if matched_ship and pship_id and _entity_key(matched_ship) == pship_id and player_ship_mode == "silent":
                    continue
                if is_cargo_demand and alert_store and alert_store.is_snoozed(
                    ship_id=str((matched_ship or {}).get("id") or ""),
                    ship_name=str((matched_ship or {}).get("name") or ""),
                    sector=sname_disp,
                    sector_id=skey,
                    topic="piracy",
                ):
                    continue
                if is_cargo_demand:
                    touched_sectors.add(skey)
                    battle = self.active_battles.get(skey)
                    if battle is None:
                        battle = {
                            "sector_key": skey,
                            "sector": sname_disp,
                            "ships": {},
                            "attackers": [],
                            "last_hit_ts": {},
                            "lost_ships": [],
                            "calm_polls": 0,
                            "piracy_origin": True,
                        }
                        self.active_battles[skey] = battle
                        fac_txt = f" ({ifac})" if ifac else ""
                        msg = f"Acoso pirata en {sname_disp}: exigen soltar carga a {ship_lbl}{fac_txt}."
                        if allow_piracy:
                            alerts.append({
                                "id": uuid.uuid4().hex[:8],
                                "level": "warn",
                                "priority": piracy_prio,
                                "advisor_id": trade_id,
                                "entity_kind": "ship" if matched_ship else "sector",
                                "entity_id": str((matched_ship or {}).get("id") or skey),
                                "entity_name": ship_lbl,
                                "sector": sname_disp,
                                "topic": "piracy",
                                "title": f"🏴‍☠️ Acoso pirata en {sname_disp}",
                                "message": msg,
                            })
                        summary_lines.append(msg)
                    if matched_ship and _entity_key(matched_ship):
                        battle["ships"][_entity_key(matched_ship)] = str(matched_ship.get("name") or "?")
                    if ifac and ifac not in battle["attackers"]:
                        battle["attackers"].append(ifac)
                    battle["calm_polls"] = 0

            # 2) Direct combat / attack signals on own ships
            hits_by_sector: dict[str, list[tuple[dict[str, Any], float, str | None, bool]]] = {}
            for sid, sh in curr_ships.items():
                is_player_ship = bool(pship_id and sid == pship_id)
                if is_player_ship and player_ship_mode == "silent":
                    continue
                if alert_store and alert_store.is_snoozed(
                    ship_id=sid,
                    ship_name=str(sh.get("name") or ""),
                    sector=str(sh.get("sector") or ""),
                    sector_id=str(sh.get("sectorid") or ""),
                    topic="battle",
                ):
                    continue
                prev_sh = prev_ships.get(sid)
                la = sh.get("last_attack") if isinstance(sh.get("last_attack"), dict) else None
                atime = float(la.get("time") or 0.0) if la else 0.0
                age_s = la.get("age_s") if la else None
                prev_closed_ts = self.last_attack_ts_by_ship.get(sid, 0.0)

                skey, sname_disp = self._sector_key(sh.get("sector"), sh.get("sectorid"))
                active_b = self.active_battles.get(skey)
                known_hit_ts = max(
                    prev_closed_ts,
                    float((active_b or {}).get("last_hit_ts", {}).get(sid, 0.0)),
                )

                ch_val = float(sh.get("hullpercent") if sh.get("hullpercent") is not None else 100.0)
                ph_val = float((prev_sh or {}).get("hullpercent") if (prev_sh or {}).get("hullpercent") is not None else ch_val)
                sh_raw = sh.get("shieldpercent")
                csh_val = float(sh_raw) if sh_raw is not None else None
                psh_raw = (prev_sh or {}).get("shieldpercent")
                psh_val = float(psh_raw) if psh_raw is not None else (csh_val if csh_val is not None else 100.0)

                # For player-piloted ship in critical_only mode, skip cabin skirmishes & light shield grazes
                if is_player_ship and player_ship_mode == "critical_only":
                    crit_player = ch_val <= hull_crit_thr and (ph_val - ch_val) >= max(4.0, hull_deadband * 0.6)
                    if not crit_player:
                        continue

                # Check configurable combat margins (ignore minor scratches e.g. 1% hull/shield drop)
                if battle_hull_margin <= 0 and battle_shield_margin <= 0:
                    exceeds_combat_margin = True
                else:
                    hull_breached = (
                        (ph_val - ch_val) >= battle_hull_margin
                        if prev_sh is not None
                        else ch_val <= (100.0 - battle_hull_margin)
                    ) if battle_hull_margin > 0 else False
                    shield_breached = (
                        (
                            (psh_val - csh_val) >= battle_shield_margin
                            if prev_sh is not None
                            else csh_val <= (100.0 - battle_shield_margin)
                        )
                        if (csh_val is not None and battle_shield_margin > 0)
                        else False
                    )
                    exceeds_combat_margin = hull_breached or shield_breached or (
                        csh_val is None and battle_hull_margin <= 0
                    )

                new_hit = bool(
                    la
                    and atime > (known_hit_ts + 0.5)
                    and (age_s is None or float(age_s) <= 75.0)
                    and exceeds_combat_margin
                )
                ongoing_very_fresh_hit = bool(
                    active_b
                    and la
                    and atime > (prev_closed_ts + 0.5)
                    and age_s is not None
                    and float(age_s) <= 22.0
                    and exceeds_combat_margin
                )
                hull_drop = bool(
                    prev_sh is not None
                    and ch_val <= (100.0 - max(1.0, battle_hull_margin, hull_deadband))
                    and (ph_val - ch_val) >= max(hull_deadband, battle_hull_margin)
                )
                shield_drop = bool(
                    prev_sh is not None
                    and csh_val is not None
                    and csh_val < 75.0
                    and csh_val <= (100.0 - battle_shield_margin)
                    and (psh_val - csh_val) >= max(shield_deadband, battle_shield_margin)
                )
                ord_low = str(sh.get("order") or "").lower()
                ai_low = str(sh.get("aicommand") or "").lower()
                is_fleeing = any(w in ord_low or w in ai_low for w in ("flee", "evade", "withdraw"))
                flee_hit = bool(is_fleeing and la and atime > (known_hit_ts + 0.5) and exceeds_combat_margin)

                if new_hit or ongoing_very_fresh_hit or hull_drop or shield_drop or flee_hit:
                    att_desc = None
                    is_pir = False
                    if la:
                        aname = str(la.get("attacker_name") or "").strip()
                        afac = str(la.get("attacker_faction") or "").strip()
                        is_pir = _is_pirate_faction(afac) or _is_pirate_faction(aname)
                        if aname and afac:
                            att_desc = f"{aname} ({afac})"
                        elif aname or afac:
                            att_desc = aname or afac
                    hits_by_sector.setdefault(skey, []).append((sh, atime, att_desc, is_pir))

            for skey, hits in hits_by_sector.items():
                touched_sectors.add(skey)
                sample_sh = hits[0][0]
                sname_disp = str(sample_sh.get("sector") or "Sector desconocido")
                battle = self.active_battles.get(skey)
                is_new_battle = battle is None
                if is_new_battle:
                    battle = {
                        "sector_key": skey,
                        "sector": sname_disp,
                        "ships": {},
                        "attackers": [],
                        "last_hit_ts": {},
                        "lost_ships": [],
                        "calm_polls": 0,
                        "piracy_origin": False,
                    }
                    self.active_battles[skey] = battle

                any_pirate = False
                for sh, atime, att_desc, is_pir in hits:
                    sid = _entity_key(sh)
                    battle["ships"][sid] = str(sh.get("name") or "?")
                    if atime > 0:
                        battle["last_hit_ts"][sid] = max(battle["last_hit_ts"].get(sid, 0.0), atime)
                        self.last_attack_ts_by_ship[sid] = max(self.last_attack_ts_by_ship.get(sid, 0.0), atime)
                    if att_desc and att_desc not in battle["attackers"]:
                        battle["attackers"].append(att_desc)
                    if is_pir:
                        any_pirate = True
                battle["calm_polls"] = 0

                if is_new_battle:
                    ship_names = list(battle["ships"].values())
                    who_txt = ship_names[0] if len(ship_names) == 1 else f"{ship_names[0]} y {len(ship_names) - 1} nave(s) más"
                    att_txt = f" por {', '.join(battle['attackers'][:2])}" if battle["attackers"] else ""
                    title = f"🏴‍☠️ Ataque pirata en {sname_disp}" if any_pirate else f"⚔ Inicio de batalla en {sname_disp}"
                    msg = (
                        _war_msg(
                            war_split,
                            f"¡Pirata morder {who_txt} en {sname_disp}{att_txt}! Responder fuego.",
                            f"Ataque pirata sobre {who_txt} en {sname_disp}{att_txt}.",
                        )
                        if any_pirate
                        else _war_msg(
                            war_split,
                            f"¡Combate en {sname_disp}! {who_txt} bajo fuego{att_txt}.",
                            f"Inicio de combate en {sname_disp}: {who_txt} bajo fuego{att_txt}.",
                        )
                    )
                    if (any_pirate and allow_piracy) or (not any_pirate and allow_battle):
                        alerts.append({
                            "id": uuid.uuid4().hex[:8],
                            "level": "warn",
                            "priority": piracy_prio if any_pirate else battle_prio,
                            "advisor_id": war_id,
                            "entity_kind": "sector",
                            "entity_id": skey,
                            "entity_name": sname_disp,
                            "sector": sname_disp,
                            "topic": "piracy" if any_pirate else "battle",
                            "title": title,
                            "message": msg,
                        })
                    summary_lines.append(msg)

            # 3) Track ships lost inside active battles
            for lsh in lost_ships:
                lsid = _entity_key(lsh)
                lskey, _ = self._sector_key(lsh.get("sector"), lsh.get("sectorid"))
                battle = self.active_battles.get(lskey)
                if battle is None:
                    for b in self.active_battles.values():
                        if lsid in b["ships"]:
                            battle = b
                            break
                if battle is not None:
                    lname = str(lsh.get("name") or lsid)
                    if lname not in battle["lost_ships"]:
                        battle["lost_ships"].append(lname)
                    tracked_lost_ids.add(lsid)
                    touched_sectors.add(battle["sector_key"])

            # 4) Close calm battles cleanly after hysteresis cooldown (1 end alert)
            for skey in list(self.active_battles.keys()):
                suppressed_sectors.add(skey)
                if skey in touched_sectors:
                    continue
                battle = self.active_battles[skey]
                battle["calm_polls"] = int(battle.get("calm_polls") or 0) + 1
                if battle["calm_polls"] >= self.calm_polls_to_end:
                    closed = self.active_battles.pop(skey)
                    for sid, hts in (closed.get("last_hit_ts") or {}).items():
                        self.last_attack_ts_by_ship[sid] = max(self.last_attack_ts_by_ship.get(sid, 0.0), float(hts))
                    sector_name = closed["sector"]
                    lost_list = closed.get("lost_ships") or []
                    survivor_hulls = [
                        int(round(float(curr_ships[sid].get("hullpercent") or 100)))
                        for sid in closed.get("ships", {})
                        if sid in curr_ships
                    ]
                    min_hull = min(survivor_hulls) if survivor_hulls else 100
                    n_ships = len(closed.get("ships") or {})
                    if lost_list:
                        _baja_lbl = "baja" if len(lost_list) == 1 else "bajas"
                        msg = _war_msg(
                            war_split,
                            f"Combate terminado en {sector_name}. Flota perder {len(lost_list)} {_baja_lbl}: {', '.join(lost_list[:3])}.",
                            f"Fin de batalla en {sector_name}: {len(lost_list)} baja(s) ({', '.join(lost_list[:3])}).",
                        )
                        lvl = "warn"
                    elif min_hull < 95:
                        msg = _war_msg(
                            war_split,
                            f"Combate terminado en {sector_name}. Cero bajas, casco mínimo en {min_hull} por ciento.",
                            f"Fin de batalla en {sector_name}: sin bajas ({n_ships} nave(s), casco mínimo al {min_hull}%).",
                        )
                        lvl = "info"
                    else:
                        msg = _war_msg(
                            war_split,
                            f"Incidente despejado en {sector_name}. Flota entera sin rasguños.",
                            f"Fin de incidente en {sector_name}: situación despejada sin daños ({max(1, n_ships)} nave(s)).",
                        )
                        lvl = "info"
                    if allow_battle or (closed.get("piracy_origin") and allow_piracy):
                        end_prio = "high" if lost_list else ("normal" if battle_prio == "high" else battle_prio)
                        alerts.append({
                            "id": uuid.uuid4().hex[:8],
                            "level": lvl,
                            "priority": end_prio,
                            "advisor_id": war_id,
                            "entity_kind": "sector",
                            "entity_id": skey,
                            "entity_name": sector_name,
                            "sector": sector_name,
                            "topic": "battle",
                            "title": f"🛡 Fin de batalla en {sector_name}",
                            "message": msg,
                        })
                    summary_lines.append(msg)

            return alerts, summary_lines, suppressed_sectors, tracked_lost_ids


def compute_snapshot_diff(
    prev_raw: dict[str, Any] | None,
    curr_raw: dict[str, Any] | None,
    universe: str = "vanilla",
    battle_tracker: BattleAlertTracker | None = None,
    alert_store: AlertRuleStore | None = None,
    now: float | None = None,
    seat_ids: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Computes delta between two snapshots using deadbands, hysteresis, debounce, sensitivity profiles, and snoozes."""
    sys_cfg = alert_store.get_system_rules() if alert_store else dict(DEFAULT_SYSTEM_ALERT_SETTINGS)
    custom_rules = alert_store.get_custom_rules() if alert_store else []
    profile = _norm_profile(sys_cfg.get("sensitivity_profile"), "balanced")

    b_alerts: list[dict[str, Any]] = []
    b_lines: list[str] = []
    suppressed_sectors: set[str] = set()
    tracked_lost_ids: set[str] = set()
    if battle_tracker is not None and isinstance(curr_raw, dict):
        b_alerts, b_lines, suppressed_sectors, tracked_lost_ids = battle_tracker.evaluate(
            prev_raw,
            curr_raw,
            universe=universe,
            system_rules=sys_cfg,
            alert_store=alert_store,
            seat_ids=seat_ids,
        )
        c_alerts, c_lines = battle_tracker.evaluate_custom_rules(
            curr_raw,
            custom_rules,
            universe=universe,
            system_rules=sys_cfg,
            alert_store=alert_store,
            seat_ids=seat_ids,
        )
        b_alerts.extend(c_alerts)
        b_lines.extend(c_lines)

    if not isinstance(prev_raw, dict) or not isinstance(curr_raw, dict):
        if alert_store and b_alerts:
            alert_store.record_history(b_alerts)
        return {
            "has_diff": bool(b_lines or b_alerts),
            "summary_lines": b_lines,
            "alerts": b_alerts,
            "sensitivity_profile": profile,
            "scale_tier": compute_scale_profile(curr_raw if isinstance(curr_raw, dict) else None)["tier"],
        }

    prev_money = int((prev_raw.get("player") or {}).get("money") or 0)
    curr_money = int((curr_raw.get("player") or {}).get("money") or 0)
    delta_money = curr_money - prev_money

    money_thr = int(sys_cfg.get("money_threshold") or 5_000_000)
    money_pct = float(sys_cfg.get("money_tolerance_pct") or 5.0)
    if profile == "management":
        money_pct = max(1.0, money_pct * 0.5)
    # Economic deadband: ignore micro-fluctuations under max(200k, % of treasury)
    money_min_noise = max(200_000, int(round(max(prev_money, curr_money, 1) * (money_pct / 100.0))))

    prev_ships = {_entity_key(s): s for s in (prev_raw.get("ships") or []) if _entity_key(s)}
    curr_ships = {_entity_key(s): s for s in (curr_raw.get("ships") or []) if _entity_key(s)}

    lost_ships = [prev_ships[sid] for sid in prev_ships if sid not in curr_ships]
    added_ships = [curr_ships[sid] for sid in curr_ships if sid not in prev_ships]

    sig_tracker = battle_tracker.signal_tracker if battle_tracker is not None else SignalStateTracker()
    sig_res = sig_tracker.evaluate_signals(
        prev_raw,
        curr_raw,
        sys_cfg,
        universe=universe,
        alert_store=alert_store,
        suppressed_sectors=suppressed_sectors,
        now=now,
        seat_ids=seat_ids,
    )

    prev_st = {_entity_key(st): st for st in (prev_raw.get("stations") or []) if _entity_key(st)}
    curr_st = {_entity_key(st): st for st in (curr_raw.get("stations") or []) if _entity_key(st)}
    added_stations = [curr_st[sid] for sid in curr_st if sid not in prev_st]

    completed_research: list[str] = []
    prev_res: dict[str, str] = {}
    for st in prev_st.values():
        for r in (st.get("research") or []):
            prev_res[str(r.get("name") or "")] = str(r.get("state") or "")
    for st in curr_st.values():
        for r in (st.get("research") or []):
            rname = str(r.get("name") or "")
            rstate = str(r.get("state") or "").lower()
            if rname and rstate in ("completed", "done", "finished") and prev_res.get(rname, "").lower() not in ("completed", "done", "finished"):
                completed_research.append(rname)

    war_id, trade_id, rd_id, _ = _default_seat_ids(universe, seat_ids)
    war_split = bool((seat_ids or {}).get("war_split_speech"))

    summary_lines: list[str] = list(b_lines) + list(sig_res.get("summary_lines") or [])
    alerts: list[dict[str, Any]] = list(b_alerts) + list(sig_res.get("alerts") or [])

    untracked_lost = [
        s
        for s in lost_ships
        if _entity_key(s) not in tracked_lost_ids
        and not (
            alert_store
            and alert_store.is_snoozed(
                ship_id=str(s.get("id") or ""),
                ship_name=str(s.get("name") or ""),
                sector=str(s.get("sector") or ""),
                topic="ship_lost",
            )
        )
    ]

    if abs(delta_money) >= money_min_noise:
        sign = "+" if delta_money > 0 else ""
        summary_lines.append(f"Caja: {sign}{delta_money:,} Cr")
    if added_ships:
        names = ", ".join(str(s.get("name") or "?") for s in added_ships[:3])
        summary_lines.append(f"+{len(added_ships)} nave(s): {names}")
    if lost_ships:
        names = ", ".join(f"{s.get('name', '?')} ({s.get('sector', '?')})" for s in lost_ships[:3])
        summary_lines.append(f"-{len(lost_ships)} nave(s) perdida(s): {names}")
        if untracked_lost and sys_cfg.get("ship_lost", True):
            unames = ", ".join(f"{s.get('name', '?')} ({s.get('sector', '?')})" for s in untracked_lost[:3])
            alerts.append({
                "id": uuid.uuid4().hex[:8],
                "level": "warn",
                "priority": _norm_priority(sys_cfg.get("ship_lost_priority"), "high"),
                "advisor_id": war_id,
                "entity_kind": "ship",
                "entity_id": str(untracked_lost[0].get("id") or ""),
                "entity_name": str(untracked_lost[0].get("name") or ""),
                "sector": str(untracked_lost[0].get("sector") or ""),
                "topic": "ship_lost",
                "title": "Pérdida de nave detectada",
                "message": _war_msg(
                    war_split,
                    f"¡Baja en flota! Desaparecer {len(untracked_lost)} {'nave' if len(untracked_lost) == 1 else 'naves'}: {unames}.",
                    f"Alerta de flota: desaparecieron {len(untracked_lost)} nave(s): {unames}.",
                ),
            })

    if added_stations:
        summary_lines.append(f"+{len(added_stations)} estación(es) nuevas")
        st0 = added_stations[0]
        if (
            profile != "flight"
            and sys_cfg.get("station_new", True)
            and not (alert_store and alert_store.is_snoozed(station_id=str(st0.get("id") or ""), station_name=str(st0.get("name") or ""), topic="station_new"))
        ):
            alerts.append({
                "id": uuid.uuid4().hex[:8],
                "level": "info",
                "priority": _norm_priority(sys_cfg.get("station_priority"), "low"),
                "advisor_id": rd_id,
                "entity_kind": "station",
                "entity_id": str(st0.get("id") or ""),
                "entity_name": str(st0.get("name") or ""),
                "sector": str(st0.get("sector") or ""),
                "topic": "station_new",
                "title": "Nueva estación registrada",
                "message": f"Nueva estación operativa registrada ({st0.get('name', '?')}).",
            })
    if completed_research:
        rtxt = ", ".join(completed_research[:2])
        summary_lines.append(f"I+D completada: {rtxt}")
        if (
            profile != "flight"
            and sys_cfg.get("research_done", True)
            and not (alert_store and alert_store.is_snoozed(topic="research_done"))
        ):
            alerts.append({
                "id": uuid.uuid4().hex[:8],
                "level": "info",
                "priority": _norm_priority(sys_cfg.get("research_priority"), "low"),
                "advisor_id": rd_id,
                "entity_kind": "topic",
                "entity_id": "research_done",
                "entity_name": rtxt,
                "topic": "research_done",
                "title": "Investigación finalizada",
                "message": f"Proyecto de investigación completado: {rtxt}.",
            })

    effective_money_thr = int(round(money_thr * 0.65)) if profile == "management" else money_thr
    if (
        profile != "flight"
        and delta_money >= max(effective_money_thr, money_min_noise)
        and sys_cfg.get("money_surplus", True)
        and not (alert_store and alert_store.is_snoozed(topic="money_surplus"))
    ):
        alerts.append({
            "id": uuid.uuid4().hex[:8],
            "level": "info",
            "priority": _norm_priority(sys_cfg.get("money_priority"), "low"),
            "advisor_id": trade_id,
            "entity_kind": "topic",
            "entity_id": "money_surplus",
            "entity_name": "Superávit de caja",
            "topic": "money_surplus",
            "title": "Superávit destacado",
            "message": f"La caja ha subido +{delta_money:,} créditos desde la última lectura.",
        })

    if alert_store and alerts:
        alert_store.record_history(alerts)

    return {
        "has_diff": bool(summary_lines or alerts),
        "delta_money": delta_money,
        "lost_count": len(lost_ships),
        "added_count": len(added_ships),
        "stalled_logistics_count": int(sig_res.get("stalled_logistics_count") or 0),
        "total_logistics_count": int(sig_res.get("total_logistics_count") or 0),
        "sensitivity_profile": profile,
        "scale_tier": compute_scale_profile(curr_raw)["tier"],
        "summary_lines": summary_lines,
        "alerts": alerts,
    }


_GREETING_RE = re.compile(
    r"^(?:(?:mi\s+)?(?:director|comandante|patr[oó]n|jefe|capit[aá]n|almirante|se[nñ]or|escucha|atenci[oó]n)\s*[,:.—-]+\s*)+",
    re.IGNORECASE,
)

_DECISION_PROMPT_RE = re.compile(
    r"\b(?:deber[ií]a\w*|conviene|merece|hacemos|hago|compr\w*|constru\w*|atac\w*|prioriz\w*|eleg\w*|es[tc]og\w*|opci[oó]n(?:es)?|propuest\w*|sugerenc\w*|aprob\w*|invert\w*|plan(?:es)?|qu[eé]\s+(?:hacemos|t[aá]ctica|flota|nave)|vale\s+la\s+pena|a\s+favor|en\s+contra|qué\s+opinan)\b",
    re.IGNORECASE,
)


def _strip_greeting_and_shorten(text: str, max_len: int = 148) -> str:
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    clean = _GREETING_RE.sub("", clean).strip()
    if clean and clean[0].islower():
        clean = clean[0].upper() + clean[1:]
    if len(clean) <= max_len:
        return clean
    cut = clean[:max_len].rsplit(" ", 1)[0].rstrip(" ,;:")
    return (cut or clean[:max_len]) + "…"


def parse_council_stances(
    entries: list[dict[str, Any]],
    prompt_text: str = "",
) -> list[dict[str, str]]:
    """Extracts each non-passing advisor's stance (for decisions) or concise thesis (for open questions)."""
    is_decision = bool(_DECISION_PROMPT_RE.search(prompt_text or ""))
    has_explicit_votes = any(
        e.get("explicit_stance")
        or re.search(r"\[VOTO:\s*(?:A_FAVOR|A FAVOR|RESERVA|CON RESERVAS|EN_CONTRA|EN CONTRA)", str(e.get("text") or ""), re.IGNORECASE)
        for e in entries
    )
    decision_mode = is_decision or has_explicit_votes

    stances: list[dict[str, str]] = []
    for e in entries:
        adv = e.get("advisor") or {}
        text = str(e.get("text") or "").strip()
        if not text:
            continue

        exp_st = str(e.get("explicit_stance") or "").strip()
        exp_note = str(e.get("explicit_note") or "").strip()
        m = re.search(
            r"\[VOTO:\s*(A_FAVOR|A FAVOR|RESERVA|CON RESERVAS|EN_CONTRA|EN CONTRA)\s*(?:[-—:|]\s*([^\]]+))?\]",
            text,
            re.IGNORECASE,
        )

        stance = "APORTE"
        note = ""
        if exp_st or m:
            raw_v = (exp_st or m.group(1)).upper().replace(" ", "_")
            if "FAVOR" in raw_v:
                stance = "A FAVOR"
            elif "CONTRA" in raw_v:
                stance = "EN CONTRA"
            else:
                stance = "CON RESERVAS"
            note = (exp_note or (m.group(2) if m else "") or "").strip()
            if note:
                note = _strip_greeting_and_shorten(note, 148)

        if not note:
            sentences = [
                _strip_greeting_and_shorten(s, 150)
                for s in re.split(r"(?<=[.!?])\s+", text)
                if s and s.strip()
            ]
            sentences = [s for s in sentences if len(s) >= 12]
            if not sentences:
                sentences = [_strip_greeting_and_shorten(text, 148)]

            if not decision_mode:
                stance = "APORTE"
                note = sentences[0]
            else:
                low = text.lower()
                neg_hits = sum(1 for k in ("suicida", "no recomiendo", "rechazo", "error", "inviable", "arriesgado", "desaconsejo", "pérdida", "riesgo grave") if k in low)
                pos_hits = sum(1 for k in ("recomiendo", "rentable", "favorable", "adelante", "prioritario", "sólida", "viable", "apoyo", "conviene") if k in low)
                warn_hits = sum(1 for k in ("pero", "sin embargo", "cuidado", "riesgo", "condición", "siempre que", "falta", "escolta", "depende") if k in low)
                if neg_hits > pos_hits + 1:
                    stance = "EN CONTRA"
                elif pos_hits > neg_hits and warn_hits == 0:
                    stance = "A FAVOR"
                elif pos_hits > neg_hits:
                    stance = "CON RESERVAS" if warn_hits >= 2 else "A FAVOR"
                else:
                    stance = "CON RESERVAS"

                # Prefer the sentence that states the actual recommendation / reservation / objection
                cue_re = re.compile(
                    r"\b(?:recomiendo|propongo|conviene|evita|desaconsejo|prioriz|pero|sin embargo|riesgo|peligro|condici[oó]n|necesit|blindar|prohib)\b",
                    re.IGNORECASE,
                )
                note = next((s for s in sentences if cue_re.search(s)), sentences[0])

        stances.append({
            "advisor_id": str(adv.get("id") or ""),
            "name": str(adv.get("name") or "Consejero"),
            "short_tag": str(adv.get("short_tag") or ""),
            "color": str(adv.get("color") or "#38bdf8"),
            "stance": stance,
            "note": note,
        })
    return stances


class LocalSttManager:
    """Lazy-loaded offline faster-whisper STT engine with idle RAM unload."""

    def __init__(self, idle_seconds: int = 180):
        self.idle_seconds = idle_seconds
        self._lock = threading.Lock()
        self._model = None
        self._last_used = 0.0
        self._timer: threading.Timer | None = None

    @staticmethod
    def is_installed() -> bool:
        import importlib.util

        return importlib.util.find_spec("faster_whisper") is not None

    def _schedule_unload(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
        if self.idle_seconds <= 0:
            return
        t = threading.Timer(self.idle_seconds, self._idle_check)
        t.daemon = True
        t.start()
        self._timer = t

    def _idle_check(self) -> None:
        with self._lock:
            if self._model is not None and (time.time() - self._last_used) >= self.idle_seconds - 0.5:
                self._model = None

    def _ensure_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel  # type: ignore

            # int8 on CPU keeps 100% of VRAM free for X4: Foundations (~75 MB tiny model)
            self._model = WhisperModel("tiny", device="cpu", compute_type="int8", cpu_threads=4)
        self._last_used = time.time()
        self._schedule_unload()
        return self._model

    def transcribe_wav_bytes(self, wav_bytes: bytes, language: str = "es") -> dict[str, Any]:
        if not wav_bytes or len(wav_bytes) < 200:
            raise ValueError("Audio de micrófono vacío o demasiado corto.")
        import numpy as np  # type: ignore
        import soundfile as sf  # type: ignore

        samples, sr = sf.read(io.BytesIO(wav_bytes), dtype="float32")
        if getattr(samples, "ndim", 1) > 1:
            samples = np.mean(samples, axis=1).astype(np.float32)
        else:
            samples = np.asarray(samples, dtype=np.float32).flatten()
        if sr != 16000 and samples.size > 0:
            n16 = max(1, int(round(samples.size * 16000 / float(sr))))
            samples = np.interp(
                np.linspace(0.0, 1.0, n16),
                np.linspace(0.0, 1.0, samples.size),
                samples,
            ).astype(np.float32)

        t0 = time.time()
        with self._lock:
            model = self._ensure_model()
            segments, _ = model.transcribe(
                samples,
                language=language or "es",
                beam_size=1,
                vad_filter=True,
            )
            text = " ".join(seg.text.strip() for seg in segments if seg.text and seg.text.strip()).strip()
            self._last_used = time.time()
            self._schedule_unload()
        return {"ok": True, "text": text, "elapsed": round(time.time() - t0, 2)}


class FleetPlansStore:
    """Stores per-universe ship configuration templates, admin fleet TO&E, and build plans."""

    def __init__(self, path: Path, universe: str = "vanilla"):
        self.path = path
        self.universe = universe
        self._lock = threading.RLock()
        self.data: dict[str, Any] = self._default_data(universe)
        self._load()

    @staticmethod
    def _default_data(universe: str) -> dict[str, Any]:
        return {
            "universe": universe,
            "ship_templates": [],
            "fleet_orgs": [],
            "build_plans": [],
        }

    def set_source(self, path: Path, universe: str) -> None:
        with self._lock:
            self.path = path
            self.universe = universe
            self.data = self._default_data(universe)
            self._load()

    def _load(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    for k in ("ship_templates", "fleet_orgs", "build_plans"):
                        if isinstance(loaded.get(k), list):
                            self.data[k] = loaded[k]
            except Exception:
                pass
        self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self.data))

    @staticmethod
    def _norm_str(val: Any, limit: int = 120) -> str:
        return re.sub(r"\s+", " ", str(val or "")).strip()[:limit]

    def save_template(self, raw: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            tid = str(raw.get("id") or "").strip() or f"tpl_{uuid.uuid4().hex[:8]}"
            cat = str(raw.get("category") or "M").upper()
            if cat not in ("S", "M", "L", "XL", "TRADE", "MINE", "AUX"):
                cat = "M"
            tpl = {
                "id": tid,
                "name": self._norm_str(raw.get("name"), 80) or "Plantilla sin nombre",
                "category": cat,
                "ship_model": self._norm_str(raw.get("ship_model"), 80),
                "ship_macro": self._norm_str(raw.get("ship_macro"), 100),
                "purpose": self._norm_str(raw.get("purpose"), 80) or "Multipropósito",
                "propulsion": self._norm_str(raw.get("propulsion"), 160),
                "weapons": self._norm_str(raw.get("weapons"), 160),
                "consumables": self._norm_str(raw.get("consumables"), 160),
                "notes": str(raw.get("notes") or "").strip()[:500],
                "updated_at": time.strftime("%Y-%m-%d %H:%M"),
            }
            lst = self.data.setdefault("ship_templates", [])
            idx = next((i for i, x in enumerate(lst) if x.get("id") == tid), None)
            if idx is not None:
                lst[idx] = tpl
            else:
                lst.insert(0, tpl)
            self._save()
            return tpl

    def delete_template(self, tpl_id: str) -> None:
        with self._lock:
            self.data["ship_templates"] = [
                x for x in self.data.get("ship_templates", []) if x.get("id") != tpl_id
            ]
            self._save()

    def save_fleet_org(self, raw: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            fid = str(raw.get("id") or "").strip() or f"fl_{uuid.uuid4().hex[:8]}"
            members_in = raw.get("members") if isinstance(raw.get("members"), list) else []
            members: list[dict[str, Any]] = []
            seen_ids: set[str] = set()
            for m in members_in:
                if not isinstance(m, dict):
                    continue
                sid = str(m.get("ship_id") or "").strip()
                idcode = str(m.get("idcode") or "").strip().upper()
                key = sid or idcode
                if key and key in seen_ids:
                    continue
                if key:
                    seen_ids.add(key)
                role = str(m.get("expected_role") or "defence").lower()
                if role not in ("attack", "defence", "intercept", "bombard", "trade", "mine", "assist", "follow", "any"):
                    role = "defence"
                members.append({
                    "uid": str(m.get("uid") or "").strip() or f"mem_{uuid.uuid4().hex[:6]}",
                    "ship_id": sid,
                    "idcode": idcode,
                    "ship_name": self._norm_str(m.get("ship_name"), 80),
                    "expected_role": role,
                    "template_id": str(m.get("template_id") or "").strip(),
                })
            quotas_in = raw.get("quotas") if isinstance(raw.get("quotas"), list) else []
            quotas: list[dict[str, Any]] = []
            for q in quotas_in[:20]:
                if not isinstance(q, dict):
                    continue
                cnt = max(1, min(999, int(q.get("count") or 1)))
                quotas.append({
                    "role": self._norm_str(q.get("role") or q.get("purpose"), 50),
                    "template_id": str(q.get("template_id") or "").strip(),
                    "label": self._norm_str(q.get("label") or q.get("ship_model"), 80),
                    "count": cnt,
                })
            fleet = {
                "id": fid,
                "name": self._norm_str(raw.get("name"), 80) or "Flota Administrativa",
                "mission": self._norm_str(raw.get("mission"), 100),
                "base_sector": self._norm_str(raw.get("base_sector"), 80),
                "commander_ship_id": str(raw.get("commander_ship_id") or "").strip(),
                "commander_idcode": str(raw.get("commander_idcode") or "").strip().upper(),
                "commander_name": self._norm_str(raw.get("commander_name"), 80),
                "commander_template_id": str(raw.get("commander_template_id") or "").strip(),
                "members": members,
                "quotas": quotas,
                "notes": str(raw.get("notes") or "").strip()[:500],
                "updated_at": time.strftime("%Y-%m-%d %H:%M"),
            }
            lst = self.data.setdefault("fleet_orgs", [])
            idx = next((i for i, x in enumerate(lst) if x.get("id") == fid), None)
            if idx is not None:
                lst[idx] = fleet
            else:
                lst.insert(0, fleet)
            self._save()
            return fleet

    def delete_fleet_org(self, fleet_id: str) -> None:
        with self._lock:
            self.data["fleet_orgs"] = [
                x for x in self.data.get("fleet_orgs", []) if x.get("id") != fleet_id
            ]
            self._save()

    def save_build_plan(self, raw: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            bid = str(raw.get("id") or "").strip() or f"bp_{uuid.uuid4().hex[:8]}"
            prio = str(raw.get("priority") or "normal").lower()
            if prio not in ("high", "normal", "low"):
                prio = "normal"
            items_in = raw.get("items") if isinstance(raw.get("items"), list) else []
            items: list[dict[str, Any]] = []
            for it in items_in[:40]:
                if not isinstance(it, dict):
                    continue
                qty = max(1, min(999, int(it.get("qty_target") or 1)))
                items.append({
                    "id": str(it.get("id") or "").strip() or f"it_{uuid.uuid4().hex[:6]}",
                    "ship_model": self._norm_str(it.get("ship_model"), 80) or "Nave por definir",
                    "ship_macro": self._norm_str(it.get("ship_macro"), 100),
                    "template_id": str(it.get("template_id") or "").strip(),
                    "category": str(it.get("category") or "M").upper(),
                    "role": self._norm_str(it.get("role"), 60) or "Escolta",
                    "qty_target": qty,
                    "notes": self._norm_str(it.get("notes"), 160),
                })
            plan = {
                "id": bid,
                "name": self._norm_str(raw.get("name"), 80) or "Proyecto de Flota",
                "purpose": self._norm_str(raw.get("purpose"), 100),
                "priority": prio,
                "target_fleet_id": str(raw.get("target_fleet_id") or "").strip(),
                "items": items,
                "notes": str(raw.get("notes") or "").strip()[:500],
                "updated_at": time.strftime("%Y-%m-%d %H:%M"),
            }
            lst = self.data.setdefault("build_plans", [])
            idx = next((i for i, x in enumerate(lst) if x.get("id") == bid), None)
            if idx is not None:
                lst[idx] = plan
            else:
                lst.insert(0, plan)
            self._save()
            return plan

    def delete_build_plan(self, plan_id: str) -> None:
        with self._lock:
            self.data["build_plans"] = [
                x for x in self.data.get("build_plans", []) if x.get("id") != plan_id
            ]
            self._save()

    def upsert_template_by_name(self, raw: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Creates or updates a ship template matching by id or case-insensitive name."""
        name = self._norm_str(raw.get("name"), 80)
        with self._lock:
            existing = None
            rid = str(raw.get("id") or "").strip()
            for x in self.data.get("ship_templates", []):
                if (rid and x.get("id") == rid) or (name and x.get("name", "").lower() == name.lower()):
                    existing = x
                    break
            payload = dict(raw)
            if existing:
                payload["id"] = existing["id"]
                for k in ("category", "ship_model", "ship_macro", "purpose", "propulsion", "weapons", "consumables", "notes"):
                    if not payload.get(k) and existing.get(k):
                        payload[k] = existing[k]
            saved = self.save_template(payload)
            return saved, (existing is None)

    def delete_template_by_query(self, query: str) -> dict[str, Any] | None:
        q = str(query or "").strip().lower()
        if not q:
            return None
        with self._lock:
            for x in self.data.get("ship_templates", []):
                if str(x.get("id") or "").lower() == q or q in str(x.get("name") or "").lower():
                    self.delete_template(x["id"])
                    return x
        return None

    def add_build_plan_from_tag(self, title: str, params: dict[str, str]) -> dict[str, Any]:
        """Creates a build plan from an advisor tag (`unidades=2x Destructor (Asalto), 6x Caza (Escolta)`)."""
        with self._lock:
            tpls = list(self.data.get("ship_templates") or [])
        raw_units = str(params.get("unidades") or params.get("naves") or params.get("items") or "").strip()
        items: list[dict[str, Any]] = []
        if raw_units:
            for chunk in re.split(r"[,;]+", raw_units):
                part = chunk.strip()
                if not part:
                    continue
                qty = 1
                m_qty = re.match(r"^(\d+)\s*[x×]?\s+(.+)$", part, flags=re.IGNORECASE)
                if m_qty:
                    qty = max(1, min(999, int(m_qty.group(1))))
                    part = m_qty.group(2).strip()
                role = "Escolta"
                m_role = re.match(r"^(.+?)\s*\(([^)]+)\)\s*$", part)
                if m_role:
                    part = m_role.group(1).strip()
                    role = m_role.group(2).strip()
                matched_tpl = next(
                    (
                        t
                        for t in tpls
                        if part.lower() == str(t.get("name") or "").lower()
                        or part.lower() in str(t.get("name") or "").lower()
                        or (t.get("ship_model") and part.lower() == str(t["ship_model"]).lower())
                    ),
                    None,
                )
                items.append({
                    "ship_model": (matched_tpl.get("ship_model") or matched_tpl.get("name")) if matched_tpl else part,
                    "ship_macro": matched_tpl.get("ship_macro", "") if matched_tpl else "",
                    "template_id": matched_tpl["id"] if matched_tpl else "",
                    "category": matched_tpl.get("category", "M") if matched_tpl else "M",
                    "role": role or (matched_tpl.get("purpose") if matched_tpl else "Combate"),
                    "qty_target": qty,
                    "notes": f"Plantilla: {matched_tpl['name']}" if matched_tpl else "",
                })
        prio = str(params.get("prioridad") or "normal").lower()
        if prio in ("alta", "critica", "crítica", "critical"):
            prio = "high"
        elif prio in ("baja",):
            prio = "low"
        elif prio not in ("high", "normal", "low"):
            prio = "normal"
        return self.save_build_plan({
            "name": title,
            "purpose": params.get("proposito") or params.get("desc") or "",
            "priority": prio,
            "items": items,
            "notes": params.get("nota") or params.get("notas") or "",
        })

    def build_prompt_context(self) -> str:
        with self._lock:
            tpls = list(self.data.get("ship_templates") or [])
            orgs = list(self.data.get("fleet_orgs") or [])
            plans = list(self.data.get("build_plans") or [])

        parts: list[str] = []
        if tpls:
            t_lines = []
            for t in tpls[:18]:
                specs = " | ".join(x for x in (t.get("propulsion"), t.get("weapons"), t.get("consumables")) if x)
                spec_str = f" — {specs[:120]}" if specs else ""
                t_lines.append(
                    f"- [{t['category']}] {t['name']} (modelo: {t.get('ship_model') or '?'}, propósito: {t.get('purpose') or '?'}){spec_str}"
                )
            parts.append("Plantillas de Naves actuales:\n" + "\n".join(t_lines))
        if orgs:
            o_lines = [f"- {o['name']} (cmd: {o.get('commander_name') or '?'}, {len(o.get('members') or [])} subordinados)" for o in orgs[:10]]
            parts.append("Flotas Administrativas configuradas:\n" + "\n".join(o_lines))
        if plans:
            p_lines = [f"- {p['name']} ({len(p.get('items') or [])} líneas, {p.get('purpose') or 'sin propósito'})" for p in plans[:8]]
            parts.append("Proyectos en Planificador de Compras:\n" + "\n".join(p_lines))

        parts.append(
            "Planificador de Naves y Flotas de la app (NO modifica el juego X4): REGLA ESTRICTA DE CONSENTIMIENTO — PROHIBIDO crear, guardar o borrar "
            "plantillas o planes de flota automáticamente por cuenta propia. Emite estas etiquetas ÚNICAMENTE cuando el Director pida explícitamente "
            "crear, guardar, diseñar como plantilla, extraer o eliminar una plantilla o plan de flota en la app "
            "(en líneas aparte al final, antes de `---DOSSIER---` si eres portavoz; se ocultarán de la locución):\n"
            "- `[PLANTILLA_NAVE: Nombre | categoria=S/M/L/XL/TRADE/MINE/AUX | modelo=Chasis o Nave | proposito=Rol doctrinal | propulsion=Motores y escudos | armas=Armamento y torretas | consumibles=Drones/Bengalas/Misiles | nota=Notas]`\n"
            "- `[BORRAR_PLANTILLA: id o nombre]`\n"
            "- `[PLAN_FLOTA: Nombre del proyecto | proposito=Propósito estratégico | prioridad=high/normal/low | unidades=2x Modelo o Plantilla (Rol), 6x Modelo (Rol) | nota=Notas]`"
        )
        return "[ACTIVOS, PLANTILLAS DE NAVES Y PLANIFICADOR DE FLOTAS]\n" + "\n".join(parts) + "\n\n"
