# Miden skills evals (PoC)

This repo is a minimal proof-of-concept eval harness for agentic smart-contract workflows on
Miden. It runs `codex` against a benchmark scaffold and scores the result using a hidden oracle
test suite.

## Prereqs

- Python 3.11+
- Rust toolchain
- `cargo-make` available as `cargo make`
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
