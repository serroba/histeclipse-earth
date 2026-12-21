"""Measure checked-out Pages files against the precise PR base without a second checkout."""

import argparse
from pathlib import Path
import re
import subprocess

from scripts.pages_report import Site, compare, measure


def baseline(sha: str) -> Site:
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Expected a full base commit SHA")
    tree = subprocess.check_output(["git", "ls-tree", "-rlz", sha + ":docs"])
    site = Site()
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, kind, _, size = header.split()
        if kind != b"blob" or mode not in (b"100644", b"100755"):
            raise ValueError("Expected regular files in the base site")
        site.add(Path(name.decode("utf-8", errors="replace")), int(size))
    return site


if __name__ == "__main__":
    from scripts.enso import BUDGET, WARNING

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    args = parser.parse_args()
    proposed = measure(Path("docs"))
    compare(baseline(args.base), proposed, BUDGET, warning=WARNING)
    if not proposed.count or proposed.total > BUDGET:
        raise SystemExit("Empty site or Earth storage budget exceeded")
