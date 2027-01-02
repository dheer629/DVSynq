"""The validation kit: one command for every test of DVSynq, and a report that says what was reached and what was not.

    sudo apt-get install openssh-server socat inetutils-telnetd xvfb x11-utils xauth zsh vim nano less mc tmux poppler-utils putty-tools
    python tests/kit.py --out /tmp/kit                everything: code checks, unit tests, every suite (about 90 minutes)
    python tests/kit.py --quick                       code checks, unit tests and the suites that reach the most (about 20 minutes)
    python tests/kit.py --only keys putty_options     some suites
    python tests/kit.py --busy --only security        with every processor busy: finds what goes wrong on a slow PC
    python tests/kit.py --resume --out /tmp/kit       go on where a run was stopped
    python tests/kit.py --report-only --out /tmp/kit  write the report again

It makes accounts and SSH servers on this machine: use one that you can throw away. Nothing leaves the machine.
A suite that fails is run a second time. When it passes then, the report says so: it is a test to look at, not a success to hide."""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E2E = ROOT / "tests" / "e2e"
SUITES = """slim box times dvsynq ui complete brain_tools ai_helpers chat aiswitch future devops help mopcheck capture keys export features_130 security
 tunnel_import tunnel_matrix superputty putty_options journeys gaps rag npp_ocr realdata realuse realguard files icons motion random tabs checks hover""".split()
QUICK = "slim box times complete keys putty_options tunnel_matrix journeys gaps security".split()
TOOLS = {"sshd": "openssh-server", "socat": "socat", "telnetd": "inetutils-telnetd", "Xvfb": "xvfb", "xauth": "xauth", "zsh": "zsh", "vim": "vim", "nano": "nano", "less": "less",
         "mc": "mc", "tmux": "tmux", "pdftotext": "poppler-utils", "puttygen": "putty-tools", "node": "nodejs", "git": "git"}


