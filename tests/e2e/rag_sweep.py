"""Local document RAG validation through the real UI (Playwright) and the AI agent.

Real runbooks in every supported format (compressed multi-page PDF from reportlab, DOCX, XLSX, PPTX, Markdown, a
long log) plus a scanned image-only PDF are uploaded in the Knowledge base panel. A golden question set measures
retrieval (answer text must be in a top-3 excerpt). Citations open the document at the cited line, live folder sync,
delete, path-traversal protection, agent RAG answers that quote + cite the retrieved passage (OpenAI and Anthropic
protocols), the no-match case, persistence across restart and a 300-document scale test.

    python tests/e2e/rag_sweep.py --out rag_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
os.environ.setdefault("DVSYNQ_UI", "minimal")   # the view of a new installation
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hold import held  # noqa: E402
import rag_fixtures as F  # noqa: E402
from ai_helpers_sweep import start_brain  # noqa: E402
from ui_sweep import Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402


async def run(out: Path):
    from playwright.async_api import async_playwright
    fx = F.make(out / "fixtures")
    brain, brunner, burl = await start_brain()
    data = Path(tempfile.mkdtemp(prefix="dt_rag_"))
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(data))
    W.core, W.base = core, link.split("/?")[0]
    st = core.store
    S = W.chk

    def set_ai(provider, model="test/model", **kw):
        st.update_settings({"ai": {"provider": provider, "base_url": burl, "model": model, "mode": "ask", "stream": kw.get("stream", True)}})
        st.secrets.set("ai_key:" + provider, "test-key")

    async def wait_done(timeout=40):
        end = time.time() + timeout
        await pg.wait_for_timeout(300)
        while time.time() < end:
            if not core.agent.task or core.agent.task.done():
                await pg.wait_for_timeout(400)
                return True
            await asyncio.sleep(0.2)
        return False

    async def last_answer():
        return await W.js("(()=>{const a=[...document.querySelectorAll('#agent-log .msg.ai.answer, #agent-log .answer')];return a.length?a[a.length-1].innerText:''})()")

    async def kbq(q):
        await W.js("showPanel('kb', {silent:true})")
        await pg.fill("#kb-q", q)
        await pg.wait_for_timeout(700)
        return await W.js("[...document.querySelectorAll('#kb-results .kbhit')].map(h=>({doc:h.dataset.doc,line:+h.dataset.line,text:h.innerText}))")

    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    errors: list[str] = []
    metrics: dict = {}
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}, accept_downloads=True))
        pg = await ctx.new_page()
        W.pg = pg
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))

        async def s_open(r):
            await pg.goto(link)
            await pg.wait_for_timeout(900)
            await W.js("showPanel('kb')")
            await pg.wait_for_timeout(600)
            stats = await pg.inner_text("#kb-stats")
            S(r, "KB panel open with built-in guide indexed", "docs" in stats and "passages" in stats, stats)
            S(r, "upload takes multiple files of any type (PDF/Office/images/any Notepad++ text file); the server decides",
              await W.js(r"(()=>{const i=document.getElementById('kb-upload');return i.multiple && !i.accept && /PDF.*DOCX.*images.*Notepad\+\+/.test(i.parentElement.title)})()"))
        await W.step("Knowledge base panel", s_open)

        async def s_upload(r):
            await pg.set_input_files("#kb-upload", [str(x) for x in fx.values()])
            for _ in range(240):                       # until every file is processed (scanned PDF is OCR'd first)
                have = {d["doc"] for d in core.kb.list_docs()}
                if all("user:" + n in have for n in fx):
                    break
                await pg.wait_for_timeout(250)
            await pg.wait_for_timeout(500)
            docs = {d["doc"]: d for d in core.kb.list_docs()}
            for name in fx:
                d = docs.get("user:" + name, {})
                if name.startswith("scanned"):
                    from dvsynq import ocr
                    if ocr.available():
                        S(r, f"{name}: image-only PDF read by local OCR and indexed", d.get("ocr") and d.get("sections", 0) >= 1 and core.kb.search("scanned page text only pixels"), d)
                    else:
                        S(r, f"{name}: flagged - no extractable text (OCR not installed)", "scanned" in d.get("error", ""), d)
                else:
                    S(r, f"{name}: indexed ({d.get('sections', 0)} passages), original kept", d.get("sections", 0) >= 1 and (core.kb.user_dir / name).exists(), d)
            await pg.fill("#kb-q", "")
            await W.js("kbSearch()")
            await pg.wait_for_timeout(600)
            lst = await pg.inner_text("#kb-results")
            S(r, "document list shows types, passage counts and the OCR badge for the scanned PDF", "📕" in lst and "OCR" in lst and "passages" in lst)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_kb_documents.png"))
        await W.step("Upload real runbooks in 6 formats + a scanned PDF", s_upload)

        async def s_golden(r):
            h1 = h3 = 0
            rows = []
            lat = []
            for i, (q, doc, ans) in enumerate(F.GOLDEN):
                t0 = time.time()
                hits = core.kb.search(q, 6)
                lat.append((time.time() - t0) * 1000)
                ui = await kbq(q)
                pos = next((j for j, h in enumerate(hits) if h["doc"] == "user:" + doc and ans.lower() in h["excerpt"].lower()), None)
                ui_pos = next((j for j, h in enumerate(ui) if h["doc"] == "user:" + doc), None)
                h1 += pos == 0
                h3 += pos is not None and pos < 3
                rows.append({"q": q, "rank": pos, "ui_rank": ui_pos, "cite": hits[pos]["cite"] if pos is not None else None})
                S(r, f"'{q}' -> {doc} (rank {pos}, answer text in excerpt)", pos is not None and pos < 3 and ui_pos is not None and ui_pos < 3, rows[-1])
                if i in (0, 2):
                    await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{'ab'[i // 2]}_search_{doc.split('.')[0]}.png"))
            metrics.update(hit_at_1=h1, hit_at_3=h3, questions=len(F.GOLDEN), search_ms_median=round(statistics.median(lat), 2))
            S(r, f"hit@3 = {h3}/{len(F.GOLDEN)} (required 100%)", h3 == len(F.GOLDEN))
            S(r, f"hit@1 = {h1}/{len(F.GOLDEN)} (required >= 80%)", h1 >= 0.8 * len(F.GOLDEN))
            S(r, "matched words highlighted in excerpts", await W.js("document.querySelectorAll('#kb-results mark').length") > 0)
        await W.step("Golden question set: retrieval quality (hit@1 / hit@3)", s_golden)

        async def s_cite(r):
            await kbq("scale statefulset shop-files")
            await pg.click("#kb-results .kbhit >> nth=0")
            await pg.wait_for_selector(".overlay pre.kbdoc")
            await pg.wait_for_timeout(400)
            hl = await W.js("[...document.querySelectorAll('.overlay pre.kbdoc span.hl')].map(s=>s.innerText).join('\\n')")
            S(r, "citation opens the PDF text at the cited line (highlighted)", "shop-files" in hl, hl[:300])
            S(r, "page marker visible for PDF citations", "page 2" in await pg.inner_text(".overlay .kbdoc"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_citation_viewer.png"))
            resp = await pg.request.get(W.base + "/api/kb/doc?doc=" + "user:ALPHA_k8s1_operations_runbook.pdf" + "&raw=1")
            body = await resp.body()
            S(r, "'Open original .pdf' serves the uploaded PDF unchanged", resp.status == 200 and body == fx["ALPHA_k8s1_operations_runbook.pdf"].read_bytes())
            await W.close_modal()
        await W.step("Citations: open the document at the cited line + original file", s_cite)

        async def s_corners(r):
            import docx
            import openpyxl
            d = docx.Document()
            d.add_heading("Gateway failover", 1)
            d.add_heading("Rollback plan", 2)
            t = d.add_table(2, 3)
            for i, row in enumerate((("Host", "User", "Password"), ("web-gw-1", "admin", "Zx-Secr3t"))):
                for j, x in enumerate(row):
                    t.cell(i, j).text = x
            w = openpyxl.Workbook()
            w.active.title = "Prod hosts"
            for row in (["Host", "Port", "Owner"], *[[f"web-{i}", 8000 + i, f"team {i % 5}"] for i in range(400)]):
                w.active.append(row)
            up = Path(tempfile.mkdtemp())
            d.save(up / "failover.docx")
            w.save(up / "hosts.xlsx")
            key = "-----BEGIN RSA PRIVATE KEY-----\n" + "\n".join("MIIE" + "aB3x" * 15 for _ in range(40)) + "\n-----END RSA PRIVATE KEY-----"
            (up / "keys.md").write_text("# Gurk access\n\n" + key + "\n\nafter the gurk key\n", encoding="utf-8")
            (up / "long.md").write_text("# Long page\n\n" + "\n\n".join(f"Paragraph {i} about something" for i in range(200)) + "\n\n- drain the quokka node first\n\n" + "\n\n".join(f"End {i}" for i in range(80)), encoding="utf-8")
            (up / "hindi.md").write_text("# सर्वर\n\nसर्वर को पुनः आरंभ करें\n", encoding="utf-8")
            (up / "damaged.pdf").write_bytes(b"%PDF-1.4 broken")
            (up / "evil.html").write_text("<h1>Portal</h1><p>quux page</p><script>window.top.__evil = 1</script>", encoding="utf-8")
            await pg.set_input_files("#kb-upload", [str(x) for x in sorted(up.iterdir())])
            await pg.wait_for_timeout(2500)
            hits = await kbq("rollback web-gw-1") and core.kb.search("rollback web-gw-1")
            S(r, "Word: the section and the whole row of the table are found", hits and hits[0]["heading"] == "Rollback plan" and "| web-gw-1 | admin | Zx-Secr3t |" in hits[0]["excerpt"], hits[:1])
            hits = await kbq("web-399 port") and core.kb.search("web-399 port")
            S(r, "Excel: a row far down, with the name of the sheet and its columns", hits and "Prod hosts" in hits[0]["heading"] and hits[0]["columns"].startswith("Host\tPort"), hits[:1])
            hits = await kbq("पुनः आरंभ")
            S(r, "a question in Hindi finds the page in Hindi", hits and hits[0]["doc"] == "user:hindi.md", hits[:1])
            hits = await kbq("draining quokka nodes")
            S(r, "draining nodes finds drain ... node", hits and hits[0]["doc"] == "user:long.md", hits[:1])
            await pg.click("#kb-results .kbhit >> nth=0")
            await pg.wait_for_selector(".overlay .kb-here")
            await pg.wait_for_timeout(300)
            S(r, "a Markdown page opens at the cited line, marked", "quokka" in await pg.inner_text(".overlay .kb-here") and await W.js("(e => { const r = e.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight; })(document.querySelector('.overlay .kb-here'))"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_markdown_place.png"))
            await W.close_modal()
            tool = core.agent.tools["kb_search"].fn
            sent = core.masker().mask(json.dumps([await tool("gurk key access"), await tool("web-gw-1 password"), await core.agent.tools["kb_read"].fn("user:keys.md", 10, 8)], ensure_ascii=False))
            S(r, "Brain gets neither the private key nor the password in the table", "aB3xaB3x" not in sent and "Zx-Secr3t" not in sent and "REDACTED" in sent, sent[:400])
            await kbq("")
            S(r, "a damaged file says so in the list", "damaged" in await pg.inner_text("#kb-results"))
            resp = await pg.request.get(W.base + "/api/kb/doc?doc=user:evil.html&raw=1")
            S(r, "a web page among the documents is never run", resp.headers["content-disposition"].startswith("attachment") and resp.headers.get("x-content-type-options") == "nosniff")
            resp = await pg.request.get(W.base + "/api/kb/doc?raw=1&doc=" + quote("user:hindi.md"))
            S(r, "the original of a page in Hindi can be downloaded", resp.status == 200 and "सर्वर" in (await resp.body()).decode("utf-8"), resp.status)
            for _ in range(2):
                await pg.click("#kb-add")
                await pg.fill("#kb-t", "Restart notes")
                await pg.fill("#kb-c", f"text number {_}")
                await pg.click(".modal .btn.primary")
                await pg.wait_for_timeout(600)
            S(r, "two articles with one title are both kept", (core.kb.user_dir / "restart-notes.md").exists() and (core.kb.user_dir / "restart-notes-2.md").exists())
        await W.step("Documents: corner cases", s_corners)

        async def s_live(r):
            f = core.kb.user_dir / "change_window_rules.md"
            f.write_text("# Change window rules\n\nProduction changes on BRAVO need a CAB ticket and a 30 minute zebra-freeze check.\n", encoding="utf-8")
            await pg.wait_for_timeout(1300)
            hits = await kbq("zebra-freeze CAB ticket")
            S(r, "file dropped into the KB folder is searchable without restart", hits and hits[0]["doc"] == "user:change_window_rules.md", hits[:1])
            await pg.wait_for_timeout(1100)
            f.write_text("# Change window rules\n\nProduction changes on BRAVO need a CAB ticket and a 45 minute walrus-freeze check.\n", encoding="utf-8")
            await pg.wait_for_timeout(1300)
            hits = await kbq("walrus-freeze")
            S(r, "edited file re-indexed automatically", hits and hits[0]["doc"] == "user:change_window_rules.md")
            await pg.click("#kb-results .kbhit >> nth=0")
            await pg.click(".overlay .mf >> text=Delete")
            await pg.wait_for_timeout(800)
            S(r, "Delete in the UI removes it from disk and the index", not f.exists() and not core.kb.search("walrus-freeze"))
        await W.step("Live folder sync: drop, edit, delete", s_live)

        async def s_security(r):
            codes = {}
            for bad in ("user:../secrets.json", "user:..%2F..%2Fsecrets.json", "user:/etc/passwd", "user:.cache/x.txt", "builtin:../kb.py"):
                resp = await pg.request.get(W.base + "/api/kb/doc?doc=" + bad)
                codes[bad] = resp.status
            S(r, "path traversal / absolute paths / cache refused (404)", all(c == 404 for c in codes.values()), codes)
            resp = await pg.request.post(W.base + "/api/kb", multipart={"file": {"name": "../../evil.md", "mimeType": "text/markdown", "buffer": b"# evil"}})
            j = await resp.json()
            S(r, "upload file name sanitised into the KB folder", j["files"][0]["doc"] == "user:evil.md" and (core.kb.user_dir / "evil.md").exists(), j)
            resp = await pg.request.post(W.base + "/api/kb", multipart={"file": {"name": "tool.exe", "mimeType": "application/octet-stream", "buffer": b"MZ"}})
            S(r, "unsupported type rejected with a clear message", "unsupported" in (await resp.json())["files"][0]["error"])
        await W.step("Security: traversal, file-name sanitising, unsupported types", s_security, shot=False)

        # ------------------------------------------------------------------ agent RAG
        async def ask_kb_button(q):
            await kbq(q)
            await pg.click("#kb-ask")
            return await wait_done()

        async def s_agent_openai(r):
            set_ai("openrouter", stream=True)
            ok = await ask_kb_button("patronictl failover candidate shopdb")
            ans = await last_answer()
            S(r, "Ask the agent: run finished", ok)
            S(r, "answer quotes the literal command from the DOCX MOP", "patronictl -c /etc/patroni.yml failover --candidate shopdb-1" in ans, ans)
            S(r, "answer cites the source passage [doc:line]", "user:CHARLIE_ShopDB_failover_MOP.docx:" in ans, ans)
            calls = [t.get("function", {}).get("name") for q in brain.requests[-3:] for m in q["body"]["messages"] if m["role"] == "assistant" for t in (m.get("tool_calls") or [])]
            S(r, "the source in the answer can be clicked", await pg.locator("#agent-log a.cite").count() > 0, await pg.inner_html("#agent-log"))
            await pg.locator("#agent-log a.cite").last.click()
            await pg.wait_for_selector(".overlay .kbdoc")
            await pg.wait_for_timeout(300)
            S(r, "... and opens the document at that line", "patronictl" in await W.js("[...document.querySelectorAll('.overlay .kbdoc .hl')].map(x => x.innerText).join(' ')"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_source_opened.png"))
            await W.close_modal()
            S(r, "agent used kb_search then kb_read (line range)", "kb_search" in calls and "kb_read" in calls, calls)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_agent_rag_answer.png"))
        await W.step("Agent RAG answer with citation (OpenRouter / OpenAI protocol)", s_agent_openai)

        async def s_agent_pdf_anthropic(r):
            set_ai("anthropic", model="claude-test", stream=False)
            ok = await ask_kb_button("delete secret shop-ingress certificate renew")
            ans = await last_answer()
            S(r, "Anthropic protocol run finished", ok)
            S(r, "answer quotes the PDF command and cites the page", "delete secret shop-ingress" in ans and "(page 3)" in ans, ans)
        await W.step("Agent RAG from the compressed PDF (Anthropic protocol)", s_agent_pdf_anthropic)

        async def s_agent_nomatch(r):
            set_ai("openrouter", stream=True)
            ok = await ask_kb_button("qwzx flux capacitor calibration")
            ans = await last_answer()
            S(r, "no matching passage -> agent says it is not in the KB (no invented runbook)", ok and "KB-EMPTY" in ans and "not in your local knowledge base" in ans, ans)
        await W.step("Agent RAG: question not covered by the KB", s_agent_nomatch)

        async def s_learned(r):
            doc = core.kb.add("ALPHA shop-files lock fix", "Symptom: shop-files CrashLoopBackOff\nFix: remove /var/lib/fs6/lock then scale to 2", learned=True)
            await pg.wait_for_timeout(300)
            hits = await kbq("shop-files lock")
            S(r, "agent-learned fix is searchable and ranked first (learned boost)", hits and hits[0]["doc"] == doc, hits[:2])
        await W.step("Learned fixes join the RAG index", s_learned)

        async def s_cheatsheet_kb(r):
            await W.js("showPanel('docs')")
            await pg.wait_for_timeout(300)
            await pg.click("#docs-new-cs")
            await pg.wait_for_timeout(300)
            S(r, "New cheat sheet dialog: 'also save to the local RAG folder' is ticked by default", await pg.is_checked("#cs-mem"))
            await pg.fill("#cs-title", "BRAVO Kubernetes quick reference")
            await pg.fill("#cs-env", "BRAVO PROD - oslo-cluster2")
            await pg.fill("#cs-aud", "On-call engineers")
            await pg.fill("#cs-items", "## Pods\nkubectl --context oslo-cluster2 -n oslo-shop get pods -o wide :: List pods with their nodes\n"
                          "## Logs\nkubectl --context oslo-cluster2 -n oslo-shop logs deploy/shop-files --tail=200 :: Last 200 log lines")
            await pg.fill("#cs-tips", "Add --previous to read a crashed container's last run")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_cheatsheet_dialog.png"))
            await pg.click(".modal .btn.primary")
            await pg.wait_for_timeout(1200)
            made = [d["name"] for d in core.documents() if "BRAVO_Kubernetes_quick_reference" in d["name"] and not d["name"].endswith(".json")]
            S(r, "cheat sheet saved in Documents (md, html, pdf)", sorted(x.rsplit(".", 1)[1] for x in made) == ["html", "md", "pdf"], made)
            md = core.kb.user_dir / "Cheatsheets" / "BRAVO Kubernetes quick reference.md"
            S(r, "Markdown copy filed in the RAG folder kb\\Cheatsheets", md.exists() and "## Logs" in md.read_text(encoding="utf-8"))
            html = next(x for x in made if x.endswith(".html"))
            await pg.goto(W.base + f"/api/documents/{html}?inline=1&t={core.token}")
            await pg.wait_for_timeout(500)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_cheatsheet_html.png"))
            S(r, "HTML cheat sheet shows sections and commands", "Last 200 log lines" in await pg.inner_text("body"))
            await pg.goto(link)
            await pg.wait_for_timeout(900)
            hits = await kbq("bravo quick reference logs shop-files")
            S(r, "Memory search finds the cheat sheet first", hits and hits[0]["doc"].startswith("user:Cheatsheets/"), hits[:2])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}c_cheatsheet_in_memory.png"))
            t = await core.agent.tools["create_cheatsheet"].fn(cheatsheet={"title": "DELTA SFTP quick reference", "sections": [{"title": "Sessions", "items": [
                {"command": "ss -tnp state established '( sport = :22 )'", "description": "Open SFTP sessions"}]}]})
            S(r, "Brain's create_cheatsheet files it in the RAG folder and returns its Memory id", (t.get("memory") or {}).get("doc", "").startswith("user:Cheatsheets/"), t)
            S(r, "the Brain-made cheat sheet is searchable right away", core.kb.search("delta sftp quick reference sessions")[0]["doc"] == t["memory"]["doc"])
        await W.step("User cheat sheets are filed in the RAG folder automatically", s_cheatsheet_kb)
        await b.close()
    stop()

    # ------------------------------------------------------------------ persistence + scale (no UI)
    from dvsynq.kb import KnowledgeBase
    t0 = time.time()
    kb2 = KnowledgeBase(data)
    cold = time.time() - t0
    rec = {"id": f"S{W.n + 1:02d}", "title": "Persistence across restart (extraction cache reused)", "status": "FAIL", "checks": [], "shot": None}
    W.n += 1
    S(rec, "all uploaded documents still indexed after restart", all(any(d["doc"] == "user:" + n for d in kb2.list_docs()) for n in fx), [d["doc"] for d in kb2.list_docs()])
    S(rec, f"restart re-index {cold * 1000:.0f} ms using cached PDF/Office text", cold < 3 and list(kb2.cache_dir.glob("*.txt")))
    S(rec, "same answer after restart", kb2.search(F.GOLDEN[1][0])[0]["doc"] == "user:" + F.GOLDEN[1][1])
    rec["status"] = "PASS" if all(c["ok"] for c in rec["checks"]) else "FAIL"
    rec["seconds"] = round(cold, 2)
    W.steps.append(rec)

    big = kb2.user_dir / "bulk"
    big.mkdir()
    for i in range(300):
        body = "\n".join(f"Procedure {i}.{j}: on host prod-node-{i % 40} check service svc-{(i * 7 + j) % 90} and restart if unhealthy." for j in range(140))
        (big / f"runbook_{i:03d}.md").write_text(f"# Runbook {i}\n\n## Scope\n\n{body}\n\n## Special\n\nUnique marker kraken{i} applies only here.\n", encoding="utf-8")
    t0 = time.time()
    n = kb2.reindex()
    idx = time.time() - t0
    lat = []
    ok = 0
    for i in range(0, 300, 15):
        t1 = time.time()
        h = kb2.search(f"kraken{i} special marker")
        lat.append((time.time() - t1) * 1000)
        ok += bool(h) and h[0]["doc"] == f"user:bulk/runbook_{i:03d}.md"
    size_mb = sum(f.stat().st_size for f in big.glob("*.md")) / 1048576
    metrics.update(scale_docs=300, scale_mb=round(size_mb, 1), scale_chunks=n, scale_index_s=round(idx, 2), scale_search_ms_median=round(statistics.median(lat), 1))
    rec = {"id": f"S{W.n + 1:02d}", "title": f"Scale: 300 runbooks ({size_mb:.1f} MB, {n} passages)", "status": "FAIL", "checks": [], "shot": None}
    W.n += 1
    S(rec, f"full index built in {idx:.1f} s", idx < 60)
    S(rec, f"median search {statistics.median(lat):.0f} ms", statistics.median(lat) < 400)
    S(rec, f"needle-in-haystack: {ok}/20 unique markers found at rank 1", ok == 20)
    rec["status"] = "PASS" if all(c["ok"] for c in rec["checks"]) else "FAIL"
    rec["seconds"] = round(idx, 2)
    W.steps.append(rec)

    await brunner.cleanup()
    res = {"title": f"DVSynq {__version__}: local document RAG validation", "steps": W.steps, "page_errors": errors, "metrics": metrics,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nRAG: {res['counts']}  page errors: {len(errors)}  metrics: {metrics}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="rag_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res['counts']['FAIL'] or res['page_errors'] else 0)   # CI fails on any failed step
