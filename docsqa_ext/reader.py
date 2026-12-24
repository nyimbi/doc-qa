"""Ideas 11 to 17: is the documentation useful to the person reading it?"""

from __future__ import annotations

import fnmatch
import re
from collections import Counter, defaultdict, deque
from pathlib import Path

import docs_qa as dq

from . import Project, check
from .truth import paragraphs


def words_of(text: str) -> list[str]:
	return re.findall(r"[a-z0-9']+", text.lower())


def reportable(project: Project, doc) -> bool:
	return project.targets is None or doc.path in project.targets


# --------------------------------------------------------------------------- 11. document types


# type -> list of (section name, heading pattern)
REQUIRED = {
	"readme": [("installation or setup", r"install|setup|set up|getting started|quick ?start"),
		("usage", r"usage|quick ?start|getting started|example|how to"), ("license", r"licen[cs]e")],
	"runbook": [("symptoms or trigger", r"symptom|trigger|when to|alert"), ("steps", r"step|procedure|action|fix"),
		("verification", r"verif|check|confirm"), ("rollback", r"roll ?back|undo|revert|recover")],
	"adr": [("context", r"context"), ("decision", r"decision"), ("consequences", r"consequence")],
	"api": [("authentication", r"auth"), ("errors", r"error"), ("examples", r"example")],
	"report": [("summary", r"summary|abstract|findings|conclusion"), ("method", r"method|approach|how"),
		("limitations", r"limit|caveat|threat")],
}
NAMED_TYPES = [("runbook", r"(^|/)(runbooks?|playbooks?)/|runbook|playbook"), ("adr", r"(^|/)(adr|decisions)/|(^|/)adr[-_]"),
	("api", r"(^|/)api([-_](reference|docs))?\.md$|(^|/)api/"), ("report", r"report[^/]*\.md$"),
	("readme", r"^readme\.md$")]


def doc_type(project: Project, rel: str) -> str | None:
	table = project.table("types")
	for pattern, name in (table.get("files") or {}).items():
		if fnmatch.fnmatch(rel, pattern):
			return str(name)
	return next((name for name, pattern in NAMED_TYPES if re.search(pattern, rel, re.I)), None)


@check("types", {"TYPE001": ("warning", "a section required for this document type is missing")},
	bad={"runbooks/db.md": "# DB\n\n## Symptoms\n\nSlow.\n\n## Steps\n\nRestart.\n\n## Verify\n\nQuery.\n"},
	good={"runbooks/db.md": "# DB\n\n## Symptoms\n\nSlow.\n\n## Steps\n\nRestart.\n\n## Verify\n\nQuery.\n\n## Rollback\n\nUndo.\n"})
def check_types(project: Project) -> list:
	custom = project.table("types").get("required") or {}
	out = []
	for doc in project.docs:
		kind = doc_type(project, project.rel(doc.path))
		if kind is None or not reportable(project, doc):
			continue
		required = [(str(name), re.escape(str(name))) for name in custom[kind]] if kind in custom else REQUIRED.get(kind, [])
		titles = [heading.title for heading in doc.headings]
		for name, pattern in required:
			if not any(re.search(pattern, title, re.I) for title in titles):
				out.append(project.finding("TYPE001", doc.path, 1, f"a {kind} needs a section for {name}"))
	return out


# --------------------------------------------------------------------------- 12. answer first


FILLER = "".join(f"## Part {n}\n\nText.\n\n" for n in range(30))
BURIED = [("readme", r"install|quick ?start|getting started|usage", "how to install or start"),
	("adr", r"^decision", "the decision"), ("report", r"summary|findings|conclusion", "the findings"),
	("runbook", r"step|procedure|action", "what to do")]


@check("answer", {"ANS001": ("warning", "purpose, install step or decision comes late")},
	bad={"README.md": f"# T\n\nA tool.\n\n{FILLER}## Install\n\nRun it.\n"},
	good={"README.md": f"# T\n\nA tool.\n\n## Install\n\nRun it.\n\n{FILLER}"})
def check_answer(project: Project) -> list:
	limit = 60
	out = []
	for doc in project.docs:
		kind = doc_type(project, project.rel(doc.path))
		if kind is None or not reportable(project, doc):
			continue
		first = next((start for start, _ in paragraphs(doc)), None)
		if first is not None and first > 25:
			out.append(project.finding("ANS001", doc.path, first, f"the first sentence of prose is on line {first}"))
		for name, pattern, what in BURIED:
			if name != kind:
				continue
			heading = next((h for h in doc.headings if h.level > 1 and re.search(pattern, h.title, re.I)), None)
			if heading and heading.line > limit and heading.line > 0.3 * len(doc.lines):
				out.append(project.finding("ANS001", doc.path, heading.line,
					f"{what} starts on line {heading.line} of {len(doc.lines)}; move it up"))
	return out


# --------------------------------------------------------------------------- 13. define before use


