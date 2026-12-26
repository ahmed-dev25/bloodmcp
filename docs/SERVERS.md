# The six servers (implementation status)

Core binary `dist/bloodmcp` contains five servers; `dist/bloodmcp-fetch` is a separate beta
package so the core binary has **no `.Net` capability**. The same binary also provides
`bloodmcp pin` (tool-definition pinning / drift detection).

| Subcommand | Official package | Tools | Status | Differential parity |
|---|---|---:|---|---|
| `filesystem` | `@modelcontextprotocol/server-filesystem` (npm) | 18 | done | 19/19 |
| `memory` | `@modelcontextprotocol/server-memory` (npm) | 9 | done | 11/11 |
| `sequential-thinking` | `@modelcontextprotocol/server-sequential-thinking` (npm) | 1 | done | 3/3 |
| `time` | `mcp-server-time` (PyPI) | 3 | done | 9/9 (incl. DST edges) |
| `git` | `mcp-server-git` (PyPI) | 15 | done | 14/14 (incl. mutations) |
| `fetch` (separate binary) | `mcp-server-fetch` (PyPI) | 1 | **beta** | smoke + 4 unit tests |
| `pin` | — | CLI | done | 5 unit tests + live tamper demo |

Run everything with `python3 tests/run_all.py --binary dist/bloodmcp [--bench]`.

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

## Known deviations / limits

- `fetch` is **beta**: simple HTML-to-text (strips script/style, basic headings/lists), not
  readability.js; HTTPS uses Blood's **unaudited** TLS. `http.ClientFetch` refuses cleartext
  and private addresses by default.
- `git` reads its own status via `git` CLI output; exotic states (worktrees, submodules) are
  not specifically tested.
- `time` timezone default is `UTC` unless `TZ` is set; it does not read `/etc/localtime`.
- The official conformance kit runs 30 scenarios that exercise the kit's own fixture tools
  (resources, prompts, completion, elicitation); our servers pass the 4 applicable ones
  (`server-initialize`, `ping`, `tools-list`, `dns-rebinding-protection`).
- Live supervision of third-party MCP servers (lazy start, sharing, idle stop) is **not yet
  implemented**; only static pinning is.

Raw results live in `bench/results/`.