class Kit:
    def __init__(self, out: Path, cover: bool):
        self.out, self.cover, self.state = out, cover, out / "kit.json"
        out.mkdir(parents=True, exist_ok=True)
        self.r: dict = json.loads(self.state.read_text()) if self.state.exists() else {"started": time.strftime("%Y-%m-%d %H:%M"), "parts": {}}

    def keep(self, name: str, **v) -> None:
        self.r["parts"][name] = v
        self.state.write_text(json.dumps(self.r, indent=1))
        print(f"  {'ok  ' if v['ok'] else 'FAIL'} {name}: {v['said']} ({v['seconds']:.0f} s)", flush=True)

    def part(self, name: str, fn) -> None:
        t0 = time.time()
        try:
            ok, said = fn()
        except Exception as e:      # noqa: BLE001
            ok, said = False, f"{type(e).__name__}: {e}"
        self.keep(name, ok=bool(ok), said=said, seconds=time.time() - t0, kind="check")

    # ---- without a window
    def preflight(self):
        have = lambda t: shutil.which(t) or next((p for d in ("/usr/sbin", "/usr/libexec", "/sbin") if (p := Path(d) / t).exists()), None)       # noqa: E731
        missing = sorted({pkg for t, pkg in TOOLS.items() if not have(t)})
        return not missing, "every program is here" if not missing else "missing, install: " + " ".join(missing)

    def code(self):
        bad = []
        p = subprocess.run([sys.executable, "-m", "pyflakes", "dvsynq", "tests"], cwd=ROOT, capture_output=True, text=True)
        bad += p.stdout.splitlines()
        js = [f for f in (ROOT / "dvsynq" / "static").glob("*.js")]
        for f in js:
            p = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
            p.returncode and bad.append(f.name + ": " + p.stderr.strip().splitlines()[0])
        return not bad, f"Python and {len(js)} window files are free of mistakes" if not bad else "; ".join(bad)[:600]

    def secrets(self):
        rx = re.compile(rb"sk-(?:or-v1-|ant-|proj-)[A-Za-z0-9_-]{24,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}")
        made_up = re.compile(rb"(.)\1{5}|abcdef|012345|example|test|fake", re.I)
        names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines() or \
            [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file()]
        hits = [f"{n}" for n in names if "/vendor/" not in n and (ROOT / n).is_file() and (ROOT / n).stat().st_size < 5_000_000
                for m in rx.findall((ROOT / n).read_bytes()) if not made_up.search(m)]
        return not hits, f"no key in {len(names)} files" if not hits else "looks like a real key: " + ", ".join(sorted(set(hits))[:9])

    def docs(self):
        p = subprocess.run([sys.executable, "tools/make_guide.py", "--check"], cwd=ROOT, capture_output=True, text=True)
        return p.returncode == 0, (p.stdout + p.stderr).strip().splitlines()[-1][:300]

    def cases(self):
        """Each suite has test cases, each test case a suite."""
        sys.path.insert(0, str(ROOT / "tools"))
        import make_test_report as M
        c = M.catalogue()
        known, files = {x["suite"] for x in c}, {f.stem for f in E2E.glob("*_sweep.py")}
        listed = {s + "_sweep" for s in SUITES}
        odd = sorted((known ^ files) | (files ^ listed))
        return not odd, f"{len(c)} test cases in {len(known)} suites" if not odd else "not in step: " + ", ".join(odd)

    def unit(self):
        p = self.run([sys.executable, "-m", "pytest", "-q", "tests"], "unit", 1500)
        last = [x for x in (self.out / "unit.log").read_text("utf-8", "replace").splitlines() if " passed" in x or " failed" in x]
        return p == 0, last[-1] if last else f"ended with {p}"

    def run(self, cmd, name, limit) -> int:
        env = {**os.environ, "HOME": self.home, "DVSYNQ_TRACE": str(self.out / "trace"), "PYTHONPATH": str(E2E / "trace"), **({"DVSYNQ_COV": "1"} if self.cover else {})}
        with open(self.out / f"{name}.log", "wb") as f:
            try:
                return subprocess.run(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=limit).returncode
            except subprocess.TimeoutExpired:
                return 124

    # ---- with a window
    def suite(self, s: str) -> None:
        name, t0, tries = s + "_sweep", time.time(), []
        for _ in range(2):
            subprocess.run(["sudo", "bash", str(E2E / "setup_sshd.sh")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            shutil.rmtree(self.out / name, ignore_errors=True)
            code = self.run([sys.executable, str(E2E / f"{name}.py"), "--out", str(self.out / name)], name, 1800)
            try:
                d = json.loads((self.out / name / "ui_results.json").read_text("utf-8"))
                steps = d["steps"]
            except (OSError, ValueError, KeyError):
                d, steps = {}, []
            n = {k: sum(x["status"] == k for x in steps) for k in ("PASS", "FAIL", "SKIP")}
            tries.append([x["title"] for x in steps if x["status"] == "FAIL"] or ([f"ended with {code}"] if code else []))
            if not tries[-1]:
                break
        ok = not tries[-1]
        said = f"{n['PASS']} passed, {n['FAIL']} failed, {n['SKIP']} skipped, {sum(len(x['checks']) for x in steps)} checks" + (
            "" if len(tries) == 1 else f". First try: {'; '.join(tries[0])[:200]}")
        self.keep(s, ok=ok, said=said, seconds=time.time() - t0, kind="suite", again=len(tries) > 1, **n)
        with open(self.out / "summary.txt", "w") as f:                 # as tools/make_test_report.py reads it
            for k, v in self.r["parts"].items():
                if v["kind"] == "suite":
                    f.write(f"{k}_sweep exit={0 if v['ok'] else 1} {{'PASS': {v['PASS']}, 'FAIL': {v['FAIL']}, 'SKIP': {v['SKIP']}}}\n")
                elif k == "unit tests":
                    f.write(f"unit: {v['said']}\n")

    def all(self, suites, resume: bool, checks: bool) -> None:
        self.home = tempfile.mkdtemp(prefix="dvs_kit_")
        for d in ("Documents", "Downloads"):
            os.makedirs(os.path.join(self.home, d))
        done = self.r["parts"] if resume else {}
        if not resume:
            self.r["parts"] = {} if checks and len(suites) > 1 else self.r["parts"]
            if checks:
                shutil.rmtree(self.out / "trace", ignore_errors=True)
        if checks:
            for name, fn in (("programs of this machine", self.preflight), ("code", self.code), ("no keys in the files", self.secrets), ("documentation", self.docs),
                             ("test cases", self.cases), ("unit tests", self.unit)):
                if not done.get(name, {}).get("ok"):
                    self.part(name, fn)
        for s in suites:
            if not done.get(s, {}).get("ok"):
                self.suite(s)

    # ---- the report
    def reached(self) -> dict:
        sys.path.insert(0, str(ROOT / "tools"))
        import make_test_report as M
        c = M.coverage(self.out) if (self.out / "trace").exists() else None
        if not c:
            return {}
        d = {"routes": (len(c["routes_hit"]), len(c["routes"]), sorted(c["routes"] - c["routes_hit"])), "tools": (len(c["tools_hit"]), len(c["tools"]), sorted(c["tools"] - c["tools_hit"])),
             "functions": (c["js_hit"], c["js"], [])}
        data = [str(p) for p in (self.out / "trace").glob("py.*")]
        if data:
            import coverage
            cov = coverage.Coverage(data_file=str(self.out / "trace" / "all"), source=[str(ROOT / "dvsynq")])
            keep = [shutil.copy(p, tempfile.mkdtemp()) for p in data]
            cov.combine(keep, strict=False)
            cov.save()
            rows = []
            for f in sorted((ROOT / "dvsynq").rglob("*.py")):
                try:
                    _, lines, _, missing, _ = cov.analysis2(str(f))
                except Exception:       # noqa: BLE001
                    continue
                lines and rows.append((str(f.relative_to(ROOT / "dvsynq")), len(lines) - len(missing), len(lines)))
            d["lines"] = (sum(r[1] for r in rows), sum(r[2] for r in rows), rows)
        return d

    def report(self) -> Path:
        sys.path.insert(0, str(ROOT))
        from dvsynq import __version__
        e, P = html.escape, self.r["parts"]
        cov = self.reached()
        (self.out / "reached.json").write_text(json.dumps(cov, indent=1))
        suites = {k: v for k, v in P.items() if v["kind"] == "suite"}
        bad = [k for k, v in P.items() if not v["ok"]]
        cell = lambda a, b: f'<td>{a:,} of {b:,}</td><td><i style="--p:{a / max(b, 1) * 100:.1f}%"></i> {a / max(b, 1) * 100:.1f} %</td>'        # noqa: E731
        names = {"routes": "Addresses of the program", "tools": "Tools of the AI assistant", "functions": "Functions of the window", "lines": "Lines of the program"}
        rows = []
        for k, v in suites.items():
            try:
                steps = json.loads((self.out / f"{k}_sweep" / "ui_results.json").read_text("utf-8"))["steps"]
            except (OSError, ValueError):
                steps = []
            inner = "".join(f'<details class="{s["status"]}"><summary>{s["status"]} · {e(s["title"])} <small>{len(s["checks"])} checks</small></summary><ul>' + "".join(
                f'<li class="{"ok" if c["ok"] else "no"}">{e(c["name"])}' + ("" if c["ok"] else f"<pre>{e(c.get('evidence', ''))}</pre>") + "</li>" for c in s["checks"]) + "</ul></details>" for s in steps)
            rows.append(f'<details class="suite {"PASS" if v["ok"] else "FAIL"}"><summary><b>{e(k)}</b> {e(v["said"])} <small>{v["seconds"]:.0f} s{" · second try" if v.get("again") else ""}</small></summary>{inner}</details>')
        again = [k for k, v in suites.items() if v.get("again")]
        checks = sum(int(re.search(r"(\d+) checks", v["said"])[1]) for v in suites.values() if re.search(r"(\d+) checks", v["said"]))
        page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>DVSynq {__version__}: validation</title><style>
:root{{color-scheme:light dark;--l:light-dark(#d5dae2,#323a46);--g:light-dark(#157a3c,#55d08a);--r:light-dark(#b3261e,#ff8a80)}}body{{font:15px/1.5 system-ui,sans-serif;max-width:1040px;margin:2rem auto;padding:0 16px}}
h1{{font-size:1.5rem}}h2{{font-size:1.1rem;margin-top:2rem}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid var(--l);padding:5px 8px;text-align:left}}small{{opacity:.7}}
details{{border:1px solid var(--l);border-radius:6px;margin:5px 0;padding:5px 10px}}details details{{border-width:0 0 1px;border-radius:0}}summary{{cursor:pointer}}.PASS>summary{{color:var(--g)}}.FAIL>summary,.no{{color:var(--r)}}
pre{{white-space:pre-wrap;font-size:12px;color:inherit}}i{{display:inline-block;width:120px;height:8px;border-radius:4px;background:linear-gradient(var(--g) 0 0) 0/var(--p) 100% no-repeat var(--l)}}.sum{{font-size:1.15rem}}</style>
<h1>DVSynq {__version__}: validation</h1><p class="sum"><b>{"Everything passed." if not bad else "Failed: " + e(", ".join(bad))}</b> {sum(v["PASS"] for v in suites.values())} test cases passed,
{sum(v["FAIL"] for v in suites.values())} failed, {sum(v["SKIP"] for v in suites.values())} skipped, {checks:,} checks in {len(suites)} suites. {sum(v["seconds"] for v in P.values()) / 60:.0f} minutes, {e(self.r["started"])}.</p>
{"<p>Passed only at the second try: " + e(", ".join(again)) + ".</p>" if again else ""}
<h2>Before the window</h2><table>{"".join(f'<tr><td>{"✔" if v["ok"] else "✖"}</td><td>{e(k)}</td><td>{e(v["said"])}</td></tr>' for k, v in P.items() if v["kind"] == "check")}</table>
{"<h2>What the tests reached</h2><table>" + "".join(f"<tr><td>{names[k]}</td>{cell(v[0], v[1])}</tr>" for k, v in cov.items()) + "</table>" if cov else ""}
{"<p>Addresses not reached: " + e(", ".join(cov["routes"][2])) + "</p>" if cov and cov["routes"][2] else ""}
{"<details><summary>Lines by file</summary><table>" + "".join(f"<tr><td>{e(n)}</td>{cell(a, b)}</tr>" for n, a, b in cov["lines"][2]) + "</table></details>" if cov.get("lines") else ""}
<h2>Suites</h2>{"".join(rows)}<p><small>{dt.datetime.now():%Y-%m-%d %H:%M} · tests/kit.py</small></p></html>"""
        f = self.out / "validation.html"
        f.write_text(page, encoding="utf-8")
        return f


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="kit_out")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", nargs="*", metavar="SUITE", help=" ".join(SUITES))
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--no-lines", action="store_true", help="do not record the lines that ran (quicker)")
    ap.add_argument("--busy", action="store_true", help="keep every processor busy meanwhile")
    a = ap.parse_args()
    signal.signal(signal.SIGINT, signal.default_int_handler)      # started in the background, Ctrl+C is ignored, by every program below, too
    k = Kit(Path(a.out).resolve(), not a.no_lines)
    only = [s.removesuffix("_sweep") for s in a.only or []]
    if set(only) - set(SUITES):
        ap.error("no such suite: " + " ".join(sorted(set(only) - set(SUITES))))
    load = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(os.cpu_count() or 1)] if a.busy else []
    try:
        if not a.report_only:
            k.all(only or (QUICK if a.quick else SUITES), a.resume, not only)
    finally:
        for p in load:
            p.kill()
    print("\nreport:", k.report())
    bad = [n for n, v in k.r["parts"].items() if not v["ok"]]
    print("VALIDATION:", "everything passed" if not bad else "failed: " + ", ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