KNOWN_TERMS = set("""AI API ASCII AWS CD CI CLI CPU CSS CSV DB DNS EU FAQ GB GPU HTML HTTP HTTPS ID IDE IO IP JSON
KB LLM MB MCP MIT OK OS PDF PR RAM README REST SDK SHA SQL SSH SSL TLS TODO UI URI URL UTC UTF UUID UX VM XML YAML
TOML SVG PNG JPEG US UK TB MD GNU POSIX ANSI LF CRLF""".split())
ACRONYM = re.compile(r"(?<![\w./`-])([A-Z][A-Z&]{1,5})s?(?![\w/`-])")


@check("terms", {"TERM001": ("warning", "an acronym is used before it is expanded")},
	bad={"a.md": "# A\n\nThe QXZ runs nightly.\n"},
	good={"a.md": "# A\n\nThe query export zone (QXZ) runs nightly. QXZ is fast.\n"})
def check_terms(project: Project) -> list:
	known = KNOWN_TERMS | {str(item) for item in project.table("terms").get("known") or ()}
	for doc in project.docs:  # a glossary file defines terms for the whole repository
		if "glossary" in doc.path.name.lower():
			known |= set(ACRONYM.findall("\n".join(doc.lines)))
	out = []
	for doc in project.docs:
		if not reportable(project, doc) or "glossary" in doc.path.name.lower():
			continue
		text = "\n".join(doc.lines)
		shouted = {word for line in doc.lines if line.isupper() for word in ACRONYM.findall(line)}
		seen: set[str] = set()
		for start, lines in paragraphs(doc):
			for offset, line in enumerate(lines):
				for match in ACRONYM.finditer(dq.prose_only(line)):
					term = match.group(1)
					if term in seen or term in known or term in shouted:
						continue
					seen.add(term)
					expanded = (re.search(rf"\(\s*{term}s?\b[^)]*\)", text[:text.find(line) + len(line)])
						or re.search(rf"\b{term}s?\s*\([A-Za-z][^)]{{4,}}\)", line))
					if not expanded and not roman(term):
						out.append(project.finding("TERM001", doc.path, start + offset,
							f"{term} is not expanded; write it out on first use or list it in [terms] known"))
	return out


def roman(term: str) -> bool:
	return bool(re.fullmatch(r"[IVX]+", term))


# --------------------------------------------------------------------------- 14. glossary


@check("glossary", {"GLOSS001": ("warning", "one thing is called by two names")},
	bad={"a.md": "# A\n\nThe frontend is up. The frontend is new.\n", "b.md": "# B\n\nThe front-end is down.\n"},
	good={"a.md": "# A\n\nThe frontend is up.\n", "b.md": "# B\n\nThe frontend is down.\n"})
def check_glossary(project: Project) -> list:
	banned: dict[str, str] = {}
	for canonical, synonyms in (project.table("glossary").get("terms") or {}).items():
		for synonym in synonyms:
			banned[str(synonym).lower()] = str(canonical)
	banned_pattern = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, sorted(banned, key=len, reverse=True)))
		+ r")(?![\w-])", re.I) if banned else None
	uses: dict[str, list[tuple[Path, int]]] = defaultdict(list)
	out = []
	for doc in project.docs:
		for start, lines in paragraphs(doc):
			for offset, line in enumerate(lines):
				view = dq.slop_view(line)
				for word in re.findall(r"(?<![\w./-])[A-Za-z]{2,}(?:-[A-Za-z]{2,})?(?![\w./-]|\.\w)", view):
					uses[word.lower()].append((doc.path, start + offset))
				for match in banned_pattern.finditer(view) if banned_pattern else ():
					out.append(project.finding("GLOSS001", doc.path, start + offset,
						f"use '{banned[match.group(1).lower()]}', not '{match.group(1)}'"))
	for word, places in uses.items():
		joined = word.replace("-", "")
		if "-" not in word or joined not in uses:
			continue
		other = uses[joined]
		minority, majority, best = (word, other, joined) if len(places) <= len(other) else (joined, places, word)
		for path, line in (places if minority == word else other):
			out.append(project.finding("GLOSS001", path, line,
				f"'{minority}' and '{best}' are both used ({len(majority)} times); pick one"))
	return out


# --------------------------------------------------------------------------- 15. redundancy


def inbound_links(project: Project) -> dict[Path, set[Path]]:
	"""target document -> documents that link to it."""
	known = {doc.path for doc in project.docs}
	links: dict[Path, set[Path]] = defaultdict(set)
	for doc in project.docs:
		targets = [link.target for link in doc.links]
		for target in targets:
			name = dq.unquote(target.split("#")[0].split("?")[0])
			if not name or re.match(r"[a-z][\w+.-]*:", name, re.I):
				continue
			path = ((project.root / name.lstrip("/")) if name.startswith("/") else doc.path.parent / name).resolve()
			if path.is_dir():
				path = path / "README.md"
			if path in known and path != doc.path:
				links[path].add(doc.path)
	return links


REPEATED = "The collector writes every batch to a staging table before it merges the rows into the main table, so a crash leaves no partial data behind for readers to find.\n"


@check("redundancy", {"DUP001": ("warning", "a paragraph is repeated across files")},
	bad={"README.md": f"# A\n\n{REPEATED}", "docs/b.md": f"# B\n\n{REPEATED}"},
	good={"README.md": f"# A\n\n{REPEATED}", "docs/b.md": "# B\n\nSee the main page.\n"})
