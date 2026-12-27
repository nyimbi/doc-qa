"""Idea 30: the prose rules on text that lives outside Markdown.

Each file becomes a Markdown page with the same line numbers, holding only its
prose, so the core rules report the right line without knowing the language.
"""

from __future__ import annotations

import argparse
import ast
import io
import json
import re
import sys
import tokenize
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import docs_qa as dq

from . import Project, UsageError, check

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
				parts = arg.values if isinstance(arg, ast.JoinedStr) else [arg]
				message = "".join(str(part.value) if isinstance(part, ast.Constant) else "X" for part in parts)
				if any(isinstance(part, ast.Constant) and isinstance(part.value, str) for part in parts):
					out[arg.lineno] = " ".join(message.split())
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


# a call or statement whose string argument a person will read as an error
RAISES = (r"(?:\bthrow\s+new\s+[\w.:]*|\bnew\s+\w*(?:Error|Exception)|\berrors\.New|\bfmt\.Errorf|\bpanic!?|\blog\.Fatalf?"
	r"|\bconsole\.(?:error|warn)|\beprintln!|\b(?:anyhow|bail)!|\bfatalError|\bdie|\braise(?:\s+[\w:]+\s*,|\s+[\w:]+\.new)?)"
	r"\s*\(?\s*(?P<message>\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)")
SHELL_ERROR = r"(?m)^[^#\n]*\b(?:echo|printf)\s+(?P<message>\"(?:\\.|[^\"\\\n])*\"|'[^'\n]*')[^\n]*>&2"


def error_strings(text: str, pattern: str) -> dict[int, str]:
	return {text.count("\n", 0, match.start("message")) + 1: " ".join(match.group("message")[1:-1].split())
		for match in re.finditer(pattern, text)}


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
		return comment_prose(text, r"//(?P<line>[^\n]*)|/\*(?P<block>.*?)\*/") | error_strings(text, RAISES)
	messages = error_strings(text, SHELL_ERROR) if suffix == ".sh" else error_strings(text, RAISES) if suffix == ".rb" else {}
	return comment_prose(text, r"(?<![^\s])#(?!!)(?P<line>[^\n]*)") | messages


def prose_rules(cfg: dq.Config) -> list[dq.Rule]:
	return [rule for rule in dq.RULES.values()
		if rule.id.startswith(PREFIXES) and rule.id not in LAYOUT and cfg.enabled.get(rule.id) is not False]


BAD = 'def f():\n\t"""This is a testament to the team."""\n'


@check("surfaces", {"SRF001": ("warning", "a prose rule broken in a docstring, comment, error string, .mdx or .docx")},
	bad={"a.py": BAD}, good={"a.py": 'def f():\n\t"""Return nothing."""\n\treturn "testament"\n'})
def check_surfaces(project: Project) -> list[dq.Finding]:
	cfg = project.cfg
	rules = prose_rules(cfg)
	ctx = dq.Context(project.root, cfg, cfg.slop_extra, {})
	out: list[dq.Finding] = []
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


# --------------------------------------------------------------------------- pull request text


def pr_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa pr",
		description="Run the prose rules on a pull request's title and body. Reads standard input by default.")
	parser.add_argument("--file", type=Path, help="the body as a file")
	parser.add_argument("--event", type=Path, help="a CI event payload, such as $GITHUB_EVENT_PATH")
	parser.add_argument("--root", type=Path, default=Path.cwd())
	parser.add_argument("--strict", action="store_true", help="fail on warnings too")
	args = parser.parse_args(argv)
	try:
		if args.event:
			request = json.loads(args.event.read_text(encoding="utf-8")).get("pull_request")
			if not request:
				print("docs-qa pr: the event has no pull request")
				return 0
			title, body = request.get("title") or "", request.get("body") or ""
			text = f"# {title}\n\n{body}"
		else:
			text = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read()
	except (OSError, ValueError, AttributeError) as exc:
		raise UsageError(f"cannot read the pull request text: {exc}") from None
	root = args.root.resolve()
	cfg, _ = dq.load_config(root, None)
	ctx = dq.Context(root, cfg, cfg.slop_extra, {})
	doc = dq.parse_document(root / "PULL_REQUEST.md", root, text.replace("\r\n", "\n") + "\n")
	findings = [finding for rule in prose_rules(cfg) for finding in rule.fn(doc, ctx)
		if not any(finding.rule.startswith(token.rstrip("*")) for token in cfg.global_ignores)]
	for finding in sorted(findings, key=lambda f: (f.line, f.rule)):
		print(f"pull request:{finding.line} {finding.severity} {finding.rule} {finding.message}")
	errors = sum(finding.severity == "error" for finding in findings)
	print(f"docs-qa pr: {errors} errors, {len(findings) - errors} warnings")
	return 1 if errors or (args.strict and findings) else 0
