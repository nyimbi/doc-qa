"""Ideas 29 and 30."""

import io
import json
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))
import test_reader as shared  # noqa: E402
from docsqa_ext import serve, surfaces  # noqa: E402
from test_reader import run  # noqa: E402

BAD = "# A\n\nThis is a testament to the team.\n"


def talk(tool: str, root: Path, data: bytes) -> subprocess.CompletedProcess[bytes]:
	return subprocess.run([sys.executable, str(REPO / "docs_qa.py"), tool, "--root", str(root)],
		input=data, capture_output=True, timeout=30)


class Serve(shared.TempCase):

	def test_mcp_session(self):
		requests: list[dict[str, Any]] = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
			{"jsonrpc": "2.0", "method": "notifications/initialized"},
			{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "check_text", "arguments": {"text": BAD}}},
			{"jsonrpc": "2.0", "id": 3, "method": "tools/call",
				"params": {"name": "check_file", "arguments": {"path": "../secret.md"}}}]
		result = talk("mcp", self.root, "".join(json.dumps(r) + "\n" for r in requests).encode())
		replies = [json.loads(line) for line in result.stdout.splitlines()]
		self.assertEqual([r["id"] for r in replies], [1, 2, 3], result.stderr)
		self.assertIn("SLOP001", replies[1]["result"]["content"][0]["text"])
		self.assertTrue(replies[2]["result"]["isError"])

	def test_lsp_session(self):
		stream = io.BytesIO()
		uri = (self.root / "a.md").as_uri()
		messages: tuple[dict[str, Any], ...] = ({"id": 1, "method": "initialize", "params": {}},
			{"method": "textDocument/didOpen", "params": {"textDocument": {"uri": uri, "text": BAD}}},
			{"id": 2, "method": "shutdown"}, {"method": "exit"})
		for message in messages:
			serve.send(stream, message)
		result = talk("lsp", self.root, stream.getvalue())
		self.assertEqual(result.returncode, 0, result.stderr)
		replies = list(serve.frames(io.BytesIO(result.stdout)))
		self.assertEqual(replies[1]["params"]["diagnostics"][0]["range"]["start"]["line"], 2)

	def test_hook_returns_errors_to_the_agent(self):
		page = self.write("a.md", BAD)
		event = json.dumps({"cwd": str(self.root), "tool_input": {"file_path": str(page)}}).encode()
		result = talk("hook", self.root, event)
		self.assertEqual(result.returncode, 2, result.stderr)
		self.assertIn(b"SLOP001", result.stderr)
		self.assertEqual(talk("hook", self.root, b"{}").returncode, 0)

	def test_surfaces_report_the_right_line(self):
		self.write("a.py", 'x = 1\n# This is a testament to the team.\nurl = "http://x # not a testament"\n')
		self.write("b.ts", 'const u = "// a testament to x";\n/**\n * This is a testament to the team.\n */\n')
		self.write("c.mdx", "import X from 'y'\n\n<Note>This is a testament to the team.</Note>\n")
		with zipfile.ZipFile(self.root / "d.docx", "w") as archive:
			w = surfaces.WORD.strip("{}")
			archive.writestr("word/document.xml",
				f'<w:document xmlns:w="{w}"><w:body><w:p><w:r><w:t>Fine.</w:t></w:r></w:p>'
				"<w:p><w:r><w:t>This is a testament to the team.</w:t></w:r></w:p></w:body></w:document>")
		status, out = run("--root", str(self.root), "--surfaces")
		for expected in ("a.py:2:", "b.ts:3:", "c.mdx:3:", "d.docx:2:"):
			self.assertIn(expected, out)
		self.assertNotIn("a.py:3", out)
		self.assertNotIn("b.ts:1", out)
		status, out = run("--root", str(self.root), str(self.root / "a.py"), "--surfaces")
		self.assertIn("a.py:2:", out)
		self.assertNotIn("b.ts", out)
		status, out = run("--root", str(self.root), str(self.root), "--surfaces")
		self.assertIn("b.ts:3:", out)


if __name__ == "__main__":
	unittest.main()
