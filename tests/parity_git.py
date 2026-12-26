#!/usr/bin/env python3
"""Differential parity: bloodmcp git vs official mcp-server-git (read-only cases)."""
import argparse, json, os, shutil, subprocess, tempfile

def init_repo(d):
    os.makedirs(d, exist_ok=True)
    for cmd in (["git","init","-q"], ["git","config","user.email","t@t"], ["git","config","user.name","t"]):
        subprocess.run(cmd, cwd=d, check=True)
    open(f"{d}/a.txt","w").write("hello\nblood\n")
    subprocess.run(["git","add","a.txt"], cwd=d, check=True)
    subprocess.run(["git","commit","-qm","init"], cwd=d, check=True)
    open(f"{d}/a.txt","w").write("hello\nrust\n")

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
    return {"isError": bool(res.get("isError", False)), "text": text.strip()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--write-results", default="bench/results/parity_git.json")
    a = ap.parse_args()
    base = tempfile.mkdtemp(prefix="bm-git-")
    init_repo(base)
    pa, ca = start([a.binary, "git"])
    pb, cb = start(["uvx", "mcp-server-git", "--repository", base])
    cases = [
        ("git_status", {"repo_path": base}),
        ("git_diff_unstaged", {"repo_path": base}),
        ("git_diff_staged", {"repo_path": base}),
        ("git_diff_summary", {"repo_path": base, "scope": "unstaged"}),
        ("git_log", {"repo_path": base, "max_count": 1}),
        ("git_branch", {"repo_path": base, "branch_type": "local"}),
        ("git_show", {"repo_path": base, "revision": "HEAD"}),
        ("git_remote", {"repo_path": base}),
    ]
    results = []
    i = 2
    for name, args in cases:
        ra = case(ca, i, name, args)
        rb = case(cb, i, name, args)
        i += 1
        ok = ra == rb
        results.append({"tool": name, "args": args, "match": ok, "blood": ra, "official": rb})
        print(("MATCH    " if ok else "MISMATCH ") + name)
        if not ok:
            print("   blood:    " + json.dumps(ra)[:350])
            print("   official: " + json.dumps(rb)[:350])
    for p in (pa, pb):
        p.stdin.close(); p.wait(timeout=10)

    # Mutation cases on separate identical repos; normalize commit SHAs.
    import re
    ma, mb = base + "/mut_a", base + "/mut_b"
    init_repo(ma); init_repo(mb)
    pa, ca = start([a.binary, "git"])
    pb, cb = start(["uvx", "mcp-server-git", "--repository", mb])
    mut_cases = [
        ("git_add", {"repo_path": ma, "files": ["a.txt"]}, {"repo_path": mb, "files": ["a.txt"]}),
        ("git_diff_staged", {"repo_path": ma}, {"repo_path": mb}),
        ("git_commit", {"repo_path": ma, "message": "second"}, {"repo_path": mb, "message": "second"}),
        ("git_create_branch", {"repo_path": ma, "branch_name": "feature"}, {"repo_path": mb, "branch_name": "feature"}),
        ("git_checkout", {"repo_path": ma, "branch_name": "feature"}, {"repo_path": mb, "branch_name": "feature"}),
        ("git_status", {"repo_path": ma}, {"repo_path": mb}),
    ]
    i = 20
    for name, args_a, args_b in mut_cases:
        ra, rb = case(ca, i, name, args_a), case(cb, i, name, args_b)
        i += 1
        ra["text"] = re.sub(r"\b[0-9a-f]{40}\b", "<SHA>", ra["text"])
        rb["text"] = re.sub(r"\b[0-9a-f]{40}\b", "<SHA>", rb["text"])
        ok = ra == rb
        results.append({"tool": name, "args": args_a, "match": ok, "blood": ra, "official": rb})
        print(("MATCH    " if ok else "MISMATCH ") + name + " (mutation)")
        if not ok:
            print("   blood:    " + json.dumps(ra)[:300])
            print("   official: " + json.dumps(rb)[:300])
    pa.stdin.close(); pa.wait(timeout=10)
    pb.stdin.close(); pb.wait(timeout=10)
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
