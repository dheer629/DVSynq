"""DVSynq configuration export / import (move to a new PC, share a session set, or keep a backup).

One JSON file holds sessions + folders, identities, tunnels, snippets (incl. pinned hot buttons), recorded macros, layouts and the
settings from dvsynq.yaml. Passwords and API keys are left out unless a passphrase is given: then they are added
encrypted (PBKDF2-SHA256 600k + Fernet), so the file is safe to store or mail.
Import merges by default (existing items win only when the incoming copy is identical; same name = updated)
or replaces everything; the current configuration is always saved to backups\\ first.
"""
from __future__ import annotations

import base64
import copy
import json
import os
import time
import uuid
from pathlib import Path

from . import __version__
from .config import PROVIDERS, normalize_ai_settings

FORMAT = "dvsynq-config"
SECTIONS = ("sessions", "identities", "tunnels", "snippets", "macros", "layouts", "settings")


def _key(passphrase: str, salt: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=600_000)
    return base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))


def _settings_for_export(st) -> dict:
    s = copy.deepcopy(st.settings)
    ai = s.get("ai") or {}
    for k in ("api_key", "has_key", "key_source", "effective_base_url"):
        ai.pop(k, None)
    return s


def build(st, sections=SECTIONS, passphrase: str = "") -> dict:
    """The export document for a Store."""
    sections = [x for x in sections if x in SECTIONS] or list(SECTIONS)
    doc: dict = {"format": FORMAT, "format_version": 1, "app": f"DVSynq AI {__version__}",
                 "exported": time.strftime("%Y-%m-%d %H:%M:%S"), "sections": sections}
    proxy_pw = {}
    if "sessions" in sections:
        doc["folders"] = list(st.folders)
        doc["sessions"] = copy.deepcopy(st.sessions)
        for x in doc["sessions"]:                     # proxy passwords never travel in plain text
            if (x.get("proxy") or {}).get("password"):
                proxy_pw[x["id"]] = x["proxy"].pop("password")
    if "identities" in sections:
        doc["identities"] = copy.deepcopy(st.identities)
    if "tunnels" in sections:
        doc["tunnels"] = copy.deepcopy(st.tunnels)
    if "snippets" in sections:
        doc["snippets"] = copy.deepcopy(st.snippets)
    if "macros" in sections:
        doc["macros"] = copy.deepcopy(st.macros)
    if "layouts" in sections:
        doc["layouts"] = copy.deepcopy(st.layouts)
    if "settings" in sections:
        doc["settings"] = _settings_for_export(st)
    doc["counts"] = {"sessions": len(doc.get("sessions", [])), "folders": len(doc.get("folders", [])),
                     "identities": len(doc.get("identities", [])), "tunnels": len(doc.get("tunnels", [])),
                     "snippets": len(doc.get("snippets", [])), "macros": len(doc.get("macros", {})),
                     "layouts": len(doc.get("layouts", {}))}
    if passphrase:
        secrets = {}
        for s in doc.get("sessions", []):
            pw = st.session_password(s["id"])
            if pw:
                secrets["pw:" + s["id"]] = pw
        for i in doc.get("identities", []):
            pw = st.secrets.get("idpw:" + i["id"])
            if pw:
                secrets["idpw:" + i["id"]] = pw
        for sid, v in proxy_pw.items():
            secrets["proxypw:" + sid] = v
        for k in list(getattr(st.secrets, "_data", {}) or {}):
            if k.startswith("ai_key:") and (k[7:] in PROVIDERS or k[7:].startswith("custom:")) and st.secrets.get(k):
                secrets[k] = st.secrets.get(k)
        from cryptography.fernet import Fernet
        salt = os.urandom(16)
        doc["secrets"] = {"kdf": "pbkdf2-sha256-600000", "salt": base64.b64encode(salt).decode(),
                          "data": Fernet(_key(passphrase, salt)).encrypt(json.dumps(secrets).encode()).decode(),
                          "count": len(secrets)}
    return doc


def is_config(doc) -> bool:
    return isinstance(doc, dict) and doc.get("format") == FORMAT


