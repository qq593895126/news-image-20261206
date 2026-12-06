#!/usr/bin/env python3
"""Entry point for the Dec 6, 2026 news-image entry.

Copies the pre-rendered image (assets/entry.png, drawn by render.py) to
the output directory as entry.png. Standard library only, no network,
no randomness: the same bytes are written on every run.

The grader runs this twice and requires identical output bytes; a plain
byte copy guarantees that. The output directory is $MAKEFUN_OUTPUT_DIR
when set, otherwise /output.
"""

import os
import shutil
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "assets", "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    shutil.copyfile(source, target)
    print("wrote %s (%d bytes)" % (target, os.path.getsize(target)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
