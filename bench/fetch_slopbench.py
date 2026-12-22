#!/usr/bin/env python3
"""Download SlopBench and write calibration JSONL.

    python3 bench/fetch_slopbench.py --output corpus.jsonl
    python3 bench/fetch_slopbench.py --output corpus.jsonl --include-hard

SlopBench is the SlopTotal paired human/AI benchmark (MIT). The redistributable
archive carries AI texts and the public-domain Gutenberg control set, not the
licensed human sources. Labels here are authorship, not slop quality.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

ZIP_URL = "https://zenodo.org/api/records/24696955/files/slopbench-redistributable-2026.10.zip/content"


def fetch(url: str) -> bytes:
	request = urllib.request.Request(url, headers={"User-Agent": "docs-qa-bench/1.0"})
	with urllib.request.urlopen(request, timeout=120) as response:
		return response.read()


def rows(archive: bytes, include_hard: bool):
	with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
		names = [name for name in bundle.namelist() if name.startswith("data/ai/") and name.endswith(".jsonl")]
		if include_hard:
			names += [name for name in bundle.namelist() if name.startswith("data/hard/") and name.endswith(".jsonl")]
		for name in names:
			for line in bundle.read(name).decode("utf-8").splitlines():
				if line.strip():
					item = json.loads(line)
					yield {"text": item["text"], "label": "ai", "source": item.get("source", ""),
						"id": item.get("id", ""), "variant": item.get("variant", "main")}
		for name in [n for n in bundle.namelist() if n.startswith("data/human/") and n.endswith(".jsonl")]:
			for line in bundle.read(name).decode("utf-8").splitlines():
				if line.strip():
					item = json.loads(line)
					yield {"text": item["text"], "label": "human", "source": item.get("source", ""),
						"id": item.get("id", ""), "variant": "main"}


def main() -> int:
	parser = argparse.ArgumentParser(description="Fetch SlopBench as calibration JSONL.")
	parser.add_argument("--output", type=Path, default=Path("slopbench.jsonl"))
	parser.add_argument("--include-hard", action="store_true", help="include paraphrased and humanized AI texts")
	parser.add_argument("--cache", type=Path, help="keep the downloaded zip here")
	args = parser.parse_args()
	if args.cache and args.cache.exists():
		archive = args.cache.read_bytes()
	else:
		print("downloading SlopBench from Zenodo", file=sys.stderr)
		archive = fetch(ZIP_URL)
		if args.cache:
			args.cache.write_bytes(archive)
	with args.output.open("w", encoding="utf-8") as handle:
		count = 0
		for row in rows(archive, args.include_hard):
			handle.write(json.dumps(row) + "\n")
			count += 1
	print(f"{count} documents written to {args.output}")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
