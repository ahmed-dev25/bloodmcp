# The six servers (implementation status)

Core binary `dist/bloodmcp` contains five servers; `dist/bloodmcp-fetch` is a separate beta
package so the core binary has **no `.Net` capability**. The same binary also provides
`bloodmcp pin` (tool-definition pinning / drift detection) and `bloodmcp supervise` (a lazy
supervisor proxy for third-party MCP servers).

| Subcommand | Official package | Tools | Status | Differential parity |
|---|---|---:|---|---|
| `filesystem` | `@modelcontextprotocol/server-filesystem` (npm) | 18 | done | 19/19 |
| `memory` | `@modelcontextprotocol/server-memory` (npm) | 9 | done | 11/11 |
| `sequential-thinking` | `@modelcontextprotocol/server-sequential-thinking` (npm) | 1 | done | 3/3 |
| `time` | `mcp-server-time` (PyPI) | 3 | done | 9/9 (incl. DST edges) |
| `git` | `mcp-server-git` (PyPI) | 15 | done | 14/14 (incl. mutations) |
| `fetch` (separate binary) | `mcp-server-fetch` (PyPI) | 1 | **beta** | 7/7 behaviour cases + 4 unit tests |
| `pin` | — | CLI | done | 5 unit tests + live tamper demo |
| `supervise` | — | proxy | done | 12 unit tests + 44-check e2e demo |
| `migrate` / `restore` / `doctor` | — | CLI | done | 9 unit tests + 34-check e2e demo |
| `bloodmcp-fixture` (test-only binary) | — | fixture | done | 6 unit tests + **30/30** conformance kit scenarios |

Run everything with `python3 tests/run_all.py --binary dist/bloodmcp [--bench]`.
Conformance: `python3 tests/run_conformance.py --binary dist/bloodmcp-fixture`.
All-servers benchmark: `python3 bench/all_servers_bench.py --binary dist/bloodmcp --rounds 10`.
Throughput benchmark: `python3 bench/throughput_bench.py --binary dist/bloodmcp --rounds 3`.

## Benchmark (4 vCPU / 8 GiB Linux, median of 10 runs, 0 tool errors)

| Server | bloodmcp start / peak RSS | Official start / peak RSS | Rust start / peak RSS |
|---|---|---|---:|
| filesystem | 1.2 ms / 3.3 MiB | 482.2 ms / 101.3 MiB (Node) | 37.2 ms / 53.0 MiB |
| memory | 1.2 ms / 3.3 MiB | 463.9 ms / 101.0 MiB (Node) | — |
| sequential-thinking | 1.2 ms / 3.2 MiB | 432.9 ms / 101.2 MiB (Node) | — |
| time | 0.7 ms / 3.3 MiB | 457.7 ms / 38.4 MiB (Python) | — |
| git | 1.1 ms / 3.3 MiB | 485.8 ms / 38.4 MiB (Python) | — |
| fetch (beta) | 1.0 ms / 4.8 MiB | 518.2 ms / 44.4 MiB (Python) | — |

Workload per round: `initialize` + `notifications/initialized` + `tools/list` + representative
tool calls (filesystem 5: write/read/list/info/edit — `rust-mcp-filesystem` has no `delete_file`
tool; memory 6; sequential-thinking 3; time 3; git 5; fetch 1). The filesystem-only benchmark
(`bench/mcp_bench.py`) uses 6 calls including `delete_file` with `--allow-unconfirmed-delete`
on bloodmcp and the official server. Six servers × 1 / 3 / 5 sessions (sum of median peak RSS):
21.2 / 63.6 / 106.0 MiB (bloodmcp) vs 424.7 / 1274.1 / 2123.5 MiB (official); spawning all six
servers of one stack concurrently measured 19.7 MiB vs 425.1 MiB. Raw data:
`bench/results/benchmark_all.json`, `bench/results/benchmark.json`,
`bench/results/benchmark_throughput.json`.

