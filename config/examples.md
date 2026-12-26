# Config examples (target — available once v1 ships)

## Claude Code

```sh
claude mcp add filesystem -- bloodmcp filesystem --allow ~/projects
claude mcp add git        -- bloodmcp git --repo ~/projects/app
claude mcp add memory     -- bloodmcp memory --file ~/.bloodmcp/memory.jsonl
claude mcp add thinking   -- bloodmcp sequential-thinking
claude mcp add time       -- bloodmcp time
claude mcp add fetch      -- bloodmcp fetch
```

## Claude Desktop / Cursor / Windsurf (`mcpServers`)

```json
{
  "mcpServers": {
    "filesystem": { "command": "bloodmcp", "args": ["filesystem", "--allow", "/path"] },
    "git":        { "command": "bloodmcp", "args": ["git", "--repo", "/path"] },
    "memory":     { "command": "bloodmcp", "args": ["memory", "--file", "/path/memory.jsonl"] },
    "time":       { "command": "bloodmcp", "args": ["time"] },
    "thinking":   { "command": "bloodmcp", "args": ["sequential-thinking"] },
    "fetch":      { "command": "bloodmcp", "args": ["fetch"] }
  }
}
```

## Codex (`~/.codex/config.toml`)

```toml
[mcp_servers.filesystem]
command = "bloodmcp"
args = ["filesystem", "--allow", "/path"]
```

## VS Code (`.vscode/mcp.json`)

```json
{ "servers": { "filesystem": { "type": "stdio", "command": "bloodmcp", "args": ["filesystem", "--allow", "/path"] } } }
```

## OpenCode (`opencode.json`)

```json
{ "mcp": { "filesystem": { "type": "local", "command": ["bloodmcp", "filesystem", "--allow", "/path"], "enabled": true } } }
```

## Supervisor (one entry for many upstream servers)

`supervisor.json`:

```json
{
  "servers": [
    { "name": "fs", "command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path"], "idleSeconds": 600, "maxMemoryMB": 256 },
    { "name": "mem", "command": "bloodmcp", "args": ["memory", "--file", "/path/memory.jsonl"] }
  ]
}
```

```json
{ "mcpServers": { "all": { "command": "bloodmcp", "args": ["supervise", "--config", "/path/supervisor.json", "--pins", "/path/bloodmcp.pins.json", "--cache", "/path/tools-cache.json"] } } }
```

Tools appear as `fs__read_text_file`, `mem__create_entities`, etc. Children start lazily, are
shared across calls, stop when idle, and are blocked if their tool definitions drift from the
approved pins.

## Zero-install path

The npm shim (`npm/` in the repository) is not published to npm yet. For now install with
`install.sh` / `install.ps1` (or download a release archive) and use `bloodmcp` as shown above.
