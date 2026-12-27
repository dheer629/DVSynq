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

SECRET_RULES = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "<PRIVATE-KEY-REDACTED>"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{6,}\b"), "<JWT-REDACTED>"),
    (re.compile(r"(?i)(authorization:\s*(?:bearer|basic)\s+)\S+"), r"\1<REDACTED>"),
    (re.compile(r"(?i)(?<![A-Za-z0-9])(password|passwd|pwd|secret|token|api[_-]?key|client[_-]?secret|access[_-]?key)(\s*[=:]\s*|\"\s*:\s*\")([^\s\"',;]{3,})"),
     r"\1\2<REDACTED>"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "<AWS-KEY-REDACTED>"),
    (re.compile(r"\bsk-(?:or-|ant-|proj-)?[A-Za-z0-9_-]{20,}\b"), "<API-KEY-REDACTED>"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "<GH-TOKEN-REDACTED>"),
    (re.compile(r"(?i)(client-key-data|client-certificate-data|certificate-authority-data|id-token|refresh-token):\s*\S+"),
     r"\1: <REDACTED>"),
]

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
