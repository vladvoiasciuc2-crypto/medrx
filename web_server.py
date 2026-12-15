"""Minimal web server for MedRx MVP demo.
Serves web/index.html and proxies tool calls to the MCP server (in-memory).
Usage: python web_server.py
Then open http://127.0.0.1:8765

Set GEMINI_API_KEY in the environment for real Gemini responses.
Set LLM_PROVIDER=fake for offline mode.
"""
import asyncio
import json
import os
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote, urlparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from fastmcp import Client
from fastmcp.exceptions import ToolError
from guarded_server import mcp

client = None
loop = None


def run_async(coro):
    """Run a coroutine on the background loop and wait for the result."""
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result(timeout=60)


MAX_BODY_BYTES = 1_000_000

# POST route -> (tool name, required JSON fields, optional fields with defaults)
POST_ROUTES = {
    "/propose": ("propose_schedule", ("drugs",), ()),
    "/ask": ("ask_leaflet", ("drug", "question"), ()),
    # No default approver: an empty name or a missing acknowledgement is refused by the backend (FR-09).
    "/approve": ("approve_proposal", ("proposal_id",), (("approver", ""), ("acknowledged", False))),
    "/reject": ("reject_proposal", ("proposal_id",), (("approver", ""),)),
    "/save": ("save_schedule", ("proposal_id",), ()),
}


def _validation_summary(err: Exception) -> str:
    """Turn a fastmcp/pydantic validation error into one short line, e.g. 'drugs: Input should be a valid list'."""
    parts, field = [], None
    for line in str(err).splitlines()[1:]:
        if not line.strip() or line.strip().startswith("For further information"):
            continue
        if not line.startswith(" "):
            field = line.strip()
        else:
            msg = line.strip().split(" [type=")[0]
            parts.append(f"{field}: {msg}" if field else msg)
    return "; ".join(parts) or str(err).splitlines()[0]


class Handler(BaseHTTPRequestHandler):
    def _json(self, code: int, obj: dict) -> None:
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, code: int, message: str, **extra) -> None:
        self._json(code, {"status": "ERROR", "error": message, **extra})

    def _call(self, tool: str, args: dict, refused_code: int = 200) -> None:
        try:
            r = run_async(client.call_tool(tool, args))
        except ToolError as e:
            self._error(400, f"invalid arguments: {_validation_summary(e)}")
            return
        except Exception:
            traceback.print_exc()
            self._error(500, "internal server error")
            return
        data = r.data
        code = refused_code if isinstance(data, dict) and data.get("status") == "REFUSED" else 200
        self._json(code, data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            html_path = os.path.join(os.path.dirname(__file__), "web", "index.html")
            with open(html_path, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        elif path == "/drugs":
            self._call("list_drugs", {})
        elif path == "/proposal" or path.startswith("/proposal/"):
            pid = unquote(path[len("/proposal/"):]) if path.startswith("/proposal/") else ""
            if not pid.strip():
                self._json(404, {"status": "REFUSED", "reason": "proposal id required",
                                 "rules": [{"rule": "no_such_proposal", "detail": "proposal id required", "outcome": "REFUSED"}]})
                return
            self._call("get_proposal", {"proposal_id": pid}, refused_code=404)
        else:
            self._error(404, f"not found: {path}")

    def do_POST(self):
        path = urlparse(self.path).path
        route = POST_ROUTES.get(path)
        if route is None:
            self._error(404, f"not found: {path}")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length < 0:
                raise ValueError
        except ValueError:
            self._error(400, "invalid Content-Length header")
            return
        if length > MAX_BODY_BYTES:
            self._error(413, f"request body too large (max {MAX_BODY_BYTES} bytes)")
            return
        raw = self.rfile.read(length) if length else b""
        try:
            data = json.loads(raw or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._error(400, "malformed JSON body")
            return
        if not isinstance(data, dict):
            self._error(400, "JSON body must be an object")
            return
        tool, required, optional = route
        missing = [k for k in required if k not in data]
        if missing:
            self._error(400, f"missing required field(s): {', '.join(missing)}", missing=missing)
            return
        args = {k: data[k] for k in required}
        for k, default in optional:
            args[k] = data.get(k, default)
        self._call(tool, args)


def start_loop():
    global loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_forever()


def main():
    global client
    t = threading.Thread(target=start_loop, daemon=True)
    t.start()
    while loop is None:
        pass
    client = Client(mcp)
    asyncio.run_coroutine_threadsafe(client.__aenter__(), loop).result()
    print("MedRx MVP UI: http://127.0.0.1:8765")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()


if __name__ == "__main__":
    main()
