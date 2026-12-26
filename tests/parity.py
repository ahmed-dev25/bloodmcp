#!/usr/bin/env python3
"""Differential parity harness: bloodmcp vs the official Node filesystem server.

Each server gets its own identical copy of the fixture root, so mutations do not
interfere. Outputs are normalised for the root path and volatile timestamps.
Usage: python3 tests/parity.py --binary /data/bloodmcp/dist/bloodmcp
"""
import argparse, base64, json, os, shutil, subprocess, tempfile

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)

def seed(root):
    os.makedirs(f"{root}/sub", exist_ok=True)
    open(f"{root}/seed.txt", "w").write("one\ntwo\nthree\n")
    open(f"{root}/seed.png", "wb").write(PNG_1X1)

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

def norm(text, root):
    text = text.replace(root, "<ROOT>")
    lines = []
    for l in text.strip().splitlines():
        if any(l.startswith(k) for k in ("last_modified:", "created:", "modified:", "accessed:")):
            continue
        lines.append(l)
    return "\n".join(lines).strip()

VOLATILE = ("last_modified:", "created:", "modified:", "accessed:")

def stable_content(content):
    # Timestamps differ between two servers writing the same files at different moments.
    out = []
    for c in content:
        c = dict(c)
        if c.get("type") == "text":
            c["text"] = "\n".join(l for l in c.get("text", "").splitlines() if not l.startswith(VOLATILE))
        out.append(c)
    return out

def case(call, i, name, args, root):
    r = call(i, "tools/call", {"name": name, "arguments": args})
    res = r.get("result", {})
    content = res.get("content", [])
    text = "\n".join(c.get("text", "") for c in content if c.get("type") == "text")
    return {
        "isError": bool(res.get("isError", False)),
        "text": norm(text, root),
        "content": json.loads(json.dumps(stable_content(content)).replace(root, "<ROOT>")),
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--write-results", default="bench/results/parity.json")
    a = ap.parse_args()
    base = os.path.realpath(tempfile.mkdtemp(prefix="bm-parity-"))
    ra, rb = base + "/blood", base + "/official"
    os.makedirs(ra); os.makedirs(rb)
    seed(ra); seed(rb)
    pa, ca = start([a.binary, "filesystem", "--allow", ra])
    pb, cb = start(["npx", "-y", "@modelcontextprotocol/server-filesystem@2.6.0", rb])
    cases = [
        ("list_allowed_directories", {}),
        ("write_file", {"path": "ROOT/a.txt", "content": "hello\nblood\n"}),
        ("read_text_file", {"path": "ROOT/a.txt"}),
        ("read_text_file", {"path": "ROOT/seed.txt", "head": 2}),
        ("read_text_file", {"path": "ROOT/seed.txt", "tail": 1}),
        ("read_media_file", {"path": "ROOT/seed.png"}),
        ("append_file", {"path": "ROOT/a.txt", "content": "!"}),
        ("edit_file", {"path": "ROOT/a.txt", "edits": [{"oldText": "blood", "newText": "rust"}]}),
        ("create_directory", {"path": "ROOT/newdir"}),
        ("list_directory", {"path": "ROOT"}),
        ("list_directory_with_sizes", {"path": "ROOT"}),
        ("directory_tree", {"path": "ROOT/sub"}),
        ("search_files", {"path": "ROOT", "pattern": "*.txt"}),
        ("get_file_info", {"path": "ROOT/a.txt"}),
        ("move_file", {"source": "ROOT/a.txt", "destination": "ROOT/b.txt"}),
        ("copy_file", {"source": "ROOT/b.txt", "destination": "ROOT/c.txt"}),
        ("delete_file", {"path": "ROOT/c.txt"}),
        ("delete_directory", {"path": "ROOT/newdir"}),
        ("read_text_file", {"path": "/etc/passwd"}),
    ]
    results = []
    i = 2
    for name, args in cases:
        args_a = json.loads(json.dumps(args).replace("ROOT", ra))
        args_b = json.loads(json.dumps(args).replace("ROOT", rb))
        res_a = case(ca, i, name, args_a, ra)
        res_b = case(cb, i, name, args_b, rb)
        i += 1
        match = res_a == res_b
        results.append({"tool": name, "args": args, "match": match,
                        "blood": res_a, "official": res_b})
        print(("MATCH    " if match else "MISMATCH ") + f"{name} {json.dumps(args)}")
        if not match:
            print("   blood:    " + json.dumps(res_a)[:280])
            print("   official: " + json.dumps(res_b)[:280])
    for p in (pa, pb):
        p.stdin.close(); p.wait(timeout=10)
    shutil.rmtree(base, ignore_errors=True)
    passed = sum(1 for r in results if r["match"])
    print(f"\n{passed}/{len(results)} cases matched")
    os.makedirs(os.path.dirname(a.write_results), exist_ok=True)
    with open(a.write_results, "w") as f:
        json.dump(results, f, indent=2)
    if passed != len(results):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
