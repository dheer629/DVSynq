"""Check the documentation and build the printable guide from the pages in docs/.

    python tools/make_guide.py VERSION        check, then write docs/releases/DVSynq-User-Guide-<VERSION>.pdf and .zip
    python tools/make_guide.py --check        only check links, anchors and pictures

The release workflow attaches both files to the release. Needs: pip install markdown playwright pypdf, and Chromium.
"""
from __future__ import annotations

import argparse
import asyncio
import html
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPO = "https://github.com/dheer629/DVSynq"
PAGES = ["getting-started", "sessions", "terminal", "tunnels", "file-transfer", "kubernetes-and-monitoring", "brain", "ai-providers",
         "devops-tools", "knowledge-and-documents", "automation", "personalize", "command-line", "keyboard-shortcuts", "files-and-settings", "troubleshooting"]
LINK = re.compile(r"(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^)\s]+)\)")

CSS = """*{box-sizing:border-box}html{scroll-padding-top:60px}body{margin:0;background:#eef2f5;color:#1b2733;font:15px/1.55 "Segoe UI",Arial,sans-serif}
a{color:#00606b;text-underline-offset:3px}section{max-width:900px;margin:24px auto;background:#fff;padding:36px 48px;border-radius:8px}
h1,h2,h3,h4{line-height:1.2;color:#0f2133}h2{font-size:28px;margin:0 0 14px}h3{font-size:20px;margin:28px 0 8px}h4{font-size:16px;margin:20px 0 6px}
p,ul,ol,table,pre{margin:10px 0}ul,ol{padding-left:22px}li{margin:4px 0}code{font:.92em Consolas,"DejaVu Sans Mono",monospace;background:#edf2f6;border-radius:3px;padding:0 3px;overflow-wrap:anywhere}
pre{white-space:pre-wrap;background:#0f2133;padding:12px 16px;border-radius:6px;color:#e8f4f6}pre code{background:none;padding:0}
table{width:100%;font-size:.94em;border-collapse:collapse}td,th{padding:7px 9px;text-align:left;vertical-align:top;border-bottom:1px solid #dbe4ea}
th{border-bottom:2px solid #0f2133}blockquote{border-left:4px solid #c98a00;background:#fdf6e7;margin:12px 0;padding:6px 14px}
img{max-width:100%;max-height:440px;display:block;margin:14px auto;border:1px solid #cfd9e0;border-radius:6px}
.cover{background:#0f2133;color:#fff}.cover h1{font-size:54px;margin:40px 0 4px;color:#fff}.cover p{font-size:18px;max-width:560px}.cover a{color:#8fe9f2}
.cover .ver{color:#8fe9f2;font-weight:600}.toc a{text-decoration:none}.toc li{margin:7px 0}
nav{position:sticky;top:0;background:#0f2133;padding:11px;text-align:center;z-index:2}nav a{color:#fff;margin:0 10px}
@media print{body{background:#fff}nav{display:none}section{max-width:none;margin:0;padding:0;break-before:page}
 .cover{padding:26mm 14mm;min-height:245mm;break-before:auto;border-radius:0}h3,h4{break-after:avoid}img{max-height:100mm;break-inside:avoid}tr,pre{break-inside:avoid}a{text-decoration:none}}"""


def slug(text: str, sep: str = "-") -> str:
    text = re.sub(r"<[^>]+>|[`*]", "", text)
    return re.sub(r"[^\w\- ]", "", html.unescape(text).strip().lower()).replace(" ", "-")


def anchors(md: str) -> set[str]:
    return {slug(x) for x in re.findall(r"^#{1,6} (.+)$", re.sub(r"(?s)^```.*?^```", "", md, flags=re.M), re.M)}


