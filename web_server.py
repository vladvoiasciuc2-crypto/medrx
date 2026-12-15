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
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote, urlparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from fastmcp import Client
from guarded_server import mcp

client = None
loop = None


def run_async(coro):
    """Run a coroutine on the background loop and wait for the result."""
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result(timeout=60)


class Handler(BaseHTTPRequestHandler):
    def _json(self, code: int, obj: dict) -> None:
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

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
        elif path.startswith("/proposal/"):
            try:
                r = run_async(client.call_tool("get_proposal", {"proposal_id": unquote(path[len("/proposal/"):])}))
                self._json(200, r.data)
            except Exception as e:
                self._json(500, {"error": str(e)})
        else:
            self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length) or b"{}")
        path = urlparse(self.path).path
        try:
            if path == "/propose":
                r = run_async(client.call_tool("propose_schedule", {"drugs": data["drugs"]}))
            elif path == "/ask":
                r = run_async(client.call_tool("ask_leaflet", {"drug": data["drug"], "question": data["question"]}))
            elif path == "/approve":
                r = run_async(client.call_tool("approve_proposal", {"proposal_id": data["proposal_id"], "approver": data.get("approver", "doctor")}))
            elif path == "/reject":
                r = run_async(client.call_tool("reject_proposal", {"proposal_id": data["proposal_id"], "approver": data.get("approver", "doctor")}))
            elif path == "/save":
                r = run_async(client.call_tool("save_schedule", {"proposal_id": data["proposal_id"]}))
            else:
                self.send_error(404)
                return
            self._json(200, r.data)
        except Exception as e:
            self._json(500, {"error": str(e)})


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
