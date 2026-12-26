#!/usr/bin/env python3
"""Differential parity: bloodmcp-fetch vs official mcp-server-fetch (uvx).

Most cases compare the complete tool output byte-for-byte against the official server:
Markdown extraction (headings, inline code, lists, links, title), truncation notices,
start_index slicing, raw mode, non-HTML content types, and robots.txt refusal.
The official server's errors are wrapped by the Python MCP SDK ("Error executing tool fetch: "),
so error cases are compared on isError plus key content instead of the wrapper prefix.

Usage: python3 tests/parity_fetch.py --binary /data/bloodmcp/dist/bloodmcp
"""
import argparse, json, os, subprocess, sys

def fetch_binary(core):
    d = os.path.dirname(os.path.abspath(core))
    for name in ("bloodmcp-fetch", "bloodmcp-fetch.exe"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return os.path.join(d, "bloodmcp-fetch")

def start(cmd):
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, bufsize=1)
    i = [1]
    def call(method, params):
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i[0], "method": method, "params": params}) + "\n")
        p.stdin.flush()
        i[0] += 1
        return json.loads(p.stdout.readline())
    call("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                        "clientInfo": {"name": "parity-fetch", "version": "1"}})
    return p, call

def fetch(call, args):
    r = call("tools/call", {"name": "fetch", "arguments": args})
    res = r.get("result", {})
    text = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
    return {"isError": bool(res.get("isError", False)), "text": text}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--write-results", default="bench/results/parity_fetch.json")
    a = ap.parse_args()
    env = dict(os.environ)
    env["PATH"] = os.path.expanduser("~/.local/node/bin") + os.pathsep + env.get("PATH", "")
    pa, ca = start([fetch_binary(a.binary)])
    pb, cb = start(["uvx", "mcp-server-fetch"])
    results = []

    def case(name, args, mode):
        ra = fetch(ca, args)
        rb = fetch(cb, args)
        if mode == "exact":
            ok = ra == rb and not ra["isError"]
            why = "byte-for-byte identical output"
        elif mode == "error":
            ok = ra["isError"] and rb["isError"]
            why = "both return an error"
        elif mode == "robots":
            ok = (ra["isError"] and rb["isError"]
                  and "robots.txt" in ra["text"] and "specifies that autonomous fetching of this page is not allowed" in ra["text"]
                  and "<robots>" in ra["text"] and "robots.txt" in rb["text"])
            why = "both refuse via robots.txt with the robots block"
        else:
            ok = False
            why = "unknown mode"
        results.append({"case": name, "args": args, "mode": mode, "match": ok, "why": why, "blood": ra, "official": rb})
        print(("MATCH    " if ok else "MISMATCH ") + f"{name} ({mode})" + ("" if ok else f"  [{why}]"))
        if not ok:
            print("   blood:    " + json.dumps(ra)[:300])
            print("   official: " + json.dumps(rb)[:300])

    case("example.com markdown", {"url": "https://example.com"}, "exact")
    case("max_length truncation notice", {"url": "https://example.com", "max_length": 60}, "exact")
    case("start_index slice", {"url": "https://example.com", "start_index": 150, "max_length": 21}, "exact")
    case("start_index past end", {"url": "https://example.com", "start_index": 500, "max_length": 60}, "exact")
    case("raw response", {"url": "https://example.com", "raw": True, "max_length": 120}, "exact")
    case("article extraction", {"url": "https://www.iana.org/help/example-domains", "max_length": 1800}, "exact")
    case("article slice", {"url": "https://www.iana.org/help/example-domains", "start_index": 100, "max_length": 120}, "exact")
    case("plain text prefix", {"url": "https://www.iana.org/robots.txt", "max_length": 300}, "exact")
    case("json prefix", {"url": "https://jsonplaceholder.typicode.com/todos/1"}, "exact")
    case("404 is an error", {"url": "https://example.com/nope-404-xyz"}, "error")
    case("private address refused", {"url": "http://127.0.0.1:9/"}, "error")
    case("robots disallowed", {"url": "https://www.google.com/search?q=test"}, "robots")

    for p in (pa, pb):
        p.stdin.close()
        p.wait(timeout=10)

    # --ignore-robots-txt skips the robots.txt check
    pi, ci = start([fetch_binary(a.binary), "--ignore-robots-txt"])
    ri = fetch(ci, {"url": "https://www.google.com/search?q=test", "max_length": 80})
    pi.stdin.close()
    pi.wait(timeout=10)
    ok = not ri["isError"] and ri["text"].startswith("Contents of https://www.google.com/search?q=test:")
    results.append({"case": "--ignore-robots-txt allows a disallowed URL", "args": {"url": "https://www.google.com/search?q=test", "max_length": 80},
                    "mode": "flag", "match": ok, "why": "flag disables the robots.txt check", "blood": ri, "official": None})
    print(("MATCH    " if ok else "MISMATCH ") + "--ignore-robots-txt allows a disallowed URL (flag)")
    if not ok:
        print("   blood:    " + json.dumps(ri)[:300])

    passed = sum(1 for r in results if r["match"])
    print(f"\n{passed}/{len(results)} fetch parity cases matched")
    os.makedirs(os.path.dirname(a.write_results), exist_ok=True)
    with open(a.write_results, "w") as f:
        json.dump(results, f, indent=2)
    if passed != len(results):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
