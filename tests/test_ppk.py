"""PuTTY .ppk keys (v2 and v3, plain and passphrase-protected; RSA, Ed25519, ECDSA) made by the real PuTTYgen, and the
key import endpoint. Each loaded key must match the public key PuTTYgen reports."""
import asyncio
import shutil
import subprocess

import pytest

from dvsynq import ppk
from dvsynq.config import Store

PUTTYGEN = shutil.which("puttygen")
need_puttygen = pytest.mark.skipif(not PUTTYGEN, reason="puttygen (putty-tools) not installed")


def _gen(tmp_path, name, *args, passphrase=None):
    out = tmp_path / f"{name}.ppk"
    pf = tmp_path / f"{name}.pass"
    pf.write_text((passphrase or "") + "\n")
    subprocess.run([PUTTYGEN, "-q", *args, "-o", str(out), "--new-passphrase", str(pf) if passphrase else "/dev/null"], check=True)
    pub = subprocess.run([PUTTYGEN, str(out), "-O", "public-openssh"] + (["--old-passphrase", str(pf)] if passphrase else []),
                         capture_output=True, text=True, check=True).stdout.split()[:2]
    return out, pub


@need_puttygen
@pytest.mark.parametrize("name,args,pw", [
    ("ed25519_v3", ["-t", "ed25519"], None),
    ("rsa_v3", ["-t", "rsa", "-b", "2048"], None),
    ("rsa_v2", ["-t", "rsa", "-b", "2048", "--ppk-param", "version=2"], None),
    ("ecdsa256", ["-t", "ecdsa", "-b", "256"], None),
    ("ecdsa384", ["-t", "ecdsa", "-b", "384"], None),
    ("ecdsa521", ["-t", "ecdsa", "-b", "521"], None),
    ("ed25519_v3_pass", ["-t", "ed25519"], "Pass w0rd!"),
    ("rsa_v2_pass", ["-t", "rsa", "-b", "2048", "--ppk-param", "version=2"], "v2-secret"),
    ("rsa_v3_custom_kdf", ["-t", "rsa", "-b", "2048", "--ppk-param", "kdf=argon2id,passes=2,memory=1024"], "x" * 30),
])
def test_ppk_matches_puttygen(tmp_path, name, args, pw):
    path, (typ, b64) = _gen(tmp_path, name, *args, passphrase=pw)
    assert ppk.is_ppk(path)
    if pw:
        with pytest.raises(ppk.PPKPassphraseRequired, match="passphrase required"):
            ppk.load(path)
        with pytest.raises(ppk.PPKPassphraseRequired, match="wrong passphrase"):
            ppk.load(path, pw + "x")
    key = ppk.load(path, pw)
    assert key.get_name() == typ and key.get_base64() == b64
    sig = key.sign_ssh_data(b"dvsynq")                       # the private half really works
    public = type(key)(data=key.asbytes())                   # verify with the public half only
    assert public.verify_ssh_sig(b"dvsynq", __import__("paramiko").Message(sig.asbytes()))
    meta = ppk.info(path.read_bytes())
    assert meta["type"] == typ and meta["encrypted"] == bool(pw) and meta["fingerprint"].startswith("SHA256:")


@need_puttygen
def test_damaged_and_foreign_files(tmp_path):
    path, _ = _gen(tmp_path, "k", "-t", "ed25519")
    text = path.read_text().replace("Private-MAC: ", "Private-MAC: 00")
    with pytest.raises(ppk.PPKError, match="damaged"):
        ppk.load(text[:-1] + "\n")
    with pytest.raises(ppk.PPKError, match="not a private key"):
        ppk.info(b"hello world")
    pem = tmp_path / "ec2.pem"
    subprocess.run(["ssh-keygen", "-q", "-t", "rsa", "-b", "2048", "-m", "PEM", "-N", "", "-f", str(pem)], check=True)
    meta = ppk.info(pem.read_bytes())                          # the .pem an EC2 key pair downloads
    assert meta["format"] == "OpenSSH / PEM" and meta["type"] == "ssh-rsa" and not meta["encrypted"]


@need_puttygen
def test_key_import_endpoint(tmp_path):
    from aiohttp import FormData
    from aiohttp.test_utils import TestClient, TestServer

    from dvsynq.server import App, build_app
    store = Store(tmp_path / "data")
    path, _ = _gen(tmp_path, "my ec2 key", "-t", "ed25519")

    async def go():
        core = App(store)
        async with TestClient(TestServer(build_app(core))) as cl:
            await cl.get(f"/?t={core.token}")
            fd = FormData(); fd.add_field("file", path.read_bytes(), filename="my ec2 key.ppk")
            r = await (await cl.post("/api/keys", data=fd)).json()
            assert r["path"].endswith("my ec2 key.ppk") and r["type"] == "ssh-ed25519" and "PRIVATE" not in str(r)
            assert (store.root / "keys" / "my ec2 key.ppk").read_bytes() == path.read_bytes()
            fd = FormData(); fd.add_field("file", b"not a key", filename="notes.txt")
            bad = await cl.post("/api/keys", data=fd)
            assert bad.status == 400 and "not a private key" in (await bad.json())["error"]
    asyncio.run(go())
