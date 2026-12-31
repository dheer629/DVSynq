"""Session importers: PuTTY registry, SuperPuTTY Sessions.XML, MobaXterm .mxtsessions/.ini,
SecureCRT session folders (dir or .zip), OpenSSH ~/.ssh/config. Exporters: JSON, ssh_config."""
from __future__ import annotations

import codecs
import copy
import io
import re
import urllib.parse
import zipfile
from pathlib import Path

from . import guard
from .config import DEFAULT_SETTINGS, IS_WINDOWS, SESSION_FIELDS


def _s(name, host, port=22, user="", proto="ssh", folder="", **kw) -> dict:
    d = {"name": name, "host": host, "port": int(port or 0) or {"ssh": 22, "telnet": 23}.get(proto, 0),
         "username": user or "", "protocol": proto, "folder": folder}
    d.update(kw)
    return d


# ------------------------------------------------------------------ PuTTY (registry or .reg export)
PUTTY_KEY = r"Software\SimonTatham\PuTTY\Sessions"


def _putty_session(name: str, g) -> dict:
    """Build a DVSynq session from PuTTY saved-session values (g(value, default))."""
    proto = {"ssh": "ssh", "telnet": "telnet", "raw": "raw", "serial": "serial", "rlogin": "telnet"}.get(str(g("Protocol", "ssh")).lower(), "ssh")
    host, user = str(g("HostName", "")), str(g("UserName", ""))
    if "@" in host and not user:
        user, host = host.split("@", 1)
    port = int(g("PortNumber", 22) or 22)
    sess = _s(name, host, port, user, proto, "PuTTY", key_file=str(g("PublicKeyFile", "") or ""),
              x11=bool(int(g("X11Forward", 0) or 0)), agent_forward=bool(int(g("AgentFwd", 0) or 0)))
    sess.update(_putty_options(g, proto))
    ka = int(g("PingIntervalSecs", 0) or 0) or int(g("PingInterval", 0) or 0) * 60
    if ka:
        sess["keepalive"] = ka
    tt = str(g("TerminalType", "") or "")
    if tt:
        sess["term_type"] = tt
    if proto == "serial":
        sess.update(serial_port=str(g("SerialLine", "COM1")), baud=int(g("SerialSpeed", 9600) or 9600))
    fw = str(g("PortForwardings", "") or "")
    if fw:
        sess["tunnels"] = _putty_forwards(fw, bool(int(g("LocalPortAcceptAll", 0) or 0)), bool(int(g("RemotePortAcceptAll", 0) or 0)))
    # PuTTY proxy (Connection -> Proxy): 1 SOCKS4, 2 SOCKS5, 3 HTTP, 4 Telnet, 5 local command, 6 SSH jump host.
    # Sessions reached through another session's tunnel (e.g. SOCKS 127.0.0.1:1080 = that session's D1080) depend on it.
    pm = int(g("ProxyMethod", 0) or 0)
    ph, pp = str(g("ProxyHost", "") or ""), int(g("ProxyPort", 0) or 0)
    if pm == 6 and ph:
        sess["jump_session"] = ph                       # a saved session name, or a host (resolved when connecting)
        sess["jump"] = {"host": ph, "port": pp or 22, "username": str(g("ProxyUsername", "") or "")}
    elif pm in (1, 2, 3, 4, 5):
        sess["proxy"] = {"type": {1: "socks4", 2: "socks5", 3: "http", 4: "telnet", 5: "cmd"}[pm],
                         "host": ph, "port": pp or {1: 1080, 2: 1080, 3: 8080, 4: 23, 5: 0}[pm],
                         "username": str(g("ProxyUsername", "") or ""), "password": str(g("ProxyPassword", "") or ""),
                         "command": str(g("ProxyTelnetCommand", "") or ""),
                         "exclude": str(g("ProxyExcludeList", "") or ""),
                         "localhost": bool(int(g("ProxyLocalhost", 0) or 0)),
                         "remote_dns": str(g("ProxyDNS", 1)) != "0"}
    if g("RemoteCommand", ""):
        sess["startup_commands"] = str(g("RemoteCommand"))
    return sess


