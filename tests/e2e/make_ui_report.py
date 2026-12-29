"""HTML report for the UI feature sweep (ui_results.json + screenshots/)."""
import html
import json
import sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else "ui_out")
d = json.loads((out / "ui_results.json").read_text(encoding="utf-8"))
e = html.escape
c = d["counts"]
extra = sorted(p.name for p in (out / "screenshots").glob("*.png") if p.name[3:4] == "a" or "_view_" in p.name)
rows = []
for s in d["steps"]:
    checks = "".join(f"<li class='{'ok' if k['ok'] else 'bad'}'>{'✓' if k['ok'] else '✗'} {e(k['name'])}</li>" for k in s["checks"])
    shots = [s["shot"]] if s.get("shot") else []
    shots += [x for x in extra if x.startswith(s["id"])]
    imgs = "".join(f"<a href='screenshots/{e(x)}' target=_blank><img loading=lazy src='screenshots/{e(x)}'></a>" for x in shots)
    err = f"<pre class=err>{e(s['error'])}</pre>" if s.get("error") else ""
    rows.append(f"<section class='step {s['status']}'><h3><span class='badge {s['status']}'>{s['status']}</span> {e(s['id'])} · {e(s['title'])}"
                f"<span class=sec>{s['seconds']}s</span></h3><ul>{checks}</ul>{err}<div class=imgs>{imgs}</div></section>")
page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e(d.get("title") or "DVSynq – UI feature sweep")}</title><style>
body{{font:14px "Segoe UI",system-ui,Arial;margin:0;background:#f3f3f3;color:#1b1b1b}}
header{{background:#fff;border-bottom:1px solid #e5e5e5;padding:20px 28px}} h1{{margin:0 0 4px;font-size:22px}} .meta{{color:#5c5c5c;font-size:13px}}
main{{padding:18px 28px;max-width:1500px}} .kpis{{display:flex;gap:12px;margin:0 0 16px}} .kpi{{background:#fff;border:1px solid #e5e5e5;border-radius:8px;padding:10px 18px}}
.kpi b{{font-size:24px;display:block}} .PASS{{color:#0f7b0f}} .FAIL{{color:#c42b1c}} .SKIP{{color:#9d5d00}}
.step{{background:#fff;border:1px solid #e5e5e5;border-radius:8px;padding:10px 16px;margin:10px 0}} .step h3{{margin:0 0 6px;font-size:15px}}
.badge{{font-size:11px;font-weight:700;padding:1px 8px;border-radius:10px;border:1px solid currentColor;margin-right:4px}} .sec{{float:right;color:#767676;font-size:12px;font-weight:400}}
ul{{margin:4px 0 8px;padding-left:20px}} li.ok{{color:#0f7b0f}} li.bad{{color:#c42b1c}} .err{{color:#c42b1c;white-space:pre-wrap}}
.imgs{{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:10px}} .imgs img{{width:100%;border:1px solid #e5e5e5;border-radius:6px}}
footer{{text-align:center;color:#767676;padding:20px;font-size:12px}}</style></head><body>
<header><h1>{e(d.get("title") or "DVSynq: real-data UI feature sweep")}</h1>
<div class=meta>The real app ran in Chrome against a real OpenSSH host: 127.0.0.1:2222 has forwarding on and :2223 is hardened with AllowTcpForwarding no. The data was real: log files, configs and SFTP uploads.
Every step clicks and types like a user, then checks the result against ground truth (the remote files, the app's backend state, real traffic through the tunnels). {e(d['started'])} · {e(d.get('platform', ''))} · page JS errors: {len(d['page_errors'])}</div></header>
<main><div class=kpis><div class=kpi><b class=PASS>{c['PASS']}</b>passed</div><div class=kpi><b class=FAIL>{c['FAIL']}</b>failed</div><div class=kpi><b>{len(d['steps'])}</b>steps</div></div>
{''.join(rows)}</main><footer>DVSynq · built by Dheeraj</footer></body></html>"""
(out / "index.html").write_text(page, encoding="utf-8")
print("report:", out / "index.html")
