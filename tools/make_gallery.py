"""Build docs/GALLERY.md from end-to-end results: every scenario's screenshots with its title and what was checked.

    python tools/make_gallery.py RESULTS_DIR VERSION [--docs-captures DIR]

RESULTS_DIR holds one folder per suite (ui, features, ai, tunnels, rag, npp_ocr, dvsynq), each with ui_results.json and
screenshots/. Images are written as JPEG to docs/images/<VERSION>/<suite>/.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SUITES = [
    ("ui", "Workspace, sessions and terminals",
     "Sessions and import, terminal views, MultiExec, command bar, snippets, search, logging, SFTP, tunnels, network tools, "
     "scripts, layouts, knowledge base, MOP, AI attachments, settings, themes and accessibility."),
    ("features", "Formatting, Page view, spelling and safe commands (1.1.19-1.1.31)",
     "Format bar, Page view, Brain spelling, terminal switcher, Find and Replace, recipients, MultiExec groups, "
     "AI command review, connection pinning, Safe diagnosis, keyboard guide and AI settings."),
    ("tunnels", "PuTTY / SuperPuTTY import and tunnels",
     "Importing PuTTY and SuperPuTTY sessions, -L / -D / -R forwards carrying real traffic, PuTTY-style Change Settings, "
     "Check tunnels and Tunnel Doctor."),
    ("ai", "DVSynq Brain (AI helpers)",
     "16 providers, helpers in the terminal, filter and compare panels, approval modes, attachments, privacy masking, "
     "and the agent driving the window. Answers come from a local protocol server; see the validation record for live-model runs."),
    ("dvsynq", "DVSynq modules: Connect, Transfer, Kube, Pulse, Memory, Flow, Insight, Vault and the command line",
     "If this run had no Kubernetes cluster, the Kube pictures use the test suite's kubectl stand-in; the CI job runs "
     "the same scenarios against a real kind cluster."),
    ("rag", "Local document search", "PDF, Word, Excel, PowerPoint, Markdown and logs, with citations."),
    ("npp_ocr", "Notepad++-style tools and text from images", "Files, filters, regular expressions and OCR."),
]


def gh_anchor(title: str) -> str:
    """GitHub's heading anchor: lower case, drop punctuation except - and _, each space becomes -."""
    import re
    return re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")


def jpeg(src: Path, dst: Path, width: int = 1280) -> None:
    im = Image.open(src).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, quality=78, optimize=True, progressive=True)


def build(results: Path, version: str, extras: Path | None) -> None:
    img_root = ROOT / "docs" / "images" / version
    lines = [f"# DVSynq AI {version} · feature gallery", "",
             "[User guide](USER_GUIDE.md) · [Project overview](../README.md) · [Guide figure index](SCREENSHOTS.md) · "
             f"[Test results](validation/{version}/DVSYNQ-E2E.md)", "",
             "Every picture below was captured from the real application window during an end-to-end run against real "
             "OpenSSH servers. Each scenario lists what was checked. Click a picture for full size.", ""]
    toc, total_steps, total_checks, total_imgs = [], 0, 0, 0
    body: list[str] = []
    if extras and (extras / "captures.json").exists():
        caps = json.loads((extras / "captures.json").read_text(encoding="utf-8"))["shots"]
        toc.append("- [Session tree, Change Settings and views](#" + gh_anchor("Session tree, Change Settings and views") + ")")
        body += ["## Session tree, Change Settings and views", ""]
        for c in caps:
            rel = f"images/{version}/guide/{Path(c['file']).stem}.jpg"
            jpeg(extras / c["file"], ROOT / "docs" / rel)
            total_imgs += 1
            body += [f"**{c['caption']}**", "", f"[![{c['caption']}]({rel})]({rel})", ""]
    for key, title, about in SUITES:
        res_file = results / key / "ui_results.json"
        if not res_file.exists():
            continue
        data = json.loads(res_file.read_text(encoding="utf-8"))
        steps = data["steps"]
        n_checks = sum(len(s["checks"]) for s in steps)
        passed = all(s["status"] == "PASS" for s in steps)
        total_steps += len(steps)
        total_checks += n_checks
        anchor = gh_anchor(title)
        toc.append(f"- [{title}](#{anchor}) · {len(steps)} scenarios, {n_checks} checks")
        body += [f"## {title}", ""]
        if about:
            body += [about, ""]
        body += [f"{len(steps)} scenarios · {n_checks} checks · {'all passed' if passed else 'see the test results'}", ""]
        shots = results / key / "screenshots"
        for s in steps:
            files = []
            if s.get("shot") and (shots / s["shot"]).exists():
                files.append(shots / s["shot"])
            files += sorted(f for f in shots.glob(f"{s['id']}[a-z]_*.png"))
            body += [f"### {s['id']} · {s['title']}", ""]
            names = [c["name"] for c in s["checks"]]
            if names:
                body.append(f"Checked ({len(names)}): " + "; ".join(names[:6]) + ("; …" if len(names) > 6 else "") + ".")
                body.append("")
            for f in files:
                rel = f"images/{version}/{key}/{f.stem[:60]}.jpg"
                jpeg(f, ROOT / "docs" / rel)
                total_imgs += 1
                alt = s["title"].replace("[", "(").replace("]", ")")
                body += [f"[![{alt}]({rel})]({rel})", ""]
    lines += [f"**{total_steps} scenarios, {total_checks} checks and {total_imgs} screenshots.**", "", "## Contents", "", *toc, "", *body]
    (ROOT / "docs" / "GALLERY.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"GALLERY: {total_steps} scenarios, {total_checks} checks, {total_imgs} images -> docs/GALLERY.md, {img_root}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("version")
    ap.add_argument("--docs-captures")
    a = ap.parse_args()
    build(Path(a.results), a.version, Path(a.docs_captures) if a.docs_captures else None)
