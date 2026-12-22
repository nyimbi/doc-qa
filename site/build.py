#!/usr/bin/env python3
"""Render the Pages site from the live rule registry.

    python3 site/build.py           write docs/index.html
    python3 site/build.py --check   fail when docs/index.html is stale
"""

from __future__ import annotations

import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import docs_qa  # noqa: E402

DEMO_RULES = 23


def rows() -> str:
	out = []
	for item in docs_qa.RULES.values():
		fixable = "yes" if item.fixable else "no"
		out.append(
			f'<tr data-severity="{item.severity}" data-fixable="{fixable}">'
			f'<td><code>{html.escape(item.id)}</code></td>'
			f'<td><span class="sev {item.severity}">{item.severity}</span></td>'
			f'<td class="fix">{"yes" if item.fixable else ""}</td>'
			f'<td>{html.escape(item.summary)}</td></tr>'
		)
	return "\n".join(out)


def render() -> str:
	template = (ROOT / "site" / "template.html").read_text(encoding="utf-8")
	count = len(docs_qa.RULES)
	return (
		template.replace("@@RULES@@", rows())
		.replace("@@COUNT@@", str(count))
		.replace("@@DEMO@@", str(DEMO_RULES))
		.replace("@@VERSION@@", docs_qa.VERSION)
	)


def main() -> int:
	rendered = render()
	if "@@" in rendered:
		print("site: unresolved placeholder in the rendered page", file=sys.stderr)
		return 1
	target = ROOT / "docs" / "index.html"
	if "--check" in sys.argv:
		current = target.read_text(encoding="utf-8") if target.exists() else ""
		if current != rendered:
			print("site: docs/index.html is stale; run python3 site/build.py", file=sys.stderr)
			return 1
		print("site: docs/index.html is current")
		return 0
	target.parent.mkdir(parents=True, exist_ok=True)
	target.write_text(rendered, encoding="utf-8")
	(ROOT / "docs" / ".nojekyll").write_text("", encoding="utf-8")
	print(f"site: wrote {target.relative_to(ROOT)} ({len(rendered)} bytes, {len(docs_qa.RULES)} rules)")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
