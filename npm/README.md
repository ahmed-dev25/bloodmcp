# blood-mcp (npm shim)

Zero-install launcher for [bloodmcp](https://github.com/ahmed-dev25/bloodmcp): the six official
MCP reference servers (`filesystem`, `memory`, `sequential-thinking`, `time`, `git`, `fetch`)
in one tiny native binary.

```sh
npx -y blood-mcp filesystem --allow /path
npx -y blood-mcp memory /path/memory.jsonl
npx -y blood-mcp sequential-thinking
npx -y blood-mcp time
npx -y blood-mcp git
npx -y blood-mcp fetch
npx -y blood-mcp install     # download the binary and print PATH instructions
```

On first run the shim downloads the prebuilt binary for your OS/architecture into
`~/.bloodmcp/bin` (override with `BLOODMCP_INSTALL_DIR`), verifies its SHA-256 against
`SHA256SUMS.txt`, and executes it with the remaining arguments. `fetch` maps to the separate
`bloodmcp-fetch` binary. Set `BLOODMCP_BASE_URL` to use a mirror or a local release directory.

Supported platforms: Linux x86_64/arm64, macOS arm64, Windows x86_64.
