#!/usr/bin/env python3
"""Inject YouTube watch links into Satvik indexes; regenerate lecture-index.html."""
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
    fmt_watch_pills,
    load_map,
    save_map,
)


def watch_html_for_class(class_no: int, m: dict[int, str], css: str) -> str:
    lecs = CLASS_LECTURES.get(class_no, [])
    return fmt_watch_pills(lecs, m, css=css)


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


def patch_series_index(m: dict[int, str]) -> None:
    p = SATVIK / "index.html"
    html = strip_existing_watch(p.read_text(encoding="utf-8"))
    if ".watch-yt" not in html:
        html = html.replace(
            ".pill { font-family:Arial,sans-serif;",
            ".pill.watch-yt { background:#fff7e6; border:1px solid #c28a1a; color:#6b4f15; }\n  .pill { font-family:Arial,sans-serif;",
            1,
        )

    def repl(card: re.Match) -> str:
        block = card.group(0)
        mo = re.search(r'<span class="no">(\d+)</span>', block)
        if not mo:
            return block
        n = int(mo.group(1))
        watch = watch_html_for_class(n, m, "pill watch-yt")
        if not watch:
            return block
        return re.sub(
            r'(<a class="pill" href="[^"]+/one-pager\.html">1-pager</a>)',
            r"\1 " + watch,
            block,
            count=1,
        )

    html = re.sub(
        r'<div class="card"><span class="no">\d+</span>.*?</div></div>',
        repl,
        html,
        flags=re.S,
    )
    p.write_text(html, encoding="utf-8")


def patch_master_index(m: dict[int, str]) -> None:
    p = ROOT / "index.html"
    html = strip_existing_watch(p.read_text(encoding="utf-8"))
    if ".watch-yt" not in html:
        html = html.replace(
            ".onepager-link:hover { background: #2f2f6b; color: #fff; }",
            ".onepager-link:hover { background: #2f2f6b; color: #fff; }\n  .onepager-link.watch-yt { background: #fff7e6; border-color: #c28a1a; color: #6b4f15; }\n  .onepager-link.watch-yt:hover { background: #c28a1a; color: #fff; }",
            1,
        )

    track_start = html.find('data-track="satvik"')
    track_end = html.find('data-track="2027"', track_start)
    if track_end < 0:
        track_end = html.find("</details>", track_start)
    head, satvik, tail = html[:track_start], html[track_start:track_end], html[track_end:]

    def repl_card(card: re.Match) -> str:
        block = card.group(0)
        mo = re.search(r'<span class="class-no"[^>]*>(\d+)</span>', block)
        if not mo:
            return block
        n = int(mo.group(1))
        watch = watch_html_for_class(n, m, "onepager-link watch-yt")
        if not watch:
            return block
        # after first 1-pager link
        return re.sub(
            r'(<a href="CA-Satvik-Bhan/[^"]+/one-pager\.html" class="onepager-link">1-pager</a>)',
            r"\1 " + watch,
            block,
            count=1,
        )

    satvik = re.sub(
        r'<div class="lecture-card" data-subject="ca">.*?</span>\s*</div>',
        repl_card,
        satvik,
        flags=re.S,
    )
    p.write_text(head + satvik + tail, encoding="utf-8")


def write_lecture_index(m: dict[int, str]) -> None:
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
<p class="meta">Lecture numbers are the titles on Satvik Bhan’s YouTube uploads. One <strong>class</strong> folder may merge several lectures. <a href="index.html">← Series index</a> · <a href="../index.html#ca2027">Master index</a></p>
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
    patch_series_index(m)
    patch_master_index(m)
    write_lecture_index(m)
    n, missing = coverage_report(m)
    print(f"YouTube IDs: {n}/86")
    print("Missing lecture numbers:", missing)


if __name__ == "__main__":
    main()