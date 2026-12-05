#!/usr/bin/env python3
"""
Desbloquea llamadas/cutscenes atascadas en X4: Foundations a traves de x4mcp.

Modos de conexion (automatico por defecto):
  1) Si el servidor HTTP de x4mcp esta activo (por defecto http://127.0.0.1:8766/mcp),
     ejecuta la limpieza a traves de la herramienta MCP `x4_exec` (sin conflicto
     con el puerto 8765).
  2) Si el servidor MCP no esta activo, escucha directamente en 127.0.0.1:8765
     esperando a que el mod `x4mcp` de X4 se conecte.

Uso:
    python unstick_x4_call.py           # Desbloquea llamadas/cutscenes atascadas
    python unstick_x4_call.py --status  # Solo muestra el estado actual sin modificar nada
    python unstick_x4_call.py --json    # Salida estructurada en JSON
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_HOST = os.environ.get("X4MCP_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.environ.get("X4MCP_GAME_PORT", "8765"))
DEFAULT_MCP_URL = os.environ.get("X4MCP_URL", "http://127.0.0.1:8766/mcp")

LUA_STATUS = r"""
pcall(ffi.cdef, "void AbortCurrentNotification();")
pcall(ffi.cdef, "int GetNotificationID(const size_t num);")
pcall(ffi.cdef, "size_t GetNumNotifications();")
pcall(ffi.cdef, "const char* GetSaveInquiryReason(void);")
pcall(ffi.cdef, "const char* GetSaveInquiryText();")
pcall(ffi.cdef, "bool IsConversationActive(void);")
pcall(ffi.cdef, "bool IsConversationCancelling(void);")
pcall(ffi.cdef, "bool IsFullscreenCutsceneActive(void);")

local function safe_str(fn)
    local ok, res = pcall(fn)
    if ok and res ~= nil then
        local ok2, s = pcall(ffi.string, res)
        if ok2 then return s end
    end
    return ""
end

local function safe_bool(fn)
    local ok, res = pcall(fn)
    return ok and (res == true) or false
end

local ok_n, raw_n = pcall(C.GetNumNotifications)
local n = ok_n and tonumber(raw_n) or 0
local cutscenes = {}
for i = 1, n do
    local ok_id, nid = pcall(C.GetNotificationID, i)
    if ok_id and nid ~= nil then
        local d = GetNotificationDetails and GetNotificationDetails(nid) or nil
        if d and d.cutsceneDescriptor ~= nil then
            cutscenes[#cutscenes + 1] = {
                id = tonumber(nid) or tostring(nid),
                header = (d.header and d.header.text) or "",
                duration = d.duration,
            }
        end
    end
end

local save_possible = nil
if type(IsSavingPossible) == "function" then
    local ok_s, res_s = pcall(IsSavingPossible, false)
    if ok_s then save_possible = (res_s == true) end
end

return {
    save_possible = save_possible,
    save_reason = safe_str(C.GetSaveInquiryReason),
    save_text = safe_str(C.GetSaveInquiryText),
    is_conversation_active = safe_bool(C.IsConversationActive),
    is_conversation_cancelling = safe_bool(C.IsConversationCancelling),
    is_fullscreen_cutscene = safe_bool(C.IsFullscreenCutsceneActive),
    cutscene_notifications = cutscenes,
    total_notifications = n,
}
"""

LUA_UNSTICK = r"""
pcall(ffi.cdef, "void AbortCurrentNotification();")
pcall(ffi.cdef, "int GetNotificationID(const size_t num);")
pcall(ffi.cdef, "size_t GetNumNotifications();")
pcall(ffi.cdef, "const char* GetSaveInquiryReason(void);")
pcall(ffi.cdef, "const char* GetSaveInquiryText();")
pcall(ffi.cdef, "bool IsConversationActive(void);")
pcall(ffi.cdef, "bool IsConversationCancelling(void);")
pcall(ffi.cdef, "bool IsFullscreenCutsceneActive(void);")

local function safe_str(fn)
    local ok, res = pcall(fn)
    if ok and res ~= nil then
        local ok2, s = pcall(ffi.string, res)
        if ok2 then return s end
    end
    return ""
end

local function safe_bool(fn)
    local ok, res = pcall(fn)
    return ok and (res == true) or false
end

