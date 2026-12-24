"""Catalog-driven tier validation, via dry-runs only."""
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
CLAUDE = SCRIPTS / "run-claude.sh"


def run_claude(*args, prompt="task"):
    with tempfile.TemporaryDirectory() as cwd:
        return subprocess.run(["sh", str(CLAUDE), "--cwd", cwd, "--lane", "A", "--dry-run", *args],
                              input=prompt, text=True, capture_output=True)


class ClaudeCatalogTests(unittest.TestCase):
    def test_recorded_model_and_effort_pass(self):
        r = run_claude("--model", "claude-opus-5-5", "--effort", "medium", "--speed", "standard")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('{"fastMode":false}', r.stdout)

    def test_fast_on_supported_opus(self):
        r = run_claude("--model", "claude-opus-5-5", "--effort", "high", "--speed", "fast")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('{"fastMode":true}', r.stdout)

    def test_fast_refused_where_unsupported(self):
        r = run_claude("--model", "claude-sonnet-5", "--effort", "high", "--speed", "fast")
        self.assertEqual(r.returncode, 2)
        self.assertIn("not supported", r.stderr)

    def test_unrecorded_model_says_record_it(self):
        r = run_claude("--model", "claude-opus-9", "--effort", "high", "--speed", "standard")
        self.assertEqual(r.returncode, 2)
        self.assertIn("not recorded", r.stderr)

    def test_unrecorded_effort_is_refused(self):
        r = run_claude("--model", "claude-sonnet-5", "--effort", "ultra", "--speed", "standard")
        self.assertEqual(r.returncode, 2)
        self.assertIn("does not accept effort", r.stderr)


if __name__ == "__main__":
    unittest.main()
