#!/usr/bin/env python3
"""Name Santa's backup reindeer in exactly one line.

Design notes
------------
* The entry is data, not output formatting: it is validated as a
  standalone string before any file is touched, so a bad edit fails
  loudly instead of publishing an invalid entry.
* Publishing is atomic.  Bytes go to a temp file in the destination
  directory, are fsynced, chmodded, then renamed over ``entry.txt``
  with :func:`os.replace`.  A reader therefore sees either the old
  complete entry or the new complete entry -- never a partial one --
  and the directory itself is fsynced so the rename survives a crash.
* Success is only reported after the published file is read back,
  decoded, re-validated, and compared byte-for-byte with the payload.
"""

from __future__ import annotations

import os
import stat
import sys
import tempfile
import unicodedata
from pathlib import Path

# Name first, reason in the same breath: no magic nose, so the
# understudy compensates with hi-vis, a packed lunch, and two
# centuries of patience -- one Rudolph sneeze from the starting line-up.
LINE = (
    "Santa's backup is Plan Bambi — no red nose, just a reflective "
    "vest, a packed lunch, and 200 years by the phone waiting for "
    "Rudolph to sneeze."
)
LIMIT = 160
ENTRY_NAME = "entry.txt"
FILE_MODE = stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH  # 0644


class EntryError(ValueError):
    """The candidate line would not be a valid one-line entry."""


def validate(line: str) -> str:
    """Return ``line`` unchanged, or raise EntryError saying why not."""
    if not isinstance(line, str):
        raise EntryError(f"entry must be str, got {type(line).__name__}")
    if not line.strip():
        raise EntryError("entry must not be empty or only whitespace")
    if line != line.strip():
        raise EntryError("entry must not have leading/trailing whitespace")
    if "  " in line or "\t" in line:
        raise EntryError("entry must use single spaces, no tabs")
    for ch in line:
        if ch in "\n\r\u2028\u2029":
            raise EntryError("entry must be exactly one line")
        if unicodedata.category(ch).startswith("C"):
            # Control/format chars (incl. bidi overrides) could fake a
            # second visual line or reorder the name out of sight.
            raise EntryError(
                f"entry contains control/format character U+{ord(ch):04X}"
            )
    if not 1 <= len(line) <= LIMIT:
        raise EntryError(f"entry must be 1-{LIMIT} chars, got {len(line)}")
    if "Plan Bambi" not in line:
        raise EntryError("entry must name the backup reindeer")
    return line


def output_dir() -> Path:
    """Where entry.txt belongs: env override, /output, else ./output."""
    env = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if env:
        return Path(env).expanduser()
    shared = Path("/output")
    if shared.is_dir() and os.access(shared, os.W_OK):
        return shared
    return Path.cwd() / "output"


def _fsync_dir(directory: Path) -> None:
    """Persist a rename inside ``directory`` (best effort on odd FSes)."""
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def atomic_write(path: Path, payload: bytes) -> None:
    """Atomically publish ``payload`` at ``path``, then verify it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=path.parent, prefix=".entry-", suffix=".tmp"
    )
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, FILE_MODE)  # set mode before it becomes visible
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    _fsync_dir(path.parent)

    # Verify through the published path, exactly as a reader would:
    # same bytes, decodable UTF-8, one trailing newline, still valid.
    landed = path.read_bytes()
    if landed != payload:
        raise EntryError(f"read-back mismatch for {path}")
    text = landed.decode("utf-8")
    if not text.endswith("\n") or text.count("\n") != 1:
        raise EntryError("entry.txt must end with exactly one newline")
    validate(text[:-1])


def main() -> int:
    try:
        line = validate(LINE)
        atomic_write(output_dir() / ENTRY_NAME, (line + "\n").encode("utf-8"))
    except (EntryError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"{len(line)} chars")
    print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