## Throughput and p95 latency (median of 3 rounds, 0 errors)

| Server | bloodmcp seq calls/s (p95) | Official seq calls/s (p95) | bloodmcp pipelined calls/s | Official pipelined calls/s |
|---|---:|---:|---:|---:|
| filesystem | 44,397 (0.03 ms) | 1,399 (1.91 ms) | 215,635 | 6,921 |
| memory | 9,661 (0.29 ms) | 1,679 (1.48 ms) | 303,754 | 9,341 |
| sequential-thinking | 62,471 (0.04 ms) | 2,509 (0.90 ms) | 236,136 | 17,236 |
| time | 18,705 (0.06 ms) | 614 (2.55 ms) | 148,016 | 614 |
| git | 805 (1.98 ms) | 336 (4.77 ms) | 971 | 365 |
| fetch (beta) | 63 (19.8 ms) | 1.8 (588 ms) | 63 | 5.4 |

Sequential = one request at a time; pipelined = N requests written before reading responses.
Fetch numbers include live network latency to example.com.

## What `filesystem` supports

- 18 tools including `read_media_file` (image/audio content blocks, embedded resource blobs)
- `--allow <dir>` (repeatable) or positional dirs; `--read-only`, `--read-only-dir <dir>`,
  `--compact-tree`, `--allow-unconfirmed-delete`, `--confine-roots`
- `directory_tree` `depth` + `excludePatterns`; `search_files` `excludePatterns`;
  `list_directory_with_sizes` `sortBy=size`; `get_file_info` full metadata incl. JS-style dates
- `read_text_file` refuses files > 4 MiB or with NUL bytes unless `head`/`tail` is given
- Path escapes (`..`, symlinks) and unconfirmed deletes refused by default

## What `time` supports

- `get_current_time`, `convert_time`, `get_time_ago`
- First-party `pkg/time` TZif reader: DST fall-back ambiguity returns `later_occurrence`,
  spring-forward gap returns the official "skipped by a clock change" error
- Timezone defaults from `TZ` env var (falls back to UTC)

## What `git` supports

- 15 tools, all parity-tested (8 read-only + 6 mutation cases: add, commit, diff staged,
  create branch, checkout, status)
- Every ref/branch/path argument guarded against values starting with `-`
- Spawns `git` with argv only (no shell)

## What `pin` does

```sh
bloodmcp pin --pins bloodmcp.pins.json --tools tools.json --approve   # freeze approved definitions
bloodmcp pin --pins bloodmcp.pins.json --tools tools.json             # check for drift (exit 1 on drift)
```

Hashes each tool's name + description + input schema with BLAKE3 and reports
`CHANGED <name> (description changed | input schema changed | both)`, `ADDED`, `REMOVED`.

## What `supervise` does

One MCP server in front of many upstream MCP servers, so clients can keep a single entry in
their config:

```sh
bloodmcp supervise --config supervisor.json [--pins bloodmcp.pins.json] [--cache tools-cache.json]
```

```json
{
  "servers": [
    { "name": "fs", "command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "/work"], "idleSeconds": 600, "maxMemoryMB": 256 },
    { "name": "mem", "command": "bloodmcp", "args": ["memory", "--file", "/home/me/.bloodmcp/memory.jsonl"] }
  ]
}
```

- **Namespacing**: every upstream tool is exposed as `<server>__<tool>`; server names must not
  contain `__`, spaces or `/`.
- **Lazy start**: `tools/list` spawns a server only if its tools are not cached, then stops the
  list-only child again. A child is kept running only after a `tools/call` and reused for later
  calls (state is shared across calls).
- **Idle stop**: a running child is stopped once `idleSeconds` (default 600) have passed since
  its last call. Reaping happens when the next request arrives (the proxy is single-threaded)
  and on exit.
