"""Ideas 19, 20, 21, 23 and 24: help with the writing without losing what it says."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import statistics
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

import docs_qa as dq

from . import Project, UsageError, check
from .advice import ADVICE

# --------------------------------------------------------------------------- 19. agent-ready findings

PRESERVE = "Keep every number, link, code span, quotation, negation and condition."


def span_of(finding: dq.Finding, text: str) -> tuple[int, int]:
	"""(start, end) of the offending text in its line, 0-based; the whole line when the finding is about all of it."""
	low, after = text.lower(), max(0, finding.col - 1)
	quoted = [a or b for a, b in re.findall(r"'([^']+)'|\"([^\"]+)\"", finding.message)]
	# then words of the message that look like a name: a flag, path, key, version or acronym
	named = [word.strip(".,:;()") for word in finding.message.split()]
	named = [word for word in named if re.search(r"[-_./()\d]|^[A-Z]{2,}$", word) and len(word) > 1]
	for candidate in [*quoted, *named]:
		at = low.find(candidate.lower(), after)
		at = at if at >= 0 else low.find(candidate.lower())
		if at >= 0:
			return at, at + len(candidate)
	if finding.col > 1 and finding.col <= len(text):
		word = re.match(r"\S+", text[after:])
		return after, after + (len(word.group(0)) if word else 1)
	return len(text) - len(text.lstrip()), len(text.rstrip())


def render_agent(findings: list[dq.Finding], root: Path) -> str:
	lines: dict[Path, list[str]] = {}
	out: list[dict[str, object]] = []
	for finding in sorted(findings, key=lambda f: (str(f.path), f.line, f.rule)):
		if finding.path not in lines:
			try:
				lines[finding.path] = finding.path.read_text(encoding="utf-8").splitlines()
			except (OSError, UnicodeDecodeError):
				lines[finding.path] = []
		text = lines[finding.path][finding.line - 1] if 0 < finding.line <= len(lines[finding.path]) else ""
		why, example = ADVICE.get(finding.rule, ("The document breaks a rule of this repository.",
			f"See docs-qa --explain {finding.rule}."))
		start, end = span_of(finding, text)
		out.append({"file": dq.rel_path(finding.path, root), "line": finding.line, "column": start + 1,
			"end_column": end + 1, "span": text[start:end], "rule": finding.rule, "severity": finding.severity,
			"text": text, "problem": finding.message, "why": why, "preserve": sorted(dq._protected_tokens(text)),
			"instruction": PRESERVE, "example": example})
	return json.dumps(out, indent=2)


# --------------------------------------------------------------------------- 20, 21. verify

CAVEATS = re.compile(r"\b(?:may|might|only|unless|except|if|usually|often|sometimes|approximately|roughly|about"
	r"|at (?:least|most)|in some cases|experimental|not yet|must|should)\b", re.I)
SYNONYMS = {
	"delve": "explore examine investigate dig", "leverage": "harness utilize utilise employ",
	"utilize": "leverage harness employ", "crucial": "vital essential key critical pivotal",
	"robust": "resilient solid sturdy strong", "seamless": "smooth frictionless effortless",
	"comprehensive": "thorough extensive exhaustive complete", "pivotal": "key vital crucial central",
	"showcase": "highlight demonstrate spotlight exhibit", "underscore": "highlight emphasize stress",
	"foster": "cultivate nurture promote encourage", "enhance": "boost elevate improve strengthen",
	"streamline": "simplify optimize", "landscape": "realm arena sphere space", "tapestry": "mosaic fabric",
	"testament": "proof tribute", "vibrant": "lively dynamic", "facilitate": "enable empower",
}


def joined_paragraphs(text: str) -> list[str]:
	"""Paragraphs with line breaks removed, so that reflowing text changes nothing."""
	return [" ".join(block.split()) for block in re.split(r"\n\s*\n", text) if block.strip()]


def tokens(text: str) -> Counter[str]:
	out: Counter[str] = Counter()
	for block in joined_paragraphs(text):
		out += dq._protected_tokens(block)
		out.update(f"link target {target}" for target in re.findall(r"\]\(([^)\s]+)", block))
	return out


def code_blocks(text: str) -> Counter[str]:
	return Counter(match.group(2) for match in re.finditer(r"^ {0,3}(```+|~~~+)[^\n]*\n(.*?)^ {0,3}\1", text, re.M | re.S))


def names(text: str) -> set[str]:
	"""Capitalised words that do not start a sentence."""
	out = set()
	for block in joined_paragraphs(text):
		if not block.startswith(("#", "|", "```")):
			out.update(re.findall(r"(?<=[a-z,;] )[A-Z][A-Za-z0-9]+", block))
	return out


def compare(old: str, new: str) -> tuple[list[str], list[str]]:
	"""(facts the rewrite lost, signs that it only disguised a problem)."""
	lost = [f"lost {token!r}" + (f" ({count} times)" if count > 1 else "")
		for token, count in sorted((tokens(old) - tokens(new)).items())]
	lost += [f"changed or removed a code block starting {block.strip()[:40]!r}" for block in code_blocks(old) - code_blocks(new)]
	lost_names = sorted(name for name in names(old) if not re.search(rf"(?<!\w){re.escape(name)}(?!\w)", new, re.I))
	lost += [f"lost the name {name!r}" for name in lost_names]

	warnings: list[str] = []
	def caveats(text: str) -> Counter[str]:
		return Counter(match.lower() for match in CAVEATS.findall(" ".join(text.split())))
	warnings += [f"removed the caveat {word!r}" for word in sorted(caveats(old) - caveats(new))]
	words_old, words_new = re.findall(r"[a-z]+", old.lower()), re.findall(r"[a-z]+", new.lower())
	matcher = difflib.SequenceMatcher(a=words_old, b=words_new, autojunk=False)
	for tag, i1, i2, j1, j2 in matcher.get_opcodes():
		if tag != "replace":
			continue
		for before in words_old[i1:i2]:
			for stem, others in SYNONYMS.items():
				if not before.startswith(stem.rstrip("e")):
					continue
				swap = next((after for after in words_new[j1:j2]
					if any(after.startswith(other.rstrip("e")) for other in others.split())), None)
				if swap:
					warnings.append(f"swapped {before!r} for the stock synonym {swap!r}")
	return lost, warnings


def read(path: Path) -> str:
	try:
		return path.read_text(encoding="utf-8")
	except (OSError, UnicodeDecodeError) as exc:
		raise UsageError(f"cannot read {path}: {exc}") from None


def verify_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa verify",
		description="Check that a rewrite kept what the original said. Exit 1 if it lost a fact.")
	parser.add_argument("old", type=Path)
	parser.add_argument("new", type=Path)
	parser.add_argument("--strict", action="store_true", help="also fail on swapped synonyms and removed caveats")
	parser.add_argument("--json", action="store_true")
	args = parser.parse_args(argv)
	lost, warnings = compare(read(args.old), read(args.new))
	if args.json:
		print(json.dumps({"lost": lost, "warnings": warnings}, indent=2))
	else:
		for item in lost:
			print(f"error: {item}")
		for item in warnings:
			print(f"warning: {item}")
		print(f"docs-qa verify: {len(lost)} losses, {len(warnings)} warnings")
	return 1 if lost or (args.strict and warnings) else 0


# --------------------------------------------------------------------------- 23. house voice

PROFILE = ".docs-qa-voice.json"
# metric -> smallest spread treated as meaningful
METRICS = {"sentence_words": 3.0, "paragraph_words": 15.0, "contractions": 5.0, "first_person": 6.0,
	"second_person": 8.0, "passive": 5.0, "bold": 5.0, "semicolons": 3.0, "list_share": 0.12,
	"sentence_variation": 0.08, "hedges": 5.0, "nominalisations": 10.0}
# generic threshold rules, each replaced by the house figure when the profile has it
REPLACES = {"SLOP015": "sentence_variation", "SLOP016": "hedges", "SLOP017": "nominalisations", "SLOP018": "sentence_words"}


def measure(doc: dq.Doc) -> dict[str, float] | None:
	prose = [dq.prose_only(line) for i, line in enumerate(doc.lines)
		if doc.prose(i) and not line.lstrip().startswith(("#", "|"))]
	filled = [line for line in prose if line.strip()]
	text = " ".join(filled)
	words = len(text.split())
	if words < 80:
		return None
	sentences = [part for part in re.split(r"(?<=[.!?])\s+", text) if part.split()]
	blocks = [block for block in re.split(r"\n\s*\n", "\n".join(prose)) if block.strip()]

	def rate(pattern: str, source: str = text) -> float:
		return 1000 * len(re.findall(pattern, source, re.I)) / words

	lengths = [len(sentence.split()) for sentence in sentences]
	stats = dq._prose_stats(doc)
	return {"sentence_variation": statistics.pstdev(lengths) / statistics.mean(lengths) if lengths else 0.0,
		"hedges": 1000 * stats["hedges"] / words, "nominalisations": 1000 * stats["nominal"] / words,
		"sentence_words": words / max(1, len(sentences)), "paragraph_words": words / max(1, len(blocks)),
		"contractions": rate(r"\b\w+(?:n't|'re|'ve|'ll|'d|'m)\b|\bit's\b"), "first_person": rate(r"\b(?:we|our|I|my)\b"),
		"second_person": rate(r"\b(?:you|your)\b"), "passive": rate(r"\b(?:is|are|was|were|be|been|being)\s+\w+ed\b"),
		"bold": rate(r"\*\*[^*]+\*\*", " ".join(doc.lines)), "semicolons": rate(r";"),
		"list_share": sum(bool(re.match(r"\s*(?:[-*+]|\d+\.)\s", line)) for line in filled) / len(filled)}


def build_profile(docs: list[dq.Doc]) -> dict[str, Any]:
	samples = [values for values in map(measure, docs) if values]
	if len(samples) < 3:
		raise UsageError("need at least 3 documents of 80 words or more to learn a voice")
	profile: dict[str, list[float]] = {}
	for name, floor in METRICS.items():
		values = [sample[name] for sample in samples]
		middle = statistics.median(values)
		spread = 1.4826 * statistics.median(abs(value - middle) for value in values)
		profile[name] = [round(middle, 3), round(max(spread, floor), 3)]
	return {"documents": len(samples), "metrics": profile}


def voice_departures(values: dict[str, float], profile: dict[str, Any]) -> list[str]:
	far: list[tuple[float, str, str]] = []
	for name, (middle, spread) in profile["metrics"].items():
		if name in values and abs(values[name] - middle) / spread > 3:
			far.append((abs(values[name] - middle) / spread, name,
				f"{name.replace('_', ' ')} {values[name]:.3g} (house {middle:.3g})"))
	far.sort(reverse=True)
	# A replaced threshold has no other rule watching it, so one departure there is enough.
	alone = far and (far[0][0] > 6 or any(name in REPLACES.values() for _, name, _ in far))
	return [text for _, _, text in far] if len(far) >= 2 or alone else []


def load_profile(project: Project) -> dict[str, Any] | None:
	path = project.root / str(project.table("voice").get("profile", PROFILE))
	if not path.is_file():
		return None
	try:
		profile = json.loads(path.read_text(encoding="utf-8"))
		profile["metrics"].items()
	except (OSError, ValueError, KeyError, AttributeError):
		raise UsageError(f"{path} is not a voice profile") from None
	return profile


def replace_thresholds(project: Project, findings: list[dq.Finding]) -> list[dq.Finding]:
	"""Drop the generic threshold findings that the house voice now judges."""
	profile = load_profile(project)
	if profile is None:
		return findings
	gone = {rule for rule, metric in REPLACES.items() if metric in profile["metrics"]}
	measured = {doc.path for doc in project.docs if measure(doc)}
	return [finding for finding in findings if finding.rule not in gone or finding.path.resolve() not in measured]


def _voice_fixture(sentence: str) -> dict[str, str]:
	house = {"metrics": {"sentence_words": [6, 3], "second_person": [0, 8], "first_person": [0, 6]}}
	return {PROFILE: json.dumps(house), "a.md": "# A\n\n" + sentence * 30 + "\n"}


@check("voice", {"VOICE001": ("warning", "a document is far from the house voice")},
	bad=_voice_fixture("You will find that we think you and your team should really see how we work with you every single day. "),
	good=_voice_fixture("The job runs at night. "))
def check_voice(project: Project) -> list[dq.Finding]:
	profile = load_profile(project)
	if profile is None:
		name = project.table("voice").get("profile", PROFILE)
		project.warnings.append(f"check 'voice' found no {name}; make one with docs-qa learn-voice")
		return []
	out: list[dq.Finding] = []
	for doc in project.docs:
		if project.targets is not None and doc.path not in project.targets:
			continue
		values = measure(doc)
		far = voice_departures(values, profile) if values else []
		if far:
			out.append(project.finding("VOICE001", doc.path, 1, "unlike the house voice: " + "; ".join(far[:3])))
	return out


def learn_voice_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa learn-voice",
		description="Profile documents that people wrote, for the voice check.")
	parser.add_argument("paths", nargs="+", type=Path, help="files or directories written by people")
	parser.add_argument("--root", type=Path, default=Path.cwd())
	parser.add_argument("-o", "--output", type=Path, help=f"default: ROOT/{PROFILE}")
	args = parser.parse_args(argv)
	root = args.root.resolve()
	files = dq.collect_files(root, [path.resolve() for path in args.paths], [])
	docs = [dq.parse_document(path, root, read(path)) for path in files]
	profile = build_profile(docs)
	output = args.output or root / PROFILE
	output.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
	print(f"learned a voice from {profile['documents']} documents into {output}")
	return 0


# --------------------------------------------------------------------------- 24. learn from edits

COMMON = set("""a an the and or but if of to in on for with at by from as is are was were be been it this that these
those not no we you they he she its our your their can will may one all any each more most some than then so such
use used uses using file files run runs when which what how""".split())


def phrases(line: str) -> set[str]:
	words = re.findall(r"[a-z][a-z'-]*", dq.slop_view(line))
	out = set()
	for size in (1, 2, 3):
		for i in range(len(words) - size + 1):
			gram = words[i:i + size]
			if (size == 1 and (len(gram[0]) < 5 or gram[0] in COMMON)) or all(word in COMMON for word in gram):
				continue
			out.add(" ".join(gram))
	return out


def mine(log: str, minimum: int) -> list[tuple[str, int, int]]:
	"""(phrase, times removed, times added) from `git log -p` output split by NUL."""
	removed: Counter[str] = Counter()
	added: Counter[str] = Counter()
	commits: Counter[str] = Counter()
	for commit in log.split("\0"):
		out_lines: list[str] = []
		in_lines: list[str] = []
		for line in commit.split("\n"):
			if line.startswith("-") and not line.startswith("---"):
				out_lines.append(line[1:])
			elif line.startswith("+") and not line.startswith("+++"):
				in_lines.append(line[1:])
		if not out_lines or not in_lines:  # a new or deleted file is not an edit
			continue
		before = Counter(phrase for line in out_lines for phrase in phrases(line))
		after = Counter(phrase for line in in_lines for phrase in phrases(line))
		gone, came = before - after, after - before
		removed.update(gone)
		added.update(came)
		commits.update(gone.keys())
	found = [(phrase, count, added[phrase]) for phrase, count in removed.items()
		if count >= minimum and commits[phrase] >= 2 and (not added[phrase] or count >= 3 * (added[phrase] + 1))]
	found.sort(key=lambda item: (-item[1], item[0]))
	kept: list[tuple[str, int, int]] = []
	for item in found:  # drop a fragment of a longer phrase removed as often
		if not any(f" {item[0]} " in f" {other[0]} " and other[0] != item[0] and other[1] >= item[1] for other in found):
			kept.append(item)
	return kept


AGENT = r"(?im)^(?:co-authored-by:.*\b(?:claude|copilot|cursor|codex|devin|aider|gemini)\b|.*generated (?:with|by)\b.*)"


def agent_drafts(log: str, agent: str) -> tuple[str, int]:
	"""(the log keeping only removals of lines an agent commit added, agent commits seen).

	`log` is oldest first, each commit NUL + message + SOH + patch.
	"""
	drafted: set[str] = set()
	kept: list[str] = []
	agents = 0
	for commit in log.split("\0"):
		message, _, patch = commit.partition("\x01")
		lines = patch.split("\n")
		added = {line[1:].strip() for line in lines if line.startswith("+") and not line.startswith("+++")}
		if re.search(agent, message):
			agents += 1
			drafted |= added - {""}
			continue
		kept.append("\n".join(line for line in lines
			if not line.startswith("-") or line.startswith("---") or line[1:].strip() in drafted))
	return "\0".join(kept), agents


def learn_edits_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa learn-edits",
		description="Propose slop phrases from what people removed from agent drafts in git history.")
	parser.add_argument("--root", type=Path, default=Path.cwd())
	parser.add_argument("--max-commits", type=int, default=500)
	parser.add_argument("--min", type=int, default=3, help="times a phrase must have been removed")
	parser.add_argument("--author", help="only commits by this author (for example, the human editor)")
	parser.add_argument("--agent", default=AGENT, help="pattern in a commit message that marks an agent's draft")
	parser.add_argument("--all-edits", action="store_true", help="mine every edit, whoever wrote the text")
	args = parser.parse_args(argv)
	command = ["git", "-C", str(args.root), "log", "-p", "--no-color", "--no-ext-diff", "--no-textconv",
		"--unified=0", "--reverse", "--format=%x00%an%n%B%x01", f"--max-count={args.max_commits}"]
	if args.author:
		command.append(f"--author={args.author}")
	result = subprocess.run([*command, "--", "*.md"], capture_output=True, text=True, errors="replace")
	if result.returncode:
		raise UsageError(f"git log failed: {result.stderr.strip()[:200]}")
	log = result.stdout
	if not args.all_edits:
		drafts, agents = agent_drafts(log, args.agent)
		if agents:
			log = drafts
			print(f"# only lines added by {agents} agent commits and later changed by someone else")
		else:
			print("# no agent commits found (see --agent); mining every edit")
	found = mine(log, args.min)[:30]
	for phrase, gone, came in found:
		print(f"# removed {gone}, added {came}: {phrase}")
	if found:
		print("\n[slop]\nextra = " + json.dumps([item[0] for item in found]))
		print("# Review before copying: these are proposals, not rules.")
	else:
		print("no phrase was removed often enough to propose")
	return 0
