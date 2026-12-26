# Source layout (planned)

Code starts here after the sandbox toolchain is verified.

- `mcp/` — thin wrappers over `jamesward/blood-mcp` for server configuration and stdio launch
- `filesystem/` — first server: 14 official tools, path sandboxing
- `memory/`, `thinking/`, `time/`, `git/`, `fetch/` — remaining servers
- `main.blood` — subcommand dispatch (`bloodmcp filesystem --allow ...`)

Every server is validated with `blood check`, `blood test`, the official MCP conformance
suite, and differential parity tests against the upstream Node/Python servers.
