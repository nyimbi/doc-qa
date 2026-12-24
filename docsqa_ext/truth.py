"""Ideas 1 to 10: is what the document says true?"""

from __future__ import annotations

import builtins
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

import docs_qa as dq

from . import Project, check
from .execute import run, sandbox

SHELL_LANGS = {"bash", "sh", "shell", "zsh", "console"}
FENCE_LINE = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*(.*)$")


def fences(doc) -> list[tuple[int, int, str]]:
	"""(opening index, closing index, info) of each fenced block."""
	out, i, lines = [], 0, doc.lines
	while i < len(lines):
		match = FENCE_LINE.match(lines[i])
		if not match or not doc.masked[i]:
			i += 1
			continue
		token, info = match.group(1), match.group(2).strip()
		end = i + 1
		while end < len(lines):
			close = FENCE_LINE.match(lines[end])
			if close and close.group(1).startswith(token) and not close.group(2).strip():
				break
			end += 1
		out.append((i, end, info))
		i = end + 1
	return out


def previous_text(lines: list[str], index: int) -> str:
	index -= 1
	while index >= 0 and not lines[index].strip():
		index -= 1
	return lines[index] if index >= 0 else ""


def paragraphs(doc) -> list[tuple[int, list[str]]]:
	"""(first line number, lines) of each run of prose lines."""
	out, block, start = [], [], 0
	for i, line in enumerate(doc.lines):
		text = line.strip()
		if doc.prose(i) and text and not text.startswith(("#", "|", "<!--")):
			if not block:
				start = i + 1
			block.append(line)
		elif block:
			out.append((start, block))
			block = []
	if block:
		out.append((start, block))
	return out


# --------------------------------------------------------------------------- 1. examples


def output_matches(expected: str, actual: str) -> bool:
	"""Compare line by line; a line of `...` stands for any number of lines."""
	def tidy(text: str) -> list[str]:
		return [line.rstrip() for line in text.strip("\n").split("\n")]
	want, got = tidy(expected), tidy(actual)
	pattern = "".join(r"(?:.*\n)*?" if line.strip() == "..." else re.escape(line) + r"\n" for line in want)
	return re.fullmatch(pattern, "".join(line + "\n" for line in got)) is not None


def examples_of(doc):
	"""(line number, language, code, expected output or None) for each marked block."""
	blocks = fences(doc)
	for n, (start, end, info) in enumerate(blocks):
		words = info.split()
		lang = words[0].lower() if words else ""
		marked = "docs-qa:run" in info or re.search(r"<!--\s*docs-qa:\s*run\b", previous_text(doc.lines, start))
		if not marked or lang not in SHELL_LANGS | {"python", "py"}:
			continue
		code = doc.lines[start + 1:end]
		if lang == "console":
			step = None
			for line in [*code, "$ "]:
				if line.startswith("$ "):
					if step:
						yield start + 1, "sh", step[0], "\n".join(step[1]) if step[1] else None
					step = (line[2:], []) if line[2:] else None
				elif step:
					step[1].append(line)
			continue
		expected = None
		if n + 1 < len(blocks):
			nxt, nxt_end, nxt_info = blocks[n + 1]
			between = doc.lines[end + 1:nxt]
			if not any(line.strip() for line in between) and ("docs-qa:output" in nxt_info or nxt_info == "output"):
				expected = "\n".join(doc.lines[nxt + 1:nxt_end])
		yield start + 1, "python" if lang in ("python", "py") else "sh", "\n".join(code), expected


def _examples_fixture(expected: str) -> dict:
	return {"README.md": f"# T\n\n<!-- docs-qa: run -->\n```bash\necho hi\n```\n\n```output\n{expected}\n```\n"}


@check("examples", {"EX001": ("error", "a marked example fails or prints something else")},
	bad=_examples_fixture("bye"), good=_examples_fixture("hi"), needs_exec=True)
def check_examples(project: Project) -> list:
	table = project.table("examples")
	timeout = float(table.get("timeout", 30))
	out = []
	for doc in project.docs:
		if project.targets is not None and doc.path not in project.targets:
			continue
		for line, lang, code, expected in examples_of(doc):
			with tempfile.TemporaryDirectory() as scratch:
				# Without a sandbox an example could write into the repository, so it starts elsewhere.
				cwd = project.root if sandbox(scratch) and table.get("cwd", "root") == "root" else Path(scratch)
				status, output = run(code, cwd, scratch, project.root, timeout, lang)
			if status != 0:
				tail = output.strip().split("\n")[-1][:160]
				out.append(project.finding("EX001", doc.path, line, f"example exited {status}: {tail}"))
			elif expected is not None and not output_matches(expected, output):
				first = output.strip().split("\n")[0][:120]
				out.append(project.finding("EX001", doc.path, line, f"example output differs; it starts: {first!r}"))
	return out


