"""Export conversations: this one, chosen ones or all, with the sections the user ticks. One file, or one per chat in a ZIP."""
from __future__ import annotations

import html
import io
import json
import re
import time
import zipfile

PARTS = {"messages": "Questions and answers", "commands": "Commands", "summaries": "What each command does and why", "steps": "Step-by-step reading", "results": "Results"}
FORMATS = ("html", "md", "txt", "log", "json")
RISK = {"safe": "read-only", "normal": "change or unknown", "dangerous": "dangerous"}


def outcome(display: list, i: int) -> tuple[str, dict]:
    """How the approval at display[i] ended, and the result of the command if it ran."""
    ev = display[i]
    done = next((e for e in display[i:] if e.get("ev") == "approval_done" and e.get("id") == ev.get("id")), None)
    if not done:
        return "", {}
    if done.get("explain"):
        return "not run, explanation asked first", {}
    if not done.get("ok"):
        return {"steer": "not run, a new message was sent", "timeout": "not answered, not run"}.get(done.get("how"), "rejected"), {}
    res = next((e for e in display[i:] if e.get("ev") == "tool_result" and e.get("id") == ev.get("call_id")), {})
    return "approved" + (f", {'finished' if res.get('ok') else 'failed'} in {res.get('seconds')} s" if res.get("seconds") is not None else ""), res


def _result_text(res: dict) -> str:
    s = str(res.get("summary") or "")
    try:                                                   # run_command results are JSON: show what the terminal showed
        d = json.loads(s)
        if isinstance(d, dict) and "stdout" in d:
            return "\n".join(x for x in (str(d.get("stdout") or ""), str(d.get("stderr") or ""), f"(exit code {d.get('exit_code')})") if x)
    except ValueError:
        pass
    return s


def turns(display: list) -> list[dict]:
    """[{uid, question, attachments, commands: [...], answers: [...], errors: [...]}], one per message of the user."""
    out: list[dict] = []
    for i, e in enumerate(display):
        k = e.get("ev")
        if k == "user" or not out:
            out.append({"uid": e.get("uid", ""), "question": e.get("text", "") if k == "user" else "", "attachments": [a.get("name", "") for a in e.get("attachments", [])] if k == "user" else [],
                        "items": []})
            if k == "user":
                continue
        t = out[-1]["items"]
        if k == "message" and e.get("text"):
            t.append({"kind": "answer", "text": e["text"]})
        elif k == "error":
            t.append({"kind": "error", "text": e.get("message", "")})
        elif k == "approval" and e.get("kind") != "tab":
            a, (state, res) = e.get("args") or {}, outcome(display, i)
            t.append({"kind": "command", "command": a.get("command") or a.get("text") or "", "title": e.get("title", ""), "target": "; ".join(e.get("targets") or []) or "this PC",
                      "time": e.get("time", ""), "risk": RISK.get(e.get("risk", ""), e.get("risk", "")), "production": bool(e.get("prod")), "status": state or "waiting for approval",
                      "what": e.get("summary") or "", "why": e.get("reason") or "", "steps": [{"command": s.get("cmd", ""), "text": s.get("text", "")} for s in e.get("steps") or []],
                      "impact": list(e.get("impact") or []), "result": _result_text(res)})
    return out


def select(conv: dict, parts: set[str], uid: str = "") -> dict:
    """The conversation cut down to the wanted sections."""
    ts = []
    for t in turns(conv.get("display") or []):
        if uid and t["uid"] != uid:
            continue
        items = []
        for x in t["items"]:
            if x["kind"] != "command":
                if "messages" in parts:
                    items.append(x)
                continue
            if not parts & {"commands", "summaries", "steps", "results"}:
                continue
            y = {k: x[k] for k in ("kind", "title", "target", "time", "risk", "production", "status")}
            if "commands" in parts:
                y["command"] = x["command"]
            if "summaries" in parts:
                y |= {"what": x["what"], "why": x["why"], "impact": x["impact"]}
            if "steps" in parts:
                y["steps"] = x["steps"]
            if "results" in parts:
                y["result"] = x["result"]
            items.append(y)
        if items or ("messages" in parts and t["question"]):
            ts.append({"question": t["question"], "attachments": t["attachments"] if "messages" in parts else [], "items": items})
    return {"title": conv.get("name") or conv.get("title") or "Conversation", "updated": conv.get("updated") or time.time(), "turns": ts}


