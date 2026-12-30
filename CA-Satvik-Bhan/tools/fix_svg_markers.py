#!/usr/bin/env python3
"""Fix duplicate marker id=ar across inline SVG figures in notes.html."""
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
FIG_RE = re.compile(
    r"(<figure class=\"lecture-diagram\"><svg[^>]*>)(.*?)(</svg><figcaption>.*?</figure>)",
    re.S,
)


def _patch_inner(inner: str, mid: str) -> str:
    if 'id="ar"' in inner:
        inner = inner.replace('id="ar"', f'id="{mid}"', 1)
    inner = inner.replace("url(#ar)", f"url(#{mid})")
    inner = re.sub(r"stroke-width=\"1\.6\"", 'stroke-width="2"', inner)
    inner = re.sub(
        r'id="' + re.escape(mid) + r'" viewBox="0 0 10 10" refX="9" refY="5" '
        r'markerWidth="7" markerHeight="7" orient="auto-start-reverse"',
        f'id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto"',
        inner,
        count=1,
    )
    inner = inner.replace('fill="#57606a"/></marker>', 'fill="#1f2328"/></marker>')
    return inner


def fix_html(text: str) -> tuple[str, int]:
    n = 0

    def repl(m):
        nonlocal n
        n += 1
        mid = f"ar{n}"
        return m.group(1) + _patch_inner(m.group(2), mid) + m.group(3)

    return FIG_RE.sub(repl, text), n


def main(argv: list[str]) -> int:
    paths = [Path(p) for p in argv[1:]] if len(argv) > 1 else sorted(BASE.glob("*/notes.html"))
    total = 0
    for p in paths:
        if not p.is_file():
            continue
        t = p.read_text(encoding="utf-8")
        new, n = fix_html(t)
        if new != t:
            p.write_text(new, encoding="utf-8")
        total += n
        print(p.parent.name, n, "figures")
    print("total figures", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))