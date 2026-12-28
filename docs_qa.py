#!/usr/bin/env python3
"""docs-qa: hard checks for human-facing Markdown, plus the checks only a parser can make.

Deterministic, dependency-free, and self-verifying: every rule carries a canary
document, and `--canary` proves each one still fires.

Exit codes: 0 clean (warnings allowed unless --strict), 1 findings, 2 usage,
config or internal error.

Usage:
    docs-qa --root .
    docs-qa docs README.md --strict
    docs-qa --root . --format sarif -o docs-qa.sarif
    docs-qa --root . --links --refresh
    docs-qa --root . --fix --diff
    docs-qa --list-rules
    docs-qa --canary
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Hashable
import fnmatch
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from functools import lru_cache
from http.client import HTTPMessage
from pathlib import Path
from typing import IO, Any
from urllib.parse import unquote, urlsplit

try:
	from confusables import CONFUSABLES
except ImportError:  # pragma: no cover - single-file use without the data module
	CONFUSABLES: dict[str, str] = {}

if __name__ == "__main__":
	sys.modules.setdefault("docs_qa", sys.modules[__name__])  # optional features import this module

import tomllib

VERSION = "2.10.0"
TODAY = date.today()

DEFAULT_EXCLUDES = [
	".git", ".ci-runs", ".zvec-grep", "node_modules", "vendor",
	"archive", "sources", "exports",
	".venv", "venv", ".tox", "__pycache__", ".mypy_cache",
	".pytest_cache", ".ruff_cache", "coverage", "htmlcov",
	".next", "third_party", "external",
	".uv-cache", ".cache", ".npm", ".pnpm-store", ".local",
	".claude", ".remember", ".cursor", ".codex", ".impeccable",
	".opencode", ".specstory", ".beads", ".serena", ".gemini", ".aider",
	".continue", ".plandex", ".windsurf", ".trae", ".roo", ".kiro",
	".qoder", ".augment", ".copilot", ".zed", ".void", ".pieces",
	".tabnine", ".sourcegraph", ".mcp",
]
ROOT_BUILD_DIRS = {"dist", "build", "out", "target", "bin", "obj"}
SEVERITIES = ("error", "warning", "note")


# --------------------------------------------------------------------------- model


@dataclass(frozen=True)
class Finding:
	severity: str
	rule: str
	path: Path
	line: int
	message: str
	col: int = 1
	end_line: int | None = None

	def fingerprint(self, rel: str) -> str:
		raw = f"{self.rule}\0{rel}\0{self.message}"
		return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]

	def as_dict(self, root: Path) -> dict[str, Any]:
		try:
			rel = self.path.resolve().relative_to(root).as_posix()
		except ValueError:
			rel = str(self.path)
		return {
			"rule": self.rule, "severity": self.severity, "path": rel,
			"line": self.line, "column": self.col, "message": self.message,
		}


@dataclass(frozen=True)
class Rule:
	id: str
	severity: str
	summary: str
	canary: str | None
	tags: tuple[str, ...]
	fixable: bool
	fn: Callable[[Doc, Context], list[Finding]]


RULES: dict[str, Rule] = {}


def rule(rule_id: str, severity: str, summary: str, canary: str | None,
		 tags: tuple[str, ...] = (), fixable: bool = False) -> Callable[[Callable[[Doc, Context], list[Finding]]],
		Callable[[Doc, Context], list[Finding]]]:
	def register(fn: Callable[[Doc, Context], list[Finding]]) -> Callable[[Doc, Context], list[Finding]]:
		assert rule_id not in RULES, rule_id
		RULES[rule_id] = Rule(rule_id, severity, summary, canary, tags, fixable, fn)
		return fn
	return register


@dataclass(frozen=True)
class Heading:
	line: int
	level: int
	title: str
	anchor: str
	explicit: bool = False


@dataclass(frozen=True)
class Link:
	line: int
	col: int
	text: str
	target: str
	kind: str


@dataclass
class Table:
	header_line: int
	widths: list[int]
	delimiter_width: int | None
	empty_header: list[int]


@dataclass
class Doc:
	path: Path
	root: Path
	rel: str
	text: str
	lines: list[str]
	newline: str
	masked: list[bool]
	fence_info: dict[int, str]
	headings: list[Heading]
	links: list[Link]
	definitions: dict[str, str]
	used_definitions: set[str]
	anchors: dict[str, int]
	tables: list[Table]
	front_matter: tuple[int, int] | None
	final_newline: bool
	unclosed_comment: int | None
	fence_open: int | None
	fence_start_info: str
	features: dict[Hashable, Any] = field(default_factory=dict)

	def prose(self, index: int) -> bool:
		return 0 <= index < len(self.masked) and not self.masked[index]


CODE_SPAN = re.compile(r"(`+)(.+?)\1")


def _visible(line: str) -> str:
	"""The line with inline code replaced by spaces, so rules do not read examples as prose."""
	out: list[str] = []
	pos = 0
	for match in CODE_SPAN.finditer(line):
		out.append(line[pos:match.start()])
		out.append(" " * (match.end() - match.start()))
		pos = match.end()
	out.append(line[pos:])
	return "".join(out)


@lru_cache(maxsize=2048)
def _visible_cached(line: str) -> str:
	return _visible(line)


def visible(line: str) -> str:
	return _visible_cached(line) if len(line) <= 2000 else _visible(line)


MARKUP = re.compile(r"[`*_~]")


def prose_only(line: str) -> str:
	return MARKUP.sub("", visible(line))


QUOTED = re.compile(r"\"[^\"\n]*\"|\u201c[^\u201d\n]*\u201d")


# Where a link goes is not something the author wrote as prose.
DESTINATION = re.compile(r"(?<=\])\((?:[^()\s]|\([^()\s]*\))*(?:\s+\"[^\"]*\")?\)|^\s*\[[^\]]+\]:\s*\S+"
	r"|\b(?:href|src)=\"[^\"]*\"|\bhttps?://[^\s)>\]\"]+")


def _slop_view(line: str) -> str:
	"""Prose with code, link destinations and quoted material removed: a document may discuss a slop phrase."""
	return QUOTED.sub(" ", MARKUP.sub("", DESTINATION.sub(" ", visible(line)))).lower()


@lru_cache(maxsize=2048)
def _slop_view_cached(line: str) -> str:
	return _slop_view(line)


def slop_view(line: str) -> str:
	return _slop_view_cached(line) if len(line) <= 2000 else _slop_view(line)


def slug(text: str) -> str:
	text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
	text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
	text = re.sub(r"<[^>]+>", "", text)
	text = text.replace("`", "").lower()
	chars = []
	for char in text:
		if char.isalnum() or char in " -_":
			chars.append(char)
		elif char.isspace():
			chars.append(" ")
	text = "".join(chars).strip()
	return re.sub(r"\s+", "-", text)


def split_table_row(line: str) -> list[str]:
	cells: list[str] = []
	current: list[str] = []
	in_code = False
	text = line.strip()
	if text.startswith("|"):
		text = text[1:]
	if text.endswith("|") and not text.endswith("\\|"):
		text = text[:-1]
	index = 0
	while index < len(text):
		char = text[index]
		if char == "\\" and index + 1 < len(text) and text[index + 1] == "|":
			current.append("|")
			index += 2
			continue
		if char == "`":
			in_code = not in_code
			current.append(char)
		elif char == "|" and not in_code:
			cells.append("".join(current).strip())
			current = []
		else:
			current.append(char)
		index += 1
	cells.append("".join(current).strip())
	return cells


ATX = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
ATX_CLOSED = re.compile(r"^(.*?)[ \t]+#+[ \t]*$")
SETEXT = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
DELIM = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)+\|?\s*$")
EXPLICIT_ID = re.compile(r"\s*\{#([A-Za-z0-9_.:-]+)\}\s*$")
REF_DEF = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*(\S+)(?:\s+(?:\"([^\"]*)\"|'([^']*)'))?\s*$")
HTML_ANCHOR = re.compile(r"<a\s+[^>]*(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", re.I)
HTML_BLOCK_OPEN = re.compile(r"^\s*<(pre|code|script|style|textarea)\b", re.I)
HTML_BLOCK_CLOSE = re.compile(r"</(pre|code|script|style|textarea)>", re.I)

INVISIBLE = {
	0x00AD, 0x180E, 0x200B, 0x200C, 0x200D, 0x200E, 0x200F,
	0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
	0x2060, 0x2061, 0x2062, 0x2063, 0x2064,
	0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF,
	0x034F, 0xFFF9, 0xFFFA, 0xFFFB,
	0x1BCA0, 0x1BCA1, 0x1BCA2, 0x1BCA3,
	0x1D173, 0x1D174, 0x1D175, 0x1D176, 0x1D177,
	0x1D178, 0x1D179, 0x1D17A,
}
UNUSUAL_SPACE = {
	0x00A0: "no-break space", 0x2000: "en quad", 0x2001: "em quad",
	0x2002: "en space", 0x2003: "em space", 0x2004: "three-per-em space",
	0x2005: "four-per-em space", 0x2006: "six-per-em space", 0x2007: "figure space",
	0x2008: "punctuation space", 0x2009: "thin space", 0x200A: "hair space",
	0x202F: "narrow no-break space", 0x205F: "medium mathematical space",
	0x3000: "ideographic space",
}


TAG_RANGE = range(0xE0000, 0xE0080)
BIDI = {0x061C, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
		0x2066, 0x2067, 0x2068, 0x2069}
VARIATION = set(range(0xFE00, 0xFE10)) | set(range(0xE0100, 0xE01F0))
EMOJI_RANGES = [(0x1F000, 0x1FAFF), (0x1F1E6, 0x1F1FF), (0x2600, 0x27BF), (0x2B00, 0x2BFF)]


def is_emoji(char: str) -> bool:
	code = ord(char)
	return any(low <= code <= high for low, high in EMOJI_RANGES)


def _emoji_joined(text: str, char: str) -> bool:
	index = text.find(char)
	while index >= 0:
		before = text[index - 1] if index > 0 else ""
		after = text[index + 1] if index + 1 < len(text) else ""
		if not (before and after and is_emoji(before) and is_emoji(after)):
			return False
		index = text.find(char, index + 1)
	return True


def invisible_char(text: str) -> str | None:
	if text.isascii():
		return None
	for char in text:
		code = ord(char)
		if code in BIDI or code in TAG_RANGE or code in VARIATION:
			continue
		if code in INVISIBLE:
			if code == 0x200D and _emoji_joined(text, char):
				continue
			return f"U+{code:04X}"
	return None


def parse_document(path: Path, root: Path, text: str) -> Doc:
	newline = "\r\n" if "\r\n" in text else "\n"
	text = text.replace("\r\n", "\n").replace("\r", "\n")
	final_newline = text.endswith("\n")
	lines = text.split("\n")
	if final_newline:
		lines = lines[:-1]
	n = len(lines)
	masked = [False] * n
	fence_info: dict[int, str] = {}

	front_matter = None
	start = 0
	if lines and lines[0].strip() == "---":
		for i in range(1, min(n, 200)):
			if lines[i].strip() in ("---", "..."):
				front_matter = (0, i + 1)
				start = i + 1
				for j in range(0, i + 1):
					masked[j] = True
				break

	fence = None
	html_close = None
	comment = False
	prev_blank = True
	indented = False
	fence_open = None
	fence_start_info = ""
	unclosed_comment = None
	for i in range(start, n):
		line = lines[i]
		stripped = line.lstrip()
		if comment:
			masked[i] = True
			if "-->" in line:
				comment = False
				unclosed_comment = None
			continue
		if html_close:
			masked[i] = True
			if re.search(rf"</{html_close}>", line, re.I):
				html_close = None
			continue
		probe = re.sub(r"^(?: {0,3}> ?)+", "", line)
		match = FENCE.match(probe)
		if match:
			token, info = match.group(1), match.group(2).strip()
			masked[i] = True
			if fence is None:
				fence = (token[0], len(token))
				fence_open = i
				fence_start_info = info
				fence_info[i] = info
			elif token[0] == fence[0] and len(token) >= fence[1] and not info:
				fence = None
				fence_open = None
			prev_blank = False
			continue
		if fence is not None:
			masked[i] = True
			fence_info[i] = fence_start_info
			prev_blank = False
			continue
		if stripped.startswith("<!--"):
			masked[i] = True
			if "-->" not in stripped[4:]:
				comment = True
				unclosed_comment = i
			prev_blank = False
			continue
		block = HTML_BLOCK_OPEN.match(line)
		if block:
			masked[i] = True
			if not re.search(rf"</{block.group(1)}>", line, re.I):
				html_close = block.group(1)
			prev_blank = False
			continue
		if not stripped:
			prev_blank = True
			indented = False
			continue
		if (line.startswith("    ") or line.startswith("\t")) and prev_blank and not indented:
			indented = True
		if indented:
			masked[i] = True
		prev_blank = False

	headings: list[Heading] = []
	for i, line in enumerate(lines):
		if masked[i]:
			continue
		match = ATX.match(line)
		if match:
			level = len(match.group(1))
			title = (match.group(2) or "").strip()
			closed = ATX_CLOSED.match(title)
			if closed:
				title = closed.group(1).strip()
			explicit = None
			id_match = EXPLICIT_ID.search(title)
			if id_match:
				explicit = id_match.group(1)
				title = title[:id_match.start()].strip()
			headings.append(Heading(i + 1, level, title, explicit or "", bool(explicit)))
			continue
		if SETEXT.match(line) and i > 0 and not masked[i - 1]:
			prev = lines[i - 1]
			if prev.strip() and not prev.lstrip().startswith(("|", ">", "-", "*", "+", "#")):
				level = 1 if line.strip().startswith("=") else 2
				headings.append(Heading(i, level, prev.strip(), "", False))

	counts: dict[str, int] = {}
	anchors: dict[str, int] = {}
	for heading in headings:
		base = heading.anchor or slug(heading.title)
		if not base:
			continue
		count = counts.get(base, 0)
		anchor = base if count == 0 else f"{base}-{count}"
		counts[base] = count + 1
		anchors.setdefault(anchor, heading.line)
	for i, line in enumerate(lines):
		if masked[i]:
			continue
		for match in HTML_ANCHOR.finditer(line):
			anchors.setdefault(match.group(1), i + 1)

	definitions: dict[str, str] = {}
	used_definitions: set[str] = set()
	links: list[Link] = []
	for i, line in enumerate(lines):
		if not masked[i]:
			definition = REF_DEF.match(visible(line))
			if definition:
				definitions.setdefault(definition.group(1).strip().lower(), definition.group(2))
	for i, line in enumerate(lines):
		if masked[i]:
			continue
		vis = visible(line)
		if REF_DEF.match(vis):
			continue
		for match in re.finditer(r"(!?)\[([^\]]*)\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)", vis):
			kind = "image" if match.group(1) else "link"
			links.append(Link(i + 1, match.start() + 1, match.group(2), match.group(3), kind))
		for match in re.finditer(r"(?<![!\\])\[([^\]]+)\]\[([^\]]*)\]", vis):
			label = (match.group(2) or match.group(1)).strip().lower()
			used_definitions.add(label)
			if label in definitions:
				links.append(Link(i + 1, match.start() + 1, match.group(1), definitions[label], "ref"))
		for match in re.finditer(r"(?<![!\\\]])\[([^\[\]]+)\](?![\[(])", vis):
			label = match.group(1).strip().lower()
			if label in definitions:
				used_definitions.add(label)
				links.append(Link(i + 1, match.start() + 1, match.group(1), definitions[label], "ref"))
		for match in re.finditer(r"<((?:https?|mailto):[^>\s]+)>", vis):
			links.append(Link(i + 1, match.start() + 1, match.group(1), match.group(1), "auto"))
		for match in re.finditer(r"<a\s+[^>]*href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", vis, re.I):
			links.append(Link(i + 1, match.start() + 1, re.sub(r"<[^>]+>", "", match.group(2)), match.group(1), "html"))
		for match in re.finditer(r"<img\s+[^>]*src\s*=\s*[\"']([^\"']+)[\"'][^>]*>", vis, re.I):
			alt = re.search(r"alt\s*=\s*[\"']([^\"']*)[\"']", match.group(0), re.I)
			links.append(Link(i + 1, match.start() + 1, alt.group(1) if alt else "", match.group(1), "image"))

	tables: list[Table] = []
	i = 0
	while i < n - 1:
		if masked[i] or masked[i + 1] or "|" not in lines[i]:
			i += 1
			continue
		if not DELIM.match(lines[i + 1]):
			i += 1
			continue
		header = split_table_row(lines[i])
		delim = split_table_row(lines[i + 1])
		rows = []
		j = i + 2
		while j < n and not masked[j] and "|" in lines[j] and lines[j].strip():
			rows.append(split_table_row(lines[j]))
			j += 1
		widths = [len(header)] + [len(row) for row in rows]
		tables.append(Table(i + 1, widths, len(delim), [k for k, cell in enumerate(header) if not cell]))
		i = max(j, i + 1)

	try:
		rel = path.resolve().relative_to(root.resolve()).as_posix()
	except ValueError:
		rel = path.name
	return Doc(path, root, rel, text, lines, newline, masked, fence_info, headings,
			   links, definitions, used_definitions, anchors, tables, front_matter,
			   final_newline, unclosed_comment, fence_open, fence_start_info)
def _markers(doc: Doc, extra: list[str]) -> list[dict[str, Any]]:
	key = ("markers", tuple(extra))
	if key in doc.features:
		return doc.features[key]
	data: list[dict[str, Any]] = [{"strong": [], "ambiguous": [], "filler": [], "chatbot": [], "vague": False}
		for _ in doc.lines]
	extra_re = _extra_re(tuple(extra))
	for i, line in enumerate(doc.lines):
		if not doc.prose(i):
			continue
		lower = slop_view(line)
		row = data[i]
		row["strong"] = [m.group(0) for m in STRONG_RE.finditer(lower)]
		row["strong"] += [m.group(0) for m in extra_re.finditer(lower)]
		row["ambiguous"] = [m.group(0) for m in AMBIG_RE.finditer(lower)
			if m.group(0) != "underscore" or UNDERSCORE_VERB.match(lower, m.end())]
		row["filler"] = [m.group(0) for m in FILLER_RE.finditer(lower)]
		row["chatbot"] = [m.group(0) for m in CHATBOT_RE.finditer(lower)]
		row["vague"] = bool(VAGUE.search(lower)) and not re.search(r"\]\(|\bsrc-|\bF[-\w]*\d|\[\d+\]", line)
	doc.features[key] = data
	return data


# --------------------------------------------------------------------------- rules


def emit(doc: Doc, rule_id: str, line: int, message: str, col: int = 1) -> Finding:
	return Finding(RULES[rule_id].severity, rule_id, doc.path, line, message, col)


@rule("DOC001", "error", "empty document", "")
def r_doc001(doc: Doc, ctx: Context) -> list[Finding]:
	return [] if doc.text.strip() else [emit(doc, "DOC001", 1, "empty document")]


@rule("DOC002", "warning", "no heading", "Some prose without a heading.\n")
def r_doc002(doc: Doc, ctx: Context) -> list[Finding]:
	return [] if doc.headings else [emit(doc, "DOC002", 1, "no heading")]


@rule("DOC003", "warning", "no H1 heading", "## Only a second level\n\nProse.\n")
def r_doc003(doc: Doc, ctx: Context) -> list[Finding]:
	if not doc.headings:
		return []
	return [] if any(h.level == 1 for h in doc.headings) else [emit(doc, "DOC003", 1, "no H1 heading")]


@rule("DOC004", "warning", "multiple H1 headings", "# One\n\n# Two\n")
def r_doc004(doc: Doc, ctx: Context) -> list[Finding]:
	h1s = [h for h in doc.headings if h.level == 1]
	return [emit(doc, "DOC004", h.line, "multiple H1 headings") for h in h1s[1:]]


@rule("DOC005", "error", "binary content or NUL byte", "# Title\n\nA\0byte.\n")
def r_doc005(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "DOC005", i + 1, "NUL byte in a text document")
			for i, line in enumerate(doc.lines) if "\0" in line]


@rule("FM001", "warning", "front matter opened and never closed", "---\ntitle: no close\n\n# Heading\n")
def r_fm001(doc: Doc, ctx: Context) -> list[Finding]:
	if doc.text.lstrip().startswith("---") and doc.front_matter is None:
		return [emit(doc, "FM001", 1, "front matter opened with --- and never closed")]
	return []


@rule("MD001", "error", "unbalanced code fence", "```python\nprint('open')\n")
def r_md001(doc: Doc, ctx: Context) -> list[Finding]:
	if doc.fence_open is None:
		return []
	return [emit(doc, "MD001", doc.fence_open + 1, "unbalanced code fence")]


@rule("MD003", "warning", "heading level jumps", "# Title\n\n### Third level\n")
def r_md003(doc: Doc, ctx: Context) -> list[Finding]:
	out: list[Finding] = []
	last: int | None = None
	for heading in doc.headings:
		if last is not None and heading.level > last + 1:
			out.append(emit(doc, "MD003", heading.line,
							f"heading level jumps from {last} to {heading.level}"))
		last = heading.level
	return out


@rule("MD004", "error", "table column counts differ", "| A | B |\n|---|---|\n| 1 |\n")
def r_md004(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for table in doc.tables:
		widths = set(table.widths)
		if len(widths) > 1:
			out.append(emit(doc, "MD004", table.header_line,
							f"table has inconsistent column counts {sorted(widths)}"))
		if table.delimiter_width is not None and table.widths[0] != table.delimiter_width:
			out.append(emit(doc, "MD004", table.header_line,
							f"table header has {table.widths[0]} columns, separator has {table.delimiter_width}"))
	return out


@rule("MD005", "error", "empty heading", "##\n\ntext\n")
def r_md005(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "MD005", h.line, "empty heading") for h in doc.headings if not h.title]


@rule("MD006", "warning", "duplicate heading anchor", "# Same\n\n# Same\n")
def r_md006(doc: Doc, ctx: Context) -> list[Finding]:
	seen: dict[str, int] = {}
	out = []
	for heading in doc.headings:
		base = heading.anchor or slug(heading.title)
		if not base:
			continue
		if base in seen:
			out.append(emit(doc, "MD006", heading.line,
							f"duplicate heading anchor #{base}; the second becomes #{base}-{1}"))
		seen.setdefault(base, heading.line)
	return out


@rule("MD007", "warning", "code block without a language", "# T\n\n```\nplain\nplain\nplain\nplain\n```\n")
def r_md007(doc: Doc, ctx: Context) -> list[Finding]:
	out: list[Finding] = []
	fence: str | None = None
	start, info = 0, ""
	for i in range(len(doc.lines)):
		match = FENCE.match(doc.lines[i])
		if not match:
			continue
		token = match.group(1)
		if fence is None:
			fence, start, info = token, i, match.group(2).strip()
			continue
		if token[0] == fence[0] and len(token) >= len(fence) and not match.group(2).strip():
			if not info and i - start >= 4:
				out.append(emit(doc, "MD007", start + 1,
								"fenced code has no language; name it so the reader and highlighter know"))
			fence = None
	return out


@rule("MD008", "warning", "undefined reference link", "[text][missing]\n\n[ok](https://example.com)\n")
def r_md008(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if not doc.prose(i):
			continue
		for match in re.finditer(r"(?<![!\\])\[([^\]]+)\]\[([^\]]*)\]", visible(line)):
			label = (match.group(2) or match.group(1)).strip().lower()
			if label not in doc.definitions:
				out.append(emit(doc, "MD008", i + 1, f"reference link [{match.group(1)}][{match.group(2) or match.group(1)}] has no definition"))
	return out


@rule("MD009", "warning", "unused reference definition", "[unused]: https://example.com\n\nText.\n")
def r_md009(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "MD009", i + 1, f"reference definition '{label}' is never used")
			for i, line in enumerate(doc.lines) if doc.prose(i)
			for label in [_label_of(line)] if label and label in doc.definitions and label not in doc.used_definitions]


def _label_of(line: str) -> str | None:
	match = REF_DEF.match(visible(line))
	return match.group(1).strip().lower() if match else None


@rule("MD010", "error", "unclosed HTML comment", "<!-- open\n\ntext\n")
def r_md010(doc: Doc, ctx: Context) -> list[Finding]:
	if doc.unclosed_comment is None:
		return []
	return [emit(doc, "MD010", doc.unclosed_comment + 1, "HTML comment is never closed")]


@rule("TY001", "error", "em dash", "# T\n\nA clause — another.\n")
def r_ty001(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "TY001", i + 1, "em dash")
			for i, line in enumerate(doc.lines) if doc.prose(i) and "\u2014" in visible(line)]


@rule("TY002", "error", "en dash", "# T\n\nYears 2020–2024.\n")
def r_ty002(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "TY002", i + 1, "en dash")
			for i, line in enumerate(doc.lines) if doc.prose(i) and "\u2013" in visible(line)]


@rule("TY003", "warning", "double hyphen used as a dash", "# T\n\nA clause -- another.\n")
def r_ty003(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "TY003", i + 1, "double hyphen used as a dash")
			for i, line in enumerate(doc.lines) if doc.prose(i) and " -- " in visible(line)]


@rule("TY004", "warning", "curly quote", "# T\n\nA “quoted” word.\n", fixable=True)
def r_ty004(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "TY004", i + 1, "curly quote")
			for i, line in enumerate(doc.lines)
			if doc.prose(i) and any(char in visible(line) for char in "\u201c\u201d\u2018\u2019")]


@rule("TY005", "warning", "trailing whitespace", "# T\n\ntrailing space \n", fixable=True)
def r_ty005(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "TY005", i + 1, "trailing whitespace")
			for i, line in enumerate(doc.lines) if doc.prose(i) and line != line.rstrip()]


@rule("TY006", "error", "invisible Unicode character", "# T\n\nzero\u200bwidth\n", fixable=True)
def r_ty006(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		mark = invisible_char(line)
		if mark:
			out.append(emit(doc, "TY006", i + 1, f"invisible Unicode character {mark}"))
	return out


@rule("TY007", "warning", "unusual space character", "# T\n\nno\u00a0break space\n", fixable=True)
def r_ty007(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if line.isascii() or not doc.prose(i):
			continue
		for char in visible(line):
			if ord(char) in UNUSUAL_SPACE:
				out.append(emit(doc, "TY007", i + 1, f"{UNUSUAL_SPACE[ord(char)]} U+{ord(char):04X}"))
				break
	return out


@rule("TY008", "warning", "no final newline", "# T\n\ntext without a final newline", fixable=True)
def r_ty008(doc: Doc, ctx: Context) -> list[Finding]:
	return [] if doc.final_newline else [emit(doc, "TY008", max(1, len(doc.lines)), "file has no final newline")]


@rule("TY009", "warning", "three or more blank lines", "# T\n\n\n\ntext\n", fixable=True)
def r_ty009(doc: Doc, ctx: Context) -> list[Finding]:
	out: list[Finding] = []
	run, start = 0, 0
	for i, line in enumerate(doc.lines):
		if doc.prose(i) and not line.strip():
			if run == 0:
				start = i + 1
			run += 1
		else:
			if run >= 3:
				out.append(emit(doc, "TY009", start, f"{run} consecutive blank lines"))
			run = 0
	if run >= 3:
		out.append(emit(doc, "TY009", start, f"{run} consecutive blank lines"))
	return out


STRONG_SLOP = [
	"testament", "tapestry", "delve", "groundbreaking", "boasts",
	"nestled", "in the heart of", "game-changer", "revolutionize",
	"transformative", "cutting-edge", "best-in-class", "world-class",
	"ever-evolving", "fast-paced world", "in today's world", "imagine a world",
	"unlock the potential", "navigate the complexities", "unleash",
	"supercharge", "game-changing",
]
# Words that are slop in an abstract sentence and the domain's own term in a technical one.
AMBIGUOUS = [
	"landscape", "leverage", "underscore", "showcase", "pivotal",
	"holistic", "seamless", "vibrant", "profound", "renowned",
	"fostering", "interplay", "at its core", "the real question",
	"what really matters", "future outlook", "despite these challenges",
	"the bottom line", "unlock the", "empower", "serves as", "stands as",
	"dive into", "harness", "myriad", "plethora", "realm", "cornerstone",
	"streamline", "elevate", "navigate", "paradigm shift",
	"stark reminder", "poignant reminder", "powerful reminder",
]
FILLER = [
	"it is important to note", "in order to", "due to the fact that",
	"at this point in time", "in the event that", "it should be noted",
	"needless to say", "for all intents and purposes", "it is worth noting",
	"at the end of the day", "when it comes to", "in today's fast-paced world",
]

def _alternation(phrases: tuple[str, ...]) -> re.Pattern[str]:
	parts = sorted({phrase for phrase in phrases if phrase}, key=len, reverse=True)
	if not parts:
		return re.compile(r"(?!x)x")
	# A trie finds the same longest match as a length-ordered alternation, several times faster.
	trie: dict[str, Any] = {}
	for part in parts:
		node = trie
		for char in part:
			node = node.setdefault(char, {})
		node[""] = {}

	def build(node: dict[str, Any]) -> str:
		branches = [re.escape(char) + build(child) for char, child in node.items() if char]
		if not branches:
			return ""
		body = branches[0] if len(branches) == 1 else "(?:" + "|".join(branches) + ")"
		return f"(?:{body})?" if "" in node else body

	return re.compile(build(trie), re.I)


@lru_cache(maxsize=64)
def _extra_re(extra: tuple[str, ...]) -> re.Pattern[str]:
	return _alternation(extra)


# "underscore" is also the character, so it counts only where it reads as a verb.
UNDERSCORE_VERB = re.compile(r"[sd]? (?:the|a|an|its|their|his|her|our|that|how|why)\b")
# A participle tacked on after a comma to say why a fact matters. "allowing" and "making" are left
# out on purpose: people use them often.
INFLATING = re.compile(
	r",\s+(?:\w+ly\s+)?(?:highlighting|underscoring|underlining|emphasi[sz]ing|reflecting|showcasing"
	r"|fostering|ensuring|cementing|solidifying|reinforcing|signall?ing|marking|paving|symboli[sz]ing)\b")
STRONG_RE = _alternation(tuple(STRONG_SLOP))
AMBIG_RE = _alternation(tuple(AMBIGUOUS))
FILLER_RE = _alternation(tuple(FILLER))
CHATBOT_RE = _alternation(tuple([
	"i hope this helps", "let me know if you", "would you like me to",
	"here is a comprehensive", "let's dive in", "let us dive in",
	"you're absolutely right", "great question", "of course!", "certainly!",
	"as an ai language model", "i cannot browse", "let's explore", "let's take a look",
	"here's what you need to know", "without further ado", "dive deeper",
	"the key takeaway", "it's important to remember", "in this article, we will",
]))


@rule("TY010", "error", "bidirectional control character", "# T\n\ntext\u202e hidden\n", fixable=True)
def r_ty010(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if line.isascii():
			continue
		for char in line:
			if ord(char) in BIDI:
				out.append(emit(doc, "TY010", i + 1, f"bidirectional control U+{ord(char):04X}"))
				break
	return out


@rule("TY011", "error", "Unicode tag character (hidden data channel)",
		"# T\n\ntext\U000E0041\U000E0042\n", fixable=True)
def r_ty011(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if line.isascii():
			continue
		for char in line:
			if ord(char) in TAG_RANGE:
				out.append(emit(doc, "TY011", i + 1, "Unicode tag character; it can carry hidden text"))
				break
	return out


@rule("TY012", "warning", "variation selector outside an emoji sequence",
		"# T\n\ntext\ufe0f alone\n", fixable=True)
def r_ty012(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if line.isascii() or not doc.prose(i):
			continue
		for j, char in enumerate(line):
			if ord(char) not in VARIATION:
				continue
			before = line[j - 1] if j > 0 else ""
			if not (before and is_emoji(before)):
				out.append(emit(doc, "TY012", i + 1,
					f"variation selector U+{ord(char):04X} with no emoji base"))
				break
	return out


@rule("META001", "warning", "tool metadata in front matter",
		"---\ngenerator: chatgpt\n---\n\n# T\n")
def r_meta001(doc: Doc, ctx: Context) -> list[Finding]:
	if doc.front_matter is None:
		return []
	start, end = doc.front_matter
	out = []
	for i in range(start, end):
		if re.match(r"^\s*(generator|model|tool|assistant|ai_model|prompt|system_prompt)\s*:", doc.lines[i], re.I):
			out.append(emit(doc, "META001", i + 1, "tool metadata in front matter"))
	return out


@rule("META002", "warning", "tool signature in a comment",
		"# T\n\n<!-- generated with an AI assistant -->\n")
def r_meta002(doc: Doc, ctx: Context) -> list[Finding]:
	pattern = re.compile(r"(generated (with|by)|written (with|by)|created (with|by))[^.]{0,60}"
		r"(chatgpt|claude|copilot|gemini|gpt|language model|ai assistant)", re.I)
	out = []
	for i, line in enumerate(doc.lines):
		if pattern.search(line):
			out.append(emit(doc, "META002", i + 1, "tool signature in a comment"))
	return out


def _is_latin(char: str) -> bool:
	name = unicodedata.name(char, "")
	return "LATIN" in name and not name.startswith(("FULLWIDTH", "MATHEMATICAL"))


def _suspicious(char: str) -> bool:
	if char not in CONFUSABLES:
		return False
	if ord(char) <= 0x7F:
		return False
	name = unicodedata.name(char, "")
	if name.startswith(("FULLWIDTH", "MATHEMATICAL")):
		return True
	return bool(name) and "LATIN" not in name


def _skeleton(token: str) -> str:
	return "".join(CONFUSABLES.get(char, char) for char in token)


@rule("XSCRIPT001", "warning", "mixed-script word",
		"# T\n\nA p\u0430ypal name.\n")
def r_xscript001(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if not doc.prose(i) or line.isascii():
			continue
		for token in re.findall(r"\b[^\W\d_]{3,}\b", visible(line)):
			if not any(ord(char) < 128 and char.isalpha() for char in token):
				continue
			if not any(_suspicious(char) for char in token):
				continue
			skel = _skeleton(token)
			detail = f"; it resembles '{skel}'" if skel != token else ""
			out.append(emit(doc, "XSCRIPT001", i + 1, f"mixed-script word '{token}'{detail}"))
			break
	return out


@rule("XSCRIPT002", "warning", "confusable characters in a link",
		"# T\n\n[ex\u0430mple.com](https://example.com)\n")
def r_xscript002(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for link in doc.links:
		if link.kind == "image":
			continue
		text = link.text.strip()
		for value in (text, urlsplit(link.target).hostname or ""):
			if not value:
				continue
			if not any(_suspicious(char) for char in value):
				continue
			skel = _skeleton(value)
			if skel == value:
				continue
			out.append(emit(doc, "XSCRIPT002", link.line,
				f"confusable characters in '{value}'; it resembles '{skel}'", link.col))
			break
	return out


@rule("SLOP001", "error", "stock phrase", "# T\n\nThis is a testament to the team.\n")
def r_slop001(doc: Doc, ctx: Context) -> list[Finding]:
	markers = _markers(doc, ctx.slop_extra)
	return [emit(doc, "SLOP001", i + 1, f"stock phrase '{phrase}'")
		for i, row in enumerate(markers) for phrase in row["strong"]]


@rule("SLOP010", "warning", "context-dependent stock word", "# T\n\nA rich landscape.\n")
def r_slop010(doc: Doc, ctx: Context) -> list[Finding]:
	markers = _markers(doc, ctx.slop_extra)
	return [emit(doc, "SLOP010", i + 1,
		f"stock word '{phrase}'; keep it only if it is the domain's own term")
		for i, row in enumerate(markers) for phrase in row["ambiguous"]]


@rule("SLOP002", "warning", "most list items start with a bold label",
	  "# T\n\n- **One:** a\n- **Two:** b\n- **Three:** c\n- **Four:** d\n- **Five:** e\n")
def r_slop002(doc: Doc, ctx: Context) -> list[Finding]:
	items = [line for i, line in enumerate(doc.lines) if doc.prose(i) and re.match(r"^\s*[-*+]\s+", line)]
	labels = [line for line in items if re.match(r"^\s*[-*+]\s+\*\*[^*]+\*\*", line)]
	if len(items) >= 5 and len(labels) / len(items) > 0.6:
		return [emit(doc, "SLOP002", 1, "most list items start with a bold label")]
	return []


@rule("SLOP003", "error", "generic closing or outlook",
	  "# T\n\nIn conclusion, the future looks bright.\n")
def r_slop003(doc: Doc, ctx: Context) -> list[Finding]:
	pattern = re.compile(r"\b(?:in conclusion|the future looks bright|exciting times|in today's rapidly evolving)\b")
	return [emit(doc, "SLOP003", i + 1, "generic closing or outlook")
			for i, line in enumerate(doc.lines) if doc.prose(i) and pattern.search(slop_view(line))]


@rule("SLOP004", "error", "not-only construction", "# T\n\nNot only fast but cheap.\n")
def r_slop004(doc: Doc, ctx: Context) -> list[Finding]:
	pattern = re.compile(r"\bnot only\b.*\bbut\b")
	return [emit(doc, "SLOP004", i + 1, "not-only construction")
			for i, line in enumerate(doc.lines) if doc.prose(i) and pattern.search(slop_view(line))]


@rule("SLOP005", "warning", "title-case heading", "# Strategic Negotiations And Global Partnerships\n")
def r_slop005(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for heading in doc.headings:
		words = [word for word in heading.title.split() if word]
		if len(words) >= 4:
			capitalised = sum(1 for word in words if word[:1].isupper())
			if capitalised / len(words) >= 0.75:
				out.append(emit(doc, "SLOP005", heading.line, "title-case heading"))
	return out


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")


@rule("SLOP006", "warning", "emoji or symbol in heading", "# Launch 🚀\n")
def r_slop006(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "SLOP006", h.line, "emoji or symbol in heading")
			for h in doc.headings if EMOJI.search(h.title)]


@rule("SLOP007", "error", "filler phrase", "# T\n\nIt is important to note that it works.\n")
def r_slop007(doc: Doc, ctx: Context) -> list[Finding]:
	markers = _markers(doc, ctx.slop_extra)
	return [emit(doc, "SLOP007", i + 1, f"filler phrase '{phrase}'")
		for i, row in enumerate(markers) for phrase in row["filler"]]


STATUS_CLAIMS = ["fully operational", "fully implemented", "fielded system",
				 "production-ready", "certified for"]


@rule("CLAIM001", "warning", "status claim needs evidence",
	  "# T\n\nThe platform is fully operational.\n")
def r_claim001(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if not doc.prose(i):
			continue
		lower = slop_view(line)
		for phrase in STATUS_CLAIMS:
			if phrase in lower:
				out.append(emit(doc, "CLAIM001", i + 1, f"status claim '{phrase}' needs evidence"))
	return out


SECRETS = [
	("SEC001", "private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
	("SEC002", "AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
	("SEC003", "GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
	("SEC004", "API key", re.compile(r"\b(?:sk|rk)-[A-Za-z0-9]{24,}\b")),
	("SEC005", "Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
	("SEC006", "Stripe live key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b")),
	("SEC007", "Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
	("SEC008", "JSON Web Token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
]
SECRET_ASSIGN = re.compile(
	r"\b(?:api[_-]?key|secret|password|passwd|access[_-]?token|client[_-]?secret)"
	r"\s*[:=]\s*[\"']([^\"'\s]{12,})[\"']", re.I)
PLACEHOLDER = re.compile(r"(example|placeholder|your[_-]|xxxx|changeme|dummy|redacted|<|\{\{|\*\*\*|\.\.\.)", re.I)


@rule("SEC001", "error", "private key committed", "# T\n\n-----BEGIN RSA PRIVATE KEY-----\n")
def r_sec001(doc: Doc, ctx: Context) -> list[Finding]:
	return _secret_findings(doc, "SEC001")


@rule("SEC002", "error", "cloud access key committed", "# T\n\nAKIAIOSFODNN7EXAMPLE\n")
def r_sec002(doc: Doc, ctx: Context) -> list[Finding]:
	return _secret_findings(doc, "SEC002")


@rule("SEC003", "error", "source-host token committed", "# T\n\nghp_" + "a" * 36 + "\n")
def r_sec003(doc: Doc, ctx: Context) -> list[Finding]:
	return _secret_findings(doc, "SEC003")


@rule("SEC004", "error", "API key committed", "# T\n\nsk-" + "a" * 30 + "\n")
def r_sec004(doc: Doc, ctx: Context) -> list[Finding]:
	return _secret_findings(doc, "SEC004")


@rule("SEC005", "error", "chat token committed", "# T\n\nxoxb-1234567890-abcdefghij\n")
def r_sec005(doc: Doc, ctx: Context) -> list[Finding]:
	return _secret_findings(doc, "SEC005")


@rule("SEC006", "error", "payment live key committed", "# T\n\nsk_live_" + "a" * 20 + "\n")
def r_sec006(doc: Doc, ctx: Context) -> list[Finding]:
	return _secret_findings(doc, "SEC006")


@rule("SEC007", "error", "cloud API key committed", "# T\n\nAIza" + "a" * 35 + "\n")
def r_sec007(doc: Doc, ctx: Context) -> list[Finding]:
	return _secret_findings(doc, "SEC007")


@rule("SEC008", "error", "JSON Web Token committed", "# T\n\neyJ" + "a" * 12 + "." + "b" * 12 + "." + "c" * 12 + "\n")
def r_sec008(doc: Doc, ctx: Context) -> list[Finding]:
	return _secret_findings(doc, "SEC008")


@rule("SEC009", "warning", "credential-shaped assignment", "# T\n\napi_key = \"abcd1234efgh5678\"\n")
def r_sec009(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if not doc.prose(i):
			continue
		match = SECRET_ASSIGN.search(line)
		if match and not PLACEHOLDER.search(match.group(1)):
			out.append(emit(doc, "SEC009", i + 1, "credential-shaped assignment; move it to configuration"))
	return out


def _secret_findings(doc: Doc, rule_id: str) -> list[Finding]:
	pattern = dict((r, p) for r, _, p in SECRETS)[rule_id]
	label = dict((r, l) for r, l, _ in SECRETS)[rule_id]
	return [emit(doc, rule_id, i + 1, f"{label} (value redacted)")
			for i, line in enumerate(doc.lines) if pattern.search(line)]


GENERIC_LINK = {"here", "click here", "this link", "link", "read more", "this", "more"}


@rule("LINK001", "error", "dead local link", "# T\n\n[a](gone.md)\n")
def r_link001(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "LINK001", link.line, f"dead link {link.target}", link.col)
			for link in doc.links if _resolution(doc, link.target, ctx)[0] == "missing"]


@rule("LINK002", "warning", "missing anchor", "# T\n\n[a](#nowhere)\n")
def r_link002(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for link in doc.links:
		status, reason = _resolution(doc, link.target, ctx)
		if status == "anchor":
			out.append(emit(doc, "LINK002", link.line, f"missing anchor #{reason}", link.col))
	return out


@rule("LINK003", "warning", "workspace link not mounted", "# T\n\n[out](../../../outside.md)\n")
def r_link003(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "LINK003", link.line, f"workspace link not mounted: {link.target}", link.col)
			for link in doc.links if _resolution(doc, link.target, ctx)[0] == "outside"]


@rule("LINK004", "error", "dead external link", "# T\n\n[a](https://example.com)\n")
def r_link004(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for link in doc.links:
		result = ctx.link_results.get(link.target)
		if result and result.get("status") == "dead":
			out.append(emit(doc, "LINK004", link.line,
							f"external link is dead ({result.get('code', 'error')}): {link.target}", link.col))
	return out


@rule("LINK005", "warning", "external link refused or rate limited", "# T\n\n[a](https://example.org)\n")
def r_link005(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for link in doc.links:
		result = ctx.link_results.get(link.target)
		if result and result.get("status") == "blocked":
			out.append(emit(doc, "LINK005", link.line,
							f"external link refused or rate limited ({result.get('code')}): {link.target}", link.col))
	return out


@rule("LINK006", "warning", "non-descriptive link text", "# T\n\n[click here](https://example.com)\n")
def r_link006(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "LINK006", link.line, f"non-descriptive link text '{link.text}'", link.col)
			for link in doc.links if link.kind != "image" and link.text.strip().lower() in GENERIC_LINK]


@rule("LINK007", "warning", "local link has the wrong case", "# T\n\n[a](Cased.md)\n")
def r_link007(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "LINK007", link.line, f"path case does not match: {link.target}", link.col)
			for link in doc.links if _resolution(doc, link.target, ctx)[0] == "case"]


@rule("LINK008", "warning", "bare URL in prose", "# T\n\nSee https://example.com for details.\n")
def r_link008(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for i, line in enumerate(doc.lines):
		if not doc.prose(i):
			continue
		stripped = re.sub(r"!?\[[^\]]*\]\([^)]*\)", "", visible(line))
		stripped = re.sub(r"<[^>]+>", "", stripped)
		stripped = re.sub(r"\]\([^)]*\)", "", stripped)
		if re.search(r"https?://\S+", stripped):
			out.append(emit(doc, "LINK008", i + 1, "bare URL in prose; link descriptive text instead"))
	return out


@rule("A11Y001", "warning", "image without alt text", "# T\n\n![](picture.png)\n")
def r_a11y001(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "A11Y001", link.line, f"image has no alt text: {link.target}", link.col)
			for link in doc.links if link.kind == "image" and not link.text.strip()]


@rule("A11Y002", "warning", "image alt text is a filename or filler",
	  "# T\n\n![screenshot.png](picture.png)\n")
def r_a11y002(doc: Doc, ctx: Context) -> list[Finding]:
	out = []
	for link in doc.links:
		if link.kind != "image" or not link.text.strip():
			continue
		alt = link.text.strip().lower()
		if re.search(r"\.(png|jpe?g|gif|webp|svg)$", alt) or alt in {"image", "screenshot", "figure", "picture"}:
			out.append(emit(doc, "A11Y002", link.line, f"image alt text is not descriptive: '{link.text}'", link.col))
	return out


@rule("A11Y003", "warning", "table header cell is empty", "# T\n\n| A |  |\n|---|---|\n| 1 | 2 |\n")
def r_a11y003(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "A11Y003", table.header_line, f"table header cell {k + 1} is empty")
			for table in doc.tables for k in table.empty_header]


@lru_cache(maxsize=4096)
def _listing(directory: str, mtime_ns: int) -> tuple[frozenset[str], frozenset[str]]:
	names = frozenset(os.listdir(directory))
	return names, frozenset(name.lower() for name in names)


def _entries(directory: Path) -> tuple[frozenset[str], frozenset[str]]:
	try:
		return _listing(str(directory), os.stat(directory).st_mtime_ns)
	except OSError:
		return frozenset(), frozenset()


def _resolution(doc: Doc, target: str, ctx: Context) -> tuple[str, str]:
	"""Classify a link target: external, mailto, anchor, ok, missing, case, outside, skip."""
	target = target.strip()
	if not target or target.startswith(("http://", "https://")):
		return ("external", "") if target else ("skip", "")
	if target.startswith("mailto:"):
		return ("skip", "")
	if any(char in target for char in "{}*<$") or "{{" in target:
		return ("skip", "")
	path_part, _, anchor = target.partition("#")
	anchor = unquote(anchor)
	if not path_part:
		if not anchor:
			return ("skip", "")
		return ("ok", "") if _has_anchor(doc, anchor) else ("anchor", anchor)
	path_part = unquote(path_part.split("?")[0])
	base = doc.root if path_part.startswith("/") else doc.path.parent
	resolved = Path(os.path.normpath(base / path_part.lstrip("/")))
	root = doc.root.resolve()
	try:
		resolved.resolve().relative_to(root)
	except ValueError:
		return ("outside", "")
	if not resolved.exists():
		parent, name = resolved.parent, resolved.name
		if name.lower() in _entries(parent)[1]:
			return ("case", "")
		return ("missing", "")
	parent = resolved.parent
	if parent.is_dir() and resolved.name not in _entries(parent)[0]:
		return ("case", "")
	if anchor and resolved.suffix.lower() == ".md":
		target_doc = ctx.parse(resolved)
		if target_doc is None or not _has_anchor(target_doc, anchor):
			return ("anchor", anchor)
	return ("ok", "")


def _has_anchor(doc: Doc, anchor: str) -> bool:
	want = unquote(anchor).strip().lstrip("#").lower()
	return want in {name.lower() for name in doc.anchors} or want == "top"
# --------------------------------------------------------------------------- extra slop rules

FORMULA_HEADINGS = {"challenges and opportunities", "future outlook", "key takeaways", "final thoughts",
	"the road ahead", "looking ahead"}
VAGUE = re.compile(r"\b(experts|studies|analysts|observers|critics|scientists|sources|industry reports|commentators|pundits)\s+"
	r"(say|show|suggests?|agree|argue|believe|report|indicate)\b"
	r"|\bresearch\s+(says?|shows?|suggests?|indicates?|finds?)\b", re.I)


def _sentences(doc: Doc) -> list[tuple[int, str]]:
	if "sentences" in doc.features:
		return doc.features["sentences"]
	out = []
	for i, line in enumerate(doc.lines):
		if not doc.prose(i):
			continue
		if line.lstrip().startswith(("|", "#")):
			continue
		text = re.sub(r"!?\[[^\]]*\]\([^)]*\)", " ", visible(line))
		text = re.sub(r"\{[^{}\n]*\}|</?[a-zA-Z][^<>\n]*>", " ", text)  # attribute lists, HTML tags
		text = re.sub(r"[*_`#>]", "", text)
		for sentence in re.split(r"(?<=[.!?])\s+", text):
			if len(sentence.split()) >= 4:
				out.append((i + 1, sentence.strip()))
	doc.features["sentences"] = out
	return out


def _prose_stats(doc: Doc) -> dict[str, Any]:
	if "prose_stats" in doc.features:
		return doc.features["prose_stats"]
	words = hedges = nominal = 0
	for i, line in enumerate(doc.lines):
		if not doc.prose(i):
			continue
		words += len(re.sub(r"[*_`#>|]", " ", line).split())
		view = slop_view(line)
		hedges += len(HEDGES.findall(view))
		nominal += len(NOMINAL.findall(view))
	data = {"words": words, "hedges": hedges, "nominal": nominal}
	doc.features["prose_stats"] = data
	return data


def _slop_weight(doc: Doc, extra: list[str]) -> tuple[float, list[str], int]:
	words = sum(len(re.sub(r"[*_`#>|]", " ", line).split()) for i, line in enumerate(doc.lines) if doc.prose(i))
	if words == 0:
		return 0.0, [], 0
	weight = 0
	markers: list[str] = []
	for row in _markers(doc, extra):
		weight += 2 * len(row["strong"]) + 2 * len(row["filler"])
		weight += 2 * len(row["chatbot"]) + (1 if row["vague"] else 0)
		markers += row["strong"] + row["filler"] + row["chatbot"]
		if row["vague"]:
			markers.append("vague attribution")
	for heading in doc.headings:
		if heading.title.lower().strip(" :") in FORMULA_HEADINGS:
			weight += 2
			markers.append(f"heading '{heading.title}'")
	return weight * 1000.0 / words, markers, words


CHATBOT = [
	"i hope this helps", "let me know if you", "would you like me to",
	"here is a comprehensive", "let's dive in", "let us dive in",
	"you're absolutely right", "great question", "of course!", "certainly!",
	"as an ai language model", "i cannot browse", "let's explore", "let's take a look",
	"here's what you need to know", "without further ado", "dive deeper",
	"the key takeaway", "it's important to remember", "in this article, we will",
]
NOT_JUST = re.compile(r"\b(?:it is|it'?s|this is|that is)\s+not\s+(?:just|only|merely)\b[^.]{0,80}\b(?:it'?s|it is|but)\b", re.I)


@rule("SLOP008", "error", "chatbot artifact", "# T\n\nI hope this helps.\n", fixable=True)
def r_slop008(doc: Doc, ctx: Context) -> list[Finding]:
	markers = _markers(doc, ctx.slop_extra)
	return [emit(doc, "SLOP008", i + 1, f"chatbot artifact '{phrase}'")
		for i, row in enumerate(markers) for phrase in row["chatbot"]]


@rule("SLOP009", "error", "not-just construction",
	  "# T\n\nIt is not just a tool, it is a partner.\n")
def r_slop009(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "SLOP009", i + 1, "not-just construction")
			for i, line in enumerate(doc.lines) if doc.prose(i) and NOT_JUST.search(slop_view(line))]


@rule("SLOP011", "warning", "repeated sentence opening",
	"# T\n\nThe system is fast. The system is safe. The system is clear. The system is cheap. The system is small. The system is quiet. The system is quick. The system is ready.\n")
def r_slop011(doc: Doc, ctx: Context) -> list[Finding]:
	sentences = _sentences(doc)
	if len(sentences) < 8:
		return []
	first: dict[str, list[int]] = {}
	for line, sentence in sentences:
		key = " ".join(sentence.lower().split()[:3])
		first.setdefault(key, []).append(line)
	for key, lines in first.items():
		if len(lines) >= max(3, int(0.3 * len(sentences))):
			return [emit(doc, "SLOP011", lines[0],
				f"{len(lines)} of {len(sentences)} sentences open with '{key}'")]
	return []


@rule("SLOP012", "warning", "formulaic section heading", "# T\n\n## Future outlook\n\nText.\n")
def r_slop012(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "SLOP012", h.line, f"formulaic heading '{h.title}'")
		for h in doc.headings if h.title.lower().strip(" :") in FORMULA_HEADINGS]


@rule("SLOP013", "warning", "vague attribution with no citation",
	"# T\n\nExperts say the system works.\n")
def r_slop013(doc: Doc, ctx: Context) -> list[Finding]:
	markers = _markers(doc, ctx.slop_extra)
	return [emit(doc, "SLOP013", i + 1, "vague attribution with no citation")
		for i, row in enumerate(markers) if row["vague"]]


HEDGES = re.compile(r"\b(may|might|could|possibly|perhaps|arguably|seemingly|apparently|"
	r"generally|typically|often|sometimes|relatively|somewhat|likely|probably|potentially)\b", re.I)
NOMINAL = re.compile(r"\b\w{5,}(?:tion|sion|ment|ance|ence|ity|ness)\b", re.I)
STOPWORDS = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "is", "are",
	"was", "were", "be", "been", "it", "this", "that", "as", "at", "by", "from", "we", "you"}


@rule("SLOP015", "warning", "uniform sentence lengths",
	"# T\n\n" + "The system is fast. " * 12 + "\n")
def r_slop015(doc: Doc, ctx: Context) -> list[Finding]:
	sentences = _sentences(doc)
	if len(sentences) < 12:
		return []
	lengths = [len(sentence.split()) for _, sentence in sentences]
	mean = sum(lengths) / len(lengths)
	variance = sum((value - mean) ** 2 for value in lengths) / len(lengths)
	cv = (variance ** 0.5) / mean if mean else 0
	if cv >= 0.25:
		return []
	return [emit(doc, "SLOP015", sentences[0][0],
		f"sentence lengths are uniform (mean {mean:.1f} words, CV {cv:.2f} over {len(lengths)} sentences)")]


@rule("SLOP016", "warning", "hedging density",
	"# T\n\n" + ("word " * 150) + "It may be, it might be, it could possibly be, it is perhaps arguably likely probably potentially generally typically somewhat.\n")
def r_slop016(doc: Doc, ctx: Context) -> list[Finding]:
	stats = _prose_stats(doc)
	words, hedges = stats["words"], stats["hedges"]
	if words < 150:
		return []
	density = hedges * 1000.0 / words
	if density < 30:
		return []
	return [emit(doc, "SLOP016", 1, f"hedging density {density:.1f} per 1000 words")]


@rule("SLOP017", "warning", "nominalisation density",
	"# T\n\n" + ("word " * 150) + "Implementation documentation management organisation development assessment requirement performance improvement agreement maintenance.\n")
def r_slop017(doc: Doc, ctx: Context) -> list[Finding]:
	stats = _prose_stats(doc)
	words, count = stats["words"], stats["nominal"]
	if words < 150:
		return []
	density = count * 1000.0 / words
	if density < 60:
		return []
	return [emit(doc, "SLOP017", 1, f"nominalisation density {density:.1f} per 1000 words")]


@rule("SLOP018", "warning", "long sentences",
	"# T\n\n" + ("This sentence keeps adding another clause and another qualifier until the reader has lost the thread of what it was meant to say in the first place, and then it adds one more clause for good measure so that the point is buried under qualification and repetition. " * 8) + "\n")
def r_slop018(doc: Doc, ctx: Context) -> list[Finding]:
	sentences = _sentences(doc)
	if len(sentences) < 8:
		return []
	lengths = [len(sentence.split()) for _, sentence in sentences]
	mean = sum(lengths) / len(lengths)
	long_share = sum(1 for value in lengths if value > 45) / len(lengths)
	if mean < 35 and long_share < 0.25:
		return []
	return [emit(doc, "SLOP018", sentences[0][0],
		f"long sentences (mean {mean:.1f} words, {long_share:.0%} over 45 words)")]


@rule("SLOP019", "warning", "repeated phrase",
	"# T\n\n" + ("The system will handle every request that arrives at the gateway and it will record the result for the operator. " * 5) + "\n")
def r_slop019(doc: Doc, ctx: Context) -> list[Finding]:
	seen: dict[tuple[str, ...], list[int]] = {}
	for line, sentence in _sentences(doc):
		if len(sentence.split()) < 15:
			continue
		words = re.findall(r"[a-z0-9']+", sentence.lower())
		for index in range(len(words) - 3):
			gram = tuple(words[index:index + 4])
			if all(word in STOPWORDS for word in gram):
				continue
			if any(re.search(r"[0-9_/]", word) for word in gram):
				continue
			seen.setdefault(gram, []).append(line)
	for gram, lines in seen.items():
		if len(lines) >= 5:
			return [emit(doc, "SLOP019", lines[0],
				f"phrase '{' '.join(gram)}' repeated {len(lines)} times")]
	return []


@rule("SLOP020", "warning", "inflating participle clause",
	"# T\n\nThe port opened in 1990, highlighting its role.\n")
def r_slop020(doc: Doc, ctx: Context) -> list[Finding]:
	return [emit(doc, "SLOP020", i + 1,
		f"clause '{match.group(0).lstrip(', ')}' comments on the fact; cut it or state the claim")
		for i, line in enumerate(doc.lines) if doc.prose(i)
		for match in INFLATING.finditer(slop_view(line))]


def _worst_paragraph(doc: Doc, extra: list[str]) -> tuple[int, float] | None:
	markers = _markers(doc, extra)
	best = None
	words = weight = 0
	start = 0
	for i, line in enumerate(doc.lines + [""]):
		prose = i < len(doc.lines) and doc.prose(i)
		if prose and line.strip():
			if not words:
				start = i + 1
			words += len(line.split())
			row = markers[i]
			weight += 2 * len(row["strong"]) + 2 * len(row["filler"]) + 2 * len(row["chatbot"])
			weight += 1 if row["vague"] else 0
			continue
		if words >= 40:
			density = weight * 1000.0 / words
			if best is None or density > best[1]:
				best = (start, density)
		words = weight = 0
	return best


def _paragraph_profiles(doc: Doc, extra: list[str]) -> list[dict[str, Any]]:
	markers = _markers(doc, extra)
	out = []
	words = weight = 0
	start = 0
	parts: list[str] = []
	strong: list[str] = []
	soft: list[str] = []
	for i, line in enumerate(doc.lines + [""]):
		prose = i < len(doc.lines) and doc.prose(i) and line.strip()
		if prose and not line.lstrip().startswith(("#", "|")):
			if not words:
				start = i + 1
			words += len(line.split())
			parts.append(line.strip())
			row = markers[i]
			strong += row["strong"] + row["filler"] + row["chatbot"]
			soft += row["ambiguous"]
			weight += 2 * len(row["strong"]) + 2 * len(row["filler"]) + 2 * len(row["chatbot"])
			if row["vague"]:
				weight += 1
				strong.append("vague attribution")
			continue
		if words >= 10:
			out.append({"line": start, "words": words, "density": weight * 1000.0 / words,
				"markers": sorted(set(strong)), "soft": sorted(set(soft)),
				"text": " ".join(parts)[:140]})
		words = weight = 0
		parts: list[str] = []
	strong: list[str] = []
	soft: list[str] = []
	return out


@rule("SLOP014", "warning", "document slop density",
	"# T\n\n" + ("word " * 120) + "This is a testament. It is important to note that experts say it works. In order to begin, a myriad of things.\n")
def r_slop014(doc: Doc, ctx: Context) -> list[Finding]:
	density, markers, words = _slop_weight(doc, ctx.slop_extra)
	if words < 120 or density <= ctx.cfg.slop_max_density:
		return []
	top = ", ".join(sorted(set(markers))[:5])
	worst = _worst_paragraph(doc, ctx.slop_extra)
	suffix = f"; worst paragraph at line {worst[0]} ({worst[1]:.1f})" if worst else ""
	return [emit(doc, "SLOP014", 1,
		f"slop density {density:.1f} per 1000 words ({len(markers)} markers: {top}){suffix}")]


# --------------------------------------------------------------------------- config


@dataclass
class IgnoreDirective:
	rules: tuple[str, ...]
	start: int
	end: int
	until: date | None
	reason: str
	line: int
	used: bool = False


@dataclass
class Config:
	excludes: list[str] = field(default_factory=lambda: list(DEFAULT_EXCLUDES))
	strict: bool = False
	severity: dict[str, str] = field(default_factory=dict)
	enabled: dict[str, bool] = field(default_factory=dict)
	slop_extra: list[str] = field(default_factory=list)
	slop_max_density: float = 8.0
	global_ignores: list[str] = field(default_factory=list)
	baseline: str | None = None
	link_ttl: int = 7 * 24 * 3600
	allow_hosts: set[str] = field(default_factory=set)
	check_ignores: bool = False
	warnings: list[str] = field(default_factory=list)
	raw: dict[str, Any] = field(default_factory=dict)


CONFIG_KEYS = {"exclude", "ignore", "strict", "rules", "slop", "baseline", "links",
	# optional features
	"enable", "examples", "cli", "refs", "values", "versions", "stale", "absolutes", "types", "glossary",
	"cost", "redundancy", "terms", "voice", "reader", "surfaces"}
# Rule ids owned by optional checks; an ignore for one is not "unused" when its check is off.
OPTIONAL_PREFIXES = ("EX0", "CLI0", "REF0", "NUM0", "VER0", "STALE0", "CONF0", "QUOTE0", "TIME0", "CLAIM002",
	"TYPE0", "ANS0", "SRF0", "TERM0", "GLOSS0", "DUP0", "NAV0", "COST0", "VOICE0")
# Tools run as `docs-qa NAME ...`; a directory with one of these names is checked as `./NAME`.
TOOL_NAMES = ("verify", "rewrite", "reader", "learn-voice", "learn-edits", "pr", "label", "precision", "mcp", "lsp", "hook")


def _has_table(pyproject: Path) -> bool:
	"""Whether pyproject.toml configures docs-qa. An unreadable one counts, so the error is reported."""
	try:
		tools = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("tool") or {}
	except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
		return True
	return "docs-qa" in tools or "docs_qa" in tools


def load_config(root: Path, explicit: Path | None) -> tuple[Config, Path | None]:
	cfg = Config()
	path = None
	shadowed = None
	if explicit:
		path = explicit
	else:
		project, own = root / "pyproject.toml", root / ".docs-qa.toml"
		if project.exists() and (not own.exists() or _has_table(project)):
			path = project
			shadowed = own if own.exists() else None
		elif own.exists():
			path = own
	if path is None or tomllib is None:
		return cfg, path
	try:
		raw = tomllib.loads(path.read_text(encoding="utf-8"))
	except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
		raise SystemExit(f"docs-qa: cannot read {path}: {exc}")
	if path.name == "pyproject.toml":
		raw = (raw.get("tool") or {}).get("docs-qa") or (raw.get("tool") or {}).get("docs_qa") or {}
	cfg.raw = raw
	if shadowed:
		cfg.warnings.append(f"{shadowed}: .docs-qa.toml is ignored because pyproject.toml has [tool.docs-qa]")
	for key in raw:
		if key not in CONFIG_KEYS:
			cfg.warnings.append(f"{path}: unknown config key '{key}' ignored")
	cfg.excludes += [str(item) for item in raw.get("exclude", [])]
	cfg.global_ignores += [str(item).upper() for item in raw.get("ignore", [])]
	cfg.strict = bool(raw.get("strict", False))
	for rule_id, rule_cfg in (raw.get("rules") or {}).items():
		if not isinstance(rule_cfg, dict):
			cfg.warnings.append(f"{path}: rules.{rule_id} must be a table")
			continue
		severity = rule_cfg.get("severity")
		if severity is not None:
			if severity not in SEVERITIES:
				cfg.warnings.append(f"{path}: rules.{rule_id}.severity must be one of {SEVERITIES}")
			else:
				cfg.severity[str(rule_id).upper()] = severity
		if "enabled" in rule_cfg:
			cfg.enabled[str(rule_id).upper()] = bool(rule_cfg["enabled"])
	slop = raw.get("slop") or {}
	cfg.slop_extra = [str(item).lower() for item in slop.get("extra", [])]
	try:
		cfg.slop_max_density = float(slop.get("max_density", cfg.slop_max_density))
	except (TypeError, ValueError):
		cfg.warnings.append(f"{path}: slop.max_density must be a number")
	cfg.baseline = raw.get("baseline")
	links = raw.get("links") or {}
	cfg.link_ttl = int(links.get("ttl", cfg.link_ttl))
	cfg.allow_hosts = {str(item).lower() for item in links.get("allow_hosts", [])}
	return cfg, path


def parse_directives(doc: Doc) -> list[IgnoreDirective]:
	directives: list[IgnoreDirective] = []
	open_blocks: dict[str, IgnoreDirective] = {}
	for i, line in enumerate(doc.lines, 1):
		for match in re.finditer(r"docs-qa:\s*(ignore-file|disable|enable|ignore)\s+(.+)", line, re.I):
			kind = match.group(1).lower()
			rest = match.group(2)
			options = dict(re.findall(r"(\w+)=(\S+)", rest))
			rules_text = re.split(r"\s+(?:until|reason)=", rest)[0].split("-->")[0]
			rules = tuple(token.upper() for token in re.split(r"[,\s]+", rules_text) if token and token.upper() != "--")
			until = None
			if "until" in options:
				try:
					until = date.fromisoformat(options["until"])
				except ValueError:
					until = None
			reason = options.get("reason", "").strip('"')
			if kind == "ignore":
				directives.append(IgnoreDirective(rules, i, i + 1, until, reason, i))
			elif kind == "ignore-file":
				directives.append(IgnoreDirective(rules, 1, len(doc.lines), until, reason, i))
			elif kind == "disable":
				block = IgnoreDirective(rules, i, len(doc.lines), until, reason, i)
				for rule_name in rules:
					open_blocks[rule_name] = block
				directives.append(block)
			elif kind == "enable":
				for rule_name in rules:
					block = open_blocks.pop(rule_name, None)
					if block is not None:
						block.end = min(block.end, i)
	return directives

def directive_suppresses(directives: list[IgnoreDirective], rule_id: str, line: int) -> bool:
	for directive in directives:
		if directive.until is not None and directive.until < TODAY:
			continue
		if not (directive.start <= line <= directive.end):
			continue
		if any(fnmatch.fnmatch(rule_id, token) for token in directive.rules):
			directive.used = True
			return True
	return False


def expired_directives(doc: Doc, directives: list[IgnoreDirective]) -> list[Finding]:
	out = []
	for directive in directives:
		if directive.until is not None and directive.until < TODAY:
			out.append(Finding("warning", "IG001", doc.path, directive.line,
							   f"ignore expired on {directive.until.isoformat()}; the finding is active again"))
	return out


# --------------------------------------------------------------------------- links


def url_allowed(url: str, allow_hosts: set[str]) -> tuple[bool, str]:
	import socket
	from ipaddress import ip_address

	try:
		parts = urlsplit(url)
	except ValueError:
		return False, "unparsable URL"
	if parts.scheme not in ("http", "https"):
		return False, "scheme not allowed"
	host = (parts.hostname or "").lower()
	if not host:
		return False, "no host"
	if host in allow_hosts:
		return True, ""
	if host == "localhost" or host.endswith(".localhost") or host.endswith(".local") or host == "metadata.google.internal":
		return False, "private host"
	try:
		addresses = [ip_address(host)]
	except ValueError:
		try:
			infos = socket.getaddrinfo(host, None)
		except OSError:
			return True, ""
		addresses = []
		for info in infos:
			try:
				addresses.append(ip_address(info[4][0]))
			except ValueError:
				continue
	if not addresses:
		return True, ""
	for address in addresses:
		if (address.is_private or address.is_loopback or address.is_link_local
				or address.is_reserved or address.is_multicast or address.is_unspecified):
			return False, f"resolves to private address {address}"
	return True, ""


def _opener(allow_hosts: set[str]):
	from urllib.request import HTTPRedirectHandler, Request, build_opener

	class _GuardedRedirect(HTTPRedirectHandler):
		def __init__(self, allow_hosts: set[str]):
			super().__init__()
			self.allow_hosts = allow_hosts

		def redirect_request(self, req: Request, fp: IO[bytes], code: int, msg: str, headers: HTTPMessage,
				newurl: str) -> Request | None:
			ok, why = url_allowed(newurl, self.allow_hosts)
			if not ok:
				raise ValueError(f"redirect refused: {why}")
			return super().redirect_request(req, fp, code, msg, headers, newurl)

	return build_opener(_GuardedRedirect(allow_hosts))


def check_url(url: str, timeout: float, allow_hosts: set[str]) -> dict[str, Any]:
	ok, why = url_allowed(url, allow_hosts)
	if not ok:
		return {"status": "blocked", "code": why, "at": time.time()}
	from urllib.request import Request

	opener = _opener(allow_hosts)
	headers = {"User-Agent": f"docs-qa/{VERSION} (+link check)", "Accept": "*/*"}
	code = None
	for method in ("HEAD", "GET"):
		request = Request(url, method=method, headers=headers)
		if method == "GET":
			request.add_header("Range", "bytes=0-0")
		try:
			with opener.open(request, timeout=timeout) as response:
				code = response.status
		except Exception as exc:  # noqa: BLE001 - urllib raises many types
			code = getattr(exc, "code", None)
			if code == 405 and method == "HEAD":
				continue
			if code is None:
				return {"status": "blocked", "code": type(exc).__name__, "at": time.time()}
		break
	if code is None:
		return {"status": "blocked", "code": "no response", "at": time.time()}
	if code < 400:
		status = "ok"
	elif code in (404, 410):
		status = "dead"
	else:
		status = "blocked"
	return {"status": status, "code": code, "at": time.time()}


def load_cache(root: Path) -> dict[str, Any]:
	path = root / ".docs-qa-cache.json"
	try:
		data = json.loads(path.read_text(encoding="utf-8"))
		return data.get("entries", {}) if isinstance(data, dict) else {}
	except (OSError, ValueError):
		return {}


def save_cache(root: Path, entries: dict[str, Any]) -> None:
	path = root / ".docs-qa-cache.json"
	try:
		tmp = path.with_suffix(".tmp")
		tmp.write_text(json.dumps({"version": 1, "entries": entries}, indent=1), encoding="utf-8")
		tmp.replace(path)
	except OSError:
		pass


def external_results(urls: list[str], cfg: Config, refresh: bool, timeout: float,
					 rate: float, cache: dict[str, Any]) -> dict[str, Any]:
	results: dict[str, dict[str, Any]] = {}
	todo: list[str] = []
	for url in urls:
		entry = cache.get(url)
		if not refresh and entry and time.time() - float(entry.get("at", 0)) < cfg.link_ttl:
			results[url] = entry
		else:
			todo.append(url)
	last_host: dict[str, float] = {}
	import threading
	lock = threading.Lock()

	def run(url: str) -> tuple[str, dict[str, Any]]:
		try:
			host = urlsplit(url).hostname or ""
		except ValueError:
			host = ""
		with lock:
			wait = max(0.0, last_host.get(host, 0.0) + rate - time.time())
			last_host[host] = time.time() + wait
		if wait:
			time.sleep(wait)
		return url, check_url(url, timeout, cfg.allow_hosts)

	from concurrent.futures import ThreadPoolExecutor, as_completed

	with ThreadPoolExecutor(max_workers=8) as pool:
		futures = [pool.submit(run, url) for url in todo]
		for future in as_completed(futures):
			url, result = future.result()
			results[url] = result
			cache[url] = result
	return results


# --------------------------------------------------------------------------- engine


@dataclass
class Context:
	root: Path
	cfg: Config
	slop_extra: list[str]
	link_results: dict[str, dict[str, Any]]
	docs: dict[Path, Doc] = field(default_factory=dict)
	warnings: list[str] = field(default_factory=list)

	def parse(self, path: Path) -> Doc | None:
		path = path.resolve()
		if path in self.docs:
			return self.docs[path]
		try:
			text = path.read_text(encoding="utf-8")
		except (OSError, UnicodeDecodeError):
			return None
		doc = parse_document(path, self.root, text)
		self.docs[path] = doc
		return doc


def check_doc(doc: Doc, ctx: Context) -> list[Finding]:
	directives = parse_directives(doc)
	out: list[Finding] = []
	if len(doc.text.encode("utf-8")) > 20 * 1024 * 1024:
		return [Finding("error", "DOC007", doc.path, 1, "file exceeds 20 MiB; docs-qa skipped it")]
	for rule_obj in RULES.values():
		if ctx.cfg.enabled.get(rule_obj.id) is False:
			continue
		if any(fnmatch.fnmatch(rule_obj.id, token) for token in ctx.cfg.global_ignores):
			continue
		findings = rule_obj.fn(doc, ctx)
		severity = ctx.cfg.severity.get(rule_obj.id, rule_obj.severity)
		for finding in findings:
			if directive_suppresses(directives, finding.rule, finding.line):
				continue
			if severity != finding.severity:
				finding = replace(finding, severity=severity)
			out.append(finding)
	out.extend(expired_directives(doc, directives))
	if ctx.cfg.check_ignores:
		for directive in directives:
			if directive.until is not None and directive.until < TODAY:
				continue
			where = "file" if directive.end >= len(doc.lines) and directive.start == 1 else "line"
			if not directive.used and not any(name.startswith(OPTIONAL_PREFIXES) for name in directive.rules):
				out.append(Finding("warning", "IG002", doc.path, directive.line,
								   f"ignore directive for {', '.join(directive.rules)} matched nothing"))
			if where == "file" and not directive.reason:
				out.append(Finding("warning", "IG003", doc.path, directive.line,
								   "file-level ignore has no reason=; say why it is permanent"))
	return out


def is_excluded(rel: str, patterns: list[str]) -> bool:
	parts = Path(rel).parts
	if parts and parts[0] in ROOT_BUILD_DIRS:
		return True
	for pattern in patterns:
		if "/" not in pattern:
			if pattern in parts:
				return True
		elif (fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(rel, f"**/{pattern}")
			  or fnmatch.fnmatch(rel, f"{pattern}/**")):
			return True
	return False


def collect_files(root: Path, paths: list[Path], excludes: list[str]) -> list[Path]:
	files: list[Path] = []
	for path in paths:
		if path.is_dir():
			files.extend(path.rglob("*.md"))
		elif path.suffix.lower() == ".md":
			files.append(path)
	unique = {}
	for path in files:
		try:
			rel = path.resolve().relative_to(root).as_posix()
		except ValueError:
			rel = path.name
		if not is_excluded(rel, excludes):
			unique[path.resolve()] = path
	return sorted(unique.values(), key=lambda p: str(p))


def check_one(path_text: str, root_text: str, cfg: Config) -> list[dict[str, Any]]:
	path, root = Path(path_text), Path(root_text)
	try:
		text = path.read_text(encoding="utf-8")
	except UnicodeDecodeError:
		return [{"rule": "DOC000", "severity": "error", "path": rel_path(path, root), "line": 1,
			"column": 1, "message": "file is not UTF-8"}]
	except OSError as exc:
		return [{"rule": "DOC008", "severity": "error", "path": rel_path(path, root), "line": 1,
			"column": 1, "message": f"cannot read file: {exc.strerror}"}]
	doc = parse_document(path, root, text)
	ctx = Context(root, cfg, cfg.slop_extra, {})
	ctx.docs[doc.path.resolve()] = doc
	return [finding.as_dict(root) for finding in check_doc(doc, ctx)]


def changed_files(root: Path, base: str | None) -> tuple[list[Path] | None, str]:
	import subprocess

	def git(*args: str):
		return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
	if git("rev-parse", "--is-inside-work-tree").returncode != 0:
		return None, f"not a git repository: {root}"
	if not base:
		for candidate in ("origin/main", "origin/master", "HEAD~1"):
			found = git("merge-base", candidate, "HEAD")
			if found.returncode == 0 and found.stdout.strip():
				base = found.stdout.strip()
				break
	if not base:
		return None, "no base commit; pass --base"
	diff = git("diff", "--name-only", "--diff-filter=ACMR", "-z", base, "--", "*.md")
	if diff.returncode != 0:
		return None, diff.stderr.strip() or "git diff failed"
	names = [name for name in diff.stdout.split("\0") if name]
	untracked = git("ls-files", "--others", "--exclude-standard", "-z", "--", "*.md")
	if untracked.returncode == 0:
		names += [name for name in untracked.stdout.split("\0") if name]
	files = []
	for name in dict.fromkeys(names):
		path = (root / name).resolve()
		if path.is_file() and path.suffix.lower() == ".md":
			files.append(path)
	return sorted(files), base


ASSET_SUFFIX = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".heic", ".pdf"}


def asset_findings(root: Path, docs: list[Doc]) -> tuple[list[Finding], int]:
	"""Report provenance metadata carried by linked local assets. Detection only."""
	out: list[Finding] = []
	seen: set[Path] = set()
	for doc in docs:
		for link in doc.links:
			target = link.target.split("#", 1)[0].split("?", 1)[0]
			if not target or target.startswith(("http://", "https://", "mailto:")):
				continue
			path = (root / target.lstrip("/")) if target.startswith("/") else (doc.path.parent / target)
			try:
				path = path.resolve()
				path.relative_to(root.resolve())
			except (OSError, ValueError):
				continue
			if path.suffix.lower() not in ASSET_SUFFIX or path in seen or not path.is_file():
				continue
			seen.add(path)
			try:
				if path.stat().st_size > 20 * 1024 * 1024:
					continue
				raw = path.read_bytes()
			except OSError:
				continue
			lower = raw.lower()
			kinds = []
			if b"c2pa" in lower or b"cabx" in lower:
				kinds.append("C2PA provenance")
			if b"exif\x00\x00" in raw or b"eXIf" in raw:
				kinds.append("EXIF")
			if b"xmpmeta" in lower or b"ns.adobe.com/xap/1.0" in lower:
				kinds.append("XMP")
			if kinds:
				severity = "warning"
				out.append(Finding(severity, "ASSET001", doc.path, link.line,
					f"linked asset carries {' and '.join(kinds)}: {target}", link.col))
	return out, len(seen)


def run(root: Path, files: list[Path], cfg: Config, links: bool, refresh: bool,
		timeout: float, rate: float, max_links: int, jobs: int = 1,
		assets: bool = False, review: bool = False) -> tuple[list[Finding], dict[str, Any]]:
	stats: dict[str, Any] = {"files": len(files), "links_checked": 0, "links_skipped": 0, "jobs": jobs,
		"assets_scanned": 0}
	if jobs > 1 and not links and len(files) > 1:
		rows: list[dict[str, Any]] = []
		try:
			from concurrent.futures import ProcessPoolExecutor

			with ProcessPoolExecutor(max_workers=jobs) as pool:
				for part in pool.map(check_one, [str(p) for p in files], [str(root)] * len(files),
						[cfg] * len(files), chunksize=8):
					rows.extend(part)
			findings = [Finding(row["severity"], row["rule"], root / row["path"], row["line"],
				row["message"], row["column"]) for row in rows]
			return findings, stats
		except Exception as exc:  # noqa: BLE001 - a worker may die on a huge or malformed file
			stats["fallback"] = type(exc).__name__
	ctx = Context(root, cfg, cfg.slop_extra, {})
	docs: list[Doc] = []
	findings: list[Finding] = []
	for path in files:
		try:
			text = path.read_text(encoding="utf-8")
		except UnicodeDecodeError:
			findings.append(Finding("error", "DOC000", path, 1, "file is not UTF-8"))
			continue
		except OSError as exc:
			findings.append(Finding("error", "DOC008", path, 1, f"cannot read file: {exc.strerror}"))
			continue
		doc = parse_document(path, root, text)
		docs.append(doc)
	if links:
		urls: list[str] = []
		for doc in docs:
			for link in doc.links:
				if link.target.startswith(("http://", "https://")) and link.target not in urls:
					urls.append(link.target)
		stats["links_skipped"] = max(0, len(urls) - max_links)
		cache = load_cache(root)
		ctx.link_results = external_results(urls[:max_links], cfg, refresh, timeout, rate, cache)
		save_cache(root, cache)
		stats["links_checked"] = len(ctx.link_results)
	for doc in docs:
		ctx.docs[doc.path.resolve()] = doc
	for doc in docs:
		findings.extend(check_doc(doc, ctx))
	if assets:
		extra, scanned = asset_findings(root, docs)
		findings.extend(extra)
		stats["assets_scanned"] = scanned
	if review:
		stats["docs"] = docs
	return findings, stats


def apply_baseline(findings: list[Finding], root: Path, path: Path) -> tuple[list[Finding], list[str]]:
	try:
		data = json.loads(path.read_text(encoding="utf-8"))
	except (OSError, ValueError):
		return findings, [f"{path}: baseline unreadable; ignored"]
	entries = data.get("findings", []) if isinstance(data, dict) else []
	known = {entry.get("fingerprint"): entry for entry in entries if isinstance(entry, dict)}
	kept: list[Finding] = []
	used: set[str] = set()
	for finding in findings:
		fingerprint = finding.fingerprint(rel_path(finding.path, root))
		if fingerprint in known:
			used.add(fingerprint)
			continue
		kept.append(finding)
	stale = [f"baseline entry {fp} no longer matches anything" for fp in known if fp not in used]
	return kept, stale


def write_baseline(findings: list[Finding], root: Path, path: Path) -> None:
	entries = []
	for finding in findings:
		try:
			rel = finding.path.resolve().relative_to(root).as_posix()
		except ValueError:
			rel = finding.path.name
		entries.append({"rule": finding.rule, "path": rel, "message": finding.message,
						"fingerprint": finding.fingerprint(rel)})
	payload = {"version": 1, "tool": f"docs-qa/{VERSION}",
			   "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
			   "findings": sorted(entries, key=lambda e: (e["path"], e["rule"], e["message"]))}
	path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
# --------------------------------------------------------------------------- fix


def strip_carriers(text: str) -> str:
	"""Remove invisible carriers, keeping joiners and the emoji variation selector inside emoji."""
	out = []
	for index, char in enumerate(text):
		code = ord(char)
		if code in BIDI or code in TAG_RANGE:
			continue
		if code in VARIATION:
			before = text[index - 1] if index > 0 else ""
			if char == "\ufe0f" and before and is_emoji(before):
				out.append(char)
			continue
		if code in INVISIBLE:
			if code == 0x200D:
				before = text[index - 1] if index > 0 else ""
				after = text[index + 1] if index + 1 < len(text) else ""
				if before and after and is_emoji(before) and is_emoji(after):
					out.append(char)
			continue
		out.append(char)
	return "".join(out)


QUOTES = {"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"}
FILLER_FIX = [
	(r"\bin order to\b", "to"),
	(r"\bdue to the fact that\b", "because"),
	(r"\bat this point in time\b", "now"),
	(r"\bin the event that\b", "if"),
	(r"\bit should be noted that\s*", ""),
	(r"\bit is important to note that\s*", ""),
	(r"\bit is worth noting that\s*", ""),
	(r"\bat the end of the day,\s*", "In the end, "),
	(r"\ba myriad of\b", "many"),
	(r"\ba plethora of\b", "many"),
	(r"\bhas the ability to\b", "can"),
]
SLOP_FIX = [
	(r"\bserves as(?= (?:a|an|the)\b)", "is"),
	(r"\bstands as(?= (?:a|an|the)\b)", "is"),
	(r"\bin the heart of\b", "in"),
	(r"\ba testament to\b", "evidence of"),
]
# Applied only with --rewrite-slop. Marketing words with no literal or technical sense only:
# "harness", "underscore" or "elevate" are somebody's real term, and swapping them changes meaning.
SLOP_REWRITE = [
	(r"\bworld-class\b", "excellent"),
	(r"\bbest-in-class\b", "leading"),
	(r"\bcutting-edge\b", "advanced"),
	(r"\bgroundbreaking\b", "new"),
	(r"\brevolutionize\b", "change"),
	(r"\btransformative\b", "significant"),
	(r"\bgame-changing\b", "significant"),
	(r"\bboasts\b", "has"),
	(r"\bnestled\b", "located"),
	(r"\bdelve into\b", "examine"),
	(r"\bever-evolving\b", "changing"),
	(r"\bfast-paced world\b", "world"),
	(r"\bin today's world\b", "today"),
	(r"\bunlock the potential\b", "make the most"),
	(r"\bnavigate the complexities\b", "handle"),
	(r"\bsupercharge\b", "speed up"),
	(r"\bunleash\b", "release"),
]

# Whole chatbot sentences and interjections. Anything that carries content is left for a person.
CHAT_ARTIFACT = re.compile(
	r"(?:(?:great question|of course|certainly|absolutely)!"
	r"|you're absolutely right[.!]"
	r"|i hope this helps(?: you)?[.!]"
	r"|let me know if you(?:(?:'d| would) like [^.;:!?]*"
	r"| have (?:any )?(?:(?:other|more|further) )?questions"
	r"| need (?:any )?(?:further|more|additional) (?:help|assistance|information|details))[.!?]"
	r"|would you like me to [^.;:!?]*\?"
	r"|(?:let's|let us) dive in[.!:]"
	r"|without further ado[,.:])"
	r"(?=\s|$)[ \t]*", re.I)
SENTENCE_START = re.compile(r"(?:^\s*(?:(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?)?[*_]{0,2}|[.!?:]\s+)$")
PLAIN_WORD = re.compile(r"[a-z][a-z']*(?=[\s,.;:!?]|$)")


def _capitalise_first(text: str) -> str:
	"""Capitalise an ordinary lowercase word; leave identifiers such as iOS or npm_config alone."""
	return text[:1].upper() + text[1:] if PLAIN_WORD.match(text) else text


def _strip_artifacts(line: str) -> str:
	if line.lstrip().startswith((">", "#", "|")):
		return line
	pos = 0
	while True:
		match = CHAT_ARTIFACT.search(line, pos)
		if not match:
			return line
		start = match.start()
		protected = any(m.start() <= start < m.end()
			for pattern in (CODE_SPAN, QUOTED) for m in pattern.finditer(line))
		if protected or not SENTENCE_START.search(line[:start]):
			pos = match.end()
			continue
		line = line[:start] + _capitalise_first(line[match.end():])
		pos = start


# What an automatic edit must never change.
PROTECTED = re.compile(
	r"`[^`]*`|https?://[^\s)>\]]+[^\s)>\].,;:]|\"[^\"\n]*\"|\d+(?:[.,]\d+)*"
	r"|\b(?:not|no|never|none|nothing|without|cannot|nor)\b|n't\b", re.I)


def _protected_tokens(line: str) -> Counter[str]:
	for char, straight in QUOTES.items():
		line = line.replace(char, straight)
	line = re.sub(r"without further ado", "", line, flags=re.I)  # an announcement, not a negation
	return Counter(token.lower() for token in PROTECTED.findall(line))


def _map_outside_code(line: str, fn: Callable[[str], str]) -> str:
	parts: list[str] = []
	pos = 0
	for match in CODE_SPAN.finditer(line):
		parts.append(fn(line[pos:match.start()]))
		parts.append(match.group(0))
		pos = match.end()
	parts.append(fn(line[pos:]))
	return "".join(parts)


def _replace_keep_case(pattern: str, replacement: str, text: str, words: bool = False) -> str:
	"""Replace, keeping the sentence's capital. words=True also spares names and compounds."""
	out: list[str] = []
	pos, capitalise = 0, False
	for match in re.finditer(pattern, text, re.I):
		chunk = text[pos:match.start()]
		out.append(_capitalise_first(chunk) if capitalise else chunk)
		pos, capitalise = match.end(), False
		found = match.group(0)
		at_start = bool(SENTENCE_START.search(text[:match.start()]))
		if words and (text[:match.start()].endswith("-") or text[match.end():].startswith("-")
				or (found[:1].isupper() and not at_start)):
			out.append(found)
		elif not replacement:
			capitalise = found[:1].isupper()
			out.append("")
		elif found[:1].isupper():
			out.append(replacement[:1].upper() + replacement[1:])
		else:
			out.append(replacement)
	rest = text[pos:]
	out.append(_capitalise_first(rest) if capitalise else rest)
	return "".join(out)


