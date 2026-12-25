"""The standard Windows keys of 1.1.43."""
import asyncio
import re
from pathlib import Path

from dvsynq.config import Store
from dvsynq.terminal_mgr import TabManager

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "dvsynq" / "static"


def test_closed_tabs_are_remembered_newest_last(tmp_path):
    async def go():
        tm = TabManager(Store(tmp_path / "d"), asyncio.get_running_loop(), lambda *a, **k: None)
        for n in range(22):
            tab = await tm.open({"name": f"t{n}", "protocol": "local", "host": ""}, None, 80, 24)
            tm.close(tab)
            tm.close(tab)                                      # closing twice counts once
        return [s["name"] for s in tm.closed]
    assert asyncio.run(go()) == [f"t{n}" for n in range(2, 22)]


def test_the_moved_keys():
    table = dict(re.findall(r'"([^"]+)": "((?:Ctrl|Shift|Alt)\+[^"]+|F\d+)"', (STATIC / "keys.js").read_text("utf-8")))
    assert table["Transfer"] == "Ctrl+Shift+8" and table["Reopen closed tab"] == "Ctrl+Shift+T" and table["Print"] == "Ctrl+P" and table["Full screen"] == "F11"
    for label, key in table.items():
        if key == "Ctrl+Shift+S":
            assert "output" in label.lower(), label


def test_windows_system_keys_are_not_used():
    """Alt+F4, Alt+Space and Alt+Tab belong to Windows; Ctrl+F9, F10 and F11 are old window commands."""
    src = "".join(f.read_text("utf-8") for f in STATIC.glob("*.js"))
    assert not re.search(r"Ctrl\+F(?:9|10|11|12)\b", src)
    assert not re.search(r"(?<!\+)Alt\+(?:F4|Space|Tab)\b", src)


def test_the_guide_explains_the_standard_keys():
    guide = (ROOT / "docs" / "keyboard-shortcuts.md").read_text("utf-8")
    for k in ("F2, Del", "F5", "F6, Shift+F6", "F11", "Shift+F10", "Alt+Enter", "Ctrl+P", "Ctrl+Shift+T", "Ctrl+Shift+8"):
        assert k in guide, k
