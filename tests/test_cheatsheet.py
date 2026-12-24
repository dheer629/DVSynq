"""User cheat sheets: four formats, and filed in the RAG folder kb/Cheatsheets like MOPs are in kb/MOP."""
import asyncio

import pytest

from dvsynq.config import Store

CS = {"title": "BRAVO Kubernetes quick reference", "environment": "BRAVO PROD", "audience": "On-call",
      "sections": [{"title": "Pods", "items": [{"command": "kubectl --context bravo9-11-k8s2-oidc -n bravo9-prod-app get pods -o wide",
                                                  "description": "List pods with nodes"}]},
                   {"title": "Logs", "items": ["kubectl --context bravo9-11-k8s2-oidc -n bravo9-prod-app logs deploy/fileserver6 --tail=200 :: Last 200 lines"]}],
      "tips": ["Add --previous for a crashed container"]}


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def test_cheatsheet_formats(tmp_path):
    from dvsynq import cheatsheet
    files = cheatsheet.save(CS, tmp_path, cheatsheet.FORMATS)
    assert [f.rsplit(".", 1)[1] for f in files] == ["md", "txt", "html", "pdf"]
    md = (tmp_path / files[0]).read_text(encoding="utf-8")
    assert "## Logs" in md and "deploy/fileserver6 --tail=200" in md and "**Last 200 lines**" in md
    txt = (tmp_path / files[1]).read_bytes()
    assert txt.startswith(b"\xef\xbb\xbf") and b"\r\n  $ kubectl --context bravo9-11-k8s2-oidc -n bravo9-prod-app get pods -o wide\r\n" in txt
    assert "<section><h2>Pods</h2>" in (tmp_path / files[2]).read_text(encoding="utf-8")
    pdf = (tmp_path / files[3]).read_bytes()
    assert pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF")
    try:
        import pypdf
        assert "get pods -o wide" in pypdf.PdfReader(str(tmp_path / files[3])).pages[0].extract_text()
    except ImportError:
        pass


def test_mop_pdf_unchanged_by_shared_writer(tmp_path):
    from dvsynq import mop
    pdf = mop.render({"title": "T", "steps": [{"title": "A", "commands": ["uptime"]}]}, "pdf")
    assert pdf.startswith(b"%PDF-1.4") and b"/Title (T)" in pdf


def test_cheatsheet_http_agent_and_memory(store):
    from aiohttp.test_utils import TestClient, TestServer

    from dvsynq.server import App, build_app

    async def go():
        core = App(store)
        async with TestClient(TestServer(build_app(core))) as cl:
            await cl.get(f"/?t={core.token}")
            r = await (await cl.post("/api/cheatsheet", json={"cheatsheet": CS, "formats": ["md", "pdf", "bogus"]})).json()
            assert len(r["files"]) == 2 and r["memory"]["doc"] == "user:Cheatsheets/BRAVO Kubernetes quick reference.md"
            assert core.kb.search("bravo kubernetes quick reference pods")[0]["doc"] == r["memory"]["doc"]
            again = await (await cl.post("/api/cheatsheet", json={"cheatsheet": CS})).json()
            assert again["memory"]["replaced"] and again["memory"]["doc"] == r["memory"]["doc"]     # remade: replaced, not duplicated
            t = await core.agent.tools["create_cheatsheet"].fn(cheatsheet=dict(CS, title="Agent made cheat sheet"))
            assert t["memory"]["doc"].startswith("user:Cheatsheets/Agent made") and t["files"][0].endswith(".md")
            store.update_settings({"cheatsheet_to_memory": False})
            off = await (await cl.post("/api/cheatsheet", json={"cheatsheet": dict(CS, title="No KB")})).json()
            assert off["memory"] is None
            on = await (await cl.post("/api/cheatsheet", json={"cheatsheet": dict(CS, title="Forced"), "memory": True})).json()
            assert on["memory"]
    asyncio.run(go())