# --------------------------------------------------------------------------- 2. cli


def command_lines(doc):
	"""(line number, text) of shell lines and inline code spans."""
	for start, end, info in fences(doc):
		if (info.split() or [""])[0].lower() not in SHELL_LANGS:
			continue
		pending, first = "", 0
		for i in range(start + 1, end):
			text = doc.lines[i].strip().removeprefix("$ ")
			first = first or i + 1
			if text.endswith("\\"):
				pending += text[:-1] + " "
				continue
			yield first, pending + text
			pending, first = "", 0
	for i, line in enumerate(doc.lines):
		if doc.prose(i):
			for match in dq.CODE_SPAN.finditer(line):
				yield i + 1, match.group(2)


def invocations(text: str, name: str, command: str):
	"""The argument lists given to a program in one shell line."""
	try:
		lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
		lexer.whitespace_split = True
		tokens = list(lexer)
	except ValueError:
		return
	prefix = shlex.split(command)
	i = 0
	while i < len(tokens):
		size = 1 if tokens[i] == name else len(prefix) if tokens[i:i + len(prefix)] == prefix else 0
		if not size:
			i += 1
			continue
		args = []
		i += size
		while i < len(tokens) and not set(tokens[i]) <= set("|&;<>()"):
			args.append(tokens[i])
			i += 1
		yield args


def _cli_fixture(flag: str) -> dict:
	return {".docs-qa.toml": '[cli.commands]\ntool = "printf \'usage: tool [--real]\'"\n',
		"README.md": f"# T\n\n```bash\ntool {flag}\n```\n"}


@check("cli", {"CLI001": ("error", "a documented flag is missing from the program's help")},
	bad=_cli_fixture("--imaginary"), good=_cli_fixture("--real"), needs_exec=True)
def check_cli(project: Project) -> list:
	commands = project.table("cli").get("commands") or {}
	if not commands:
		project.warnings.append("check 'cli' needs [cli.commands] name = \"command\" in the config file")
		return []
	helps: dict[str, str] = {}

	def help_of(command: str) -> str:
		if command not in helps:
			with tempfile.TemporaryDirectory() as scratch:
				_, helps[command] = run(f"{command} --help", project.root, scratch, project.root)
		return helps[command]

	out = []
	for doc in project.docs:
		if project.targets is not None and doc.path not in project.targets:
			continue
		for line, text in command_lines(doc):
			for name, command in commands.items():
				if name not in text and command not in text:
					continue
				for args in invocations(text, name, str(command)):
					known = help_of(str(command))
					if not known.strip():
						project.warnings.append(f"cli: `{command} --help` printed nothing")
						continue
					sub = next((arg for arg in args if not arg.startswith("-")), "")
					if re.fullmatch(r"[a-z][a-z-]*", sub) and re.search(rf"(?<![\w-]){sub}(?![\w-])", known):
						known += help_of(f"{command} {sub}")
					for arg in args:
						flag = arg.split("=")[0]
						if re.fullmatch(r"--[\w][\w-]*", flag) and not re.search(re.escape(flag) + r"(?![\w-])", known):
							out.append(project.finding("CLI001", doc.path, line, f"{name} has no flag {flag}"))
	return out


# --------------------------------------------------------------------------- 3. refs


PATH_SUFFIX = r"\.(?:py|md|toml|json|ya?ml|js|jsx|ts|tsx|go|rs|sh|txt|cfg|ini|sql|html|css)"
PATHISH = re.compile(rf"^\.?[\w.-]*(?:/[\w.-]+)*(?:{PATH_SUFFIX}(?::\d+)?|/)$")
CALL = re.compile(r"^([A-Za-z_][\w.]*)\((?:[^()]*)\)$")
SNAKE = re.compile(r"^_*[a-z][a-z0-9]*(?:_[a-z0-9]+)+$", re.I)


@check("refs", {"REF001": ("error", "a named file does not exist"),
		"REF002": ("warning", "a named function or key is not in the code")},
	bad={"README.md": "# T\n\nSee `src/gone.py` and call `missing_thing()`.\n", "app.py": "def here():\n\tpass\n"},
	good={"README.md": "# T\n\nSee `src/app.py` and call `here()`.\n", "src/app.py": "def here():\n\tpass\n"})
