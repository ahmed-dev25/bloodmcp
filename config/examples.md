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

## Zero-install path

Replace `bloodmcp` with `npx`, `-y`, `blood-mcp` at the start of `args`, e.g.
`["npx", "-y", "blood-mcp", "filesystem", "--allow", "/path"]`.
