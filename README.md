# X4 Council Prototype

> **AVISO IMPORTANTE — PROTOTIPO VIBECODEADO EXPERIMENTAL:**
> Este proyecto es un **prototipo vibecodeado** desarrollado de forma iterativa para experimentar con un consejo de asesores IA conectado a *X4: Foundations*. Aunque el núcleo está probado, puede contener errores de borde, dependencias específicas de entorno y cambios entre versiones sin garantía de retrocompatibilidad.

Interfaz de escritorio local con hasta **4 consejeros estratégicos IA** compatibles con **cualquier modelo o proveedor LLM** (modelos locales con **Ollama / LM Studio**, APIs compatibles con OpenAI, **OpenRouter**, **DeepSeek**, **Groq**, **Anthropic Claude**, **Google Gemini**, **Antigravity CLI** opcional o cualquier CLI propio), conectados en **solo lectura** a tu partida de **X4: Foundations** (Vanilla o *Star Wars Interworlds*).

Incluye caché de telemetría compartida, sistema de alertas configurables con niebla de guerra, perfiles de sensibilidad (`Vuelo` / `Equilibrado` / `Gestión`), síntesis de voz offline con **Kokoro-82M** (+ DSP alienígena) o **Edge Neural**, y dictado local opcional con Whisper.

---

## Créditos y Atribución

Este prototipo **no existiría sin el trabajo de terceros**. Reconocimiento expreso a:

