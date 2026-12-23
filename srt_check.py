"""Find timing problems in plain SubRip captions."""
import argparse
import json
import re
from pathlib import Path
import sys


def stamp(text):
    if not re.fullmatch(r"[0-9]{2,}:[0-5][0-9]:[0-5][0-9],[0-9]{3}", text):
        raise ValueError(f"invalid timestamp {text!r}")
    h, m, s, ms = map(int, re.split("[:,]", text))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def check(text, min_ms=0):
    if min_ms < 0:
        raise ValueError("--min-ms must be nonnegative")
    if not text.strip():
        raise ValueError("empty file")
    previous = latest = -1
    owner = None
    ordered = True
    for number, block in enumerate(re.split(r"\n[ \t]*\n+", text.strip()), 1):
        lines = block.strip().splitlines()
        if len(lines) < 3 or not lines[0].isascii() or not lines[0].isdigit():
            raise ValueError(f"block {number}: expected index, timing and text")
        parts = lines[1].split("-->")
        if len(parts) != 2:
            raise ValueError(f"block {number}: expected one timing arrow")
        start, end = [stamp(p.strip()) for p in parts]
        if start < previous:
            ordered = False
            yield {"block": number, "issue": "out-of-order"}
        elif ordered and start < latest and end > start:
            yield {"block": number, "issue": "overlap", "with": owner,
                   "overlap_ms": min(end, latest) - start}
        if end <= start:
            yield {"block": number, "issue": "nonpositive-duration"}
        else:
            if end - start < min_ms:
                yield {"block": number, "issue": "short-duration", "duration_ms": end - start}
            if end > latest:
                latest, owner = end, number
        previous = start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--min-ms", type=int, default=0,
                        help="flag positive durations below this many milliseconds (default: 0)")
    args = parser.parse_args()
    try:
        issues = list(check(args.file.read_text(encoding="utf-8-sig"), min_ms=args.min_ms))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(issues, indent=2))
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
