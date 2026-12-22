#!/usr/bin/env python3
"""Download Bench Labs SlopFinder votes and write calibration JSONL.

    python3 bench/fetch_slopfinder.py --output corpus.jsonl
    python3 bench/fetch_slopfinder.py --output corpus.jsonl --documents-only

SlopFinder is human votes on perceived slop (MIT). Votes are aggregated per
content hash; material at or below -0.25 is slop, at or above 0.25 is clean,
and the neutral middle is dropped rather than forced into a label.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

DATASET = "bench-labs/slop-classification"


def fetch(url: str) -> bytes:
	request = urllib.request.Request(url, headers={"User-Agent": "docs-qa-bench/1.0"})
	with urllib.request.urlopen(request, timeout=60) as response:
		return response.read()


def main() -> int:
	parser = argparse.ArgumentParser(description="Fetch SlopFinder votes as calibration JSONL.")
	parser.add_argument("--output", type=Path, default=Path("slopfinder.jsonl"))
	parser.add_argument("--documents-only", action="store_true",
		help="keep at least 80 words with no conversation markers")
	args = parser.parse_args()
	meta = json.loads(fetch(f"https://huggingface.co/api/datasets/{DATASET}"))
	files = [s["rfilename"] for s in meta.get("siblings", []) if s["rfilename"].startswith("data/") and s["rfilename"].endswith(".jsonl")]
	votes = defaultdict(list)
	content = {}
	for name in files:
		url = f"https://huggingface.co/datasets/{DATASET}/resolve/main/{name}"
		for line in fetch(url).decode("utf-8").splitlines():
			if not line.strip():
				continue
			item = json.loads(line)
			key = item["content_hash"]
			votes[key].append(float(item["slop_score"]))
			content[key] = item
	rows = []
	for key, scores in votes.items():
		mean = sum(scores) / len(scores)
		if -0.25 < mean < 0.25:
			continue
		text = content[key]["content"]
		if args.documents_only and (len(text.split()) < 80 or any(marker in text for marker in ("User:", "Assistant:", "System:"))):
			continue
		rows.append({"text": text, "label": "slop" if mean <= -0.25 else "clean",
			"score": round(mean, 3), "votes": len(scores),
			"source": content[key].get("source_dataset", "")})
	with args.output.open("w", encoding="utf-8") as handle:
		for row in rows:
			handle.write(json.dumps(row) + "\n")
	print(f"{len(rows)} documents written to {args.output}")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