- **[`arslanrakh/x4-mcp`](https://github.com/arslanrakh/x4-mcp)** (Licencia MIT, Copyright © Arslan R.) — **Puente MCP y DLL nativa (`x4mcp_64.dll`)** que permite consultar el estado Lua en vivo de *X4: Foundations*. Todo el acceso al juego se realiza a través de su proyecto.
- **[`thewh1teagle/kokoro-onnx`](https://github.com/thewh1teagle/kokoro-onnx)** y **Kokoro-82M (hexgrad)** — Motor TTS local ONNX offline y archivos de modelo/voces (`kokoro-v1.0.onnx`, `voices-v1.0.bin`).
- **`edge-tts`** y **`faster-whisper`** (SYSTRAN / CTranslate2) — Síntesis neuronal en la nube opcional y transcripción offline de micrófono.
- **Egosoft** (*X4: Foundations*) y al equipo modder de **Star Wars Interworlds (SWI)**.

---

## Proveedores IA Soportados (Cualquier Modelo)

Desde **`⚙ Ajustes → Proveedor IA y Modelo`** puedes elegir y probar cualquier backend sin tocar código (incluso asignar modelos distintos por consejero o heredar el modelo global):

| Proveedor | Ejemplos compatibles | API Key requerida | Notas |
| --- | --- | --- | --- |
| **Compatible OpenAI** (`openai_compat`) | **Ollama** (`127.0.0.1:11434/v1`), **LM Studio** (`127.0.0.1:1234/v1`), **OpenAI**, **OpenRouter**, **DeepSeek**, **Groq**, **vLLM**, **llama.cpp** | Solo para APIs cloud (`OPENAI_API_KEY`, etc.). **Ollama/LM Studio = gratis y local** | Detecta automáticamente la lista de modelos disponibles vía `/models` |
| **Google Gemini API** (`gemini_api`) | `gemini-2.5-flash`, `gemini-2.5-pro`, etc. | `GEMINI_API_KEY` / `GOOGLE_API_KEY` o en Ajustes | REST SSE directo sin CLI externo |
| **Anthropic Claude API** (`anthropic`) | `claude-3-5-haiku-latest`, `claude-sonnet-4-0`, etc. | `ANTHROPIC_API_KEY` o en Ajustes | Mensajes en streaming nativo |
| **Antigravity CLI** (`antigravity_cli`, opcional) | Modelos disponibles en `agy` | Sesión `agy` | Permite además lectura/tool-calling adicional si está en modo *En vivo* |
| **CLI personalizado** (`custom_cli`) | Cualquier comando (`claude`, script propio, etc.) | Según tu herramienta | Recibe prompt por `stdin` y devuelve respuesta por `stdout` |

> **Nota sobre telemetría:** En todos los proveedores HTTP y CLI externos, el propio servidor Python captura el snapshot de X4 mediante `x4-mcp` (tanto en modo **Caché** como al refrescar en modo **En vivo**) e inyecta la personalidad `.md` y las directivas directamente en el `system prompt`. No necesitas soporte de MCP nativo en tu modelo local para usar todo el sistema.

---

## Estructura de Carpetas

- **`code/`** — Código fuente de la aplicación (`server.py`, `launcher.py`, `ui/`, `assets/`, `scripts/` y `templates/`).
- **`data/`** — Datos personales y persistentes (`config.json`, `state/`, `consejeros/`, `consejeros_swi/`, `informes/`, modelos `kokoro/`, `voices_ref/` y `runtime/`).
- **`extensions/`** — Extensiones y puentes externos (como `extensions/x4-mcp/`).
- **`installer/`** — Instalador automatizado (`setup_env.py`), `requirements*.txt` y entorno virtual `.venv/`.

---

## Requisitos del Sistema

### 1. Qué se instala AUTOMÁTICAMENTE (`Setup & Run.bat` / `installer/setup_env.py`)

Al ejecutar **`Setup & Run.bat`** (o al abrir **`X4 Council Prototype.bat`** la primera vez), el instalador crea e instala automáticamente:

- Entorno virtual aislado en `installer/.venv`.
- Dependencias Python definidas en [`installer/requirements.txt`](installer/requirements.txt):
  - `kokoro-onnx`, `espeakng-loader`, `phonemizer`, `onnxruntime` (motor de voz offline Kokoro).
  - `edge-tts` (voces Edge Neural).
  - `numpy`, `scipy`, `soundfile`, `psutil` (procesamiento DSP alienígena y monitorización RAM/VRAM).
  - `faster-whisper` (dictado offline por micrófono con `Ctrl+Espacio`).
- Descarga automática de los pesos oficiales de **Kokoro v1.0** en `data/kokoro/` (~340 MB):
  - `kokoro-v1.0.onnx` (~310 MB)
  - `voices-v1.0.bin` (~27 MB)
- Copia inicial de [`code/templates/config.example.json`](code/templates/config.example.json) → `data/config.json` y de las **plantillas genéricas de consejeros + `partida.md`** (`code/templates/` → `data/consejeros/` y `data/consejeros_swi/`), sin sobrescribir nunca tus archivos personales si ya existen.
- *Opcional automático:* si ejecutas `py -3 installer\setup_env.py --with-x4mcp` (con `git` instalado), clona automáticamente `arslanrakh/x4-mcp` en `./extensions/x4-mcp`.

### 2. Requisitos MANUALES obligatorios (no se pueden instalar solos)

Debes instalar o configurar manualmente en tu equipo:

1. **X4: Foundations 9.0 o superior** (Windows, o Wine/Proton en Linux/macOS según compatibilidad de `x4-mcp`).
2. **Puente `x4-mcp` descargado y su extensión instalada en el juego:**
   - Descarga/clona `https://github.com/arslanrakh/x4-mcp` dentro de `extensions/x4-mcp/`.
   - Instala su extensión dentro de la carpeta `extensions/` de X4 ejecutando `extensions/x4-mcp/scripts/install-extension.ps1`.
3. **Desactivar `Protected UI Mode` en X4 (OBLIGATORIO para que `x4-mcp` cargue su DLL):**
   - Cierra el juego y añade `<protectedui>false</protectedui>` antes de `</root>` en tu `config.xml` de usuario de X4 (ver detalles y advertencias en `extensions/x4-mcp/README.md`).
4. **Al menos un motor/modelo IA configurado:**
   - **Local y gratuito (por defecto):** instala [Ollama](https://ollama.com/) o LM Studio y descarga un modelo (ej. `ollama pull llama3.1:8b` o `qwen2.5:14b`).
   - **O en la nube:** configura tu API Key (OpenAI, OpenRouter, DeepSeek, Groq, Anthropic o Gemini) en `⚙ Ajustes`, **o** usa opcionalmente `agy` si prefieres Antigravity CLI.
5. **Python 3.11 o superior** instalado en Windows con la casilla **"Add Python to PATH"** marcada.
6. **Microsoft Edge o Google Chrome** instalado (usado para abrir la interfaz en modo ventana de escritorio `--app=`).
7. *(Solo para clonación/actualización cómoda)* **Git** instalado en PATH.
8. *(Opcional GPU para Kokoro)* **Drivers NVIDIA + CUDA 12 / cuDNN 9** si ejecutas `py -3 installer\setup_env.py --gpu` para síntesis de voz local por GPU.

---

## Instalación y Puesta en Marcha Rápida

1. Descarga o clona este repositorio en una carpeta (por ejemplo `X4 Council Prototype`).
2. Coloca dentro de `extensions/x4-mcp` [`arslanrakh/x4-mcp`](https://github.com/arslanrakh/x4-mcp) e instala su extensión en X4 con `Protected UI Mode` desactivado.
   ```powershell
   # Opcional si tienes git: el instalador también puede clonar x4-mcp
   py -3 installer\setup_env.py --with-x4mcp
   ```
3. Si vas a usar IA local gratis con **Ollama**, asegúrate de tenerlo arrancado y con un modelo descargado (por ejemplo `ollama pull llama3.1:8b`), o bien cambia el proveedor/API Key desde `⚙ Ajustes` nada más abrir la app.
4. Haz doble clic en **`Setup & Run.bat`** (la primera vez instala `installer/.venv` y Kokoro; con `--skip-kokoro` puedes omitir los ~340 MB y usar **Edge Neural** o **SAPI**).
5. En usos posteriores, abre directamente **`X4 Council Prototype.bat`**.

---

## Riesgos y Advertencias de Seguridad / Uso

Lee cuidadosamente antes de usar este prototipo:

1. **Naturaleza experimental (*Prototipo Vibecodeado*):**
   Código generado mediante desarrollo iterativo asistido por IA (*vibecoding*). Pueden existir errores inesperados ante configuraciones atípicas, modelos locales pequeños que no sigan bien formatos como `[PASO]` / `---DOSSIER---`, mods pesados de X4 o cambios de API tras parches de Egosoft.
2. **Desactivación de `Protected UI Mode` en X4:**
   Para que `x4-mcp` funcione, X4 debe permitir cargar bibliotecas nativas (`package.loadlib` → `x4mcp_64.dll`). Esto reduce el aislamiento de mods Lua UI: **no instales mods de UI desconocidos o no verificados mientras tengas `Protected UI Mode` desactivado**.
3. **Interacción con el servidor MCP (`SOLO LECTURA` por diseño):**
   Los consejeros operan en **solo lectura** sobre el snapshot de `x4-mcp`. Si habilitas opcionalmente `Antigravity CLI (agy)` con herramientas activas, revisa el uso de herramientas bajo tu criterio y haz copias de seguridad periódicas de tus partidas.
4. **Privacidad de claves API y telemetría:**
   - Si guardas una `api_key` desde `⚙ Ajustes`, se almacenará localmente en `data/config.json` (ignorado por Git). Si prefieres no guardarla en disco, utiliza variables de entorno (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, etc.) o usa modelos 100% locales con **Ollama / LM Studio**.
   - Al usar APIs en la nube, el resumen de tu partida (`snapshot`) se envía al proveedor que hayas elegido.
5. **Consumo de cuota/VRAM/RAM y bloqueos por Antivirus/Firewall:**
   - Consultar a la mesa completa puede invocar hasta 4 consejeros seguidos. Con APIs de pago esto consume tokens/créditos (se mitiga con caché compartida y silencio `[PASO]`).
   - Kokoro ONNX consume ~450–600 MB RAM en CPU (o ~600 MB VRAM en GPU), además de la VRAM que requiera un LLM local si corres Ollama en la misma tarjeta gráfica que X4.
   - Puertos locales usados en `127.0.0.1`: `:8780` (UI), `:8766` (MCP HTTP) y `:8765` (X4 TCP). Windows Defender/SmartScreen puede avisar con scripts `.bat` o la DLL nativa de `x4-mcp`.

---

## Privacidad, Consejeros Genéricos y Cómo Actualizar en GitHub

Este repositorio está diseñado para **no subir nunca tus datos personales, claves, partidas ni consejeros privados**:

- En Git solo se incluyen las **plantillas genéricas** en `code/templates/consejeros/` (Vanilla) y `code/templates/consejeros_swi/` (SWI), con `"model": ""` para heredar automáticamente el modelo que configures en `⚙ Ajustes`:
  1. `intel.md` — Oficial de Inteligencia (`INTEL`)
  2. `guerra.md` — Comandante Táctico (`GUERRA`)
  3. `comercio.md` — Director Comercial (`COMERCIO`)
  4. `expansion.md` — Ingeniero Jefe (`EXPANSIÓN`)
  5. `partida.md` — Contexto de campaña, compañía y trato al jugador
- [`.gitignore`](.gitignore) ignora automáticamente `/data/*` (salvo `.gitkeep` y `voices_ref/README.txt`), `/installer/.venv/` y `/extensions/*`.
- **Actualizar sin perder tus consejeros:** en tu copia local puedes editar libremente `data/consejeros/`, `data/consejeros_swi/` y `data/config.json`. Un `git pull` actualiza `code/` e `installer/` sin tocar tus archivos personales.
- **Publicar GitHub Releases:** al subir un tag `v*` (ej. `git tag v0.1.0-proto && git push origin v0.1.0-proto`), [`.github/workflows/release.yml`](.github/workflows/release.yml) genera automáticamente `X4-Council-Prototype-<tag>-win64.zip` limpio.
