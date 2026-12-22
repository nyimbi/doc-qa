"""Seeded robustness tests: the parser and fixes never crash, and fixes are idempotent."""

import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import docs_qa as dq  # noqa: E402

FRAGMENTS = [
	"# Title\n", "## Section\n", "### Deeper\n", "Plain sentence with a [link](target.md).\n",
	"Another sentence. Experts say it works.\n", "| A | B |\n|---|---|\n| 1 | 2 |\n",
	"```python\nprint('x')\n```\n", "```\nopen fence\n", "~~~\ncode\n~~~\n",
	"In order to start, run it.\n", "This is a testament to the team.\n",
	"Text with an em dash \u2014 and a curly \u201cquote\u201d.\n", "zero\u200bwidth and tag\U000E0041\n",
	"- item\n- **bold:** item\n", "> quoted\n", "<!-- comment -->\n", "\n",
	"---\ntitle: x\n---\n", "[ref]: https://example.com\n", "## Future outlook\n",
]


def make_doc(rng: random.Random) -> str:
	return "".join(rng.choice(FRAGMENTS) for _ in range(rng.randint(3, 25)))


def check(text: str):
	with tempfile.TemporaryDirectory() as tmp:
		root = Path(tmp)
		path = root / "doc.md"
		path.write_text(text, encoding="utf-8")
		doc = dq.parse_document(path, root, text)
		ctx = dq.Context(root, dq.Config(excludes=[]), [], {})
		ctx.docs[doc.path.resolve()] = doc
		return doc, dq.check_doc(doc, ctx)


class FuzzTest(unittest.TestCase):
	def test_random_documents_do_not_crash_and_fix_is_idempotent(self):
		for seed in range(120):
			rng = random.Random(seed)
			text = make_doc(rng)
			with self.subTest(seed=seed):
				doc, findings = check(text)
				for finding in findings:
					self.assertGreaterEqual(finding.line, 1)
					self.assertLessEqual(finding.line, max(1, len(doc.lines)))
				once, _ = dq.fix_text(doc)
				doc2 = dq.parse_document(doc.path, doc.root, once)
				twice, _ = dq.fix_text(doc2)
				self.assertEqual(once, twice)

	def test_findings_are_deterministic(self):
		for seed in range(20):
			text = make_doc(random.Random(seed))
			first = [(f.rule, f.line, f.message, f.severity) for f in check(text)[1]]
			second = [(f.rule, f.line, f.message, f.severity) for f in check(text)[1]]
			self.assertEqual(first, second)


if __name__ == "__main__":
	unittest.main()
