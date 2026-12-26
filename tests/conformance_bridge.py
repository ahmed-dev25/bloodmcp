#!/usr/bin/env python3
"""Minimal stdio <-> HTTP bridge so the official MCP conformance kit can grade
our stdio-only filesystem server. Not part of the shipped binary.

Usage: python3 tests/conformance_bridge.py --binary /data/bloodmcp/dist/bloodmcp --allow /tmp/x --port 8765
"""
import argparse, json, subprocess, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class Bridge:
    def __init__(self, cmd):
        self.cmd = cmd
        self.lock = threading.Lock()
        self.initialized = False
        self.start()

    def start(self):
        self.p = subprocess.Popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1)

    def reset(self):
        try:
            self.p.stdin.close(); self.p.wait(timeout=5)
        except Exception:
            self.p.kill()
        self.start()
        self.initialized = False

    def rpc(self, obj, fresh=False):
        with self.lock:
            if fresh and self.initialized:
                self.reset()
            self.p.stdin.write(json.dumps(obj) + "\n")
            self.p.stdin.flush()
            if obj.get("method") == "initialize":
                self.initialized = True
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("stdio server closed")
            return json.loads(line)

    def notify(self, obj):
        with self.lock:
            self.p.stdin.write(json.dumps(obj) + "\n")
            self.p.stdin.flush()

    def close(self):
        try:
            self.p.stdin.close(); self.p.wait(timeout=5)
        except Exception:
            self.p.kill()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--allow", required=True)
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    br = Bridge([a.binary, "filesystem", "--allow", a.allow])

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(n)
            try:
                obj = json.loads(body)
            except Exception:
                self.send_response(400); self.end_headers(); return
            method = obj.get("method", "") if isinstance(obj, dict) else ""
            if isinstance(obj, dict) and "id" not in obj:
                try: br.notify(obj)
                except Exception: pass
                self.send_response(202); self.end_headers(); return
            try:
                resp = br.rpc(obj, fresh=(method == "initialize")) if isinstance(obj, dict) else [br.rpc(x) for x in obj]
            except Exception as e:
                resp = {"jsonrpc": "2.0", "id": obj.get("id") if isinstance(obj, dict) else None,
                        "error": {"code": -32603, "message": str(e)}}
            sse_methods = ("tools/call", "prompts/get", "resources/read")
            if method in sse_methods:
                data = (": priming\nid: 1\nretry: 1000\n\n"
                        f"event: message\nid: 2\ndata: {json.dumps(resp)}\n\n").encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            data = json.dumps(resp).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            self.send_response(405); self.end_headers()
        def do_DELETE(self):
            self.send_response(405); self.end_headers()

    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    try:
        srv.serve_forever()
    finally:
        srv.shutdown(); br.close()

if __name__ == "__main__":
    main()
