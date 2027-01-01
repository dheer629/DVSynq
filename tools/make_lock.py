"""Writes the SHA-256 of every file that PyPI has for each version in requirements.lock. Run it after a version was changed there.
pip then refuses a package that is not byte for byte the one that was tested:  pip install --require-hashes -r requirements.lock"""
import json
import re
import urllib.request
from pathlib import Path

LOCK = Path(__file__).resolve().parent.parent / "requirements.lock"


def main():
    text = LOCK.read_text(encoding="utf-8")
    out = [ln for ln in text.splitlines() if ln.startswith("#")]
    for name, ver, mark in re.findall(r"^([A-Za-z0-9_.-]+)==([^\s;\\]+)[ ]*(;[^\\\n]*)?", text, re.M):
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{ver}/json", timeout=60) as r:      # noqa: S310
            files = json.load(r)["urls"]
        # the build runs on Windows with Python 3.12: wheels for it, and the source
        good = [f for f in files if re.search(r"([\w.]*py3|[\w.]*cp312[\w.]*|cp3\d+-abi3)-.*(any|win_amd64)\.whl$", f["filename"]) or f["packagetype"] == "sdist"]
        assert good, (name, ver, [f["filename"] for f in files])
        out.append(f"{name}=={ver}{' ' + mark.strip() if mark else ''} \\")
        out.append(" \\\n".join(f"    --hash=sha256:{h}" for h in sorted({f['digests']['sha256'] for f in good})))
        if all(f["packagetype"] == "sdist" for f in good):
            print("only as source:", name, ver)
    LOCK.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(sum("==" in x for x in out), "packages")


if __name__ == "__main__":
    main()