def _num(v, default: int = 0) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def putty_charset(name: str) -> str:
    """PuTTY's "Remote character set" (LineCodePage) as a Python codec name, "" = UTF-8 or not known here."""
    n = str(name or "").strip().lower()
    m = re.match(r"(iso-8859-\d+|win(?:dows-)?\d{3,4}|cp\d{3,4}|koi8-[ru]|\d{3,5})", n)
    if not m:
        return ""
    c = re.sub(r"^(win(dows-)?|cp)?(\d+)$", r"cp\3", m.group(1))
    c = {"iso-8859-1": "latin-1", "cp65001": "", "cp28591": "latin-1"}.get(c, c)
    try:
        c and codecs.lookup(c)
    except LookupError:
        return ""
    return c


def putty_map(text: str) -> dict:
    """PuTTY writes lists as "name=value,name=value" with a backslash before = , and \\."""
    out, key, cur, i = {}, None, "", 0
    text = str(text or "")
    while i <= len(text):
        ch = text[i] if i < len(text) else ","
        if ch == "\\" and i + 1 < len(text):
            cur += text[i + 1]
            i += 1
        elif ch == "=" and key is None:
            key, cur = cur, ""
        elif ch == ",":
            if key or cur:
                out[key if key is not None else cur] = cur if key is not None else ""
            key, cur = None, ""
        else:
            cur += ch
        i += 1
    return out


FLOW = {0: "", 1: "xonxoff", 2: "rtscts", 3: "dsrdtr"}


def _putty_options(g, proto: str) -> dict:
    """The rest of a PuTTY saved session. PuTTY writes every setting, also those nobody touched: only values that
    differ from PuTTY's own default are taken over, so the general settings of DVSynq keep working."""
    o: dict = {}
    yes = lambda k: _num(g(k, 0)) != 0      # noqa: E731
    for key, field in (("Compression", "compression"), ("LFImpliesCR", "convert_eol"), ("SshNoShell", "no_shell")):
        if yes(key):
            o[field] = True
    if _num(g("TCPNoDelay", 1), 1) == 0:
        o["tcp_nodelay"] = False
    if _num(g("BackspaceIsDelete", 1), 1) == 0:
        o["backspace"] = "ctrl-h"
    if _num(g("CloseOnExit", 1), 1) == 2:
        o["close_on_exit"] = "always"
    if _num(g("WarnOnClose", 1), 1) == 0:
        o["confirm_close"] = "off"
    title = str(g("WinTitle", "") or "").strip()
    if title:
        o["window_title"] = title
    echo = {0: "on", 1: "off"}.get(_num(g("LocalEcho", 2), 2))
    if echo:
        o["local_echo"] = echo
    enc = putty_charset(g("LineCodePage", ""))
    if enc:
        o["encoding"] = enc
    env = putty_map(g("Environment", ""))
    if env:
        o["env"] = env
    cur = {1: "underline", 2: "bar"}.get(_num(g("CurType", 0)))
    if cur:
        o["cursor_style"] = cur
    if yes("BlinkCur"):
        o["cursor_blink"] = "on"
    bell = {0: "none", 2: "visual", 3: "sound", 4: "sound"}.get(_num(g("Beep", 1), 1))
    if bell:
        o["bell"] = bell
    lines = _num(g("ScrollbackLines", 0))
    if lines > DEFAULT_SETTINGS["scrollback"]:
        o["scrollback"] = lines
    if _num(g("LogType", 0)) in (1, 2):
        o["log_session"] = True
    disp = str(g("X11Display", "") or "").strip()
    if disp:
        o["x11_display"] = disp
    for key, field in (("LocalPortAcceptAll", "local_accept_all"), ("RemotePortAcceptAll", "remote_accept_all")):
        if yes(key):
            o[field] = True
    if proto == "serial":
        o["data_bits"] = _num(g("SerialDataBits", 8), 8)
        half = _num(g("SerialStopHalfbits", 2), 2)
        o["stop_bits"] = 1.5 if half == 3 else 2 if half == 4 else 1
        o["parity"] = "NOEMS"[min(max(_num(g("SerialParity", 0)), 0), 4)]
        o["flow_control"] = FLOW.get(_num(g("SerialFlowControl", 1), 1), "")
    return o