def check_redundancy(project: Project) -> list:
	table = project.table("redundancy")
	threshold, minimum = float(table.get("similarity", 0.6)), int(table.get("words", 25))
	inbound = inbound_links(project)

	def rank(doc) -> tuple:
		rel = project.rel(doc.path)
		return (not rel.upper().startswith("README"), -len(inbound.get(doc.path, ())), rel.count("/"), rel)

	seen: list[tuple] = []
	index: dict[int, list[int]] = defaultdict(list)
	out = []
	for doc in sorted(project.docs, key=rank):  # the first copy seen is the one to keep
		for start, lines in paragraphs(doc):
			words = words_of(" ".join(lines))
			if len(words) < minimum:
				continue
			shingles = {hash(tuple(words[i:i + 5])) for i in range(len(words) - 4)}
			shared = Counter(n for shingle in shingles for n in index.get(shingle, ()))
			for n, common in shared.most_common(3):
				other_doc, other_line, other = seen[n]
				if other_doc.path != doc.path and common / len(shingles | other) >= threshold:
					if reportable(project, doc):
						out.append(project.finding("DUP001", doc.path, start,
							f"repeats {project.rel(other_doc.path)}:{other_line}; keep that one and link to it"))
					break
			else:
				for shingle in shingles:
					index[shingle].append(len(seen))
				seen.append((doc, start, shingles))
	return out


# --------------------------------------------------------------------------- 16. orphans


NOT_PAGES = re.compile(r"(^|/)(\.[^/]+/|CHANGELOG|LICEN[CS]E|CONTRIBUTING|CODE_OF_CONDUCT|SECURITY|CLAUDE|AGENTS|SKILL)", re.I)


@check("orphans", {"NAV001": ("warning", "no path from a README leads to this page"),
		"NAV002": ("warning", "the page is many links away from a README")},
	bad={"README.md": "# T\n\n[a](a.md)\n", "a.md": "# a\n\n[b](b.md)\n", "b.md": "# b\n\n[c](c.md)\n",
		"c.md": "# c\n\n[d](d.md)\n", "d.md": "# d\n", "lost.md": "# lost\n"},
	good={"README.md": "# T\n\n[a](a.md)\n", "a.md": "# a\n"})
def check_orphans(project: Project) -> list:
	out_links: dict[Path, set[Path]] = defaultdict(set)
	for target, sources in inbound_links(project).items():
		for source in sources:
			out_links[source].add(target)
	roots = [doc.path for doc in project.docs if doc.path.name.upper() == "README.MD"]
	if not (project.root / "README.md").is_file():
		return []
	depth = {project.root / "README.md": 0}
	queue = deque(depth)
	while queue:
		page = queue.popleft()
		for target in out_links.get(page, ()):
			if target not in depth:
				depth[target] = depth[page] + 1
				queue.append(target)
	out = []
	for doc in project.docs:
		if doc.path in roots or NOT_PAGES.search(project.rel(doc.path)) or not reportable(project, doc):
			continue
		if doc.path not in depth:
			out.append(project.finding("NAV001", doc.path, 1, "not reachable from README.md"))
		elif depth[doc.path] > 3:
			out.append(project.finding("NAV002", doc.path, 1, f"{depth[doc.path]} links away from README.md"))
	return out


# --------------------------------------------------------------------------- 17. reading cost


def sections(doc) -> list[tuple[int, str, str]]:
	"""(line, title, text) of each second-level section."""
	marks = [h for h in doc.headings if h.level == 2]
	ends = [h.line - 1 for h in marks[1:]] + [len(doc.lines)]
	return [(h.line, h.title, "\n".join(doc.lines[h.line:end])) for h, end in zip(marks, ends)]


@check("cost", {"COST001": ("warning", "a document takes too long to read")},
	bad={"a.md": "# A\n\n## Waffle\n\n" + "word " * 3000 + "\n"}, good={"a.md": "# A\n\nShort.\n"})
def check_cost(project: Project) -> list:
	table = project.table("cost")
	speed, limit = float(table.get("wpm", 230)), float(table.get("minutes", 10))
	out = []
	for doc in project.docs:
		if not reportable(project, doc) or doc.path.name.upper().startswith(("CHANGELOG", "HISTORY")):
			continue
		minutes = len(words_of("\n".join(doc.lines))) / speed
		if minutes <= limit:
			continue

		def filler(section) -> float:  # long sections with little code, few figures and few links lose least
			text = section[2]
			facts = text.count("`") / 2 + len(re.findall(r"\d+", text)) + text.count("](")
			return len(words_of(text)) / (1 + facts)

		worst = sorted(sections(doc), key=filler, reverse=True)[:3]
		cut = ", ".join(f"'{title}' (line {line})" for line, title, _ in worst)
		out.append(project.finding("COST001", doc.path, 1,
			f"{minutes:.0f} minutes to read (limit {limit:g})" + (f"; look first at cutting {cut}" if cut else "")))
	return out
