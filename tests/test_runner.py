import json
import tempfile
import unittest
from pathlib import Path


class RunnerTests(unittest.TestCase):
    def test_benchmark_config_is_valid_json(self) -> None:
        cfg_path = Path("benchmarks/counter_contract/benchmark.json")
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertEqual(cfg["name"], "counter_contract")
        self.assertIn("score_command", cfg)

    def test_repo_defaults_config_is_loadable(self) -> None:
        from tools.run_evals import _load_repo_defaults

        defaults = _load_repo_defaults(Path("evals.toml"))
        self.assertEqual(defaults.benchmark, "counter_contract")
        self.assertGreaterEqual(defaults.runs, 1)
        self.assertIsInstance(defaults.keep_workdirs, bool)
        self.assertIsInstance(defaults.stream, bool)

    def test_overlay_and_remove_helpers_smoke(self) -> None:
        from tools.run_evals import _overlay_dir, _remove_paths

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a" / "b").mkdir(parents=True)
            (root / "a" / "b" / "x.txt").write_text("x", encoding="utf-8")

            overlay_src = root / "overlay"
            (overlay_src / "a" / "b").mkdir(parents=True)
            (overlay_src / "a" / "b" / "y.txt").write_text("y", encoding="utf-8")

            _overlay_dir(overlay_src, root)
            self.assertTrue((root / "a" / "b" / "y.txt").exists())

            _remove_paths(root, ["a/b/x.txt"])
            self.assertFalse((root / "a" / "b" / "x.txt").exists())


if __name__ == "__main__":
    unittest.main()
