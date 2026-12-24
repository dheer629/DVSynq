"""Opening terminals from Brain: work out exactly which sessions are meant, so that the user can approve the list first."""
from __future__ import annotations

import difflib
import re

TOOLS = {"open_session", "open_sessions", "quick_connect", "duplicate_tab"}
MAX = 20


def is_opener(name: str, args: dict) -> bool:
    return name in TOOLS or (name == "layouts" and args.get("action") == "load")


def _full(s: dict) -> str:
    return f"{s.get('folder')}/{s.get('name')}" if s.get("folder") else str(s.get("name") or "")


def resolve(sessions: list[dict], key: str) -> dict:
    """One saved session for a name, "folder/name" or id. Never guesses: unknown and ambiguous names are errors for the model."""
    k = (key or "").strip().strip("/").lower()
    if not k:
        raise ValueError("Name the session to open.")
    hit = [s for s in sessions if s["id"] == key.strip()] or [s for s in sessions if _full(s).lower() == k] or [s for s in sessions if str(s.get("name") or "").lower() == k]
    if len(hit) == 1:
        return hit[0]
    if hit:
        raise ValueError(f"'{key}' is ambiguous. Use the full name: " + ", ".join(sorted(_full(s) for s in hit)))
    names = {_full(s): s for s in sessions} | {str(s.get("name") or ""): s for s in sessions}
    near = difflib.get_close_matches(key, list(names), 5, 0.5) or [n for n in names if k in n.lower()][:5]
    raise ValueError(f"There is no saved session '{key}'." + (f" Similar: {', '.join(near)}." if near else "") + " Use list_sessions, or quick_connect for a host that is not saved.")


def in_folder(sessions: list[dict], folder: str) -> list[dict]:
    f = (folder or "").strip().strip("/").lower()
    if not f:
        raise ValueError("Choose a specific folder.")
    hit = [s for s in sessions if (s.get("folder") or "").strip("/").lower() == f or (s.get("folder") or "").strip("/").lower().startswith(f + "/")]
    if not hit:
        raise ValueError(f"The folder '{folder}' has no saved sessions. Use list_sessions.")
    return hit


def address(s: dict) -> str:
    p = s.get("protocol") or "ssh"
    if p == "local":
        return "this PC"
    if p == "serial":
        return f"{s.get('serial_port') or s.get('host') or 'serial'}"
    port = s.get("port")
    return f"{(s.get('username') + '@') if s.get('username') else ''}{s.get('host') or ''}" + (f":{port}" if port and port not in (22, 23) else "") + (f" ({p})" if p != "ssh" else "")


def row(s: dict, app, production) -> dict:
    """What the approval card shows for one session."""
    first = ""
    for k in ("connect_first", "jump_session", "jump"):
        ref = s.get(k)
        j = app.store.find_session(ref) if isinstance(ref, str) and ref else None
        if j:
            first = j.get("name", "")
            break
    runs = [c.strip() for c in str(s.get("startup_commands") or "").splitlines() if c.strip()]
    steps = [str(x.get("send") or "") for x in s.get("logon_actions") or [] if isinstance(x, dict) and x.get("send")]
    return {"id": s.get("id") or "", "name": s.get("name") or address(s), "folder": s.get("folder") or "", "address": address(s), "prod": production(s), "first": first,
            "runs": runs[:10], "logon": len(steps), "open": sum(1 for t in app.tabs.tabs.values() if s.get("id") and t.session.get("id") == s.get("id") and t.status == "connected")}


def plan(name: str, args: dict, app, find_tab, production) -> tuple[list[dict], list[dict]]:
    """(sessions to open, rows for the card)."""
    st = app.store
    if name == "open_session":
        ss = [resolve(st.sessions, str(args.get("session") or ""))]
    elif name == "open_sessions":
        keys = args.get("sessions") or []
        keys = [keys] if isinstance(keys, str) else list(keys)
        ss = [resolve(st.sessions, str(k)) for k in keys] + (in_folder(st.sessions, args["folder"]) if args.get("folder") else [])
        ss = list({s["id"]: s for s in ss}.values())       # each session once
    elif name == "duplicate_tab":
        ss = [dict(find_tab(args.get("tab")).session)]
    elif name == "layouts":
        lay = st.layouts.get(args.get("name") or "")
        if not lay:
            raise ValueError(f"There is no layout '{args.get('name')}'.")
        ss = [s for s in ((st.find_session(i["session_id"]) if "session_id" in i else i.get("session")) for i in lay.get("tabs") or []) if s]
    else:
        host, user, proto = str(args.get("host") or "").strip(), str(args.get("username") or "").strip(), str(args.get("protocol") or "ssh").lower()
        if proto != "local" and not re.fullmatch(r"[\w.:\-\[\]%\\/]+", host):
            raise ValueError("Give a valid host name or address.")
        ss = [{"name": f"{user + '@' if user else ''}{host}" if proto != "local" else "Local shell", "host": host, "username": user, "protocol": proto,
               "port": int(args.get("port") or 0) or {"ssh": 22, "telnet": 23}.get(proto, 0)}]
    if not ss:
        raise ValueError("Name at least one session.")
    if len(ss) > MAX:
        raise ValueError(f"That is {len(ss)} sessions. At most {MAX} can be opened at once: choose the ones you need.")
    return ss, [row(s, app, production) for s in ss]


def warnings(rows: list[dict]) -> list[str]:
    out = []
    prod = [r["name"] for r in rows if r["prod"]]
    runs = [r["name"] for r in rows if r["runs"] or r["logon"]]
    if prod:
        out.append("PRODUCTION by name: " + ", ".join(prod))
    if runs:
        out.append("Runs its saved startup commands or logon steps when it opens: " + ", ".join(runs))
    first = sorted({r["first"] for r in rows if r["first"]})
    if first:
        out.append("Opens this gateway or jump host first if needed: " + ", ".join(first))
    return out
