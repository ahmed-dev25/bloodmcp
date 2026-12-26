#!/usr/bin/env python3
"""Differential parity: bloodmcp sequential-thinking vs official server."""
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

def case(call, i, args):
    r = call(i, "tools/call", {"name": "sequentialthinking", "arguments": args})
    res = r.get("result", {})
    return {"isError": bool(res.get("isError", False)),
            "data": res.get("structuredContent") or res.get("content", [{}])[0].get("text", "")}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    a = ap.parse_args()
    pa, ca = start([a.binary, "sequential-thinking"])
    pb, cb = start(["npx", "-y", "@modelcontextprotocol/server-sequential-thinking@2.2.2"])
    cases = [
        {"thought":"first","nextThoughtNeeded":True,"thoughtNumber":1,"totalThoughts":3},
        {"thought":"revise","nextThoughtNeeded":True,"thoughtNumber":2,"totalThoughts":3,"isRevision":True,"revisesThought":1},
        {"thought":"branch","nextThoughtNeeded":False,"thoughtNumber":3,"totalThoughts":3,"branchFromThought":1,"branchId":"b1"},
    ]
    passed = 0
    results = []
    for i, args in enumerate(cases, start=2):
        ra, rb = case(ca, i, args), case(cb, i, args)
        ok = ra == rb
        passed += int(ok)
        results.append({"args": args, "match": ok, "blood": ra, "official": rb})
        print(("MATCH    " if ok else "MISMATCH ") + json.dumps(args)[:100])
        if not ok:
            print("   blood:    " + json.dumps(ra)[:300])
            print("   official: " + json.dumps(rb)[:300])
    for p in (pa, pb):
        p.stdin.close(); p.wait(timeout=10)
    print(f"\n{passed}/{len(cases)} cases matched")
    if passed != len(cases):
        raise SystemExit(1)
    os.makedirs("bench/results", exist_ok=True)
    with open("bench/results/parity_thinking.json", "w") as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    main()
