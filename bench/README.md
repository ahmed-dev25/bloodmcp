# Benchmarks

Results: [benchmark.json](results/benchmark.json) (filesystem vs Node and Rust),
[benchmark_all.json](results/benchmark_all.json) (all six servers vs official Node/Python
counterparts, plus Rust for filesystem, and the 6-servers × 1/3/5-sessions table),
[benchmark_throughput.json](results/benchmark_throughput.json) (sequential and pipelined
throughput, p95 latency, and the measured concurrent six-server stack RSS),
[conformance.json](results/conformance.json) (30/30 kit scenarios on the fixture binary) and
the `parity*.json` files (including `parity_fetch.json`, 7/7 behaviour cases). Raw
measurements — reproduce with:

```sh
blood build -o dist/bloodmcp
python3 bench/mcp_bench.py --binary dist/bloodmcp --compare --rounds 10
python3 bench/all_servers_bench.py --binary dist/bloodmcp --rounds 10
python3 bench/throughput_bench.py --binary dist/bloodmcp --rounds 3
python3 tests/run_all.py --binary dist/bloodmcp
python3 tests/run_conformance.py --binary dist/bloodmcp-fixture
```

Rules we keep:

- **Compare against real incumbents** on the same machine, same inputs:
  - official `@modelcontextprotocol/server-filesystem`, `server-memory`, `server-sequential-thinking` (npm), `mcp-server-git`, `mcp-server-time`, `mcp-server-fetch` (PyPI)
  - `rust-mcp-stack/rust-mcp-filesystem`, `wonker007/surgicalfs-mcpserver`
  - `mcp-ondemand` (for the per-session duplication scenario)
- **Measure**: cold start to first `tools/list` (p50/p95), idle RSS and peak RSS, 10-call RSS, throughput under concurrent tool calls, and the "6 servers × 1/3/5 sessions" memory table.
- **Include raw data**, exact commands, hardware/OS, tool versions, and **losses**.
- **Parity** is separate from speed: conformance kit + differential tests against the official servers on a shared fixture corpus. Report the pass rate and any intentional deviations.
