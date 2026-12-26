# Plan

## Goal

A single MIT-licensed native binary in Blood that replaces the six official MCP reference
servers with tool-for-tool compatibility, ~10× less memory, and ~100× faster startup, plus a
one-command migration path for existing MCP client configs.

## What already exists (do not duplicate)

| Repo | What it is | Our relationship |
|---|---|---|
| `jamesward/blood-mcp` (Apache-2.0) | Conformance-tested MCP server+client **library** for Blood (both spec revisions, stdio + Streamable HTTP, Tasks, Skills, auth) | Dependency — saves weeks |
| `AndreaGriffiths11/blood-mcp` (MIT) | MCP server exposing the Blood compiler to agents | Unrelated |
| `rust-mcp-stack/rust-mcp-filesystem` (MIT, 194★) | Mature Rust **filesystem** server | Benchmark competitor / edge-case checklist |
| `wonker007/surgicalfs-mcpserver` (Rust) | 50-tool filesystem server with compat names | Benchmark competitor |
| `elis132/mcp-ondemand` (Node) | Lazy-spawning MCP proxy | Benchmark competitor / design reference for `supervise` |

Nobody has shipped the **whole drop-in suite in one binary**, and nobody has done it in Blood.

## Steps

1. **Sandbox setup** (Linux, 4 vCPU / 8 GiB, no GPU): install Clang 19 + Blood, verify
   `blood new hello && blood test`, load Blood's skill/guide, add `blood-mcp` library.
2. **Decision gate — filesystem only (1–2 days)**: all 14 official tool names, path sandbox,
   official conformance kit green, differential parity tests vs Node original and Rust
   competitor, real startup ms / peak RSS. Continue only if the win is clear.
3. **Complete the suite**: `memory`, `sequential-thinking`, `time`, `git`, `fetch` (beta,
   unaudited TLS). One binary, one config line to switch.
4. **Adoption UX**: static Linux/macOS binaries, `npx` shim, `migrate`/`doctor`/`restore`,
   install script, Homebrew tap, MCP Registry `server.json`, example configs.
5. **Open-source launch**: reproducible `bench/` with raw data + losses, GitHub Actions CI
   (`check`, `lint`, `test`, conformance, builds), signed releases/checksums, docs site,
   Show HN + X + Reddit + buildwithblood + awesome-blood.

Estimated effort: **~2 full-time weeks** to launch-ready v1 (after step 2 passes).

## Non-goals for v1

Registry/UI/cloud hosting, Windows native support, GitHub/Playwright/Context7 servers,
full HTTP/2+TLS fetch, a supervisor or schema pinning (week 2+ stretch).
