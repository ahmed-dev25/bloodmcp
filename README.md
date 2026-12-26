# bloodmcp

**The six official MCP reference servers, in one tiny native binary.**

`filesystem` · `memory` · `sequential-thinking` · `time` · `git` · `fetch` (beta) — plus
tool-definition pinning (`pin`), a lazy supervisor proxy (`supervise`), and config migration
(`migrate` / `doctor` / `restore`). Written in [Blood](https://blood-lang.org) on the
first-party `pkg/mcp` library, MIT licensed, no Node or Python at runtime.

## Install with your coding agent

Hand this repository to your coding agent and give it this prompt:

> Install the six bloodmcp MCP servers for me from this repository: read `INSTALL.md`, run the
> installer for my OS, run `bloodmcp doctor`, add the six servers from
> `config/bloodmcp.mcp.json` to my MCP config, then reload and call one tool from each server.

The agent-facing procedure, per-agent config snippets and troubleshooting are in
[INSTALL.md](INSTALL.md).

## Install (one command)

Linux / macOS:

```sh
curl -fsSL https://github.com/ahmed-dev25/bloodmcp/releases/latest/download/install.sh | sh
```

Windows (x64):

```powershell
irm https://github.com/ahmed-dev25/bloodmcp/releases/latest/download/install.ps1 | iex
```

The installer downloads the prebuilt binary for your platform, verifies its SHA-256 against
`SHA256SUMS.txt`, installs `bloodmcp` and `bloodmcp-fetch` to `~/.bloodmcp/bin`
(`%LOCALAPPDATA%\bloodmcp\bin` on Windows), and adds that directory to your PATH.

The npm shim (`npm/`) and Dockerfile (`packaging/Dockerfile`) are in the repository, but the npm
package and container image are not published yet — use the installer or a release archive for
now.

Then:

```sh
bloodmcp doctor     # verify all six servers start (prints startup ms and tool counts)
bloodmcp migrate    # rewrite existing MCP client configs (Claude Desktop, Cursor, OpenCode, VS Code)
bloodmcp restore    # undo the migration from the backups
```

`migrate` keeps a `.bloodmcp.bak` next to each rewritten config and records it in
`~/.bloodmcp/migrate-manifest.json`; `restore` copies the backups back. `--dry-run` shows what
would change. Existing configs are rewritten from:

```diff
- "command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path"]
+ "command": "bloodmcp", "args": ["filesystem", "--allow", "/path"]
```

More config examples: [config/examples.md](config/examples.md).

## What's included

| Subcommand | Official package | Tools | Differential parity |
|---|---|---:|---|
| `filesystem` | `@modelcontextprotocol/server-filesystem` (npm) | 18 | 19/19 |
| `memory` | `@modelcontextprotocol/server-memory` (npm) | 9 | 11/11 |
| `sequential-thinking` | `@modelcontextprotocol/server-sequential-thinking` (npm) | 1 | 3/3 |
| `time` | `mcp-server-time` (PyPI) | 3 | 9/9 (incl. DST edges) |
| `git` | `mcp-server-git` (PyPI) | 15 | 14/14 (incl. mutations) |
| `fetch` (separate binary, **beta**) | `mcp-server-fetch` (PyPI) | 1 | 7/7 behaviour cases |
| `pin` | — | CLI | 5 unit tests + live tamper demo |
| `supervise` | — | proxy | 12 unit tests + 44-check e2e demo |
| `migrate` / `restore` / `doctor` | — | CLI | 9 unit tests + 34-check e2e demo |

- `bloodmcp pin --pins pins.json --tools tools.json [--approve]` freezes tool definitions
  (BLAKE3 over name + description + input schema) and exits 1 on drift.
- `bloodmcp supervise --config cfg.json [--pins pins.json] [--cache cache.json]` fronts many
  upstream MCP servers as `<server>__<tool>` with lazy start, child reuse, idle stop, tool
  caching, per-server pin drift blocking and a `maxMemoryMB` cap.
- `bloodmcp-fixture` is a test-only binary used to run the official conformance kit's fixture
  scenarios; it is not part of the release archives.

## Benchmarks

4 vCPU / 8 GiB Linux, median of 10 runs, 0 tool errors. All six servers vs their official
counterparts (Node 24 for npm servers, Python via uvx for PyPI servers):

| Server | bloodmcp start / peak RSS | Official start / peak RSS | Rust start / peak RSS |
|---|---|---|---:|
| filesystem | 1.2 ms / 3.3 MiB | 482.2 ms / 101.3 MiB (Node) | 37.2 ms / 53.0 MiB |
| memory | 1.2 ms / 3.3 MiB | 463.9 ms / 101.0 MiB (Node) | — |
| sequential-thinking | 1.2 ms / 3.2 MiB | 432.9 ms / 101.2 MiB (Node) | — |
| time | 0.7 ms / 3.3 MiB | 457.7 ms / 38.4 MiB (Python) | — |
| git | 1.1 ms / 3.3 MiB | 485.8 ms / 38.4 MiB (Python) | — |
| fetch (beta) | 1.0 ms / 4.8 MiB | 518.2 ms / 44.4 MiB (Python) | — |

Six servers × 1 / 3 / 5 sessions (sum of median peak RSS): **21.2 / 63.6 / 106.0 MiB** for
bloodmcp vs **424.7 / 1274.1 / 2123.5 MiB** for the official servers. Spawning all six servers
of one stack concurrently measured **19.7 MiB** vs **425.1 MiB**.

Throughput and p95 latency (sequential calls, then pipelined calls written before reading):

| Server | bloodmcp seq calls/s (p95) | Official seq calls/s (p95) | bloodmcp pipelined calls/s | Official pipelined calls/s |
|---|---:|---:|---:|---:|
| filesystem | 44,397 (0.03 ms) | 1,399 (1.91 ms) | 215,635 | 6,921 |
| memory | 9,661 (0.29 ms) | 1,679 (1.48 ms) | 303,754 | 9,341 |
| sequential-thinking | 62,471 (0.04 ms) | 2,509 (0.90 ms) | 236,136 | 17,236 |
| time | 18,705 (0.06 ms) | 614 (2.55 ms) | 148,016 | 614 |
| git | 805 (1.98 ms) | 336 (4.77 ms) | 971 | 365 |
| fetch (beta) | 63 (19.8 ms) | 1.8 (588 ms) | 63 | 5.4 |

Raw data: [bench/results/benchmark_all.json](bench/results/benchmark_all.json),
[benchmark_throughput.json](bench/results/benchmark_throughput.json),
[benchmark.json](bench/results/benchmark.json) (filesystem-only 6-call workload),
[conformance.json](bench/results/conformance.json), `parity*.json`.

## Tests and conformance

- Unit tests: **64 core + 4 fetch + 6 fixture** (`blood test` in the root, `fetch/`, `fixture/`).
- Differential parity vs official servers: filesystem 19/19 · memory 11/11 ·
  sequential-thinking 3/3 · time 9/9 · git 14/14 · fetch 7/7 behaviour cases.
- E2E demos: supervisor 44 checks, migrate/restore/doctor 34 checks.
- Official MCP conformance kit (`@modelcontextprotocol/conformance@0.1.16`): **30/30**
  non-transport server scenarios pass (38 checks, 0 failed) against the test-only fixture
  binary. The two SSE transport scenarios exercise the HTTP bridge, not the stdio server, and
  report only warnings. The six shipped servers pass the 4 scenarios applicable to them
  (`server-initialize`, `ping`, `tools-list`, `dns-rebinding-protection`).

```sh
python3 tests/run_all.py --binary dist/bloodmcp
python3 tests/run_conformance.py --binary dist/bloodmcp-fixture
```

## Platform support

| Platform | Status |
|---|---|
| Linux x86_64 | built and tested (static musl binary); release artifact published |
| Linux arm64 | built in CI on native arm64 runner; release artifact published |
| macOS arm64 | CI green on macOS arm64 (tests, parity, supervisor, migrate); release artifact pending GitHub macOS runner capacity |
| Windows x86_64 | built natively; installer, `doctor` and OpenCode test verified on Windows 11 x64; release artifact published (unsigned) |

## Status and honesty

- Blood is **pre-alpha**: breaking changes before 1.0, ownership checker gaps, unaudited
  crypto/TLS. This project is for development and benchmarking, not production yet.
- `fetch` is **beta**: simple HTML-to-text (not readability.js), unaudited TLS, and it does
  not implement robots.txt handling. It refuses private/loopback addresses like the official
  server does.
- Parity suites cover representative cases, not every argument/edge case. Known deviations:
  `time` defaults to UTC unless `TZ` is set (does not read `/etc/localtime`); `git` exotic
  states (worktrees, submodules) are not specifically tested; `fetch` extraction differs from
  readability.js by design.
- Benchmarks measure cold start, peak RSS, sequential and pipelined throughput on a small
  workload; they are not a full workload suite. The 1/3/5-session table is the sum of measured
  per-server medians, anchored by the measured concurrent six-server stack.
- CI runs on GitHub Actions for Linux x86_64, Linux arm64 (native arm64 runner), macOS arm64
  and Windows x86_64; the Linux arm64 and Windows release artifacts are built there. The macOS
  arm64 release artifact is added by the release workflow when a GitHub macOS runner is
  available (macOS arm64 CI itself is green).
- Not yet published: npm package (`blood-mcp`), container image, MCP Registry entry, and the
  macOS arm64 release artifact (waiting on a GitHub macOS runner). The Homebrew tap
  (`ahmed-dev25/homebrew-tap`) carries the Linux formula. See [docs/RELEASING.md](docs/RELEASING.md).
- Windows binaries are unsigned for this release; Smart App Control blocks unsigned executables
  on machines with it enabled. Signing via SignPath Foundation is wired into the release
  workflow but not enabled yet. See [docs/SIGNING.md](docs/SIGNING.md).

## Quick links

- [Plan and timeline](docs/PLAN.md) · [The six servers](docs/SERVERS.md) · [Releasing](docs/RELEASING.md) · [Config examples](config/examples.md) · [Benchmark rules](bench/README.md) · [Agent rules](AGENTS.md)

## Licence

MIT — see [LICENSE](LICENSE). Dependency attributions in [NOTICE](NOTICE).
