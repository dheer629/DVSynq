"""Log analysis helpers: digest (levels, top error signatures, timeline), trace merge."""
from __future__ import annotations

import collections
import re

LEVEL_RX = re.compile(r"\b(FATAL|CRIT(?:ICAL)?|ERROR|ERR|SEVERE|WARN(?:ING)?|INFO|DEBUG|TRACE|(?-i:NOTICE|VERBOSE))\b|\blevel[=:]\"?(\w+)"
                      r"|\[(?:\w+:)?(emerg|alert|notice)\]", re.I)
# Android: 03-17 16:13:38.811  1702  2395 D WindowManager:      Kubernetes: E0312 10:15:00.123456
LETTER_RX = re.compile(r"^(?:\d\d-\d\d \d\d:\d\d:\d\d\.\d+\s+\d+\s+\d+\s+([VDIWEF])\s|([IWEF])\d{4}\s)")
_MON = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
TS_RX = re.compile(
    r"(?P<iso>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?)|"
    r"(?P<dots>\d{4}-\d{2}-\d{2}-\d{2}\.\d{2}\.\d{2})|"                          # 2005-06-03-15.42.50
    rf"(?P<web>\d{{2}}/(?:{_MON})/\d{{4}}:\d{{2}}:\d{{2}}:\d{{2}})|"               # 10/Oct/2026:13:55:36 (web servers)
    r"(?P<slash>(?<![\d/])\d{2,4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})|"               # 17/06/09 20:10:40, 2026/12/26 10:00:00
    r"(?P<basic>\b\d{8}-\d{1,2}:\d{1,2}:\d{1,2}\b)|"                             # 20171223-22:15:29
    r"(?P<short>^\d{6} \d{6}(?= ))|"                                             # 081109 203615
    r"(?P<android>^\d{2}-\d{2} \d{2}:\d{2}:\d{2})|"
    rf"(?P<sys>(?:{_MON})\s+\d{{1,2}}\s\d{{2}}:\d{{2}}(?::\d{{2}})?)|"
    r"(?P<klog>[IWEF]\d{4}\s\d{2}:\d{2}:\d{2})", re.M)
NORM = [
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<uuid>"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b"), "<ip>"),
    (re.compile(r"\b0x[0-9a-f]+\b|\b(?=[0-9a-f]*[a-f])[0-9a-f]{12,}\b", re.I), "<hex>"),
    (re.compile(r"(?<=_)-?\d{5,}\b"), "<n>"),                                      # blk_-2918118818249673980
    (re.compile(r"\b\d+(\.\d+)?(ms|s|m|h|Mi|Gi|Ki|MB|GB|KB|%)?\b"), "<n>"),
    (re.compile(r"\"[^\"]{40,}\""), "\"<str>\""),
    (re.compile(r"-[a-z0-9]{5,10}-[a-z0-9]{5}\b"), "-<pod>"),
]
SEV = {"fatal": "FATAL", "crit": "FATAL", "critical": "FATAL", "error": "ERROR", "err": "ERROR", "severe": "ERROR",
       "emerg": "FATAL", "alert": "FATAL", "notice": "INFO", "verbose": "DEBUG", "v": "DEBUG", "d": "DEBUG",
       "warn": "WARN", "warning": "WARN", "info": "INFO", "debug": "DEBUG", "trace": "DEBUG", "e": "ERROR",
       "w": "WARN", "i": "INFO", "f": "FATAL"}
ERRORISH = re.compile(r"exception|traceback|panic|failed|failure|refused|timeout|timed out|denied|oomkilled|"
                      r"crashloop|unreachable|no route|reset by peer|broken pipe|cannot|unable to|\x22\s5\d\d\b|\b(?:status|code|http/[\d.]+)\W{1,3}5\d\d\b", re.I)


