"""PuTTY private key files (.ppk, format versions 2 and 3) for paramiko, which reads only OpenSSH / PEM keys.

Supports RSA, Ed25519 and ECDSA (nistp256/384/521) keys, unencrypted or protected with a passphrase:
version 2 (SHA-1 key derivation, HMAC-SHA1) and version 3 (Argon2id/i/d, HMAC-SHA256), both AES-256-CBC.
The MAC is always verified, so a wrong passphrase or a damaged file is reported, never half-loaded.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import struct
from pathlib import Path

import paramiko
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


class PPKError(ValueError):
    pass


class PPKPassphraseRequired(PPKError):
    pass


def is_ppk(path_or_bytes) -> bool:
    try:
        head = path_or_bytes[:40] if isinstance(path_or_bytes, (bytes, bytearray)) else Path(path_or_bytes).read_bytes()[:40]
    except OSError:
        return False
    return head.lstrip(b"\xef\xbb\xbf").startswith(b"PuTTY-User-Key-File-")


def _parse(text: str) -> tuple[int, dict, bytes, bytes]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff").split("\n")
    head, fields, i = lines[0], {}, 1
    if not head.startswith("PuTTY-User-Key-File-"):
        raise PPKError("not a PuTTY key file")
    ver = int(head.split("-")[4].split(":")[0])
    if ver not in (2, 3):
        raise PPKError(f"PuTTY key format version {ver} is not supported (use PuTTYgen to save it as version 3)")
    fields["Algorithm"] = head.split(":", 1)[1].strip()
    pub = priv = b""
    while i < len(lines):
        if ":" not in lines[i]:
            i += 1
            continue
        k, v = lines[i].split(":", 1)
        k, v = k.strip(), v.strip()
        i += 1
        if k in ("Public-Lines", "Private-Lines"):
            n = int(v)
            blob = base64.b64decode("".join(lines[i:i + n]))
            i += n
            if k == "Public-Lines":
                pub = blob
            else:
                priv = blob
        else:
            fields[k] = v
    if not pub or not priv or "Private-MAC" not in fields:
        raise PPKError("the PuTTY key file is incomplete")
    return ver, fields, pub, priv


def _str(b: bytes) -> bytes:
    return struct.pack(">I", len(b)) + b


class _Reader:
    def __init__(self, data: bytes):
        self.d, self.o = data, 0

    def bytes(self) -> bytes:
        n = struct.unpack(">I", self.d[self.o:self.o + 4])[0]
        v = self.d[self.o + 4:self.o + 4 + n]
        if len(v) != n:
            raise PPKError("the PuTTY key file is damaged")
        self.o += 4 + n
        return v

    def mpint(self) -> int:
        return int.from_bytes(self.bytes(), "big", signed=True)


def _keys(ver: int, f: dict, passphrase: bytes) -> tuple[bytes, bytes, bytes]:
    """-> (cipher key, iv, mac key)"""
    enc = f.get("Encryption", "none")
    if ver == 2:
        mac = hashlib.sha1(b"putty-private-key-file-mac-key" + (passphrase if enc != "none" else b""), usedforsecurity=False).digest()
        if enc == "none":
            return b"", b"", mac
        key = (hashlib.sha1(b"\0\0\0\0" + passphrase, usedforsecurity=False).digest() + hashlib.sha1(b"\0\0\0\1" + passphrase, usedforsecurity=False).digest())[:32]
        return key, b"\0" * 16, mac
    if enc == "none":
        return b"", b"", b""
    kdf = f.get("Key-Derivation", "")
    salt = bytes.fromhex(f.get("Argon2-Salt", ""))
    mem, passes, par = int(f.get("Argon2-Memory", 0)), int(f.get("Argon2-Passes", 0)), int(f.get("Argon2-Parallelism", 1))
    if kdf == "Argon2id":
        from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
        out = Argon2id(salt=salt, length=80, iterations=passes, lanes=par, memory_cost=mem).derive(passphrase)
    elif kdf in ("Argon2i", "Argon2d"):
        try:
            from argon2.low_level import Type, hash_secret_raw
        except ImportError as e:
            raise PPKError(f"this key uses {kdf}; re-save it in PuTTYgen with the default Argon2id") from e
        out = hash_secret_raw(passphrase, salt, passes, mem, par, 80, Type.I if kdf == "Argon2i" else Type.D)
    else:
        raise PPKError(f"unknown key derivation {kdf!r}")
    return out[:32], out[32:48], out[48:80]


def load(path_or_text, passphrase: str | None = None) -> paramiko.PKey:
    """A paramiko key from a .ppk file (path or contents). Raises PPKPassphraseRequired / PPKError."""
    if isinstance(path_or_text, (str, Path)) and not str(path_or_text).lstrip("\ufeff").startswith("PuTTY-User-Key-File-"):
        text = Path(path_or_text).read_bytes().decode("utf-8", "replace")
    else:
        text = path_or_text.decode("utf-8", "replace") if isinstance(path_or_text, bytes) else str(path_or_text)
    ver, f, pub, priv = _parse(text)
    alg, enc = f["Algorithm"], f.get("Encryption", "none")
    if enc not in ("none", "aes256-cbc"):
        raise PPKError(f"unsupported key encryption {enc!r}")
    if enc != "none" and not passphrase:
        raise PPKPassphraseRequired("private key passphrase required")
    pw = (passphrase or "").encode()
    ckey, iv, mkey = _keys(ver, f, pw)
    if enc != "none":
        if len(priv) % 16:
            raise PPKError("the PuTTY key file is damaged")
        d = Cipher(algorithms.AES(ckey), modes.CBC(iv)).decryptor()
        priv = d.update(priv) + d.finalize()
    data = _str(alg.encode()) + _str(enc.encode()) + _str(f.get("Comment", "").encode()) + _str(pub) + _str(priv)
    want = bytes.fromhex(f["Private-MAC"])
    got = hmac.new(mkey, data, hashlib.sha1 if ver == 2 else hashlib.sha256).digest()
    if not hmac.compare_digest(want, got):
        if enc != "none":
            raise PPKPassphraseRequired("wrong passphrase for the PuTTY key")
        raise PPKError("the PuTTY key file is damaged (checksum mismatch)")
    return _to_paramiko(alg, pub, priv)


def _to_paramiko(alg: str, pub: bytes, priv: bytes) -> paramiko.PKey:
    p, q = _Reader(pub), _Reader(priv)
    if p.bytes().decode() != alg:
        raise PPKError("the PuTTY key file is damaged (key type mismatch)")
    if alg == "ssh-rsa":
        e, n = p.mpint(), p.mpint()
        d, pp, qq, iqmp = q.mpint(), q.mpint(), q.mpint(), q.mpint()
        key = rsa.RSAPrivateNumbers(pp, qq, d, d % (pp - 1), d % (qq - 1), iqmp, rsa.RSAPublicNumbers(e, n)).private_key()
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption())
        return paramiko.RSAKey.from_private_key(io.StringIO(pem.decode()))
    if alg == "ssh-ed25519":
        pk = p.bytes()
        sk = q.bytes()[:32]
        key = ed25519.Ed25519PrivateKey.from_private_bytes(sk)
        if key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw) != pk:
            raise PPKError("the PuTTY key file is damaged (public key mismatch)")
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.OpenSSH, serialization.NoEncryption())
        return paramiko.Ed25519Key.from_private_key(io.StringIO(pem.decode()))
    if alg.startswith("ecdsa-sha2-nistp"):
        curve = {"nistp256": ec.SECP256R1(), "nistp384": ec.SECP384R1(), "nistp521": ec.SECP521R1()}.get(p.bytes().decode())
        if curve is None:
            raise PPKError("unsupported ECDSA curve")
        key = ec.derive_private_key(q.mpint(), curve)
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption())
        return paramiko.ECDSAKey.from_private_key(io.StringIO(pem.decode()))
    if alg == "ssh-dss":
        raise PPKError("DSA keys are no longer accepted by OpenSSH servers; create an Ed25519 or RSA key")
    raise PPKError(f"unsupported PuTTY key type {alg}")


def info(data: bytes, passphrase: str | None = None) -> dict:
    """Key type, comment, fingerprint and whether it needs a passphrase, for the window (no secrets)."""
    text = data.decode("utf-8", "replace")
    if is_ppk(data):
        _ver, f, pub, _priv = _parse(text)
        out = {"format": f"PuTTY (.ppk v{_ver})", "type": f["Algorithm"], "comment": f.get("Comment", ""),
               "encrypted": f.get("Encryption", "none") != "none",
               "fingerprint": "SHA256:" + base64.b64encode(hashlib.sha256(pub).digest()).decode().rstrip("=")}
        if passphrase is not None or not out["encrypted"]:
            load(text, passphrase)                       # proves the file (and passphrase) are good
        return out
    # OpenSSH / PEM (e.g. the .pem an AWS EC2 key pair downloads)
    for cls in (paramiko.RSAKey, paramiko.Ed25519Key, paramiko.ECDSAKey):
        try:
            k = cls.from_private_key(io.StringIO(text), password=passphrase)
        except paramiko.PasswordRequiredException:
            return {"format": "OpenSSH / PEM", "type": "", "comment": "", "encrypted": True, "fingerprint": ""}
        except Exception:
            continue
        return {"format": "OpenSSH / PEM", "type": k.get_name(), "comment": "", "encrypted": False,
                "fingerprint": k.fingerprint if hasattr(k, "fingerprint") else ""}
    raise PPKError("not a private key: use a PuTTY .ppk, an OpenSSH key or a .pem key file")
