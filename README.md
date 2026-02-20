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
python tools/run_evals.py --template ../project-template --benchmark counter_contract --runs 1
```

Results are written under `results/` (gitignored).

## Local checks

```bash
cargo make test
cargo make clippy
cargo make format-rust
```

## Benchmarks

Benchmarks live under `benchmarks/`:

- `benchmarks/counter_contract/SPEC.md` is the task shown to the agent
- `benchmarks/counter_contract/public_overrides/` are files overlaid into the agent workspace
- `benchmarks/counter_contract/private_oracle/` are hidden tests overlaid only during scoring