def _level(line: str) -> str:
    km = LETTER_RX.match(line)
    if km:
        return SEV[(km.group(1) or km.group(2)).lower()]
    m = LEVEL_RX.search(line)
    if m:
        v = (m.group(1) or m.group(2) or m.group(3) or "").lower()
        return SEV.get(v, SEV.get(v[:4], "INFO"))
    return "ERROR" if ERRORISH.search(line) else "OTHER"


def signature(line: str) -> str:
    s = TS_RX.sub("", line)
    for rx, rep in NORM:
        s = rx.sub(rep, s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:220]


def _ts_bucket(line: str) -> str | None:
    m = TS_RX.search(line)
    if not m:
        return None
    t = m.group(0)
    return t[:{"iso": 16, "dots": 16, "web": 17, "slash": len(t) - 3, "basic": t.rfind(":"), "short": 11, "sys": len(t) if t.count(":") < 2 else len(t) - 3}.get(m.lastgroup, 11)]


_MONTH = {m: i for i, m in enumerate(_MON.split("|"), 1)}


def _when(m) -> tuple:
    """(month, day, hour, minute, second, year) from any of the formats; year 0 when the line has none."""
    kind, t = m.lastgroup, m.group(0)
    n = [int(x) for x in re.findall(r"\d+", t)]
    if kind == "sys":
        md, rest, year = (_MONTH[t[:3].title()], n[0]), n[1:], 0
    elif kind == "web":
        md, rest, year = (_MONTH[t[3:6].title()], n[0]), n[2:], n[1]
    elif kind == "klog":
        md, rest, year = (int(t[1:3]), int(t[3:5])), n[1:], 0
    elif kind == "android":
        md, rest, year = (n[0], n[1]), n[2:], 0
    elif kind == "short":
        two = [int(t.replace(" ", "")[i:i + 2]) for i in range(0, 12, 2)]
        md, rest, year = (two[1], two[2]), two[3:], 2000 + two[0]
    elif kind == "basic":
        md, rest, year = (int(t[4:6]), int(t[6:8])), n[1:], int(t[:4])
    else:
        md, rest, year = (n[1], n[2]), n[3:], n[0] + (2000 if n[0] < 100 else 0)
    return (*md, *(rest + [0, 0, 0])[:3], year)


def digest(text: str, top: int = 15) -> dict:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    levels = collections.Counter()
    sigs: dict[str, dict] = {}
    timeline = collections.Counter()
    first_ts = last_ts = None
    for ln in lines:
        lv = _level(ln)
        levels[lv] += 1
        b = _ts_bucket(ln)
        if b:
            first_ts = first_ts or b
            last_ts = b
        if lv in ("ERROR", "FATAL", "WARN"):
            sg = signature(ln)
            d = sigs.setdefault(sg, {"count": 0, "level": lv, "first": ln[:400], "last": ""})
            d["count"] += 1
            d["last"] = ln[:400]
            if b and lv in ("ERROR", "FATAL"):
                timeline[b] += 1
    ranked = sorted(sigs.items(), key=lambda kv: (-{"FATAL": 3, "ERROR": 2, "WARN": 1}[kv[1]["level"]], -kv[1]["count"]))
    peak = timeline.most_common(5)
    return {
        "lines_analyzed": len(lines), "levels": dict(levels), "time_range": [first_ts, last_ts],
        "error_peaks_per_minute": peak,
        "top_signatures": [{"signature": k, **v} for k, v in ranked[:top]],
        "distinct_problem_signatures": len(sigs),
    }


def merge_trace(results: list[dict]) -> list[dict]:
    """results: [{source, lines:[...]}] -> merged list sorted by time where available. With a year in every line the year counts too."""
    merged, keys = [], []
    for r in results:
        for ln in r.get("lines", []):
            m = TS_RX.search(ln)
            merged.append({"ts": m.group(0) if m else "", "source": r["source"], "line": ln[:600]})
            keys.append(_when(m) if m else None)
    with_year = all(k is None or k[5] for k in keys)
    order = sorted(range(len(merged)), key=lambda i: (keys[i] is None, ((keys[i][5], *keys[i][:5]) if with_year else keys[i][:5]) if keys[i] else ()))
    return [merged[i] for i in order]