def import_putty_registry() -> list[dict]:
    if not IS_WINDOWS:
        raise RuntimeError("PuTTY registry import only works on Windows - export it with: reg export HKCU\\Software\\SimonTatham\\PuTTY\\Sessions putty.reg")
    import winreg
    out = []
    try:
        root = winreg.OpenKey(winreg.HKEY_CURRENT_USER, PUTTY_KEY)
    except OSError:
        return out
    i = 0
    while True:
        try:
            raw = winreg.EnumKey(root, i)
        except OSError:
            break
        i += 1
        name = urllib.parse.unquote(raw)
        if name == "Default Settings":
            continue
        with winreg.OpenKey(root, raw) as k:
            def g(v, d=""):
                try:
                    return winreg.QueryValueEx(k, v)[0]
                except OSError:
                    return d
            out.append(_putty_session(name, g))
    return out


def _reg_value(raw: str):
    raw = raw.strip()
    if raw.startswith('"'):
        return raw[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if raw.lower().startswith("dword:"):
        return int(raw[6:], 16)
    return raw


def import_putty_reg(text: str) -> list[dict]:
    """PuTTY sessions from a .reg export (reg export HKCU\\Software\\SimonTatham\\PuTTY\\Sessions putty.reg).
    KiTTY exports (Software\\9bis.com\\KiTTY\\Sessions) work too."""
    out, cur, name = [], None, ""
    text = text.replace("\\\r\n", "").replace("\\\n", "")
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"^\[HKEY_[A-Z_]+\\(?:Software\\SimonTatham\\PuTTY|Software\\9bis\.com\\KiTTY)\\Sessions\\(.+)\]$", line, re.I)
        if m:
            if cur is not None and name != "Default Settings":
                out.append(_putty_session(name, lambda v, d="", c=cur: c.get(v, d)))
            name, cur = urllib.parse.unquote(m.group(1)), {}
            continue
        if line.startswith("["):
            if cur is not None and name != "Default Settings":
                out.append(_putty_session(name, lambda v, d="", c=cur: c.get(v, d)))
            cur = None
            continue
        if cur is not None:
            kv = re.match(r'^"([^"]+)"=(.*)$', line)
            if kv:
                cur[kv.group(1)] = _reg_value(kv.group(2))
    if cur is not None and name != "Default Settings":
        out.append(_putty_session(name, lambda v, d="", c=cur: c.get(v, d)))
    return out


def _putty_forwards(s: str, local_all: bool = False, remote_all: bool = False) -> list[dict]:
    res = []
    for item in s.split(","):
        item = item.strip()
        item = re.sub(r"^([46]?D[^=]*)=$", r"\1", item)     # PuTTY writes a dynamic (SOCKS) forward as "D1080=" (empty value)
        m = re.match(r"^([46]?)([LRD])(?:\[?([^\]=]+?)\]?:)?(\d+)(?:=(?:\[([^\]]+)\]|([^:=]+)):(\d+))?$", item) or \
            re.match(r"^([46]?)([LRD])()(\d+)(?:\t(?:\[([^\]]+)\]|([^:]+)):(\d+))?$", item)
        if m:
            _, typ, lh, lp, dh6, dh, dp = m.groups()
            default = "0.0.0.0" if (typ in "LD" and local_all) or (typ == "R" and remote_all) else ("127.0.0.1" if typ != "R" else "")
            t = {"type": typ, "listen_host": lh or default, "listen_port": int(lp)}
            if typ != "D":
                t.update(dest_host=dh6 or dh or "", dest_port=int(dp or 0))
            res.append(t)
    return res