ARTICLE = re.compile(r"\b([Aa]) ((?!one\b|once\b|eu)[aeioAEIO][A-Za-z'-]*)")


def _fix_articles(text: str) -> str:
	def sub(match: re.Match[str]) -> str:
		article = "An" if match.group(1) == "A" else "an"
		return f"{article} {match.group(2)}"
	return ARTICLE.sub(sub, text)


def fix_text(doc: Doc, prose: bool = True, carriers: bool = True, metadata: bool = False,
		rewrite_slop: bool = False) -> tuple[str, int]:
	changes = 0
	lines: list[str] = []
	for i, original in enumerate(doc.lines):
		line = strip_carriers(original) if carriers else original
		if line != original:
			changes += 1
		if not prose:
			lines.append(line)
			continue
		if not doc.prose(i):
			lines.append(line)
			continue

		words_only = rewrite_slop and not original.lstrip().startswith((">", "#", "|"))

		def transform(text: str) -> str:
			for char, straight in QUOTES.items():
				text = text.replace(char, straight)
			for char, _ in UNUSUAL_SPACE.items():
				text = text.replace(chr(char), " ")
			for pattern, replacement in FILLER_FIX + SLOP_FIX:
				text = _replace_keep_case(pattern, replacement, text)
			if words_only:
				def outside_quotes(chunk: str) -> str:
					rewritten = chunk
					for pattern, replacement in SLOP_REWRITE:
						rewritten = _replace_keep_case(pattern, replacement, rewritten, words=True)
					return _fix_articles(rewritten) if rewritten != chunk else chunk
				parts: list[str] = []
				pos = 0
				for quoted in QUOTED.finditer(text):
					parts.append(outside_quotes(text[pos:quoted.start()]))
					parts.append(quoted.group(0))
					pos = quoted.end()
				parts.append(outside_quotes(text[pos:]))
				text = "".join(parts)
			return text

		if rewrite_slop and original.lstrip().startswith(">"):
			lines.append(line)
			continue
		edited = _strip_artifacts(_map_outside_code(line, transform))
		if not (edited.endswith("  ") and not edited.endswith("   ")):
			edited = edited.rstrip()
		if edited != line.rstrip() and _protected_tokens(edited) != _protected_tokens(line):
			edited = line.rstrip()
		if edited != line:
			changes += line == original
		if line.strip() and re.fullmatch(r"\s*(?:[-*+]|\d+[.)])?\s*", edited) and edited != line.rstrip():
			continue
		lines.append(edited)

	collapsed: list[str] = []
	blank_run = 0
	fenced = False
	for line in lines:
		if FENCE.match(line):
			fenced = not fenced
		if not line.strip() and not fenced:
			blank_run += 1
			if blank_run > 2:
				changes += 1
				continue
		else:
			blank_run = 0
		collapsed.append(line)
	if metadata:
		stripped = _strip_metadata_lines(doc, collapsed)
		changes += sum(1 for before, after in zip(collapsed, stripped) if before != after)
		changes += max(0, len(collapsed) - len(stripped))
		collapsed = stripped
	text = doc.newline.join(collapsed).rstrip() + doc.newline
	return text, changes


