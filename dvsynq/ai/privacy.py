"""Redaction before anything is sent to an AI provider (DataDeco-style masking).

Always:   private keys, bearer/JWT tokens, password=..., AWS/API keys, kube tokens, Authorization headers.
Optional: subscriber IDs (IMSI, MSISDN, IMEI, E.164) -> consistent HMAC pseudonyms that keep
          length and the MCC+MNC / TAC / country prefix.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import time

_V = r"(?:(?!\\[nrt])[^\s\"',;]){3,}"            # a value: ends at a space, a quote, or a line break written as \n
_PW = r"(?:password|passwd|pwd|passphrase|kennwort|passwort)"
SECRET_RULES = [
    # also the start of a key without its end. The end without the start: _key_ends()
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----.*?(?:-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|\Z)", re.S), "<PRIVATE-KEY-REDACTED>"),
    (re.compile(r"PuTTY-User-Key-File-\d.*?(?:Private-MAC: ?\w+|\Z)", re.S), "<PRIVATE-KEY-REDACTED>"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{6,}\b"), "<JWT-REDACTED>"),
    (re.compile(r"(?i)(authorization:\s*(?:bearer|basic)\s+)\S+"), r"\1<REDACTED>"),
    (re.compile(r"\b([a-zA-Z][a-zA-Z0-9+.-]{1,20}://[^\s:/@\"'<>]*:)(?!//)([^\s@/\"'<>]{1,200})(@)"), r"\1<REDACTED>\3"),              # postgres://user:password@host
    (re.compile(rf"(?i)((?<![A-Za-z0-9])pwd|password|passwd|passphrase|kennwort|passwort|secret|token|api[_-]?key|access[_-]?key)(\s*[=:]\s*|\"\s*:\s*\")({_V})"),
     r"\1\2<REDACTED>"),
    (re.compile(rf"(?i)(--?{_PW}[ =]+|--?(?:token|secret|api-key)[ =]+|\bsshpass\s+-p\s*|\bcurl\b[^\n|;]{{0,200}}?\s(?:-u|--user)[ =]*[^\s:\"']{{1,80}}:)[\"']?({_V})"), r"\1<REDACTED>"),
    (re.compile(rf"(?i)(?:(?<![A-Za-z0-9])|(?<=\\t))({_PW}(?:\t+|(?:\\t)+| *\\?\| *))(?!(?:user|username|login|host|hostname|notes?|comment|role|ip|address|name|url|port|---)\b)([^\s|\"]{{3,}})"), r"\1<REDACTED>"),       # a cell of a table
    (re.compile(rf"(?i)\b({_PW}\s+(?:is|ist|:?=|->)\s+)[\"'`]?(?=[^\s\"'`]*[\d@#$%&*!])([^\s\"'`]{{4,}})"), r"\1<REDACTED>"),                      # The password is ...
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "<AWS-KEY-REDACTED>"),
    (re.compile(r"\bsk-(?:or-|ant-|proj-)?[A-Za-z0-9_-]{20,}\b"), "<API-KEY-REDACTED>"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "<GH-TOKEN-REDACTED>"),
    (re.compile(r"(?i)(client-key-data|client-certificate-data|certificate-authority-data|id-token|refresh-token):\s*\S+"),
     r"\1: <REDACTED>"),
]

_KEYS = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----.*?(?:-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|\Z)|PuTTY-User-Key-File-\d.*?(?:Private-MAC: ?\w+|\Z)", re.S)
_HEAD = re.compile(rf"(?i)^[\s\"'*`]*(?:[\w .-]{{0,30}}\s|\w+[_-])?(?:{_PW}|secret|pin|puk|api[ _-]?key|token)s?[\s\"'*`]*$")


_END = re.compile(r"-----END [A-Z ]{0,40}PRIVATE KEY(?: BLOCK)?-----")
_B64 = re.compile(r"[A-Za-z0-9+/=]+")


def _key_ends(text: str) -> str:
    """The last lines of a private key whose start is not in the text."""
    if "PRIVATE KEY" not in text:
        return text
    out, pos = [], 0
    for m in _END.finditer(text):
        a = m.start()
        for n in range(400):                               # line by line backwards. A line break can be written as \\n
            x = max(text.rfind("\n", pos, a), text.rfind("\\n", pos, a))
            if x < 0:
                head = text[pos:a].strip()
                if n and _B64.fullmatch(head) and len(head) >= 40:
                    a = pos
                break
            line = text[x + (1 if text[x] == "\n" else 2):a].strip().removesuffix("\\r")
            if line and not (_B64.fullmatch(line) and (len(line) >= 40 or n <= 1)):
                break
            a = x
        gap = "\\n" if text.startswith("\\n", a) else "\n" if text.startswith("\n", a) else ""
        out += [text[pos:a], gap + "<PRIVATE-KEY-REDACTED>"]
        pos = m.end()
    return "".join(out) + text[pos:]


def hide_in_document(text: str) -> str:
    """Hide what can only be seen in the whole document: every line of a private key, and the column of a table that is headed
    Password. Has the same number of lines as before, so line numbers stay right. For text that goes to an AI in parts."""
    text = _KEYS.sub(lambda m: "<PRIVATE-KEY-REDACTED>" + "\n" * m.group(0).count("\n"), text)
    if not re.search(rf"(?i){_PW}|secret|api.?key|token|\bpin\b|\bpuk\b", text):
        return text
    lines = text.split("\n")
    sep, cols = "", []
    for i, ln in enumerate(lines):
        if sep:
            cells = re.split(sep, ln)
            if len(cells) < 2:
                sep = ""
            else:
                for c in cols:
                    if c < len(cells) and cells[c].strip(" \"'\r") and not re.fullmatch(r"[\s:|-]*", cells[c]):
                        cells[c] = " <REDACTED> " if sep == r"\|" else "<REDACTED>"
                lines[i] = {r"\|": "|"}.get(sep, sep).join(cells)
                continue
        for x in ("\t", r"\|", ";", ","):
            cells = re.split(x, ln)
            follow = len(re.split(x, lines[i + 1])) if i + 1 < len(lines) else 0
            if len(cells) >= 2 and follow == len(cells) and all(len(c) < 60 and (x in ("\t", r"\|") or len(c.split()) < 3) for c in cells):
                cols = [k for k, c in enumerate(cells) if _HEAD.match(c)]
                if cols and sum(bool(c.strip()) for c in cells) >= 2 and not re.search(r"\d", ln):       # a row of names, not of values
                    sep = x
                    break
    return "\n".join(lines)

SUBSCRIBER_RULES = [
    ("IMSI", re.compile(r"(?i)(?<=imsi[=: \"]{1})\s*(\d{14,15})\b|\b(?:imsi-)(\d{14,15})\b"), 5),
    ("IMEI", re.compile(r"(?i)(?<=imei[=: \"]{1})\s*(\d{14,16})\b"), 8),
    ("MSISDN", re.compile(r"(?i)(?<=msisdn[=: \"]{1})\s*\+?(\d{9,15})\b|\b(?:msisdn-)(\d{9,15})\b"), 2),
    ("E164", re.compile(r"(?<![\w.])\+(\d{10,15})\b"), 2),
]


class Masker:
    def __init__(self, key: bytes, subscriber: bool = True):
        self.key = key
        self.subscriber = subscriber

    def _pseudo(self, digits: str, keep: int) -> str:
        h = hmac.new(self.key, digits.encode(), hashlib.sha256).hexdigest()
        tail = "".join(str(int(c, 16) % 10) for c in h)[: max(0, len(digits) - keep)]
        return digits[:keep] + tail

    def mask(self, text: str) -> str:
        if not text:
            return text
        for rx, rep in SECRET_RULES:
            text = rx.sub(rep, text)
        text = _key_ends(text)
        if self.subscriber:
            for _, rx, keep in SUBSCRIBER_RULES:
                def sub(m, keep=keep):
                    g = next((i for i in range(1, (m.lastindex or 0) + 1) if m.group(i)), None)
                    if g is None:
                        return m.group(0)
                    s, e = m.span(g)
                    full = m.group(0)
                    off = s - m.start()
                    return full[:off] + self._pseudo(m.group(g), keep) + full[off + (e - s):]
                text = rx.sub(sub, text)
        return text

    def private(self, text: str) -> bool:
        """Has the text of a picture or PDF something that must not leave this PC? A plain phone number alone does not count."""
        text = hide_in_document(text or "")
        return "-REDACTED>" in text or "<REDACTED>" in text or any(rx.search(text) for rx, _ in SECRET_RULES) or (
            self.subscriber and any(rx.search(text) for name, rx, _ in SUBSCRIBER_RULES if name != "E164"))

    def mask_obj(self, obj):
        if isinstance(obj, str):
            return self.mask(obj)
        if isinstance(obj, list):
            return [self.mask_obj(x) for x in obj]
        if isinstance(obj, dict):
            return {k: self.mask_obj(v) for k, v in obj.items()}
        return obj


def _b64url(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def decode_jwt(token: str) -> dict:
    """Offline JWT decoder (no signature verification) - secdash style."""
    token = token.strip()
    token = re.sub(r"(?i)^bearer\s+", "", token)
    parts = token.split(".")
    if len(parts) < 2:
        raise ValueError("not a JWT (expected header.payload.signature)")
    header = json.loads(_b64url(parts[0]))
    payload = json.loads(_b64url(parts[1]))
    now = int(time.time())
    info = {}
    for k in ("iat", "nbf", "exp", "auth_time"):
        if isinstance(payload.get(k), (int, float)):
            info[k] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(payload[k]))
    status = "no exp claim"
    if isinstance(payload.get("exp"), (int, float)):
        left = int(payload["exp"] - now)
        status = f"EXPIRED {(-left) // 60} min ago" if left < 0 else f"valid for {left // 60} min {left % 60} s"
    roles = []
    ra = payload.get("realm_access") or {}
    roles += ra.get("roles") or []
    for client, v in (payload.get("resource_access") or {}).items():
        roles += [f"{client}:{r}" for r in (v or {}).get("roles") or []]
    roles += payload.get("roles") or []
    return {
        "header": header, "payload": payload, "times": info, "status": status,
        "subject": payload.get("preferred_username") or payload.get("upn") or payload.get("email") or payload.get("sub"),
        "issuer": payload.get("iss"), "audience": payload.get("aud"), "azp": payload.get("azp"),
        "scopes": (payload.get("scope") or payload.get("scp") or ""), "roles": roles,
        "groups": payload.get("groups") or [], "tenant": payload.get("tid"),
        "signature_present": len(parts) > 2 and bool(parts[2]),
        "note": "Signature NOT verified (offline decode).",
    }
