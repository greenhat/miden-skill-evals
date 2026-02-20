# Agent notes for `miden-skills-evals`

This repo is a minimal eval-harness prototype for agentic Miden smart-contract workflows.

## Quick commands

- Run default evals: `make evals`
- Run harness tests: `make test`
- Clean local outputs: `make clean`

## Layout

- `tools/run_evals.py` is the main runner.
- `evals.toml` defines defaults so `make evals` needs no args.
- `benchmarks/<name>/`
  - `SPEC.md` is the prompt shown to the agent.
  - `public_overrides/` overlays into `agent_ws/` (what the agent can see).
  - `private_oracle/` overlays into `eval_ws/` for scoring.
- Outputs:
  - In-progress workspace is symlinked at `.tmp/runs/current/`.
  - Workspaces are kept at `.tmp/runs/last/` (symlink to the latest kept run).
  - Reports are written to `results/`.
  - Large logs are stored as text files under `results/<benchmark>/<run_id>/` and referenced by path from the JSON report.
  - Streaming to console is controlled by `evals.toml` (`defaults.stream`) or `tools/run_evals.py --stream/--no-stream`.

## Benchmark authoring tips

- Keep `public_overrides/` minimal: prefer small TODO stubs rather than full solutions.
- Put all ground-truth checks in `private_oracle/` (oracle tests, reference impls, mutants).
- Prefer deterministic scoring via `cargo test` over subjective judges.