META_KEY = re.compile(r"^\s*(generator|model|tool|assistant|ai_model|prompt|system_prompt)\s*:", re.I)
META_COMMENT = re.compile(r"(generated (with|by)|written (with|by)|created (with|by))[^.]{0,60}"
	r"(chatgpt|claude|copilot|gemini|gpt|language model|ai assistant)", re.I)


def _strip_metadata_lines(doc: Doc, lines: list[str]) -> list[str]:
	out = []
	for i, line in enumerate(lines):
		if doc.front_matter and doc.front_matter[0] <= i < doc.front_matter[1] and META_KEY.match(line):
			continue
		if "<!--" in line and META_COMMENT.search(line):
			line = re.sub(r"<!--.*?-->", "", line).rstrip()
			if not line.strip():
				continue
		out.append(line)
	return out


# --------------------------------------------------------------------------- output


@lru_cache(maxsize=8192)
def rel_path(path: Path, root: Path) -> str:
	for candidate in (root.resolve(), root):
		try:
			return path.resolve().relative_to(candidate).as_posix()
		except ValueError:
			try:
				return path.relative_to(candidate).as_posix()
			except ValueError:
				continue
	return str(path)


def render_slop_review(docs: list[Doc], root: Path, limit: int, extra: list[str]) -> str:
	lines = ["Slop review: the mechanical profile, for a person to judge.", ""]
	for doc in docs:
		stats = _prose_stats(doc)
		sentences = _sentences(doc)
		lengths = [len(sentence.split()) for _, sentence in sentences]
		mean = sum(lengths) / len(lengths) if lengths else 0
		variance = sum((value - mean) ** 2 for value in lengths) / len(lengths) if lengths else 0
		cv = (variance ** 0.5) / mean if mean else 0
		markers = _markers(doc, extra)
		weight = sum(2 * (len(row["strong"]) + len(row["filler"]) + len(row["chatbot"]))
			+ (1 if row["vague"] else 0) for row in markers)
		density = weight * 1000.0 / stats["words"] if stats["words"] else 0
		lines.append(rel_path(doc.path, root))
		lines.append(f"  {stats['words']} words; density {density:.1f} per 1000; "
			f"sentences {len(lengths)} (mean {mean:.1f}, CV {cv:.2f}); "
			f"hedges {stats['hedges'] * 1000.0 / stats['words'] if stats['words'] else 0:.1f} per 1000; "
			f"nominalisations {stats['nominal'] * 1000.0 / stats['words'] if stats['words'] else 0:.1f} per 1000")
		profiles = _paragraph_profiles(doc, extra)
		if not profiles:
			lines.append("  no paragraph of 10 words or more")
		for row in sorted(profiles, key=lambda item: item["density"], reverse=True)[:limit]:
			markers_text = ", ".join(row["markers"][:4]) or "none"
			soft_text = f"; soft: {', '.join(row['soft'][:4])}" if row["soft"] else ""
			lines.append(f"  line {row['line']}: {row['words']} words, density {row['density']:.1f}, "
				f"markers: {markers_text}{soft_text}")
			lines.append(f"    {row['text']}")
		lines.append("")
	lines += [
		"Reader test (docs/READER-TEST.md):",
		"  1. Summarise each paragraph in one sentence. Cut what restates the heading or another paragraph.",
		"  2. For every claim, name the evidence, number or example behind it.",
		"  3. Ask what it would cost the writer to be wrong about this paragraph.",
		"  4. Find the hard part. Equal depth everywhere means it was not found.",
		"  5. Read it aloud. Uniform rhythm and over-explanation are audible.",
	]
	return "\n".join(lines)


