#!/usr/bin/env python3
"""Differential parity: bloodmcp memory vs official @modelcontextprotocol/server-memory."""
import argparse, json, os, shutil, subprocess, tempfile

def start(cmd, env=None):
    p = subprocess.Popen(cmd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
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
    return {"isError": bool(res.get("isError", False)), "text": text.strip()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--write-results", default="bench/results/parity_memory.json")
    a = ap.parse_args()
    base = tempfile.mkdtemp(prefix="bm-mem-")
    fa, fb = base + "/blood.jsonl", base + "/official.jsonl"
    pa, ca = start([a.binary, "memory", fa])
    env = dict(os.environ, MEMORY_FILE_PATH=fb)
    pb, cb = start(["npx", "-y", "@modelcontextprotocol/server-memory@2.2.4"], env=env)
    cases = [
        ("create_entities", {"entities": [
            {"name": "Alice", "entityType": "person", "observations": ["likes Rust", "works on Blood"]},
            {"name": "Blood", "entityType": "project", "observations": ["systems language"]},
        ]}),
        ("create_entities", {"entities": [
            {"name": "Alice", "entityType": "person", "observations": ["duplicate ignored"]},
        ]}),
        ("create_relations", {"relations": [
            {"from": "Alice", "to": "Blood", "relationType": "contributes_to"},
        ]}),
        ("create_relations", {"relations": [
            {"from": "Alice", "to": "Blood", "relationType": "contributes_to"},
        ]}),
        ("add_observations", {"observations": [
            {"entityName": "Alice", "contents": ["drinks tea", "likes Rust"]},
        ]}),
        ("read_graph", {}),
        ("search_nodes", {"query": "rust"}),
        ("open_nodes", {"names": ["Alice", "Missing"]}),
        ("delete_observations", {"deletions": [
            {"entityName": "Alice", "observations": ["drinks tea"]},
        ]}),
        ("delete_relations", {"relations": [
            {"from": "Alice", "to": "Blood", "relationType": "contributes_to"},
        ]}),
        ("delete_entities", {"entityNames": ["Blood"]}),
    ]
    results = []
    i = 2
    for name, args in cases:
        ra = case(ca, i, name, args)
        rb = case(cb, i, name, args)
        i += 1
        match = ra == rb
        results.append({"tool": name, "args": args, "match": match, "blood": ra, "official": rb})
        print(("MATCH    " if match else "MISMATCH ") + name + " " + json.dumps(args)[:120])
        if not match:
            print("   blood:    " + json.dumps(ra)[:350])
            print("   official: " + json.dumps(rb)[:350])
    for p in (pa, pb):
        p.stdin.close(); p.wait(timeout=10)
    shutil.rmtree(base, ignore_errors=True)
    passed = sum(1 for r in results if r["match"])
    print(f"\n{passed}/{len(results)} cases matched")
    if passed != len(results):
        raise SystemExit(1)
    os.makedirs(os.path.dirname(a.write_results), exist_ok=True)
    with open(a.write_results, "w") as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    main()
