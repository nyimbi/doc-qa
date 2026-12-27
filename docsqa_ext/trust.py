"""Ideas 25 to 28: figures a team can check, and scores that may only improve.

A precision figure exists only where somebody labelled findings. Nothing here
ships a number that was not measured on the user's own documents.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import docs_qa as dq

from . import UsageError

PRECISION_FILE = ".docs-qa-precision.json"
LABELS_FILE = ".docs-qa-labels.jsonl"

# A label record is written by `label` and read back from JSON, so its values are checked at runtime.
Label = dict[str, Any]
LabelKey = tuple[str, str]
PrecisionRow = dict[str, float | int]
ScoreRow = dict[str, float]


def wilson(true: int, total: int, z: float = 1.96) -> tuple[float, float]:
	"""95% interval for a proportion; sound at small counts, unlike p +/- z*se."""
	if not total:
		return 0.0, 1.0
	p, z2 = true / total, z * z
	middle = (p + z2 / (2 * total)) / (1 + z2 / total)
	half = z * math.sqrt(p * (1 - p) / total + z2 / (4 * total * total)) / (1 + z2 / total)
	return max(0.0, middle - half), min(1.0, middle + half)


def read_labels(paths: list[Path]) -> dict[LabelKey, Label]:
	labels: dict[LabelKey, Label] = {}
	for path in paths:
		if not path.is_file():
			raise UsageError(f"no labels file {path}")
		for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
			if not line.strip():
				continue
			try:
				item = json.loads(line)
				labels[(item["fingerprint"], item["text"])] = item  # a later label replaces an earlier one
				item["rule"], item["label"]
			except (ValueError, KeyError, TypeError):
				raise UsageError(f"{path}:{number} is not a label record") from None
	return labels


def precision_table(labels: dict[LabelKey, Label]) -> dict[str, PrecisionRow]:
	counts: dict[str, list[int]] = {}
	for item in labels.values():
		if isinstance(item["label"], bool):
			row = counts.setdefault(item["rule"], [0, 0])
			row[0] += item["label"]
			row[1] += 1
	table: dict[str, PrecisionRow] = {}
	for rule, (true, total) in sorted(counts.items()):
		low, high = wilson(true, total)
		table[rule] = {"labelled": total, "true": true, "precision": round(true / total, 3),
			"low": round(low, 3), "high": round(high, 3)}
	return table


def load_precision(path: Path) -> dict[str, PrecisionRow]:
	try:
		table = json.loads(path.read_text(encoding="utf-8"))
		for row in table.values():
			row["labelled"], row["precision"], row["low"], row["high"]
	except (OSError, ValueError, KeyError, TypeError, AttributeError):
		raise UsageError(f"{path} is not a precision file; make one with docs-qa precision") from None
	return table


def describe(rule: str, row: PrecisionRow) -> str:
	return (f"precision here: {row['precision']:.0%} of {row['labelled']} labelled findings "
		f"(95% interval {row['low']:.0%} to {row['high']:.0%})")


def demote(findings: list[dq.Finding], table: dict[str, PrecisionRow], minimum: float = 0.7,
		labels: int = 10) -> set[str]:
	"""Lower findings of weak rules one severity. A rule is weak when even its upper bound is under `minimum`."""
	from dataclasses import replace

	weak = {rule for rule, row in table.items() if row["labelled"] >= labels and row["high"] < minimum}
	for i, finding in enumerate(findings):
		if finding.rule in weak:
			findings[i] = replace(finding, severity="warning" if finding.severity == "error" else "note")
	return weak


def label_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa label",
		description="Judge findings one by one: y = a real problem, n = false alarm, s = skip, q = stop.")
	parser.add_argument("paths", nargs="*", type=Path)
	parser.add_argument("--root", type=Path, default=Path.cwd())
	parser.add_argument("--labels", type=Path, help=f"default: ROOT/{LABELS_FILE}")
	parser.add_argument("--rule", action="append", help="label only these rules")
	parser.add_argument("--limit", type=int, default=50)
	parser.add_argument("--rater", default="human", help="who is judging; recorded with each label")
	args = parser.parse_args(argv)
	root = args.root.resolve()
	target = args.labels or root / LABELS_FILE
	done: set[LabelKey] = set(read_labels([target])) if target.is_file() else set()
	cfg, _ = dq.load_config(root, None)
	files = dq.collect_files(root, [path.resolve() for path in args.paths] or [root], cfg.excludes)
	findings, _ = dq.run(root, files, cfg, False, False, 10.0, 0.0, 0)
	asked = 0
	texts: dict[Path, list[str]] = {}
	with target.open("a", encoding="utf-8") as out:
		for finding in sorted(findings, key=lambda f: (f.rule, str(f.path), f.line)):
			if args.rule and finding.rule not in args.rule:
				continue
			if finding.path not in texts:
				try:
					texts[finding.path] = finding.path.read_text(encoding="utf-8").splitlines()
				except (OSError, UnicodeDecodeError):
					texts[finding.path] = []
			lines = texts[finding.path]
			text = lines[finding.line - 1] if 0 < finding.line <= len(lines) else ""
			rel = dq.rel_path(finding.path, root)
			key = (finding.fingerprint(rel), text)
			if key in done:
				continue
			if asked >= args.limit:
				break
			print(f"\n{rel}:{finding.line} {finding.rule} {finding.message}\n  {text.strip()[:300]}\n[y/n/s/q] ",
				end="", flush=True)
			answer = sys.stdin.readline().strip().lower()[:1]
			if answer in ("q", ""):
				break
			asked += 1
			if answer in ("y", "n"):
				done.add(key)
				out.write(json.dumps({"fingerprint": key[0], "rule": finding.rule, "path": rel, "line": finding.line,
					"text": text, "message": finding.message, "label": answer == "y", "rater": args.rater}) + "\n")
				out.flush()
	print(f"\nlabels are in {target}")
	return 0


def precision_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa precision", description="Precision per rule from labelled findings.")
	parser.add_argument("labels", nargs="*", type=Path, help=f"default: ./{LABELS_FILE}")
	parser.add_argument("-o", "--output", type=Path, help=f"write the table (--explain reads {PRECISION_FILE})")
	args = parser.parse_args(argv)
	table = precision_table(read_labels(args.labels or [Path(LABELS_FILE)]))
	for rule, row in table.items():
		print(f"{rule:10} {row['true']}/{row['labelled']}  {row['precision']:.0%}  "
			f"95% {row['low']:.0%} to {row['high']:.0%}")
	if args.output:
		args.output.write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
	return 0


# --------------------------------------------------------------------------- 27, 28. scores

CATEGORIES = {
	"truth": ("EX0", "CLI0", "REF0", "NUM0", "VER0", "STALE0", "CONF0", "QUOTE0", "TIME0", "CLAIM0"),
	"usability": ("TYPE0", "ANS0", "TERM0", "GLOSS0", "DUP0", "NAV0", "COST0", "A11Y"),
	"style": ("SLOP", "VOICE"),
}
WEIGHTS = {"error": 3.0, "warning": 1.0, "note": 0.0}


def category(rule: str) -> str:
	return next((name for name, prefixes in CATEGORIES.items() if rule.startswith(prefixes)), "integrity")


def scores_by_file(findings: list[dq.Finding], files: list[Path], root: Path) -> dict[str, ScoreRow]:
	"""rel path -> {words, category: weighted findings}."""
	table: dict[str, ScoreRow] = {}
	for path in files:
		try:
			words = len(path.read_text(encoding="utf-8", errors="ignore").split())
		except OSError:
			continue
		table[dq.rel_path(path, root)] = {"words": words, "integrity": 0.0, "truth": 0.0, "usability": 0.0, "style": 0.0}
	for finding in findings:
		row = table.get(dq.rel_path(finding.path, root))
		if row is not None:
			row[category(finding.rule)] += WEIGHTS[finding.severity]
	return table


def score(weighted: float, words: float) -> int:
	"""100 with no findings; 10 points off per weighted finding per 1,000 words (short files count as 1,000)."""
	return max(0, round(100 - 10 * weighted * 1000 / max(words, 1000)))


def render_scores(table: dict[str, ScoreRow]) -> str:
	words = sum(row["words"] for row in table.values())
	lines = [f"{name:10} {score(sum(row[name] for row in table.values()), words):3}"
		for name in ("integrity", "truth", "usability", "style")]
	return "\n".join(["scores (100 is clean; optional checks that did not run cannot lower them)", *lines])


def ratchet(table: dict[str, ScoreRow], path: Path) -> list[str]:
	"""Compare each file with its recorded best; record improvements when nothing dropped."""
	try:
		recorded = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
		assert isinstance(recorded, dict)
	except (OSError, ValueError, AssertionError):
		raise UsageError(f"{path} is not a ratchet file") from None
	drops: list[str] = []
	updated: dict[str, Any] = dict(recorded)
	for rel, row in table.items():
		now = {name: score(row[name], row["words"]) for name in ("integrity", "truth", "usability", "style")}
		before = recorded.get(rel, {})
		drops += [f"{rel}: {name} fell from {before[name]} to {value}" for name, value in now.items()
			if value < before.get(name, 0)]
		updated[rel] = {name: max(value, before.get(name, 0)) for name, value in now.items()}
	if not drops and updated != recorded:
		path.write_text(json.dumps(updated, indent=1, sort_keys=True) + "\n", encoding="utf-8")
	return drops
