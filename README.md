# Miden skills evals (PoC)

This repo is a minimal proof-of-concept eval harness for agentic smart-contract workflows on
Miden. It runs `codex` against a benchmark scaffold and scores the result using a hidden oracle
test suite.

## Prereqs

- Python 3.11+
- Rust toolchain
- `make`
- `codex` CLI available in `PATH`

## Running

From this repo:

```bash
make evals
```

Results are written under `results/` (gitignored).

Defaults live in `evals.toml` (e.g. template path, benchmark name, timeouts).

The agent and scoring workspaces are kept under `.tmp/runs/last/` for inspection. While an eval is
running, the in-progress workspace is symlinked at `.tmp/runs/current/`.

Large logs are written to text files under `results/<benchmark>/<run_id>/` and referenced from the
JSON report by path.

By default, `make evals` streams agent and scoring output to the console (configurable via
`evals.toml`).

## Local checks

```bash
make test
```

## Benchmarks

Benchmarks live under `benchmarks/`:

- `benchmarks/counter_contract/SPEC.md` is the task shown to the agent
- `benchmarks/counter_contract/public_overrides/` are files overlaid into the agent workspace
- `benchmarks/counter_contract/private_oracle/` are hidden tests overlaid only during scoring

## Roadmap

- Skills integration (the main point)
  - Treat skills as an external repo snapshot (this repo never authors skills).
  - Add a runner option/config to point at a local checkout of the skills repo (or a git ref to fetch).
  - Define a minimal interface for “applying a skill” from that repo into `agent_ws/` (e.g. overlay `AGENTS.md`/prompt fragments/files).
  - Use Git workflow (branches/PRs) for skill versioning and comparisons; eval results should be comparable across commits by re-running the suite.

- Benchmark taxonomy and growth
  - Add benchmark categories: contract authoring, contract modification, bugfixing, test authoring, end-to-end apps.
  - Grow benchmark coverage: storage patterns, access control, multi-account interactions, cross-contract calls, failure paths.
  - Add difficulty tiers and tag benchmarks so scores can be sliced by category/tier.

- Oracles for correctness (post-hoc, deterministic)
  - Contract-authoring: hidden oracle test suite per benchmark.
  - Test-authoring: hidden reference implementation + stub/noop implementation + hand-crafted mutants; score via mutant “kill rate”.
  - Add “spec compliance” checks that are hard to encode as tests (optional, secondary signals).

- Workflow metrics (agentic convergence)
  - Capture time-to-green, number of tool invocations, number of `cargo test` iterations, convergence vs timeout.
  - Track cost proxies (tokens, steps) if available from the agent backend.

- Reliability and gating
  - Run each benchmark N times; report pass rate, pass@k, and variance/flakiness.
  - Maintain a private holdout benchmark set used only for “ship/no-ship” gating.
  - Add basic statistical comparison for skill deltas (paired comparisons across identical runs where possible).

- Reporting and debugging UX
  - Produce a summary report (markdown or JSON) with per-benchmark breakdown and regression lists.
  - Keep and link to `agent_ws/` + `eval_ws/` and the captured log files for every failing run.

- Multiple agent backends
  - Add a `claude` adapter alongside `codex`; unify invocation, timeouts, and log capture.

- Optional quality signals (secondary only)
  - Lightweight static checks: assertion density, negative-case presence, suspicious patterns.
  - LLM-as-judge: use only as a tie-breaker/diagnostic, never to override deterministic failures.