def save_backup(st, tag: str = "before-import") -> Path:
    d = st.root / "backups"
    d.mkdir(exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    p = d / f"dvsynq-config-{stamp}-{tag}.json"
    n = 1
    while p.exists():                                   # several imports in one second must not overwrite a backup
        n += 1
        p = d / f"dvsynq-config-{stamp}-{tag}-{n}.json"
    p.write_text(json.dumps(build(st), indent=1), encoding="utf-8")
    return p


def apply(st, doc: dict, mode: str = "merge", passphrase: str = "", sections=None, skip_secrets: bool = False) -> dict:
    """Import an export document into a Store. Returns what changed."""
    if not is_config(doc):
        raise ValueError("not a DVSynq configuration file (format dvsynq-config expected)")
    if int(doc.get("format_version", 1)) > 1:
        raise ValueError("this file was written by a newer DVSynq - update DVSynq first")
    secrets: dict = {}
    if mode not in ("merge", "replace"):
        raise ValueError("mode must be merge or replace")
    if doc.get("secrets") and not skip_secrets:
        if not passphrase:
            raise PermissionError("this file contains encrypted passwords - enter its passphrase (or import without them)")
        from cryptography.fernet import Fernet, InvalidToken
        try:
            secrets = json.loads(Fernet(_key(passphrase, base64.b64decode(doc["secrets"]["salt"]))).decrypt(doc["secrets"]["data"].encode()))
        except (InvalidToken, ValueError, KeyError):
            raise PermissionError("wrong passphrase - nothing was imported") from None
    want = [x for x in (sections or doc.get("sections") or SECTIONS) if x in SECTIONS]
    backup = save_backup(st)
    rep = {"mode": mode, "backup": str(backup), "sessions_added": 0, "sessions_updated": 0, "folders": 0, "identities": 0,
           "tunnels": 0, "snippets": 0, "macros": 0, "layouts": 0, "settings": False, "passwords": 0}
    replace = mode == "replace"
    with st._lock:
        idmap: dict[str, str] = {}                      # incoming identity id -> local id
        if "identities" in want and "identities" in doc:
            if replace:
                st.identities = []
            for ident in doc["identities"]:
                same = next((i for i in st.identities if i["id"] == ident.get("id") or i.get("name") == ident.get("name")), None)
                if same:
                    idmap[ident.get("id", "")] = same["id"]
                    same.update({k: v for k, v in ident.items() if k != "id"})
                else:
                    new = dict(ident)
                    new.setdefault("id", uuid.uuid4().hex[:12])
                    st.identities.append(new)
                    idmap[ident.get("id", "")] = new["id"]
                rep["identities"] += 1
            st.save_identities()
        sidmap: dict[str, str] = {}
        if "sessions" in want and "sessions" in doc:
            if replace:
                st.sessions, st.folders = [], []
            for f in doc.get("folders", []):
                if f and f not in st.folders:
                    st.folders.append(f)
                    rep["folders"] += 1
            by_name = {(x["folder"], x["name"]): x for x in reversed(st.sessions)}
            ids = {x["id"] for x in st.sessions}
            with st.together():
                for s in doc["sessions"]:
                    s = dict(s)
                    if s.get("identity"):
                        s["identity"] = idmap.get(s["identity"], s["identity"])
                    same = by_name.get((s.get("folder", ""), s.get("name")))
                    old_id = s.get("id", "")
                    if same:
                        s["id"] = same["id"]
                        rep["sessions_updated"] += 1
                    else:
                        if old_id in ids:
                            s["id"] = uuid.uuid4().hex[:12]
                        rep["sessions_added"] += 1
                    saved = st.upsert_session(s)
                    sidmap[old_id] = saved["id"]
                    by_name[(saved["folder"], saved["name"])] = saved
                    ids.add(saved["id"])
            for s in st.sessions:                       # jump hosts point at the new local ids
                if s.get("jump_session") in sidmap:
                    s["jump_session"] = sidmap[s["jump_session"]]
            st.folders = sorted(set(st.folders), key=str.lower)
            st.save_sessions()
        if "tunnels" in want and "tunnels" in doc:
            if replace:
                st.tunnels = []
            for t in doc["tunnels"]:
                t = dict(t)
                if t.get("session") in sidmap:
                    t["session"] = sidmap[t["session"]]
                t.setdefault("id", uuid.uuid4().hex[:10])
                st.tunnels = [x for x in st.tunnels if x.get("id") != t["id"] and not (t.get("name") and x.get("name") == t.get("name"))] + [t]
                rep["tunnels"] += 1
            st.save_tunnels()
        if "snippets" in want and "snippets" in doc:
            if replace:
                st.snippets = []
            have = {(x.get("folder", ""), x.get("name")) for x in st.snippets}
            for sn in doc["snippets"]:
                if (sn.get("folder", ""), sn.get("name")) in have:
                    st.snippets = [x for x in st.snippets if (x.get("folder", ""), x.get("name")) != (sn.get("folder", ""), sn.get("name"))]
                st.snippets.append(sn)
                rep["snippets"] += 1
            st.save_snippets()
        if "macros" in want and "macros" in doc:
            st.macros = dict(doc["macros"]) if replace else {**st.macros, **doc["macros"]}
            rep["macros"] = len(doc["macros"])
            st.save_macros()
        if "layouts" in want and "layouts" in doc:
            st.layouts = dict(doc["layouts"]) if replace else {**st.layouts, **doc["layouts"]}
            rep["layouts"] = len(doc["layouts"])
            st.save_layouts()
    if "settings" in want and isinstance(doc.get("settings"), dict):
        incoming = copy.deepcopy(doc["settings"])
        (incoming.get("ai") or {}).pop("api_key", None)
        normalize_ai_settings(incoming.get("ai") or {})
        if isinstance(incoming.get("ai"), dict):          # a restore can turn AI features off, but never on again
            incoming["ai"]["enabled"] = st.ai_on() and incoming["ai"].get("enabled", True) is not False
        st.update_settings(incoming)
        rep["settings"] = True
    for k, v in secrets.items():
        if k.startswith("pw:"):
            sid = sidmap.get(k[3:], k[3:])
            if st.find_session(sid):
                st.secrets.set("pw:" + sid, v)
                rep["passwords"] += 1
        elif k.startswith("idpw:"):
            st.secrets.set("idpw:" + idmap.get(k[5:], k[5:]), v)
            rep["passwords"] += 1
        elif k.startswith("proxypw:"):
            ss = st.find_session(sidmap.get(k[8:], k[8:]))
            if ss:
                ss.setdefault("proxy", {})["password"] = v
                st.save_sessions()
                rep["passwords"] += 1
        elif k.startswith("ai_key:") and (k[7:] in PROVIDERS or k[7:].startswith("custom:")):
            st.secrets.set(k, v)
            rep["passwords"] += 1
    return rep


def default_export_path(name: str) -> Path:
    dl = Path(os.environ.get("USERPROFILE") or Path.home()) / "Downloads"
    return (dl if dl.is_dir() else Path.home()) / name
