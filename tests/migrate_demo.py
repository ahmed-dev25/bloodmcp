#!/usr/bin/env python3
"""End-to-end test for `bloodmcp migrate`, `restore` and `doctor`.

Usage: python3 tests/migrate_demo.py --binary /data/bloodmcp/dist/bloodmcp [--fetch-binary /data/bloodmcp/dist/bloodmcp-fetch]
"""
import argparse, json, os, shutil, subprocess, sys, tempfile

FAILS = []

def check(cond, label, detail=""):
    print(("PASS  " if cond else "FAIL  ") + label + (f"  [{detail}]" if detail and not cond else ""))
    if not cond:
        FAILS.append(label)

def run(cmd, env=None):
    return subprocess.run(cmd, capture_output=True, text=True, env=env)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/data/bloodmcp/dist/bloodmcp")
    ap.add_argument("--fetch-binary", default=None)
    a = ap.parse_args()
    binary = os.path.abspath(a.binary)
    fetch_binary = a.fetch_binary or os.path.join(os.path.dirname(binary), "bloodmcp-fetch")
    base = tempfile.mkdtemp(prefix="bm-mig-")
    manifest = os.path.join(base, "manifest.json")

    claude = os.path.join(base, "claude_desktop_config.json")
    claude_raw = json.dumps({
        "theme": "dark",
        "mcpServers": {
            "filesystem": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "/work"]},
            "memory": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-memory"], "env": {"MEMORY_FILE_PATH": "/data/mem.jsonl"}},
            "thinking": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]},
            "custom": {"command": "my-server", "args": ["--flag"]},
        },
    }, indent=2)
    open(claude, "w").write(claude_raw)

    opencode = os.path.join(base, "opencode.json")
    opencode_raw = json.dumps({
        "mcp": {
            "time": {"type": "local", "command": ["uvx", "mcp-server-time"], "enabled": True},
            "git": {"type": "local", "command": ["uvx", "mcp-server-git", "--repository", "/repo"], "enabled": True},
            "fetch": {"type": "local", "command": ["uvx", "mcp-server-fetch"], "enabled": True},
            "remote": {"type": "remote", "url": "https://example.test/mcp"},
        }
    }, indent=2)
    open(opencode, "w").write(opencode_raw)

    vscode = os.path.join(base, "mcp.json")
    vscode_raw = json.dumps({"servers": {"fs": {"type": "stdio", "command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "/w"]}}}, indent=2)
    open(vscode, "w").write(vscode_raw)

    custom = os.path.join(base, "custom.json")
    custom_raw = json.dumps({"mcpServers": {"mine": {"command": "my-server", "args": []}}}, indent=2)
    open(custom, "w").write(custom_raw)

    # dry run first: nothing changes
    r = run([binary, "migrate", "--dry-run", "--manifest", manifest, "--config", claude])
    check(r.returncode == 0 and "would migrate" in r.stdout, "dry run reports planned migration", r.stdout + r.stderr)
    check(open(claude).read() == claude_raw, "dry run leaves the config untouched")
    check(not os.path.exists(manifest), "dry run writes no manifest")

    # real migration
    r = run([binary, "migrate", "--manifest", manifest, "--config", claude, "--config", opencode, "--config", vscode, "--config", custom])
    check(r.returncode == 0, "migrate exits 0", r.stdout + r.stderr)
    check("migrated" in r.stdout and "unchanged" in r.stdout, "migrate reports migrated and unchanged files", r.stdout)
    out = json.loads(open(claude).read())
    s = out["mcpServers"]
    check(out["theme"] == "dark", "unrelated top-level keys preserved")
    check(s["filesystem"]["command"] == "bloodmcp" and s["filesystem"]["args"] == ["filesystem", "/work"], "filesystem entry rewritten", json.dumps(s["filesystem"]))
    check(s["memory"]["command"] == "bloodmcp" and s["memory"]["args"] == ["memory", "/data/mem.jsonl"], "memory entry rewritten with MEMORY_FILE_PATH as positional arg", json.dumps(s["memory"]))
    check(s["thinking"]["args"] == ["sequential-thinking"], "sequential-thinking entry rewritten")
    check(s["custom"]["command"] == "my-server", "non-official entry untouched")
    check(os.path.exists(claude + ".bloodmcp.bak") and open(claude + ".bloodmcp.bak").read() == claude_raw, "backup holds the original config")

    oc = json.loads(open(opencode).read())["mcp"]
    check(oc["time"]["command"] == ["bloodmcp", "time"], "OpenCode time entry rewritten", json.dumps(oc["time"]))
    check(oc["git"]["command"] == ["bloodmcp", "git", "--repository", "/repo"], "OpenCode git entry rewritten", json.dumps(oc["git"]))
    check(oc["fetch"]["command"] == ["bloodmcp-fetch"], "OpenCode fetch entry rewritten", json.dumps(oc["fetch"]))
    check(oc["remote"]["type"] == "remote" and oc["remote"]["url"] == "https://example.test/mcp", "remote entries untouched")

    vs = json.loads(open(vscode).read())["servers"]["fs"]
    check(vs["command"] == "bloodmcp" and vs["args"] == ["filesystem", "/w"], "VS Code servers entry rewritten", json.dumps(vs))
    check(open(custom).read() == custom_raw, "config without official entries is untouched")

    man = json.loads(open(manifest).read())
    check(len(man["entries"]) == 3, "manifest records the three migrated files", json.dumps(man))

    # second migrate is a no-op and keeps the original backup
    r = run([binary, "migrate", "--manifest", manifest, "--config", claude])
    check(r.returncode == 0 and "No official MCP server entries found" in r.stdout, "second migrate finds nothing to change", r.stdout)
    check(open(claude + ".bloodmcp.bak").read() == claude_raw, "original backup is not overwritten")

    # restore
    r = run([binary, "restore", "--manifest", manifest])
    check(r.returncode == 0 and "Restored 3 config file(s)" in r.stdout, "restore brings back all three configs", r.stdout + r.stderr)
    check(open(claude).read() == claude_raw, "claude config restored byte-for-byte")
    check(open(opencode).read() == opencode_raw, "opencode config restored byte-for-byte")
    check(open(vscode).read() == vscode_raw, "vscode config restored byte-for-byte")
    r = run([binary, "restore", "--manifest", manifest])
    check(r.returncode == 0 and "Nothing to restore" in r.stdout, "second restore reports nothing to do", r.stdout)

    # doctor
    r = run([binary, "doctor", "--binary", binary, "--fetch-binary", fetch_binary, "--json"])
    check(r.returncode == 0, "doctor exits 0 for all six servers", r.stdout + r.stderr)
    try:
        res = json.loads(r.stdout)
    except Exception:
        res = []
    by = {x["name"]: x for x in res}
    check(len(res) == 6 and all(x["ok"] for x in res), "doctor reports six healthy servers", r.stdout[:300])
    check(by.get("filesystem", {}).get("tools") == 18, "doctor sees 18 filesystem tools", str(by.get("filesystem")))
    check(by.get("memory", {}).get("tools") == 9, "doctor sees 9 memory tools", str(by.get("memory")))
    check(by.get("sequential-thinking", {}).get("tools") == 1, "doctor sees 1 thinking tool", str(by.get("sequential-thinking")))
    check(by.get("time", {}).get("tools") == 3, "doctor sees 3 time tools", str(by.get("time")))
    check(by.get("git", {}).get("tools") == 15, "doctor sees 15 git tools", str(by.get("git")))
    check(by.get("fetch", {}).get("tools") == 1, "doctor sees 1 fetch tool", str(by.get("fetch")))
    r = run([binary, "doctor", "--binary", binary, "--fetch-binary", fetch_binary])
    check(r.returncode == 0 and "filesystem" in r.stdout and "fetch" in r.stdout and "FAIL" not in r.stdout, "doctor text output lists all servers", r.stdout)
    r = run([binary, "doctor", "--binary", os.path.join(base, "missing-binary"), "--fetch-binary", os.path.join(base, "missing-fetch")])
    check(r.returncode == 1 and "FAIL" in r.stdout, "doctor exits 1 and reports failures for missing binaries", r.stdout)

    shutil.rmtree(base, ignore_errors=True)
    if FAILS:
        print(f"\n{len(FAILS)} check(s) failed: " + "; ".join(FAILS))
        sys.exit(1)
    print("\nAll migrate/restore/doctor checks passed.")

if __name__ == "__main__":
    main()
