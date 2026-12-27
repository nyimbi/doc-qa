"""Ideas 1 to 10, and the promises that keep them optional."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
import docs_qa as dq  # noqa: E402
import docsqa_ext  # noqa: E402
from docsqa_ext import truth  # noqa: E402


def qa(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
	return subprocess.run([sys.executable, str(REPO / "docs_qa.py"), "--root", str(root), *args],
		capture_output=True, text=True)


class TempCase(unittest.TestCase):
	"""A test with a root directory of its own, cleaned up afterwards."""

	def setUp(self) -> None:
		self.tmp = tempfile.TemporaryDirectory()
		self.root = Path(self.tmp.name).resolve()

	def tearDown(self) -> None:
		self.tmp.cleanup()

	def write(self, name: str, body: str) -> Path:
		path = self.root / name
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_text(body, encoding="utf-8")
		return path

	def rules(self, *args: str) -> list[str]:
		return [f["rule"] for f in json.loads(qa(self.root, "--json", *args).stdout)["findings"]]


class Optional(TempCase):

	def test_every_optional_rule_has_a_working_canary(self):
		failures, count = docsqa_ext.canary()
		self.assertEqual(failures, [])
		self.assertGreaterEqual(count, 13)

	def test_default_run_imports_nothing_optional(self):
		self.write("README.md", "# T\n\nSee `gone.py`.\n")
		code = f"import sys; sys.path.insert(0, {str(REPO)!r}); import docs_qa; docs_qa.main(['--root', {str(self.root)!r}]); " \
			"print(any(m.startswith('docsqa_ext') for m in sys.modules))"
		out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout
		self.assertEqual(out.strip().split("\n")[-1], "False")
		self.assertEqual(self.rules(), [])
		self.assertEqual(self.rules("--check", "refs"), ["REF001"])

	def test_config_enables_and_ignore_directives_apply(self):
		self.write(".docs-qa.toml", 'enable = ["refs"]\n')
		self.write("README.md", "# T\n\nSee `gone.py`.\n\n<!-- docs-qa: ignore REF001 -->\nSee `other.py`.\n")
		self.assertEqual(self.rules(), ["REF001"])
		self.assertEqual(self.rules("--check-ignores"), ["REF001"])

	def test_an_ignore_for_a_disabled_check_is_not_unused(self):
		self.write("README.md", "# T\n\n<!-- docs-qa: ignore REF001 -->\nSee `gone.py`.\n")
		self.assertEqual(self.rules("--check-ignores"), [])

	def test_commands_need_allow_exec(self):
		marker = self.root / "ran"
		self.write("README.md", f"# T\n\n<!-- docs-qa: value cmd=\"touch {marker}; echo 1\" -->\n1 thing.\n")
		refused = qa(self.root, "--check", "values")
		self.assertEqual(refused.returncode, 2)
		self.assertIn("--allow-exec", refused.stderr)
		self.write(".docs-qa.toml", 'enable = ["values", "examples", "cli"]\n')
		self.assertEqual(self.rules(), ["CFG001"] * 3)
		self.assertFalse(marker.exists())

	def test_unknown_check_is_a_usage_error(self):
		self.write("README.md", "# T\n")
		self.assertEqual(qa(self.root, "--check", "nonsense").returncode, 2)

	def test_console_examples_and_ellipsis(self):
		self.assertTrue(truth.output_matches("a\n...\nd", "a\nb\nc\nd\n"))
		self.assertFalse(truth.output_matches("a\n...\nd", "a\nb\n"))
		doc = dq.parse_document(self.root / "a.md", self.root,
			"# T\n\n```console docs-qa:run\n$ echo one\none\n$ echo two\ntwo\n```\n")
		self.assertEqual([e[2:] for e in truth.examples_of(doc)], [("echo one", "one"), ("echo two", "two")])

	def test_failing_example_is_reported(self):
		self.write("README.md", "# T\n\n```bash docs-qa:run\nexit 3\n```\n")
		self.assertEqual(self.rules("--check", "examples", "--allow-exec"), ["EX001"])

	def test_cli_reads_flags_after_the_program_only(self):
		args = list(truth.invocations("x --a | tool sub --b=1 && other --c", "tool", "python3 tool.py"))
		self.assertEqual(args, [["sub", "--b=1"]])
		args = list(truth.invocations("python3 tool.py --d", "tool", "python3 tool.py"))
		self.assertEqual(args, [["--d"]])

	def test_checks_report_only_named_files(self):
		self.write("a.md", "# A\n\nSee `gone.py`.\n")
		self.write("b.md", "# B\n\nSee `lost.py`.\n")
		self.assertEqual(len(self.rules("--check", "refs", str(self.root / "a.md"))), 1)

	def test_quote_with_ellipsis(self):
		self.assertTrue(truth.quoted_in("The cache ... every five seconds.", "The cache is flushed every five seconds."))
		self.assertFalse(truth.quoted_in("every five ... The cache", "The cache is flushed every five seconds."))


if __name__ == "__main__":
	unittest.main()
