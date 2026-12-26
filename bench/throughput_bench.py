#!/usr/bin/env python3
"""Throughput, p95 latency and concurrent six-server RSS benchmark.

For each of the six servers (bloodmcp vs official counterpart) measures:
  * sequential tool-call throughput and p50/p95 latency (requests sent one at a time)
  * pipelined throughput and p95 latency (N requests written before reading responses)
Also spawns all six bloodmcp servers and all six official servers concurrently and sums
their peak RSS (VmHWM) for one session.

Usage: python3 bench/throughput_bench.py --binary /data/bloodmcp/dist/bloodmcp --rounds 3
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


class Proc:
    def __init__(self, cmd, env=None):
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1, env=env)
        self.i = 1
        self.call("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                 "clientInfo": {"name": "bench", "version": "1"}})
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
        return json.loads(self.p.stdout.readline())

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


def pct(values, q):
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, int(round((q / 100.0) * (len(s) - 1))))
    return s[idx]


def measure(cmd, env, tool, args, n_seq, n_pipe, rounds):
    seq_rates, seq_p50, seq_p95, pipe_rates, pipe_p95 = [], [], [], [], []
    errors = 0
    for _ in range(rounds):
        pr = Proc(cmd, env)
        # sequential
        lat = []
        t0 = time.perf_counter()
        for _ in range(n_seq):
            a = time.perf_counter()
            r = pr.call("tools/call", {"name": tool, "arguments": args})
            lat.append((time.perf_counter() - a) * 1000.0)
            if "error" in r or r.get("result", {}).get("isError"):
                errors += 1
        dt = time.perf_counter() - t0
        seq_rates.append(n_seq / dt)
        seq_p50.append(pct(lat, 50))
        seq_p95.append(pct(lat, 95))
        # pipelined: write all requests, then read all responses
        lat2 = []
        t0 = time.perf_counter()
        ids = []
        for _ in range(n_pipe):
            rid = pr.i
            pr.i += 1
            ids.append(rid)
            pr.send({"jsonrpc": "2.0", "id": rid, "method": "tools/call", "params": {"name": tool, "arguments": args}})
        for _ in range(n_pipe):
            r = json.loads(pr.p.stdout.readline())
            if "error" in r or r.get("result", {}).get("isError"):
                errors += 1
        dt2 = time.perf_counter() - t0
        pipe_rates.append(n_pipe / dt2)
        pipe_p95.append(dt2 * 1000.0 / n_pipe)  # amortized per-call latency
        pr.finish()
    return {
        "seq_calls_per_s": round(statistics.median(seq_rates), 1),
        "seq_p50_ms": round(statistics.median(seq_p50), 3),
        "seq_p95_ms": round(statistics.median(seq_p95), 3),
        "pipelined_calls_per_s": round(statistics.median(pipe_rates), 1),
        "pipelined_amortized_ms": round(statistics.median(pipe_p95), 3),
        "errors": errors,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--fetch-binary", default=None)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--write-results", default="bench/results/benchmark_throughput.json")
    a = ap.parse_args()
    binary = os.path.abspath(a.binary)
    fetch_binary = a.fetch_binary or os.path.join(os.path.dirname(binary), "bloodmcp-fetch")
    base = tempfile.mkdtemp(prefix="bm-tput-")
    fs_root = os.path.join(base, "fs")
    os.makedirs(fs_root)
    with open(os.path.join(fs_root, "a.txt"), "w") as f:
        f.write("hello\n")
    git_repo = os.path.join(base, "repo")
    init_repo(git_repo)

    servers = [
        ("filesystem", lambda: [binary, "filesystem", "--allow", fs_root], lambda: ["npx", "-y", NODE, fs_root], None,
         "list_directory", {"path": fs_root}, 200, 100),
        ("memory", lambda: [binary, "memory", os.path.join(base, "mem-b.jsonl")], lambda: ["npx", "-y", MEM_NODE],
         lambda: dict(os.environ, MEMORY_FILE_PATH=os.path.join(base, "mem-o.jsonl")),
         "read_graph", {}, 200, 100),
        ("sequential-thinking", lambda: [binary, "sequential-thinking"], lambda: ["npx", "-y", THINK_NODE], None,
         "sequentialthinking", {"thought": "t", "nextThoughtNeeded": False, "thoughtNumber": 1, "totalThoughts": 1}, 200, 100),
        ("time", lambda: [binary, "time"], lambda: ["uvx", "mcp-server-time"], None,
         "get_current_time", {"timezone": "UTC"}, 200, 100),
        ("git", lambda: [binary, "git"], lambda: ["uvx", "mcp-server-git", "--repository", git_repo], None,
         "git_status", {"repo_path": git_repo}, 100, 50),
        ("fetch", lambda: [fetch_binary], lambda: ["uvx", "mcp-server-fetch"], None,
         "fetch", {"url": "https://example.com"}, 10, 10),
    ]
    results = []
    try:
        for name, bcmd, ocmd, oenv, tool, args, n_seq, n_pipe in servers:
            print(f"== {name} ==", flush=True)
            b = measure(bcmd(), None, tool, args, n_seq, n_pipe, a.rounds)
            o = measure(ocmd(), oenv() if oenv else None, tool, args, n_seq, n_pipe, a.rounds)
            entry = {"server": name, "tool": tool, "n_seq": n_seq, "n_pipe": n_pipe, "bloodmcp": b, "official": o}
            results.append(entry)
            print(json.dumps(entry), flush=True)

        # concurrent six-server stack: one session, all six processes alive at once
        def stack_cmds(which):
            if which == "bloodmcp":
                return [
                    [binary, "filesystem", "--allow", fs_root],
                    [binary, "memory", os.path.join(base, "mem-stack-b.jsonl")],
                    [binary, "sequential-thinking"],
                    [binary, "time"],
                    [binary, "git"],
                    [fetch_binary],
                ]
            return [
                ["npx", "-y", NODE, fs_root],
                ["npx", "-y", MEM_NODE],
                ["npx", "-y", THINK_NODE],
                ["uvx", "mcp-server-time"],
                ["uvx", "mcp-server-git", "--repository", git_repo],
                ["uvx", "mcp-server-fetch"],
            ]

        def stack_rss(which):
            env = dict(os.environ)
            if which == "official":
                env["MEMORY_FILE_PATH"] = os.path.join(base, "mem-stack-o.jsonl")
            procs = [Proc(c, env) for c in stack_cmds(which)]
            for p in procs:
                p.call("tools/list", {})
            total = sum(rss_hwm_kb(p.p.pid) for p in procs)
            for p in procs:
                p.finish()
            return total / 1024.0

        stack = {"bloodmcp_mib": [], "official_mib": []}
        for _ in range(a.rounds):
            stack["bloodmcp_mib"].append(stack_rss("bloodmcp"))
            stack["official_mib"].append(stack_rss("official"))
        concurrent = {
            "note": "all six servers of one stack spawned concurrently, initialized + tools/list, sum of peak RSS (VmHWM), median of rounds",
            "bloodmcp_mib": round(statistics.median(stack["bloodmcp_mib"]), 1),
            "official_mib": round(statistics.median(stack["official_mib"]), 1),
        }
        print("== concurrent six-server stack ==")
        print(json.dumps(concurrent, indent=2))
    finally:
        shutil.rmtree(base, ignore_errors=True)

    out = {
        "date": time.strftime("%Y-%m-%d"),
        "machine": "InstaBox free sandbox: 4 vCPU, 8 GiB RAM, x86-64, Debian 13",
        "toolchain": "blood 0.0.23, Clang 19, Node 24.24.0, uvx 0.12.23",
        "rounds": a.rounds,
        "servers": results,
        "concurrent_six": concurrent,
    }
    os.makedirs(os.path.dirname(a.write_results), exist_ok=True)
    with open(a.write_results, "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
