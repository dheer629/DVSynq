"""Local document RAG: formats, chunking/citations, retrieval quality, live folder sync, security, agent tools."""
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from dvsynq import mop  # noqa: E402
from dvsynq.kb import KnowledgeBase, _tok  # noqa: E402


def _docx(paras):
    b = io.BytesIO()
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paras)
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="x"><w:body>{body}</w:body></w:document>')
    return b.getvalue()


@pytest.fixture
def kb(tmp_path):
    return KnowledgeBase(tmp_path / "data")


def test_tokenizer_stems_and_splits():
    t = _tok("Restarting app-data-fileserver6 pods")
    assert "restart" in t and "fileserver6" in t and "pod" in t and "app-data-fileserver6" in t


def test_long_text_answer_found_with_line_citation(kb):
    filler = "\n".join(f"Step {i}: check dashboards for cluster alpha9 item {i}." for i in range(80))
    kb.add_file("runbook.txt", (filler + "\nTo recover fileserver6 scale statefulset app-data-fileserver6 to 0 then 2.\n" + filler).encode())
    hit = kb.search("recover fileserver6")[0]
    assert hit["doc"] == "user:runbook.txt" and "scale statefulset app-data-fileserver6" in hit["excerpt"]
    line = int(hit["cite"].rsplit(":", 1)[1])
    text = kb.read("user:runbook.txt", line, 15)
    assert "scale statefulset" in text                                   # citation points at the answer


def test_pdf_and_docx_kept_as_original_and_indexed(kb):
    pdf = mop.render({"title": "CHARLIE GenericDB failover", "steps": [{"title": "Promote", "commands": ["patronictl failover --candidate genericdb-1"]}]}, "pdf")
    r = kb.add_file("CHARLIE failover.pdf", pdf)
    assert r["chunks"] >= 1 and not r["error"]
    assert (kb.user_dir / "CHARLIE failover.pdf").read_bytes()[:5] == b"%PDF-"     # original kept
    hit = kb.search("patronictl failover genericdb")[0]
    assert hit["doc"] == "user:CHARLIE failover.pdf" and "page 1" in hit["cite"]
    kb.add_file("rollback.docx", _docx(["Rollback", "helm rollback app-bss-em 41"]))
    assert kb.search("helm rollback bss-em")[0]["doc"] == "user:rollback.docx"
    assert "helm rollback app-bss-em 41" in kb.read("user:rollback.docx")
    assert list(kb.cache_dir.glob("*.txt"))                               # extraction cached


def test_live_folder_sync_add_change_delete(kb):
    (kb.user_dir / "dropped.md").write_text("# Dropped\n\nDELTA is the GR site.", encoding="utf-8")
    time.sleep(1.05)
    assert kb.search("DELTA GR site")[0]["doc"] == "user:dropped.md"
    time.sleep(1.05)
    (kb.user_dir / "dropped.md").write_text("# Dropped\n\nBRAVO is a production site with quokka flows.", encoding="utf-8")
    time.sleep(1.05)
    assert kb.search("quokka")[0]["doc"] == "user:dropped.md"
    kb.delete("user:dropped.md")
    assert not kb.search("quokka")


def test_unsupported_scanned_and_security(kb, tmp_path):
    with pytest.raises(ValueError):
        kb.add_file("tool.exe", b"MZ")
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (200, 100), "white").save(b, "PDF")
    r = kb.add_file("scan.pdf", b.getvalue())
    assert r["chunks"] == 0 and "scanned" in r["error"]
    assert any(d.get("error") for d in kb.list_docs())
    (kb.user_dir.parent / "kb2").mkdir()
    (kb.user_dir.parent / "kb2" / "secret.md").write_text("secret")
    for bad in ("user:../kb2/secret.md", "user:/etc/passwd", "user:.cache/x.txt", "other:x", "user:"):
        with pytest.raises((ValueError, FileNotFoundError)):
            kb.read(bad)
    r = kb.add_file("../../evil.md", b"# x")
    assert r["doc"] == "user:evil.md" and (kb.user_dir / "evil.md").exists()
    with pytest.raises(ValueError):
        kb.delete("builtin:01_user_guide.md")


def test_user_docs_rank_and_learned_boost(kb):
    kb.add("Port matrix", "| service | port |\n|---|---|\n| keycloak admin | 8443 |")
    kb.add("Keycloak admin port fix", "Use port 8443 for the keycloak admin console.", learned=True)
    hits = kb.search("keycloak admin port")
    assert hits[0]["source"] in ("learned", "user") and {h["source"] for h in hits[:2]} == {"learned", "user"}
    assert kb.search("keycloak", source="learned")[0]["source"] == "learned"