def _fwd_arg(flag: str, spec: str) -> dict | None:
    """ssh/plink style: -L [bind:]port:host:hostport, -R [bind:]port:host:hostport, -D [bind:]port"""
    parts = re.findall(r"\[[^\]]*\]|[^:]+", spec)
    parts = [x.strip("[]") for x in parts]
    try:
        if flag == "D":
            return {"type": "D", "listen_host": parts[0] if len(parts) == 2 else "127.0.0.1", "listen_port": int(parts[-1])}
        if len(parts) == 3:
            parts = ["127.0.0.1" if flag == "L" else ""] + parts
        lh, lp, dh, dp = parts[-4:]
        return {"type": flag, "listen_host": lh, "listen_port": int(lp), "dest_host": dh, "dest_port": int(dp)}
    except (ValueError, IndexError):
        return None


def _serial_config(text: str) -> dict:
    """plink -sercfg 19200,8,n,1,X"""
    out: dict = {}
    for x in text.split(","):
        if x in ("1", "2", "1.5"):
            out["stop_bits"] = float(x) if x == "1.5" else int(x)
        elif x in ("5", "6", "7", "8", "9"):
            out["data_bits"] = int(x)
        elif x in tuple("noems"):
            out["parity"] = x.upper()
        elif x in tuple("NXRD"):
            out["flow_control"] = FLOW["NXRD".index(x)]
        elif x.isdigit():
            out["baud"] = int(x)
    return out


def _without_password(args: str) -> str:
    """ExtraArgs are kept as a note. A password in them is not: notes are plain text."""
    return re.sub(r'(?<!\S)-pw\s+("[^"]*"|\S+)\s*', "", args or "").strip()


def parse_putty_args(args: str) -> dict:
    """PuTTY/plink command-line options used in SuperPuTTY ExtraArgs."""
    import shlex
    try:
        tok = shlex.split(args or "", posix=False)
    except ValueError:
        tok = (args or "").split()
    out: dict = {}
    i = 0
    while i < len(tok):
        t, nxt = tok[i], tok[i + 1].strip('"') if i + 1 < len(tok) else ""
        if t in ("-L", "-R", "-D") and nxt:
            f = _fwd_arg(t[1], nxt)
            if f:
                out.setdefault("tunnels", []).append(f)
            i += 2
            continue
        m = re.match(r"^-([LRD])(\S+)$", t)
        if m:
            f = _fwd_arg(m.group(1), m.group(2))
            if f:
                out.setdefault("tunnels", []).append(f)
        elif t == "-P" and nxt.isdigit():
            out["port"] = int(nxt); i += 1
        elif t == "-l" and nxt:
            out["username"] = nxt; i += 1
        elif t == "-i" and nxt:
            out["key_file"] = nxt; i += 1
        elif t == "-sercfg" and nxt:
            out.update(_serial_config(nxt)); i += 1
        elif t == "-proxycmd" and nxt:
            out["proxy"] = {"type": "cmd", "host": "", "port": 0, "command": nxt}; i += 1
        elif t in ("-sessionlog", "-sshlog", "-sshrawlog"):
            out["log_session"] = out.get("log_session") or t == "-sessionlog"; i += 1
        elif t in ("-pw", "-pwfile", "-load", "-hostkey", "-m", "-cert", "-loghost", "-nc"):
            if t == "-load":
                out["putty_session"] = nxt
            i += 1
        elif t == "-C":
            out["compression"] = True
        elif t == "-N":
            out["no_shell"] = True
        elif t == "-serial":
            out["protocol"] = "serial"
        elif t == "-A":
            out["agent_forward"] = True
        elif t == "-X":
            out["x11"] = True
        elif t == "-telnet":
            out["protocol"] = "telnet"
        elif t == "-raw":
            out["protocol"] = "raw"
        i += 1
    return out