def check_refs(project: Project) -> list:
	names = {path.name for path in project.files}
	rels = [project.rel(path) for path in project.files]
	skip = set(project.table("refs").get("ignore") or ())
	out = []
	for doc in project.docs:
		if doc.path.name.upper().startswith(("CHANGELOG", "HISTORY")):
			continue
		for i, line in enumerate(doc.lines):
			if not doc.prose(i):
				continue
			for match in dq.CODE_SPAN.finditer(line):
				token = match.group(2).strip()
				if token in skip:
					continue
				call = CALL.match(token)
				if PATHISH.match(token):
					path = token.split(":")[0].rstrip("/")
					if not path or path in (".", "..") or (path.startswith(".") and "/" not in path):  # a dotfile the reader creates
						continue
					found = ((doc.path.parent / path).exists() or (project.root / path).exists()
						or path in names or any(rel.endswith("/" + path) for rel in rels))
					if not found:
						out.append(project.finding("REF001", doc.path, i + 1, f"no such path in the repository: {token}",
							match.start() + 1))
				elif call or SNAKE.match(token):
					symbol = call.group(1).split(".")[-1] if call else token
					if symbol not in project.identifiers and not hasattr(builtins, symbol) and project.code_files:
						out.append(project.finding("REF002", doc.path, i + 1, f"{token} does not appear in the code",
							match.start() + 1))
	return out


# --------------------------------------------------------------------------- 4. values


VALUE_MARK = re.compile(r"<!--\s*docs-qa:\s*value(?:\s+cmd=\"([^\"]+)\"|=([\w-]+))\s*-->")


def _values_fixture(shown: int) -> dict:
	return {"README.md": f"# T\n\n<!-- docs-qa: value cmd=\"echo 7\" -->\nThere are {shown} things.\n"}


@check("values", {"NUM001": ("error", "a marked number differs from its command's output")},
	bad=_values_fixture(8), good=_values_fixture(7), needs_exec=True)
def check_values(project: Project) -> list:
	named = project.table("values")
	results: dict[str, tuple[int, str]] = {}
	out = []
	for doc in project.docs:
		if project.targets is not None and doc.path not in project.targets:
			continue
		for i, line in enumerate(doc.lines):
			match = VALUE_MARK.search(dq.visible(line))
			if not match:
				continue
			match = VALUE_MARK.search(line)
			command = match.group(1) or named.get(match.group(2))
			if not command:
				out.append(project.finding("NUM001", doc.path, i + 1, f"no [values] entry named {match.group(2)}"))
				continue
			if command not in results:
				with tempfile.TemporaryDirectory() as scratch:
					results[command] = run(str(command), project.root, scratch, project.root)
			status, output = results[command]
			value = output.strip()
			target = (line[:match.start()] + line[match.end():]).strip()
			if not target:
				target = next((text for text in doc.lines[i + 1:] if text.strip()), "")
			if status != 0:
				out.append(project.finding("NUM001", doc.path, i + 1, f"value command exited {status}: {command}"))
			elif not re.search(rf"(?<![\w.]){re.escape(value)}(?!\w|\.\d)", target):
				out.append(project.finding("NUM001", doc.path, i + 1, f"text does not show the current value {value!r}"))
	return out


# --------------------------------------------------------------------------- 5. versions


def project_version(root: Path, table: dict) -> tuple[str, str]:
	name, version = str(table.get("name", "")), str(table.get("version", ""))
	for filename, key in (("pyproject.toml", "project"), ("Cargo.toml", "package"), ("package.json", None)):
		if version and name:
			break
		path = root / filename
		if not path.is_file():
			continue
		try:
			raw = path.read_text(encoding="utf-8")
			data = json.loads(raw) if key is None else dq.tomllib.loads(raw).get(key, {})
		except (OSError, ValueError):
			continue
		name = name or str(data.get("name", ""))
		version = version or (str(data["version"]) if isinstance(data.get("version"), str) else "")
	return name, version


def _versions_fixture(shown: str) -> dict:
	return {"pyproject.toml": '[project]\nname = "thing"\nversion = "2.0.0"\n',
		"README.md": f"# T\n\n```bash\npip install thing=={shown}\n```\n"}


@check("versions", {"VER001": ("error", "a version in the docs differs from the package version")},
	bad=_versions_fixture("1.0.0"), good=_versions_fixture("2.0.0"))
