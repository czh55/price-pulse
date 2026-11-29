#!/usr/bin/env python3
"""Publish a daily analysis markdown file to the site.

Usage: python3 scripts/publish_analysis.py docs/data/analysis/2026-11-29.md

The markdown's first line must be "# <headline>". Writes latest.json and updates index.json.
"""

import json
import sys
from pathlib import Path

ANALYSIS = Path(__file__).resolve().parent.parent / "docs" / "data" / "analysis"


def main():
    path = Path(sys.argv[1])
    day = path.stem
    text = path.read_text().strip()
    first, _, body = text.partition("\n")
    if not first.startswith("# "):
        sys.exit("first line must be '# <headline>'")
    headline = first[2:].strip()
    entry = {"date": day, "headline": headline}
    (ANALYSIS / "latest.json").write_text(
        json.dumps({**entry, "markdown": body.strip()}, ensure_ascii=False, indent=1))
    index_path = ANALYSIS / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else []
    index = [e for e in index if e["date"] != day] + [entry]
    index.sort(key=lambda e: e["date"], reverse=True)
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1))
    print(f"published {day}: {headline}")


if __name__ == "__main__":
    main()
