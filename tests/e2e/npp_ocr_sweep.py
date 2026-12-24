"""Notepad++ files + images (local OCR) through the real UI, with a screenshot for every step.

Knowledge base: 22 Notepad++ files (every encoding Notepad++ can save, every EOL, odd/no extensions, Hindi/emoji,
tabs, a 5 MB single-line JSON) + edge files (empty, whitespace, renamed binary, NUL-padded log) + 13 images / scanned
documents (PNG screenshot, JPEG whiteboard photo, GIF, BMP, WEBP, 2-page TIFF, tiny, 6000x4000, transparent, EXIF-rotated,
blank, corrupt, scanned PDF). Text workbench "open file" encoding/EOL detection and Save as UTF-8-BOM/CRLF, MOP .txt
bytes, image attachments to a text-only model (OCR text), agent RAG answers from a whiteboard photo, duplicate upload,
folder drop, cache reuse after restart.

    python tests/e2e/npp_ocr_sweep.py --out npp_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
os.environ.setdefault("DVSYNQ_UI", "full")   # sweeps drive the full toolbar (sudo may drop the CI env); minimal look has its own steps
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import img_fixtures as I  # noqa: E402
import npp_fixtures as N  # noqa: E402
from ai_helpers_sweep import start_brain  # noqa: E402
from ui_sweep import Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__, mop  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

ENC_EXPECT = {"npp_utf8.txt": "UTF-8", "npp_utf8_bom.txt": "UTF-8-BOM", "npp_ansi_cp1252.txt": "ANSI (Windows-1252)",
              "npp_ucs2_le_bom.txt": "UTF-16 LE BOM", "npp_ucs2_be_bom.txt": "UTF-16 BE BOM", "npp_utf16le_nobom.txt": "UTF-16 LE",
              "eol_windows_crlf.txt": "Windows (CR LF)", "eol_unix_lf.txt": "Unix (LF)", "eol_old_mac_cr.txt": "Macintosh (CR)",
              "eol_mixed.txt": "Mixed EOL"}


async def run(out: Path):
    from playwright.async_api import async_playwright
    npp_dir, img_dir = out / "fixtures" / "notepadpp", out / "fixtures" / "images"
    npp = N.write(npp_dir)
    img_dir.mkdir(parents=True, exist_ok=True)
    imgs = {}
    for name, data, needle in I.make():
        (img_dir / name).write_bytes(data)
        imgs[name] = (img_dir / name, needle)
    corpus = {n: (needle, frag) for n, _, needle, frag in N.add_needles(N.corpus())}
    brain, brunner, burl = await start_brain()
    data = Path(tempfile.mkdtemp(prefix="dt_npp_"))
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(data))
    W.core, W.base = core, link.split("/?")[0]
    st, kb = core.store, core.kb
    S = W.chk
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    errors: list[str] = []

    async def kbq(q):
        await W.js("showPanel('kb', {silent:true})")
        await pg.fill("#kb-q", q)
        await W.js("kbSearch()")          # explicit search: no race with background list refreshes
        await pg.wait_for_timeout(150)
        return await W.js("[...document.querySelectorAll('#kb-results .kbhit')].map(h=>({doc:h.dataset.doc,text:h.innerText}))")

    async def open_doc(doc):
        await W.js(f"(()=>{{const d=document.createElement('div');d.className='kbhit';d.dataset.doc={json.dumps(doc)};document.getElementById('kb-results').append(d);d.click();}})()")
        await pg.wait_for_selector(".overlay .modal", timeout=15000)
        await pg.wait_for_timeout(500)
        return await pg.inner_text(".overlay .modal")

    async def wait_done(timeout=60, before=None):
        """Wait for a NEW answer bubble (attachments are OCR'd/uploaded before the agent starts) and the run to end."""
        end = time.time() + timeout
        while time.time() < end:
            n = await W.js("document.querySelectorAll('#agent-log .answer').length")
            if (before is None or n > before) and core.agent.task and core.agent.task.done():
                await pg.wait_for_timeout(400)
                return True
            await asyncio.sleep(0.25)
        return False

    async def last_answer():
        return await W.js("(()=>{const a=[...document.querySelectorAll('#agent-log .answer')];return a.length?a[a.length-1].innerText:''})()")

    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await b.new_context(viewport={"width": 1600, "height": 940}, accept_downloads=True)
        pg = await ctx.new_page()
        W.pg = pg
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(900)

        # ------------------------------------------------------------------ Notepad++ files in the KB
        async def s_upload_npp(r):
            await W.js("showPanel('kb')")
            S(r, "upload picker accepts any file (hosts, *.bak, *.log.1 have no/odd extensions)", await W.js("!document.getElementById('kb-upload').accept"))
            await pg.set_input_files("#kb-upload", [str(x) for x in npp.values()])
            await pg.wait_for_timeout(3500)
            docs = {d["doc"]: d for d in kb.list_docs()}
            ok = [n for n in corpus if docs.get("user:" + n, {}).get("sections", 0) >= 1]
            S(r, f"all {len(corpus)} Notepad++ files indexed ({len(ok)}/{len(corpus)})", len(ok) == len(corpus), sorted(set(corpus) - set(ok)))
            S(r, "summary toast instead of 26 toasts", await W.js("document.querySelectorAll('.toast').length") <= 3)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_npp_uploaded.png"))
        await W.step("Upload 26 Notepad++ files at once (KB panel)", s_upload_npp)

        async def s_encodings(r):
            for name in ("npp_utf8.txt", "npp_utf8_bom.txt", "npp_ansi_cp1252.txt", "npp_ucs2_le_bom.txt", "npp_ucs2_be_bom.txt", "npp_utf16le_nobom.txt"):
                needle, frag = corpus[name]
                hits = await kbq(needle)
                body = kb.read("user:" + name)
                S(r, f"{name}: found by search and decoded correctly ('{frag}')", hits and hits[0]["doc"] == "user:" + name and frag in body and "Ã" not in body and "�" not in body, (hits[:1], body[-120:]))
            txt = await open_doc("user:npp_ansi_cp1252.txt")
            S(r, "ANSI file shows € — ’ “ ” correctly in the viewer", "€1200 — owner’s “approval”" in txt, txt[-200:])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_ansi_viewer.png"))
            await W.close_modal()
        await W.step("Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM", s_encodings)

        async def s_eol(r):
            for name in ("eol_windows_crlf.txt", "eol_unix_lf.txt", "eol_old_mac_cr.txt", "eol_mixed.txt"):
                needle, frag = corpus[name]
                hits = await kbq(needle)
                lines = kb.read("user:" + name).splitlines()
                S(r, f"{name}: searchable, split into {len(lines)} lines", hits and hits[0]["doc"] == "user:" + name and len(lines) == 4, lines[:2])
            txt = await open_doc("user:eol_old_mac_cr.txt")
            S(r, "old-Mac CR-only file shows as separate numbered lines", "4" in txt and "rollout restart" in txt)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_cr_only_viewer.png"))
            await W.close_modal()
        await W.step("Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed", s_eol)

        async def s_ext(r):
            for name in ("sshd_config.bak", "hosts", "server.cfg", "nginx.conf", "app.log.1", "job.out", "readme.nfo", "notes.text", "kube.config"):
                hits = await kbq(corpus[name][0])
                S(r, f"{name}: indexed and found", hits and hits[0]["doc"] == "user:" + name)
            await kbq(corpus["hosts"][0])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_hosts_no_extension.png"))
        await W.step("Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts", s_ext)

        async def s_content(r):
            h = await kbq("पुनः आरंभ")
            S(r, "Hindi + emoji text searchable", h and h[0]["doc"] == "user:unicode_hindi_emoji.txt", h[:1])
            h = await kbq(corpus["tabs_and_long_paths.tsv"][0])
            S(r, "tab-separated file indexed", h and h[0]["doc"] == "user:tabs_and_long_paths.tsv")
            t0 = time.time()
            hit = kb.search("zeppelin-needle")
            S(r, f"5 MB single-line minified JSON: needle found in {1000 * (time.time() - t0):.0f} ms, cited as line 1",
              hit and hit[0]["doc"] == "user:minified_one_line.json" and hit[0]["cite"].endswith(":1") and "zeppelin-needle" in hit[0]["excerpt"], hit[:1])
            await kbq("zeppelin-needle")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_minified_json.png"))
        await W.step("Content corner cases: Hindi/emoji, tabs, 5 MB single line", s_content)

        async def s_edge(r):
            docs = {d["doc"]: d for d in kb.list_docs()}
            S(r, "empty file flagged 'empty file' (not a silent 0-passage doc)", docs.get("user:empty.txt", {}).get("error") == "empty file", docs.get("user:empty.txt"))
            S(r, "whitespace-only file flagged", docs.get("user:whitespace_only.txt", {}).get("error") == "empty file")
            S(r, "renamed binary (.exe as .txt) rejected, not indexed as garbage", "user:renamed_binary.txt" not in docs or docs["user:renamed_binary.txt"].get("error"))
            resp = await pg.request.post(W.base + "/api/kb", multipart={"file": {"name": "renamed_binary.txt", "mimeType": "text/plain", "buffer": N.EDGE["renamed_binary.txt"]}})
            S(r, "upload API explains the rejection", "binary" in (await resp.json())["files"][0]["error"])
            h = await kbq("pinguin-nul")
            S(r, "log with NUL bytes indexed (NULs stripped)", h and h[0]["doc"] == "user:nul_padded.log" and "\x00" not in kb.read("user:nul_padded.log"))
            n0 = len(kb.list_docs())
            await pg.set_input_files("#kb-upload", [str(npp["npp_utf8.txt"])])
            await pg.wait_for_timeout(1500)
            S(r, "uploading the same file again replaces it (no duplicate)", len(kb.list_docs()) == n0)
            await pg.fill("#kb-q", "")
            await W.js("kbSearch()")
            await pg.wait_for_timeout(600)
            await W.js("document.querySelector('#kb-results').scrollTop = 1e6")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_flagged_files.png"))
        await W.step("Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload", s_edge)

        async def s_drop(r):
            (kb.user_dir / "dropped_hosts").write_bytes(b"\xff\xfe" + "10.20.30.40 alpha9-bastion  # quokka-dropped\r\n".encode("utf-16-le"))
            await pg.wait_for_timeout(1400)
            h = await kbq("quokka-dropped")
            S(r, "UTF-16 file without extension dropped into the KB folder is picked up live", h and h[0]["doc"] == "user:dropped_hosts", h[:1])
        await W.step("Drop a Notepad++ file (UTF-16, no extension) into the KB folder", s_drop)

        # ------------------------------------------------------------------ images / OCR
        async def s_upload_images(r):
            t0 = time.time()
            await pg.set_input_files("#kb-upload", [str(pth) for pth, _ in imgs.values()])
            for _ in range(120):
                if all(any(d["doc"] == "user:" + n for d in kb.list_docs()) for n in imgs if n != "corrupt.png"):
                    break
                await pg.wait_for_timeout(500)
            await pg.wait_for_timeout(1000)
            S(r, f"{len(imgs)} images / scanned docs uploaded and OCR'd in {time.time() - t0:.1f} s", True)
            docs = {d["doc"]: d for d in kb.list_docs()}
            for name, (_, needle) in imgs.items():
                d = docs.get("user:" + name, {})
                if needle:
                    hit = kb.search(needle)
                    ocr_text = kb.read("user:" + name) if d.get("sections") else ""
                    S(r, f"{name}: OCR text found by search (rank 1)", d.get("ocr") and hit and hit[0]["doc"] == "user:" + name, {"ocr_text": ocr_text[:300], "top_hit": hit[:1]})
                else:
                    S(r, f"{name}: flagged with a clear reason", d.get("error"), d)
            await pg.fill("#kb-q", "")
            await W.js("kbSearch()")
            await pg.wait_for_timeout(700)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_images_indexed.png"))
        await W.step("Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF", s_upload_images)

        async def s_image_view(r):
            h = await kbq("kangaroo whiteboard CAB approval")
            S(r, "whiteboard photo found, marked OCR", h and h[0]["doc"] == "user:whiteboard_photo.jpg" and "OCR" in h[0]["text"],
              {"hits": h[:1], "ocr_text": kb.read("user:whiteboard_photo.jpg")})
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_image_search.png"))
            txt = await open_doc("user:terminal_screenshot.png")
            S(r, "viewer shows the image and its OCR text", await W.js("!!document.querySelector('.overlay img.kbimg') && document.querySelector('.overlay img.kbimg').naturalWidth > 0") and "fileserver6" in txt)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_image_viewer.png"))
            await W.close_modal()
            h = await kbq("heron scanned pdf DELTA")
            S(r, "scanned PDF (image only) OCR'd and cited with its page", h and h[0]["doc"] == "user:scanned_handover.pdf" and "page 1" in h[0]["text"], h[:1])
            h = await kbq("flamingo tiff page two")
            S(r, "multi-page TIFF: page 2 cited", h and "page 2" in h[0]["text"], h[:1])
        await W.step("Image search results, image viewer with OCR text, scanned PDF and TIFF pages", s_image_view)

        async def s_agent_image(r):
            st.update_settings({"ai": {"provider": "openrouter", "base_url": burl, "model": "test/model-noimg:free", "mode": "ask", "stream": True}})
            st.secrets.set("ai_key:openrouter", "test-key")
            await W.js("showPanel('agent')")
            await pg.set_input_files("#agent-file", [str(imgs["terminal_screenshot.png"][0])])
            await pg.wait_for_timeout(2500)
            n0 = await W.js("document.querySelectorAll('#agent-log .answer').length")
            await pg.fill("#agent-input", "what does my screenshot say?")
            await pg.click("#agent-send")
            ok = await wait_done(before=n0)
            ans = await last_answer()
            S(r, "text-only model: screenshot answered from local OCR text", ok and "SCREENSHOT-OCR-OK" in ans and "walrusscreenshotmarker" in ans.lower().replace(" ", ""), ans)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_agent_screenshot_ocr.png"))
            st.update_settings({"ai": {"model": "test/model-vision"}})
            n0 = await W.js("document.querySelectorAll('#agent-log .answer').length")
            await kbq("kangaroo whiteboard CAB approval")
            await pg.click("#kb-ask")
            ok = await wait_done(before=n0)
            ans = await last_answer()
            S(r, "agent RAG answer quotes the whiteboard photo and cites it [OCR]", ok and "whiteboard_photo.jpg" in ans and "[OCR]" in ans and "CAB approval" in ans, ans)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_agent_rag_from_photo.png"))
        await W.step("AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo", s_agent_image)

        # ------------------------------------------------------------------ text workbench + MOP
        async def s_workbench(r):
            await W.js("textWorkbench('')")
            await pg.wait_for_selector("#tw-file", state="attached")
            res = {}
            for name, exp in ENC_EXPECT.items():
                await pg.set_input_files("#tw-file", str(npp[name]))
                await pg.wait_for_timeout(350)
                label = await pg.inner_text("#tw-enc")
                val = await pg.input_value("#tw-in")
                res[name] = label
                S(r, f"open {name}: status '{label.split(' · ', 1)[-1]}'", exp in label and "rollout restart" in val, (label, val[-80:]))
                if name == "npp_ansi_cp1252.txt":
                    S(r, "ANSI text decoded (€ — ’ “ ”)", "€1200 — owner’s “approval”" in val)
                    await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_workbench_ansi.png"))
            await pg.set_input_files("#tw-file", str(npp["renamed_binary.txt"]))
            await pg.wait_for_timeout(300)
            S(r, "binary file refused with a message", "binary" in await pg.inner_text("#tw-stat"))
            await pg.set_input_files("#tw-file", str(npp["eol_unix_lf.txt"]))
            await pg.wait_for_timeout(300)
            await pg.select_option("#tw-save", "utf8bom-crlf")
            async with pg.expect_download() as dl:
                await pg.click(".overlay .mf >> text=Save .txt")
            f = out / "saved_utf8bom_crlf.txt"
            await (await dl.value).save_as(str(f))
            raw = f.read_bytes()
            S(r, "Save as UTF-8-BOM + Windows CR LF: BOM present, only CRLF line ends", raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n"), raw[:40])
            S(r, "saved file keeps the original name", (await dl.value).suggested_filename.startswith("eol_unix_lf"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_workbench_save.png"))
            await W.close_modal()
        await W.step("Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF", s_workbench)

        async def s_mop(r):
            await W.js("newMop()")
            await pg.fill("#m-title", "Restart sec-access-mgmt — ALPHA")
            await pg.fill("#m-env", "alpha9-11-k8s1-oidc / alpha9-prod-app-1131")
            await pg.fill("#m-steps", "Restart :: kubectl --context alpha9-11-k8s1-oidc -n alpha9-prod-app-1131 rollout restart deploy/app-sec-access-mgmt")
            await W.js("document.querySelectorAll('.m-fmt').forEach(c=>c.checked=c.value==='txt')")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_mop_dialog.png"))
            await pg.click(".overlay .mf >> text=Create")
            await pg.wait_for_timeout(1200)
            docs = sorted((data / "documents").glob("*.txt"), key=lambda x: x.stat().st_mtime) if (data / "documents").exists() else []
            if not docs:
                docs = sorted(data.rglob("*.txt"), key=lambda x: x.stat().st_mtime)
            raw = docs[-1].read_bytes() if docs else b""
            S(r, "MOP .txt starts with UTF-8 BOM (Notepad++ shows UTF-8-BOM)", raw.startswith(b"\xef\xbb\xbf"), raw[:20])
            S(r, "MOP .txt uses Windows CR LF only", raw and raw.count(b"\n") == raw.count(b"\r\n"))
            body = raw.decode("utf-8-sig")
            S(r, "typographic dash/quotes folded to ASCII (copy-paste safe into a shell), command literal",
              "—" not in body and "RESTART SEC-ACCESS-MGMT - ALPHA" in body and "rollout restart deploy/app-sec-access-mgmt" in body, [ln for ln in body.splitlines() if "ALPHA" in ln][:2])
            S(r, "same bytes from the MOP generator", mop.render({"title": "x — y", "steps": []}, "txt").startswith(b"\xef\xbb\xbf"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_mop_documents.png"))
        await W.step("MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF)", s_mop)
        await b.close()
    stop()

    # ------------------------------------------------------------------ restart: OCR cache reused
    from dvsynq.kb import KnowledgeBase
    rec = {"id": f"S{W.n + 1:02d}", "title": "Restart: OCR results cached (no re-OCR), everything still searchable", "status": "FAIL", "checks": [], "shot": None}
    W.n += 1
    t0 = time.time()
    kb2 = KnowledgeBase(data)
    dt = time.time() - t0
    S(rec, f"re-index after restart {dt:.2f} s (13 images would take ~15 s to OCR again)", dt < 5, dt)
    S(rec, "image + Notepad++ needles still found", kb2.search("gorilla huge photo")[0]["doc"] == "user:huge_phone_photo.jpg" and kb2.search(corpus["hosts"][0])[0]["doc"] == "user:hosts")
    rec["status"] = "PASS" if all(c["ok"] for c in rec["checks"]) else "FAIL"
    rec["seconds"] = round(dt, 2)
    W.steps.append(rec)
    await brunner.cleanup()
    res = {"title": f"DVSynq {__version__}: Notepad++ files + images (local OCR)", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nNPP+OCR: {res['counts']}  page errors: {len(errors)}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="npp_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res['counts']['FAIL'] or res['page_errors'] else 0)   # CI fails on any failed step
