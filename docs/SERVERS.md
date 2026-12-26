# The six servers (implementation status)

Core binary `dist/bloodmcp` contains five servers; `dist/bloodmcp-fetch` is a separate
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
| `fetch` (separate binary) | `mcp-server-fetch` (PyPI) | 1 | done | 13/13 (9 byte-for-byte) + 16 unit tests |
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
| filesystem | 0.9 ms / 3.3 MiB | 379.7 ms / 101.2 MiB (Node) | 26.6 ms / 53.0 MiB |
| memory | 0.5 ms / 3.3 MiB | 347.2 ms / 101.1 MiB (Node) | — |
| sequential-thinking | 0.4 ms / 3.2 MiB | 565.4 ms / 101.2 MiB (Node) | — |
| time | 0.6 ms / 3.4 MiB | 404.9 ms / 39.2 MiB (Python) | — |
| git | 0.6 ms / 3.4 MiB | 418.2 ms / 39.4 MiB (Python) | — |
| fetch | 0.7 ms / 4.8 MiB | 467.5 ms / 45.6 MiB (Python) | — |

Workload per round: `initialize` + `notifications/initialized` + `tools/list` + representative
tool calls (filesystem 5: write/read/list/info/edit — `rust-mcp-filesystem` has no `delete_file`
tool; memory 6; sequential-thinking 3; time 3; git 5; fetch 1). The filesystem-only benchmark
(`bench/mcp_bench.py`) uses 6 calls including `delete_file` with `--allow-unconfirmed-delete`
on bloodmcp and the official server. Six servers × 1 / 3 / 5 sessions (sum of median peak RSS):
21.4 / 64.2 / 107.0 MiB (bloodmcp) vs 427.7 / 1283.1 / 2138.5 MiB (official); spawning all six
servers of one stack concurrently measured 19.7 MiB vs 427.2 MiB. Raw data:
`bench/results/benchmark_all.json`, `bench/results/benchmark.json`,
`bench/results/benchmark_throughput.json`.

## Throughput and p95 latency (median of 3 rounds, 0 errors)

| Server | bloodmcp seq calls/s (p95) | Official seq calls/s (p95) | bloodmcp pipelined calls/s | Official pipelined calls/s |
|---|---:|---:|---:|---:|
| filesystem | 54,103 (0.02 ms) | 3,306 (0.42 ms) | 224,569 | 13,895 |
| memory | 60,956 (0.02 ms) | 4,235 (0.40 ms) | 294,455 | 14,455 |
| sequential-thinking | 87,095 (0.01 ms) | 6,142 (0.27 ms) | 249,869 | 22,258 |
| time | 91,326 (0.01 ms) | 1,008 (1.51 ms) | 273,952 | 1,058 |
| git | 1,214 (1.18 ms) | 502 (3.15 ms) | 1,371 | 392 |
| fetch | 35 (33.4 ms) | 2.1 (506 ms) | 36 | 6.0 |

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

- `fetch` supports: Readability-style main-content selection (`article`/`main`/`body`, chrome
  and hidden-element removal), HTML-to-Markdown (ATX headings, links, images, nested lists,
  fenced code, blockquotes, GFM tables, inline emphasis, title handling), robots.txt
  enforcement by default (`--ignore-robots-txt` disables), content-type handling (HTML ->
  Markdown, `text/markdown` as-is, other types returned raw with the official prefix), charset
  decoding (`Content-Type` charset / `<meta charset>`, UTF-8, ISO-8859-1, windows-1252), raw
  mode, and the official `Contents of <url>:` / `<error>Content truncated...` format. Its
  extraction heuristics differ from Readability.js on complex layouts, it does not run
  JavaScript, and HTTPS uses Blood's **unaudited** TLS. It refuses private/loopback addresses.
  Differential parity: `tests/parity_fetch.py` 13/13 cases, 9 of them byte-for-byte identical.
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