def check_versions(project: Project) -> list:
	name, version = project_version(project.root, project.table("versions"))
	if not version:
		project.warnings.append("check 'versions' found no version in pyproject.toml, Cargo.toml or package.json")
		return []
	number = r"v?(\d+\.\d+\.\d+(?:[-.]?(?:a|b|rc|alpha|beta|dev|post)\.?\d*)?)"
	names = {name, name.replace("-", "_"), project.root.name} - {""}
	alternatives = "|".join(re.escape(item) for item in sorted(names, key=len, reverse=True))
	mention = re.compile(rf"(?<![\w-])(?:{alternatives})(?:\[[\w,]+\])?(?:==|@){number}", re.I)
	rev = re.compile(rf"^\s*-?\s*rev:\s*['\"]?{number}")
	out = []
	for doc in project.docs:
		upper = doc.path.name.upper()
		if upper.startswith("CHANGELOG"):
			for heading in doc.headings:
				match = re.search(number, heading.title)
				if heading.level == 2 and match:
					if match.group(1) != version:
						out.append(project.finding("VER001", doc.path, heading.line,
							f"newest changelog entry is {match.group(1)}; the package is {version}"))
					break
				if heading.level == 2 and "unreleased" in heading.title.lower():
					break
			continue
		if upper.startswith("HISTORY"):
			continue
		for i, line in enumerate(doc.lines):
			shown = [match.group(1) for match in mention.finditer(line)]
			pinned = rev.match(line)
			if pinned and any(item in "\n".join(doc.lines[max(0, i - 3):i]) for item in names):
				shown.append(pinned.group(1))
			for found in shown:
				if found != version:
					out.append(project.finding("VER001", doc.path, i + 1, f"says {found}; the package is {version}"))
	return out


# --------------------------------------------------------------------------- 6. stale


def referenced_files(project: Project, doc, lines: list[str]) -> set[Path]:
	tokens = []
	for line in lines:
		tokens += [match.group(2).split(":")[0] for match in dq.CODE_SPAN.finditer(line)]
		tokens += re.findall(r"\]\(([^)#?\s]+)", line)
	out = set()
	for token in tokens:
		if not re.fullmatch(r"[\w./-]+", token) or token.endswith(".md"):
			continue
		for base in (doc.path.parent, project.root):
			path = base / token
			if path.is_file() and project.root in path.resolve().parents:
				out.add(path.resolve())
				break
	return out


def _git_fixture(touch_code_later: bool):
	def build(root: Path) -> None:
		def commit(when: str) -> None:
			env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when,
				"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
			for args in (["add", "-A"], ["-c", "user.name=c", "-c", "user.email=c@example.invalid",
					"commit", "-qm", "x"]):
				subprocess.run(["git", "-C", str(root), *args], check=True, env=env, capture_output=True)
		subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
		(root / "app.py").write_text("one\n", encoding="utf-8")
		(root / "README.md").write_text("# T\n\n`app.py` does the work.\n", encoding="utf-8")
		commit("2020-01-01T00:00:00Z")
		if touch_code_later:
			(root / "app.py").write_text("two\n", encoding="utf-8")
			commit("2021-01-01T00:00:00Z")
	return build


@check("stale", {"STALE001": ("warning", "a referenced file changed after the paragraph did")},
	bad=_git_fixture(True), good=_git_fixture(False))
def check_stale(project: Project) -> list:
	grace = float(project.table("stale").get("days", 0)) * 86400
	changed: dict[Path, int] = {}
	out = []
	for doc in project.docs:
		if project.targets is not None and doc.path not in project.targets:
			continue
		times: list[int] | None = None
		for start, lines in paragraphs(doc):
			files = referenced_files(project, doc, lines)
			if not files:
				continue
			if times is None:
				blame = project.git("blame", "--porcelain", "--no-textconv", "--", str(doc.path))
				if blame is None:
					break
				times, seen, commit = [], {}, ""
				for row in blame.split("\n"):
					header = re.match(r"^([0-9a-f]{40,}) \d+ \d+", row)
					if header:
						commit = header.group(1)
					elif row.startswith("committer-time "):
						seen[commit] = int(row.split()[1])
					elif row.startswith("\t"):
						times.append(seen.get(commit, 0))
			written = max(times[start - 1:start - 1 + len(lines)], default=0)
			for path in sorted(files):
				if path not in changed:
					stamp = (project.git("log", "-1", "--format=%ct", "--", str(path)) or "").strip()
					changed[path] = int(stamp) if stamp else 0
				if written and changed[path] > written + grace:
					when = date.fromtimestamp(changed[path]).isoformat()
					out.append(project.finding("STALE001", doc.path, start,
						f"{project.rel(path)} changed on {when}, after this paragraph"))
	return out


