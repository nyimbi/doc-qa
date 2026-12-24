"""Ideas 11 to 18."""

import contextlib
import io
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
import docs_qa as dq  # noqa: E402
import docsqa_ext  # noqa: E402


@contextlib.contextmanager
def fake_model(reply):
	"""A local OpenAI-compatible server. `reply` maps the request body to the answer text."""
	seen = []

	class Handler(BaseHTTPRequestHandler):
		def do_POST(self):
			body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
			seen.append(body)
			data = json.dumps({"choices": [{"message": {"content": reply(body)}}]}).encode()
			self.send_response(200)
			self.send_header("Content-Length", str(len(data)))
			self.end_headers()
			self.wfile.write(data)

		def log_message(self, *args):
			pass

	server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
	threading.Thread(target=server.serve_forever, daemon=True).start()
	try:
		yield f"http://127.0.0.1:{server.server_port}/v1", seen
	finally:
		server.shutdown()
		server.server_close()


def run(*argv: str) -> tuple[int, str]:
	out = io.StringIO()
	with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
		status = dq.main(list(argv))
	return status, out.getvalue()


class Reader(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.root = Path(self.tmp.name).resolve()

	def tearDown(self):
		self.tmp.cleanup()

	def write(self, name: str, body: str) -> Path:
		path = self.root / name
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_text(body, encoding="utf-8")
		return path

	def findings(self, name: str) -> list[dict]:
		_, out = run("--root", str(self.root), "--check", name, "--format", "json")
		return json.loads(out[:out.rfind("}") + 1])["findings"]

	def test_canaries(self):
		self.assertEqual(docsqa_ext.canary()[0], [])

	def test_banned_synonym_from_config(self):
		self.write(".docs-qa.toml", '[glossary.terms]\nworkspace = ["project space"]\n')
		self.write("a.md", "# A\n\nOpen the project space.\n")
		self.assertEqual([f["rule"] for f in self.findings("glossary")], ["GLOSS001"])

	def test_redundancy_keeps_the_readme_copy(self):
		text = " ".join(f"word{n}" for n in range(40)) + ".\n"
		self.write("a.md", f"# A\n\n{text}")
		self.write("README.md", f"# R\n\n{text}")
		self.assertEqual([f["path"] for f in self.findings("redundancy")], ["a.md"])

	def test_reader_marks_unsupported_answers(self):
		page = self.write("a.md", "# A\n\nRun make to build it.\n")
		answers = {"answers": [{"question": "q1", "answered": True, "answer": "make", "quote": "Run make"},
			{"question": "q2", "answered": True, "answer": "x", "quote": "not in the text"}]}
		with fake_model(lambda body: "Here: " + json.dumps(answers)) as (url, seen):
			status, out = run("reader", str(page), "--endpoint", url, "--model", "m", "--json")
		self.assertEqual(status, 0)
		self.assertEqual([a["supported"] for a in json.loads(out)], [True, False])
		self.assertIn("Run make", seen[0]["messages"][1]["content"])

	def test_remote_endpoint_is_refused(self):
		page = self.write("a.md", "# A\n")
		status, out = run("reader", str(page), "--endpoint", "http://example.com/v1", "--model", "m")
		self.assertEqual(status, 2)
		self.assertIn("--allow-remote-model", out)


if __name__ == "__main__":
	unittest.main()
