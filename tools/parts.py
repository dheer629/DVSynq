"""The parts of the Windows program: a list for machines (sbom.cdx.json, CycloneDX) and the licences for people (THIRD-PARTY-NOTICES.txt).

DVSynq.spec calls it with what PyInstaller really puts into the program, so a package that only the tests need is not in the list."""
import hashlib
import json
import platform
import re
from importlib import metadata
from pathlib import Path


def owners():
    """file -> package, for everything that is installed."""
    out = {}
    for d in metadata.distributions():
        for f in d.files or []:
            try:
                out[str(Path(d.locate_file(f)).resolve()).lower()] = d
            except OSError:
                pass
    return out


def licence(d):
    m = d.metadata
    short = m.get("License-Expression") or "; ".join(c.split("::")[-1].strip() for c in m.get_all("Classifier") or [] if c.startswith("License ::")) or (m.get("License") or "").splitlines()[:1] or "see its home page"
    texts = [(f.name, Path(d.locate_file(f)).read_text(encoding="utf-8", errors="replace")) for f in d.files or [] if re.match(r"(LICEN[CS]E|COPYING|NOTICE|AUTHORS)", f.name, re.I) and not f.name.endswith((".py", ".pyc"))]
    return (short if isinstance(short, str) else short[0])[:120], texts


def write(out: Path, sources, root: Path, version: str) -> list:
    """sources: the paths of all files that went into the program."""
    own, used = owners(), {}
    for s in sources:
        d = own.get(str(Path(s).resolve()).lower()) if s else None
        if d:
            used[re.sub(r"[-_.]+", "-", d.metadata["Name"]).lower()] = d
    comps, text = [], [f"DVSynq AI {version} contains the programs below. Each has its own licence. DVSynq itself: see LICENSE (MIT).", ""]
    for name in sorted(used):
        d = used[name]
        short, texts = licence(d)
        comps.append({"type": "library", "name": d.metadata["Name"], "version": d.version, "purl": f"pkg:pypi/{name}@{d.version}", "licenses": [{"license": {"name": short}}]})
        text += ["=" * 78, f"{d.metadata['Name']} {d.version}   {short}", f"https://pypi.org/project/{name}/{d.version}/", ""] + [f"--- {n}\n{t.strip()}\n" for n, t in texts]
    comps.append({"type": "framework", "name": "CPython", "version": platform.python_version(), "purl": f"pkg:generic/python@{platform.python_version()}", "licenses": [{"license": {"name": "PSF-2.0"}}]})
    text += ["=" * 78, f"Python {platform.python_version()}   PSF-2.0", "https://docs.python.org/3/license.html", ""]
    for f in sorted((root / "dvsynq" / "static" / "vendor").glob("*.js")):
        comps.append({"type": "file", "name": f.name, "version": "see vendor/README.md", "hashes": [{"alg": "SHA-256", "content": hashlib.sha256(f.read_bytes()).hexdigest()}], "licenses": [{"license": {"id": "MIT"}}]})
    text += ["=" * 78, "xterm.js and its add-ons   MIT", "Copyright (c) 2017-2024 The xterm.js authors, 2014-2016 SourceLair, 2012-2013 Christopher Jeffrey", "https://github.com/xtermjs/xterm.js/blob/master/LICENSE", "",
             "=" * 78, "Word list for the spelling check", (root / "dvsynq/static/vendor/spelling-LICENSE.txt").read_text(encoding="utf-8").strip(), ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "sbom.cdx.json").write_text(json.dumps({"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1, "metadata": {"component": {
        "type": "application", "name": "DVSynq AI", "version": version}}, "components": comps}, indent=1), encoding="utf-8")
    (out / "THIRD-PARTY-NOTICES.txt").write_text("\n".join(text), encoding="utf-8")
    return comps
