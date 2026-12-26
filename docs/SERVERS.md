# The six servers

| Subcommand | Official package | Language | Tools (approx.) | Notes |
|---|---|---|---|---|
| `filesystem` | `@modelcontextprotocol/server-filesystem` (npm) | TypeScript | 14 | Strict `--allow` roots; default-deny symlink escapes; start here |
| `memory` | `@modelcontextprotocol/server-memory` (npm) | TypeScript | 9 | Knowledge graph in plain JSONL; user owns the file |
| `sequential-thinking` | `@modelcontextprotocol/server-sequential-thinking` (npm) | TypeScript | 1 | Same thought/branch/revise schema |
| `time` | `mcp-server-time` (PyPI) | Python | 2 | Needs timezone database |
| `git` | `mcp-server-git` (PyPI) | Python | 13+ | Spawns system `git`; read-mostly default |
| `fetch` | `mcp-server-fetch` (PyPI) | Python | 1 | **Beta**: HTTPS uses Blood's unaudited TLS; size/time/SSRF limits |

All servers speak MCP over stdio. Tool names, argument schemas and output shapes must match
the official servers; deviations are logged in a compatibility table with parity test results.

Later stretch: `supervise` (lazy start / share across sessions / memory caps) and schema
pinning (tool-definition hashes, rug-pull diffs).
