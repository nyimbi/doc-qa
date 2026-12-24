"""Idea 30: the prose rules on text that lives outside Markdown.

Each file becomes a Markdown page with the same line numbers, holding only its
prose, so the core rules report the right line without knowing the language.
"""

from __future__ import annotations

import ast
import io
import re
import tokenize
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import docs_qa as dq

from . import Project, check

PREFIXES = ("SLOP", "TY")
LAYOUT = {"TY005", "TY008", "TY009"}  # they would judge the virtual page, not the file
SLASH = {".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".c", ".h", ".cpp", ".hpp", ".cs", ".swift", ".kt"}
HASH = {".sh", ".rb", ".toml", ".yaml", ".yml"}
SUFFIXES = {".py", ".mdx", ".docx", *SLASH, *HASH}
LIMIT = 2_000_000
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
STRINGS = r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`'


def python_prose(text: str) -> dict[int, str]:
	"""Comments, docstrings and the messages of raised errors."""
	out: dict[int, str] = {}
	try:
		tree = ast.parse(text)
		tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
	except (SyntaxError, ValueError, tokenize.TokenError):
		return out
	for token in tokens:
		if token.type == tokenize.COMMENT and not token.string.startswith("#!"):
			out[token.start[0]] = token.string.lstrip("#").strip()
	for node in ast.walk(tree):
		if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
			body = node.body
			if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
					and isinstance(body[0].value.value, str):
				for offset, line in enumerate(body[0].value.value.split("\n")):
					out[body[0].lineno + offset] = line.strip()
		elif isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
			for arg in node.exc.args:
				if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
					out[arg.lineno] = " ".join(arg.value.split())
	return out


def comment_prose(text: str, pattern: str) -> dict[int, str]:
	out: dict[int, str] = {}
	# strings are matched first so that "http://x" is not read as a comment
	for match in re.finditer(f"(?P<string>{STRINGS})|{pattern}", text, re.S):
		body = next((value for name, value in match.groupdict().items() if name != "string" and value is not None), None)
		if body is None:
			continue
		start = text.count("\n", 0, match.start()) + 1
		for offset, line in enumerate(body.split("\n")):
			line = re.sub(r"^\s*\*+\s?", "", line).strip()
			if line:
				out[start + offset] = line
	return out


def mdx_prose(text: str) -> dict[int, str]:
	out = {}
	for number, line in enumerate(text.split("\n"), 1):
		if not line.startswith(("import ", "export ")):
			out[number] = re.sub(r"</?[A-Za-z][^<>]*>|\{[^{}]*\}", "", line)
	return out


def docx_prose(path: Path) -> dict[int, str]:
	"""One line per paragraph; the line number is the paragraph number."""
	try:
		with zipfile.ZipFile(path) as archive:
			if archive.getinfo("word/document.xml").file_size > 10 * LIMIT:
				return {}
			data = archive.read("word/document.xml")
		if b"<!DOCTYPE" in data:  # a real document has none; entity expansion needs one
			return {}
		root = ElementTree.fromstring(data)
	except (OSError, KeyError, zipfile.BadZipFile, ElementTree.ParseError):
		return {}
	out = {}
	for number, paragraph in enumerate(root.iter(f"{WORD}p"), 1):
		out[number * 2 - 1] = "".join(node.text or "" for node in paragraph.iter(f"{WORD}t"))
	return out


def extract(path: Path) -> dict[int, str]:
	suffix = path.suffix.lower()
	if suffix == ".docx":
		return docx_prose(path)
	try:
		if path.stat().st_size > LIMIT:
			return {}
		text = path.read_text(encoding="utf-8")
	except (OSError, UnicodeDecodeError):
		return {}
	if suffix == ".py":
		return python_prose(text)
	if suffix == ".mdx":
		return mdx_prose(text)
	if suffix in SLASH:
		return comment_prose(text, r"//(?P<line>[^\n]*)|/\*(?P<block>.*?)\*/")
	return comment_prose(text, r"(?<![^\s])#(?!!)(?P<line>[^\n]*)")


BAD = 'def f():\n\t"""This is a testament to the team."""\n'


@check("surfaces", {"SRF001": ("warning", "a prose rule broken in a docstring, comment, error string, .mdx or .docx")},
	bad={"a.py": BAD}, good={"a.py": 'def f():\n\t"""Return nothing."""\n\treturn "testament"\n'})
def check_surfaces(project: Project) -> list:
	cfg = project.cfg
	rules = [rule for rule in dq.RULES.values() if rule.id.startswith(PREFIXES) and rule.id not in LAYOUT and cfg.enabled.get(rule.id) is not False]
	ctx = dq.Context(project.root, cfg, cfg.slop_extra, {})
	out = []
	for path in project.files:
		if path.suffix.lower() not in SUFFIXES or (project.targets is not None and path.resolve() not in project.targets):
			continue
		if dq.is_excluded(dq.rel_path(path, project.root), cfg.excludes):
			continue
		prose = extract(path)
		if not prose:
			continue
		page = "\n".join(prose.get(number, "") for number in range(1, max(prose) + 1))
		doc = dq.parse_document(path, project.root, page + "\n")
		for rule in rules:
			for finding in rule.fn(doc, ctx):
				if any(finding.rule.startswith(token.rstrip("*")) for token in cfg.global_ignores):
					continue
				line = (finding.line + 1) // 2 if path.suffix.lower() == ".docx" else finding.line
				out.append(project.finding("SRF001", path, line, f"{finding.rule}: {finding.message}", finding.col))
	return out
