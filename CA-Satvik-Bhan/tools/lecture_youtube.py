"""Satvik Bhan YouTube lecture # → video id. Grows via notes.html scrape + manual entries."""
from __future__ import annotations

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = Path(__file__).resolve().parent / "lecture_youtube.json"

# Class folder slug → YouTube lecture numbers covered (for watch pills on class cards).
CLASS_LECTURES: dict[int, list[int]] = {
    1: [1],
    2: [2],
    3: [3],
    4: [4],
    5: [5],
    6: [6],
    7: [7],
    8: [8],
    9: [9],
    10: [10],
    11: [11],
    12: [12],
    13: [13],
    14: [14],
    15: [15],
    16: [16],
    17: [17],
    18: [18],
    19: [19],
    20: [20, 21],
    21: [21, 22, 23],
    22: [24, 25],
    23: [26, 27, 28],
    24: [29, 30, 31],
    25: [32, 33, 34],
    26: [35, 36, 37],
    27: [38, 39],
    28: [40, 41, 42, 43],
    29: [44, 45, 46],
    30: [47, 49],
    31: [48],
    32: [50, 51, 52, 53],
    33: [54, 55, 56],
    34: [57, 58, 59, 60],
    35: [61, 64, 65],
    36: [62, 63, 66, 67],
    37: [68, 69, 70],
    38: [71, 72, 73, 74, 75, 76, 83],
    39: [77, 78, 79, 80, 81, 82],
    40: [84, 85],
    41: [86],
}

# Rows for lecture-index.html (lec label, dates, topic, class #, folder under CA-Satvik-Bhan/)
LECTURE_INDEX_ROWS: list[tuple[str, str, str, str, str]] = [
    ("01", "02-07-2026", "Mythos / Cyber Security", "1", "2026-07-02_class01-mythos-cyber-security"),
    ("02", "02-07-2026", "Mythos Part 2", "2", "2026-07-02_class02-mythos-part2"),
    ("03", "09-07-2026", "Cyber Security Part 1", "3", "2026-07-09_class03-cyber-crime-attacks"),
    ("04", "09-07-2026", "Cyber Security Part 2", "4", "2026-07-09_class04-cyber-security-part2"),
    ("05–06", "15-07-2026", "Cyber Part 3 + AI/Nano", "5–6", "2026-07-15_class05-cyber-security-part3"),
    ("07–08", "18-07-2026", "Nanotechnology Parts 2–3", "7–8", "2026-07-18_class07-nanotechnology-part2"),
    ("09–10", "23-07-2026", "Cryosphere Parts 1–2", "9–10", "2026-07-23_class09-cryosphere-part1"),
    ("11–13", "25-07-2026", "Coastal erosion + EQ", "11–13", "2026-07-25_class11-coastal-erosion-part1"),
    ("14–17", "29-07 – 01-08", "IPR Parts 1–4", "14–17", "2026-07-29_class14-ipr-part1"),
    ("18–19", "02-08-2026", "Earthquake / Tsunami", "18–19", "2026-08-02_class18-eq-tsunami-part2"),
    ("20–23", "06–09-08", "EIA + PPP", "20–22", "2026-08-06_class20-eia"),
    ("24", "09-08-2026", "PPP Part 2", "22", "2026-08-09_class22-ppp-models-challenges"),
    ("25", "09-08-2026", "PPP Part 3", "22", "2026-08-09_class22-ppp-models-challenges"),
    ("26–28", "14-08-2026", "Education Parts 1–3", "23", "2026-08-14_class23-education"),
    ("29–31", "19-08-2026", "Skill Development Parts 1–3", "24", "2026-08-19_class24-skill-development"),
    ("32–34", "23–29-08", "Local self-government", "25", "2026-08-23_class25-local-self-government"),
    ("35–37", "29-08 – 02-09", "Malnutrition Parts 1–3", "26", "2026-08-29_class26-malnutrition"),
    ("38–39", "04-09-2026", "Obesity Parts 1–2", "27", "2026-09-04_class27-obesity"),
    ("40", "05-09-2026", "IR framework + Diaspora Part 1", "28", "2026-09-05_class28-diaspora"),
    ("41–43", "05–07-09", "Diaspora Parts 2–4", "28", "2026-09-05_class28-diaspora"),
    ("44–46", "09-09-2026", "SCO Parts 1–3", "29", "2026-09-09_class29-sco"),
    ("47, 49", "09 & 16-09", "Central Asian Republics", "30", "2026-09-16_class30-central-asian-republics"),
    ("48", "16-09-2026", "CSM 2026 hit-rate (meta)", "31", "2026-09-16_class31-csm2026-hit-rate"),
    ("50–53", "19–20-09", "Health Parts 1–4", "32", "2026-09-19_class32-health"),
    ("54–56", "24–26-09", "BRICS Parts 1–3", "33", "2026-09-24_class33-brics"),
    ("57–60", "26-09 – 01-10", "SHG Parts 1–4", "34", "2026-09-26_class34-shg"),
    ("61, 64–65", "01 & 09-10", "Civil Society / CSO", "35", "2026-10-01_class35-civil-society-cso"),
    ("62–63, 66–67", "07 & 11-10", "Centre–State Relations", "36", "2026-10-07_class36-centre-state-relations"),
    ("68–70", "17-10-2026", "Nobel Prizes 2026", "37", "2026-10-17_class37-nobel-prizes"),
    ("71–76", "21–24-10", "Judiciary Parts 1–6", "38", "2026-10-21_class38-judiciary"),
    ("77–82", "28–31-10", "Poverty Parts 1–6", "39", "2026-10-28_class39-poverty"),
    ("83", "31-10-2026", "Judiciary — PILs", "38", "2026-10-21_class38-judiciary"),
    ("84–85", "05-11-2026", "Inequality Parts 1–2", "40", "2026-11-05_class40-inequality"),
    ("86", "06-11-2026", "Globalisation", "41", "2026-11-06_class41-globalisation"),
]

