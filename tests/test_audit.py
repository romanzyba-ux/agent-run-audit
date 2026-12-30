import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
def row(run_id, task_id="a", strategy="direct", **values):
    return dict(run_id=run_id, task_id=task_id, strategy=strategy,
                status="success", **values)

def run(rows, *args):
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "runs.jsonl"
        path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        return subprocess.run([sys.executable, "-m", "agent_run_audit", str(path), *args],
                              cwd=ROOT, capture_output=True, text=True)

class AuditTests(unittest.TestCase):
    def test_matched_task_excludes_unmatched_from_comparison(self):
        r = run([row("1", duration_s=10), row("2", strategy="team", duration_s=20),
                 row("3", task_id="extra", duration_s=1000)])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Matched tasks: 1 of 2", r.stdout)
        self.assertIn("| a | direct | 1 | 1 | 10 (1/1)", r.stdout)
        self.assertIn("| a | team | 1 | 1 | 20 (1/1)", r.stdout)
        self.assertNotIn("| extra |", r.stdout)

    def test_unknown_cost_preserved_and_success_separate(self):
        rows = [row("1", cost_usd=0, quality=0.8), row("2")]
        rows[1]["status"] = "failed"
        r = run(rows)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| direct | 2 | 1 |", r.stdout)
        self.assertIn("0 (1/2)", r.stdout)
        self.assertIn("0.8 (1/2)", r.stdout)

    def test_duplicate_run_id_is_rejected(self):
        r = run([row("1"), row("1")])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("duplicate run_id", r.stderr)
        self.assertEqual(r.stdout, "")

    def test_invalid_values_rejected(self):
        for bad in [-1, "10", True, float("nan"), float("inf")]:
            with self.subTest(bad=bad):
                r = run([row("1", duration_s=bad)])
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("line 1", r.stderr)

    def test_fractional_tokens_rejected(self):
        r = run([row("1", tokens=3.5)])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("tokens", r.stderr)

    def test_quality_must_be_in_range(self):
        r = run([row("1", quality=1.1)])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("quality", r.stderr)

    def test_no_matching_tasks(self):
        r = run([row("1"), row("2", task_id="b", strategy="team")])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Matched tasks: 0 of 2", r.stdout)
        self.assertIn("No matched tasks", r.stdout)

    def test_escaped_labels(self):
        r = run([row("1", task_id="a|b", strategy="<script>")])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("<script>", r.stdout)
        self.assertIn("a&#124;b", r.stdout)

    def test_empty_input_is_rejected(self):
        r = run([])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no runs", r.stderr)

if __name__ == "__main__":
    unittest.main()