local function get_status()
    local ok_n, raw_n = pcall(C.GetNumNotifications)
    local n = ok_n and tonumber(raw_n) or 0
    local cutscenes = {}
    for i = 1, n do
        local ok_id, nid = pcall(C.GetNotificationID, i)
        if ok_id and nid ~= nil then
            local d = GetNotificationDetails and GetNotificationDetails(nid) or nil
            if d and d.cutsceneDescriptor ~= nil then
                cutscenes[#cutscenes + 1] = {
                    id = tonumber(nid) or tostring(nid),
                    header = (d.header and d.header.text) or "",
                    duration = d.duration,
                }
            end
        end
    end
    local save_possible = nil
    if type(IsSavingPossible) == "function" then
        local ok_s, res_s = pcall(IsSavingPossible, false)
        if ok_s then save_possible = (res_s == true) end
    end
    return {
        save_possible = save_possible,
        save_reason = safe_str(C.GetSaveInquiryReason),
        save_text = safe_str(C.GetSaveInquiryText),
        is_conversation_active = safe_bool(C.IsConversationActive),
        is_conversation_cancelling = safe_bool(C.IsConversationCancelling),
        is_fullscreen_cutscene = safe_bool(C.IsFullscreenCutsceneActive),
        cutscene_notifications = cutscenes,
        total_notifications = n,
    }
end

local before = get_status()
local cancelled_conv = false
if before.is_conversation_active then
    if type(UnsuspendConversation) == "function" then pcall(UnsuspendConversation) end
    if type(CancelConversation) == "function" then pcall(CancelConversation) end
    cancelled_conv = true
end