def render_text(findings: list[Finding], root: Path, errors_only: bool) -> str:
	shown = [f for f in findings if f.severity == "error"] if errors_only else findings
	rows = []
	for finding in sorted(shown, key=lambda f: (rel_path(f.path, root), f.line, f.rule)):
		rows.append(f"{rel_path(finding.path, root)}:{finding.line}: {finding.severity} "
					f"{finding.rule} {finding.message}")
	return "\n".join(rows)


def render_json(findings: list[Finding], root: Path, stats: dict[str, Any], elapsed: float) -> str:
	errors = sum(1 for f in findings if f.severity == "error")
	return json.dumps({
		"tool": "docs-qa", "version": VERSION,
		"summary": {"errors": errors, "warnings": len(findings) - errors,
					"files": stats.get("files", 0), "elapsed_s": round(elapsed, 3)},
		"findings": [f.as_dict(root) for f in sorted(findings, key=lambda f: (rel_path(f.path, root), f.line, f.rule))],
	}, indent=2)


def render_sarif(findings: list[Finding], root: Path) -> str:
	levels = {"error": "error", "warning": "warning", "note": "note"}
	results = []
	for finding in sorted(findings, key=lambda f: (rel_path(f.path, root), f.line, f.rule)):
		results.append({
			"ruleId": finding.rule,
			"level": levels.get(finding.severity, "warning"),
			"message": {"text": finding.message},
			"locations": [{"physicalLocation": {
				"artifactLocation": {"uri": rel_path(finding.path, root)},
				"region": {"startLine": finding.line, "startColumn": finding.col}}}],
			"partialFingerprints": {"docsQa/v1": finding.fingerprint(rel_path(finding.path, root))},
		})
	rules = [{"id": item.id, "name": item.id,
			  "shortDescription": {"text": item.summary},
			  "defaultConfiguration": {"level": levels.get(item.severity, "warning")},
			  "properties": {"tags": list(item.tags), "fixable": item.fixable}}
			 for item in RULES.values()]
	return json.dumps({
		"$schema": "https://json.schemastore.org/sarif-2.1.0.json",
		"version": "2.1.0",
		"runs": [{"tool": {"driver": {"name": "docs-qa", "version": VERSION,
									  "rules": rules}},
				  "results": results}],
	}, indent=2)


