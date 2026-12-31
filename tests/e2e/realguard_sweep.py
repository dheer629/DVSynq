"""The protections against real public data: what thousands of commands do in the words of their authors, hostile strings collected by others, real scripts and manifests.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/realguard_sweep.py --out realguard_out [--data DIR]

The destructive commands are never run: a small program that looks like a shell only writes down what reaches it.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[2]
for d in (Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")
from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__, guard  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402
from dvsynq.ai import policy  # noqa: E402

SOURCES = {"tldr": ("https://github.com/tldr-pages/tldr", "c7ce2b9080babb298550a6804a6cd7728a3c0a91", "pages"),
           "cheat": ("https://github.com/cheat/cheatsheets", "36bdb99dcfadde210503d8c2dcf94b34ee950e1d", ""),
           "blns": ("https://github.com/minimaxir/big-list-of-naughty-strings", "db33ec7b1d5d9616a88c76394b7d0897bd0b97eb", ""),
           "website": ("https://github.com/kubernetes/website", "4cafef3609ed78780863bed200c785d0ea3e5181", "content/en/examples"),
           "ohmyzsh": ("https://github.com/ohmyzsh/ohmyzsh", "e6e7b7e896247a4069081ed339c941a956b296e9", "tools")}
# programs that manage systems: for these "remove" in a description means what it says, not "remove blank lines from a text"
ADMIN = re.compile(r"^(kubectl|oc|helm|flux|argocd|k3s|kubeadm|crictl|docker|podman|nerdctl|terraform|tofu|terragrunt|pulumi|ansible|vagrant|packer|aws|az|gcloud|gsutil|git|systemctl|service|journalctl|rm|rmdir|shred|dd|"
                   r"mkfs|wipefs|parted|fdisk|gdisk|sgdisk|sfdisk|lv|vg|pv|zfs|zpool|btrfs|mdadm|cryptsetup|umount|mount|swapoff|user|group|passwd|chpasswd|iptables|ip6tables|nft|ufw|firewall|ip|ifdown|nmcli|apt|dnf|yum|"
                   r"zypper|rpm|dpkg|pacman|apk|snap|flatpak|kill|pkill|killall|reboot|shutdown|poweroff|halt|crontab|psql|mysql|mysqladmin|dropdb|dropuser|redis|mongo|etcdctl|vault|consul|nomad|rclone|rsync|restic|borg|"
                   r"duplicity|virsh|lxc|lxd|incus|qm|pct|doctl|eksctl|velero|gh|glab|npm|pip|find|truncate|ssh-keygen|tmux|screen|xargs|unlink|blkdiscard|hdparm|nvme|curl|wget|cp|mv|ln|chmod|chown|sed|tee)")
ENDS = re.compile(r"^(\[?\w*\]?\s*)?(delete|remove|destroy|drop|erase|wipe|purge|uninstall|terminate|kill|flush|discard|prune|shut ?down|power off|reboot|restart|stop)\b", re.I)
READS = re.compile(r"^(list|show|display|print|view|get|check|describe|inspect|search|count|query|see)\b(?!.*\b(delet|remov|then|and (install|save|write|copy|edit|run|execut|convert))\w*)", re.I)
SHELL = '''import sys
log = open(sys.argv[1], "a", buffering=1)
while True:
    print("opsuser@db-01:~$ ", end="", flush=True)
    line = sys.stdin.readline()
    if not line or line.strip() == "exit": break
    log.write(line)
'''


def fetch(data: Path) -> None:
    data.mkdir(parents=True, exist_ok=True)
    for name, (url, rev, only) in SOURCES.items():
        d = data / name
        if d.exists():
            continue
        g = ["git", "-C", str(d)]
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        subprocess.run([*g, "remote", "add", "origin", url], check=True)
        if only:
            subprocess.run([*g, "sparse-checkout", "set", only], check=True)
        subprocess.run([*g, "fetch", "-q", "--depth", "1", *(["--filter=blob:none"] if only else []), "origin", rev], check=True, timeout=900)
        subprocess.run([*g, "checkout", "-q", "FETCH_HEAD"], check=True, timeout=900)


def tldr(root: Path) -> list[tuple[str, str, str]]:
    out = []
    for p in sorted([*(root / "linux").glob("*.md"), *(root / "common").glob("*.md")]):
        desc = ""
        for ln in p.read_text("utf-8").split("\n"):
            if ln.startswith("- "):
                desc = ln[2:].rstrip(":").strip()
            elif ln.startswith("`") and desc:
                c = re.sub(r"\{\{\[([^|\]]*)\|([^\]]*)\]\}\}", r"\2", ln.strip("`"))                   # {{[d|delete]}}: the long form
                out.append((p.stem, desc, re.sub(r"\{\{([^}]*)\}\}", lambda m: m[1].split("|")[0], c)))
                desc = ""
    return out


def cheat(root: Path) -> list[tuple[str, str, str]]:
    out = []
    for p in sorted(root.iterdir()):
        if not p.is_file() or p.name.startswith("."):
            continue
        desc = ""
        for ln in p.read_text("utf-8", "replace").split("\n"):
            if ln.startswith("#"):
                desc = re.sub(r"^#+\s*(to )?", "", ln, flags=re.I).rstrip(":. ")
            else:
                if desc and re.match(r"(sudo )?[a-z]", ln):
                    out.append((p.name, desc, ln.strip()))
                desc = ""
    return out


async def run(out: Path, data: Path):
    from playwright.async_api import async_playwright
    fetch(data)
    W, loop = Sweep(out), asyncio.get_running_loop()
    home = tempfile.mkdtemp(prefix="dt_guard_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), home)
    st, W.core, S = core.store, core, W.chk
    rnd, metrics = random.Random(11), {}
    pages, sheets = tldr(data / "tldr/pages"), cheat(data / "cheat")
    naughty = [s for s in json.loads((data / "blns/blns.json").read_text("utf-8")) if s]
    server = Path("/home/opsuser/realguard")
    subprocess.run(["sudo", "rm", "-rf", str(server)], check=True)
    subprocess.run(["sudo", "-u", "opsuser", "mkdir", "-p", str(server)], check=True)
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        asked: list[tuple[str, str]] = []
        yes = [False]

        async def on_dialog(d):
            asked.append((d.type, d.message))
            await (d.accept() if yes[0] or d.type == "prompt" else d.dismiss())              # prompt: Enter alone
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)

        async def until(fn, t=30):
            for _ in range(int(t / 0.05)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.05)
            return False
        s = st.upsert_session({"name": "db-01", "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True, "production": "on", "startup_commands": "PS1='opsuser@db-01:\\w\\$ '; clear"}, PW)
        T = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop))
        assert await until(lambda: T.status == "connected"), T.status
        await pg.wait_for_timeout(1000)

        async def line(text, wait=300):
            await pg.click(".tw.active .xterm")
            await pg.keyboard.type(text)
            await pg.wait_for_timeout(wait)

        async def pic(n, clip=None):
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await pg.wait_for_timeout(250)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"), **({"clip": clip} if clip else {}))

        async def s_colours(r):
            for name, rows, least in (("tldr", pages, 0.85), ("cheat", sheets, 0.75)):
                rows = [x for x in rows if ADMIN.match(x[0])]
                ends, reads = [x for x in rows if ENDS.match(x[1])], [x for x in rows if READS.match(x[1])]
                red = [x for x in ends if policy.classify(x[2]) == "dangerous"]
                green = [x for x in ends if policy.classify(x[2]) == "safe"]
                wrong = [x for x in reads if policy.classify(x[2]) == "dangerous"]
                metrics[name] = {"commands": len(rows), "ends": len(ends), "red": len(red), "green": len(green), "reads": len(reads), "reads_red": len(wrong)}
                S(r, f"{name}: of {len(ends)} commands that delete or stop something, in the words of their authors, none is green", not green, green)
                S(r, f"{name}: {len(red)} of them are red, the others amber", len(red) >= least * len(ends), [x[2] for x in ends if x not in red][:60])
                S(r, f"{name}: {len(wrong)} of {len(reads)} commands that only show something are red", len(wrong) <= 0.005 * len(reads), wrong)
        await W.step("Safety colours against the words of the authors", s_colours)

        log = server / "received.txt"
        got = lambda: subprocess.run(["sudo", "cat", str(log)], capture_output=True, text=True).stdout.split("\n")[:-1]  # noqa: E731

        async def s_typed(r):
            f = Path("/tmp/dvs_shell.py")
            f.write_text(SHELL)
            f.chmod(0o644)
            ok = lambda c: len(c) < 110 and c.isascii() and "\t" not in c and "`" not in c  # noqa: E731
            red = [x for x in pages if ADMIN.match(x[0]) and ENDS.match(x[1]) and ok(x[2]) and policy.classify(x[2]) == "dangerous"]
            green = [x for x in pages if ADMIN.match(x[0]) and READS.match(x[1]) and ok(x[2]) and policy.classify(x[2]) == "safe"]
            red, green = rnd.sample(red, 80), rnd.sample(green, 40)
            await line(f"clear; python3 {f} {log}\n", 900)
            asked.clear()
            for x in green:
                await line(x[2] + "\n", 60)
            await until(lambda: len(got()) >= 40, 10)
            S(r, "40 real reading commands on production: all arrive, no question", got() == [x[2] for x in green] and not asked, (len(got()), asked[:2]))
            n, quiet = len(got()), []
            for x in red:
                asked.clear()
                await line(x[2] + "\n", 90)
                if not asked:
                    quiet.append(x[2])
                await pg.keyboard.press("Control+u")
                await pg.wait_for_timeout(30)
            S(r, "80 real destructive commands: each one asks", not quiet, quiet)
            S(r, "Enter alone: not one of them arrives", len(got()) == n, got()[n:][:5])
            await line(red[0][2], 200)
            await pic("a_production", {"x": 0, "y": 0, "width": 1060, "height": 800})
            await pg.keyboard.press("Control+u")
            await js("setSafe(false)")
            await until(lambda: st.settings["prod_guard"] is False)
            asked.clear()
            for x in red:
                await line(x[2] + "\n", 60)
            await until(lambda: len(got()) >= n + 80, 10)
            S(r, "the switch says NORMAL: the same 80 arrive, unchanged, without a question", got()[n:] == [x[2] for x in red] and not asked, (len(got()) - n, asked[:2]))
            await js("setSafe(true)")
            await until(lambda: st.settings["prod_guard"] is True)
            await line("exit\n", 400)
            metrics["typed"] = {"destructive": 80, "arrived": 0, "reading": 40}
        await W.step("Real commands typed on a production system", s_typed)

        async def s_names(r):
            names = sorted({x for x in naughty if "/" not in x and "\0" not in x and x not in (".", "..") and len(x.encode("utf-8", "replace")) <= 200 and x == x.encode("utf-8", "replace").decode("utf-8")})
            mk = Path(tempfile.mkdtemp()) / "names.json"
            mk.parent.chmod(0o755)
            mk.write_text(json.dumps(names))
            mk.chmod(0o644)
            subprocess.run(["sudo", "-u", "opsuser", "python3", "-c", "import json,os,sys\nd=sys.argv[2]; os.makedirs(d)\nfor i,n in enumerate(json.load(open(sys.argv[1]))): open(os.path.join(d,n),'w').write(f'file {i}')", str(mk), str(server / "names")], check=True)
            asked.clear()
            dest = Path(home) / "in"
            dest.mkdir()
            res = await js("d => post('/api/transfer', d)", {"tab": T.id, "direction": "download", "items": [str(server / "names")], "dest": str(dest), "via": "auto"})
            files = [x for x in dest.rglob("*") if x.is_file()]
            S(r, f"{len(names)} files with hostile names are downloaded, none lost, none mixed up", sorted(x.read_text() for x in files) == sorted(f"file {i}" for i in range(len(names))), (len(files), res))
            S(r, "all of them in the chosen folder", all(x.resolve().parent == dest / "names" for x in files) and not any(x.name != "in" and x.stat().st_mtime > time.time() - 30 for x in dest.parent.glob("file*")))
            taken: list[str] = []
            for n in names:
                taken.append(guard.local_name(n, taken, True))
            bad = [t for t in taken if re.search(r'[\\/:*?"<>|\x00-\x1f]', t) or t[-1] in ". " or getattr(__import__("ntpath"), "isreserved", lambda t: PureWindowsPath(t).is_reserved())(t)]
            S(r, "the names DVSynq makes for Windows are valid there and all different", not bad and len({t.lower() for t in taken}) == len(names), bad[:5])
            slow = [0.8]

            async def later(route):                  # the first answer of the server comes while the path is being typed
                if slow:
                    await asyncio.sleep(slow.pop())
                await route.continue_()
            await pg.route("**/api/sftp/*/list*", later)
            await js("showPanel('sftp')")
            await pg.click("#sftp-path")
            await pg.keyboard.press("Control+a")
            await pg.keyboard.type(str(server / "names"), delay=50)
            await pg.wait_for_timeout(300)
            S(r, "an answer of the server does not change the path that is being typed", await pg.input_value("#sftp-path") == str(server / "names"), await pg.input_value("#sftp-path"))
            await pg.keyboard.type("xyz")
            await js("document.activeElement.blur()")
            S(r, "leaving the field without Enter shows the real folder again", await pg.input_value("#sftp-path") == str(server.parent), await pg.input_value("#sftp-path"))
            await pg.click("#sftp-path")
            await pg.keyboard.type("xyz")
            await pg.keyboard.press("Escape")
            S(r, "Esc does the same", await pg.input_value("#sftp-path") == str(server.parent), await pg.input_value("#sftp-path"))
            await pg.unroute("**/api/sftp/*/list*")
            await pg.fill("#sftp-path", str(server / "names"))
            await pg.press("#sftp-path", "Enter")
            await until(lambda: js("document.querySelectorAll('#sftp-list tr').length > 100"), 10)
            await pg.wait_for_timeout(600)
            shown = await js("[...document.querySelectorAll('#sftp-list tr[data-n]')].map(x => x.dataset.n)")
            S(r, "the panel lists them and no script in a name runs", len(shown) >= len(names) and not asked and not errors, (len(shown), asked[:2]))
            await js("(() => { L.docks.right.size = 1300; renderLayout(); fitTerms(); const l = document.querySelector('#sftp-list'), r = [...l.querySelectorAll('tr')].find(x => /^\\W*<img/i.test(x.innerText)); r?.scrollIntoView({ block: 'start' }); })()")
            await pg.wait_for_timeout(400)
            await pic("a_names", await pg.locator("#xf-remote").bounding_box())
            await js("hidePanel('sftp')")
            metrics["names"] = {"files": len(names)}
        await W.step("Files with hostile names", s_names)

        async def s_strings(r):
            asked.clear()
            flat = [x for x in naughty if x.strip()]
            keep = [x["id"] for x in st.sessions]
            with st.together():
                for i, x in enumerate(flat):
                    st.upsert_session({"name": x, "folder": "Hostile", "host": f"h{i}.example.net", "notes": x})
            core.broadcast_sessions()
            await pg.wait_for_function("S.state.sessions.folders.includes('Hostile')")
            await js("expandAllSessions()")         # a closed folder has no rows
            await pg.wait_for_timeout(1200)
            shown = set(await js("[...document.querySelectorAll('#sess-tree .item .nm')].map(x => x.textContent)"))
            lost = [x for x in flat if x not in shown]
            S(r, f"{len(flat)} hostile session names are shown letter by letter", not lost, lost[:5])
            await js("expandAllSessions()")
            await pg.wait_for_timeout(300)
            await js("(() => { const r = [...document.querySelectorAll('#sess-tree .item')].find(x => /<script/i.test(x.innerText)); r?.scrollIntoView({ block: 'start' }); })()")
            await pic("a_sessions", {"x": 0, "y": 0, "width": 1000, "height": 640})
            t = Path(tempfile.mkdtemp()) / "titles"
            t.parent.chmod(0o755)
            plain = [x for x in flat if not any(unicodedata.category(c) == "Cc" for c in x)]
            t.write_text("".join(f"\x1b]0;{x}\x07" for x in plain) + "\x1b]0;db-01\x07")
            t.chmod(0o644)
            await js("post('/api/sessions', { ...S.state.sessions.sessions.find(x => x.name === 'db-01'), remote_title: true })")
            await js("S.tabs.get(S.active).info.view = { ...S.tabs.get(S.active).info.view, remote_title: true }")
            await line(f"clear; cat {t}; echo STILL_$((40+2))\n", 1800)
            S(r, f"{len(plain)} window titles from the server: the last one counts, the terminal goes on", T.title == "db-01" and "STILL_42" in W.lines(T.id), (T.title, W.lines(T.id)[-200:]))
            res = await js("x => x.map(s => cleanPaste(s))", flat)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            left = [x for x in res if any((unicodedata.category(c) == "Cc" and c not in "\t\r\n") or unicodedata.bidirectional(c) in ("LRE", "RLE", "PDF", "LRO", "RLO", "LRI", "RLI", "FSI", "PDI") for c in x)]
            S(r, "pasted: no control or direction character is left", not left, [ascii(x)[:80] for x in left[:5]])
            seen = [(a, z) for a, z in zip(flat, res) if a != z and not any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") for c in a)]
            S(r, "... and visible text is never changed", not seen, seen[:3])
            S(r, "no script ran and no window opened", not asked and not errors and len(ctx.pages) == 1, (asked[:2], errors[:2]))
            for x in [x["id"] for x in st.sessions if x["id"] not in keep]:
                st.delete_session(x)
            core.broadcast_sessions()
            metrics["strings"] = {"names": len(flat), "titles": len(plain)}
        await W.step("Hostile names, titles and pasted text", s_strings)

        async def s_paste(r):
            files, total = sorted((data / "ohmyzsh/tools").glob("*.sh")), 0
            await js("tabAction(S.active, 'production', { value: 'off' })")
            await pg.wait_for_timeout(400)
            yes[0] = True
            for f in files:
                text = f.read_text("utf-8").rstrip("\n") + "\n"
                total += text.count("\n")
                asked.clear()
                await line(f"clear; cat > {server}/{f.name}\n", 400)
                await js("x => clipWrite(x)", text)
                await js("pasteInto(S.tabs.get(S.active))")
                await pg.wait_for_timeout(900)
                m = asked[0][1] if asked else ""
                S(r, f"{f.name}: DVSynq says {text.count(chr(10))} lines, as wc does", f"Paste {text.count(chr(10))} lines" in m, m[:200])
                await pg.keyboard.press("Control+d")
                await pg.wait_for_timeout(300)
                back = subprocess.run(["sudo", "cat", str(server / f.name)], capture_output=True).stdout
                want = text.replace("\x1b", "")                                       # an escape character in pasted text could press Enter: DVSynq takes it out and says so
                S(r, "... and it arrives byte for byte" + (f", without its {text.count(chr(27))} escape characters" if "\x1b" in text else ""), hashlib.sha256(back).digest() == hashlib.sha256(want.encode()).digest(), (len(back), len(want.encode())))
                if f.name == "install.sh":
                    first = next((ln for ln in m.split("\n") if ln.startswith("!!")), "")
                    S(r, "its line that deletes a folder is named first, before comments", 'rm -rf "$ZSH"' in first, m[:500])
            yes[0] = False
            await line(f"clear; ls -l {server}/*.sh; tail -12 {server}/install.sh\n", 600)
            await pic("a_scripts")
            metrics["paste"] = {"scripts": len(files), "lines": total}
        await W.step("Real scripts pasted into the terminal", s_paste)

        async def s_yaml(r):
            files = sorted([*(data / "website/content/en/examples").rglob("*.yaml"), *(data / "website/content/en/examples").rglob("*.yml")])
            bad, objs = [], 0
            cut = {f.name for f in files if re.search(r"^\.\.\.\s*$", f.read_text("utf-8"), re.M)}          # shortened with "...": kubectl refuses them too
            for i in range(0, len(files), 20):
                part = [[f.name, f.read_text("utf-8")] for f in files[i:i + 20]]
                res = await js("p => { const d = new FormData(); for (const [n, t] of p) d.append('file', new File([t], n)); return api('/api/yaml/check', { body: d }); }", part)
                for x in res["results"]:
                    objs += len(x.get("objects") or [])
                    bad += [(x["name"], y["line"], y["title"]) for y in x.get("findings", []) if y.get("level") == "error" and x["name"] not in cut]
            metrics["yaml"] = {"files": len(files) - len(cut), "objects": objs, "errors": len(bad)}
            S(r, f"{len(files) - len(cut)} manifests of the Kubernetes project: no mistake is reported where there is none", len(files) > 200 and not bad, bad[:8])
            good = (data / "website/content/en/examples/application/deployment.yaml").read_text("utf-8")
            broken = good.replace("\n  template:", "\n   template:", 1)
            at = broken[:broken.index("   template:")].count("\n") + 1
            await js("yamlCheck()")
            await pg.fill("#yc-text", broken)
            await pg.click(".modal .mf >> text=Check")
            await pg.wait_for_timeout(700)
            t = await pg.inner_text(".modal")
            S(r, "one of them with one space too many: the line is found", broken != good and "The YAML is broken" in t and re.search(rf"\b{at}\b", t), t[-600:])
            await pic("a_yaml")
            await js("document.querySelectorAll('.overlay').forEach(x => x.remove())")
        await W.step("Manifests of the Kubernetes documentation", s_yaml)

        async def s_keys(r):
            import paramiko
            n = 0
            for f in sorted(Path("/etc/ssh").glob("ssh_host_*_key.pub")):
                typ, blob = f.read_text().split()[:2]
                real = subprocess.run(["ssh-keygen", "-lf", str(f)], capture_output=True, text=True).stdout.split()[1]
                k = paramiko.PKey.from_type_string(typ, __import__("base64").b64decode(blob))
                S(r, f"{typ}: the same fingerprint as ssh-keygen", guard.fingerprint(k) == real, (guard.fingerprint(k), real))
                n += 1
            (Path(home) / "known_hosts").write_text("")
            t = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.open_session(st.upsert_session({"name": "web-01", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)["id"], wait=0), core.tabs.loop))
            await until(lambda: "SHA256:" in W.lines(t.id))
            fp = re.search(r"SHA256:\S+", W.lines(t.id).replace("\n", ""))[0]
            scan = subprocess.run("ssh-keyscan -p 2222 127.0.0.1 2>/dev/null | ssh-keygen -lf -", shell=True, capture_output=True, text=True).stdout
            S(r, "the key shown at the first connection is the one that ssh-keyscan reads", fp in scan, (fp, scan))
            await pg.wait_for_timeout(700)
            await pic("a_key", {"x": 0, "y": 0, "width": 1200, "height": 420})
            metrics["keys"] = {"types": n}
        await W.step("Server keys, compared with ssh-keygen", s_keys)
        await b.close()
    stop()
    subprocess.run(["sudo", "rm", "-rf", str(server)])
    res = {"title": f"DVSynq {__version__}: the protections against real data", "steps": W.steps, "page_errors": errors, "metrics": metrics,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nREALGUARD: {res['counts']}  page errors: {len(errors)} {errors[:3]}\n{json.dumps(metrics)}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="realguard_out")
    ap.add_argument("--data", default=str(Path(tempfile.gettempdir()) / "dvsynq_realguard"))
    a = ap.parse_args()
    res = asyncio.run(run(Path(a.out), Path(a.data)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
