"""Ideas 19 to 24."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))
from docsqa_ext import writing  # noqa: E402
import test_reader as shared
from test_reader import fake_model, run  # noqa: E402

OLD = "# T\n\nWe delve into the cache. It may hold 500 rows from Postgres, not more, see [docs](a.md).\n"


class Writing(unittest.TestCase):
	setUp = shared.Reader.setUp
	tearDown = shared.Reader.tearDown
	write = shared.Reader.write

	def test_reflow_loses_nothing(self):
		self.assertEqual(writing.compare(OLD, OLD.replace("500 rows", "500\nrows")), ([], []))

	def test_lost_facts_fail_verify(self):
		old = self.write("old.md", OLD)
		new = self.write("new.md", "# T\n\nWe explore the cache. It holds many rows.\n")
		status, out = run("verify", str(old), str(new), "--json")
		self.assertEqual(status, 1)
		report = json.loads(out)
		text = " ".join(report["lost"])
		for part in ("500", "not", "a.md", "Postgres"):
			self.assertIn(part, text)
		self.assertIn("swapped 'delve' for the stock synonym 'explore'", report["warnings"])
		self.assertIn("removed the caveat 'may'", report["warnings"])

	def test_agent_format_names_what_to_keep(self):
		self.write("a.md", "# A\n\nWe leverage 3 caches.\n")
		_, out = run("--root", str(self.root), "--format", "agent")
		items = json.loads(out[:out.rfind("]") + 1])
		self.assertEqual(items[0]["text"], "We leverage 3 caches.")
		self.assertIn("3", items[0]["preserve"])

	def test_rewrite_keeps_only_verified_changes(self):
		page = self.write("a.md", "# A\n\nWe leverage 3 caches.\n\nWe leverage 4 queues.\n")

		def reply(body):
			return "We use 3 caches." if "3 caches" in body["messages"][1]["content"] else "We use queues."

		with fake_model(reply) as (url, _):
			status, out = run("rewrite", str(page), "--root", str(self.root), "--endpoint", url, "--model", "m", "--write")
		self.assertEqual(status, 0, out)
		self.assertEqual(page.read_text(), "# A\n\nWe use 3 caches.\n\nWe leverage 4 queues.\n")
		self.assertIn("1 accepted, 1 rejected", out)

	def test_learn_voice_then_check(self):
		for n in range(3):
			self.write(f"h{n}.md", "# H\n\n" + "The job runs at night and writes one file. " * 12 + "\n")
		status, out = run("learn-voice", str(self.root), "--root", str(self.root))
		self.assertEqual(status, 0, out)
		self.assertTrue((self.root / writing.PROFILE).is_file())

	def test_learn_edits_from_history(self):
		def git(*args):
			subprocess.run(["git", "-C", str(self.root), "-c", "user.name=c", "-c", "user.email=c@example.invalid",
				"-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

		git("init", "-q")
		for n in range(3):
			page = self.write(f"p{n}.md", "# P\n\nAt the end of the day the job runs.\n")
			git("add", page.name)
			git("commit", "-qm", "draft")
			page.write_text("# P\n\nThe job runs.\n")
			git("add", page.name)
			git("commit", "-qm", "edit")
		status, out = run("learn-edits", "--root", str(self.root))
		self.assertEqual(status, 0, out)
		self.assertIn("end of the", out)


if __name__ == "__main__":
	unittest.main()