# --------------------------------------------------------------------------- 7. conflicts


DEFAULTS = [
	re.compile(r"`(--?[\w-]+|[A-Za-z_][\w.-]*)`[^.|`\n]{0,40}?\bdefaults?(?:\s+(?:to|is|of|value is)|:|=)?\s+`?([\w./:-]*\w)`?", re.I),
	re.compile(r"\b(?:the )?default\s+([a-z_]+(?: port| timeout)?)\s+is\s+`?([\w./:-]*\w)`?", re.I),
]
NOT_VALUES = {"the", "a", "an", "is", "to", "it", "this", "that", "value", "values", "for", "when", "if", "off", "and", "of"}


@check("conflicts", {"CONF001": ("warning", "one setting is given two default values")},
	bad={"a.md": "# A\n\n`--port` defaults to 80.\n", "b.md": "# B\n\n`--port` defaults to 8080.\n"},
	good={"a.md": "# A\n\n`--port` defaults to 80.\n", "b.md": "# B\n\n`--port` defaults to 80.\n"})
def check_conflicts(project: Project) -> list:
	first: dict[str, tuple[str, str, int]] = {}
	out = []
	for doc in project.docs:
		if doc.path.name.upper().startswith(("CHANGELOG", "HISTORY")):
			continue
		for i, line in enumerate(doc.lines):
			if not doc.prose(i) or "default" not in line.lower():
				continue
			for pattern in DEFAULTS:
				for match in pattern.finditer(line):
					key, value = match.group(1).lower(), match.group(2)
					if value.lower() in NOT_VALUES:
						continue
					where = project.rel(doc.path)
					known = first.setdefault(key, (value, where, i + 1))
					if known[0].lower() != value.lower():
						out.append(project.finding("CONF001", doc.path, i + 1,
							f"default of {key} is {value} here and {known[0]} at {known[1]}:{known[2]}"))
	return out


# --------------------------------------------------------------------------- 8. quotes


QUOTE_MARK = re.compile(r"<!--\s*docs-qa:\s*quote\s+source=(\S+?)(?:\s+sha256=([0-9a-fA-F]+))?\s*-->")


def normal(text: str) -> str:
	text = unicodedata.normalize("NFKC", text)
	text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
	text = text.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"'})
	text = re.sub(r"[`*_>]", "", text)
	return re.sub(r"\s+", " ", text).strip().lower()


def source_text(path: Path) -> str | None:
	if path.suffix.lower() == ".pdf":
		if not shutil.which("pdftotext"):
			return None
		result = subprocess.run(["pdftotext", "-q", str(path), "-"], capture_output=True, text=True, errors="replace")
		return result.stdout if result.returncode == 0 else None
	return path.read_text(encoding="utf-8", errors="replace")


def quoted_in(quote: str, source: str) -> bool:
	"""Every part of the quote, split at ellipses, appears in order."""
	position, haystack = 0, normal(source)
	for part in re.split(r"\[?(?:\.\.\.|\u2026)\]?", quote):
		part = normal(part).strip(' "')
		if not part:
			continue
		position = haystack.find(part, position)
		if position < 0:
			return False
		position += len(part)
	return True


def _quote_fixture(quote: str, digest: str = "") -> dict:
	return {"source.txt": "The cache is flushed every five seconds.\n",
		"README.md": f"# T\n\n<!-- docs-qa: quote source=source.txt {digest}-->\n> {quote}\n"}


@check("quotes", {"QUOTE001": ("error", "a quoted passage is not in its source"),
		"QUOTE002": ("error", "the source does not match its recorded checksum")},
	bad=_quote_fixture("flushed every ten seconds", "sha256=00000000 "), good=_quote_fixture("flushed every five seconds"))