def render_junit(findings: list[Finding], root: Path) -> str:
	from xml.sax.saxutils import escape
	by_file: dict[str, list[Finding]] = {}
	for finding in findings:
		by_file.setdefault(rel_path(finding.path, root), []).append(finding)
	lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<testsuites name="docs-qa">',
		f'  <testsuite name="docs-qa" tests="{len(by_file)}" failures="{len(findings)}">']
	for path, items in sorted(by_file.items()):
		lines.append(f'    <testcase classname="docs-qa" name="{escape(path)}">')
		for finding in items:
			message = escape(f"{finding.rule} {finding.message}")
			body = escape(f"{path}:{finding.line}: {finding.rule} {finding.message}")
			lines.append(f'      <failure type="{finding.rule}" message="{message}">{body}</failure>')
		lines.append('    </testcase>')
	lines += ['  </testsuite>', '</testsuites>']
	return "\n".join(lines)


def render_github(findings: list[Finding], root: Path) -> str:
	def esc(value: str) -> str:
		return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
	out = []
	for finding in sorted(findings, key=lambda f: (rel_path(f.path, root), f.line, f.rule)):
		level = "error" if finding.severity == "error" else "warning"
		out.append(f"::{level} file={rel_path(finding.path, root)},line={finding.line},"
				   f"col={finding.col},title={finding.rule}::{esc(finding.message)}")
	return "\n".join(out)


