# bloodmcp

**The six official MCP reference servers, in one tiny native binary.**

Status: **all six servers implemented + tool-definition pinning + lazy supervisor proxy + conformance fixture** (five servers, `pin` and `supervise` in the core binary; `fetch` in a separate beta binary; `bloodmcp-fixture` is a test-only binary). See [docs/SERVERS.md](docs/SERVERS.md) and [docs/PLAN.md](docs/PLAN.md).

Filesystem server, 4 vCPU / 8 GiB Linux, median of 10 runs:

| | Cold start | Peak RSS |
|---|---:|---:|
| **bloodmcp** (Blood 0.0.23) | **1.0 ms** | **3.2 MiB** |
| `rust-mcp-filesystem` 0.5.1 | 30.1 ms | 52.8 MiB |
| Official `@modelcontextprotocol/server-filesystem` 2.6.0 (Node 24) | 424.3 ms | 100.8 MiB |

All six servers vs their official counterparts (median of 10 runs, 0 tool errors):

| Server | bloodmcp start / RSS | Official start / RSS | Speed-up / RSS ratio |
|---|---|---|---:|
| filesystem | 0.6 ms / 3.2 MiB | 373.6 ms / 100.2 MiB (Node) · 27.6 ms / 52.8 MiB (Rust) | ~620× / 31× (vs Node) |
| memory | 0.7 ms / 3.2 MiB | 345.9 ms / 100.9 MiB (Node) | ~490× / 31× |
| sequential-thinking | 0.5 ms / 3.0 MiB | 393.3 ms / 100.6 MiB (Node) | ~790× / 33× |
| time | 0.8 ms / 3.3 MiB | 431.2 ms / 39.5 MiB (Python) | ~540× / 12× |
| git | 1.0 ms / 3.3 MiB | 464.9 ms / 39.6 MiB (Python) | ~460× / 12× |
| fetch (beta) | 1.1 ms / 4.7 MiB | 470.9 ms / 45.7 MiB (Python) | ~430× / 10× |

Six servers × 1 / 3 / 5 sessions (sum of median peak RSS): **20.7 / 62.1 / 103.5 MiB** for bloodmcp vs **426.5 / 1279.5 / 2132.5 MiB** for the official servers. Full raw data: [bench/results/benchmark_all.json](bench/results/benchmark_all.json) and [bench/results/benchmark.json](bench/results/benchmark.json).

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
