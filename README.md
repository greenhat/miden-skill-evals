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

The agent and scoring workspaces are kept under `.tmp/runs/last/` for inspection.

Large logs are written to text files under `results/<benchmark>/<run_id>/` and referenced from the
JSON report by path.

## Local checks

```bash
make test
make lint
make fmt
```

## Benchmarks

Benchmarks live under `benchmarks/`:

- `benchmarks/counter_contract/SPEC.md` is the task shown to the agent
- `benchmarks/counter_contract/public_overrides/` are files overlaid into the agent workspace
- `benchmarks/counter_contract/private_oracle/` are hidden tests overlaid only during scoring

## Roadmap

- Benchmark taxonomy: contract authoring, contract modification, bugfixing, test authoring, end-to-end apps.
- More benchmarks: storage patterns, access control, multi-account interactions, cross-contract calls, failure paths.
- Test-authoring evals: hidden reference implementation + stub/noop implementation + hand-crafted mutants; score via “kill rate”.
- Workflow metrics: time-to-green, number of tool invocations, number of `cargo test` iterations, convergence vs timeout.
- Reliability: run each benchmark N times; report pass@k and variance; add a private holdout benchmark set for gating changes.
- Reporting: per-benchmark breakdown, regressions list, and links to kept workdirs and log files.
- Multi-agent backends: add `claude` adapter alongside `codex`; unify invocation and event capture.
- Optional quality signals: lightweight static checks (assert density, negative case presence) and LLM-as-judge (secondary only).
