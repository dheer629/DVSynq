"""Build the printable PDF and the offline HTML ZIP of docs/USER_GUIDE.md.

    python tools/make_guide.py VERSION

Writes docs/releases/DVSynq-User-Guide-<VERSION>.pdf and .zip (START-HERE.html + the images it uses).
CI attaches both to the GitHub release of that version. Needs: pip install markdown playwright; a Chromium.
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

import markdown

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPO = "https://github.com/dheer629/DVSynq"

CSS = """*{box-sizing:border-box}html{scroll-padding-top:70px}body{margin:0;background:#e8eff3;color:#172d41;font:15px/1.5 "Segoe UI",Arial,sans-serif}
a{color:#005c69;text-underline-offset:3px}section{max-width:940px;margin:22px auto;background:#fff;padding:34px 46px;border-top:6px solid #057572}
h1,h2,h3,h4{line-height:1.15;color:#102b42;letter-spacing:-.4px}h2{font-size:29px;margin:6px 0 14px}h3{font-size:21px;margin:26px 0 8px}h4{font-size:17px}
p,ul,ol,table,pre{margin:10px 0}ul,ol{padding-left:23px}li{margin:5px 0}code{font:.93em Consolas,monospace;background:#eaf1f5;overflow-wrap:anywhere}
pre{white-space:pre-wrap;background:#10283c;padding:13px 16px;border-radius:7px;color:#edfffa}pre code{background:none}
table{width:100%;font-size:.92em;border-collapse:collapse}td,th{padding:6px 8px;text-align:left;vertical-align:top;border-bottom:1px solid #d7e3e8}
tbody tr:nth-child(even){background:#f1f6f8}th{background:#173a52;color:#fff}blockquote{border-left:4px solid #09847c;background:#e5f6f2;margin:12px 0;padding:8px 14px}
img{max-width:100%;max-height:420px;display:block;margin:16px auto 6px;object-fit:contain;border:1px solid #c5d4dd}
p em:only-child{display:block;text-align:center;font-size:13px;color:#344e63}
.cover{background:#10273e;color:#fff;border-top:9px solid #55dfc1}.cover h1{font-size:64px;letter-spacing:-2px;margin:60px 0 0;color:#fff}
.cover h2{color:#83f1d9;font-weight:400;font-size:34px;margin:0 0 22px}.cover p{font-size:19px;max-width:600px}.cover a{color:#a6f5e7}
.cover img{border-color:#48667b;max-height:none}.ver{font:700 13px "Segoe UI";letter-spacing:1.4px;text-transform:uppercase;color:#a6f5e7}
nav{position:sticky;top:0;background:#0f293d;color:#fff;z-index:2;padding:10px;display:flex;justify-content:center;gap:16px}nav a{color:#fff}
@media print{body{background:#fff}nav{display:none}section{max-width:none;margin:0;padding:0 0 0 0;border:0;break-before:page}
 .cover{padding:28mm 16mm;min-height:250mm;break-before:auto}h2{margin-top:0}h3{break-after:avoid}img{max-height:105mm;break-inside:avoid}
 tr,pre{break-inside:avoid}a{color:#005c69;text-decoration:none}}"""


def gh_slug(text: str, sep: str = "-") -> str:
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"[^\w\- ]", "", html.unescape(text).strip().lower()).replace(" ", "-")


def build_html(version: str) -> tuple[str, set[str]]:
    md = (DOCS / "USER_GUIDE.md").read_text(encoding="utf-8")
    md = md.split("\n", 1)[1]                                   # the cover replaces the H1
    md = re.sub(r"^\*\*Version [^\n]*\n", "", md, count=1, flags=re.M)
    # the contents' page numbers belong to an older PDF: drop that column here (entries are links)
    md = re.sub(r"^Page numbers match[^\n]*\n", "Select a chapter or a section. The [feature gallery](GALLERY.md) shows every scenario with screenshots.\n", md, count=1, flags=re.M)
    md = md.replace("| Page | Chapter | In this chapter |\n|---:|---|---|", "| Chapter | In this chapter |\n|---|---|", 1)
    md = re.sub(r"^\| \d+ \| (\d+\. \[)", r"| \1", md, flags=re.M)
    # links to other repository files open on GitHub; images stay local
    def link(m):
        text, target = m.group(1), m.group(2)
        if target.startswith(("http", "#", "images/")) or m.group(0).startswith("!"):
            return m.group(0)
        path = os.path.normpath(os.path.join("docs", target.split("#")[0])).replace("\\", "/")
        anchor = ("#" + target.split("#", 1)[1]) if "#" in target else ""
        return f"[{text}]({REPO}/blob/main/{path}{anchor})"
    md = re.sub(r"!?\[([^\]]*)\]\(([^)\s]+)\)", link, md)
    body = markdown.markdown(md, extensions=["tables", "fenced_code", "toc", "attr_list"],
                             extension_configs={"toc": {"slugify": gh_slug}})
    images = set(re.findall(r'src="(images/[^"]+)"', body))
    parts = re.split(r"(?=<h2 )", body)
    sections = "".join(f"<section>{p}</section>" for p in parts if p.strip())
    cover = (f'<section class="cover"><div class="ver">Windows x64 · Version {version}</div><h1>DVSynq AI</h1><h2>Windows user guide</h2>'
             '<p>Connect to hosts, compare terminal output and investigate incidents with evidence you can verify.</p>'
             '<img src="images/handbook/workspace.png" alt="DVSynq workspace">'
             f'<p><a href="{REPO}">GitHub repository</a> · <a href="{REPO}/releases/tag/v{version}">Windows downloads</a> · '
             f'<a href="{REPO}/blob/main/docs/GALLERY.md">Feature gallery</a></p></section>')
    images.add("images/handbook/workspace.png")
    page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>DVSynq AI | Windows user guide {version}</title><style>{CSS}</style></head><body>'
            f'<nav><strong>DVSynq AI {version}</strong><a href="#contents">Contents</a><a href="{REPO}/blob/main/docs/GALLERY.md">Gallery</a></nav>'
            f"{cover}{sections}</body></html>")
    return page, images


async def to_pdf(html_file: Path, pdf: Path, version: str) -> int:
    from playwright.async_api import async_playwright
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        pg = await b.new_page()
        await pg.goto(html_file.as_uri(), wait_until="networkidle")
        await pg.emulate_media(media="print")
        await pg.pdf(path=str(pdf), format="A4", print_background=True, display_header_footer=True,
                     margin={"top": "16mm", "bottom": "16mm", "left": "15mm", "right": "15mm"},
                     header_template=f'<div style="font:8px Segoe UI,Arial;color:#175569;width:100%;padding:0 15mm;letter-spacing:1px">DVSYNQ AI · WINDOWS USER GUIDE {version}</div>',
                     footer_template='<div style="font:8px Segoe UI,Arial;color:#175569;width:100%;text-align:right;padding:0 15mm"><span class="pageNumber"></span> / <span class="totalPages"></span></div>')
        await b.close()
    from pypdf import PdfReader, PdfWriter
    r = PdfReader(str(pdf))
    w = PdfWriter(clone_from=r)
    w.add_metadata({"/Title": f"DVSynq AI | Windows user guide {version}"})
    w.write(str(pdf))
    return len(r.pages)


def main(version: str) -> None:
    page, images = build_html(version)
    out = DOCS / "releases"
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "START-HERE.html").write_text(page, encoding="utf-8")
        missing = []
        for rel in sorted(images):
            src = DOCS / rel
            if src.exists():
                (t / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, t / rel)
            else:
                missing.append(rel)
        if missing:
            raise SystemExit(f"missing images: {missing}")
        pages = asyncio.run(to_pdf(t / "START-HERE.html", out / f"DVSynq-User-Guide-{version}.pdf", version))
        with zipfile.ZipFile(out / f"DVSynq-User-Guide-{version}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(t.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(t).as_posix())
    print(f"GUIDE {version}: {pages} PDF pages, {len(images)} images, "
          f"{(out / f'DVSynq-User-Guide-{version}.pdf').stat().st_size // 1024} KB PDF, "
          f"{(out / f'DVSynq-User-Guide-{version}.zip').stat().st_size // 1024} KB ZIP")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    main(ap.parse_args().version)