def _when(c: dict) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(c["updated"]))


def _fence(text: str) -> str:
    n = max([2, *(len(x) for x in re.findall(r"`+", text))]) + 1
    return "`" * max(3, n)


def to_markdown(c: dict, plain: bool = False) -> str:
    h = (lambda n, s: s.upper() if n == 1 else s) if plain else (lambda n, s: "#" * n + " " + s)
    label = (lambda s: s + ":") if plain else (lambda s: f"**{s}**")

    def code(s, lang=""):
        f = _fence(s)
        return s if plain else f"{f}{lang}\n{s}\n{f}"
    out = [h(1, re.sub(r"\s+", " ", c["title"])), f"{_when(c)} · DVSynq AI"]
    n = 0
    for i, t in enumerate(c["turns"], 1):
        out += [("-" * 72 + "\n") * plain + h(2, f"{i}. {re.sub(chr(10), ' ', t['question'])[:120] or 'Before the first question'}")]
        if len(t["question"]) > 120 or "\n" in t["question"]:
            out.append(t["question"])
        if t["attachments"]:
            out.append("Attached: " + ", ".join(t["attachments"]))
        for x in t["items"]:
            if x["kind"] == "answer":
                out += [h(3, "Answer"), x["text"]]
            elif x["kind"] == "error":
                out.append("Error: " + x["text"])
            else:
                n += 1
                out.append(h(3, f"Command {n}"))
                if "command" in x:
                    out.append(code(x["command"] or x["title"], "bash"))
                out.append("\n".join(("" if plain else "- ") + f"{k}: {v}" for k, v in (("Status", x["status"]), ("Terminal", x["target"] + (" (PRODUCTION)" if x["production"] else "")), ("Risk", x["risk"]), ("Time", x["time"])) if v))
                if "what" in x:
                    out += [f"{label('What it does')} {x['what'] or 'The AI gave no description.'}", f"{label('Why it is needed')} {x['why'] or 'The AI gave no reason.'}"]
                    if x["impact"]:
                        out.append(f"{label('Impact')} " + "; ".join(x["impact"]))
                if x.get("steps"):
                    out.append(f"{label('Step by step')} (read by DVSynq, without AI)\n\n" + "\n".join(f"{k}. {s['command']}\n   {s['text']}" if plain else f"{k}. `{s['command']}`  \n   {s['text']}" for k, s in enumerate(x["steps"], 1)))
                if x.get("result"):
                    out += [label("Result"), code(x["result"])]
    if not c["turns"]:
        out.append("Nothing to show for the chosen sections.")
    return "\n\n".join(out) + "\n"


CSS = """body{font:15px/1.55 "Segoe UI",Arial,sans-serif;color:#1b2733;background:#eef2f5;margin:0}main{max-width:900px;margin:24px auto;padding:0 16px}
section{background:#fff;border-radius:8px;padding:22px 28px;margin:0 0 18px}h1{font-size:24px;margin:0}h2{font-size:18px;margin:26px 0 8px;border-top:1px solid #dbe4ea;padding-top:18px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0f2133;color:#e8f4f6;border-radius:6px;padding:10px 14px;margin:8px 0;font:13px/1.45 Consolas,monospace}
details{border:1px solid #dbe4ea;border-radius:6px;padding:8px 14px;margin:10px 0}summary{cursor:pointer;font-weight:600}.m{color:#5a6b78;font-size:13px}.a{white-space:pre-wrap;overflow-wrap:anywhere}
.prod{color:#b3261e;font-weight:700}li{margin:4px 0}nav a{display:block;margin:4px 0}code{font-family:Consolas,monospace}@media print{body{background:#fff}section{break-inside:auto;padding:0}}"""


