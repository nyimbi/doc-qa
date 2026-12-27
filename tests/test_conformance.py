"""Structural conformance tests, with an optional differential check against markdown-it."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import docs_qa as dq  # noqa: E402

try:
	from markdown_it import MarkdownIt
except ImportError:  # pragma: no cover - optional dependency
	MarkdownIt = None


def parse(text: str):
	with tempfile.TemporaryDirectory() as tmp:
		root = Path(tmp)
		path = root / "doc.md"
		path.write_text(text, encoding="utf-8")
		return dq.parse_document(path, root, text)


CASES = {
	"atx": "# One\n\n## Two ##\n\n### Three\n",
	"setext": "Title\n=====\n\nSub\n---\n\nBody.\n",
	"blockquote fence": "# T\n\n> ```python\n> x = 1\n> ```\n\nAfter.\n",
	"tilde fence": "# T\n\n~~~\ncode\n~~~\n",
	"inline code": "# T\n\nRun `[not](a-link)` then [real](target.md).\n",
	"references": "# T\n\n[one][ref] and [ref][]\n\n[ref]: https://example.com\n",
	"table": "# T\n\n| A | B \\| C |\n|---|---|\n| 1 | 2 |\n",
	"front matter": "---\ntitle: x\n---\n\n# T\n\nBody.\n",
	"html comment": "# T\n\n<!-- hidden -->\n\nBody.\n",
	"explicit id": "# T {#custom}\n\n## Same\n\n## Same\n",
}


class StructuralConformance(unittest.TestCase):
	def test_atx_and_closing_hashes(self):
		doc = parse(CASES["atx"])
		self.assertEqual([(h.level, h.title) for h in doc.headings],
			[(1, "One"), (2, "Two"), (3, "Three")])

	def test_setext(self):
		doc = parse(CASES["setext"])
		self.assertEqual([(h.level, h.title) for h in doc.headings], [(1, "Title"), (2, "Sub")])

	def test_blockquote_fence_is_code(self):
		doc = parse(CASES["blockquote fence"])
		self.assertIsNone(doc.fence_open)
		self.assertTrue(doc.masked[3])

	def test_tilde_fence(self):
		doc = parse(CASES["tilde fence"])
		self.assertIsNone(doc.fence_open)

	def test_inline_code_link_is_not_a_link(self):
		doc = parse(CASES["inline code"])
		self.assertEqual([link.target for link in doc.links], ["target.md"])

	def test_reference_links_resolve(self):
		doc = parse(CASES["references"])
		self.assertTrue(all(link.target == "https://example.com" for link in doc.links))
		self.assertEqual(len(doc.links), 2)

	def test_escaped_pipe_in_table(self):
		doc = parse(CASES["table"])
		self.assertEqual(doc.tables[0].widths, [2, 2])

	def test_front_matter_masked(self):
		doc = parse(CASES["front matter"])
		self.assertTrue(all(doc.masked[:3]))
		self.assertFalse(doc.masked[5])

	def test_html_comment_masked(self):
		doc = parse(CASES["html comment"])
		self.assertTrue(doc.masked[2])
		self.assertFalse(doc.masked[4])

	def test_explicit_and_duplicate_anchors(self):
		doc = parse(CASES["explicit id"])
		self.assertIn("custom", doc.anchors)
		self.assertIn("same", doc.anchors)
		self.assertIn("same-1", doc.anchors)


@unittest.skipUnless(MarkdownIt, "markdown-it-py is not installed")
class DifferentialConformance(unittest.TestCase):
	"""Compare heading structure with a CommonMark implementation."""

	def references(self, text: str):
		assert MarkdownIt is not None, "markdown-it-py is not installed"
		md = MarkdownIt("commonmark")
		tokens = md.parse(text)
		out = []
		for index, token in enumerate(tokens):
			if token.type == "heading_open":
				inline = tokens[index + 1]
				out.append((int(token.tag[1]), inline.content.strip()))
		return out

	def test_headings_match(self):
		for name, text in CASES.items():
			if name in ("setext", "atx"):
				with self.subTest(case=name):
					ours = [(h.level, h.title.replace(" {#custom}", "")) for h in parse(text).headings]
					theirs = self.references(text)
					self.assertEqual(ours, theirs)

	def test_fences_balanced_everywhere(self):
		for name, text in CASES.items():
			with self.subTest(case=name):
				self.assertIsNone(parse(text).fence_open)


if __name__ == "__main__":
	unittest.main()
