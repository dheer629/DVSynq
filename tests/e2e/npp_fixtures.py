"""'Normal Notepad++ files': the plain-text files ops people keep in Notepad++, in every encoding and line ending
Notepad++ can save, odd extensions / no extension, plus corner cases. Each entry: (file name, bytes, needle that
must be searchable, expected decoded fragment)."""
from __future__ import annotations

import json
from pathlib import Path

TEXT = ("ALPHA k8s1 handover - shift notes\n"
        "Restart sec-access-mgmt only after draining sessions: kubectl --context alpha9-11-k8s1-oidc -n alpha9-prod-app-1131 rollout restart deploy/app-sec-access-mgmt\n"
        "Cost centre budget €1200 — owner’s “approval” required\n")


def corpus() -> list[tuple[str, bytes, str, str]]:
    c = []
    u = TEXT
    # --- every Notepad++ Encoding menu option
    c.append(("npp_utf8.txt", u.encode("utf-8"), "pinguin-utf8", "€1200"))
    c.append(("npp_utf8_bom.txt", b"\xef\xbb\xbf" + u.encode("utf-8"), "pinguin-utf8bom", "“approval”"))
    c.append(("npp_ansi_cp1252.txt", u.encode("cp1252"), "pinguin-ansi", "€1200 — owner’s “approval”"))
    c.append(("npp_ucs2_le_bom.txt", b"\xff\xfe" + u.encode("utf-16-le"), "pinguin-ucs2le", "€1200"))
    c.append(("npp_ucs2_be_bom.txt", b"\xfe\xff" + u.encode("utf-16-be"), "pinguin-ucs2be", "€1200"))
    c.append(("npp_utf16le_nobom.txt", u.encode("utf-16-le"), "pinguin-u16nobom", "€1200"))
    # --- every EOL (Edit > EOL Conversion)
    c.append(("eol_windows_crlf.txt", u.replace("\n", "\r\n").encode(), "pinguin-crlf", "rollout restart"))
    c.append(("eol_unix_lf.txt", u.encode(), "pinguin-lf", "rollout restart"))
    c.append(("eol_old_mac_cr.txt", u.replace("\n", "\r").encode(), "pinguin-cr", "rollout restart"))
    l1, l2, l3 = u.splitlines()
    c.append(("eol_mixed.txt", f"{l1}\r\n{l2}\r{l3}\n".encode(), "pinguin-mixed", "rollout restart"))   # CRLF + CR + LF
    # --- extensions people save from Notepad++
    for name in ("sshd_config.bak", "hosts", "server.cfg", "nginx.conf", "app.log.1", "job.out", "readme.nfo", "notes.text", "kube.config"):
        tag = "pinguin-" + name.replace(".", "-")
        c.append((name, u.encode(), tag, "rollout restart"))
    # --- content corner cases
    c.append(("unicode_hindi_emoji.txt", "पुनः आरंभ: सत्र समाप्त करें 🚀 sec-access-mgmt\n".encode("utf-8"), "pinguin-hindi", "पुनः आरंभ"))
    c.append(("tabs_and_long_paths.tsv", "pod\tns\tstatus\napp-gen-0\tsite9-prod-app-1131\tCrashLoopBackOff\n".encode(), "pinguin-tsv", "CrashLoopBackOff"))
    big = {"items": [{"name": f"svc-{i}", "port": 8000 + i, "note": "x" * 40} for i in range(60000)]}
    big["items"][45678]["note"] = "zeppelin-needle in the middle of a minified single line"
    c.append(("minified_one_line.json", json.dumps(big, separators=(",", ":")).encode(), "pinguin-json", "zeppelin-needle"))
    return c


def add_needles(c):
    """Every file gets its own unique, searchable needle line (prepended so the file content stays realistic)."""
    out = []
    for name, data, needle, frag in c:
        if name.startswith("npp_ucs2_le") or name.startswith("npp_utf16le"):
            data = data[:2] + f"{needle}\n".encode("utf-16-le") + data[2:] if data[:2] == b"\xff\xfe" else f"{needle}\n".encode("utf-16-le") + data
        elif name.startswith("npp_ucs2_be"):
            data = data[:2] + f"{needle}\n".encode("utf-16-be") + data[2:]
        elif name == "npp_utf8_bom.txt":
            data = data[:3] + f"{needle}\n".encode() + data[3:]
        elif name.endswith(".json"):
            pass
        elif name == "eol_old_mac_cr.txt":
            data = f"{needle}\r".encode() + data
        else:
            data = f"{needle}\n".encode() + data
        out.append((name, data, needle, frag))
    return out


EDGE = {
    "empty.txt": b"",
    "whitespace_only.txt": b"   \r\n\t\r\n",
    "renamed_binary.txt": bytes(range(256)) * 40,         # an .exe/.zip someone renamed to .txt
    "nul_padded.log": b"real log line pinguin-nul\x00\x00\x00 continues here\n",
}


def write(out: Path) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for name, data, _, _ in add_needles(corpus()):
        (out / name).write_bytes(data)
        res[name] = out / name
    for name, data in EDGE.items():
        (out / name).write_bytes(data)
        res[name] = out / name
    return res
