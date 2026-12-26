# Benchmarks

First results: [benchmark.json](results/benchmark.json) and [parity.json](results/parity.json) (filesystem spike, 26 Dec 2026). Raw measurements — reproduce with:

```sh
blood build -o dist/bloodmcp
python3 bench/mcp_bench.py --binary dist/bloodmcp --compare --rounds 10
python3 tests/parity.py --binary dist/bloodmcp
```

Rules we keep:

- **Compare against real incumbents** on the same machine, same inputs:
  - official `@modelcontextprotocol/server-filesystem`, `server-memory`, `server-sequential-thinking` (npm), `mcp-server-git`, `mcp-server-time`, `mcp-server-fetch` (PyPI)
  - `rust-mcp-stack/rust-mcp-filesystem`, `wonker007/surgicalfs-mcpserver`
  - `mcp-ondemand` (for the per-session duplication scenario)
- **Measure**: cold start to first `tools/list` (p50/p95), idle RSS and peak RSS, 10-call RSS, throughput under concurrent tool calls, and the "6 servers × 1/3/5 sessions" memory table.
- **Include raw data**, exact commands, hardware/OS, tool versions, and **losses**.
- **Parity** is separate from speed: conformance kit + differential tests against the official servers on a shared fixture corpus. Report the pass rate and any intentional deviations.
