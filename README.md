# bloodmcp

**The six official MCP reference servers, in one tiny native binary.**

Status: **all six servers implemented + tool-definition pinning + lazy supervisor proxy + conformance fixture** (five servers, `pin` and `supervise` in the core binary; `fetch` in a separate beta binary; `bloodmcp-fixture` is a test-only binary). See [docs/SERVERS.md](docs/SERVERS.md) and [docs/PLAN.md](docs/PLAN.md).

| 4 vCPU / 8 GiB Linux, median of 10 runs | Cold start | Peak RSS |
|---|---:|---:|
| **bloodmcp** (Blood 0.0.23) | **1.1 ms** | **3.2 MiB** |
| `rust-mcp-filesystem` 0.5.1 | 29.3 ms | 52.9 MiB |
| Official `@modelcontextprotocol/server-filesystem` 2.6.0 (Node 24) | 430.3 ms | 100.8 MiB |

Differential parity vs official servers: filesystem 19/19 · memory 11/11 · sequential-thinking 3/3 · time 9/9 · git 14/14. Unit tests: 55 (core) + 4 (fetch) + 6 (fixture); 44-check supervisor e2e demo. Official MCP conformance kit: **30/30** non-transport server scenarios pass against the test-only fixture binary (our six servers pass the 4 scenarios applicable to them). Raw results and benchmark data in [bench/results/](bench/results/).

```sh
bloodmcp pin --pins bloodmcp.pins.json --tools tools.json --approve  # freeze approved tool definitions
bloodmcp pin --pins bloodmcp.pins.json --tools tools.json            # detect changed/added/removed tools
bloodmcp supervise --config supervisor.json [--pins bloodmcp.pins.json] [--cache tools-cache.json]
```

## The problem

AI coding apps (Claude Code, Claude Desktop, Cursor, Codex, OpenCode, VS Code) don't bundle the official MCP reference servers. You install them separately from npm/PyPI, and the app launches a fresh Node or Python process for each one, in every session:

- `filesystem`, `memory`, `sequential-thinking` → Node via `npx` (217 MB / 5.3 s, 213 MB / 5.4 s, 216 MB / 4.5 s)
- `git`, `time`, `fetch` → Python via `uvx`
- Six servers ≈ **1.35 GB** in one session; five open sessions ≈ **6.75 GB**; users report 46 `node.exe` helpers using **4.86 GB**
- `@modelcontextprotocol/server-filesystem` alone: **1.17 M npm downloads/week**
- The official repo calls them *"reference implementations … not production-ready"*

## What we're building

One ~8 MB static binary written in [Blood](https://blood-lang.org), MIT licensed, built on the Apache-2.0 [`jamesward/blood-mcp`](https://github.com/jamesward/blood-mcp) protocol library.

- Drop-in replacements: `filesystem`, `memory`, `sequential-thinking`, `time`, `git`, `fetch` (beta — Blood's TLS is unaudited)
- Same tool names, schemas and behaviour as the official servers; one-line config change
- `blood-mcp migrate` rewrites existing client configs (with backup + `restore`), `blood-mcp doctor` prints startup ms and RAM
- Target: ~10–15 MB RAM per server, ~20 ms start, no Node/Python required
- No telemetry, no secrets, no cloud dependency

Example (once built):

```diff
- "command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path"]
+ "command": "bloodmcp", "args": ["filesystem", "--allow", "/path"]
```

More config examples: [config/examples.md](config/examples.md).

## Status and honesty

- Blood is **pre-alpha**: breaking changes before 1.0, ownership checker gaps, unaudited crypto/TLS. This project is for development and benchmarking, not production yet.
- Nothing is claimed to work until `blood check`, `blood test`, the official MCP conformance suite and differential parity tests against the Node/Python servers pass in the sandbox.
- Benchmarks will ship with raw data, reproducible commands, and published losses.

## Quick links

- [Plan and timeline](docs/PLAN.md) · [The six servers](docs/SERVERS.md) · [Config examples](config/examples.md) · [Benchmark rules](bench/README.md) · [Agent rules](AGENTS.md)

## Licence

MIT — see [LICENSE](LICENSE). Dependency attributions in [NOTICE](NOTICE).