local aborted = 0
local max_aborts = 16
for _ = 1, max_aborts do
    local cur = get_status()
    local blocked = (cur.save_reason == "cutscene") or (#cur.cutscene_notifications > 0)
    if not blocked then
        break
    end
    local prev_n = cur.total_notifications
    pcall(C.AbortCurrentNotification)
    aborted = aborted + 1
    local ok_n, raw_n = pcall(C.GetNumNotifications)
    local next_n = ok_n and tonumber(raw_n) or prev_n
    if aborted >= 3 and next_n >= prev_n and safe_str(C.GetSaveInquiryReason) == cur.save_reason then
        break
    end
end

local after = get_status()
return {
    before = before,
    after = after,
    cancelled_conversation = cancelled_conv,
    aborted_notifications = aborted,
}
"""


class LineReader:
    def __init__(self, conn: socket.socket):
        self.conn = conn
        self.buf = b""

    def next_msg(self, timeout: float) -> dict | None:
        deadline = time.time() + timeout
        while True:
            if b"\n" in self.buf:
                line, self.buf = self.buf.split(b"\n", 1)
                text = line.decode("utf-8", "replace").strip()
                if not text:
                    continue
                try:
                    msg = json.loads(text)
                except json.JSONDecodeError:
                    return None
                if isinstance(msg, dict):
                    return msg
                return None

            remaining = deadline - time.time()
            if remaining <= 0:
                raise TimeoutError("Tiempo de espera agotado esperando respuesta de X4.")
            self.conn.settimeout(min(1.0, remaining))
            try:
                chunk = self.conn.recv(65536)
            except socket.timeout:
                continue
            if not chunk:
                raise ConnectionError("X4 cerro la conexion.")
            self.buf += chunk


def is_mcp_http_reachable(mcp_url: str, timeout: float = 0.5) -> bool:
    parsed = urllib.parse.urlparse(mcp_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class McpHttpClient:
    def __init__(self, url: str):
        self.url = url
        self.sid: str | None = None
        self.seq = 0

    def _post(self, payload: dict, timeout: float) -> tuple[str | None, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.sid:
            headers["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.headers.get("Mcp-Session-Id"), resp.read().decode("utf-8", errors="replace")

    @staticmethod
    def _parse_body(raw: str) -> dict | None:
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

    def ensure_initialized(self, timeout: float = 4.0) -> None:
        if self.sid:
            return
        sid, _ = self._post(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "x4-unstick-call", "version": "1.0"},
                },
            },
            timeout=timeout,
        )
        if sid:
            self.sid = sid
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, timeout=timeout)

    def eval_lua(self, lua_code: str, timeout: float = 15.0) -> dict:
        self.ensure_initialized(timeout=min(timeout, 4.0))
        self.seq += 1
        py_code = (
            "import json\n"
            f"print(json.dumps(x4.lua({json.dumps(lua_code)}), ensure_ascii=False, separators=(',', ':')))"
        )
        _, body = self._post(
            {
                "jsonrpc": "2.0",
                "id": 10 + self.seq,
                "method": "tools/call",
                "params": {"name": "x4_exec", "arguments": {"code": py_code}},
            },
            timeout=timeout,
        )
        parsed = self._parse_body(body)
        if not parsed or "result" not in parsed:
            raise RuntimeError("Respuesta invalida del servidor MCP.")
        res_obj = parsed["result"]
        content = res_obj.get("content") or []
        txt = content[0].get("text", "") if content and isinstance(content[0], dict) else ""
        if res_obj.get("isError"):
            raise RuntimeError(txt or "Error ejecutando x4_exec en MCP.")
        return json.loads(txt)


def accept_x4_connection(host: str, port: int, timeout: float, quiet: bool = False) -> tuple[socket.socket, LineReader]:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    else:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind((host, port))
    except OSError as e:
        srv.close()
        raise RuntimeError(
            f"No se pudo abrir {host}:{port} ({e}).\n"
            "Seguramente ya hay un servidor MCP ocupando ese puerto.\n"
            "Cierra el servidor MCP que este usando el puerto 8765 o pasa --mcp-url."
        ) from e

    srv.listen(4)
    if not quiet:
        print(f"Escuchando en {host}:{port}...")
        print("IMPORTANTE: Haz clic en la ventana de X4 para que avance frames y conecte (tarda ~2 s).")

    deadline = time.time() + timeout
    try:
        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise TimeoutError(
                    "X4 no se conecto a tiempo. Asegurate de tener el mod 'x4mcp' activo, "
                    "el 'Modo UI protegido' desactivado y la ventana de X4 en primer plano."
                )
            srv.settimeout(min(1.0, remaining))
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                continue

            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            reader = LineReader(conn)
            try:
                hello = reader.next_msg(timeout=5.0)
            except (TimeoutError, ConnectionError, OSError):
                conn.close()
                continue

            if not hello or hello.get("t") != "hello":
                conn.close()
                continue

            if not quiet:
                print("X4 conectado.")
            return conn, reader
    finally:
        srv.close()


def wait_for_savegame(reader: LineReader, timeout: float, quiet: bool = False) -> None:
    deadline = time.time() + timeout
    warned_menu = False
    while True:
        remaining = deadline - time.time()
        if remaining <= 0:
            raise TimeoutError("X4 esta conectado pero no se detecto ninguna partida cargada.")
        msg = reader.next_msg(timeout=remaining)
        if msg is None:
            continue
        if msg.get("t") == "hb":
            if msg.get("loaded"):
                return
            if not warned_menu and not quiet:
                print("X4 esta en el menu principal. Carga una partida para continuar...")
                warned_menu = True


def direct_eval_lua(conn: socket.socket, reader: LineReader, seq: int, code: str, timeout: float = 30.0) -> dict:
    payload = {"t": "req", "seq": seq, "op": "eval", "args": {"code": code}}
    conn.sendall(json.dumps(payload, separators=(",", ":")).encode("utf-8") + b"\n")
    deadline = time.time() + timeout
    while True:
        remaining = deadline - time.time()
        if remaining <= 0:
            raise TimeoutError(
                "X4 no respondio a tiempo. Si minimizaste X4, vuelve a la ventana del juego."
            )
        msg = reader.next_msg(timeout=remaining)
        if msg and msg.get("t") == "resp" and msg.get("seq") == seq:
            if not msg.get("ok"):
                raise RuntimeError(f"{msg.get('err')}: {msg.get('detail')}")
            results = (msg.get("data") or {}).get("results") or []
            return results[0] if len(results) == 1 else results


def run_unstick_passes(eval_fn, status_only: bool) -> dict:
    if status_only:
        st = eval_fn(LUA_STATUS)
        return {"ok": True, "status_only": True, "status": st}

    total_aborted = 0
    cancelled_any_conv = False
    first_before = None
    last_after = None

    for pass_idx in range(5):
        res = eval_fn(LUA_UNSTICK)
        if first_before is None:
            first_before = res.get("before") or {}
        last_after = res.get("after") or {}
        total_aborted += int(res.get("aborted_notifications") or 0)
        cancelled_any_conv = cancelled_any_conv or bool(res.get("cancelled_conversation"))

        blocked = (
            last_after.get("save_reason") == "cutscene"
            or len(last_after.get("cutscene_notifications") or []) > 0
            or bool(last_after.get("is_conversation_active"))
        )
        if not blocked and pass_idx >= 1:
            break
        if not blocked and int(res.get("aborted_notifications") or 0) == 0 and not res.get("cancelled_conversation"):
            break
        time.sleep(1.2)

    return {
        "ok": True,
        "status_only": False,
        "before": first_before or {},
        "after": last_after or {},
        "aborted_notifications": total_aborted,
        "cancelled_conversation": cancelled_any_conv,
    }


def print_status(st: dict, label: str) -> None:
    cutscenes = st.get("cutscene_notifications") or []
    print(f"\n[{label}]")
    print(f"  Guardado posible : {st.get('save_possible')} ({st.get('save_reason')}) -> {st.get('save_text')}")
    print(f"  Conversacion act.: {st.get('is_conversation_active')} | Cutscene pantalla: {st.get('is_fullscreen_cutscene')}")
    print(f"  Notificaciones   : {st.get('total_notifications')} totales, {len(cutscenes)} con escena/llamada")
    for c in cutscenes:
        hdr = (c.get("header") or "").replace("\x1b[menu_mission_plot]", "").strip()
        dur = c.get("duration")
        dur_txt = f"{dur:.1f}s" if isinstance(dur, (int, float)) else "sin limite"
        print(f"    - ID {c.get('id')}: {hdr or '(sin titulo)'} [{dur_txt}]")


def main() -> int:
    parser = argparse.ArgumentParser(description="Desbloquea llamadas/cutscenes atascadas en X4.")
    parser.add_argument("--host", default=DEFAULT_HOST, help="IP local (por defecto 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Puerto TCP directo de x4mcp (por defecto 8765)")
    parser.add_argument("--mcp-url", default=DEFAULT_MCP_URL, help="URL HTTP de x4mcp si esta activo (por defecto http://127.0.0.1:8766/mcp)")
    parser.add_argument("--direct", action="store_true", help="Forzar conexion TCP directa en --port sin intentar --mcp-url")
    parser.add_argument("--timeout", type=float, default=90.0, help="Tiempo maximo esperando conexion (s)")
    parser.add_argument("--status", action="store_true", help="Solo consultar estado sin abortar llamadas")
    parser.add_argument("--json", action="store_true", help="Imprimir resultado en JSON")
    args = parser.parse_args()

    use_mcp = (not args.direct) and bool(args.mcp_url) and is_mcp_http_reachable(args.mcp_url)

    conn = None
    try:
        if use_mcp:
            client = McpHttpClient(args.mcp_url)
            if not args.json:
                print(f"Usando servidor MCP activo ({args.mcp_url})...")
            out = run_unstick_passes(lambda code: client.eval_lua(code, timeout=min(args.timeout, 20.0)), args.status)
            out["mode"] = "mcp"
        else:
            conn, reader = accept_x4_connection(args.host, args.port, args.timeout, quiet=args.json)
            wait_for_savegame(reader, timeout=args.timeout, quiet=args.json)
            seq = [0]

            def _direct_eval(code: str) -> dict:
                seq[0] += 1
                return direct_eval_lua(conn, reader, seq[0], code, timeout=min(args.timeout, 30.0))

            out = run_unstick_passes(_direct_eval, args.status)
            out["mode"] = "direct"

        if args.json:
            print(json.dumps(out, ensure_ascii=False))
            return 0

        if out.get("status_only"):
            print_status(out.get("status") or {}, "Estado actual")
            return 0

        print_status(out.get("before") or {}, "Antes")
        aborted = int(out.get("aborted_notifications") or 0)
        cancelled = bool(out.get("cancelled_conversation"))
        print(
            f"\nAcciones realizadas: {aborted} llamada(s)/escena(s) abortada(s)"
            + (", conversacion cancelada" if cancelled else "")
            + "."
        )
        after = out.get("after") or {}
        print_status(after, "Despues")
        if after.get("save_possible"):
            print("\nOK: El juego ya permite guardar partida.")
        else:
            print("\nAVISO: El guardado sigue bloqueado; revisa el motivo indicado arriba.")
        return 0
    except Exception as e:
        if args.json:
            print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        else:
            print(f"\nERROR: {e}", file=sys.stderr)
        return 1
    finally:
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
