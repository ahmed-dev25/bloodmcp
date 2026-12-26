#!/usr/bin/env python3
"""Runs the official MCP conformance kit's server scenarios against the fixture binary.

The kit only speaks Streamable HTTP, so tests/conformance_bridge.py exposes the stdio
fixture server on a local port. Every non-transport scenario is run individually; the two
SSE transport scenarios (server-sse-polling, server-sse-multiple-streams) exercise the HTTP
bridge itself, not the stdio server, and are reported separately.

Usage: python3 tests/run_conformance.py --binary /data/bloodmcp/dist/bloodmcp-fixture
"""
import argparse, json, os, re, socket, subprocess, sys, time

KIT = "@modelcontextprotocol/conformance@0.1.16"

SCENARIOS = [
    "server-initialize", "logging-set-level", "ping", "completion-complete", "tools-list",
    "tools-call-simple-text", "tools-call-image", "tools-call-audio",
    "tools-call-embedded-resource", "tools-call-mixed-content", "tools-call-with-logging",
    "tools-call-error", "tools-call-with-progress", "tools-call-sampling",
    "tools-call-elicitation", "json-schema-2020-12", "elicitation-sep1034-defaults",
    "elicitation-sep1330-enums", "resources-list", "resources-read-text",
    "resources-read-binary", "resources-templates-read", "resources-subscribe",
    "resources-unsubscribe", "prompts-list", "prompts-get-simple", "prompts-get-with-args",
    "prompts-get-embedded-resource", "prompts-get-with-image", "dns-rebinding-protection",
]
TRANSPORT_ONLY = ["server-sse-polling", "server-sse-multiple-streams"]

ANSI = re.compile(r"\x1b\[[0-9;]*m")
RESULT = re.compile(r"Passed: (\d+)/(\d+), (\d+) failed, (\d+) warnings")


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp-fixture")
    ap.add_argument("--write-results", default="bench/results/conformance.json")
    a = ap.parse_args()
    env = dict(os.environ)
    env["PATH"] = os.path.expanduser("~/.local/node/bin") + os.pathsep + env.get("PATH", "")
    port = free_port()
    url = f"http://127.0.0.1:{port}/mcp"
    bridge = subprocess.Popen([sys.executable, "tests/conformance_bridge.py", "--binary", a.binary, "--port", str(port)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    results = []
    failed = []
    try:
        for sc in SCENARIOS:
            r = subprocess.run(["npx", "-y", KIT, "server", "--url", url, "--scenario", sc],
                               capture_output=True, text=True, env=env, timeout=180)
            out = ANSI.sub("", r.stdout + r.stderr)
            m = RESULT.search(out)
            passed = int(m.group(1)) if m else 0
            total = int(m.group(2)) if m else 0
            nfail = int(m.group(3)) if m else 1
            warns = int(m.group(4)) if m else 0
            ok = r.returncode == 0 and nfail == 0 and passed > 0
            results.append({"scenario": sc, "passed": passed, "total": total, "failed": nfail,
                            "warnings": warns, "ok": ok})
            print(("PASS  " if ok else "FAIL  ") + f"{sc} ({passed}/{total} checks, {nfail} failed, {warns} warnings)")
            if not ok:
                failed.append(sc)
                print("\n".join("      " + l for l in out.strip().splitlines()[-12:]))
        transport = []
        for sc in TRANSPORT_ONLY:
            r = subprocess.run(["npx", "-y", KIT, "server", "--url", url, "--scenario", sc],
                               capture_output=True, text=True, env=env, timeout=180)
            out = ANSI.sub("", r.stdout + r.stderr)
            m = RESULT.search(out)
            transport.append({"scenario": sc, "failed": int(m.group(3)) if m else None,
                              "warnings": int(m.group(4)) if m else None,
                              "note": "transport-level (HTTP bridge), not a stdio server scenario"})
            print(f"TRANSPORT {sc}: {m.group(0) if m else 'no result'} (tests the HTTP bridge, not the stdio server)")
    finally:
        bridge.terminate()
        try:
            bridge.wait(timeout=5)
        except Exception:
            bridge.kill()
    os.makedirs(os.path.dirname(a.write_results), exist_ok=True)
    with open(a.write_results, "w") as f:
        json.dump({"kit": KIT, "binary": a.binary, "scenarios": results,
                   "transport_only": transport}, f, indent=2)
    print(f"\n{len(results) - len(failed)}/{len(results)} scenarios passed")
    if failed:
        print("FAILED: " + ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
