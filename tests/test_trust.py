"""Ideas 25 to 28."""

import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))
import test_reader as shared  # noqa: E402
from docsqa_ext import trust  # noqa: E402
from test_reader import run  # noqa: E402


class Trust(unittest.TestCase):
	setUp = shared.Reader.setUp
	tearDown = shared.Reader.tearDown
	write = shared.Reader.write

	def test_wilson_interval(self):
		low, high = trust.wilson(9, 10)
		self.assertAlmostEqual(low, 0.596, places=3)
		self.assertAlmostEqual(high, 0.982, places=3)
		self.assertEqual(trust.wilson(0, 0), (0.0, 1.0))

	def test_label_then_precision_then_explain(self):
		self.write("a.md", "# A\n\nWe leverage it.\n\nThey leverage it too.\n")
		with mock.patch("sys.stdin", io.StringIO("y\nn\n")):  # stdin is the person at the keyboard
			status, out = run("label", "--root", str(self.root))
		self.assertEqual(status, 0, out)
		labels = self.root / trust.LABELS_FILE
		rows = [json.loads(line) for line in labels.read_text().splitlines()]
		self.assertEqual([row["label"] for row in rows], [True, False], out)
		rule = rows[0]["rule"]
		table = self.root / trust.PRECISION_FILE
		status, out = run("precision", str(labels), "-o", str(table))
		self.assertIn("1/2", out)
		_, out = run("--explain", rule, "--root", str(self.root))
		self.assertIn("50% of 2 labelled", out)

	def test_demote_lowers_only_weak_rules(self):
		self.write("a.md", "# A\n\n[x](gone.md)\n")
		self.assertEqual(run("--root", str(self.root))[0], 1)
		table = self.write("p.json", json.dumps({"LINK001": {"labelled": 20, "precision": 0.1, "low": 0.02, "high": 0.3}}))
		_, out = run("--root", str(self.root), "--format", "json")
		rule = json.loads(out[:out.rfind("}") + 1])["findings"][0]["rule"]
		table.write_text(json.dumps({rule: {"labelled": 20, "precision": 0.1, "low": 0.02, "high": 0.3}}))
		status, out = run("--root", str(self.root), "--demote", str(table), "--strict")
		self.assertEqual(status, 0, out)

	def test_scores_and_ratchet(self):
		page = self.write("a.md", "# A\n\nThe job runs.\n")
		status, out = run("--root", str(self.root), "--scores", "--ratchet", "r.json")
		self.assertEqual(status, 0, out)
		self.assertIn("style      100", out)
		page.write_text("# A\n\nWe leverage it.\n")
		status, out = run("--root", str(self.root), "--ratchet", "r.json")
		self.assertEqual(status, 1)
		self.assertIn("style fell from 100", out)
		self.assertEqual(json.loads((self.root / "r.json").read_text())["a.md"]["style"], 100)

	def test_explain_optional_rule(self):
		status, out = run("--explain", "EX001", "--root", str(self.root))
		self.assertEqual(status, 0)
		self.assertIn("--allow-exec", out)


if __name__ == "__main__":
	unittest.main()
