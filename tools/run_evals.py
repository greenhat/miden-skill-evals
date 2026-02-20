#!/usr/bin/env python3
"""
Minimal eval runner for Miden smart-contract agent skills (PoC).

This runner:
1) Creates a temporary "agent workspace" from a project template
2) Applies benchmark-specific public overrides (what the agent is allowed to see)
3) Runs `codex exec` in that workspace
4) Creates a separate "eval workspace", overlays private oracle tests, and runs `cargo test`
5) Writes a JSON result record to `results/`
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


REPO_ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS_DIR = REPO_ROOT / "benchmarks"
RESULTS_DIR = REPO_ROOT / "results"


@dataclass(frozen=True)
class Benchmark:
    """Benchmark configuration loaded from `benchmarks/<name>/benchmark.json`."""

    name: str
    spec_path: Path
    public_overrides_dir: Path
    private_oracle_dir: Path
    remove_paths: tuple[str, ...]
    score_command: tuple[str, ...]


@dataclass(frozen=True)
class RepoDefaults:
    """Repo-level defaults loaded from `evals.toml`."""

    template: Path
    benchmark: str
    runs: int
    agent_timeout_s: int
    score_timeout_s: int
    keep_workdirs: bool
    runs_root: Path


def _write_text_file(path: Path, content: str | None) -> None:
    """Write text to a file as UTF-8, preserving content as captured."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if content is None:
        path.write_text("", encoding="utf-8")
    else:
        path.write_text(content, encoding="utf-8", errors="replace")


def _copytree(src: Path, dst: Path, *, ignore_names: Iterable[str]) -> None:
    """Copy a directory tree while ignoring common build/generated directories."""
    ignore = shutil.ignore_patterns(*ignore_names)
    shutil.copytree(src, dst, symlinks=False, ignore=ignore, dirs_exist_ok=False)


def _overlay_dir(src_dir: Path, dst_root: Path) -> None:
    """Overlay all files from `src_dir` onto `dst_root`, preserving relative paths."""
    if not src_dir.exists():
        return
    for path in src_dir.rglob("*"):
        if path.is_dir():
            continue
        rel = path.relative_to(src_dir)
        dst = dst_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dst)


def _remove_paths(root: Path, paths: Iterable[str]) -> None:
    """Remove a list of paths (files or directories) relative to `root` if they exist."""
    for rel in paths:
        target = root / rel
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()


