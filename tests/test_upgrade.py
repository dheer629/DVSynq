"""The settings of the oldest published version (1.1.39) open in this one, and nothing gets lost."""
import shutil
from pathlib import Path

from dvsynq.config import DEFAULT_SETTINGS, Store

OLD = Path(__file__).parent / "data" / "config-1.1.39"


def test_settings_of_1_1_39(tmp_path):
    for f in OLD.iterdir():
        shutil.copy(f, tmp_path)
    st = Store(tmp_path)
    s = {x["name"]: x for x in st.sessions}
    assert list(s) == [f"s{i}" for i in range(6)] and [x["protocol"] for x in s.values()] == ["ssh", "ssh", "telnet", "serial", "raw", "local"]
    a = s["s0"]
    assert (a["folder"], a["startup_commands"], a["color"], a["notes"]) == ("Shop/Prod", "uptime", "#cc3344", "n\u00fc")
    assert a["tunnels"][0]["listen_port"] == 15432 and a["tunnels"][0]["dest_host"] == "shopdb"
    assert s["s1"]["key_file"] == "C:/k/id.ppk" and s["s1"]["compression"] is True and s["s3"]["serial_port"] == "COM3"
    assert (st.settings["scrollback"], st.settings["font_size"], st.settings["theme"]) == (4321, 17, "arctic")
    assert (a["icon"], a["pinned"]) == ("", False) and set(DEFAULT_SETTINGS) <= set(st.settings)        # what is new has its default
    st.upsert_session({**a, "pinned": True})
    assert Store(tmp_path).find_session(a["id"])["pinned"] is True
