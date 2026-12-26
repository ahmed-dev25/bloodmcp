# The six servers (implementation status)

Core binary `dist/bloodmcp` (1.4 MiB) contains five servers; `dist/bloodmcp-fetch`
(2.1 MiB) is a separate beta package so the core binary has **no `.Net` capability**.

| Subcommand | Official package | Tools | Status | Differential parity |
|---|---|---:|---|---|
| `filesystem` | `@modelcontextprotocol/server-filesystem` (npm) | 17 | done | 18/18 |
| `memory` | `@modelcontextprotocol/server-memory` (npm) | 9 | done | 11/11 |
| `sequential-thinking` | `@modelcontextprotocol/server-sequential-thinking` (npm) | 1 | done | 3/3 |
| `time` | `mcp-server-time` (PyPI) | 3 | done | 7/7 |
| `git` | `mcp-server-git` (PyPI) | 15 | done | 8/8 read-only cases |
| `fetch` (separate binary) | `mcp-server-fetch` (PyPI) | 1 | **beta** | smoke tested |

## Known deviations (intentional or beta)

- `fetch` uses a simple HTML-to-text converter, not readability.js; HTTPS uses Blood's
  **unaudited** TLS. `http.ClientFetch` refuses cleartext and private addresses by default.
- `time` always returns `later_occurrence: null` (DST fall-back double occurrences not yet handled).
- `git` mutation tools (`git_commit`, `git_add`, `git_reset`, `git_create_branch`,
  `git_checkout`, `git_merge`) are implemented but only read-only cases are parity-tested.
- `filesystem` rejects path escapes and unconfirmed deletes by default; set
  `BLOODMCP_ALLOW_UNCONFIRMED_DELETE=1` to permit deletes without elicitation.

Raw results live in `bench/results/`.