def _run(
    args: list[str],
    *,
    cwd: Path,
    timeout_s: int | None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess and capture stdout/stderr for reporting."""
    return subprocess.run(
        args,
        cwd=str(cwd),
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout_s,
        check=False,
    )


def _load_benchmark(name: str) -> Benchmark:
    """Load a benchmark config by name from `benchmarks/<name>/benchmark.json`."""
    bench_dir = BENCHMARKS_DIR / name
    if not bench_dir.exists():
        raise SystemExit(f"Unknown benchmark '{name}'. Expected directory: {bench_dir}")

    cfg_path = bench_dir / "benchmark.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    return Benchmark(
        name=cfg["name"],
        spec_path=bench_dir / cfg["spec_path"],
        public_overrides_dir=bench_dir / cfg["public_overrides_dir"],
        private_oracle_dir=bench_dir / cfg["private_oracle_dir"],
        remove_paths=tuple(cfg.get("remove_paths", [])),
        score_command=tuple(cfg["score_command"]),
    )


def _load_repo_defaults(config_path: Path) -> RepoDefaults:
    """Load repo defaults from `evals.toml`."""
    raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    defaults = raw.get("defaults", {})
    paths = raw.get("paths", {})

    template = Path(defaults.get("template", "../project-template"))
    if not template.is_absolute():
        template = (REPO_ROOT / template).resolve()

    runs_root = Path(paths.get("runs_root", ".tmp/runs"))
    if not runs_root.is_absolute():
        runs_root = (REPO_ROOT / runs_root).resolve()

    return RepoDefaults(
        template=template,
        benchmark=str(defaults.get("benchmark", "counter_contract")),
        runs=int(defaults.get("runs", 1)),
        agent_timeout_s=int(defaults.get("agent_timeout_s", 20 * 60)),
        score_timeout_s=int(defaults.get("score_timeout_s", 20 * 60)),
        keep_workdirs=bool(defaults.get("keep_workdirs", False)),
        runs_root=runs_root,
    )


def _run_codex(*, cwd: Path, prompt: str, model: str | None, timeout_s: int) -> dict:
    """Run `codex exec` non-interactively in `cwd` and return captured outputs."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    last_message_path = cwd / ".codex_last_message.txt"

    cmd = [
        "codex",
        "exec",
        "--dangerously-bypass-approvals-and-sandbox",
        "--sandbox",
        "workspace-write",
        "--skip-git-repo-check",
        "--ephemeral",
        "--output-last-message",
        str(last_message_path),
        "-C",
        str(cwd),
        prompt,
    ]
    if model:
        cmd[3:3] = ["--model", model]

    proc = _run(cmd, cwd=cwd, timeout_s=timeout_s)

    last_message = None
    if last_message_path.exists():
        last_message = last_message_path.read_text(encoding="utf-8", errors="replace")

    return {
        "cmd": cmd,
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "last_message": last_message,
    }


def run_one(
    *,
    benchmark: Benchmark,
    template_path: Path,
    runs_root: Path,
    model: str | None,
    agent_timeout_s: int,
    score_timeout_s: int,
    keep_workdirs: bool,
) -> dict:
    """Execute a single agent run for `benchmark` and score it with the private oracle."""
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    work_root = runs_root / benchmark.name / run_id
    agent_ws = work_root / "agent_ws"
    eval_ws = work_root / "eval_ws"
    result_root = RESULTS_DIR / benchmark.name / run_id
    work_root.mkdir(parents=True, exist_ok=True)
    result_root.mkdir(parents=True, exist_ok=True)

    # 1) Create agent workspace from template
    _copytree(
        template_path,
        agent_ws,
        ignore_names=(
            ".git",
            "target",
            "**/target",
        ),
    )

    # 2) Apply public benchmark changes (what the agent is allowed to see)
    _remove_paths(agent_ws, benchmark.remove_paths)
    _overlay_dir(benchmark.public_overrides_dir, agent_ws)

    prompt = benchmark.spec_path.read_text(encoding="utf-8")
    agent_result = _run_codex(
        cwd=agent_ws, prompt=prompt, model=model, timeout_s=agent_timeout_s
    )

    # 3) Create eval workspace and overlay private oracle files
    _copytree(
        agent_ws,
        eval_ws,
        ignore_names=(
            ".git",
            "target",
            "**/target",
            ".codex_last_message.txt",
        ),
    )
    _overlay_dir(benchmark.private_oracle_dir, eval_ws)

    score_proc = _run(
        list(benchmark.score_command),
        cwd=eval_ws,
        timeout_s=score_timeout_s,
        env=os.environ.copy(),
    )

    passed = score_proc.returncode == 0

    # Persist large logs in separate text files so the JSON stays readable.
    agent_stdout_path = result_root / "agent.stdout.txt"
    agent_stderr_path = result_root / "agent.stderr.txt"
    agent_last_message_path = result_root / "agent.last_message.txt"
    score_stdout_path = result_root / "score.stdout.txt"
    score_stderr_path = result_root / "score.stderr.txt"

    _write_text_file(agent_stdout_path, agent_result.get("stdout"))
    _write_text_file(agent_stderr_path, agent_result.get("stderr"))
    _write_text_file(agent_last_message_path, agent_result.get("last_message"))
    _write_text_file(score_stdout_path, score_proc.stdout)
    _write_text_file(score_stderr_path, score_proc.stderr)

    result = {
        "benchmark": benchmark.name,
        "run_id": run_id,
        "work_root": str(work_root),
        "result_root": str(result_root),
        "agent": agent_result,
        "score": {
            "cmd": list(benchmark.score_command),
            "exit_code": score_proc.returncode,
            "passed": passed,
        },
    }

    # Replace huge inline fields with file references.
    result["agent"] = {
        "cmd": agent_result["cmd"],
        "exit_code": agent_result["exit_code"],
        "stdout_path": str(agent_stdout_path),
        "stderr_path": str(agent_stderr_path),
        "last_message_path": str(agent_last_message_path),
    }
    result["score"]["stdout_path"] = str(score_stdout_path)
    result["score"]["stderr_path"] = str(score_stderr_path)

    # Keep workdirs when requested, or when the run failed (to aid debugging).
    keep_for_debug = keep_workdirs or (agent_result["exit_code"] != 0) or (not passed)
    if not keep_for_debug:
        shutil.rmtree(work_root, ignore_errors=True)
        result["work_root"] = None
    else:
        # Convenience pointer to the last kept run.
        last_link = runs_root / "last"
        try:
            if last_link.is_symlink() or last_link.exists():
                last_link.unlink()
            last_link.parent.mkdir(parents=True, exist_ok=True)
            last_link.symlink_to(work_root)
        except OSError:
            # Best-effort: if symlinks aren't available, don't fail the run.
            pass

    return result


def main(argv: list[str]) -> int:
    """CLI entrypoint for running one or more benchmark runs."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        type=Path,
        default=REPO_ROOT / "evals.toml",
        help="Path to repo config (default: ./evals.toml)",
    )
    parser.add_argument(
        "--template",
        type=Path,
        default=None,
        help="Path to the user project template (default: from evals.toml)",
    )
    parser.add_argument("--benchmark", default=None, help="Benchmark name under benchmarks/")
    parser.add_argument("--runs", type=int, default=None)
    parser.add_argument("--model", default=None, help="Codex model override")
    parser.add_argument("--agent-timeout-s", type=int, default=None)
    parser.add_argument("--score-timeout-s", type=int, default=None)
    parser.add_argument(
        "--keep-workdirs",
        default=None,
        action=argparse.BooleanOptionalAction,
        help="Keep temporary workdirs for debugging (default: from evals.toml)",
    )
    parser.add_argument(
        "--runs-root",
        type=Path,
        default=None,
        help="Where to create temporary workspaces (default: from evals.toml)",
    )
    args = parser.parse_args(argv)

    if not args.config.exists():
        raise SystemExit(f"Missing config file: {args.config}")
    repo_defaults = _load_repo_defaults(args.config)

    template_path = args.template or repo_defaults.template
    benchmark_name = args.benchmark or repo_defaults.benchmark
    runs = args.runs if args.runs is not None else repo_defaults.runs
    agent_timeout_s = (
        args.agent_timeout_s
        if args.agent_timeout_s is not None
        else repo_defaults.agent_timeout_s
    )
    score_timeout_s = (
        args.score_timeout_s
        if args.score_timeout_s is not None
        else repo_defaults.score_timeout_s
    )
    keep_workdirs = (
        args.keep_workdirs
        if args.keep_workdirs is not None
        else repo_defaults.keep_workdirs
    )
    runs_root = args.runs_root or repo_defaults.runs_root

    if not template_path.exists():
        raise SystemExit(f"Template path does not exist: {template_path}")

    benchmark = _load_benchmark(benchmark_name)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    all_results: list[dict] = []
    for _ in range(runs):
        all_results.append(
            run_one(
                benchmark=benchmark,
                template_path=template_path,
                runs_root=runs_root,
                model=args.model,
                agent_timeout_s=agent_timeout_s,
                score_timeout_s=score_timeout_s,
                keep_workdirs=keep_workdirs,
            )
        )

    out_path = RESULTS_DIR / f"{benchmark.name}.json"
    out_path.write_text(json.dumps(all_results, indent=2, sort_keys=True), encoding="utf-8")

    passed = sum(1 for r in all_results if r["score"]["passed"])
    print(f"{benchmark.name}: {passed}/{len(all_results)} runs passed; results: {out_path}")
    return 0 if passed == len(all_results) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
