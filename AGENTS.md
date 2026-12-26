# Agent rules for this repo

1. **Blood is not in your training data.** Before writing Blood code, load the official
   `skills/blood/SKILL.md`, `docs/guide/`, and `examples/` from `anomalyco/blood`, and use
   `blood guide` / `blood show --sig --docs <symbol>` to look up APIs. Never guess syntax.
2. **Compile after every edit.** Run `blood check` (fast), then `blood test` and `blood lint`.
   Fix compiler errors before adding more code.
3. **Use `jamesward/blood-mcp` (Apache-2.0) as the MCP protocol layer**, not a hand-rolled
   JSON-RPC loop. Keep its license notice in distributions.
4. **Parity is the product.** Every tool must be tested against the official Node/Python
   server on the same inputs. Never weaken or skip the hard comparison to make a test pass.
5. **Security**: default-deny path/network scopes; no telemetry; no secrets in source,
   tests, logs or commits; `.env` is gitignored.
6. **Honesty**: publish reproducible benchmarks with raw numbers and losses. Do not claim
   "drop-in" for a tool that hasn't passed conformance + parity tests.
7. **Pin the Blood compiler version in CI**; Blood is pre-alpha and changes between releases.
8. **Local ↔ sandbox workflow**: write files in this workspace, push to the InstaBox Linux
   sandbox (`scripts/dev-loop.ps1`), compile/test there, fix here.

See `docs/PLAN.md` for the scope and order of work.
