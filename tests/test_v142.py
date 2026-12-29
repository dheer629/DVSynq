"""Found by the test of every export and every key of 1.1.42."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from dvsynq import importers, mop
from dvsynq.config import Store

STATIC = Path(__file__).resolve().parents[1] / "dvsynq" / "static"


@pytest.mark.parametrize("step", [{"command": "ls -l /srv"}, {"commands": "ls -l /srv"}, {"commands": ["ls -l /srv"]}])
@pytest.mark.parametrize("fmt", ["txt", "md", "html", "sh", "ps1"])
def test_a_step_keeps_its_command_however_it_is_given(step, fmt):
    """"command" was dropped without a word, and a text in "commands" was taken apart into letters."""
    assert "ls -l /srv" in mop.render({"title": "T", "steps": [dict(step, title="S")]}, fmt).decode("utf-8-sig")


def test_openssh_export_keeps_jump_hosts_proxies_and_spaces(tmp_path):
    st = Store(tmp_path / "d")
    bastion = st.upsert_session({"name": "bastion", "folder": "Shop/Edge", "host": "192.0.2.1", "username": "ops"})
    st.upsert_session({"name": "web 1", "host": "192.0.2.2", "jump_session": bastion["id"], "key_file": "C:\\My Keys\\id", "x11": True,
                       "tunnels": [{"type": "L", "listen_host": "::1", "listen_port": 8443, "dest_host": "2001:db8::5", "dest_port": 443}, {"type": "D", "listen_host": "127.0.0.1", "listen_port": 1080}]})
    st.upsert_session({"name": "db", "host": "192.0.2.3", "proxy": {"type": "socks5", "host": "px", "port": 1080, "username": "u", "password": "SECRET"}})
    st.upsert_session({"name": "puttyjump", "host": "192.0.2.4", "jump": {"host": "192.0.2.9", "port": 2200, "username": "j"}})
    text = importers.export_ssh_config(st.sessions)
    assert "SECRET" not in text and "ProxyJump Shop-Edge-bastion" in text and 'IdentityFile "C:\\My Keys\\id"' in text and "ProxyJump j@192.0.2.9:2200" in text
    web = next(s for s in importers.import_ssh_config(text) if s["name"] == "web-1")
    assert web["tunnels"][0]["listen_host"] == "::1" and web["tunnels"][0]["dest_host"] == "2001:db8::5" and web["jump_session"] == "Shop-Edge-bastion"
    if shutil.which("ssh"):
        f = tmp_path / "config"
        f.write_text(text)
        for name, want in (("web-1", "proxyjump Shop-Edge-bastion"), ("db", "proxycommand nc -X 5 -x px:1080 -P u %h %p")):
            r = subprocess.run(["ssh", "-G", "-F", str(f), name], capture_output=True, text=True)
            assert r.returncode == 0 and want in r.stdout, r.stderr + r.stdout


def test_direct_shortcuts_are_written_the_same_everywhere():
    """One command, one shortcut: the key table, the menus and the button titles may not contradict each other."""
    src = {f.name: f.read_text("utf-8") for f in STATIC.glob("*.js")}
    table = dict(re.findall(r'"([^"]+)": "((?:Ctrl|Shift|Alt)\+[^"]+|F\d+)"', src["keys.js"]))
    assert len(table) > 40
    shown = re.findall(r'^  \w+: \["[^"]+", "([^"]+)".*?\bk: "((?:Ctrl|Shift|Alt)\+[^"]+|F\d+)"', src["menubar.js"], re.M)
    assert len(shown) > 20
    for label, key in shown:
        plain = re.sub(r"^[^\w]+|…$", "", label)
        assert table.get(plain, key) == key, (label, key, table[plain])


def test_letters_come_from_the_name():
    """Every entry has its own letter, taken from its own name while the name still has a free one."""
    node = shutil.which("node")
    if not node:
        pytest.skip("needs node")
    src = (STATIC / "keys.js").read_text("utf-8")
    code = src[src.index("const KEY_POOL"):src.index("function underlineKeys")]
    out = subprocess.run([node, "-e", code + "console.log(assignKeys(['Bats','Tabs','Stab','Ab','1  LONDON','2  OSLO','\u65e5\u672c']).join(''), assignKeys(Array(40).fill('aa')).filter(Boolean).length)"],
                         capture_output=True, text=True, check=True).stdout.split()
    keys = out[0]
    assert len(set(keys)) == 7 and all(k in n for k, n in zip(keys, ("bats", "tabs", "stab", "ab"))) and keys[4:6] == "12" and out[1] == "36", out


def test_the_guide_lists_every_direct_shortcut():
    guide = (Path(__file__).resolve().parents[1] / "docs" / "keyboard-shortcuts.md").read_text("utf-8")
    keys = (STATIC / "keys.js").read_text("utf-8")
    for k in set(re.findall(r'"(Ctrl\+(?:Shift\+[A-Z]|F\d+))"', keys)):
        assert k in guide, k
