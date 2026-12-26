#!/usr/bin/env python3
"""Cold start and peak RSS benchmark for MCP filesystem servers.

Usage: python3 bench/mcp_bench.py --binary /path/to/bloodmcp [--compare] [--rounds 10]
Compares bloodmcp against the official @modelcontextprotocol/server-filesystem,
and optionally rust-mcp-filesystem when it is on PATH.
"""
import argparse, json, os, shutil, statistics, subprocess, tempfile, time

def rss_hwm_kb(pid):
    try:
        with open(f"/proc/{pid}/status") as f:
            for line in f:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1])
    except OSError:
        pass
    return 0

def launch(cmd, root):
    t0 = time.perf_counter()
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, bufsize=1)
    def call(i, method, params):
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params}) + "\n")
        p.stdin.flush()
        return json.loads(p.stdout.readline())
    init = call(1, "initialize", {
        "protocolVersion": "2025-11-25", "capabilities": {},
        "clientInfo": {"name": "bench", "version": "1"}})
    ms = (time.perf_counter() - t0) * 1000
    return p, call, ms, init

def workload(call, root, start_id=2):
    i = start_id
    def tool(name, args):
        nonlocal i
        r = call(i, "tools/call", {"name": name, "arguments": args})
        i += 1
        return r.get("result", {})
    tool("write_file", {"path": f"{root}/bench.txt", "content": "hello\nblood\n" + "line\n" * 20})
    tool("read_text_file", {"path": f"{root}/bench.txt"})
    tool("list_directory", {"path": root})
    tool("get_file_info", {"path": f"{root}/bench.txt"})
    tool("edit_file", {"path": f"{root}/bench.txt", "edits": [{"oldText": "hello", "newText": "hi"}]})
    tool("delete_file", {"path": f"{root}/bench.txt"})
    return i

def measure(label, cmd, root, rounds):
    starts, rss = [], []
    tool_count = 0
    for r in range(rounds):
        p, call, ms, init = launch(cmd, root)
        starts.append(ms)
        tool_count = workload(call, root)
        rss.append(rss_hwm_kb(p.pid))
        p.stdin.close()
        p.wait(timeout=10)
    return {
        "label": label, "cold_start_ms": round(statistics.median(starts), 1),
        "cold_start_min_ms": round(min(starts), 1),
        "peak_rss_mib": round(statistics.median(rss) / 1024, 1),
        "protocol_version": init.get("result", {}).get("protocolVersion"),
        "tools_called": tool_count - 2,
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--compare", action="store_true")
    a = ap.parse_args()
    root = tempfile.mkdtemp(prefix="bm-bench-")
    results = []
    try:
        results.append(measure("bloodmcp", [a.binary, "filesystem", "--allow", root, "--allow-unconfirmed-delete"], root, a.rounds))
        if a.compare:
            results.append(measure("official-node", ["npx", "-y", "@modelcontextprotocol/server-filesystem", root, "--allow-unconfirmed-delete"], root, a.rounds))
            if shutil.which("rust-mcp-filesystem"):
                results.append(measure("rust-mcp-filesystem", ["rust-mcp-filesystem", root], root, a.rounds))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print(json.dumps({"results": results, "rounds": a.rounds}, indent=2))

if __name__ == "__main__":
    main()
