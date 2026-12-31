"""Numbers far outside of what makes sense: a session 99999999999 columns wide closed the whole window, each time it was opened."""
import pytest
from dvsynq.config import Store
from dvsynq.terminal_mgr import Tab, TabManager


@pytest.mark.parametrize("field, given, kept", [
    ("cols", 99999999999, 1000), ("cols", "1e9", 1000), ("cols", -5, 10), ("cols", 0, 0), ("cols", "", 0), ("cols", 132, 132), ("cols", 80.7, 80), ("cols", "wide", 0), ("cols", None, 0), ("cols", [1], 0),
    ("rows", 1e300, 200), ("rows", 1, 3), ("font_size", 9999, 72), ("font_size", 0, 0), ("scrollback", 10**12, 1_000_000), ("scrollback", 5, 100), ("keepalive", -1, 1), ("keepalive", 0, 0), ("cols", float("nan"), None)])
def test_numbers_of_a_session(tmp_path, field, given, kept):
    st = Store(tmp_path)
    got = st.upsert_session({"name": "a", "host": "192.0.2.1", field: given})[field]
    assert got == kept if kept is not None else got in (0, 10, 1000)
    assert Store(tmp_path).sessions[0][field] == got


def test_numbers_of_the_settings(tmp_path):
    st = Store(tmp_path)
    st.update_settings({"font_size": 500, "scrollback": 1, "keepalive_seconds": -3})
    assert (st.settings["font_size"], st.settings["scrollback"], st.settings["keepalive_seconds"]) == (72, 1000, 0)
    st.settings.update(font_size=-9, scrollback=10**15)
    st.save_settings()
    again = Store(tmp_path).settings
    assert (again["font_size"], again["scrollback"]) == (6, 100_000)          # far too much in the file: the default


def test_the_size_of_a_terminal(tmp_path):
    m = TabManager.__new__(TabManager)
    t = Tab.__new__(Tab)
    t.transport, t.status = None, "closed"
    m.resize(t, 10**11, 10**11)
    assert (t.cols, t.rows) == (1000, 200)
    m.resize(t, -1, 0)
    assert (t.cols, t.rows) == (10, 3)
