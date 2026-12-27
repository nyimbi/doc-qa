#!/usr/bin/env python3
"""Measure docs-qa slop rules against a labelled JSONL corpus.

Each line: {"text": "...", "label": "slop"} or {"text": "...", "label": "clean"}.
Labels "ai" and "human" are accepted as aliases. The output is per-rule
precision and recall at document level, plus the density threshold with the
best F1 for SLOP014.

    python3 bench/calibrate.py corpus.jsonl
    python3 bench/calibrate.py corpus.jsonl --json
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import docs_qa  # noqa: E402

POSITIVE = {"slop", "ai", "machine", "generated"}
NEGATIVE = {"clean", "human", "edited"}


def load(path: Path) -> list[tuple[str, bool]]:
	rows = []
	for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
		if not line.strip():
			continue
		item = json.loads(line)
		label = str(item.get("label", "")).lower()
		if label in POSITIVE:
			rows.append((item["text"], True))
		elif label in NEGATIVE:
			rows.append((item["text"], False))
		else:
			raise SystemExit(f"{path}:{number}: label must be one of {sorted(POSITIVE | NEGATIVE)}")
	return rows


class RuleScore(TypedDict):
	rule: str
	tp: int
	fp: int
	fn: int
	precision: float
	recall: float


class DensityScore(TypedDict):
	threshold: float
	precision: float
	recall: float
	f1: float


class Report(TypedDict):
	documents: int
	positives: int
	negatives: int
	density: DensityScore | None
	rules: list[RuleScore]


def analyse(rows: list[tuple[str, bool]]) -> Report:
	with tempfile.TemporaryDirectory() as tmp:
		root = Path(tmp)
		cfg = docs_qa.Config(excludes=[])
		hits: dict[str, list[bool]] = {}
		densities: list[tuple[float, bool]] = []
		for index, (text, positive) in enumerate(rows):
			path = root / f"doc{index}.md"
			path.write_text(text, encoding="utf-8")
			doc = docs_qa.parse_document(path, root, text)
			ctx = docs_qa.Context(root, cfg, [], {})
			ctx.docs[doc.path.resolve()] = doc
			findings = docs_qa.check_doc(doc, ctx)
			seen = {finding.rule for finding in findings}
			for rule_id in seen:
				hits.setdefault(rule_id, []).append(positive)
			density, _, words = docs_qa._slop_weight(doc, [])
			if words >= 120:
				densities.append((density, positive))
		positives = sum(1 for _, positive in rows if positive)
		negatives = len(rows) - positives
		rules: list[RuleScore] = []
		for rule_id, labels in sorted(hits.items()):
			tp = sum(1 for label in labels if label)
			fp = len(labels) - tp
			fn = positives - tp
			precision = tp / (tp + fp) if tp + fp else 0.0
			recall = tp / (tp + fn) if positives else 0.0
			rules.append({"rule": rule_id, "tp": tp, "fp": fp, "fn": fn,
				"precision": round(precision, 3), "recall": round(recall, 3)})
		best: DensityScore | None = None
		for threshold in sorted({density for density, _ in densities}):
			tp = sum(1 for density, positive in densities if density >= threshold and positive)
			fp = sum(1 for density, positive in densities if density >= threshold and not positive)
			fn = positives - tp
			precision = tp / (tp + fp) if tp + fp else 0.0
			recall = tp / (tp + fn) if positives else 0.0
			f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
			if best is None or f1 > best["f1"]:
				best = {"threshold": round(threshold, 2), "precision": round(precision, 3),
					"recall": round(recall, 3), "f1": round(f1, 3)}
		return {"documents": len(rows), "positives": positives, "negatives": negatives,
			"density": best, "rules": rules}


def main() -> int:
	parser = argparse.ArgumentParser(description="Calibrate docs-qa slop rules on a labelled JSONL corpus.")
	parser.add_argument("corpus", type=Path)
	parser.add_argument("--json", action="store_true")
	args = parser.parse_args()
	result = analyse(load(args.corpus))
	if args.json:
		print(json.dumps(result, indent=2))
		return 0
	print(f"{result['documents']} documents, {result['positives']} slop, {result['negatives']} clean")
	if result["density"]:
		best = result["density"]
		print(f"SLOP014 density: threshold {best['threshold']} precision {best['precision']} "
			f"recall {best['recall']} F1 {best['f1']}")
	print(f"{'rule':<12}{'precision':>10}{'recall':>8}{'tp':>6}{'fp':>6}{'fn':>6}")
	for item in result["rules"]:
		if item["tp"] or item["fp"]:
			print(f"{item['rule']:<12}{item['precision']:>10}{item['recall']:>8}"
				f"{item['tp']:>6}{item['fp']:>6}{item['fn']:>6}")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
