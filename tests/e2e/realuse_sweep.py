"""Real programs, shells, repositories and documents through the real window. The answer always comes from another program.

    sudo apt-get install zsh vim nano less mc tmux git
    python tests/e2e/realuse_sweep.py --out realuse_out [--data DIR]

Fetched at fixed versions, not part of this repository: ohmyzsh/ohmyzsh, kubernetes/website, prometheus-operator/runbooks, tldr-pages/tldr.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")
from hold import held  # noqa: E402
from ui_sweep import PW, Sweep  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

SOURCES = {"ohmyzsh": ("https://github.com/ohmyzsh/ohmyzsh", "e6e7b7e896247a4069081ed339c941a956b296e9", None, 1),
           "website": ("https://github.com/kubernetes/website", "4cafef3609ed78780863bed200c785d0ea3e5181", "content/en/docs", 1),
           "runbooks": ("https://github.com/prometheus-operator/runbooks", "a685d14cf5128bb30e2bf935c3983decd772d885", None, 1),
           "tldrh": ("https://github.com/tldr-pages/tldr", "c7ce2b9080babb298550a6804a6cd7728a3c0a91", None, 400)}
USER, HOME = "opsuser", Path("/home/opsuser/realuse")


def fetch(data: Path) -> None:
    data.mkdir(parents=True, exist_ok=True)
    for name, (url, rev, only, depth) in SOURCES.items():
        d = data / name
        if d.exists():
            continue
        g = ["git", "-C", str(d)]
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        subprocess.run([*g, "remote", "add", "origin", url], check=True)
        if only:
            subprocess.run([*g, "sparse-checkout", "set", only], check=True)
        subprocess.run([*g, "fetch", "-q", "--depth", str(depth), *(["--filter=blob:none"] if only else []), "origin", rev], check=True, timeout=900)
        subprocess.run([*g, "checkout", "-q", "FETCH_HEAD"], check=True, timeout=900)


def ops(cmd: str, **kw):
    return subprocess.run(["sudo", "-u", USER, "bash", "-c", cmd], capture_output=True, text=True, errors="replace", **kw)


def sums(folder: Path) -> dict:
    out = subprocess.run(["sudo", "bash", "-c", f"cd {folder} && find . -type f -print0 | xargs -0 sha256sum"], capture_output=True, text=True).stdout
    return {l[66:]: l[:64] for l in out.splitlines()}


async def run(out: Path, data: Path):
    from playwright.async_api import async_playwright
    fetch(data)
    W, loop = Sweep(out), asyncio.get_running_loop()
    root = Path(tempfile.mkdtemp(prefix="dt_use_"))
    docs = data / "website/content/en/docs"
    pages = sorted(docs.rglob("*.md"))
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(root))
    st, W.core, S = core.store, core, W.chk
    subprocess.run(["sudo", "rm", "-rf", str(HOME)], check=True)
    ops(f"mkdir -p {HOME}/shop && cd {HOME}/shop && git init -q && git checkout -q -b feature/cart && git -c user.name=t -c user.email=t@example.net commit -q --allow-empty -m first && echo x > new")
    subprocess.run(["sudo", "cp", "-r", str(data / "ohmyzsh"), str(HOME / "omz")], check=True)
    subprocess.run(["sudo", "chown", "-R", USER, str(HOME / "omz")], check=True)
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        W.pg = pg = await (await held(await b.new_context(viewport={"width": 1600, "height": 940}))).new_page()
        js, errors = pg.evaluate, []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        s = st.upsert_session({"name": "LONDON", "host": "127.0.0.1", "port": 2222, "username": USER, "auth": "password", "save_password": True}, PW)
        T = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop))

        async def until(fn, t=30):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False
        assert await until(lambda: T.status == "connected"), T.status
        await pg.wait_for_timeout(1000)

        async def pic(n):
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def type_(text, wait=0.5):
            await pg.click(".tw.active .xterm")
            await pg.keyboard.type(text)
            await pg.wait_for_timeout(int(wait * 1000))
        host = subprocess.run(["hostname", "-s"], capture_output=True, text=True).stdout.strip()

        async def s_prompts(r):
            themes = sorted(f.name.removesuffix(".zsh-theme") for f in (data / "ohmyzsh/themes").glob("*.zsh-theme"))
            (root / "z").write_text(f"export ZSH={HOME}/omz DISABLE_AUTO_UPDATE=true DISABLE_UPDATE_PROMPT=true ZSH_DISABLE_COMPFIX=true ZSH_COMPDUMP=/tmp/.zcd_ops; plugins=(git); unsetopt PROMPT_SP; ZSH_THEME=$TH; source $ZSH/oh-my-zsh.sh; PROMPT_EOL_MARK=''; precmd_functions+=(dv_ready); dv_ready() {{ print -Pn '\\e]2;READY\\a' }}\n")
            ops(f"mkdir -p {HOME}/zd")
            subprocess.run(["sudo", "install", "-o", USER, str(root / "z"), str(HOME / "zd/.zshrc")], check=True)
            (root / "ze").write_text("skip_global_compinit=1\n")          # else zsh asks about folders that others may write to, as on GitHub's machines
            subprocess.run(["sudo", "install", "-o", USER, str(root / "ze"), str(HOME / "zd/.zshenv")], check=True)
            await type_(f"cd {HOME}/shop; clear\n")
            shown, wrong, full, mixed, known = {"who": 0, "git": 0, "dir": 0}, [], [], [], 0
            for th in themes:
                n = T.bytes_in
                await type_(f"clear; TH={th} ZDOTDIR={HOME}/zd zsh -i\n", 0.2)
                last = -1
                for _ in range(60):                       # until the output rests
                    await pg.wait_for_timeout(120)
                    if T.bytes_in == last and T.bytes_in > n + 60:
                        break
                    last = T.bytes_in
                await pg.wait_for_timeout(250)
                w = await js("(() => { const t = S.tabs.get(S.active), p = splitPrompt(cursorLine(t).text); return { line: cursorLine(t).text, head: p?.head ?? null, ...(p ? readPrompt(p.head) : {}) }; })()")
                if w["head"] is not None:
                    d, u, h, g = w.get("dir") or "", w.get("user") or "", w.get("host") or "", w.get("git") or ""
                    real = str(HOME / "shop")
                    ok_dir = d in ("", "shop", "~/realuse/shop", real, "realuse/shop", "~/realuse/shop/", "shop/", "~/r/shop")
                    if (u and u != USER) or (h and h not in (host, host + ".")) or not ok_dir or (g and g != "feature/cart") or w["root"]:
                        wrong.append((th, w))
                    shown["who"] += bool(u)
                    shown["dir"] += bool(d)
                    shown["git"] += bool(g)
                    full.append(th)
                if th in ("robbyrussell", "agnoster", "bira"):
                    await pg.wait_for_timeout(1100)
                    await pic("a_" + th)
                await js("S.tabs.get(S.active).run = S.tabs.get(S.active).done = null")
                await pg.keyboard.type("test -n shop\n")
                await pg.wait_for_timeout(200)
                c = await js("(S.tabs.get(S.active).run || S.tabs.get(S.active).done)?.cmd ?? null")
                known += c is not None
                if c not in (None, "test -n shop"):
                    mixed.append((th, c))
                await type_("exit\n", 0.25)
            r["themes"] = {"all": len(themes), "prompt": len(full), "command": known, **shown, "not": [t for t in themes if t not in full]}
            print("   ", json.dumps(r["themes"])[:1500])
            S(r, f"{len(themes)} real zsh themes: the prompt is found in {len(full)}, user in {shown['who']}, folder in {shown['dir']}, branch in {shown['git']}", len(themes) > 130, None)
            S(r, f"the typed command is read right in all {known}, never mixed with the prompt or text on its right", not mixed and known >= 90, mixed[:12])
            S(r, "never a wrong user, host, folder, branch or ROOT", not wrong, wrong[:12])
        await W.step("Prompts of all Oh My Zsh themes in a real repository", s_prompts)

        async def s_codes(r):
            line = await js("DECK.find(d => d.title.startsWith('Show exit codes')).cmd")
            await type_("clear; cd\n")
            await type_(line + "\n")
            cases = ["ls /home/opsuser/realuse", "ls /nope", "grep -q root /etc/passwd", "grep -q nobodyhere /etc/passwd", "grep x /nope", "false", "test -d /etc", "test -d /nope", "sh -c 'exit 42'", "nosuchprogram", "/etc/passwd", "timeout 1 sleep 5", "sh -c 'kill -9 $$'",
                     "sh -c 'kill -TERM $$'", "git -C /nope status", "ssh -o BatchMode=yes -p 1 127.0.0.1", "curl -s http://127.0.0.1:1/", "tar tf /nope", "find /nope", "cat /etc/shadow", "ls / | grep nothing", "cd /nope", "sed -n 'z' /etc/passwd", "python3 -c 'import nope'", "diff /etc/passwd /etc/group", "awk 'BEGIN{exit 3}'"]
            bad = []
            for c in cases:
                want = ops(f"cd; {c}\necho \"RC=$?\"", timeout=20).stdout.rsplit("RC=", 1)[-1].strip()
                await type_(c + "\n", 0.35)
                await until(lambda: js("!S.tabs.get(S.active).run"), 8)
                got = await js("S.tabs.get(S.active).done")
                if not got or str(got["code"]) != want or got["cmd"] != c:
                    bad.append((c, want, got))
                if c == "nosuchprogram":
                    await pg.wait_for_timeout(1000)
                    await pic("a_127")
            S(r, f"{len(cases)} real commands: the same exit code as bash itself reports", not bad, bad)
        await W.step("Exit codes of real commands", s_codes)

        async def s_screens(r):
            big = data / "website/content/en/docs/concepts/workloads/pods/pod-lifecycle.md"
            subprocess.run(["sudo", "install", "-o", USER, str(big), str(HOME / "pod-lifecycle.md")], check=True)
            subprocess.run(["sudo", "install", "-o", USER, str(big.with_name("init-containers.md")), str(HOME / "init-containers.md")], check=True)
            cols, rows = await js("[S.tabs.get(S.active).term.cols, S.tabs.get(S.active).term.rows]")
            f, repo = HOME / "pod-lifecycle.md", HOME / "tldr"
            subprocess.run(["sudo", "cp", "-r", str(data / "tldrh"), str(repo)], check=True)
            subprocess.run(["sudo", "chown", "-R", USER, str(repo)], check=True)
            for name, cmd, keys, end in (              # end: how to leave it
                    ("vim", f"vim -n -u NONE -N +'syntax on' +'set nu ruler' {f}", ["40G", "/probe\n", "zt"], "\x1b:q!\r"), ("vim, two windows", f"vim -n -u NONE -N -O {f} {HOME}/init-containers.md", ["20j"], "\x1b:qa!\r"),
                    ("less", f"less -N {f}", ["/restart\n", "  "], "q"), ("nano", f"nano -I {f}", ["\x16", "\x16"], "\x18"), ("git log as a graph", f"git -C {repo} --no-pager log --graph --oneline --decorate --color=always -n {rows - 4}", [], ""),
                    ("git show with colours", f"git -C {repo} --no-pager log -p --format=%h --color=always -n 1 -- pages/common/git-log.md", [], ""), ("ls in colour", f"ls --color=always -C {HOME}/omz/plugins", [], ""), ("Midnight Commander", f"mc -b -u {HOME}/omz {HOME}/omz/themes", ["\x1b[B", "\x1b[B"], "\x1b[21~\r")):

                async def rests():
                    n = -1
                    while n != T.bytes_in:
                        n = T.bytes_in
                        await pg.wait_for_timeout(700)
                ops("tmux kill-server; true")
                ops(f"cd; tmux -f /dev/null new-session -d -x {cols} -y {rows} 'PS1=PROMPT_ TERM=screen-256color bash --norc'; tmux set -g status off; tmux resize-window -x {cols} -y {rows}; tmux send-keys -l {json.dumps('clear; ' + cmd).replace('$', chr(92) + '$')}; tmux send-keys Enter")
                await type_("PS1=PROMPT_\n", 0.2)
                await type_("clear; " + cmd + "\n", 1.5)
                await rests()
                for k in keys:
                    if k.startswith("\x1b") or ord(k[0]) < 32:
                        core.tabs.loop.call_soon_threadsafe(core.tabs.write, T, k)
                        await pg.wait_for_timeout(200)
                    else:
                        await type_(k, 0.2)
                    subprocess.run(["sudo", "-u", USER, "tmux", "send-keys", "-l", k.replace("\n", "\r")])
                    await pg.wait_for_timeout(200)
                await rests()
                want = [x.rstrip() for x in ops("tmux capture-pane -p").stdout.split("\n")]
                got = await js("(() => { const b = S.tabs.get(S.active).term.buffer.active; return Array.from({ length: S.tabs.get(S.active).term.rows }, (_, i) => b.getLine(b.baseY + i).translateToString(true).trimEnd()); })()")
                want = (want + [""] * rows)[:rows]
                diff = [(i, a, c) for i, (a, c) in enumerate(zip(want, got)) if a != c and "clear;" not in a]
                S(r, f"{name}: the {rows} lines are the same as in tmux", not diff, diff[:4])
                await pic("a_" + re.sub(r"\W+", "_", name))
                if end:
                    core.tabs.loop.call_soon_threadsafe(core.tabs.write, T, end)
                    await pg.wait_for_timeout(500)
            ops("tmux kill-server; true")
        await W.step("Screens of real programs, compared with tmux", s_screens)

        async def s_tree(r):
            local = root / "local"
            shutil.copytree(docs, local / "docs")
            n = len([f for f in local.rglob("*") if f.is_file()])
            ops(f"mkdir -p {HOME}/in")
            await js(f"S.sftp.tab = '{T.id}'; S.sftp.path = '{HOME}/in'; showPanel('sftp'); renderSftp(); renderLocal({json.dumps(str(local))})")
            await pg.wait_for_selector("#lc-list >> text=docs")
            await pg.focus("#xf-local")
            await pg.keyboard.press("Control+a")
            t0 = time.time()
            await pg.click("#xf-upload")
            await pg.wait_for_timeout(1500)
            await pic("a_upload")
            count = lambda d: int(subprocess.run(f"sudo find {d} -type f | wc -l", shell=True, capture_output=True, text=True).stdout)      # noqa: E731
            await until(lambda: count(HOME / "in") >= n, 120)
            await pg.wait_for_timeout(1500)
            took = time.time() - t0
            want = sums(local)
            S(r, f"upload of a real tree with {n} files in {took:.0f} s: every checksum is right", sums(HOME / "in") == want and len(want) == n, (n, len(want)))
            back = root / "back"
            back.mkdir()
            await js(f"renderLocal({json.dumps(str(back))}); renderSftp()")
            await pg.wait_for_selector("#sftp-list >> text=docs")
            await pg.focus("#xf-remote")
            await pg.keyboard.press("Control+a")
            await pg.click("#xf-download")
            await until(lambda: count(back) >= n, 120)
            await pg.wait_for_timeout(2000)
            S(r, "download of the same tree: every checksum is right", sums(back) == want, len(sums(back)))
            S(r, "the terminal and its connection still work", T.status == "connected")
        await W.step("A real documentation tree with many small files, both ways", s_tree)

        async def s_compare(r):
            repo, pairs = data / "tldrh", []
            log = subprocess.run(["git", "-C", str(repo), "log", "--no-merges", "--diff-filter=M", "--name-only", "--format=@%H", "-n", "399"], capture_output=True, text=True).stdout
            rev = ""
            for x in log.splitlines():
                if x.startswith("@"):
                    rev = x[1:]
                elif x.endswith(".md"):
                    pairs.append((rev, x))
            pairs = pairs[:600]
            bad, lines = [], 0
            show = lambda rv, f: subprocess.run(["git", "-C", str(repo), "show", f"{rv}:{f}"], capture_output=True, text=True).stdout      # noqa: E731
            for rv, f in pairs:
                a, c = show(rv + "~1", f), show(rv, f)
                if not a or not c:
                    continue
                stat = subprocess.run(["git", "-C", str(repo), "diff", "--minimal", "--numstat", rv + "~1", rv, "--", f], capture_output=True, text=True).stdout.split()
                g = await js("""([a, b]) => { const A = a.split('\\n'), B = b.split('\\n'), o = diffLines(A, B); let x = 0, y = 0, right = true;
                    for (const [k, i, j] of o) { if (k === '=') { right &&= i === x && j === y && A[i] === B[j]; x++; y++; } else if (k === '-') { right &&= i === x; x++; } else { right &&= i === y; y++; } }
                    return [o.filter(q => q[0] === '+').length, o.filter(q => q[0] === '-').length, right && x === A.length && y === B.length]; }""", [a, c])
                lines += a.count("\n")
                if [g[0], g[1]] != [int(stat[0]), int(stat[1])] or not g[2]:
                    bad.append((f, stat[:2], g))
            S(r, f"{len(pairs)} real changes ({lines} lines): as many lines added and removed as git diff --minimal finds", len(pairs) > 100 and not bad, (len(pairs), bad[:6]))
        await W.step("Compare: real changes, against git", s_compare)

        async def s_docs(r):
            t0 = time.time()
            shutil.copytree(docs, core.kb.user_dir / "k8s", ignore=lambda d, n: [x for x in n if not os.path.isdir(os.path.join(d, x)) and not x.endswith(".md")])
            await loop.run_in_executor(None, core.kb.reindex)
            took = time.time() - t0
            have = {c["doc"] for c in core.kb.chunks if "k8s" in c["doc"]}
            S(r, f"{len(pages)} real pages are read in {took:.1f} s", len(have) >= len(pages) - 25, (len(have), len(pages), dict(list(core.kb.errors.items())[:3])))
            t0 = time.time()
            await loop.run_in_executor(None, core.kb.add_file, "one.md", b"# Zebra crossing\n\nzebra crossing at the shop\n")
            hit = await loop.run_in_executor(None, core.kb.search, "zebra crossing")
            S(r, f"one more document: found after {time.time() - t0:.1f} s", hit and hit[0]["doc"].endswith("one.md") and time.time() - t0 < 6, hit[:1])
            top1 = top3 = n = 0
            missed, slow = [], 0.0
            for f in pages:
                m = re.search(r"^title:\s*[\"']?(.+?)[\"']?\s*$", f.read_text(encoding="utf-8")[:1500], re.M)
                if not m or f.name == "_index.md" or "glossary" in str(f) or "generated" in str(f) or len(m.group(1).split()) < 3 or n >= 300:
                    continue
                n += 1
                t0 = time.time()
                got = [h["doc"] for h in await loop.run_in_executor(None, core.kb.search, m.group(1))]
                slow = max(slow, time.time() - t0)
                top1 += f.name in (got or [""])[0]
                if any(d.endswith(f.name) for d in got[:3]):
                    top3 += 1
                else:
                    missed.append((m.group(1), got[:2]))
            r["search"] = {"pages": n, "first": top1, "first three": top3, "slowest s": round(slow, 2)}
            print("   ", r["search"], missed[:8])
            S(r, f"search for the title of {n} pages: the page itself is among the first three for {top3}, first for {top1}", n > 150 and top3 >= n * 0.9, missed[:5])
            S(r, f"the slowest search takes {slow:.2f} s", slow < 1.5, slow)
            await js("showPanel('kb')")
            await pg.fill("#kb-q", "configure liveness probe")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(1500)
            await pic("a_search")
        await W.step("Knowledge: the real Kubernetes documentation", s_docs)

        async def s_runbooks(r):
            from dvsynq import mopcheck
            files, n, broken, lost, found = sorted((data / "runbooks/content").rglob("*.md")), 0, [], [], 0
            t0 = time.time()
            for f in files:
                text = f.read_text(encoding="utf-8")
                try:
                    res = mopcheck.check(text, f.name)
                except Exception as e:                    # noqa: BLE001
                    broken.append((f.name, repr(e)))
                    continue
                n += 1
                cmds = [c["text"] for c in mopcheck.parse(text, f.name)["commands"]]
                for block in re.findall(r"^```(?:shell|bash|sh|console)\s*\n(.*?)^```", text, re.M | re.S):
                    for line in block.splitlines():
                        want = re.sub(r"^\s*[$#] ", "", line).strip()
                        if re.match(r"kubectl |curl |systemctl |etcdctl ", want) and not want.endswith("\\"):
                            found += 1
                            if not any(want in c or c in want for c in cmds):
                                lost.append((f.name, want))
                if f.name == "KubePodCrashLooping.md":
                    r["example"] = {"verdict": res.get("verdict"), "findings": len(res.get("findings", []))}
            S(r, f"{len(files)} real runbooks are checked without an error in {time.time() - t0:.1f} s", n == len(files) and not broken, broken[:4])
            S(r, f"{found} kubectl, curl and systemctl lines in their code blocks: every one is seen as a command", found > 40 and not lost, lost[:8])
        await W.step("MOP validator: real runbooks", s_runbooks)
        await b.close()
    stop()
    subprocess.run(["sudo", "rm", "-rf", str(HOME)], check=False)
    res = {"title": f"DVSynq {__version__}: real programs and documents", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    (out / "ui_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(f"\nREALUSE: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="realuse_out")
    ap.add_argument("--data", default=str(Path(tempfile.gettempdir()) / "dvsynq_realuse"))
    a = ap.parse_args()
    res = asyncio.run(run(Path(a.out), Path(a.data)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
