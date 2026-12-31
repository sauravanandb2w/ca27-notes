#!/usr/bin/env python3
"""Strip watch pills from card indexes; regenerate lecture-index.html with YT links."""
from __future__ import annotations

import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent.parent
SATVIK = ROOT / "CA-Satvik-Bhan"

sys.path.insert(0, str(TOOLS))
from lecture_youtube import (  # noqa: E402
    CLASS_LECTURES,
    LECTURE_INDEX_ROWS,
    fmt_index_yt_links,
    load_map,
    save_map,
)


def strip_existing_watch(html: str) -> str:
    html = re.sub(
        r'\s*<a class="(?:pill|onepager-link) watch-yt[^"]*"[^>]*>Watch[^<]*</a>',
        "",
        html,
    )
    html = re.sub(
        r'\s*<a class="(?:pill|onepager-link) watch-yt[^"]*"[^>]*>L\d+[^<]*</a>',
        "",
        html,
    )
    return html


def strip_series_index_watch() -> None:
    """Series index cards omit watch pills; use lecture-index.html for YouTube links."""
    p = SATVIK / "index.html"
    html = strip_existing_watch(p.read_text(encoding="utf-8"))
    html = re.sub(r"\n  \.pill\.watch-yt[^\n]*\n", "\n", html)
    p.write_text(html, encoding="utf-8")


def strip_master_index_watch() -> None:
    """Master index cards omit YouTube watch pills (lecture-index.html keeps YT links)."""
    p = ROOT / "index.html"
    html = strip_existing_watch(p.read_text(encoding="utf-8"))
    html = re.sub(r"\n  \.onepager-link\.watch-yt[^\n]*\n", "\n", html)
    html = re.sub(r"\n  \.onepager-link\.watch-yt:hover[^\n]*\n", "\n", html)
    p.write_text(html, encoding="utf-8")


def write_lecture_index(m: dict[int, str]) -> None:
    n_rows = len(LECTURE_INDEX_ROWS)
    n_classes = max(CLASS_LECTURES.keys())
    n_yt = len(m)
    yt_span = f"L{min(m)}–L{max(m)}" if m else "—"
    rows = []
    for lec, dt, title, cls, folder in LECTURE_INDEX_ROWS:
        yt = fmt_index_yt_links(lec, m)
        parts = [f'<a href="../{folder}/notes.html">notes</a>']
        if lec == "83":
            parts = [f'<a href="../{folder}/notes.html">notes</a> (merged)']
        elif (SATVIK / folder / "one-pager.html").is_file():
            parts.append(f'<a href="../{folder}/one-pager.html">1-pager</a>')
        links = " · ".join(parts) + yt
        rows.append(
            f"<tr><td>{lec}</td><td>{dt}</td><td>{title}</td><td>{cls}</td><td>{links}</td></tr>"
        )

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Lecture number index — Satvik Bhan CA</title>
<style>
body {{ font-family: Georgia, serif; background:#faf9f6; margin:0; padding:28px 16px 60px; }}
.wrap {{ max-width: 960px; margin:0 auto; }}
h1 {{ color:#2f2f6b; border-bottom:3px solid #2f2f6b; padding-bottom:10px; }}
.meta {{ font-family:Arial,sans-serif; color:#57606a; font-size:.9em; margin:12px 0 20px; }}
table {{ width:100%; border-collapse:collapse; font-size:.92em; background:#fff; }}
th, td {{ border:1px solid #e2ddd4; padding:8px 10px; text-align:left; vertical-align:top; }}
th {{ background:#eef0fb; font-family:Arial,sans-serif; }}
a {{ color:#2f2f6b; }}
</style></head><body><div class="wrap">
<h1>YouTube lecture number → Class notes</h1>
<p class="meta">Lecture numbers are the titles on Satvik Bhan’s YouTube uploads. One <strong>class</strong> folder may merge several lectures. <strong>{n_classes} class folders</strong> · <strong>{n_rows} grouped rows</strong> (covers YouTube L01–L86) · <strong>{n_yt} YouTube links</strong> in this table ({yt_span}; L01–L40 have no <code>youtu.be</code> ids in <code>lecture_youtube.json</code> yet). <a href="index.html">← Series index</a> · <a href="../index.html#ca-2027-satvik">Master index</a></p>
<table>
<tr><th>Lec #</th><th>Date(s)</th><th>Topic</th><th>Class</th><th>Links</th></tr>
{"".join(rows)}
</table>
<p class="meta">Class 31 = lecture 48 only (CSM 2026 hit-rate review). Lecture 48 is not part of Class 30 CAR.</p>
</div></body></html>
"""
    (SATVIK / "lecture-index.html").write_text(html, encoding="utf-8")


def coverage_report(m: dict[int, str]) -> tuple[int, list[int]]:
    have = sorted(m.keys())
    missing = [n for n in range(1, 87) if n not in m]
    return len(have), missing


def main() -> None:
    m = load_map()
    save_map(m)
    strip_series_index_watch()
    strip_master_index_watch()
    write_lecture_index(m)
    n, missing = coverage_report(m)
    print(f"YouTube IDs: {n}/86")
    print("Missing lecture numbers:", missing)


if __name__ == "__main__":
    main()