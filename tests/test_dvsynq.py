"""DVSynq AI 1.0: brand, migration, dvsynq.yaml, dvsynq.db history, Kube command builder, Pulse parser, SCP, CLI."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dvsynq import __version__, APP_NAME, brand, kube, pulse  # noqa: E402
from dvsynq.config import Store, migrate_legacy  # noqa: E402
from dvsynq.history import History  # noqa: E402


def test_brand_identity():
    assert APP_NAME == "DVSynq AI" and __version__ == "1.12.2"
    assert brand.TAGLINE == "Think. Connect. Command." and brand.DEVELOPER == "Dheeraj Vishwakarma"
    assert brand.LINKEDIN == "https://www.linkedin.com/in/dheeraj-vishwakarma-61350918"
    assert brand.COLOURS == {"midnight_black": "#07090D", "electric_cyan": "#00E5FF", "neon_violet": "#A855F7"}
    info = brand.info(__version__)
    assert info["exe"] == "DVSynq.exe" and info["cli"] == "dvsynq" and info["config"] == "dvsynq.yaml" and info["database"] == "dvsynq.db"


def test_versions_consistent():
    iss = (ROOT / "installer" / "DVSynq.iss").read_text(encoding="utf-8")
    vi = (ROOT / "assets" / "version_info.txt").read_text(encoding="utf-8")
    assert f'#define AppVer "{__version__}"' in iss and f"'ProductVersion', '{__version__}'" in vi
    assert "AppName=DVSynq AI" in iss and "dvsynq.cmd" in iss and "dheeraj-vishwakarma-61350918" in iss
    assert (ROOT / "installer" / "dvsynq.cmd").read_bytes().count(b"\r\n") >= 3


def test_migration_from_dheerterm(tmp_path):
    old, new = tmp_path / "DheerTerm", tmp_path / "DVSynq"
    (old / "kb").mkdir(parents=True)
    (old / "settings.json").write_text(json.dumps({"theme": "midnight", "font_size": 16}))
    (old / "sessions.json").write_text(json.dumps({"folders": [], "sessions": [{"name": "LONDON", "host": "10.0.0.9"}]}))
    (old / "kb" / "x.md").write_text("# x")
    assert migrate_legacy(new, old) is True
    assert migrate_legacy(new, old) is False                # only once
    st = Store(new)
    assert st.find_session("LONDON")["host"] == "10.0.0.9"
    assert st.settings["theme"] == "dvsynq" and st.settings["font_size"] == 16
    assert (new / "dvsynq.yaml").exists() and (new / "kb" / "x.md").exists() and (old / "settings.json").exists()


def test_yaml_config_roundtrip_and_recovery(tmp_path):
    st = Store(tmp_path)
    st.update_settings({"font_size": 18, "ai": {"api_key": "sk-should-not-be-in-yaml"}})
    y = (tmp_path / "dvsynq.yaml").read_text(encoding="utf-8")
    assert "font_size: 18" in y and "sk-should-not-be-in-yaml" not in y and y.startswith("# DVSynq AI configuration")
    assert Store(tmp_path).settings["font_size"] == 18
    (tmp_path / "dvsynq.yaml").write_text("theme: [broken\n")
    st3 = Store(tmp_path)
    assert st3.settings["theme"] == "dvsynq" and "could not be read" in st3.config_error
    assert any(p.name.startswith("dvsynq.yaml.corrupt") for p in tmp_path.iterdir())


def test_history_db(tmp_path):
    h = History(tmp_path / "dvsynq.db")
    h.add("kubectl get pods -A", "cmdbar", "LONDON", "10.0.0.9", 0, 0.4)
    h.add("df -h", "flow", "OSLO", "10.0.0.8")
    h.add("kubectl get pods -A", "agent", "LONDON", "10.0.0.9", 0)
    h.add("   ", "cmdbar")                                       # blank ignored
    assert h.stats()["count"] == 3
    assert [r["command"] for r in h.search("kubectl")] == ["kubectl get pods -A"] * 2
    assert len(h.search("kubectl", unique=True)) == 1
    assert h.search("", source="flow")[0]["session"] == "OSLO"
    assert h.search("100%_literal") == []                        # LIKE wildcards escaped
    h.clear()
    assert h.stats()["count"] == 0


def test_kube_commands_literal_and_safe():
    assert kube.command("pods", "prod-demo") == "kubectl get pods -n prod-demo -o wide"
    assert kube.command("pods") == "kubectl get pods -A -o wide"
    assert kube.command("previous", "london-shop-31", "london-cluster1", pod="shop-x-7d9f") == \
        "kubectl --context london-cluster1 -n london-shop-31 logs shop-x-7d9f --all-containers --timestamps --previous --tail=300"
    assert kube.command("rollout_restart", "ns1", deploy="web") == "kubectl -n ns1 rollout restart deployment web"
    for bad in ("x; rm -rf /", "$(id)", "a b", "`id`", "ns|cat"):
        with pytest.raises(ValueError):
            kube.command("pods", bad)
    with pytest.raises(ValueError):
        kube.command("logs", "ns1")                              # pod required
    cmds = kube.health_commands("prod-demo", "kind-dvsynq")
    assert all(c.startswith(("kubectl --context kind-dvsynq", "helm", "flux")) for c in cmds.values())
    s = kube.summarize({"nodes": "NAME STATUS\nn1 Ready\nn2 NotReady", "not_running_pods": "crashy 0/1 CrashLoopBackOff",
                        "high_restarts": "(none)", "warning_events": "LAST SEEN TYPE\n1m Warning BackOff"})
    assert s == {"nodes": 2, "nodes_not_ready": 1, "not_running": 1, "high_restarts": 0, "warnings": 1, "volumes": 0, "helm": 0, "flux": 0, "unread": {}}


def test_pulse_parse_and_grade():
    ok = pulse.parse("0.20 0.30 0.40 1/100 5\n@\n8\n@\n16000 4000 12000\n@\n/ 40%\n/var 55%\n@\n3600.5 10\n@\n\n@\nlondon-dir\n")
    assert ok["level"] == "ok" and ok["cpus"] == 8 and ok["mem_pct"] == 25.0 and ok["disk_pct"] == 55 and ok["hostname"] == "london-dir"
    w = pulse.parse("9 9 9 1/1 1\n@\n8\n@\n100 90 10\n@\n/ 10%\n@\n10 1\n@\n\n@\nh\n")
    assert w["level"] == "warn" and any("memory 90.0%" in i for i in w["issues"])
    c = pulse.parse("1 1 1 1/1 1\n@\n2\n@\n100 10 90\n@\n/var 99%\n@\n10 1\n@\nrke2-server.service\n@\nh\n")
    assert c["level"] == "crit" and "rke2-server.service" in c["failed_units"]
    assert pulse.fmt_uptime(90061) == "1d 1h" and pulse.fmt_uptime(3700) == "1h 1m"


def test_cli_offline_commands(tmp_path):
    st = Store(tmp_path)
    st.upsert_session({"name": "LONDON", "folder": "PROD/ALPHA", "host": "10.20.30.40", "port": 22, "username": "opsuser"})
    env = dict(os.environ, PYTHONPATH=str(ROOT), NO_COLOR="1")
    run = lambda *a: subprocess.run([sys.executable, "-m", "dvsynq", "--data-dir", str(tmp_path), *a], capture_output=True, text=True, env=env, timeout=60)  # noqa: E731
    r = run("version")
    assert r.returncode == 0 and r.stdout.strip() == f"DVSynq AI {__version__}"
    r = run("sessions", "--json")
    assert json.loads(r.stdout)[0]["name"] == "LONDON"
    r = run("sessions")
    assert "PROD/ALPHA/" in r.stdout and "opsuser@10.20.30.40:22" in r.stdout
    r = run("config", "--path")
    assert r.stdout.strip() == str(tmp_path / "dvsynq.yaml")
    r = run("connect", "NOPE")
    assert r.returncode == 2 and "no saved session" in r.stdout
    r = run("history", "--json")
    assert r.returncode == 0 and json.loads(r.stdout) == []
    r = run("help")
    assert "Think. Connect. Command." in r.stdout and "kube" in r.stdout


def test_static_ui_brand():
    html = (ROOT / "dvsynq" / "static" / "index.html").read_text(encoding="utf-8")
    for s in ("<title>DVSynq AI</title>", "/static/logo.svg", "rp-kube", "rp-pulse", "mem-hist", "btn-import", "btn-export", "hero-import",
              "sftp-via", "modules.js", "Think. Connect. Command.", "st-about"):
        assert s in html, s
    assert "Dheeraj" not in html and "linkedin" not in html.lower()          # name + LinkedIn live in About only
    mods = (ROOT / "dvsynq" / "static" / "modules.js").read_text(encoding="utf-8")
    assert "LinkedIn" in mods and "brandAbout" in mods
    svg = (ROOT / "dvsynq" / "static" / "logo.svg").read_text(encoding="utf-8")
    assert all(c in svg for c in ("#FFFFFF", "#FF8A00", "#1E88FF", "#000000", "#22C55E"))   # white, orange, blue, black, green


def test_new_conversation_does_not_see_old_attachments(tmp_path):
    """Found by the live run: an empty attachment list meant 'all', so a fresh `dvsynq ask` read old screenshots."""
    from dvsynq.attachments import AttachmentStore
    st = AttachmentStore(tmp_path)
    m = st.add("old_screenshot_log.txt", b"ERROR old conversation")
    assert st.list([]) == []
    assert [x["id"] for x in st.list([m["id"]])] == [m["id"]]
    assert len(st.list(None)) == 1 and len(st.list()) == 1


def test_policy_quote_aware():
    """Found by the multi-tab sweep: '|' inside a quoted grep pattern was treated as a pipe -> needless approvals."""
    from dvsynq.ai.policy import classify
    cases = {"grep -E 'role|order_sync' ~/prod/app.conf": "safe",
             'kubectl get pods -A | grep -vE "Running|Completed"': "safe",
             "awk '{print $1; print $2}' /etc/hosts": "safe",
             "grep -E 'a|b' f; rm -rf /tmp/x": "dangerous",
             "grep 'x' f | sh": "normal",
             'grep "$(rm -rf /tmp/a)" f': "dangerous",
             "grep 'a' f && systemctl restart sshd": "dangerous"}
    for cmd, exp in cases.items():
        assert classify(cmd) == exp, cmd


def test_tab_colours_distinct_and_folder_mode(tmp_path):
    import asyncio
    from dvsynq.terminal_mgr import TAB_PALETTE, TabManager
    st = Store(tmp_path)
    mgr = TabManager(st, asyncio.new_event_loop(), lambda e: None)

    class T:
        def __init__(self, c): self.color = c
    seen = []
    for i in range(len(TAB_PALETTE)):
        c = mgr.pick_color({"id": f"s{i % 3}", "folder": "PROD/ALPHA"})
        seen.append(c)
        mgr.tabs[f"t{i}"] = T(c)
    assert len(set(seen)) == len(TAB_PALETTE)          # never a repeat while a free colour exists
    st.settings["tab_colors"] = "folder"
    assert mgr.pick_color({"folder": "PROD/ALPHA"}) == mgr.pick_color({"folder": "PROD/ALPHA", "id": "other"})
    st.settings["tab_colors"] = "off"
    assert mgr.pick_color({"folder": "x"}) == ""


def _theme_table():
    import re
    src = (ROOT / "dvsynq" / "static" / "app.js").read_text(encoding="utf-8")
    block = src[src.index("const THEMES = {"):src.index("THEMES.light = ")]
    out = {}
    for m in re.finditer(r'"?([\w-]+)"?: P\("(#\w{6})", "(#\w{6})", "(#\w{6})", "(#\w{6})", \[([^\]]*)\]', block):
        out[m.group(1)] = {"bg": m.group(2), "fg": m.group(3), "ansi": [c.strip().strip('"') for c in m.group(6).split(",")]}
    return out


def test_every_terminal_scheme_is_readable():
    """White-background CLI and every other scheme: text >= 4.5:1, every ANSI colour (except black/white slots) >= 3:1."""
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    def cr(a, b):
        x, y = lum(a), lum(b)
        return (max(x, y) + 0.05) / (min(x, y) + 0.05)
    t = _theme_table()
    assert len(t) >= 12 and t["white"]["bg"] == "#ffffff"
    names = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white",
             "brightBlack", "brightRed", "brightGreen", "brightYellow", "brightBlue", "brightMagenta", "brightCyan", "brightWhite"]
    for k, v in t.items():
        assert cr(v["fg"], v["bg"]) >= 4.5, k
        for n, c in zip(names, v["ansi"]):
            if n in ("black", "white", "brightBlack", "brightWhite"):
                continue
            assert cr(c, v["bg"]) >= 3.0, f"{k}.{n} {c} on {v['bg']} = {cr(c, v['bg']):.2f}"
    # the ten themes of 1.3 promise more: text 7:1, every colour 4.5:1, dim grey 3:1, also in the window
    css = (ROOT / "dvsynq" / "static" / "app.css").read_text(encoding="utf-8")
    new = "graphite paper arctic deep-sea pine ember aurora ink linen blueprint clear-sight".split()
    for k in new:
        v = t[k]
        assert cr(v["fg"], v["bg"]) >= 7, k
        for n, c in zip(names[1:], v["ansi"][1:]):
            assert cr(c, v["bg"]) >= (3 if n == "brightBlack" else 4.5), f"{k}.{n} {cr(c, v['bg']):.2f}"
        w = dict(re.findall(r"--(\w+):(#\w{6})", re.search(r"body\.theme-" + k + r"\{([^}]*)\}", css).group(1)))
        assert w["term"] == v["bg"]
        for b in ("bg", "bg2", "bg3", "term"):
            assert cr(w["fg"], w[b]) >= 7 and all(cr(w[c], w[b]) >= 4.5 for c in ("mut", "acc", "ok", "warn", "err")), f"{k} on --{b}"
        assert cr(w["pri"], w["acc"]) >= 4.5, k


def test_transfer_local_side(tmp_path):
    from dvsynq import transfer as X
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "x.txt").write_text("1")
    (tmp_path / "a.log").write_text("22")
    d = X.list_local(str(tmp_path))
    assert [e["name"] for e in d["entries"]] == ["b", "a.log"] and d["entries"][1]["size"] == 2 and "Home" in d["places"]
    X.local_op("mkdir", str(tmp_path / "new"))
    X.local_op("rename", str(tmp_path / "a.log"), "c.log")
    assert (tmp_path / "new").is_dir() and (tmp_path / "c.log").exists()
    with pytest.raises(ValueError):
        X.local_op("rename", str(tmp_path / "c.log"), "../escape.log")
    X.local_op("delete", str(tmp_path / "b"))
    assert not (tmp_path / "b").exists()
    jobs = X.plan("upload", None, [str(tmp_path)], "/remote/dest")
    assert jobs[0] == (str(tmp_path), "/remote/dest/" + tmp_path.name, True)
    assert any(j[1].endswith("/new") and j[2] for j in jobs) and any(j[1].endswith("/c.log") and not j[2] for j in jobs)


def test_window_watchdog_offers_fallback(monkeypatch, tmp_path):
    """No page connected within the wait -> logged in startup.log and the Edge/Chrome app window is opened."""
    import time as _t
    from dvsynq import __main__ as m
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(m.sys, "platform", "linux")
    opened = []
    monkeypatch.setattr(m, "_app_window", lambda url: opened.append(url) or True)

    class Core:
        clients = set()
    m._window_watchdog(Core(), "http://127.0.0.1:1/?t=x", wait=0.2)
    _t.sleep(1.0)
    assert opened == ["http://127.0.0.1:1/?t=x"]
    log = (tmp_path / "DVSynq" / "logs" / "startup.log").read_text()
    assert "NO WINDOW" in log

    class Ok:
        clients = {object()}
    opened.clear()
    m._window_watchdog(Ok(), "http://x", wait=0.1)
    _t.sleep(0.6)
    assert not opened and "page loaded and connected after" in (tmp_path / "DVSynq" / "logs" / "startup.log").read_text()


@pytest.mark.skipif(not sys.platform.startswith("win"), reason="Win32 clipboard")
def test_native_clipboard_round_trip():
    from dvsynq import clipboard
    try:
        clipboard.write("DVSynq clipboard ✓ 123\nsecond line")
    except OSError as e:
        pytest.skip(f"no interactive clipboard on this runner: {e}")
    assert clipboard.read() == "DVSynq clipboard ✓ 123\nsecond line"


def test_putty_proxy_settings_imported_and_merged():
    from dvsynq import importers
    reg = (r'''Windows Registry Editor Version 5.00

[HKEY_CURRENT_USER\Software\SimonTatham\PuTTY\Sessions\Jump%20gateway]
"HostName"="gw.example.net"
"PortForwardings"="D1080,L8443=192.0.2.141:8443"

[HKEY_CURRENT_USER\Software\SimonTatham\PuTTY\Sessions\SiteA%20GitOps]
"HostName"="192.0.2.38"
"UserName"="netops"
"ProxyMethod"=dword:00000002
"ProxyHost"="localhost"
"ProxyPort"=dword:00000438

[HKEY_CURRENT_USER\Software\SimonTatham\PuTTY\Sessions\Via%20bastion]
"HostName"="10.1.2.3"
"ProxyMethod"=dword:00000006
"ProxyHost"="bastion.example.net"
"ProxyPort"=dword:00000016
"ProxyUsername"="jumper"
''')
    ps = {p["name"]: p for p in importers.import_putty_reg(reg)}
    px = ps["SiteA GitOps"]["proxy"]
    assert px["type"] == "socks5" and px["host"] == "localhost" and px["port"] == 1080
    assert ps["Via bastion"]["jump"] == {"host": "bastion.example.net", "port": 22, "username": "jumper"}
    assert {"type": "D", "listen_host": "127.0.0.1", "listen_port": 1080} in ps["Jump gateway"]["tunnels"]
    sp = importers.import_superputty_xml('<ArrayOfSessionData><SessionData SessionId="PROD/SiteA" SessionName="SiteA" '
                                         'Host="192.0.2.38" Port="22" Proto="SSH" PuttySession="SiteA GitOps" Username="" /></ArrayOfSessionData>')[0]
    assert importers.merge_putty_into(sp, ps["SiteA GitOps"]) and sp["proxy"]["port"] == 1080 and sp["username"] == "netops"


def test_putty_dynamic_forward_with_empty_value_is_imported():
    from dvsynq.importers import _putty_forwards
    f = _putty_forwards("L8080=10.1.1.1:8080,D1080=,4D1081=,D127.0.0.1:1082=")
    assert [(x["type"], x["listen_port"]) for x in f] == [("L", 8080), ("D", 1080), ("D", 1081), ("D", 1082)]


def test_superputty_user_at_host_is_split(tmp_path):
    """SuperPuTTY Host="netops@192.0.2.62" (PuTTY splits it): user and host are separated, old saved sessions too."""
    from dvsynq.config import Store
    st = Store(tmp_path)
    s = st.upsert_session({"name": "Site--Tunnel-GUI", "host": "netops@192.0.2.62", "port": 22})
    assert (s["host"], s["username"]) == ("192.0.2.62", "netops")
    s = st.upsert_session({"name": "Localhost-tunnelled", "host": "netops@localhost", "port": 3333, "username": "other"})
    assert (s["host"], s["username"]) == ("localhost", "other")


def test_every_command_of_the_console_reaches_the_program():
    """DVSynq.exe opens the window for a word that is not in COMMANDS, so a command that is missing there never runs."""
    import re
    from pathlib import Path
    from dvsynq import cli
    src = Path(cli.__file__).read_text("utf-8")
    assert set(re.findall(r'sub\.add_parser\("([\w-]+)"', src)) <= set(cli.COMMANDS)