# ------------------------------------------------------------------ SuperPuTTY
def import_superputty_xml(text: str) -> list[dict]:
    out = []
    root = guard.xml(text)
    for el in root.iter("SessionData"):
        a = el.attrib
        sid = a.get("SessionId", a.get("SessionName", ""))
        folder = "/".join(sid.split("/")[:-1])
        proto = {"SSH": "ssh", "Telnet": "telnet", "Raw": "raw", "Serial": "serial", "Cygterm": "local",
                 "Mintty": "local", "RLogin": "telnet", "SCP": "ssh", "VNC": "vnc", "RDP": "rdp"}.get(a.get("Proto", "SSH"), "ssh")
        extra = a.get("ExtraArgs", "")
        sess = _s(a.get("SessionName", sid.split("/")[-1]), a.get("Host", ""), a.get("Port", 22),
                  a.get("Username", ""), proto, folder, notes=_without_password(extra))
        ps = a.get("PuttySession", "")
        if ps and ps != "Default Settings":
            sess["putty_session"] = ps
        ea = parse_putty_args(extra)
        for k in ("username", "key_file", "agent_forward", "x11", "putty_session", "compression", "no_shell", "proxy", "log_session",
                  "baud", "data_bits", "parity", "stop_bits", "flow_control"):
            if ea.get(k) and not sess.get(k):
                sess[k] = ea[k]
        if proto == "serial":                                 # SuperPuTTY keeps the name of the line in the host field
            sess["serial_port"] = a.get("Host", "") or "COM1"
        if ea.get("port") and not a.get("Port"):
            sess["port"] = ea["port"]
        if ea.get("tunnels"):
            sess["tunnels"] = ea["tunnels"]
        out.append(sess)
    return out


_PUTTY_CACHE: dict | None = None


def putty_saved_session(name: str) -> dict | None:
    """One PuTTY saved session from the live registry (Windows), cached for this run."""
    global _PUTTY_CACHE
    if not IS_WINDOWS or not name:
        return None
    if _PUTTY_CACHE is None:
        try:
            _PUTTY_CACHE = {p["name"]: p for p in import_putty_registry()}
        except Exception:
            _PUTTY_CACHE = {}
    return _PUTTY_CACHE.get(name)


def putty_all() -> dict:
    """All PuTTY saved sessions from the live registry (Windows), cached for this run: {name: session}."""
    putty_saved_session("\x00")
    return _PUTTY_CACHE or {}


def putty_refresh() -> None:
    global _PUTTY_CACHE
    _PUTTY_CACHE = None


def putty_for(sess: dict) -> dict | None:
    """The PuTTY saved session a DVSynq session came from: its SuperPuTTY link, else the same name and host."""
    allp = putty_all()
    if not allp:
        return None
    if sess.get("putty_session") and sess["putty_session"] in allp:
        return allp[sess["putty_session"]]
    p = allp.get(sess.get("name") or "")
    if p and (p.get("host") or "").lower() == (sess.get("host") or "").lower():
        return p
    return None


