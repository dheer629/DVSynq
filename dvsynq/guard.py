"""What DVSynq does not trust without asking: unknown server keys, programs named in imported files, addresses and files chosen by the AI."""
from __future__ import annotations

import ipaddress
import os
import re
import socket
import threading
from pathlib import Path
from urllib.parse import urlsplit


class Question(Exception):
    """Something only the user can decide. The tab asks it in the terminal; `yes` is the word to type, `do` makes it so."""

    def __init__(self, text: str, yes: str, do, refused: str):
        super().__init__(refused)
        self.text, self.yes, self.do, self.refused = text, yes, do, refused


# ---------------------------------------------------------------- server keys
_KH = threading.Lock()
HOST_KEYS = ("prod", "ask", "show")        # ask for production systems | always ask | never ask, show the new key


def fingerprint(key) -> str:
    import base64
    import hashlib
    return "SHA256:" + base64.b64encode(hashlib.sha256(key.asbytes()).digest()).decode().rstrip("=")


def kind(key) -> str:
    return {"ssh-ed25519": "ED25519", "ssh-rsa": "RSA"}.get(key.get_name(), "ECDSA" if key.get_name().startswith("ecdsa") else key.get_name())


def remember_key(path: Path, name: str, key, replace: bool = False) -> None:
    """Add one line. The file is never written from an old copy: two tabs that connect together would lose each other's key."""
    from .config import _atomic_text
    with _KH:
        lines = path.read_text("utf-8", "replace").splitlines() if path.exists() else []
        if replace:
            import paramiko
            keep = []
            for ln in lines:
                try:
                    e = paramiko.hostkeys.HostKeyEntry.from_line(ln) if ln.strip() and not ln.startswith("#") else None
                except Exception:
                    e = None
                if e is None or not any(_same_host(h, name) for h in e.hostnames):
                    keep.append(ln)
            lines = keep
        new = f"{name} {key.get_name()} {key.get_base64()}"
        if new not in lines:
            _atomic_text(path, "\n".join([*lines, new]) + "\n")


def _same_host(entry: str, name: str) -> bool:
    if entry.startswith("|1|"):
        import paramiko
        return paramiko.HostKeys.hash_host(name, entry) == entry
    return entry == name


def unknown_key(path: Path, name: str, key, mode: str, prod: bool, said) -> None:
    """The server shows a key that was never seen. Returns when it may be trusted, raises Question when the user decides."""
    fp = f"{kind(key)} {fingerprint(key)}"
    if mode == "ask" or (mode != "show" and prod):
        raise Question(f"First connection to {name}{' (PRODUCTION)' if prod else ''}.\nIts key: {fp}\nCompare it with the key from your administrator.\n"
                       "Trust this server? Type yes: ", "yes", lambda: remember_key(path, name, key), "the server key was not accepted")
    remember_key(path, name, key)
    said(f"new server {name}: {fp} (saved)")


def changed_key(path: Path, name: str, old, new) -> Question:
    return Question(f"WARNING: THE KEY OF {name} HAS CHANGED.\nBefore: {kind(old)} {fingerprint(old)}\nNow:    {kind(new)} {fingerprint(new)}\n"
                    "Either the server was reinstalled, or somebody sits between you and it\nand can read your password. Ask your administrator.\n"
                    "Only if the change is expected, type replace: ", "replace", lambda: remember_key(path, name, new, True),
                    "HOST KEY MISMATCH: the server key has changed and was not accepted")


# ---------------------------------------------------------------- programs that an imported file wants to start on this PC
def program_of(s: dict) -> str:
    if s.get("protocol") == "local":
        return str(s.get("shell") or "").strip()
    px = s.get("proxy") or {}
    return str(px.get("command") or "").strip() if px.get("type") == "cmd" else ""


def from_file(s: dict) -> dict:
    """A session out of a file: the program it starts here needs a yes the first time."""
    s.pop("program_ok", None)
    if program_of(s) or (s.get("protocol") == "local" and s.get("env")):
        s["program_ok"] = False
    return s


def check_program(s: dict, store) -> None:
    if s.get("program_ok") is not False:
        return
    cmd, sid = clean(program_of(s) or "the usual shell"), s.get("id")
    env = ", ".join(f"{clean(k)}={clean(v)}" for k, v in (s.get("env") or {}).items())

    def allow():
        s["program_ok"] = True
        saved = next((x for x in store.sessions if x.get("id") == sid), None)
        if saved is not None and program_of(saved) == program_of(s):
            saved["program_ok"] = True
            store.save_sessions()
    raise Question(f"The session '{clean(s.get('name'))}' came from a file. It starts this program on YOUR PC:\n  {cmd}\n" + (f"with {env}\n" if env else "")
                   + "Start it? Type yes: ", "yes", allow, "the program from the imported file was not started")


