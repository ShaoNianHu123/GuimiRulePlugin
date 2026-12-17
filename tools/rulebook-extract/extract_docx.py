#!/usr/bin/env python3
"""Extract plain text from a Docx for local rulebook searching.

Parameterised replacement for the old hard-coded _extract_rulebook.py helper.
Only the Python standard library is needed; output is a local, git-ignored file.
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def extract_text(docx: Path) -> str:
    with zipfile.ZipFile(docx) as archive:
        xml = archive.read("word/document.xml").decode("utf-8")
    return "".join(re.findall(r"<w:t[^>]*>([^<]+)</w:t>", xml))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", nargs="?", type=Path, help="input .docx (default: the only docx in docs/rulebook)")
    parser.add_argument("--out", type=Path, default=ROOT / "rulebook_dump.txt")
    args = parser.parse_args()

    docx = args.docx
    if docx is None:
        candidates = sorted((ROOT / "docs" / "rulebook").glob("*.docx"))
        if len(candidates) != 1:
            parser.error(f"expected exactly one .docx in docs/rulebook, found {len(candidates)}; pass one explicitly")
        docx = candidates[0]
    if not docx.is_file():
        parser.error(f"docx not found: {docx}")

    full = extract_text(docx)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(full, encoding="utf-8", newline="\n")
    print(f"OK {len(full)} chars -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
