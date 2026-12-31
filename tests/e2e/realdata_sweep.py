"""Real public data through the real window, over real SSH: server logs of 16 systems and thousands of real command pages.

    python tests/e2e/realdata_sweep.py --out realdata_out [--data DIR]

The data is fetched from GitHub (logpai/loghub, tldr-pages/tldr, kellyjonbrazil/jc) at fixed versions. It is not part of this repository.
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import csv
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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")                # the view of a new installation
from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__, diagnosis, texttools  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402
from dvsynq.ai import logtools  # noqa: E402

SOURCES = {"loghub": ("https://github.com/logpai/loghub", "dd61d0952749ee7963bde24220d1be5ede023033"), "tldr": ("https://github.com/tldr-pages/tldr", "c7ce2b9080babb298550a6804a6cd7728a3c0a91"),
           "jc": ("https://github.com/kellyjonbrazil/jc", "c1c44c421938631c8f1de172a9b6afe6f670c314")}
FAMILY = {"TRACE": "DEBUG", "VERBOSE": "DEBUG", "V": "DEBUG", "D": "DEBUG", "I": "INFO", "NOTICE": "INFO", "W": "WARN", "WARNING": "WARN", "E": "ERROR", "SEVERE": "ERROR", "F": "FATAL"}


def fetch(data: Path) -> None:
    data.mkdir(parents=True, exist_ok=True)
    for name, (url, rev) in SOURCES.items():
        d = data / name
        if d.exists():
            continue
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        subprocess.run(["git", "-C", str(d), "fetch", "-q", "--depth", "1", url, rev], check=True, timeout=600)
        subprocess.run(["git", "-C", str(d), "checkout", "-q", "FETCH_HEAD"], check=True)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


async def run(out: Path, data: Path):
    from playwright.async_api import async_playwright
    fetch(data)
    logs = {p.name.removesuffix("_2k.log"): p for p in sorted((data / "loghub").glob("*/*_2k.log"))}
    pages = sorted((data / "tldr/pages/linux").glob("*.md")) + sorted((data / "tldr/pages/common").glob("*.md"))
    rnd = random.Random(7)
    W, loop = Sweep(out), asyncio.get_running_loop()
    home = tempfile.mkdtemp(prefix="dt_real_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), home)
    st, W.core, S = core.store, core, W.chk
    server = Path("/home/opsuser/realdata")
    subprocess.run(["sudo", "rm", "-rf", str(server)], check=True)
    subprocess.run(["sudo", "-u", "opsuser", "mkdir", "-p", str(server / "in")], check=True)
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}))
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        s = st.upsert_session({"name": "LONDON", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True, "log_session": True}, PW)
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

        def type_(text: str):
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, T, text)

        def owned(f: Path) -> str:
            return subprocess.run(["sudo", "sha256sum", str(f)], capture_output=True, text=True).stdout.split(" ")[0]

        async def s_slow(r):
            """The first answer comes last, as from a slow server: the window must show the newest question, not the newest answer."""
            slow = {"on": True}

            async def late(route):
                if "SLOW" in route.request.url and slow["on"]:
                    await asyncio.sleep(1.5)
                await route.continue_()
            await pg.route("**/api/**/list?*", late)
            a, z = Path(tempfile.mkdtemp(prefix="dt_SLOW_")), Path(tempfile.mkdtemp(prefix="dt_quick_"))
            (a / "from-slow.txt").write_text("x")
            (z / "from-quick.txt").write_text("x")
            subprocess.run(["sudo", "-u", "opsuser", "mkdir", "-p", str(server / "SLOW/old"), str(server / "quick/new")], check=True)
            await js("showPanel('sftp')")
            await pg.wait_for_timeout(500)
            await js(f"renderLocal({json.dumps(str(a))}); renderLocal({json.dumps(str(z))})")
            await js(f"S.sftp.tab = '{T.id}'; S.sftp.path = '{server}/SLOW'; renderSftp(); S.sftp.path = '{server}/quick'; renderSftp()")
            await pg.wait_for_timeout(2500)
            S(r, "this PC: the folder opened last stays", "from-quick.txt" in await pg.inner_text("#lc-list") and await js("S.local.path") == str(z), await js("S.local.path"))
            S(r, "server: the folder opened last stays, and actions go to it", "new" in await pg.inner_text("#sftp-list") and await js("S.sftp.path") == f"{server}/quick", await js("S.sftp.path"))
            await pg.unroute("**/api/**/list?*")
            subprocess.run(["sudo", "rm", "-rf", str(server / "SLOW"), str(server / "quick")], check=True)
        await W.step("A slow folder never replaces a newer one", s_slow)

        async def s_transfer(r):
            local = Path(tempfile.mkdtemp(prefix="dt_reallocal_"))
            for n, f in logs.items():
                shutil.copy(f, local / f"{n}.log")
            (local / "pages").mkdir()
            for f in rnd.sample(pages, 400):
                shutil.copy(f, local / "pages" / f.name)
            files = [f for f in local.rglob("*") if f.is_file()]
            await js(f"S.sftp.tab = '{T.id}'; S.sftp.path = '{server}/in'; showPanel('sftp'); renderSftp(); renderLocal({json.dumps(str(local))})")
            await pg.wait_for_selector("#lc-list >> text=OpenSSH.log")
            await pg.focus("#xf-local")
            await pg.keyboard.press("Control+a")
            t0 = time.time()
            await pg.click("#xf-upload")
            count = f"sudo find {server}/in -type f | wc -l"
            await until(lambda: int(subprocess.run(count, shell=True, capture_output=True, text=True).stdout) == len(files), 90)
            await pg.wait_for_timeout(1500)
            bad = [f.name for f in files if owned(server / "in" / f.relative_to(local)) != sha(f)]
            S(r, f"upload of {len(files)} real files and a folder: every checksum is right ({time.time() - t0:.0f} s)", not bad and len(files) == 416, bad[:5])
            back = Path(tempfile.mkdtemp(prefix="dt_realback_"))
            await js(f"renderLocal({json.dumps(str(back))}); renderSftp()")
            await pg.wait_for_selector("#sftp-list >> text=OpenSSH.log")
            await pg.wait_for_timeout(500)
            await pg.focus("#xf-remote")
            await pg.keyboard.press("Control+a")
            await pg.click("#xf-download")
            await until(lambda: sum(f.is_file() for f in back.rglob("*")) == len(files), 90)
            await pg.wait_for_timeout(1500)
            bad = [f.name for f in files if not (back / f.relative_to(local)).exists() or sha(back / f.relative_to(local)) != sha(f)]
            S(r, "download of the same files: every checksum is right", not bad, bad[:5])
        await W.step("Transfer real logs and pages both ways, compare checksums", s_transfer)

        async def s_terminal(r):
            await js(f"activate('{T.id}')")
            for n in logs:
                await js(f"S.tabs.get('{T.id}').term.reset()")
                type_(f'clear; cat {server}/in/{n}.log; echo; echo END_$((40+2))_{n}' + chr(10))
                ok = await until(lambda n=n: js(f"bufferText(S.tabs.get('{T.id}')).includes('END_42_{n}')"), 40)
                got = (await js(f"bufferText(S.tabs.get('{T.id}'))")).split("\n")
                want = [x.expandtabs(8).rstrip() for x in logs[n].read_bytes().decode("utf-8", "replace").replace("\r", "").split("\n") if x.strip()]
                have = collections.Counter(x.rstrip() for x in got)
                missing = [x for x in want if not have[x]]
                S(r, f"{n}: {len(want)} lines shown, none lost or changed", ok and not missing, (len(missing), missing[:2]))
        await W.step("Show 16 real logs in the terminal, compare every line", s_terminal)

        async def s_filter(r):
            for n, pat, flags in (("OpenSSH", "Failed password", "-c"), ("Hadoop", "No route to host", "-c"), ("Zookeeper", "WARN|ERROR", "-cE")):
                await js(f"S.tabs.get('{T.id}').term.reset()")
                type_(f'clear; cat {server}/in/{n}.log; echo; echo END_$((40+3))' + chr(10))
                await until(lambda: js(f"bufferText(S.tabs.get('{T.id}')).includes('END_43')"), 40)
                want = int(subprocess.run(["grep", flags, pat, str(logs[n])], capture_output=True, text=True).stdout)
                await js(f"filterDlg({{q: {json.dumps(pat)}}})")
                await pg.wait_for_selector("#fl-stat")
                await pg.check("#fl-mc")
                got = int(re.match(r"\d+", await pg.inner_text("#fl-stat")).group())
                S(r, f"Filter lines '{pat}' in {n}: the same number as grep ({want})", got == want, (got, want))
                await W.close_modal()
        await W.step("Filter lines on real logs, compare with grep", s_filter)

        async def s_levels(r):
            for n, f in logs.items():
                rows = list(csv.DictReader(open(str(f) + "_structured.csv", encoding="utf-8", errors="replace")))
                lines = [x for x in f.read_text("utf-8", "replace").splitlines() if x.strip()]
                if "Level" not in rows[0] or n == "Linux" or len(rows) != len(lines):
                    continue
                wrong = [x[:120] for q, x in zip(rows, lines) if logtools._level(x) != FAMILY.get(q["Level"].upper(), q["Level"].upper())]
                S(r, f"{n}: the level of every line is what the experts marked", not wrong, (len(wrong), wrong[:2]))
            timed = [n for n, f in logs.items() if n not in ("HPC", "Proxifier") and not logtools.digest(f.read_text("utf-8", "replace"))["time_range"][0]]
            S(r, "the time of the lines is understood in the logs of 14 systems", not timed, timed)
            text = logs["OpenSSH"].read_text("utf-8", "replace")
            S(r, "lines that repeat are grouped: 80 HDFS warnings are one problem", logtools.digest(logs["HDFS"].read_text())["distinct_problem_signatures"] == 1)
            two = logtools.merge_trace([{"source": "a", "lines": logs["Linux"].read_text("utf-8", "replace").splitlines()}])
            S(r, "a merged trace is in the order of the calendar", [x["ts"][:3] for x in two if x["ts"]][0] == "Jun" and [x["ts"][:3] for x in two if x["ts"]][-1] == "Jul", (two[0]["ts"], two[-1]["ts"]))
            S(r, "remove duplicates gives what awk gives", texttools.apply("unique", text) == subprocess.run(["awk", "!s[$0]++"], input=text, capture_output=True, text=True).stdout.rstrip("\n") or texttools.apply("unique", text).rstrip("\n") == subprocess.run(["awk", "!s[$0]++"], input=text, capture_output=True, text=True).stdout.rstrip("\n"))
        await W.step("Log analysis of real logs, compare with the experts' labels", s_levels)

        async def s_diag(r):
            for n, label in (("OpenSSH", "Failed sign-ins"), ("Hadoop", "Host not reachable"), ("Thunderbird", "Connection refused"), ("Apache", "Access denied")):
                rx = next(q for q, lb, _ in diagnosis.SIGNALS if lb == label)
                lines = logs[n].read_text("utf-8", "replace").splitlines()
                i = next(k for k, x in enumerate(lines) if re.search(rx, x, re.I))
                part = lines[max(0, i - 20):i + 60]
                await js("safeDiagnosis()")
                await pg.fill("#rca-input", "\n".join(part))
                await pg.click("#rca-preview")
                await until(lambda: pg.locator("#rca-review").is_visible())
                S(r, f"{n}: Safe diagnosis finds '{label}'", label in await pg.inner_text("#rca-signals"), await pg.inner_text("#rca-signals"))
                if n == "OpenSSH":
                    await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_diagnosis.png"))
                await W.close_modal()
        await W.step("Safe diagnosis on real incidents", s_diag)

        async def s_memory(r):
            folder = Path(home) / "kb" / "learned"
            folder.mkdir(parents=True, exist_ok=True)
            some = rnd.sample(pages, 3000)
            for f in some:
                shutil.copy(f, folder / f.name)
            t0 = time.time()
            await loop.run_in_executor(None, core.kb.reindex)
            S(r, "3,000 real pages are indexed in a few seconds", time.time() - t0 < 20, round(time.time() - t0, 1))
            first = five = total = 0
            for f in rnd.sample(some, 200):
                t = f.read_text("utf-8")
                task = re.findall(r"^- (.*):$", t, re.M)
                if not task:
                    continue
                total += 1
                q = re.sub(r"[`\[\]{}]", "", re.search(r"^# (.*)", t).group(1) + " " + rnd.choice(task))
                hits = [f.name in x["doc"] for x in core.kb.search(q, 5)]
                first += bool(hits and hits[0])
                five += any(hits)
            S(r, f"the right page for {total} real questions: first {first}, in the first five {five}", five >= total * 0.98 and first >= total * 0.95, (first, five, total))
            await js("showPanel('kb')")
            await pg.fill("#kb-q", "tar extract a compressed archive")
            await pg.press("#kb-q", "Enter")
            await pg.wait_for_timeout(1200)
            S(r, "the Memory panel shows results", await pg.locator("#kb-results").inner_text() != "", "")
        await W.step("Memory search over 3,000 real pages", s_memory)

        async def s_log(r):
            log = max((Path(home) / "logs").rglob("*.log"), key=lambda f: f.stat().st_size)
            text = log.read_text("utf-8", "replace")
            have = {re.sub(r"\s+", " ", re.sub(r"^\[\d{4}-\d\d-\d\d [\d:]+\] ", "", x)).strip() for x in text.splitlines()}          # every line starts with its time
            lost = {}
            for n, f in logs.items():
                gone = [x for y in f.read_text("utf-8", "replace").splitlines() if (x := re.sub(r"\s+", " ", y).strip()) and x not in have]
                if gone:
                    lost[n] = (len(gone), gone[0][:150])
            S(r, "the session log on disk has the lines of every log", not lost, (lost, str(log), len(text)))
        await W.step("Session log after megabytes of real output", s_log)

        async def s_tables(r):
            """Real outputs of 27 programs on 20 systems, collected with their meaning by the jc project."""
            want = re.compile(r"^(df|ps|lsblk|lsof|netstat|ss|free|systemctl|who|w|last|iostat|mpstat|vmstat|pidstat|route|arp|lsmod|pip-list|nmcli-device|nmcli-connection|findmnt|iptables|ntpq|ls-l|ls-al|du|mount|wc|top|jobs)(-|$|\.)")
            root, files, rows_ok, hit, total, crash, must = data / "jc/tests/fixtures", 0, 0, 0, 0, [], collections.defaultdict(lambda: [0, 0])
            plain = lambda x: re.sub(r"^0+(?=\d)", "", re.sub(r"\.0+$", "", re.sub(r"[%,()\[\]]", "", str(x)))).lower()
            flat = lambda o: [] if o is None else [y for v in (o.values() if isinstance(o, dict) else o) for y in flat(v)] if isinstance(o, (dict, list)) else [plain(o)]
            for f in sorted(root.rglob("*.out")):
                meant = f.with_suffix(".json")
                if not want.match(f.stem) or not meant.exists():
                    continue
                try:
                    exp = json.loads(meant.read_text("utf-8"))
                except ValueError:
                    continue
                if not isinstance(exp, list) or not exp:
                    continue
                files += 1
                try:
                    tabs = await js("t => parseTables(t).map(x => ({ head: x.head, rows: x.rows }))", f.read_text("utf-8", "replace"))
                except Exception as e:
                    crash.append((f.name, str(e)[:100]))
                    continue
                if any(len(x) != len(q["head"]) for q in tabs for x in q["rows"]):
                    crash.append((f.name, "a row has another number of cells than the heading"))
                got = [x for q in tabs for x in q["rows"]]
                prog = f.stem.split("-")[0]
                must[prog][1] += 1
                if len(got) != len(exp):
                    continue
                rows_ok += 1
                must[prog][0] += 1
                for g, e in zip(got, exp):
                    have = flat(e)
                    whole = set(have)
                    for c in g:
                        if c and c != "-":
                            total += 1
                            hit += plain(c) in whole or any(plain(c) in x for x in have)
            S(r, f"{files} real outputs: no error, every row has a cell for every heading", files > 300 and not crash, crash[:5])
            S(r, f"the lines become rows in {rows_ok} of {files} files", rows_ok >= 270, rows_ok)
            S(r, f"{hit:,} of {total:,} cells are what the reference says ({hit / max(total, 1):.1%}; the rest is mostly units that the reference converts)", hit / max(total, 1) > .94, (hit, total))
            weak = [p for p in ("df", "ps", "free", "lsof", "lsblk", "lsmod", "systemctl", "iostat", "mpstat", "du", "w", "ntpq", "findmnt", "jobs") if must[p][0] != must[p][1]]
            S(r, "df, ps, free, lsof, lsblk, lsmod, systemctl, iostat, mpstat, du, w, findmnt: every file", not weak, {p: must[p] for p in weak})
            await js(f"activate('{T.id}')")
            for c in ("df -h", "free -m", "ps aux", "ls -l /etc", "mount"):
                await js("c => { S.tabs.get(S.active).term.clear(); const r = captureRoute([S.active]); sendRoute(r, c + '\\r'); }", c)
                await pg.wait_for_timeout(1500)
                n = await js("(() => { const o = lastOutput(S.tabs.get(S.active)), t = parseTables(o.text); return [o.cmd, o.text.split('\\n').filter(x => x.trim() && !/^total /.test(x)).length, Math.max(0, ...t.map(x => x.rows.length)), t.map(x => x.head)]; })()")
                S(r, f"live on the server: {c}", n[0] == c and n[2] in (n[1], n[1] - 1) and n[2] > 1, n)
        await W.step("Tables: real outputs of 27 programs, compare every cell", s_tables)

        async def s_marks(r):
            missed, n = [], 0
            for name, f in logs.items():
                st_csv = f.with_name(f.name + "_structured.csv")
                if not st_csv.exists():
                    continue
                recs, lines_ = list(csv.DictReader(st_csv.open(encoding="utf-8", errors="replace"))), f.read_text("utf-8", "replace").splitlines()
                bad = [lines_[i] for i, x in enumerate(recs) if i < len(lines_) and re.fullmatch(r"ERROR|FATAL|E|F|SEVERE|CRITICAL|FAILURE", x.get("Level") or "", re.I)]
                n += len(bad)
                missed += [x[:150] for x, ok in zip(bad, await js("l => l.map(x => ERROR_LINE.test(x))", bad)) if not ok]
            S(r, f"jumping to errors finds all {n:,} lines that experts marked as errors", n > 1000 and not missed, missed[:5])
            every = [x for f in logs.values() for x in f.read_text("utf-8", "replace").splitlines()]
            wrong = await js("l => l.filter(x => splitPrompt(x + ' ')).slice(0, 5)", every)
            S(r, f"none of {len(every):,} log lines is taken for a prompt", not wrong, wrong)
            odd = await js("""l => { const bad = [], rx = Object.fromEntries(TOKENS); for (const x of l) { for (const m of x.matchAll(rx.path)) if (/^\\/\\d+\\.\\d+\\.\\d+\\.\\d+$|\\.$/.test(m[0])) bad.push(m[0]);
                for (const m of x.matchAll(rx.image)) bad.push(m[0]); } return bad.slice(0, 5); }""", every)
            S(r, "no address is offered as a file, nothing in these logs as an image", not odd, odd)
        await W.step("Errors, prompts and names in 32,000 real log lines", s_marks)

        async def s_questions(r):
            progs = set(await js("BUILD.flatMap(([g, t]) => t.map(x => x[2].filter(p => typeof p === 'string').join(' ').split(' ')[0]))"))
            asked = []
            for f in pages:
                for d_, c_ in re.findall(r"^- (.*?):\n\n`(.*?)`$", f.read_text("utf-8"), re.M | re.S):
                    w = re.sub(r"^sudo ", "", c_.strip()).split()[0]
                    if w in progs:
                        asked.append((re.sub(r"[\[\]`]", "", d_), w))
            found = await js("""l => { const p = BUILD.flatMap(([g, t]) => t.map(x => x[2].filter(q => typeof q === 'string').join(' ').split(' ')[0])); return l.map(([q, w]) => { const r = buildFind(q); return [r.length, r.slice(0, 4).some(i => p[i] === w)]; }); }""", [list(x) for x in asked])
            some, right = sum(1 for x in found if x[0]), sum(1 for x in found if x[1])
            S(r, f"{len(asked):,} real descriptions: the builder offers something for {some:,}", some > len(asked) * .85, some)
            S(r, f"for {right:,} the right program is among the first four (many ask for things the builder has no task for)", right > len(asked) * .45, right)
        async def s_infoline(r):
            await js(f"activate('{T.id}')")
            bad, total = [], 0
            for n in logs:
                part = logs[n].read_bytes().decode("utf-8", "replace").replace("\r", "").split("\n")[:300]
                f = server / "part.log"
                Path("/tmp/dvs_part.log").write_text("\n".join(part) + "\n", encoding="utf-8")
                subprocess.run(["sudo", "install", "-o", "opsuser", "/tmp/dvs_part.log", str(f)], check=True)
                want = await js("l => Math.min(99, l.filter(x => ERROR_LINE.test(x)).length)", part)
                await pg.click(".tw.active .xterm")
                await pg.keyboard.type(f"clear; cat {f}\n")
                await until(lambda: js(f"(t => !t.run && t.done?.cmd.includes('part.log'))(S.tabs.get('{T.id}'))"), 10)
                got = await js(f"S.tabs.get('{T.id}').done?.errs")
                total += want
                await js(f"S.tabs.get('{T.id}').done = null")
                if got != want:
                    bad.append((n, got, want))
            S(r, f"300 lines of each of the 16 logs: the info line counts the same lines as the log itself has ({total} in all)", not bad and total > 50, bad)
        await W.step("Info line: errors in the output of real logs", s_infoline)

        await W.step("Command builder: ask in the words of real help pages", s_questions)
        await b.close()
    stop()
    subprocess.run(["sudo", "rm", "-rf", str(server)], check=False)
    res = {"title": f"DVSynq {__version__}: real public data", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    for f in W.shots.glob("*.png"):                      # the logs have addresses of other people: the report gets result cards, not pictures
        f.unlink()
    for step in W.steps:
        step.pop("shot", None)
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nREALDATA: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="realdata_out")
    ap.add_argument("--data", default=str(Path(tempfile.gettempdir()) / "dvsynq_realdata"))
    a = ap.parse_args()
    res = asyncio.run(run(Path(a.out), Path(a.data)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