# Manual / historical ids (L41–43 from user chat; L44–86 in notes)
_MANUAL: dict[int, str] = {
    41: "DYSLtnn_fAQ",
    42: "f1VzP-LeVVg",
    43: "lTAfH-rNWHE",
    44: "SBFhHduSs5E",
    45: "s_7HunS4QpI",
    46: "m-EZjX7wIOE",
    47: "-QzxJ-viP6U",
    48: "VdDImC9RsJo",
    49: "RLJqvmyRalk",
    50: "XZAqSrp9HP0",
    51: "9wyFrMe1Etg",
    52: "6BQE7S0yjkw",
    53: "aICGzyzkuUg",
    54: "zKdNbcIyTgI",
    55: "wt-G7VbXGME",
    56: "7YhrXlTJbtI",
    57: "NSCf1t-ZHnE",
    58: "_-PUxGwQ8gM",
    59: "Z9Vv2hXhLVs",
    60: "M3SraaVyQ0o",
    61: "7YguH9wT2q0",
    62: "ztZrgYsU6bA",
    63: "Hz2PI_xsLYg",
    64: "ByArDEc3ohQ",
    65: "C9zIF7i2H6o",
    66: "ikf9Uf9hwig",
    67: "TOrDN8efv_c",
    68: "tX02f5Nza6c",
    69: "9sQxcThQob8",
    70: "xARTM9Yttqs",
    71: "SlhMJdFzCWY",
    72: "lfje2-2uZnw",
    73: "KlHzwv4_anQ",
    74: "bxox-VIazJQ",
    75: "3e1c_LrBgsk",
    76: "sBZWpfTCjjo",
    77: "dMk2ffUgq1w",
    78: "QViS2ZZlT1M",
    79: "T-7VLfYMJQc",
    80: "hzrHWeP63To",
    81: "f2E9JSAfhb4",
    82: "32xlsim2XZw",
    83: "ZMtpTvrupNc",
    84: "-DFQ_it3BKI",
    85: "b7UnHfpEYIk",
    86: "q1rtgT6FBVI",
}


def _parse_lec_label(label: str) -> list[int]:
    label = label.replace(",", " ").replace("–", "-").strip()
    out: list[int] = []
    for part in label.split():
        if "-" in part:
            a, b = part.split("-", 1)
            if a.isdigit() and b.isdigit():
                out.extend(range(int(a), int(b) + 1))
        elif part.isdigit():
            out.append(int(part))
    return out


def scrape_notes() -> dict[int, str]:
    found: dict[int, str] = {}
    for notes in BASE.glob("*/notes.html"):
        text = notes.read_text(encoding="utf-8", errors="replace")
        for vid, num in re.findall(
            r'href="https://youtu\.be/([^"]+)">(\d+)</a>', text
        ):
            found[int(num)] = vid
    return found


def load_map() -> dict[int, str]:
    merged = dict(_MANUAL)
    merged.update(scrape_notes())
    if DATA.exists():
        merged.update({int(k): v for k, v in json.loads(DATA.read_text()).items()})
    return dict(sorted(merged.items()))


def save_map(m: dict[int, str]) -> None:
    DATA.write_text(json.dumps(m, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def lec_nums_for_row(lec_label: str) -> list[int]:
    return _parse_lec_label(lec_label)


def fmt_watch_pills(lec_nums: list[int], m: dict[int, str], *, css: str) -> str:
    ids = [(n, m[n]) for n in lec_nums if n in m]
    if not ids:
        return ""
    if len(ids) == 1:
        n, vid = ids[0]
        return f'<a class="{css}" href="https://youtu.be/{vid}" target="_blank" rel="noopener">Watch L{n}</a>'
    if len(ids) == len(lec_nums) and lec_nums == list(range(lec_nums[0], lec_nums[-1] + 1)):
        a, b = lec_nums[0], lec_nums[-1]
        return f'<a class="{css}" href="https://youtu.be/{ids[0][1]}" target="_blank" rel="noopener">Watch L{a}–{b}</a>'
    return " ".join(
        f'<a class="{css}" href="https://youtu.be/{vid}" target="_blank" rel="noopener">L{n}</a>'
        for n, vid in ids
    )


def fmt_index_yt_links(lec_label: str, m: dict[int, str]) -> str:
    nums = lec_nums_for_row(lec_label)
    parts = [
        f' <a href="https://youtu.be/{m[n]}">{n}</a>' for n in nums if n in m
    ]
    extra = ""
    if lec_label.startswith("47"):
        extra = ' <span style="color:#8b3a3a">(no 48 — see Class 31)</span>'
    return "".join(parts) + extra