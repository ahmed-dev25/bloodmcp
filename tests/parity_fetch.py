#!/usr/bin/env python3
"""Behavioural parity: bloodmcp-fetch (beta) vs official mcp-server-fetch (uvx).

The two servers intentionally differ in HTML extraction (official uses readability.js +
markdownify; ours is a small HTML-to-text converter), so this suite compares observable
behaviour: success/error classification, key content presence, max_length / start_index
handling, raw mode, and SSRF refusal of private addresses.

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

    def case(name, args, check):
        ra = fetch(ca, args)
        rb = fetch(cb, args)
        ok, why = check(ra, rb)
        results.append({"case": name, "args": args, "match": ok, "why": why, "blood": ra, "official": rb})
        print(("MATCH    " if ok else "MISMATCH ") + f"{name} {json.dumps(args)}" + ("" if ok else f"  [{why}]"))
        if not ok:
            print("   blood:    " + json.dumps(ra)[:240])
            print("   official: " + json.dumps(rb)[:240])

    case("fetch example.com", {"url": "https://example.com"},
         lambda a, b: (not a["isError"] and not b["isError"] and "Example Domain" in a["text"] and "Example Domain" in b["text"],
                       "both succeed and contain the page title"))
    case("max_length truncates", {"url": "https://example.com", "max_length": 50},
         lambda a, b: (not a["isError"] and not b["isError"] and len(a["text"]) <= 50 and "Example Domain" in b["text"] and "truncated" in b["text"],
                       "blood output <= 50 chars; official reports truncation"))
    case("start_index slices", {"url": "https://example.com", "start_index": 10, "max_length": 30},
         lambda a, b: (not a["isError"] and not b["isError"] and len(a["text"]) <= 30 and a["text"] != "" and "Example Domain" not in a["text"],
                       "blood slices from offset 10 and stays <= 30 chars"))
    case("raw returns HTML", {"url": "https://example.com", "raw": True, "max_length": 200},
         lambda a, b: (not a["isError"] and not b["isError"] and "<html" in a["text"].lower() and "<html" in b["text"].lower(),
                       "both return raw HTML"))
    case("non-http scheme refused", {"url": "ftp://example.com"},
         lambda a, b: (a["isError"] and b["isError"], "both reject non-http(s) URLs"))
    case("404 is an error", {"url": "https://example.com/nope-404-xyz"},
         lambda a, b: (a["isError"] and b["isError"], "both report HTTP errors as tool errors"))
    case("private address refused", {"url": "http://127.0.0.1:9/"},
         lambda a, b: (a["isError"] and b["isError"], "both refuse private/loopback addresses"))

    for p in (pa, pb):
        p.stdin.close()
        p.wait(timeout=10)
    passed = sum(1 for r in results if r["match"])
    print(f"\n{passed}/{len(results)} fetch behaviour cases matched")
    os.makedirs(os.path.dirname(a.write_results), exist_ok=True)
    with open(a.write_results, "w") as f:
        json.dump(results, f, indent=2)
    if passed != len(results):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
