#!/usr/bin/env python3
"""Differential parity: bloodmcp time vs official mcp-server-time (uvx)."""
import argparse, json, os, subprocess

def start(cmd):
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, bufsize=1)
    def call(i, method, params):
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params}) + "\n")
        p.stdin.flush()
        return json.loads(p.stdout.readline())
    call(1, "initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                           "clientInfo": {"name": "parity", "version": "1"}})
    return p, call

def case(call, i, name, args):
    r = call(i, "tools/call", {"name": name, "arguments": args})
    res = r.get("result", {})
    text = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
    try:
        return {"isError": bool(res.get("isError", False)), "data": json.loads(text)}
    except Exception:
        if text.startswith("Error executing tool "):
            text = text.split(": ", 1)[1] if ": " in text else text
        return {"isError": bool(res.get("isError", False)), "data": text.strip()}

def compare(a, b, tol_sec=5):
    # Live-clock tools: compare structure, allow small seconds difference.
    if isinstance(a.get("data"), dict) and isinstance(b.get("data"), dict):
        da, db = dict(a["data"]), dict(b["data"])
        if "datetime" in da and "datetime" in db:
            ta, tb = da["datetime"], db["datetime"]
            if ta[:16] != tb[:16] and ta[:19] != tb[:19]:
                # allow seconds drift <= tol_sec when only time-of-day differs
                try:
                    from datetime import datetime
                    d1 = datetime.fromisoformat(ta); d2 = datetime.fromisoformat(tb)
                    if abs((d1 - d2).total_seconds()) > tol_sec:
                        return False
                except Exception:
                    return False
            da["datetime"] = db["datetime"] = "<TIME>"
        return a["isError"] == b["isError"] and da == db
    return a == b

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--write-results", default="bench/results/parity_time.json")
    a = ap.parse_args()
    pa, ca = start([a.binary, "time"])
    pb, cb = start(["uvx", "mcp-server-time"])
    cases = [
        ("get_current_time", {"timezone": "Asia/Tokyo"}),
        ("get_current_time", {"timezone": "America/New_York"}),
        ("get_current_time", {"timezone": "UTC"}),
        ("convert_time", {"source_timezone": "America/New_York", "time": "16:30", "target_timezone": "Asia/Tokyo", "date": "2026-12-26"}),
        ("convert_time", {"source_timezone": "UTC", "time": "09:00", "target_timezone": "Asia/Kathmandu", "date": "2026-06-15"}),
        ("convert_time", {"source_timezone": "Europe/London", "time": "12:00", "target_timezone": "America/Los_Angeles", "date": "2026-07-15"}),
        ("convert_time", {"source_timezone": "America/New_York", "time": "01:30", "target_timezone": "UTC", "date": "2026-11-01"}),
        ("convert_time", {"source_timezone": "America/New_York", "time": "02:30", "target_timezone": "UTC", "date": "2026-03-08"}),
        ("get_time_ago", {"timezone": "UTC", "days_ago": 1, "hours_ago": 2}),
    ]
    results = []
    i = 2
    for name, args in cases:
        ra = case(ca, i, name, args)
        rb = case(cb, i, name, args)
        i += 1
        ok = compare(ra, rb)
        results.append({"tool": name, "args": args, "match": ok, "blood": ra, "official": rb})
        print(("MATCH    " if ok else "MISMATCH ") + name + " " + json.dumps(args))
        if not ok:
            print("   blood:    " + json.dumps(ra)[:350])
            print("   official: " + json.dumps(rb)[:350])
    for p in (pa, pb):
        p.stdin.close(); p.wait(timeout=10)
    passed = sum(1 for r in results if r["match"])
    print(f"\n{passed}/{len(results)} cases matched")
    if passed != len(results):
        raise SystemExit(1)
    os.makedirs(os.path.dirname(a.write_results), exist_ok=True)
    with open(a.write_results, "w") as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    main()
