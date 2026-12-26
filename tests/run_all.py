#!/usr/bin/env python3
"""Runs every parity suite and optionally the benchmark against a built binary.

Usage: python3 tests/run_all.py --binary /data/bloodmcp/dist/bloodmcp [--bench]
Exit code is non-zero if any suite has a mismatch.
"""
import argparse, os, subprocess, sys

SUITES = [
    ("filesystem", "tests/parity.py"),
    ("memory", "tests/parity_memory.py"),
    ("sequential-thinking", "tests/parity_thinking.py"),
    ("time", "tests/parity_time.py"),
    ("git", "tests/parity_git.py"),
    ("fetch", "tests/parity_fetch.py"),
    ("supervise", "tests/supervise_demo.py"),
    ("migrate", "tests/migrate_demo.py"),
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--bench", action="store_true")
    a = ap.parse_args()
    env = dict(os.environ)
    env["PATH"] = os.path.expanduser("~/.local/node/bin") + os.pathsep + env.get("PATH", "")
    failed = []
    for name, script in SUITES:
        print(f"\n===== {name} =====")
        r = subprocess.run([sys.executable, script, "--binary", a.binary], env=env)
        if r.returncode != 0:
            failed.append(name)
    if a.bench:
        print("\n===== benchmark =====")
        subprocess.run([sys.executable, "bench/mcp_bench.py", "--binary", a.binary, "--compare", "--rounds", "10"], env=env)
    if failed:
        print("\nFAILED suites: " + ", ".join(failed))
        sys.exit(1)
    print("\nAll parity suites passed.")

if __name__ == "__main__":
    main()