def check(building: str = "") -> list[str]:
    """Broken links and anchors, missing pictures, pictures nobody uses, pages missing in the index."""
    files = [ROOT / x for x in ("README.md", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md")] + sorted(DOCS.glob("*.md"))
    bad, used = [], set()
    for f in files:
        for bang, text, target in LINK.findall(re.sub(r"(?s)^```.*?^```", "", f.read_text(encoding="utf-8"), flags=re.M)) + [
                ("", "", t) for t in re.findall(r'(?:href|src)="([^"]+)"', f.read_text(encoding="utf-8"))]:
            if target.startswith(("http", "mailto:")):
                continue
            path, _, frag = target.partition("#")
            p = (f.parent / path).resolve() if path else f
            if building and p.name == f"DVSynq-User-Guide-{building}.pdf":
                continue                                   # about to be written
            if not p.exists():
                bad.append(f"{f.relative_to(ROOT)}: missing {target}")
            elif frag and frag not in anchors(p.read_text(encoding="utf-8")):
                bad.append(f"{f.relative_to(ROOT)}: no heading for {target}")
            if p.suffix == ".webp":
                used.add(p.name)
                if bang and len(text) < 8:
                    bad.append(f"{f.relative_to(ROOT)}: describe the picture {p.name}")
    bad += [f"unused picture docs/images/{p.name}" for p in sorted((DOCS / "images").glob("*")) if p.name not in used]
    index = (DOCS / "README.md").read_text(encoding="utf-8")
    bad += [f"docs/README.md does not list {p}.md" for p in PAGES if f"({p}.md)" not in index]
    return bad


def build_html(version: str) -> tuple[str, set[str]]:
    import markdown
    parts, toc = [], []
    for page in PAGES:
        md = (DOCS / f"{page}.md").read_text(encoding="utf-8")
        title = md.split("\n", 1)[0].lstrip("# ").strip()
        toc.append(f'<li><a href="#{page}">{html.escape(title)}</a></li>')

        def link(m, page=page):
            bang, text, target = m.groups()
            if bang or target.startswith("http"):
                return m.group(0)
            path, _, frag = target.partition("#")
            other = Path(path).stem if path else page
            if other in PAGES and "/" not in path:
                return f"[{text}](#{other}{'--' + frag if frag else ''})"
            rel = os.path.normpath(os.path.join("docs", path)).replace("\\", "/")
            return f"[{text}]({REPO}/blob/main/{rel}{'#' + frag if frag else ''})"
        md = re.sub(r"^(#+) ", r"#\1 ", LINK.sub(link, md), flags=re.M) if "```" not in md else "".join(
            seg if i % 2 else re.sub(r"^(#+) ", r"#\1 ", LINK.sub(link, seg), flags=re.M) for i, seg in enumerate(re.split(r"(?ms)(^ *```.*?^ *```$)", md)))
        body = markdown.markdown(md, extensions=["tables", "fenced_code", "toc", "sane_lists"], tab_length=3,
                                 extension_configs={"toc": {"slugify": lambda t, s, page=page: f"{page}--{slug(t)}"}})
        body = re.sub(r'<h2 id="[^"]+"', f'<h2 id="{page}"', body, count=1)
        parts.append(f"<section>{body}</section>")
    body = "".join(parts)
    images = set(re.findall(r'src="(images/[^"]+)"', body))
    cover = (f'<section class="cover"><h1>DVSynq AI</h1><p class="ver">User guide · Version {version}</p>'
             "<p>SSH, file transfer, Kubernetes and a careful AI assistant in one Windows terminal.</p>"
             f'<p><a href="{REPO}">{REPO.split("//")[1]}</a></p></section>'
             f'<section class="toc" id="contents"><h2>Contents</h2><ol>{"".join(toc)}</ol>'
             "<p>The examples use an invented company. Replace host names, clusters and namespaces with your own.</p></section>")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>DVSynq AI user guide {version}</title>'
            f'<style>{CSS}</style></head><body><nav><a href="#contents">Contents</a><a href="{REPO}">GitHub</a></nav>{cover}{body}</body></html>'), images


async def to_pdf(src: Path, pdf: Path, version: str) -> int:
    from playwright.async_api import async_playwright
    from pypdf import PdfReader, PdfWriter
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        pg = await b.new_page()
        await pg.goto(src.as_uri(), wait_until="networkidle")
        lost = await pg.evaluate("[...document.querySelectorAll('a[href^=\"#\"]')].map(a => a.getAttribute('href').slice(1)).filter(i => !document.getElementById(i))")
        if lost:
            raise SystemExit(f"links without a target in the guide: {lost}")
        await pg.emulate_media(media="print")
        style = "font:8px Segoe UI,Arial;color:#5a6b78;width:100%;padding:0 15mm"
        await pg.pdf(path=str(pdf), format="A4", print_background=True, display_header_footer=True, outline=True, tagged=True,
                     margin={"top": "16mm", "bottom": "16mm", "left": "15mm", "right": "15mm"},
                     header_template=f'<div style="{style}">DVSynq AI user guide {version}</div>',
                     footer_template=f'<div style="{style};text-align:right"><span class="pageNumber"></span></div>')
        await b.close()
    w = PdfWriter(clone_from=PdfReader(str(pdf)))
    w.add_metadata({"/Title": f"DVSynq AI user guide {version}"})
    w.write(str(pdf))
    return len(w.pages)


def main(version: str) -> None:
    bad = check(version)
    if bad:
        raise SystemExit("Fix the documentation first:\n  " + "\n  ".join(bad))
    if not version:
        return print("DOCS: links, anchors and pictures are fine")
    page, images = build_html(version)
    out = DOCS / "releases" / f"DVSynq-User-Guide-{version}"
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "images").mkdir()
        (t / "START-HERE.html").write_text(page, encoding="utf-8")
        for rel in images:
            shutil.copy2(DOCS / rel, t / rel)
        pages = asyncio.run(to_pdf(t / "START-HERE.html", out.with_name(out.name + ".pdf"), version))
        with zipfile.ZipFile(out.with_name(out.name + ".zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(t.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(t).as_posix())
    print(f"GUIDE {version}: {pages} pages, {len(images)} pictures")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("version", nargs="?", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not a.version and not a.check:
        ap.error("give a VERSION or --check")
    main("" if a.check else a.version)
