#!/usr/bin/env python3
"""Convert the human_detectors news corpus to the calibration JSONL shape.

    python3 bench/from_human_detectors.py hd.json corpus.jsonl
"""

import json
import sys
from pathlib import Path


def main() -> int:
	if len(sys.argv) != 3:
		print("usage: from_human_detectors.py INPUT.json OUTPUT.jsonl", file=sys.stderr)
		return 2
	data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
	rows = []
	for item in data.values():
		text = f"{item.get('title', '')}\n\n{item.get('article', '')}".strip()
		truth = str(item.get("ground_truth", "")).lower()
		label = "ai" if "ai" in truth else "human"
		rows.append({"text": text, "label": label})
	Path(sys.argv[2]).write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
	print(f"{len(rows)} documents written to {sys.argv[2]}")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