def render_statistics(findings: list[Finding]) -> str:
	counts: dict[str, int] = {}
	for finding in findings:
		counts[finding.rule] = counts.get(finding.rule, 0) + 1
	width = max([len(rule) for rule in counts] + [4])
	return "\n".join(f"{rule:<{width}}  {count:>6}" for rule, count in sorted(counts.items()))


# --------------------------------------------------------------------------- canary


CANARY_LINKS = {
	"https://example.com": {"status": "dead", "code": 404, "at": 0},
	"https://example.org": {"status": "blocked", "code": 403, "at": 0},
}


def canary() -> int:
	failures: list[str] = []
	clean = "# Clean document\n\nA short paragraph with [the clean target](clean.md).\n"
	import tempfile

	with tempfile.TemporaryDirectory() as tmp:
		root = Path(tmp)
		(root / "clean.md").write_text("# Clean target\n\nText.\n", encoding="utf-8")
		(root / "cased.md").write_text("# Cased\n\nText.\n", encoding="utf-8")
		cfg = Config(excludes=[])
		ctx = Context(root, cfg, [], dict(CANARY_LINKS))
		clean_doc = parse_document(root / "clean.md", root, clean)
		ctx.docs[clean_doc.path.resolve()] = clean_doc
		clean_findings = check_doc(clean_doc, ctx)
		if clean_findings:
			failures.append(f"clean document produced {len(clean_findings)} finding(s): "
							+ "; ".join(f"{f.rule} {f.message}" for f in clean_findings[:3]))
		checked = 0
		for item in RULES.values():
			if item.canary is None:
				failures.append(f"{item.id} has no canary")
				continue
			checked += 1
			path = root / f"canary-{item.id.lower()}.md"
			path.write_text(item.canary, encoding="utf-8")
			doc = parse_document(path, root, item.canary)
			findings = [f for f in check_doc(doc, ctx) if f.rule == item.id]
			if not findings:
				failures.append(f"{item.id} did not fire on its canary")
	if failures:
		print("canary failed:", file=sys.stderr)
		for failure in failures:
			print(f"  {failure}", file=sys.stderr)
		return 1
	print(f"canary: {checked}/{checked} rules caught a planted defect; clean document produced none")
	return 0