def test_agent_kb_tools_cite_and_read_range(tmp_path):
    from test_all import make_core, run, start_mock
    from dvsynq.config import Store
    store = Store(tmp_path / "d")

    async def go():
        core, _ = await make_core(store)
        core.kb.add_file("ops.txt", ("\n".join(f"filler {i}" for i in range(50)) + "\nrestart sec-access-mgmt with kubectl rollout restart\n").encode())
        script = [{"tool_calls": [{"name": "kb_search", "arguments": {"query": "restart sec-access-mgmt"}},
                                  {"name": "kb_search", "arguments": {"query": "zzqqxx nonexistent"}},
                                  {"name": "kb_read", "arguments": {"doc": "user:ops.txt", "start_line": 49, "lines": 5}}]},
                  {"content": "done"}]
        mock, runner, url = await start_mock(script)
        store.update_settings({"ai": {"provider": "openrouter", "base_url": url, "model": "m", "mode": "ask", "stream": False}})
        core.agent.ask("how do I restart sec access mgmt?", {}, [])
        import asyncio
        await asyncio.wait_for(core.agent.task, 30)
        res = [json.loads(m["content"]) for m in mock.requests[1]["messages"] if m["role"] == "tool"]
        assert res[0]["hits"][0]["cite"].startswith("user:ops.txt:") and "rollout restart" in res[0]["hits"][0]["excerpt"]
        assert res[1]["hits"] == [] and "no match" in res[1]["note"]
        assert "rollout restart" in res[2]["content"] and res[2]["lines_returned"] == 3
        sys_prompt = mock.requests[0]["messages"][0]["content"]
        assert "[doc:line]" in sys_prompt
        await core.shutdown()
        await runner.cleanup()
    run(go())


def test_every_mop_is_filed_in_the_rag_folder(tmp_path):
    from dvsynq.config import Store
    from dvsynq.server import App
    core = App(Store(tmp_path))
    core.kb = KnowledgeBase(tmp_path)          # normally loaded when the server starts
    mop = {"title": "Restart fileserver6 pods", "environment": "ALPHA PROD", "purpose": "clear a stuck mediation flow",
           "steps": [{"title": "Restart", "commands": ["kubectl --context alpha9-11-k8s2-oidc -n prod-demo rollout restart deploy/fileserver6"]}]}
    r = core.create_mop(mop, ["txt"])
    art = tmp_path / "kb" / "MOP" / "Restart fileserver6 pods.md"
    assert r["files"] and r["memory"]["path"] == str(art) and r["memory"]["chunks"] >= 1 and not r["memory"]["replaced"]
    hit = core.kb.search("restart fileserver6 rollout")[0]
    assert hit["doc"] == "user:MOP/Restart fileserver6 pods.md" and "rollout restart deploy/fileserver6" in core.kb.read(hit["doc"])
    # the same MOP again replaces its article; another site keeps its own
    mop["steps"][0]["commands"] = ["kubectl -n prod-demo delete pod fileserver6-0"]
    assert core.create_mop(mop, ["txt"])["memory"]["replaced"]
    assert "rollout restart" not in art.read_text(encoding="utf-8") and "delete pod fileserver6-0" in art.read_text(encoding="utf-8")
    other = core.create_mop(dict(mop, environment="BRAVO PROD"), ["txt"])["memory"]
    assert other["path"].endswith("Restart fileserver6 pods 2.md") and "ALPHA PROD" in art.read_text(encoding="utf-8")
    # an article the user edited is never overwritten
    art.write_text(art.read_text(encoding="utf-8").replace("ALPHA PROD", "ALPHA PROD (checked by me)", 1), encoding="utf-8")
    assert core.create_mop(mop, ["txt"])["memory"]["path"].endswith(" 3.md") and "checked by me" in art.read_text(encoding="utf-8")
    # off per MOP, off in settings
    n = len(list(art.parent.glob("*.md")))
    assert core.create_mop(dict(mop, title="Private"), ["txt"], memory=False)["memory"] is None
    core.store.update_settings({"mop_to_memory": False})
    assert core.create_mop(dict(mop, title="Private 2"), ["txt"])["memory"] is None and len(list(art.parent.glob("*.md"))) == n
