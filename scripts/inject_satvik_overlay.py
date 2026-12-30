#!/usr/bin/env python3
"""Inject Firebase user overlay into Satvik CA-Satvik-Bhan notes.html (idempotent)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "CA-Satvik-Bhan" / "tools"
sys.path.insert(0, str(TOOLS))
from pipe import inject_user_overlay  # noqa: E402

SATVIK = ROOT / "CA-Satvik-Bhan"
STATIC_HREF = "../static"


def main() -> int:
    patched = 0
    skipped = 0
    for path in sorted(SATVIK.glob("*/notes.html")):
        html = path.read_text(encoding="utf-8")
        folder = path.parent.name
        if "<!--ANCH-SEC-->" not in html:
            print("skip (no ANCH-SEC):", path.relative_to(ROOT))
            continue
        if "user-overlay.js" in html and "user-overlay-boot.js" in html:
            new_html = inject_user_overlay(html, folder, static_href=STATIC_HREF)
            if new_html == html:
                skipped += 1
                continue
        else:
            new_html = inject_user_overlay(html, folder, static_href=STATIC_HREF)
        if new_html != html:
            path.write_text(new_html, encoding="utf-8")
            patched += 1
            print("patched", path.relative_to(ROOT))
    print("done: patched=%d skipped=%d" % (patched, skipped))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())