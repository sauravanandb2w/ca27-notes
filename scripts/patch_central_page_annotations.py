#!/usr/bin/env python3
"""Replace inline toolbar + ANCH scripts with shared static JS (idempotent)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "CA-Satvik-Bhan" / "tools"
sys.path.insert(0, str(TOOLS))
from pipe import inject_user_overlay, notes_html_script_tail  # noqa: E402

TOOLBAR_START = re.compile(
    r"\n<script>\n\(function\(\) \{\n  var mode = null;",
    re.MULTILINE,
)
ANCH_MARK = "<!--ANCH-JS-->"
ANCH_END = "<!--/ANCH-JS-->"


def central_tail(static_href: str) -> str:
    return notes_html_script_tail(static_href).lstrip("\n")


def patch_html(
    html: str, static_href: str, folder: str, *, class_slug: str | None = None
) -> str:
    slug = class_slug if class_slug is not None else folder
    if "page-annotation-utils.js" in html and TOOLBAR_START.search(html) is None:
        return inject_user_overlay(html, folder, static_href=static_href, class_slug=slug)

    m = TOOLBAR_START.search(html)
    if not m:
        return inject_user_overlay(html, folder, static_href=static_href, class_slug=slug)

    tail_start = m.start()
    if ANCH_MARK not in html or ANCH_END not in html:
        raise ValueError("ANCH markers missing")

    after_anch = html.index(ANCH_END) + len(ANCH_END)
    rest = html[after_anch:]
    if "user-overlay-boot.js" in rest:
        rest = re.sub(
            r"\s*<script src=\"[^\"]*user-overlay-boot\.js\"[^>]*>\s*</script>\s*"
            r"<script type=\"module\" src=\"[^\"]*user-overlay\.js\">\s*</script>\s*",
            "",
            rest,
            count=1,
        )
    rest = re.sub(r"</body>\s*</html>\s*\Z", "", rest.lstrip(), flags=re.S)
    html = html[:tail_start] + "\n" + central_tail(static_href) + rest
    return inject_user_overlay(html, folder, static_href=static_href, class_slug=slug)


def main() -> int:
    globs = [
        (ROOT / "CA-Satvik-Bhan", "../static"),
        (ROOT / "CA-Mains-2027", "../../CA-Satvik-Bhan/static"),
        (ROOT / "CA-Mains-2026", "../../CA-Satvik-Bhan/static"),
        (ROOT / "Budget-and-Economic-Survey" / "FY2025-26_economic-survey", "../../CA-Satvik-Bhan/static"),
    ]
    patched = 0
    for base, static_href in globs:
        if not base.is_dir():
            continue
        for path in sorted(base.glob("*/notes.html")):
            folder = path.parent.name
            slug_prefix = ""
            if base.name == "CA-Mains-2027":
                slug_prefix = "dipin__"
            elif base.name == "CA-Mains-2026":
                slug_prefix = "mains2026__"
            elif "economic-survey" in str(path):
                slug_prefix = "mains2026__"
            class_slug = slug_prefix + folder if slug_prefix else folder
            old = path.read_text(encoding="utf-8")
            new = patch_html(old, static_href, folder, class_slug=class_slug)
            if new != old:
                path.write_text(new, encoding="utf-8")
                patched += 1
                print("patched", path.relative_to(ROOT))
    print("done: patched=%d" % patched)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())