def merge_putty_into(sess: dict, putty: dict) -> bool:
    """Give a SuperPuTTY session what its referenced PuTTY saved session defines (tunnels, key, user, forwarding)."""
    changed = False
    slot = lambda t: (t.get("type") == "R", int(t.get("listen_port") or 0))      # noqa: E731
    have = {slot(t) for t in sess.get("tunnels") or []}      # as in PuTTY: one local port, one forward; the command line wins
    for t in putty.get("tunnels") or []:
        if slot(t) not in have:
            sess.setdefault("tunnels", []).append(dict(t))
            changed = True
    for k in ("key_file", "username", "jump_session", "jump", "proxy", "startup_commands"):
        if putty.get(k) and not sess.get(k):
            sess[k] = copy.deepcopy(putty[k])
            changed = True
    if not sess.get("host") and putty.get("host"):         # a session that is only the name of a PuTTY session
        sess["host"], sess["port"] = putty["host"], putty.get("port") or sess.get("port")
        changed = True
    for k in ("x11", "agent_forward"):
        if putty.get(k) and not sess.get(k):
            sess[k] = True
            changed = True
    if putty.get("keepalive") and sess.get("keepalive", 30) == 30:
        sess["keepalive"] = putty["keepalive"]
    return merge_putty_options(sess, putty) or changed


# what a PuTTY saved session says about the terminal and the connection, next to tunnels, key, user and proxy
PUTTY_OPTIONS = ("compression", "tcp_nodelay", "no_shell", "backspace", "close_on_exit", "confirm_close", "window_title", "convert_eol",
                 "local_echo", "encoding", "env", "cursor_style", "cursor_blink", "bell", "scrollback", "log_session", "x11_display",
                 "local_accept_all", "remote_accept_all", "term_type", "baud", "data_bits", "parity", "stop_bits", "flow_control")


def merge_putty_options(sess: dict, putty: dict) -> bool:
    """Only where the session still has the default: what the user chose in DVSynq stays."""
    changed = False
    serial = putty.get("protocol") == "serial"
    for k in PUTTY_OPTIONS:
        v, d = putty.get(k), SESSION_FIELDS[k]
        if v in (None, d) or sess.get(k, d) != d or (k == "term_type" and v == "xterm") or \
                (k in ("baud", "data_bits", "parity", "stop_bits", "flow_control") and not serial):
            continue
        sess[k] = copy.deepcopy(v)
        changed = True
    if sess.get("local_accept_all"):
        for t in sess.get("tunnels") or []:
            if t.get("type") in ("L", "D") and t.get("listen_host") in ("", "127.0.0.1", "localhost"):
                t["listen_host"] = "0.0.0.0"
    return changed


# ------------------------------------------------------------------ MobaXterm
MOBA_TYPES = {"109": "ssh", "98": "telnet", "91": "rdp", "128": "vnc", "131": "serial", "100": "local"}


def import_mobaxterm(text: str) -> list[dict]:
    out = []
    folder = ""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("[Bookmarks"):
            folder = ""
            continue
        if line.startswith("SubRep="):
            folder = line[7:].replace("\\", "/")
            continue
        if "=" not in line or "#" not in line:
            continue
        name, val = line.split("=", 1)
        m = re.match(r"^\s*#(\d+)#\d+%(.*)$", val)        # MobaXterm writes "name= #109#…", with a space
        if not m:
            continue
        proto = MOBA_TYPES.get(m.group(1))
        if not proto:
            continue
        f = m.group(2).split("%")
        g = lambda i, d="": f[i] if len(f) > i and f[i] not in ("", "-1") else d  # noqa: E731
        if proto == "serial":
            out.append(_s(name, "", 0, "", "serial", folder, serial_port=g(0, "COM1"), baud=int(g(1, "115200") or 115200)))
        elif proto == "local":
            out.append(_s(name, "", 0, "", "local", folder))
        else:
            port = g(1, {"ssh": "22", "telnet": "23", "rdp": "3389", "vnc": "5900"}[proto])
            sess = _s(name, g(0), port, g(2), proto, folder)
            if proto == "ssh":
                key = g(14)
                if key and (key.endswith((".ppk", ".pem", ".key")) or "id_" in key):
                    sess["key_file"] = key.replace("_CurrentDrive_", "C").replace("_ProfileDir_", "%USERPROFILE%")
                jh = g(7)
                if jh and not jh.isdigit():
                    sess["notes"] = f"MobaXterm gateway: {jh}"
            out.append(sess)
    return out


