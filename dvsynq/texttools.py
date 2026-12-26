"""Notepad++-style text operations shared by the AI agent (the UI has the same set in tools.js)."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import urllib.parse
from collections import Counter
from datetime import datetime, timezone

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
IP = re.compile(r"\b(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}(?::\d+)?\b")
URL = re.compile(r"\bhttps?://[^\s\"'<>)]+")
ERR = re.compile(r"error|fail|fatal|exception|panic|refused|denied|timeout|timed out|unreachable|no route to host|reset by peer|broken pipe|unable to|critical|severe|warn|crashloop|oomkilled|evicted", re.I)
POD = re.compile(r"\b[a-z0-9](?:[a-z0-9-]{0,50}[a-z0-9])?-[a-z0-9]{8,10}-[a-z0-9]{5}\b")


def _b64d(s: str) -> str:
    s = re.sub(r"\s+", "", s).replace("-", "+").replace("_", "/")
    return base64.b64decode(s + "=" * (-len(s) % 4)).decode("utf-8", "replace")


def _num(x: str) -> float:
    m = re.search(r"-?\d+(\.\d+)?", x)
    return float(m.group(0)) if m else 0.0


def _uniq(seq):
    return list(dict.fromkeys(seq))


def _jwt(s: str) -> str:
    p = s.strip().split(".")
    if len(p) < 2:
        raise ValueError("not a JWT")
    h, b = json.loads(_b64d(p[0])), json.loads(_b64d(p[1]))
    for k in ("exp", "iat", "nbf", "auth_time"):
        if isinstance(b.get(k), (int, float)):
            b[k + "_utc"] = datetime.fromtimestamp(b[k], timezone.utc).isoformat()
    if isinstance(b.get("exp"), (int, float)):
        b["expired"] = b["exp"] < datetime.now(timezone.utc).timestamp()
    return json.dumps({"header": h, "payload": b}, indent=2)


def _epoch(s: str) -> str:
    def rep(m):
        sec = int(m.group(1)) + (int(m.group(2)) / 1000 if m.group(2) else 0)
        return f"{m.group(0)} [{datetime.fromtimestamp(sec, timezone.utc).isoformat()}]"
    return re.sub(r"\b(1\d{9})(\d{3})?\b", rep, s)


def apply(op: str, text: str, arg: str = "") -> str:
    op = op.strip().lower().replace("-", "_").replace(" ", "_")
    lines = text.replace("\r\n", "\n").split("\n")
    J = "\n".join
    if op == "sort":
        return J(sorted(lines, key=str.lower))
    if op == "sort_desc":
        return J(sorted(lines, key=str.lower, reverse=True))
    if op == "sort_numeric":
        return J(sorted(lines, key=_num))
    if op in ("unique", "dedupe"):
        return J(_uniq(lines))
    if op == "count_dupes":
        return J(f"{n:>6}  {x}" for x, n in Counter(lines).most_common())
    if op == "remove_blank":
        return J(x for x in lines if x.strip())
    if op == "trim":
        return J(x.strip() for x in lines)
    if op == "reverse":
        return J(reversed(lines))
    if op == "number_lines":
        return J(f"{i:>5}  {x}" for i, x in enumerate(lines, 1))
    if op == "upper":
        return text.upper()
    if op == "lower":
        return text.lower()
    if op == "b64encode":
        return base64.b64encode(text.encode()).decode()
    if op == "b64decode":
        return _b64d(text)
    if op == "urlencode":
        return urllib.parse.quote(text, safe="")
    if op == "urldecode":
        return urllib.parse.unquote(text)
    if op == "json_pretty":
        return json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    if op == "json_minify":
        return json.dumps(json.loads(text), separators=(",", ":"), ensure_ascii=False)
    if op == "jwt_decode":
        return _jwt(text)
    if op == "epoch_to_date":
        return _epoch(text)
    if op == "sha256":
        return hashlib.sha256(text.encode()).hexdigest()
    if op == "strip_ansi":
        return ANSI.sub("", text)
    if op == "extract_ips":
        return J(_uniq(IP.findall(text)))
    if op == "extract_urls":
        return J(_uniq(URL.findall(text)))
    if op == "extract_errors":
        return J(x for x in lines if ERR.search(x))
    if op == "extract_pods":
        return J(_uniq(POD.findall(text)))
    if op == "column":
        n = int(arg or 1)
        return J((x.split() + [""] * n)[n - 1] for x in lines)
    if op == "grep":
        rx = re.compile(arg, re.I)
        return J(x for x in lines if rx.search(x))
    if op == "grep_v":
        rx = re.compile(arg, re.I)
        return J(x for x in lines if not rx.search(x))
    if op == "replace":
        pat, _, rep = arg.partition("=>")
        return re.sub(pat, rep.replace("$", "\\"), text)
    if op == "stats":
        return json.dumps({"lines": len(lines), "non_blank": sum(1 for x in lines if x.strip()), "unique": len(set(lines)),
                           "words": len(text.split()), "chars": len(text)})
    raise ValueError(f"unknown op {op!r}")
