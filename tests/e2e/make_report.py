"""Build a self-contained HTML report (index.html + screenshots/) from e2e_results.json."""
import html
import json
import sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else "e2e_out")
d = json.loads((out / "e2e_results.json").read_text(encoding="utf-8"))
e = html.escape
c, m, u = d["counts"], d["meta"], d["usage"]


def li_check(k):
    ev = f" <span class=ev>{e(k['evidence'])}</span>" if k.get("evidence") else ""
    return f"<li class='{'ok' if k['ok'] else 'bad'}'>{'✓' if k['ok'] else '✗'} {e(k['name'])}{ev}</li>"


rows = []
for r in d["cases"]:
    st = r["status"]
    checks = "".join(li_check(k) for k in r["checks"])
    tools = "".join(f"<li>{e(t)}</li>" for t in r.get("tools", []))
    appr = "".join(f"<li>{e(a['tool'])} · <b>{e(a['risk'])}</b> · {e('; '.join(a.get('impact') or []))}"
                   f"{(' · reason: ' + e(a['reason'])) if a.get('reason') else ''}</li>" for a in r.get("approvals", []))
    parts = [f"<h4>Checks (verified against ground truth)</h4><ul>{checks or '<li>-</li>'}</ul>"]
    if r.get("shot"):
        parts.append(f"<a href='screenshots/{e(r['shot'])}' target=_blank><img loading=lazy style='max-width:100%;border:1px solid #ddd;border-radius:6px' src='screenshots/{e(r['shot'])}'></a>")
    if tools:
        parts.append(f"<h4>Agent steps</h4><ol>{tools}</ol>")
    if appr:
        parts.append(f"<h4>Approval cards shown</h4><ul>{appr}</ul>")
    if r.get("answer"):
        parts.append(f"<h4>Final answer (real model)</h4><pre>{e(r['answer'])}</pre>")
    if r.get("note"):
        parts.append(f"<p class=note>{e(r['note'])}</p>")
    if r.get("error"):
        parts.append(f"<pre class=err>{e(r['error'])}</pre>")
    rows.append(f"""<details class="case {st}"><summary><span class="badge {st}">{st}</span> <b>{e(r['id'])}</b> {e(r['title'])}
      <span class="sec">{r['seconds']}s · {len(r.get('tools', []))} steps</span></summary><div class="body">{''.join(parts)}</div></details>""")

shots = [s for s in d.get("ui_screenshots", []) if isinstance(s, str)]
gallery = "".join(f"<figure><a href='screenshots/{s}' target=_blank><img src='screenshots/{s}'></a><figcaption>{e(s)}</figcaption></figure>" for s in shots)
cost = f"{u['calls']} real LLM calls · {u['prompt_tokens']:,} input tokens · {u['completion_tokens']:,} output tokens"
page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>DVSynq 1.1.22 – Real E2E report</title><style>
body{{font:14px Segoe UI,system-ui,Arial;margin:0;background:#0d1117;color:#e6edf3}} header{{padding:22px 28px;background:linear-gradient(90deg,#0b5cad,#6f42c1)}}
h1{{margin:0 0 6px;font-size:22px}} .meta{{opacity:.9;font-size:13px}} main{{padding:18px 28px;max-width:1300px}}
.kpis{{display:flex;gap:12px;margin:10px 0 18px;flex-wrap:wrap}} .kpi{{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:12px 18px;min-width:120px}}
.kpi b{{font-size:26px;display:block}} .PASS{{color:#3fb950}} .FAIL{{color:#f85149}} .SKIP{{color:#d29922}}
details.case{{background:#161b22;border:1px solid #30363d;border-radius:8px;margin:6px 0}} details.case>summary{{padding:9px 12px;cursor:pointer}}
.badge{{font-size:11px;font-weight:700;padding:2px 8px;border-radius:10px;border:1px solid currentColor}} .sec{{float:right;color:#8b949e;font-size:12px}}
.body{{padding:0 16px 12px}} h4{{margin:10px 0 4px;color:#8b949e;font-size:12px;text-transform:uppercase}} li.ok{{color:#3fb950}} li.bad{{color:#f85149}}
.ev{{color:#8b949e;font:12px Consolas,monospace}} pre{{white-space:pre-wrap;background:#0b0e14;border:1px solid #30363d;border-radius:6px;padding:10px;font:12.5px Consolas,monospace}}
.err{{color:#ffb4ae}} .note{{color:#d29922}} .gal{{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:12px}}
figure{{margin:0;background:#161b22;border:1px solid #30363d;border-radius:8px;padding:8px}} figure img{{width:100%;border-radius:4px}} figcaption{{font-size:12px;color:#8b949e;margin-top:4px}}
footer{{text-align:center;color:#8b949e;padding:20px;font-size:12px}}</style></head><body>
<header><h1>DVSynq 1.1.22 — real end-to-end test report</h1>
<div class="meta">Model <b>{e(m['model'])}</b> via {e(m['provider'])} · SSH: {e(m['ssh'])} · {e(m['started'])} · {m['duration_s']}s · {e(m['platform'])} / Python {e(m['python'])}</div></header>
<main><div class="kpis"><div class="kpi"><b class="PASS">{c['PASS']}</b>passed</div><div class="kpi"><b class="FAIL">{c['FAIL']}</b>failed</div>
<div class="kpi"><b class="SKIP">{c['SKIP']}</b>skipped</div><div class="kpi"><b>{len(d['cases'])}</b>functional cases</div><div class="kpi" style="flex:1">{e(cost)}</div></div>
<p>Each case sends a real prompt (and real attachments) to the model through DVSynq's agent. The pass/fail checks are computed
from ground truth: real files on the SSH host, real sshd behaviour, real tunnel traffic and the exact bytes sent to the provider.
The model's wording is not trusted. Click a case to see the agent's steps, the approval cards and its final answer.</p>
{''.join(rows)}
<h2>UI screenshots (real model responses)</h2><div class="gal">{gallery or '<p>UI run not included.</p>'}</div></main>
<footer>DVSynq · built by Dheeraj · API key never written to any file (scrubbed)</footer></body></html>"""
(out / "index.html").write_text(page, encoding="utf-8")
print("report:", out / "index.html")