# --------------------------------------------------------------------------- cli


def list_rules() -> int:
	for item in RULES.values():
		marker = "fixable" if item.fixable else ""
		print(f"{item.id:<8} {item.severity:<8} {marker:<8} {item.summary}")
	return 0


def explain(rule_id: str, root: Path = Path(".")) -> int:
	rule_id = rule_id.upper()
	measured = root / ".docs-qa-precision.json"
	if measured.is_file():
		from docsqa_ext import trust
		row = trust.load_precision(measured).get(rule_id)
		if row:
			print(trust.describe(rule_id, row))
	item = RULES.get(rule_id)
	if item is None:
		import docsqa_ext
		docsqa_ext.load()
		for check in docsqa_ext.CHECKS.values():
			if rule_id in check.rules:
				severity, summary = check.rules[rule_id]
				print(f"{rule_id}  {severity}\n{summary}\n\noptional: --check {check.name}"
					+ (" --allow-exec" if check.needs_exec else ""))
				return 0
		print(f"docs-qa: no rule {rule_id}", file=sys.stderr)
		return 2
	print(f"{item.id}  {item.severity}\n{item.summary}\n")
	print(f"tags: {', '.join(item.tags) or 'none'}\nfixable: {'yes' if item.fixable else 'no'}\n")
	if item.canary:
		print("canary:\n")
		print(item.canary)
	return 0


