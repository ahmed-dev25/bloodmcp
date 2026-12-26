#!/usr/bin/env python3
"""Cold start and peak RSS benchmark for all six MCP servers.

Compares each bloodmcp server against its official counterpart on the same machine:
  filesystem          bloodmcp filesystem          vs @modelcontextprotocol/server-filesystem (Node) and rust-mcp-filesystem
  memory              bloodmcp memory              vs @modelcontextprotocol/server-memory (Node)
  sequential-thinking bloodmcp sequential-thinking vs @modelcontextprotocol/server-sequential-thinking (Node)
  time                bloodmcp time                vs mcp-server-time (Python/uvx)
  git                 bloodmcp git                 vs mcp-server-git (Python/uvx)
  fetch               bloodmcp-fetch (beta)        vs mcp-server-fetch (Python/uvx)

Usage:
  python3 bench/all_servers_bench.py --binary /data/bloodmcp/dist/bloodmcp --rounds 10
"""
import argparse, json, os, shutil, statistics, subprocess, tempfile, time

NODE = "@modelcontextprotocol/server-filesystem@2.6.0"
MEM_NODE = "@modelcontextprotocol/server-memory@2.2.4"
THINK_NODE = "@modelcontextprotocol/server-sequential-thinking@2.2.2"


def rss_hwm_kb(pid):
    try:
        with open(f"/proc/{pid}/status") as f:
            for line in f:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1])
    except OSError:
        pass
    return 0


def init_repo(d):
    os.makedirs(d, exist_ok=True)
    for cmd in (["git", "init", "-q"], ["git", "config", "user.email", "t@t"], ["git", "config", "user.name", "t"]):
        subprocess.run(cmd, cwd=d, check=True)
    with open(f"{d}/a.txt", "w") as f:
        f.write("hello\nblood\n")
    subprocess.run(["git", "add", "a.txt"], cwd=d, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=d, check=True)
    with open(f"{d}/a.txt", "w") as f:
        f.write("hello\nrust\n")


class Proc:
    def __init__(self, cmd, env=None):
        t0 = time.perf_counter()
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1, env=env)
        self.i = 1
        self.errors = 0
        self.init = self.call("initialize", {
            "protocolVersion": "2025-11-25", "capabilities": {},
            "clientInfo": {"name": "bench", "version": "1"}})
        self.start_ms = (time.perf_counter() - t0) * 1000
        self.notify("notifications/initialized")

    def send(self, obj):
        self.p.stdin.write(json.dumps(obj) + "\n")
        self.p.stdin.flush()

    def notify(self, method, params=None):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)

    def call(self, method, params):
        rid = self.i
        self.i += 1
        self.send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("server closed stdout")
        return json.loads(line)

    def tool(self, name, args):
        r = self.call("tools/call", {"name": name, "arguments": args})
        res = r.get("result", {})
        if "error" in r or res.get("isError"):
            self.errors += 1
        return r

    def finish(self):
        rss = rss_hwm_kb(self.p.pid)
        try:
            self.p.stdin.close()
        except Exception:
            pass
        try:
            self.p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.p.kill()
        return rss