def check_quotes(project: Project) -> list:
	out = []
	for doc in project.docs:
		for i, line in enumerate(doc.lines):
			if not QUOTE_MARK.search(line) or not QUOTE_MARK.search(dq.visible(line)):
				continue
			name, digest = QUOTE_MARK.search(line).groups()
			path = next((candidate.resolve() for candidate in (doc.path.parent / name, project.root / name)
				if candidate.is_file() and project.root in candidate.resolve().parents), None)
			if path is None:
				out.append(project.finding("QUOTE001", doc.path, i + 1, f"quote source not found: {name}"))
				continue
			if digest and not hashlib.sha256(path.read_bytes()).hexdigest().startswith(digest.lower()):
				out.append(project.finding("QUOTE002", doc.path, i + 1, f"checksum of {name} differs from the one recorded"))
			block = []
			for text in doc.lines[i + 1:]:
				if text.lstrip().startswith(">"):
					block.append(text.lstrip()[1:])
				elif block or text.strip():
					break
			source = source_text(path)
			if not block:
				out.append(project.finding("QUOTE001", doc.path, i + 1, "quote marker has no blockquote under it"))
			elif source is None:
				out.append(project.finding("QUOTE001", doc.path, i + 1, f"cannot verify {name}: pdftotext is not available"))
			elif not quoted_in("\n".join(block), source):
				out.append(project.finding("QUOTE001", doc.path, i + 1, f"this passage is not in {name}"))
	return out


# --------------------------------------------------------------------------- 9. expiry


TIME_BOUND = re.compile(r"\b(latest|currently|at present|at the moment|not yet|coming soon|upcoming|recently"
	r"|as of now|state[- ]of[- ]the[- ]art|today's)\b", re.I)
DATED = re.compile(r"\b20\d\d-\d\d(?:-\d\d)?\b|\b(?:January|February|March|April|May|June|July|August|September"
	r"|October|November|December)\s+(?:\d{1,2},?\s+)?20\d\d\b|\bas of 20\d\d\b")
RECHECK = re.compile(r"docs-qa:\s*recheck=(\d{4}-\d\d-\d\d)")


@check("expiry", {"TIME001": ("warning", "a time-bound claim has no date"),
		"TIME002": ("warning", "a claim is past its recheck date")},
	bad={"README.md": "# T\n\nThis is the latest method.\n\n<!-- docs-qa: recheck=2000-01-01 -->\nStill in beta.\n"},
	good={"README.md": "# T\n\nAs of 2026-01-05 this is the latest method.\n"})
def check_expiry(project: Project) -> list:
	out = []
	for doc in project.docs:
		if doc.path.name.upper().startswith(("CHANGELOG", "HISTORY")):
			continue
		for start, lines in paragraphs(doc):
			block = "\n".join(lines)
			marker = RECHECK.search(block) or RECHECK.search(previous_text(doc.lines, start - 1))
			if marker:
				try:
					due = date.fromisoformat(marker.group(1))
				except ValueError:
					due = date.min
				if due < dq.TODAY:
					out.append(project.finding("TIME002", doc.path, start, f"recheck was due {marker.group(1)}"))
				continue
			if DATED.search(block):
				continue
			for offset, line in enumerate(lines):
				match = TIME_BOUND.search(dq.slop_view(line))
				if match:
					out.append(project.finding("TIME001", doc.path, start + offset,
						f"'{match.group(1)}' has no date; add one or a recheck= marker"))
					break
	return out


# --------------------------------------------------------------------------- 10. absolutes


ABSOLUTE_WORDS = ["fastest", "best", "never", "always", "guaranteed", "guarantees", "100%", "impossible",
	"zero errors", "every case", "under all"]
EVIDENCE = re.compile(r"\]\(|`|\[\^|\[\d+\]|\bF[-_]?\d+|\b[Tt]est(?:ed|s)? (?:in|by)\b|docs-qa:\s*evidence=")


@check("absolutes", {"CLAIM002": ("warning", "an absolute claim has no evidence beside it")},
	bad={"README.md": "# T\n\nThe parser never fails.\n"},
	good={"README.md": "# T\n\nThe parser never fails on the fuzz set (tested by `tests/test_fuzz.py`).\n"})
def check_absolutes(project: Project) -> list:
	words = project.table("absolutes").get("words") or ABSOLUTE_WORDS
	pattern = re.compile(r"(?<![\w-])(" + "|".join(re.escape(str(word)) for word in words) + r")(?![\w-])")
	out = []
	for doc in project.docs:
		for start, lines in paragraphs(doc):
			for offset, line in enumerate(lines):
				match = pattern.search(dq.slop_view(line))
				if match and not EVIDENCE.search(line):
					out.append(project.finding("CLAIM002", doc.path, start + offset,
						f"'{match.group(1)}' is an absolute; link the test or source that shows it"))
	return out
