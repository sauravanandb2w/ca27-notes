#!/usr/bin/env python3
"""Generate CA-Mains-2027|2026/index.html from class subfolders (GitHub Pages folder URLs)."""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SERIES = (
    (
        "CA-Mains-2027",
        "Dipin Sir — CA Mains 2027 (CAVA27)",
        "2027",
        "ca-2027",
        "ca-2027-dipin",
    ),
    (
        "CA-Mains-2026",
        "Dipin Sir — CA Mains 2026 (CAVA26)",
        "2026",
        "ca-2026",
        "ca-2026-dipin",
    ),
)

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{page_title}</title>
<style>
  body {{ font-family: Georgia, serif; background:#faf9f6; color:#1f2328; margin:0; padding:36px 20px 80px; line-height:1.55; }}
  .wrap {{ max-width: 820px; margin: 0 auto; }}
  h1 {{ color:#2f2f6b; border-bottom:3px solid #2f2f6b; padding-bottom:12px; margin:0 0 6px; }}
  .meta {{ font-family: Arial, sans-serif; font-size:.9em; color:#57606a; margin-bottom:24px; }}
  .meta a {{ color:#2f2f6b; }}
  h2 {{ color:#2f2f6b; font-size:1.1em; margin:28px 0 8px; }}
  .card {{ display:flex; gap:14px; padding:12px 0; border-bottom:1px solid #e2ddd4; align-items:flex-start; }}
  .no {{ font-family:Arial,sans-serif; font-weight:bold; background:#eef0fb; color:#2f2f6b; border-radius:8px; min-width:48px; text-align:center; padding:6px 4px; }}
  .card a {{ color:#1f2328; font-weight:bold; }}
  .sub {{ font-family:Arial,sans-serif; font-size:.82em; color:#57606a; margin-top:4px; }}
  .pill {{ font-family:Arial,sans-serif; font-size:.75em; background:#eef0fb; color:#2f2f6b; border-radius:10px; padding:2px 8px; margin-left:6px; text-decoration:none; font-weight:normal; }}
</style>
</head>
<body>
<div class="wrap">
<h1>{h1}</h1>
<div class="meta">Lecture-wise notes and one-pagers. <a href="../index.html#ca">CA27</a> → <a href="../index.html#{year_id}">{year_label}</a> → <strong>Dipin Mains</strong> · <a href="../index.html#{series_id}">master index</a></div>
<h2>Lectures</h2>
"""

FOOT = """
</div>
</body>
</html>
"""


def class_label(folder: str) -> str:
    m = re.search(r"_class([^-]+)-", folder)
    return m.group(1) if m else "?"


def title_from_notes(notes: Path) -> str:
    text = notes.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"<title>([^<]+)</title>", text, re.I)
    if m:
        title = m.group(1)
        title = re.sub(r"^Class\s+[\d().A-Za-z\-]+\s*[—–-]\s*", "", title)
        return html.unescape(title.strip())
    m = re.search(r"<h1[^>]*>([^<]+)</h1>", text, re.I)
    return html.unescape(m.group(1).strip()) if m else folder


def date_from_folder(folder: str) -> str:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})_", folder)
    if not m:
        return ""
    y, mo, d = m.groups()
    return f"{d}-{mo}-{y}"


def build_series(rel: str, h1: str, year_label: str, year_id: str, series_id: str) -> int:
    series_dir = ROOT / rel
    folders = sorted(
        p.name
        for p in series_dir.iterdir()
        if p.is_dir() and (p / "notes.html").is_file()
    )
    cards: list[str] = []
    for folder in folders:
        label = class_label(folder)
        title = title_from_notes(series_dir / folder / "notes.html")
        date = date_from_folder(folder)
        sub = f"{date}" if date else ""
        one_pager = series_dir / folder / "one-pager.html"
        pill = (
            f'<a class="pill" href="{folder}/one-pager.html">1-pager</a>'
            if one_pager.is_file()
            else ""
        )
        cards.append(
            f'<div class="card"><span class="no">{html.escape(label)}</span><div>\n'
            f'  <a href="{folder}/notes.html">{html.escape(title)}</a>\n'
            f"  {pill}\n"
            f'  <div class="sub">{html.escape(sub)}</div>\n'
            f"</div></div>"
        )
    page = HEAD.format(
        page_title=h1,
        h1=h1,
        year_label=year_label,
        year_id=year_id,
        series_id=series_id,
    ) + "\n".join(cards) + FOOT
    (series_dir / "index.html").write_text(page, encoding="utf-8")
    return len(folders)


def main() -> None:
    for rel, h1, year_label, year_id, series_id in SERIES:
        n = build_series(rel, h1, year_label, year_id, series_id)
        print(f"wrote {rel}/index.html ({n} classes)")


if __name__ == "__main__":
    main()