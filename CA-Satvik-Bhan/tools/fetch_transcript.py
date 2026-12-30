#!/usr/bin/env python3
"""Download YouTube captions for lecture-notes-pipeline. Writes plain text to stdout or -o file."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
VENV_SITE = TOOLS / ".venv" / "lib"
for p in VENV_SITE.glob("python*/site-packages"):
    sys.path.insert(0, str(p))


def video_id(url_or_id: str) -> str:
    s = url_or_id.strip()
    m = re.search(r"(?:v=|youtu\.be/|/shorts/)([A-Za-z0-9_-]{6,})", s)
    return m.group(1) if m else s


def fetch(vid: str, languages: list[str]) -> str:
    from youtube_transcript_api import YouTubeTranscriptApi

    transcript = YouTubeTranscriptApi().fetch(vid, languages=languages)
    return "\n".join(s.text.strip() for s in transcript if s.text.strip())


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch YouTube transcript text")
    ap.add_argument("url_or_id", help="YouTube URL or video id")
    ap.add_argument("-o", "--output", type=Path, help="Write transcript to this file")
    ap.add_argument(
        "-l",
        "--lang",
        action="append",
        default=[],
        help="Caption language (repeatable). Default: en, hi, hi-IN, en-IN",
    )
    args = ap.parse_args()
    vid = video_id(args.url_or_id)
    langs = args.lang or ["en", "hi", "hi-IN", "en-IN", "en-US"]
    try:
        text = fetch(vid, langs)
    except Exception as e:
        print("fetch failed for %s: %s" % (vid, e), file=sys.stderr)
        print("Run: python3 -m venv %s/.venv && %s/.venv/bin/pip install youtube-transcript-api" % (TOOLS, TOOLS), file=sys.stderr)
        return 1
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print("wrote %d chars to %s" % (len(text), args.output), file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())