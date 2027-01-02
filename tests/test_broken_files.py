"""Files that somebody edited by hand, or that a full disk cut off: DVSynq starts, keeps what is right, and says what it did."""
import json

import pytest
import yaml

from dvsynq.config import CONFIG_NAME, DEFAULT_SETTINGS, Store


@pytest.mark.parametrize("bad", [None, "", -5, "x", [], {}, [1, None], True, 1e9, {"a": {"b": 1}}])
def test_every_setting_with_a_wrong_value(tmp_path, bad):
    (tmp_path / CONFIG_NAME).write_text(yaml.safe_dump({k: bad for k in DEFAULT_SETTINGS}))
    st = Store(tmp_path)
    for k, d in DEFAULT_SETTINGS.items():
        if d is not None:
            v = st.settings[k]
            assert isinstance(v, bool) == isinstance(d, bool) and isinstance(v, (int, float) if isinstance(d, (int, float)) else type(d)), (k, v)
    assert "wrong kind" in st.config_error and (tmp_path / f"{CONFIG_NAME}.before-reset").exists()


def test_right_values_stay_and_the_wrong_one_is_named(tmp_path):
    (tmp_path / CONFIG_NAME).write_text("settings_rev: 3\nfont_size: big\nscrollback: 50000\ntheme: nord\nprod_guard: false\nkeepalive_seconds: '45'\nmy_note: 7\nai: {temperature: hot, model: m1}\n")
    st = Store(tmp_path)
    s = st.settings
    assert (s["font_size"], s["scrollback"], s["theme"], s["prod_guard"], s["keepalive_seconds"], s["my_note"], s["ai"]["model"]) == (14, 50000, "nord", False, 45, 7, "m1")
    assert "font_size" in st.config_error and "ai.temperature" in st.config_error and "scrollback" not in st.config_error


@pytest.mark.parametrize("name, text", [("sessions.json", '{"folders": ["a"], "sessions": [{"name": "x"'), ("sessions.json", "[]"), ("sessions.json", '{"sessions": ["x"]}'), ("sessions.json", ""),
                                        ("tunnels.json", "{}"), ("snippets.json", "[1]"), ("layouts.json", "null"), ("identities.json", "x")])
def test_unreadable_lists_are_set_aside(tmp_path, name, text):
    (tmp_path / name).write_text(text)
    st = Store(tmp_path)
    kept = list(tmp_path.glob(name.split(".")[0] + ".corrupt-*"))
    assert len(kept) == 1 and kept[0].read_text() == text and name in st.config_error
    st.upsert_session({"name": "new", "host": "web.example.net"})
    assert json.loads((tmp_path / "sessions.json").read_text())["sessions"][0]["name"] == "new"


def test_a_start_that_fails_says_why(tmp_path, monkeypatch, capsys):
    from dvsynq import __main__ as m
    from dvsynq.server import App

    async def no(self, *a):
        raise RuntimeError("the disk is full")
    monkeypatch.setattr(App, "startup", no)
    assert m.main(["--headless", "--data-dir", str(tmp_path)]) == 1
    assert "could not start its server: RuntimeError: the disk is full" in capsys.readouterr().out


def test_settings_from_before_the_two_modes(tmp_path):
    """1.18.0: the glow goes, and nobody who had the info line, or had turned it off, sees a change there."""
    from dvsynq.config import CONFIG_NAME, Store
    for n, (text, line) in enumerate({"settings_rev: 3\nfuturistic: true\n": True, "settings_rev: 3\nfuturistic: false\n": False, "settings_rev: 3\nfuturistic: false\ninfo_line: true\n": True,
                                      "settings_rev: 3\ninfo_line: false\nclean_look: true\n": False, "settings_rev: 4\nfuturistic: true\n": True, "": True}.items()):
        home = tmp_path / str(n)
        home.mkdir()
        if text:
            (home / CONFIG_NAME).write_text(text, encoding="utf-8")
        s = Store(home).settings
        assert (s["info_line"], s["futuristic"], s["clean_look"], s["settings_rev"]) == (line, "rev: 4" in text, "clean_look: true" in text, 4), text
