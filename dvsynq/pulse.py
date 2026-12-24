"""DVSynq Pulse - infrastructure monitoring for every open session.

One read-only probe per host on the SSH exec channel (nothing is typed into your terminal):
load vs CPU count, memory, root/var disk, uptime, failed systemd units. Plus link latency, tunnel state
and thresholds -> ok / warn / crit. Used by the Pulse panel (auto refresh) and `dvsynq monitor`."""
from __future__ import annotations

import re

PROBE = ("cat /proc/loadavg; echo @; nproc 2>/dev/null || getconf _NPROCESSORS_ONLN; echo @; "
         "free -m | awk 'NR==2{print $2, $3, $7}'; echo @; df -P / /var 2>/dev/null | awk 'NR>1{print $6, $5}'; echo @; "
         "cat /proc/uptime; echo @; systemctl list-units --state=failed --no-legend --plain 2>/dev/null | awk '{print $1}' | head -10; echo @; hostname")

WARN = {"load": 1.0, "mem": 85, "disk": 85}
CRIT = {"load": 2.0, "mem": 95, "disk": 95}


def parse(out: str) -> dict:
    parts = [p.strip() for p in (out or "").split("@")]
    while len(parts) < 7:
        parts.append("")
    r: dict = {}
    try:
        la = parts[0].split()
        r["load1"], r["load5"], r["load15"] = float(la[0]), float(la[1]), float(la[2])
    except Exception:
        pass
    try:
        r["cpus"] = int(parts[1].split()[0])
    except Exception:
        r["cpus"] = None
    try:
        total, used, avail = (int(x) for x in parts[2].split()[:3])
        r["mem_total_mb"], r["mem_used_mb"] = total, total - avail
        r["mem_pct"] = round(100.0 * (total - avail) / total, 1) if total else None
    except Exception:
        pass
    disks = {}
    for line in parts[3].splitlines():
        m = re.match(r"(\S+)\s+(\d+)%", line.strip())
        if m:
            disks[m.group(1)] = int(m.group(2))
    r["disks"] = disks
    r["disk_pct"] = max(disks.values()) if disks else None
    try:
        r["uptime_s"] = int(float(parts[4].split()[0]))
    except Exception:
        r["uptime_s"] = None
    r["failed_units"] = [x for x in parts[5].splitlines() if x.strip()]
    r["hostname"] = parts[6].splitlines()[0].strip() if parts[6] else ""
    return grade(r)


def grade(r: dict) -> dict:
    issues, level = [], "ok"

    def bump(lv, msg):
        nonlocal level
        issues.append(msg)
        if lv == "crit" or (lv == "warn" and level == "ok"):
            level = lv
    cpus = r.get("cpus") or 1
    if r.get("load1") is not None:
        per = r["load1"] / cpus
        r["load_per_cpu"] = round(per, 2)
        if per >= CRIT["load"]:
            bump("crit", f"load {r['load1']} on {cpus} CPU")
        elif per >= WARN["load"]:
            bump("warn", f"load {r['load1']} on {cpus} CPU")
    for key, label in (("mem_pct", "memory"), ("disk_pct", "disk")):
        v = r.get(key)
        k = "mem" if key == "mem_pct" else "disk"
        if v is not None:
            if v >= CRIT[k]:
                bump("crit", f"{label} {v}%")
            elif v >= WARN[k]:
                bump("warn", f"{label} {v}%")
    if r.get("failed_units"):
        bump("warn", f"{len(r['failed_units'])} failed unit(s): {', '.join(r['failed_units'][:3])}")
    r["level"], r["issues"] = level, issues
    return r


def fmt_uptime(s: int | None) -> str:
    if not s:
        return "-"
    d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    return f"{d}d {h}h" if d else (f"{h}h {m}m" if h else f"{m}m")
