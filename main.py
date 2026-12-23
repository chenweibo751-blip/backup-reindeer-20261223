#!/usr/bin/env python3
"""Write one line naming Santa's backup reindeer, with the reason in the same breath."""

import os
import stat

LINE = "Rudolph's understudy is Plan Bambi — no glowing nose, just a reflective vest, a packed lunch, and 200 years of waiting by the phone."
LIMIT = 160


def output_dir():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return env
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        return "/output"
    return os.path.join(os.getcwd(), "output")


def main():
    assert "\n" not in LINE and "\r" not in LINE, "entry must be one line"
    assert 1 <= len(LINE) <= LIMIT, f"entry must be 1-{LIMIT} chars, got {len(LINE)}"
    assert LINE.strip(), "entry must not be only whitespace"

    directory = output_dir()
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, "entry.txt")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(LINE + "\n")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)  # 0644

    print(f"{len(LINE)} chars")
    print(LINE)


if __name__ == "__main__":
    main()