def main(argv: list[str] | None = None) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa", description="QA Markdown documents before human review.")
	parser.add_argument("paths", nargs="*", help="files or directories; defaults to the root")
	parser.add_argument("--stdin", action="store_true", help="check text from standard input, for commit messages and PR bodies")
	parser.add_argument("--root", type=Path, default=Path("."), help="repository root for excludes and links")
	parser.add_argument("--config", type=Path, help="config file (else pyproject.toml or .docs-qa.toml)")
	parser.add_argument("--exclude", action="append", default=[], help="extra glob to exclude")
	parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
	parser.add_argument("--format", choices=("text", "json", "sarif", "github", "junit", "agent"), default="text")
	parser.add_argument("-j", "--jobs", type=int, default=0, help="worker processes for file checks (0 = CPU count for 200+ files, else 1)")
	parser.add_argument("--changed", action="store_true", help="check Markdown files changed since --base")
	parser.add_argument("--base", help="git revision for --changed (default: merge-base with origin/main)")
	parser.add_argument("--json", action="store_true", help="alias for --format json")
	parser.add_argument("-o", "--output", type=Path, help="write the report here instead of stdout")
	parser.add_argument("--errors-only", action="store_true", help="print errors and the summary only")
	parser.add_argument("--statistics", action="store_true", help="count findings by rule")
	parser.add_argument("--quiet", action="store_true", help="print the summary only")
	parser.add_argument("--baseline", type=Path, help="suppress findings recorded in this baseline")
	parser.add_argument("--update-baseline", action="store_true", help="write the baseline from current findings")
	parser.add_argument("--check-ignores", action="store_true", help="report unused and reasonless ignore directives")
	parser.add_argument("--fix", action="store_true", help="apply safe fixes (whitespace, quotes, filler, artifacts, carriers)")
	parser.add_argument("--strip-watermarks", action="store_true", help="remove invisible carrier characters only")
	parser.add_argument("--rewrite-slop", action="store_true", help="with --fix, replace stock phrases with neutral wording")
	parser.add_argument("--strip-metadata", action="store_true", help="remove tool metadata from front matter and comments")
	parser.add_argument("--slop-score", action="store_true", help="report slop density for every document")
	parser.add_argument("--slop-review", action="store_true", help="print a per-paragraph slop profile and the reader test")
	parser.add_argument("--review-limit", type=int, default=5, help="paragraphs shown per document in --slop-review")
	parser.add_argument("--diff", action="store_true", help="with --fix, print the diff and do not write")
	parser.add_argument("--links", action="store_true", help="check external links (network; off by default)")
	parser.add_argument("--assets", action="store_true", help="inspect linked images and PDFs for C2PA, EXIF and XMP metadata")
	parser.add_argument("--refresh", action="store_true", help="ignore the link cache")
	parser.add_argument("--timeout", type=float, default=10.0, help="per-request timeout in seconds")
	parser.add_argument("--rate", type=float, default=0.5, help="seconds between requests to one host")
	parser.add_argument("--max-links", type=int, default=300, help="most external URLs to check")
	parser.add_argument("--list-rules", action="store_true", help="print the rule catalogue")
	parser.add_argument("--explain", metavar="RULE", help="describe one rule, with its canary")
	parser.add_argument("--version", action="version", version=f"docs-qa {VERSION}")
	parser.add_argument("--canary", action="store_true", help="prove every rule catches a planted defect")
	parser.add_argument("--check", metavar="NAMES", help="also run these optional checks (comma separated)")
	parser.add_argument("--allow-exec", action="store_true", help="let checks run commands from this repository")
	parser.add_argument("--surfaces", action="store_true",
		help="also check docstrings, comments, error strings, .mdx and .docx (same as --check surfaces)")
	parser.add_argument("--demote", type=Path, metavar="FILE", help="lower rules that a precision file shows to be weak")
	parser.add_argument("--scores", action="store_true", help="print integrity, truth, usability and style scores")
	parser.add_argument("--ratchet", type=Path, metavar="FILE", help="fail when a file's score drops below its recorded best")
	argv = sys.argv[1:] if argv is None else list(argv)
	if argv[:1] == ["--root"] and argv[2:3] and argv[2] in TOOL_NAMES:
		argv = [*argv[2:], "--root", argv[1]]
	if argv and argv[0] in TOOL_NAMES:
		import docsqa_ext.tools
		return docsqa_ext.run_tool(argv[0], argv[1:])
	args = parser.parse_args(argv)

	if args.canary:
		status = canary()
		import docsqa_ext
		failures, count = docsqa_ext.canary()
		for failure in failures:
			print(f"  {failure}", file=sys.stderr)
		if not failures:
			print(f"canary: {count}/{count} optional rules caught a planted defect; clean fixtures produced none")
		return 1 if failures else status
	if args.list_rules:
		return list_rules()
	if args.explain:
		return explain(args.explain, args.root)

	root = args.root.resolve()
	if args.slop_review and (args.format != "text" or args.json):
		print("docs-qa: --slop-review writes a text report; use --format text", file=sys.stderr)
		return 2
	if not root.exists():
		print(f"docs-qa: root does not exist: {root}", file=sys.stderr)
		return 2
	try:
		cfg, config_path = load_config(root, args.config)
	except SystemExit as exc:
		print(str(exc), file=sys.stderr)
		return 2
	cfg.excludes += args.exclude
	cfg.strict = cfg.strict or args.strict
	cfg.check_ignores = args.check_ignores
	if args.slop_score:
		cfg.slop_max_density = 0.0
	findings: list[Finding] = []
	stats: dict[str, Any] = {}
	changed_paths: list[Path] | None = None
	started = time.time()
	if args.stdin:
		if args.paths or args.changed:
			print("docs-qa: --stdin cannot be combined with paths or --changed", file=sys.stderr)
			return 2
		if args.fix or args.strip_watermarks or args.strip_metadata or args.rewrite_slop:
			print("docs-qa: --stdin reports findings; it does not edit standard input", file=sys.stderr)
			return 2
		text = sys.stdin.read()
		doc = parse_document(Path("<stdin>"), root, text)
		ctx = Context(root, cfg, cfg.slop_extra, {})
		ctx.docs[doc.path] = doc
		findings = [f for f in check_doc(doc, ctx)
			if f.rule not in {"LINK001", "LINK002", "LINK003", "LINK007"}]
		findings.extend(Finding("warning", "CFG001", config_path or root, 1, message) for message in cfg.warnings)
		stats = {"files": 1, "links_checked": 0, "links_skipped": 0, "jobs": 1, "assets_scanned": 0,
			"docs": [doc]}
		files: list[Path] = []
	elif args.changed:
		changed_paths, base = changed_files(root, args.base)
		if changed_paths is None:
			print(f"docs-qa: {base}", file=sys.stderr)
			return 2
		files = collect_files(root, changed_paths, cfg.excludes)
		if not args.quiet:
			print(f"docs-qa: {len(files)} changed Markdown file(s) since {base[:12]}", file=sys.stderr)
	else:
		paths = [Path(p) for p in args.paths] or [root]
		files = collect_files(root, paths, cfg.excludes)
	if not args.stdin:
		jobs = 1 if args.slop_review else (args.jobs if args.jobs > 0 else ((os.cpu_count() or 1) if len(files) >= 200 else 1))
		if args.fix or args.strip_watermarks or args.strip_metadata or args.rewrite_slop:
			fixed = 0
			for path in files:
				try:
					text = path.read_text(encoding="utf-8")
				except (OSError, UnicodeDecodeError):
					continue
				doc = parse_document(path, root, text)
				prose_fix = bool(args.fix or args.rewrite_slop)
				carriers = bool(args.fix or args.strip_watermarks)
				new_text, changes = fix_text(doc, prose=prose_fix, carriers=carriers,
					metadata=args.strip_metadata, rewrite_slop=args.rewrite_slop)
				if changes and new_text != text:
					fixed += 1
					if args.diff:
						from difflib import unified_diff

						sys.stdout.writelines(unified_diff(
							text.splitlines(keepends=True), new_text.splitlines(keepends=True),
							fromfile=str(path), tofile=f"{path} (fixed)"))
					else:
						path.write_text(new_text, encoding="utf-8")
			if fixed and not args.quiet:
				print(f"docs-qa: fixed {fixed} file(s)")

		findings, stats = run(root, files, cfg, args.links, args.refresh, args.timeout, args.rate,
			args.max_links, jobs, assets=args.assets, review=args.slop_review)
	if args.surfaces:
		args.check = f"{args.check},surfaces" if args.check else "surfaces"
	if not args.stdin and (args.check or cfg.raw.get("enable")):
		import docsqa_ext
		try:
			explicit, configured = docsqa_ext.enabled_names(cfg, args.check)
			narrowed = files if args.paths or args.changed else None
			if narrowed is not None:  # checks on other file types still honour the paths given
				others = changed_paths or [Path(p) for p in args.paths]
				narrowed = narrowed + [f.resolve() for p in others for f in (p.rglob("*") if p.is_dir() else [p])
					if f.is_file() and f.suffix.lower() != ".md"]
			project = docsqa_ext.Project(root, cfg, narrowed, args.allow_exec)
			findings += docsqa_ext.apply_checks(project, explicit, configured)
			if "voice" in (*explicit, *configured):
				from docsqa_ext.writing import replace_thresholds
				findings = replace_thresholds(project, findings)
		except docsqa_ext.UsageError as exc:
			print(f"docs-qa: {exc}", file=sys.stderr)
			return 2
		cfg.warnings += dict.fromkeys(project.warnings)
	findings.extend(Finding("warning", "CFG001", config_path or root, 1, message) for message in cfg.warnings)
	suppressed = 0
	baseline_path = args.baseline or (Path(cfg.baseline) if cfg.baseline else None)
	if baseline_path and not args.update_baseline:
		before = len(findings)
		findings, stale = apply_baseline(findings, root, baseline_path if baseline_path.is_absolute() else root / baseline_path)
		suppressed = before - len(findings)
		for message in stale:
			findings.append(Finding("warning", "BASE001", baseline_path, 1, message))
	if args.update_baseline:
		target = baseline_path or (root / ".docs-qa-baseline.json")
		write_baseline(findings, root, target if target.is_absolute() else root / target)
		if not args.quiet:
			print(f"docs-qa: baseline written to {target}")
	demoted: set[str] = set()
	drops: list[str] = []
	scores = ""
	if args.demote or args.scores or args.ratchet:
		import docsqa_ext
		from docsqa_ext import trust
		try:
			if args.demote:
				demoted = trust.demote(findings, trust.load_precision(args.demote))
			if args.scores or args.ratchet:
				checked = [] if args.stdin else files
				table = trust.scores_by_file(findings, checked, root)
				scores = trust.render_scores(table) if args.scores else ""
				if args.ratchet:
					target = args.ratchet if args.ratchet.is_absolute() else root / args.ratchet
					drops = trust.ratchet(table, target)
		except docsqa_ext.UsageError as exc:
			print(f"docs-qa: {exc}", file=sys.stderr)
			return 2
	errors = [f for f in findings if f.severity == "error"]
	warnings = [f for f in findings if f.severity != "error"]
	elapsed = time.time() - started

	if args.slop_review:
		print(render_slop_review(stats.get("docs", []), root, max(1, args.review_limit), cfg.slop_extra))
	if args.format == "json" or args.json:
		report = render_json(findings, root, stats, elapsed)
	elif args.format == "sarif":
		report = render_sarif(findings, root)
	elif args.format == "github":
		report = render_github(findings, root)
	elif args.format == "junit":
		report = render_junit(findings, root)
	elif args.format == "agent":
		from docsqa_ext.writing import render_agent
		report = render_agent(findings, root)
	else:
		report = "" if args.quiet else render_text(findings, root, args.errors_only)
	if args.output:
		args.output.write_text(report + ("\n" if report and not report.endswith("\n") else ""), encoding="utf-8")
	elif report:
		print(report)
	if args.statistics and not args.quiet:
		print(render_statistics(findings))
	summary = (f"docs-qa: {len(errors)} errors, {len(warnings)} warnings, "
			   f"{stats.get('files', 0)} files in {elapsed:.2f}s")
	if stats.get("links_checked"):
		summary += f", {stats['links_checked']} links checked"
	if stats.get("assets_scanned"):
		summary += f", {stats['assets_scanned']} assets inspected"
	if stats.get("fallback"):
		summary += f", parallel fallback ({stats['fallback']})"
	print(summary, file=sys.stderr if args.format != "text" or args.json else sys.stdout)
	machine = sys.stderr if args.format != "text" or args.json else sys.stdout
	if scores:
		print(scores, file=machine)
	for drop in drops:
		print(f"docs-qa: {drop}", file=sys.stderr)
	if errors or drops:
		return 1
	if cfg.strict and any(f.rule not in demoted for f in warnings):
		return 1
	return 0


if __name__ == "__main__":
	try:
		raise SystemExit(main())
	except KeyboardInterrupt:
		raise SystemExit(130)
	except Exception as exc:  # noqa: BLE001 - the gate must fail loudly, not silently
		print(f"docs-qa: internal error: {type(exc).__name__}: {exc}", file=sys.stderr)
		raise SystemExit(2)
