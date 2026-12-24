#!/usr/bin/env python3
"""Automated setup & dependency installer for X4 Council Prototype.

Creates advisor/.venv, installs Python dependencies, downloads Kokoro-82M ONNX
voice models, seeds generic advisor templates & config.json (never overwriting
existing personal files), and verifies manual external requirements (agy, x4-mcp,
Edge/Chrome).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

INSTALLER_DIR = Path(__file__).resolve().parent
ROOT_DIR = INSTALLER_DIR.parent
CODE_DIR = ROOT_DIR / "code"
DATA_ROOT = ROOT_DIR / "data"
EXTENSIONS_DIR = ROOT_DIR / "extensions"
VENV_DIR = INSTALLER_DIR / ".venv"
KOKORO_DIR = DATA_ROOT / "kokoro"
TEMPLATES_DIR = CODE_DIR / "templates"
REQ_FILE = INSTALLER_DIR / "requirements.txt"
REQ_GPU_FILE = INSTALLER_DIR / "requirements-gpu.txt"
CONFIG_PATH = DATA_ROOT / "config.json"
CONFIG_EXAMPLE = TEMPLATES_DIR / "config.example.json"

KOKORO_RELEASE_BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
KOKORO_FILES = (
    ("kokoro-v1.0.onnx", f"{KOKORO_RELEASE_BASE}/kokoro-v1.0.onnx", 250_000_000),
    ("voices-v1.0.bin", f"{KOKORO_RELEASE_BASE}/voices-v1.0.bin", 20_000_000),
)
X4_MCP_REPO = "https://github.com/arslanrakh/x4-mcp.git"


def venv_python() -> Path:
    if sys.platform == "win32":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def _run(cmd: list[str], cwd: Path | None = None) -> None:
    print(f"> {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


MIN_PYTHON = (3, 11)
MAX_PYTHON_EXCLUSIVE = (3, 14)


def _is_supported_version(ver: tuple[int, int]) -> bool:
    return MIN_PYTHON <= ver < MAX_PYTHON_EXCLUSIVE


def _probe_python_version(py_exe: Path) -> tuple[int, int] | None:
    try:
        out = subprocess.check_output(
            [str(py_exe), "-c", "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=10,
        ).strip()
        parts = out.split(".")
        return int(parts[0]), int(parts[1])
    except Exception:
        return None


def _find_compatible_windows_py_cmd() -> list[str] | None:
    if sys.platform != "win32" or not shutil.which("py"):
        return None
    for ver in ("3.13", "3.12", "3.11"):
        try:
            res = subprocess.run(
                ["py", f"-{ver}", "-c", "import sys; raise SystemExit(0)"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                check=False,
            )
            if res.returncode == 0:
                return ["py", f"-{ver}"]
        except Exception:
            continue
    return None


def ensure_venv() -> Path:
    py = venv_python()
    if py.is_file():
        existing_ver = _probe_python_version(py)
        if existing_ver is None or not _is_supported_version(existing_ver):
            ver_str = f"{existing_ver[0]}.{existing_ver[1]}" if existing_ver else "desconocida"
            print(
                f"[1/5] Entorno virtual existente usa Python {ver_str} (incompatible; se requiere 3.11-3.13). "
                f"Recreando {VENV_DIR} con Python {sys.version_info.major}.{sys.version_info.minor}...",
                flush=True,
            )
            shutil.rmtree(VENV_DIR, ignore_errors=True)
    if not py.is_file():
        print(f"[1/5] Creando entorno virtual en {VENV_DIR} (Python {sys.version_info.major}.{sys.version_info.minor})...", flush=True)
        _run([sys.executable, "-m", "venv", str(VENV_DIR)])
    else:
        print(f"[1/5] Entorno virtual detectado en {VENV_DIR}.", flush=True)
    return py


def install_requirements(py: Path, with_gpu: bool = False) -> None:
    print("[2/5] Instalando dependencias Python en .venv...", flush=True)
    _run([str(py), "-m", "pip", "install", "--upgrade", "pip"])
    _run([str(py), "-m", "pip", "install", "-r", str(REQ_FILE)])
    if with_gpu and REQ_GPU_FILE.is_file():
        print("[2b] Instalando soporte GPU opcional (onnxruntime-gpu)...", flush=True)
        _run([str(py), "-m", "pip", "install", "-r", str(REQ_GPU_FILE)])


def download_kokoro_models() -> bool:
    print("[3/5] Comprobando modelos Kokoro-82M ONNX...", flush=True)
    KOKORO_DIR.mkdir(parents=True, exist_ok=True)
    all_ok = True
    for fname, url, min_bytes in KOKORO_FILES:
        dest = KOKORO_DIR / fname
        if dest.is_file() and dest.stat().st_size >= min_bytes:
            mb = dest.stat().st_size / (1024 * 1024)
            print(f"  ✓ {fname} ya existe ({mb:.1f} MB).", flush=True)
            continue
        tmp = dest.with_suffix(dest.suffix + ".part")
        print(f"  ↓ Descargando {fname} desde {url}...", flush=True)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "X4-Council-Prototype-Setup"})
            with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as out:
                total = int(resp.headers.get("Content-Length") or 0)
                downloaded = 0
                last_pct = -10
                while True:
                    chunk = resp.read(1024 * 256)
                    if not chunk:
                        break
                    out.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        pct = int(downloaded * 100 / total)
                        if pct >= last_pct + 10:
                            last_pct = pct
                            print(f"    {fname}: {pct}% ({downloaded // (1024 * 1024)} MB)", flush=True)
            if tmp.stat().st_size < min_bytes:
                raise RuntimeError(f"Archivo descargado incompleto ({tmp.stat().st_size} bytes)")
            tmp.replace(dest)
            print(f"  ✓ {fname} listo.", flush=True)
        except Exception as exc:
            all_ok = False
            try:
                if tmp.exists():
                    tmp.unlink()
            except Exception:
                pass
            print(f"  ⚠ No se pudo descargar {fname}: {exc}", flush=True)
            print("    Puedes usar Edge Neural temporalmente o descargar manualmente desde:", flush=True)
            print("    https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0", flush=True)
    return all_ok


def seed_templates_and_config(kokoro_ready: bool) -> None:
    print("[4/5] Preparando configuración y plantillas de consejeros...", flush=True)
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    (DATA_ROOT / "state").mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_EXAMPLE.read_text(encoding="utf-8")) if CONFIG_EXAMPLE.is_file() else {}
        if isinstance(cfg.get("tts"), dict):
            cfg["tts"]["engine"] = "kokoro" if kokoro_ready else "edge"
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  ✓ Creado data/{CONFIG_PATH.name} (motor TTS inicial: {'kokoro' if kokoro_ready else 'edge'}).", flush=True)
    else:
        print("  ✓ data/config.json existente conservado.", flush=True)

    for rel in ("consejeros", "consejeros_swi"):
        src_dir = TEMPLATES_DIR / rel
        dst_dir = DATA_ROOT / rel
        if not src_dir.is_dir():
            continue
        dst_dir.mkdir(parents=True, exist_ok=True)
        roster_file = dst_dir / "roster.json"
        if roster_file.exists():
            print(f"  ✓ data/{rel}/roster.json existente conservado.", flush=True)
            continue
        for f in src_dir.iterdir():
            if f.is_file() and not (dst_dir / f.name).exists():
                shutil.copy2(f, dst_dir / f.name)
        print(f"  ✓ Plantillas iniciales copiadas en data/{rel}/.", flush=True)


def check_or_install_x4_mcp(clone_if_missing: bool = False) -> bool:
    candidates = [
        EXTENSIONS_DIR / "x4-mcp" / "scripts" / "run-server.ps1",
        ROOT_DIR / "x4-mcp" / "scripts" / "run-server.ps1",
        ROOT_DIR.parent / "x4-mcp" / "scripts" / "run-server.ps1",
        ROOT_DIR.parent / "x4-mcp" / "x4-mcp" / "scripts" / "run-server.ps1",
    ]
    if any(c.is_file() for c in candidates):
        return True
    if not clone_if_missing:
        return False
    git_exe = shutil.which("git")
    if not git_exe:
        print("  ⚠ Git no encontrado en PATH; no se puede clonar x4-mcp automáticamente.", flush=True)
        return False
    EXTENSIONS_DIR.mkdir(parents=True, exist_ok=True)
    target = EXTENSIONS_DIR / "x4-mcp"
    print(f"  ↓ Clonando x4-mcp oficial desde {X4_MCP_REPO}...", flush=True)
    try:
        _run([git_exe, "clone", X4_MCP_REPO, str(target)])
        return (target / "scripts" / "run-server.ps1").is_file()
    except Exception as exc:
        print(f"  ⚠ Error clonando x4-mcp: {exc}", flush=True)
        return False


def print_manual_checks(x4_mcp_ok: bool) -> None:
    print("\n[5/5] Verificación de requisitos externos y motores IA:", flush=True)
    ollama = shutil.which("ollama")
    agy = shutil.which("agy") or shutil.which("agy.exe")
    if not agy and (Path.home() / ".gemini" / "bin" / "agy.exe").is_file():
        agy = str(Path.home() / ".gemini" / "bin" / "agy.exe")
    print(f"  {'✓' if ollama else '•'} Ollama local: {ollama or 'no detectado en PATH (puedes usar LM Studio, OpenAI, Claude, Gemini o cualquier API en ⚙ Ajustes)'}")
    if agy:
        print(f"  ✓ Antigravity CLI (opcional): {agy}")

    browsers = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    browser = next((b for b in browsers if Path(b).is_file()), None) or shutil.which("msedge") or shutil.which("chrome")
    print(f"  {'✓' if browser else '⚠'} Navegador modo app (Edge/Chrome): {browser or 'se usará el navegador predeterminado'}")
    print(f"  {'✓' if x4_mcp_ok else '⚠'} Puente X4 MCP (arslanrakh/x4-mcp): {'detectado' if x4_mcp_ok else 'NO DETECTADO'}")
    if not x4_mcp_ok:
        print(f"    -> Clónalo con: git clone {X4_MCP_REPO} \"{EXTENSIONS_DIR / 'x4-mcp'}\"")
        print("    -> Luego ejecuta extensions\\x4-mcp\\scripts\\install-extension.ps1 y desactiva Protected UI Mode en X4.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Instalador de X4 Council Prototype")
    ap.add_argument("--skip-kokoro", action="store_true", help="Omite la descarga de los archivos de modelo Kokoro (~340 MB)")
    ap.add_argument("--gpu", action="store_true", help="Instala onnxruntime-gpu además de runtime estándar")
    ap.add_argument("--with-x4mcp", action="store_true", help="Clona arslanrakh/x4-mcp automáticamente si falta y Git está disponible")
    ap.add_argument("--check-only", action="store_true", help="Solo comprueba rutas y estado actual sin instalar")
    args = ap.parse_args()

    cur_ver = (sys.version_info.major, sys.version_info.minor)
    if not _is_supported_version(cur_ver):
        alt_cmd = _find_compatible_windows_py_cmd()
        if alt_cmd:
            print(
                f"Aviso: Python {sys.version.split()[0]} no es compatible con kokoro-onnx (<3.14). "
                f"Relanzando instalador con {' '.join(alt_cmd)}...",
                flush=True,
            )
            res = subprocess.run(alt_cmd + [str(Path(__file__).resolve())] + sys.argv[1:], check=False)
            return res.returncode
        print(
            f"ERROR: Se requiere Python 3.11, 3.12 o 3.13 (detectado {sys.version.split()[0]}).\n"
            "kokoro-onnx y onnxruntime aún no tienen paquetes compatibles con Python 3.14/3.15.\n"
            "Instala Python 3.12 o 3.13 con cualquiera de estas opciones y vuelve a ejecutar 'Setup & Run.bat':\n"
            "  - PowerShell (Windows Python Manager): py install 3.12\n"
            "  - PowerShell (winget):                 winget install Python.Python.3.12\n"
            "  - Web oficial:                         https://www.python.org/downloads/release/python-31210/",
            file=sys.stderr,
        )
        return 1

    if args.check_only:
        has_onnx = any((KOKORO_DIR / f).is_file() for f in ("kokoro-v1.0.onnx", "kokoro-v1.0.int8.onnx", "kokoro-v1.0.fp16.onnx"))
        kokoro_ok = has_onnx and (KOKORO_DIR / "voices-v1.0.bin").is_file()
        x4_ok = check_or_install_x4_mcp(clone_if_missing=False)
        print(f"Python: {sys.version.split()[0]} | Venv: {venv_python().is_file()} | Kokoro modelos: {kokoro_ok}")
        print_manual_checks(x4_ok)
        return 0

    py = ensure_venv()
    install_requirements(py, with_gpu=args.gpu)
    kokoro_ok = False if args.skip_kokoro else download_kokoro_models()
    seed_templates_and_config(kokoro_ready=kokoro_ok)
    x4_ok = check_or_install_x4_mcp(clone_if_missing=args.with_x4mcp)
    print_manual_checks(x4_ok)
    print("\nInstalación finalizada. Inicia la aplicación con 'X4 Council Prototype.bat'.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