# ------------------------------------------------------------------ SecureCRT
def _securecrt_ini(text: str, name: str, folder: str) -> dict | None:
    vals: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r'^([SD]):"([^"]+)"=(.*)$', line.strip())
        if m:
            t, k, v = m.groups()
            vals[k] = str(int(v, 16)) if t == "D" and re.fullmatch(r"[0-9a-fA-F]{8}", v) else v
    pname = vals.get("Protocol Name", "SSH2").lower()
    proto = "ssh" if pname.startswith("ssh") else "telnet" if pname in ("telnet", "rlogin") else \
        "serial" if pname == "serial" else "raw" if pname == "raw" else "local" if pname == "local shell" else None
    if not proto:
        return None
    port = vals.get("[SSH2] Port") if proto == "ssh" else vals.get("Port")
    s = _s(name, vals.get("Hostname", ""), port or 0, vals.get("Username", ""), proto, folder)
    if vals.get("Identity Filename V2"):
        s["key_file"] = vals["Identity Filename V2"].split("::")[0]
    if proto == "serial":
        s.update(serial_port=vals.get("Com Port", "COM1"), baud=int(vals.get("Baud Rate", 9600) or 9600))
    return s


def import_securecrt(path_or_zip: str | bytes) -> list[dict]:
    out = []
    if isinstance(path_or_zip, bytes):
        with zipfile.ZipFile(io.BytesIO(path_or_zip)) as z:
            for n in z.namelist():
                if not n.lower().endswith(".ini"):
                    continue
                p = Path(n)
                if p.name in ("__FolderData__.ini", "Default.ini"):
                    continue
                parts = list(p.parts[:-1])
                if parts and parts[0].lower() == "sessions":
                    parts = parts[1:]
                s = _securecrt_ini(z.read(n).decode("utf-8-sig", "replace"), p.stem, "/".join(parts))
                if s:
                    out.append(s)
        return out
    root = Path(path_or_zip).expanduser()
    for p in root.rglob("*.ini"):
        if p.name in ("__FolderData__.ini", "Default.ini"):
            continue
        rel = p.relative_to(root).parts[:-1]
        s = _securecrt_ini(p.read_text("utf-8-sig", "replace"), p.stem, "/".join(rel))
        if s:
            out.append(s)
    return out


# ------------------------------------------------------------------ OpenSSH config
def import_ssh_config(text: str) -> list[dict]:
    out, cur = [], None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(\S+)\s*=?\s*(.+)$", line)
        if not m:
            continue
        k, v = m.group(1).lower(), m.group(2).strip().strip('"')
        if k == "host":
            cur = None
            names = [n for n in v.split() if not any(c in n for c in "*?!")]
            if names:
                cur = _s(names[0], names[0], 22, "", "ssh", "ssh_config")
                out.append(cur)
        elif cur is not None:
            if k == "hostname":
                cur["host"] = v
            elif k == "user":
                cur["username"] = v
            elif k == "port":
                cur["port"] = int(v)
            elif k == "identityfile":
                cur["key_file"] = v
                cur["auth"] = "key"
            elif k == "proxyjump":
                cur["jump_session"] = v.split(",")[0].split("@")[-1].split(":")[0]
            elif k == "forwardagent":
                cur["agent_forward"] = v.lower() == "yes"
            elif k == "forwardx11":
                cur["x11"] = v.lower() == "yes"
            elif k in ("localforward", "remoteforward"):
                a, b = v.split()[:2]
                lh, _, lp = a.rpartition(":")
                dh, _, dp = b.rpartition(":")
                cur.setdefault("tunnels", []).append({"type": "L" if k == "localforward" else "R",
                                                      "listen_host": lh.strip("[]") or "127.0.0.1", "listen_port": int(lp),
                                                      "dest_host": dh.strip("[]"), "dest_port": int(dp)})
            elif k == "dynamicforward":
                lh, _, lp = v.rpartition(":")
                cur.setdefault("tunnels", []).append({"type": "D", "listen_host": lh.strip("[]") or "127.0.0.1", "listen_port": int(lp)})
    return out


