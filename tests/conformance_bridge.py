#!/usr/bin/env python3
"""Streamable-HTTP <-> stdio bridge for the official MCP conformance kit.

The conformance kit only speaks HTTP (Streamable HTTP transport). This bridge runs a stdio
MCP server and exposes it at http://127.0.0.1:<port>/mcp:

  * POST JSON-RPC request  -> SSE stream carrying server notifications, server->client
                              requests (sampling / elicitation) and the final response.
  * POST JSON-RPC response or notification from the client -> forwarded to the server stdin.
  * A new `initialize` request restarts the stdio server (one process per client session).
  * GET / DELETE           -> 405 (no standalone server-initiated stream).
  * Non-localhost Host/Origin headers are rejected with 403 (DNS-rebinding protection).

Not part of the shipped binary.

Usage:
  python3 tests/conformance_bridge.py --binary dist/bloodmcp-fixture --port 8765
  python3 tests/conformance_bridge.py --binary dist/bloodmcp --arg filesystem --arg=--allow --arg /tmp/x --port 8765
"""
import argparse, json, queue, subprocess, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]", "::1")


class _Gen:
    """One stdio server process and the streams waiting on its output."""

    def __init__(self, p):
        self.p = p
        self.lock = threading.Lock()
        self.streams = {}     # json-encoded request id -> queue for that request's stream
        self.listeners = []   # queues that also receive notifications / server->client requests
        self.closed = False


class StdioServer:
    def __init__(self, cmd):
        self.cmd = cmd
        self.gen = self._spawn()

    def _spawn(self):
        p = subprocess.Popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True, bufsize=1)
        gen = _Gen(p)
        threading.Thread(target=self._read, args=(gen,), daemon=True).start()
        return gen

    def _read(self, gen):
        try:
            for line in gen.p.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                with gen.lock:
                    if isinstance(obj, dict) and "id" in obj and "method" not in obj:
                        q = gen.streams.get(json.dumps(obj["id"]))
                        if q is not None:
                            q.put(obj)
                    else:
                        for q in list(gen.listeners):
                            q.put(obj)
        finally:
            with gen.lock:
                gen.closed = True
                for q in list(gen.streams.values()) + list(gen.listeners):
                    q.put(None)

    def restart(self):
        old = self.gen
        self.gen = self._spawn()
        try:
            old.p.stdin.close()
        except Exception:
            pass
        try:
            old.p.wait(timeout=3)
        except Exception:
            old.p.kill()

    def write(self, gen, obj):
        with gen.lock:
            if gen.closed:
                return False
            try:
                gen.p.stdin.write(json.dumps(obj) + "\n")
                gen.p.stdin.flush()
                return True
            except Exception:
                return False

    def open_stream(self, gen, rid):
        q = queue.Queue()
        with gen.lock:
            gen.streams[rid] = q
            gen.listeners.append(q)
        return q

    def close_stream(self, gen, rid, q):
        with gen.lock:
            gen.streams.pop(rid, None)
            if q in gen.listeners:
                gen.listeners.remove(q)

    def close(self):
        gen = self.gen
        try:
            gen.p.stdin.close()
        except Exception:
            pass
        try:
            gen.p.wait(timeout=5)
        except Exception:
            gen.p.kill()


def make_handler(srv):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _host_ok(self):
            host = (self.headers.get("Host") or "").strip().lower()
            if host.startswith("["):
                hostname = host.split("]")[0] + "]"
            else:
                hostname = host.rsplit(":", 1)[0] if ":" in host else host
            if hostname not in LOCAL_HOSTS:
                return False
            origin = self.headers.get("Origin")
            if origin:
                try:
                    oh = (urlparse(origin).hostname or "").lower()
                except Exception:
                    return False
                if oh not in ("localhost", "127.0.0.1", "::1"):
                    return False
            return True

        def _reject(self):
            body = b'{"error":"forbidden host or origin"}'
            self.send_response(403)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _empty(self, code):
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_POST(self):
            if not self._host_ok():
                return self._reject()
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(n)
            try:
                obj = json.loads(raw)
            except Exception:
                return self._empty(400)
            if isinstance(obj, list):
                out = []
                for item in obj:
                    if isinstance(item, dict) and "method" in item and "id" in item:
                        if item.get("method") == "initialize":
                            srv.restart()
                        resp = self._rpc_sync(item)
                        if resp is not None:
                            out.append(resp)
                    elif isinstance(item, dict):
                        srv.write(srv.gen, item)
                data = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if not isinstance(obj, dict):
                return self._empty(400)
            if "method" not in obj:
                # Response to a server->client request, or a client notification.
                srv.write(srv.gen, obj)
                return self._empty(202)
            if obj.get("method") == "initialize":
                srv.restart()
            self._stream_request(obj)

        def _rpc_sync(self, obj):
            gen = srv.gen
            rid = json.dumps(obj.get("id"))
            q = srv.open_stream(gen, rid)
            try:
                if not srv.write(gen, obj):
                    return None
                while True:
                    try:
                        msg = q.get(timeout=180)
                    except queue.Empty:
                        return None
                    if msg is None:
                        return None
                    if isinstance(msg, dict) and "id" in msg and "method" not in msg and json.dumps(msg["id"]) == rid:
                        return msg
            finally:
                srv.close_stream(gen, rid, q)

        def _stream_request(self, obj):
            gen = srv.gen
            rid = json.dumps(obj.get("id"))
            q = srv.open_stream(gen, rid)
            if not srv.write(gen, obj):
                srv.close_stream(gen, rid, q)
                return self._empty(503)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            event_id = 0
            try:
                while True:
                    try:
                        msg = q.get(timeout=180)
                    except queue.Empty:
                        break
                    if msg is None:
                        break
                    event_id += 1
                    data = json.dumps(msg)
                    frame = f"id: {event_id}\nevent: message\ndata: {data}\n\n".encode()
                    self.wfile.write(f"{len(frame):x}\r\n".encode() + frame + b"\r\n")
                    self.wfile.flush()
                    if isinstance(msg, dict) and "id" in msg and "method" not in msg and json.dumps(msg["id"]) == rid:
                        break
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                srv.close_stream(gen, rid, q)
                try:
                    self.wfile.write(b"0\r\n\r\n")
                    self.wfile.flush()
                except Exception:
                    pass

        def do_GET(self):
            if not self._host_ok():
                return self._reject()
            self._empty(405)

        def do_DELETE(self):
            if not self._host_ok():
                return self._reject()
            self._empty(405)

    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp-fixture")
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--allow", default=None, help="shorthand for: --arg filesystem --arg=--allow --arg <dir>")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    args = list(a.arg)
    if a.allow is not None:
        args = ["filesystem", "--allow", a.allow] + args
    srv = StdioServer([a.binary] + args)
    httpd = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(srv))
    httpd.daemon_threads = True
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        srv.close()


if __name__ == "__main__":
    main()