- **Cache**: `--cache <file>` stores discovered tool definitions keyed by name + command + args,
  so a later session's `tools/list` needs no child processes. A cache entry is ignored when the
  command or args changed.
- **Pinning**: with `--pins`, each server's prefixed tools are checked against only that
  server's `<server>__*` entries. Drift (changed/added/removed, or no pins at all for that
  server) blocks the server: its tools are omitted from `tools/list`, calls return a JSON-RPC
  error naming the drift, and the reason is printed on stderr. Pins are checked against cached
  tools at startup and re-checked against live tools on every fresh spawn.
- **Memory cap**: `maxMemoryMB` (default 0 = off) recycles a child whose `/proc/<pid>/status`
  VmRSS exceeds the cap after a call; the next call respawns it.
- **Timeouts**: `callTimeoutSeconds` (default 120) bounds a forwarded `tools/call`; a timeout
  stops the child and returns an error.
- **Protocol**: `initialize`, `ping`, `tools/list`, `tools/call` are handled; upstream
  notifications (e.g. progress) are relayed to the client; upstream server->client requests
  (sampling, elicitation) are declined with `-32601`; other client methods return `-32601`.
  The proxy answers protocol version `2025-11-25`.

## What `migrate` / `restore` / `doctor` do

- `bloodmcp migrate [--dry-run] [--config <path>]... [--manifest <path>]` rewrites official
  server entries in Claude Desktop (`mcpServers`), Cursor (`mcpServers`), OpenCode (`mcp`,
  command arrays) and VS Code (`servers`) configs to `bloodmcp` / `bloodmcp-fetch`. It keeps
  a `.bloodmcp.bak` next to each changed file (never overwriting an existing backup) and
  records it in `~/.bloodmcp/migrate-manifest.json`. Non-official entries and unrelated keys
  are preserved; configs that are not plain JSON are skipped.
- `bloodmcp restore [--manifest <path>]` copies the backups back and clears the manifest.
- `bloodmcp doctor [--binary <path>] [--fetch-binary <path>] [--json]` starts each of the six
  servers, runs `initialize` + `tools/list`, and reports startup ms and tool counts; exits 1
  if any server fails.

## Known deviations / limits

- `fetch` is **beta**: simple HTML-to-text (strips script/style, basic headings/lists), not
  readability.js; HTTPS uses Blood's **unaudited** TLS. It refuses private/loopback addresses
  (the official server does too) and does not implement robots.txt handling. Behaviour parity
  is checked by `tests/parity_fetch.py` (7/7 cases).
- `git` reads its own status via `git` CLI output; exotic states (worktrees, submodules) are
  not specifically tested.
- `time` timezone default is `UTC` unless `TZ` is set; it does not read `/etc/localtime`.
- The official conformance kit (`@modelcontextprotocol/conformance@0.1.16`) exercises its own
  fixture tools (resources, prompts, completion, sampling, elicitation, logging, progress).
  Our six servers pass the 4 scenarios applicable to them (`server-initialize`, `ping`,
  `tools-list`, `dns-rebinding-protection`). The test-only `dist/bloodmcp-fixture` binary
  (`fixture/` package, not shipped) implements the kit's fixtures and passes **30/30**
  non-transport server scenarios (38 checks, 0 failed). The two SSE transport scenarios
  (`server-sse-polling`, `server-sse-multiple-streams`) test the HTTP bridge, not the stdio
  server, and report only warnings. The fixture uses a small raw JSON-RPC stdio loop because
  first-party `pkg/mcp` v0.0.23 has no server->client request helpers (sampling/elicitation)
  or log notifications; the six shipped servers still use `pkg/mcp`.
- `supervise` is single-threaded and synchronous: one in-flight request at a time, idle reaping
  is lazy (on the next request), and it aggregates tools only (no resources/prompts). It does
  not forward sampling/elicitation to the client. `maxMemoryMB` reads Linux `/proc` and is a
  no-op elsewhere.

Raw results live in `bench/results/`.