def detect_and_import(filename: str, data: bytes) -> list[dict]:
    fn = filename.lower()
    if fn.endswith(".zip"):
        return import_securecrt(data)
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = data.decode("utf-16")
    else:
        text = data.decode("utf-8-sig", "replace")
    if fn.endswith(".reg") or text.lstrip().startswith(("Windows Registry Editor", "REGEDIT4")):
        return import_putty_reg(text)
    if fn.endswith(".xml") or "<ArrayOfSessionData" in text:
        return import_superputty_xml(text)
    if fn.endswith((".mxtsessions", ".ini")) and "[Bookmarks" in text:
        return import_mobaxterm(text)
    if fn.endswith(".ini") and re.search(r'^S:"Hostname"=', text, re.M):
        s = _securecrt_ini(text, Path(filename).stem, "SecureCRT")
        return [s] if s else []
    if fn.endswith(".json"):
        import json
        d = json.loads(text)
        return d.get("sessions", d) if isinstance(d, dict) else d
    return import_ssh_config(text)


def _hp(host: str, port) -> str:
    return f"[{host}]:{port}" if ":" in str(host) else f"{host}:{port}"


def export_ssh_config(sessions: list[dict]) -> str:
    """OpenSSH config of all SSH sessions, with forwards, jump hosts and proxies."""
    def one(v) -> str:                                     # one value on one line; quotes when it has spaces
        v = " ".join(str(v).split())
        return f'"{v}"' if " " in v else v

    def alias(s) -> str:
        return re.sub(r"[\s/*?!,\"#]+", "-", (s["folder"] + "-" if s.get("folder") else "") + s["name"]).strip("-") or s["host"]
    ssh = [s for s in sessions if s.get("protocol") == "ssh"]
    known = {k: alias(s) for s in ssh for k in (s["name"], s.get("id")) if k}
    lines = ["# exported by DVSynq"]
    for s in ssh:
        lines += [f"Host {alias(s)}", f"    HostName {one(s['host'])}", f"    Port {s['port']}"]
        if s.get("username"):
            lines.append(f"    User {one(s['username'])}")
        if s.get("key_file"):
            lines.append(f"    IdentityFile {one(s['key_file'])}")
        if s.get("agent_forward"):
            lines.append("    ForwardAgent yes")
        if s.get("x11"):
            lines.append("    ForwardX11 yes")
        j, px = s.get("jump") or {}, s.get("proxy") or {}
        if s.get("jump_session"):
            lines.append(f"    ProxyJump {known.get(s['jump_session'], one(s['jump_session']))}")
        elif j.get("host"):
            lines.append(f"    ProxyJump {j['username'] + '@' if j.get('username') else ''}{_hp(j['host'], j.get('port') or 22)}")
        elif px.get("host") and px.get("type") in ("http", "socks4", "socks5"):
            how = {"http": "connect", "socks4": "4", "socks5": "5"}[px["type"]]
            lines += ["    # the proxy needs the program nc (OpenBSD netcat), and asks for its password itself" if px.get("username") else "    # the proxy needs the program nc (OpenBSD netcat)",
                      f"    ProxyCommand nc -X {how} -x {_hp(px['host'], px.get('port') or 1080)}{' -P ' + px['username'] if px.get('username') else ''} %h %p"]
        for t in s.get("tunnels") or []:
            here = _hp(t.get("listen_host") or "127.0.0.1", t["listen_port"])
            if t["type"] == "D":
                lines.append(f"    DynamicForward {here}")
            else:
                lines.append(f"    {'LocalForward' if t['type'] == 'L' else 'RemoteForward'} {here} {_hp(t['dest_host'], t['dest_port'])}")
        lines.append("")
    return "\n".join(lines)
