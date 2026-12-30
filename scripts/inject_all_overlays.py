#!/usr/bin/env python3
"""Run all idempotent overlay injectors (Satvik, Dipin, Mains-2026 + Budget ES)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = [
    "inject_satvik_overlay.py",
    "inject_dipin_overlay.py",
    "inject_mains2026_overlay.py",
]


def main() -> int:
    for name in SCRIPTS:
        path = ROOT / "scripts" / name
        print("==>", name)
        r = subprocess.run([sys.executable, str(path)], cwd=ROOT)
        if r.returncode != 0:
            return r.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())