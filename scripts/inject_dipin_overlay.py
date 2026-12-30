#!/usr/bin/env python3
"""One-shot / repeat: inject Firebase user overlay into Dipin CA-Mains-2027 notes.html."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "CA-Satvik-Bhan" / "tools"
sys.path.insert(0, str(TOOLS))
from pipe import inject_user_overlay  # noqa: E402

MAINS = ROOT / "CA-Mains-2027"
STATIC_HREF = "../../CA-Satvik-Bhan/static"


def main() -> int:
    patched = 0
    skipped = 0
    for path in sorted(MAINS.glob("*/notes.html")):
        html = path.read_text(encoding="utf-8")
        if "user-overlay.js" in html:
            skipped += 1
            continue
        folder = path.parent.name
        slug = "dipin__%s" % folder
        new_html = inject_user_overlay(
            html, folder, static_href=STATIC_HREF, class_slug=slug
        )
        if new_html != html:
            path.write_text(new_html, encoding="utf-8")
            patched += 1
            print("patched", path.relative_to(ROOT))
    print("done: patched=%d skipped=%d" % (patched, skipped))
    return patched


if __name__ == "__main__":
    raise SystemExit(0 if main() >= 0 else 1)