def cert_report(stdout: str, days: int = 30) -> dict:
    """Parse cert_check output (NOW=<epoch> and CERT|path|notAfter|subject lines) into expired / expiring / ok lists.
    Days left = whole days from the host's clock to notAfter, rounded down."""
    import datetime as _dt
    now = None
    rows = []
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("NOW="):
            try:
                now = int(line[4:])
            except ValueError:
                pass
        elif line.startswith("CERT|"):
            parts = line.split("|", 3)
            if len(parts) < 3:
                continue
            path, end = parts[1], " ".join(parts[2].split())
            subject = parts[3].split("=", 1)[-1].strip() if len(parts) > 3 else ""
            try:
                exp = _dt.datetime.strptime(end.replace(" GMT", ""), "%b %d %H:%M:%S %Y").replace(tzinfo=_dt.timezone.utc)
            except ValueError:
                rows.append({"path": path, "not_after": end, "subject": subject, "days_left": None, "status": "unreadable date"})
                continue
            rows.append({"path": path, "not_after": exp.strftime("%Y-%m-%d %H:%M UTC"), "subject": subject, "_exp": exp.timestamp()})
    if now is None:
        now = int(_dt.datetime.now(_dt.timezone.utc).timestamp())
    for r in rows:
        if "_exp" in r:
            left = (r.pop("_exp") - now) / 86400
            r["days_left"] = int(left // 1)
            r["status"] = "EXPIRED" if left < 0 else ("EXPIRING" if left <= days else "ok")
    expired = sorted((r for r in rows if r["status"] == "EXPIRED"), key=lambda r: r["days_left"])
    expiring = sorted((r for r in rows if r["status"] == "EXPIRING"), key=lambda r: r["days_left"])
    ok = sorted((r for r in rows if r["status"] == "ok"), key=lambda r: r["days_left"])
    host_time = _dt.datetime.fromtimestamp(now, _dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    summary = (f"{len(rows)} certificate(s) checked at {host_time} (host clock): {len(expired)} expired, "
               f"{len(expiring)} expiring within {days} days, {len(ok)} valid for longer.")
    if expired or expiring:
        summary += " Expiring or expired: " + ", ".join(f"{r['path']} ({r['days_left']} days)" for r in expired + expiring) + "."
    else:
        summary += " None is expiring."
    return {"summary": summary, "threshold_days": days, "host_time": host_time, "expired": expired, "expiring": expiring,
            "ok": ok[:40], "ok_count": len(ok), "unreadable": [r for r in rows if r.get("status") == "unreadable date"]}


CERT_DIRS = ["/etc/ssl", "/etc/pki/tls", "/etc/kubernetes/pki", "/etc/nginx", "/etc/letsencrypt/live", "~/certs"]


def cert_script(paths: str = "") -> str:
    """POSIX shell run on the host by cert_check: prints NOW=<epoch> and one CERT|path|notAfter|subject per file."""
    import shlex
    import re
    sep = r"[,\n;]+" if re.search(r"[,\n;]", paths) else r"\s+"   # commas allow folders with spaces
    dirs = [d.strip() for d in re.split(sep, paths) if d.strip()] or CERT_DIRS
    where = " ".join(d if d.startswith("~") else shlex.quote(d) for d in dirs)
    return ("echo NOW=$(date -u +%s); for d in " + where + "; do [ -e \"$d\" ] && find \"$d\" -maxdepth 4 "
            "\\( -type f -o -type l \\) \\( -name '*.crt' -o -name '*.pem' -o -name '*.cer' \\) 2>/dev/null; done "
            "| sort -u | head -n 400 | while IFS= read -r f; do e=$(openssl x509 -noout -enddate -in \"$f\" 2>/dev/null "
            "| cut -d= -f2); [ -n \"$e\" ] && echo \"CERT|$f|$e|$(openssl x509 -noout -subject -in \"$f\" 2>/dev/null)\"; done")