def to_html(convs: list[dict]) -> str:
    e = html.escape
    out = []
    for k, c in enumerate(convs):
        s = [f'<section id="c{k}"><h1>{e(c["title"])}</h1><div class="m">{_when(c)}</div>']
        n = 0
        for i, t in enumerate(c["turns"], 1):
            s.append(f'<h2>{i}. <span class="a">{e(t["question"]) or "Before the first question"}</span></h2>')
            if t["attachments"]:
                s.append(f'<div class="m">Attached: {e(", ".join(t["attachments"]))}</div>')
            for x in t["items"]:
                if x["kind"] != "command":
                    s.append(f'<div class="a">{"<b>Error:</b> " if x["kind"] == "error" else ""}{e(x["text"])}</div>')
                    continue
                n += 1
                s.append(f'<details open><summary>Command {n} · {e(x["status"])}{" · <span class=prod>PRODUCTION</span>" if x["production"] else ""}</summary>')
                if "command" in x:
                    s.append(f'<pre>{e(x["command"] or x["title"])}</pre>')
                s.append(f'<div class="m">{e(" · ".join(v for v in (x["target"], x["risk"], x["time"]) if v))}</div>')
                if "what" in x:
                    s.append(f'<p><b>What it does</b><br>{e(x["what"] or "The AI gave no description.")}</p><p><b>Why it is needed</b><br>{e(x["why"] or "The AI gave no reason.")}</p>')
                    s += [f"<p><b>Impact</b><br>{e('; '.join(x['impact']))}</p>"] if x["impact"] else []
                if x.get("steps"):
                    s.append("<b>Step by step</b> <span class=m>read by DVSynq, without AI</span><ol>" + "".join(f"<li><code>{e(q['command'])}</code><br>{e(q['text'])}</li>" for q in x["steps"]) + "</ol>")
                if x.get("result"):
                    s.append(f'<b>Result</b><pre>{e(x["result"])}</pre>')
                s.append("</details>")
        out.append("".join(s) + ("" if c["turns"] else "<p>Nothing to show for the chosen sections.</p>") + "</section>")
    nav = "<section><h1>DVSynq AI chats</h1><nav>" + "".join(f'<a href="#c{k}">{e(c["title"])} <span class="m">{_when(c)}</span></a>' for k, c in enumerate(convs)) + "</nav></section>" if len(convs) > 1 else ""
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>DVSynq AI chats</title><style>{CSS}</style></head><body><main>{nav}{"".join(out)}</main></body></html>'


def render(convs: list[dict], fmt: str) -> str:
    if fmt == "html":
        return to_html(convs)
    if fmt == "json":
        return json.dumps({"exported": time.strftime("%Y-%m-%dT%H:%M:%S"), "chats": convs}, indent=1, ensure_ascii=False)
    return ("\n\n" + ("=" * 72 if fmt in ("txt", "log") else "---") + "\n\n").join(to_markdown(c, fmt in ("txt", "log")) for c in convs)


def export(convs: list[dict], parts: list[str], fmt: str = "html", bundle: bool = False, uid: str = "") -> tuple[str, bytes]:
    """(file extension, content). convs: saved conversations as the agent stores them."""
    want = set(parts)
    if not want or want - set(PARTS) or fmt not in FORMATS:
        raise ValueError(f"sections: {', '.join(PARTS)}; format: {', '.join(FORMATS)}")
    cut = [select(c, want, uid) for c in convs]
    if len(cut) > 1:                                       # leave out chats without any of the wanted sections
        cut = [c for c in cut if c["turns"]] or cut[:1]
    if not cut:
        raise ValueError("There is no conversation to export.")

    def enc(s):
        return (s.replace("\n", "\r\n").encode("utf-8-sig") if fmt in ("txt", "log") else s.encode("utf-8"))      # .txt opens well in Notepad
    if not bundle:
        return fmt, enc(render(cut, fmt))
    buf, names = io.BytesIO(), set()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for c in cut:
            base = f"{time.strftime('%Y-%m-%d', time.localtime(c['updated']))}_{re.sub(r'[^A-Za-z0-9]+', '_', c['title']).strip('_')[:60] or 'chat'}"
            name, k = base, 2
            while name in names:
                name, k = f"{base}_{k}", k + 1
            names.add(name)
            z.writestr(f"{name}.{fmt}", enc(render([c], fmt)))
    return "zip", buf.getvalue()
