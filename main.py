#!/usr/bin/env python3
"""news-image-20261127 entrypoint (Python 3.13, standard library only).

The entry image is the entry.png beside this file; the program copies it to
/output/entry.png. Outside the grader's container, MAKEFUN_OUTPUT_DIR stands
in for /output:

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

The gate takes a whole PNG or JPEG of at most 1 MiB and 1024 by 1024 pixels,
and the judge sees exactly the bytes copied. Both runs write the same bytes
because the source file never changes.
"""

import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> None:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(
        os.path.join(HERE, "entry.png"),
        os.path.join(out_dir, "entry.png"),
    )


if __name__ == "__main__":
    main()
