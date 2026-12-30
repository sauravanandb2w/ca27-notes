#!/usr/bin/env python3
"""Idempotent: user overlay for CA-Mains-2026 and Budget ES FY2025-26 notes.html."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "CA-Satvik-Bhan" / "tools"
sys.path.insert(0, str(TOOLS))
from pipe import inject_user_overlay  # noqa: E402

MAINS = ROOT / "CA-Mains-2026"
BUDGET = ROOT / "Budget-and-Economic-Survey" / "FY2025-26_economic-survey" / "notes.html"
STATIC_HREF = "../../CA-Satvik-Bhan/static"
SLUG_PREFIX = "mains2026__"


def slug_for(folder: str, html: str) -> str:
    m = re.search(r'data-class-slug="([^"]+)"', html)
    if m:
        return m.group(1)
    return "%s%s" % (SLUG_PREFIX, folder)


def patch(path: Path) -> bool:
    html = path.read_text(encoding="utf-8")
    if "user-overlay.js" in html:
        return False
    folder = path.parent.name
    new_html = inject_user_overlay(
        html,
        folder,
        static_href=STATIC_HREF,
        class_slug=slug_for(folder, html),
    )
    if new_html == html:
        return False
    path.write_text(new_html, encoding="utf-8")
    print("patched", path.relative_to(ROOT))
    return True


def main() -> int:
    patched = 0
    skipped = 0
    for path in sorted(MAINS.glob("*/notes.html")):
        if patch(path):
            patched += 1
        else:
            skipped += 1
    if BUDGET.is_file():
        if patch(BUDGET):
            patched += 1
        else:
            skipped += 1
    print("done: patched=%d skipped=%d slug=%s<folder>" % (patched, skipped, SLUG_PREFIX))
    return patched


if __name__ == "__main__":
    raise SystemExit(0 if main() >= 0 else 1)