def measure(cmd, env, workload, rounds):
    starts, rss, errors = [], [], 0
    for _ in range(rounds):
        pr = Proc(cmd, env)
        starts.append(pr.start_ms)
        workload(pr)
        errors += pr.errors
        rss.append(pr.finish())
    return {
        "cold_start_ms": round(statistics.median(starts), 1),
        "cold_start_min_ms": round(min(starts), 1),
        "peak_rss_mib": round(statistics.median(rss) / 1024, 1),
        "errors": errors,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--fetch-binary", default=None)
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--write-results", default="bench/results/benchmark_all.json")
    ap.add_argument("--servers", default="", help="comma-separated subset (default: all six)")
    a = ap.parse_args()
    binary = os.path.abspath(a.binary)
    fetch_binary = a.fetch_binary or os.path.join(os.path.dirname(binary), "bloodmcp-fetch")
    base = tempfile.mkdtemp(prefix="bm-all-")
    fs_root = os.path.join(base, "fs")
    os.makedirs(fs_root)
    git_repo = os.path.join(base, "repo")
    init_repo(git_repo)
    only = [s.strip() for s in a.servers.split(",") if s.strip()]

    def fs_workload(pr):
        pr.tool("write_file", {"path": f"{fs_root}/bench.txt", "content": "hello\nblood\n" + "line\n" * 20})
        pr.tool("read_text_file", {"path": f"{fs_root}/bench.txt"})
        pr.tool("list_directory", {"path": fs_root})
        pr.tool("get_file_info", {"path": f"{fs_root}/bench.txt"})
        pr.tool("edit_file", {"path": f"{fs_root}/bench.txt", "edits": [{"oldText": "hello", "newText": "hi"}]})

    def mem_workload(pr):
        pr.tool("create_entities", {"entities": [
            {"name": "Alice", "entityType": "person", "observations": ["likes Rust"]},
            {"name": "Blood", "entityType": "project", "observations": ["systems language"]}]})
        pr.tool("create_relations", {"relations": [{"from": "Alice", "to": "Blood", "relationType": "contributes_to"}]})
        pr.tool("add_observations", {"observations": [{"entityName": "Alice", "contents": ["builds tools"]}]})
        pr.tool("search_nodes", {"query": "rust"})
        pr.tool("open_nodes", {"names": ["Alice"]})
        pr.tool("read_graph", {})

    def think_workload(pr):
        for n in (1, 2, 3):
            pr.tool("sequentialthinking", {"thought": f"step {n}", "nextThoughtNeeded": n < 3,
                                           "thoughtNumber": n, "totalThoughts": 3})

    def time_workload(pr):
        pr.tool("get_current_time", {"timezone": "Asia/Tokyo"})
        pr.tool("convert_time", {"source_timezone": "America/New_York", "time": "16:30",
                                 "target_timezone": "Asia/Tokyo", "date": "2026-12-26"})
        pr.tool("get_time_ago", {"timezone": "UTC", "days_ago": 1, "hours_ago": 2})

    def git_workload(pr):
        pr.tool("git_status", {"repo_path": git_repo})
        pr.tool("git_log", {"repo_path": git_repo, "max_count": 5})
        pr.tool("git_branch", {"repo_path": git_repo, "branch_type": "local"})
        pr.tool("git_diff_unstaged", {"repo_path": git_repo})
        pr.tool("git_show", {"repo_path": git_repo, "revision": "HEAD"})

    def fetch_workload(pr):
        pr.tool("fetch", {"url": "https://example.com"})

    servers = [
        {
            "server": "filesystem",
            "blood_cmd": lambda: [binary, "filesystem", "--allow", fs_root],
            "official_cmd": lambda: ["npx", "-y", NODE, fs_root],
            "official_label": "official-node",
            "official_package": NODE,
            "workload": fs_workload,
            "tools": 5,
        },
        {
            "server": "memory",
            "blood_cmd": lambda: [binary, "memory", os.path.join(base, "mem-blood.jsonl")],
            "official_cmd": lambda: ["npx", "-y", MEM_NODE],
            "official_env": lambda: dict(os.environ, MEMORY_FILE_PATH=os.path.join(base, "mem-official.jsonl")),
            "official_label": "official-node",
            "official_package": MEM_NODE,
            "workload": mem_workload,
            "tools": 6,
        },
        {
            "server": "sequential-thinking",
            "blood_cmd": lambda: [binary, "sequential-thinking"],
            "official_cmd": lambda: ["npx", "-y", THINK_NODE],
            "official_label": "official-node",
            "official_package": THINK_NODE,
            "workload": think_workload,
            "tools": 3,
        },
        {
            "server": "time",
            "blood_cmd": lambda: [binary, "time"],
            "official_cmd": lambda: ["uvx", "mcp-server-time"],
            "official_label": "official-python",
            "official_package": "mcp-server-time (PyPI)",
            "workload": time_workload,
            "tools": 3,
        },
        {
            "server": "git",
            "blood_cmd": lambda: [binary, "git"],
            "official_cmd": lambda: ["uvx", "mcp-server-git", "--repository", git_repo],
            "official_label": "official-python",
            "official_package": "mcp-server-git (PyPI)",
            "workload": git_workload,
            "tools": 5,
        },
        {
            "server": "fetch",
            "blood_cmd": lambda: [fetch_binary],
            "official_cmd": lambda: ["uvx", "mcp-server-fetch"],
            "official_label": "official-python",
            "official_package": "mcp-server-fetch (PyPI)",
            "workload": fetch_workload,
            "tools": 1,
            "beta": True,
        },
    ]

    results = []
    try:
        for s in servers:
            if only and s["server"] not in only:
                continue
            print(f"== {s['server']} ==", flush=True)
            blood = measure(s["blood_cmd"](), None, s["workload"], a.rounds)
            blood["label"] = "bloodmcp" + ("-fetch (beta)" if s.get("beta") else "")
            blood["tools_called"] = s["tools"]
            official = measure(s["official_cmd"](), s.get("official_env", lambda: None)(), s["workload"], a.rounds)
            official["label"] = s["official_label"]
            official["package"] = s["official_package"]
            official["tools_called"] = s["tools"]
            entry = {"server": s["server"], "bloodmcp": blood, "official": official}
            if s["server"] == "filesystem" and shutil.which("rust-mcp-filesystem"):
                rust = measure(["rust-mcp-filesystem", "-w", fs_root], None, s["workload"], a.rounds)
                rust["label"] = "rust-mcp-filesystem"
                rust["package"] = "rust-mcp-filesystem 0.5.1"
                rust["tools_called"] = s["tools"]
                entry["rust"] = rust
            results.append(entry)
            print(json.dumps(entry, indent=2), flush=True)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    def total(key, field):
        return round(sum(r[key][field] for r in results if key in r), 1)

    out = {
        "date": time.strftime("%Y-%m-%d"),
        "machine": "InstaBox free sandbox: 4 vCPU, 8 GiB RAM, x86-64, Debian 13",
        "toolchain": "blood 0.0.23, Clang 19, Node 24.24.0, uvx 0.12.23",
        "rounds": a.rounds,
        "workload": "initialize + notifications/initialized + tools/list + representative tool calls per server (filesystem 5: write/read/list/info/edit - rust-mcp-filesystem has no delete_file tool; memory 6; sequential-thinking 3; time 3; git 5; fetch 1); median of rounds",
        "servers": results,
        "session_table": {
            "note": "sum of median peak RSS across the measured servers, extrapolated to 1/3/5 concurrent sessions (each session runs its own server processes)",
            "bloodmcp_mib": {str(n): round(total("bloodmcp", "peak_rss_mib") * n, 1) for n in (1, 3, 5)},
            "official_mib": {str(n): round(total("official", "peak_rss_mib") * n, 1) for n in (1, 3, 5)},
        },
    }
    os.makedirs(os.path.dirname(a.write_results), exist_ok=True)
    with open(a.write_results, "w") as f:
        json.dump(out, f, indent=2)
    print("\n== session table (sum of median peak RSS) ==")
    print(json.dumps(out["session_table"], indent=2))


if __name__ == "__main__":
    main()
