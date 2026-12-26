# Install with your coding agent

Hand this repository to your coding agent (OpenCode, Claude Code, Cursor, Codex, ...) and give
it this prompt:

> Install the six bloodmcp MCP servers for me from this repository:
> 1. Read `INSTALL.md`.
> 2. Run the installer for my OS (Linux/macOS: `install.sh`; Windows: `install.ps1`).
> 3. Run `bloodmcp doctor` and confirm all six servers report `ok`.
> 4. Add the six servers from `config/bloodmcp.mcp.json` to my MCP config (use
>    `bloodmcp migrate` if I already have the official servers configured).
> 5. Reload MCP and call one tool from each server to confirm it works.

## What the agent does

### 1. Install the binaries

Linux / macOS:

```sh
curl -fsSL https://github.com/ahmed-dev25/bloodmcp/releases/latest/download/install.sh | sh
```

Windows (x64):

```powershell
irm https://github.com/ahmed-dev25/bloodmcp/releases/latest/download/install.ps1 | iex
```

The installer downloads the prebuilt archive for the OS/architecture, verifies its SHA-256
against `SHA256SUMS.txt`, installs `bloodmcp` and `bloodmcp-fetch` to `~/.bloodmcp/bin`
(`%LOCALAPPDATA%\bloodmcp\bin` on Windows), and adds that directory to PATH.

No Node, Python, Docker or Blood toolchain is needed at runtime. If the release assets are not
available yet, build from source instead (see [Building from source](#building-from-source)).

### 2. Verify

```sh
bloodmcp doctor
```

Expected: six lines, all `ok`, with startup ms and tool counts (filesystem 18, memory 9,
sequential-thinking 1, time 3, git 15, fetch 1). `bloodmcp doctor --json` gives machine-readable
output. Exit code is 1 if any server fails.

### 3. Configure the agent

Template: [`config/bloodmcp.mcp.json`](config/bloodmcp.mcp.json) (Claude Desktop / Cursor /
Windsurf `mcpServers` shape). Replace `/path/to/workspace` and `/path/to/memory.jsonl` with
real paths.

- **OpenCode** (`~/.config/opencode/opencode.jsonc` or project `opencode.json`): use the `mcp`
  object with `"type": "local"` and `"command"` as an array:

  ```json
  {
    "mcp": {
      "filesystem": { "type": "local", "command": ["bloodmcp", "filesystem", "--allow", "/path/to/workspace"], "enabled": true },
      "memory": { "type": "local", "command": ["bloodmcp", "memory", "/path/to/memory.jsonl"], "enabled": true },
      "sequential-thinking": { "type": "local", "command": ["bloodmcp", "sequential-thinking"], "enabled": true },
      "time": { "type": "local", "command": ["bloodmcp", "time"], "enabled": true },
      "git": { "type": "local", "command": ["bloodmcp", "git"], "enabled": true },
      "fetch": { "type": "local", "command": ["bloodmcp-fetch"], "enabled": true }
    }
  }
  ```

- **Claude Desktop / Cursor / Windsurf**: merge the `mcpServers` object from
  `config/bloodmcp.mcp.json` into the client config.
- **VS Code** (`.vscode/mcp.json`): use the `servers` object with `"type": "stdio"`.
- **Codex** (`~/.codex/config.toml`): one `[mcp_servers.<name>]` table per server with
  `command` and `args`.
- **Existing official servers configured?** Run `bloodmcp migrate` instead of editing by hand:
  it rewrites `npx @modelcontextprotocol/server-*` and `uvx mcp-server-*` entries to `bloodmcp`
  equivalents, keeps a `.bloodmcp.bak` next to each changed file, and can be undone with
  `bloodmcp restore`. Use `--dry-run` first.

### 4. Reload and test

Restart or reload the agent's MCP connections, then call one tool from each server, e.g.:

- filesystem: list the workspace directory
- memory: `read_graph`
- sequential-thinking: one thought
- time: `get_current_time` with `UTC`
- git: `git_status` on a repository
- fetch: fetch `https://example.com`

## Troubleshooting

- **Windows: "An Application Control policy has blocked this file"** — Smart App Control is
  enabled on that machine and blocks unsigned executables. Until signed releases are available,
  use WSL or Docker (`docker run -i --rm -v <dir>:/work bloodmcp filesystem --allow /work`), or
  turn Smart App Control off (one-way change).
- **macOS: "cannot be opened because the developer cannot be verified"** — the binary is not
  notarized yet. Allow it in System Settings → Privacy & Security, or use the npm shim.
- **`bloodmcp` not found after install** — open a new terminal (PATH was updated for future
  sessions), or run `~/.bloodmcp/bin/bloodmcp` directly.
- **No Node installed** — use the installer or download the release archive directly; the npx
  shim (`npx -y blood-mcp ...`) needs Node only for the shim.

## Building from source

Requires the Blood toolchain `0.0.23` (pinned in `package.blood`), Clang 16+, and on Windows the
Windows SDK / MSVC libraries. On Windows set `BLOOD_CC` to `clang.exe` if it is not on PATH.

```sh
blood pkg lock
blood check
blood test
blood build -o dist/bloodmcp
(cd fetch && blood pkg lock && blood build -o ../dist/bloodmcp-fetch)
```

## Uninstall

Remove `~/.bloodmcp` (`%LOCALAPPDATA%\bloodmcp` on Windows), remove the six entries from the
agent config, and remove the PATH line the installer added. If you used `bloodmcp migrate`, run
`bloodmcp restore` first.
