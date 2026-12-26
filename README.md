# bloodmcp

**The six official MCP reference servers, in one tiny native binary.**

`filesystem` · `memory` · `sequential-thinking` · `time` · `git` · `fetch` — plus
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
| `fetch` (separate binary) | `mcp-server-fetch` (PyPI) | 1 | 13/13 (9 byte-for-byte) |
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
| filesystem | 0.9 ms / 3.3 MiB | 379.7 ms / 101.2 MiB (Node) | 26.6 ms / 53.0 MiB |
| memory | 0.5 ms / 3.3 MiB | 347.2 ms / 101.1 MiB (Node) | — |
| sequential-thinking | 0.4 ms / 3.2 MiB | 565.4 ms / 101.2 MiB (Node) | — |
| time | 0.6 ms / 3.4 MiB | 404.9 ms / 39.2 MiB (Python) | — |
| git | 0.6 ms / 3.4 MiB | 418.2 ms / 39.4 MiB (Python) | — |
| fetch | 0.7 ms / 4.8 MiB | 467.5 ms / 45.6 MiB (Python) | — |

Six servers × 1 / 3 / 5 sessions (sum of median peak RSS): **21.4 / 64.2 / 107.0 MiB** for
bloodmcp vs **427.7 / 1283.1 / 2138.5 MiB** for the official servers. Spawning all six servers
of one stack concurrently measured **19.7 MiB** vs **427.2 MiB**.

Throughput and p95 latency (sequential calls, then pipelined calls written before reading):

| Server | bloodmcp seq calls/s (p95) | Official seq calls/s (p95) | bloodmcp pipelined calls/s | Official pipelined calls/s |
|---|---:|---:|---:|---:|
| filesystem | 54,103 (0.02 ms) | 3,306 (0.42 ms) | 224,569 | 13,895 |
| memory | 60,956 (0.02 ms) | 4,235 (0.40 ms) | 294,455 | 14,455 |
| sequential-thinking | 87,095 (0.01 ms) | 6,142 (0.27 ms) | 249,869 | 22,258 |
| time | 91,326 (0.01 ms) | 1,008 (1.51 ms) | 273,952 | 1,058 |
| git | 1,214 (1.18 ms) | 502 (3.15 ms) | 1,371 | 392 |
| fetch | 35 (33.4 ms) | 2.1 (506 ms) | 36 | 6.0 |

Raw data: [bench/results/benchmark_all.json](bench/results/benchmark_all.json),
[benchmark_throughput.json](bench/results/benchmark_throughput.json),
[benchmark.json](bench/results/benchmark.json) (filesystem-only 6-call workload),
[conformance.json](bench/results/conformance.json), `parity*.json`.

## Tests and conformance

- Unit tests: **64 core + 16 fetch + 6 fixture** (`blood test` in the root, `fetch/`, `fixture/`).
- Differential parity vs official servers: filesystem 19/19 · memory 11/11 ·
  sequential-thinking 3/3 · time 9/9 · git 14/14 · fetch 13/13 (9 byte-for-byte).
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
- `fetch` implements the official server's behaviour: Readability-style main-content selection,
  HTML-to-Markdown (headings, links, lists, code blocks, tables, blockquotes, title), robots.txt
  enforcement by default (`--ignore-robots-txt` to disable), content-type and charset handling,
  raw mode, and the official output/truncation format (13/13 parity cases, 9 byte-for-byte).
  Its extraction heuristics are simpler than Readability.js on complex layouts, it does not run
  JavaScript, and HTTPS uses Blood's unaudited TLS. It refuses private/loopback addresses.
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
