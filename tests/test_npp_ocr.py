"""Notepad++ files (encodings, EOLs, extensions, corner cases) and local OCR (images, scanned PDFs)."""
import io
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent / "e2e"))

import npp_fixtures as N  # noqa: E402
from dvsynq import attachments as A  # noqa: E402
from dvsynq import mop, ocr  # noqa: E402
from dvsynq.kb import KnowledgeBase  # noqa: E402

needs_ocr = pytest.mark.skipif(not ocr.available(), reason="local OCR (rapidocr-onnxruntime) not installed")


@pytest.fixture
def kb(tmp_path):
    return KnowledgeBase(tmp_path / "data")


@pytest.mark.parametrize("name,data,needle,frag", N.add_needles(N.corpus()), ids=[c[0] for c in N.corpus()])
def test_every_notepadpp_file_decodes_and_is_found(kb, name, data, needle, frag):
    text = A._decode(data)
    assert frag in text and "�" not in text and not A.looks_binary(data)
    r = kb.add_file(name, data)
    assert r["chunks"] >= 1 and not r["error"]
    q = "zeppelin-needle" if name.endswith(".json") else needle
    hit = kb.search(q)[0]
    assert hit["doc"] == r["doc"]
    if name.endswith(".json"):
        assert hit["cite"].endswith(":1")        # giant single line -> cited as its real line


def test_ansi_is_windows_1252_not_latin1():
    assert A._decode("€ — ’ “ ”".encode("cp1252")) == "€ — ’ “ ”"


def test_edge_files(kb):
    assert kb.add_file("empty.txt", b"")["error"] == "empty file"
    assert kb.add_file("ws.txt", b"  \r\n\t")["error"] == "empty file"
    with pytest.raises(ValueError, match="binary"):
        kb.add_file("renamed.txt", N.EDGE["renamed_binary.txt"])
    with pytest.raises(ValueError, match="unsupported"):
        kb.add_file("setup.exe", b"MZ\x90\x00")
    with pytest.raises(ValueError, match="unsupported"):
        kb.add_file("blob", bytes(range(256)) * 10)          # no extension + binary
    r = kb.add_file("nul.log", N.EDGE["nul_padded.log"])
    assert "\x00" not in kb.read(r["doc"]) and kb.search("pinguin-nul")
    assert kb.add_file("a.txt", b"one quokka")["replaced"] is False
    assert kb.add_file("a.txt", b"two quokka")["replaced"] is True
    assert len([d for d in kb.list_docs() if d["doc"] == "user:a.txt"]) == 1


def test_files_dropped_without_extension_are_indexed(kb):
    (kb.user_dir / "hosts").write_bytes(b"\xff\xfe" + "10.1.1.1 wombat-host\r\n".encode("utf-16-le"))
    (kb.user_dir / "tool.exe").write_bytes(b"MZ" + bytes(500))
    time.sleep(1.05)
    assert kb.search("wombat-host")[0]["doc"] == "user:hosts"
    assert not any(d["doc"] == "user:tool.exe" for d in kb.list_docs())


def test_mop_txt_is_notepadpp_friendly():
    raw = mop.render({"title": "Restart — “quoted”", "steps": [{"title": "s", "commands": ["kubectl get pods"]}]}, "txt")
    assert raw.startswith(b"\xef\xbb\xbf") and raw.count(b"\n") == raw.count(b"\r\n")
    body = raw.decode("utf-8-sig")
    assert "—" not in body and "“" not in body and "kubectl get pods" in body


def _png(text, size=(900, 120)):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", size, "white")
    ImageDraw.Draw(im).text((20, 30), text, fill="black", font=ImageFont.load_default(44))
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


@needs_ocr
def test_image_ocr_into_kb_and_attachments(kb, tmp_path):
    r = kb.add_file("screen.png", _png("wallaby marker 7788"))
    assert r["ocr"] and r["chunks"] == 1
    hit = kb.search("wallaby marker")[0]
    assert hit["doc"] == "user:screen.png" and "[OCR]" in hit["cite"]
    store = A.AttachmentStore(tmp_path / "att")
    m = store.add("screen.png", _png("koala attach 5566"))
    assert "koala" in store.text(m["id"]).lower() and m.get("meta", m).get("ocr", True)


@needs_ocr
def test_scanned_pdf_ocr_blank_and_corrupt_images(kb):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1240, 300), "white")
    ImageDraw.Draw(im).text((30, 60), "echidna scanned page", fill="black", font=ImageFont.load_default(48))
    b = io.BytesIO()
    im.save(b, "PDF", resolution=150)
    r = kb.add_file("scan.pdf", b.getvalue())
    assert r["ocr"] and "page 1" in kb.search("echidna scanned")[0]["cite"]
    blank = io.BytesIO()
    Image.new("RGB", (400, 300), "white").save(blank, "PNG")
    assert "OCR found nothing" in kb.add_file("blank.png", blank.getvalue())["error"]
    assert "corrupt" in kb.add_file("bad.png", _png("x")[:200])["error"]
    t0 = time.time()
    kb2 = KnowledgeBase(kb.user_dir.parent)                    # restart: OCR result comes from cache
    assert time.time() - t0 < 3 and kb2.search("echidna scanned")


def test_ocr_merged_words_still_found_and_cited(kb, monkeypatch):
    """OCR on tight fonts drops spaces ("walrusscreenshotmarker") - search must still find and cite the line."""
    from dvsynq import kb as K
    orig = K.extract_text
    monkeypatch.setattr(K, "extract_text", lambda p: "first line\nwalrusscreenshotmarker:scalestatefulset" if p.suffix == ".png" else orig(p))
    kb.add_file("s.png", b"fake")
    kb.add_file("other.txt", b"a walrus is an animal")
    hit = kb.search("walrus screenshot marker")[0]
    assert hit["doc"] == "user:s.png" and hit["cite"].startswith("user:s.png:2")


def test_ocr_lookalike_characters(kb, monkeypatch):
    """Thin fonts / noisy photos: 0<->o, 1<->l, 8<->B ... OCR'd passages still match; plain text is unaffected."""
    from dvsynq import kb as K
    orig = K.extract_text
    monkeypatch.setattr(K, "extract_text", lambda p: "CHANGE FREEZE\nkangar0o whiteb0ard:CA8 approva1 needed" if p.suffix == ".png" else orig(p))
    kb.add_file("wb.png", b"fake")
    kb.add_file("c.txt", b"approval process for a whiteboard purchase")
    assert kb.search("kangaroo whiteboard CAB approval")[0]["cite"].startswith("user:wb.png:2")
    assert kb.search("approval process purchase")[0]["doc"] == "user:c.txt"
