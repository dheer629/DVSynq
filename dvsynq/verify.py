"""Are all files of this installation here, and as they were built? files.sha256 is made by the build.

It finds what a virus scanner took away, a broken copy or an update that was cut off. It does not protect against somebody who changes the
program on purpose: that is what the signature and the checksums of the release are for.
    python -m dvsynq.verify make DIR       python -m dvsynq.verify check DIR
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

NAME = "files.sha256"


def _hash(p: Path) -> str:
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def make(folder: Path) -> int:
    """folder: the one with DVSynq.exe and _internal."""
    out = folder / "_internal" / NAME
    files = sorted([p for p in folder.glob("DVSynq*") if p.suffix in ("", ".exe") and p.is_file()] + [p for p in (folder / "_internal").rglob("*") if p.is_file() and p != out])
    out.write_text("".join(f"{_hash(p)}  {p.relative_to(folder).as_posix()}\n" for p in files), encoding="utf-8", newline="\n")
    return len(files)


def check(folder: Path) -> dict:
    lst = folder / "_internal" / NAME
    if not lst.exists():
        return {"checked": 0, "missing": [], "changed": [], "why": "no list of files: started from the source" if not getattr(sys, "frozen", False) else f"{NAME} is missing"}
    missing, changed, n = [], [], 0
    for line in lst.read_text(encoding="utf-8").splitlines():
        want, _, name = line.partition("  ")
        if not name:
            continue
        n += 1
        try:
            if _hash(folder / name) != want:
                changed.append(name)
        except OSError:
            missing.append(name)
    return {"checked": n, "missing": missing, "changed": changed, "why": ""}


def here() -> Path:
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent


def sentence(r: dict) -> str:
    if not r["checked"]:
        return r["why"]
    bad = r["missing"] + r["changed"]
    if not bad:
        return f"all {r['checked']} files are complete"
    return (f"{len(r['missing'])} files are missing and {len(r['changed'])} changed, for example {', '.join(bad[:3])}. "
            "Install DVSynq again over it: your sessions and settings stay")


if __name__ == "__main__":
    d = Path(sys.argv[2])
    if sys.argv[1] == "make":
        print(f"{make(d)} files in {NAME}")
    else:
        res = check(d)
        print(sentence(res))
        sys.exit(1 if res["missing"] or res["changed"] or not res["checked"] else 0)