# characters that hide or reorder text on the screen
HIDDEN = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u00ad\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff\U000e0000-\U000e007f]")


def clean(v, n: int = 500) -> str:
    return HIDDEN.sub("?", str(v or "")).replace("\n", " ⏎ ")[:n]


# ---------------------------------------------------------------- what the AI may read without a question
_INNER = re.compile(r"(^|\.)(localhost|local|internal|intranet|corp|lan|home|svc|cluster)$|^[^.:]+$", re.I)


def inner_ip(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip.split("%")[0])
    except ValueError:
        return False
    a = getattr(a, "ipv4_mapped", None) or a
    return not a.is_global


def inner_host(host: str) -> bool:
    """This PC, the company network, or the address where clouds hand out keys (169.254.169.254)."""
    host = (host or "").strip("[]").rstrip(".").lower()
    if not host or _INNER.search(host) or inner_ip(host):
        return True
    try:
        return inner_ip(socket.inet_ntoa(socket.inet_aton(host)))        # 2130706433, 0x7f.1
    except OSError:
        return False


def url_host(url: str) -> str:
    try:
        return (urlsplit(url if "://" in url else "https://" + url).hostname or "").lower()
    except ValueError:
        return ""


SECRET_FILE = re.compile(
    r"(^|[\\/])(\.ssh|\.gnupg|\.aws|\.azure|\.kube|\.docker|gcloud|Login Data|Cookies|Credentials|Protect|Vault)([\\/]|$)"
    r"|(^|[\\/])(id_(rsa|dsa|ecdsa|ed25519)\w*|\.?_?netrc|\.git-credentials|\.pgpass|pgpass\.conf|\.env(\.\w+)?|\.npmrc|\.pypirc|shadow|sam|kubeconfig[^\\/]*|"
    r"[^\\/]*kube\.?config|credentials(\.\w+)?|secrets?\.(ya?ml|json|bin|txt)|oauth-\w+\.bin|known_hosts|[^\\/]*_history|consolehost_history\.txt)$"
    r"|\.(pem|key|ppk|pfx|p12|jks|keystore|kdbx?|ovpn|rdg|tfstate)$", re.I)


def network_path(path: str) -> bool:
    r"""\\\\server\\share, also written with / or as \\\\?\\UNC\\: Windows proves your account to that server as soon as the path is touched."""
    p = os.path.expandvars(str(path or "")).strip().strip("\"'").replace("/", "\\")
    return p.startswith("\\\\") and not re.match(r"\\\\[?.]\\[a-z]:", p, re.I) or p.lower().startswith("file:")


def secret_file(path: str) -> bool:
    p = os.path.expandvars(os.path.expanduser(str(path or "")))
    try:
        real = str(Path(p).resolve())                    # a link or ..\ must not hide the target
    except (OSError, ValueError, RuntimeError):
        real = p
    return bool(SECRET_FILE.search(p) or SECRET_FILE.search(real))


# ---------------------------------------------------------------- XML out of files
def xml(data: str | bytes):
    """Parse XML of a session list or an Office file. Neither needs its own entities; an entity bomb does."""
    import xml.etree.ElementTree as ET
    probe = data if isinstance(data, bytes) else data.encode("utf-8", "replace")
    if b"<!ENTITY" in probe.replace(b"\0", b""):
        raise ValueError("this XML file defines its own entities, which can hide or multiply text. It was not opened")
    return ET.fromstring(data)


# ---------------------------------------------------------------- names of files that a server sends
_DEVICE = re.compile(r"^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)(\.|$)", re.I)


def local_name(name: str, taken=(), windows: bool | None = None) -> str:
    """A name for one file or folder on this PC. On Linux a file may be called ..\\..\\Startup\\x.bat or C:\\x: here that would be another folder."""
    from .config import IS_WINDOWS
    windows = IS_WINDOWS if windows is None else windows
    n = re.sub(r"[/\0]", "_", str(name))
    if windows:
        n = re.sub(r'[\\:*?"<>|\x00-\x1f]', "_", n).rstrip(". ") or "_"
        if _DEVICE.match(n):
            n = "_" + n
    if n in ("", ".", ".."):
        n = "_"
    same = {t.lower() for t in taken} if windows else set(taken)
    out, i = n, 1
    while (out.lower() if windows else out) in same:                # two names of the server, one name here: keep both files
        stem, dot, ext = n.rpartition(".")
        i += 1
        out = f"{stem} ({i}).{ext}" if dot and stem else f"{n} ({i})"
    return out
