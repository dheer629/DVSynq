/* What happens in each terminal, on its tab: the current Kubernetes context, the running command, a failure, errors, root, another host, Git branch, broken tunnels.
   One switch at the top: DevOps mode shows them (two-line tabs, info line), Normal mode shows a plain terminal with the name of each session.

   The current Kubernetes context and namespace.
   DVSynq asks no cluster and types nothing for it. It knows them from three places:
   1. the shell reports them before each prompt: OSC 7337 ; context ; namespace ; KUBECONFIG. Exact, also after an alias or a script. A line of the command library turns it on
   2. the output of commands: use-context, set-context --current, get-contexts, current-context, kubectx, kubens, oc project
   3. a prompt that shows them: kube-ps1, starship
   t.kset = what a command without --context and -n uses: {ctx, ns, how, at, old}. t.kube = what the last command used. Both belong to one user on one host. */
"use strict";
const KUBE_WORD = /^[\w.@:/+\-]{1,253}$/;
const kubeWho = t => t.where?.host ? `${t.where.user || ""}@${t.where.host}` : "";
const sameKube = (a, b) => kubeWho(a) && kubeWho(b) ? kubeWho(a) === kubeWho(b) : !a.where?.far && !b.where?.far && (a.info.username || "") + "@" + (a.info.host || "") === (b.info.username || "") + "@" + (b.info.host || "");

/** What a command and its output say about the context that is set. null: nothing. A missing key: not said. */
function kubeTold(cmd, text, cur) {
  const lines = text.split("\n").map(l => l.trimEnd()).filter(Boolean), got = {}, set = (k, v) => { if (v === "" || KUBE_WORD.test(v)) got[k] = v; };
  // text that is only shown, and other computers and containers, say nothing about this shell
  if (lines.length > 60 || /^\s*(?:sudo\s+)?(?:cat|tac|less|more|head|tail|grep|egrep|zgrep|awk|sed|history|echo|printf|journalctl|ssh|docker|podman|crictl|diff|git|vi|vim)\b/.test(cmd) || /\b(?:kubectl|oc|k)\b.*\s(?:exec|logs|describe|debug)\s/.test(cmd)) return null;
  let change = false;
  for (const l of lines) {
    let m;
    if ((m = /^(?:✔ )?Switched to context "([^"]+)"\.?$/.exec(l))) { set("ctx", m[1]); got.ns = ""; change = true; }
    else if ((m = /^Context "([^"]+)" (?:modified|created)\.$/.exec(l))) {
      const here = /--current\b/.test(cmd) || (cur?.ctx || "") === m[1]; if (!here) continue;
      set("ctx", m[1]); set("ns", /--namespace(?:=|\s+)["']?([a-z0-9][a-z0-9\-]*)/.exec(cmd)?.[1] || ""); change = true;
    } else if ((m = /^(?:✔ )?Active namespace is "([^"]+)"\.?$/.exec(l) || /^(?:Now using|Already on|Using) project "([^"]+)"/.exec(l))) { set("ns", m[1]); change = true; }
    else if ((m = /^Context "([^"]+)" renamed to "([^"]+)"\.$/.exec(l)) && cur?.ctx === m[1]) { set("ctx", m[2]); change = true; }
    else if (/^Property "current-context" unset\.$/.test(l)) return { gone: true, change: true };
  }
  if (lines.some(l => /^CURRENT\s+NAME\s+CLUSTER\s+AUTHINFO\s+NAMESPACE$/.test(l))) for (const l of lines) { const m = /^\*\s+(\S+)\s+\S+\s+\S+(?:\s+(\S+))?$/.exec(l); if (m) { set("ctx", m[1]); set("ns", m[2] || "default"); } }
  if (/\bcurrent-context\b/.test(cmd) && !/\bunset\b/.test(cmd) && lines.length === 1 && KUBE_WORD.test(lines[0])) { set("ctx", lines[0]); if (cur?.ctx !== lines[0]) got.ns = ""; }
  // a small overview of your own: "Context: x" and "Namespace: y", both and nothing long
  if (!("ctx" in got) && !("ns" in got) && lines.length <= 15 && !/\b(?:kubectl|oc|helm|flux|k)\s+\S/.test(cmd)) {
    const find = w => { const m = lines.map(l => new RegExp(`(?:^|[\\s|│])(?:current[ -])?${w}\\s*[:=]\\s*(\\S+)`, "i").exec(l)).filter(Boolean); return m.length === 1 ? m[0][1] : ""; };
    const c = find("context"), n = find("namespace"); if (c && n && KUBE_WORD.test(c) && KUBE_WORD.test(n)) { got.ctx = c; got.ns = n; }
  }
  return "ctx" in got || "ns" in got ? { ...got, change } : null;
}
/** Context and namespace in a prompt: (⎈|ctx:ns) of kube-ps1, ☸ ctx (ns) of starship. */
function kubeInPrompt(head) {
  let m = /\(⎈[ |]*([^\s|)]+)\)/.exec(head);
  if (m) { const i = m[1].lastIndexOf(":"), ctx = i < 0 ? m[1] : m[1].slice(0, i), ns = i < 0 ? "" : m[1].slice(i + 1); return ctx === "N/A" || !KUBE_WORD.test(ctx) ? null : { ctx, ns: ns === "N/A" || !KUBE_WORD.test(ns) ? "" : ns }; }
  m = /[☸⎈] ?([\w.@:/+\-]+)(?: \(([\w\-]+)\))?/.exec(head);
  return m ? { ctx: m[1], ns: m[2] || "" } : null;
}
function setKube(t, v, how, change) {
  const was = t.kset, now = v.gone ? null : { ctx: v.ctx ?? was?.ctx ?? "", ns: v.ns ?? was?.ns ?? "", how, at: Date.now(), old: false, file: v.file };
  const differs = (was?.ctx || "") !== (now?.ctx || "") || (was?.ns || "") !== (now?.ns || "");
  t.kset = now;
  if (differs && t.kube && !t.kube.flag) t.kube = null;                  // the last command belonged to what was set before
  if (change || (differs && was)) for (const o of S.tabs.values()) if (o !== t && o.kset && !o.kset.old && sameKube(o, t) && (o.kset.file === undefined || now?.file === undefined || o.kset.file === now.file) && (o.kset.ctx !== now?.ctx || o.kset.ns !== now?.ns)) { o.kset.old = true; paintTab(o); }      // one kubeconfig, two terminals
  paintTab(t);
}
/** A command has ended: read its output, 60 lines at most. */
function kubeAfter(t, cmd, mark) {
  const b = t.term.buffer.active, end = b.baseY + b.cursorY; let text = "";
  if (mark && mark.line >= 0 && end - mark.line < 200) for (let y = mark.line + 1; y < end; y++) { const l = b.getLine(y); text += (l?.isWrapped || !text ? "" : "\n") + (l?.translateToString(!b.getLine(y + 1)?.isWrapped) ?? ""); }
  const v = kubeTold(cmd, text, t.kset);
  if (v) return setKube(t, v, "seen", v.change);
  if (t.kset && t.kset.how !== "shell" && /\buse-context\s+\S|\bset-context\s.*--current|\b(?:kubectx|kubens)\s+\S|\boc project \S|(?:export|unset|declare -x)\s+KUBECONFIG\b|^\s*KUBECONFIG=\S+\s*$/.test(cmd) && !/\s(?:-h|--help)\b/.test(cmd) && !/^(?:error|Error)\b/m.test(text)) { t.kset.old = true; paintTab(t); }      // a change without a word of success
}
/** The prompt is there, perhaps of another user or host: each has its own context. */
function kubeAtPrompt(t, head) {
  const who = kubeWho(t);
  if (who && who !== t.kubeWho) {
    if (t.kubeWho !== undefined) { (t.kubes ||= new Map()).set(t.kubeWho, [t.kube, t.kset]); [t.kube, t.kset] = t.kubes.get(who) || [null, null]; }
    t.kubeWho = who; paintTab(t);
  }
  const p = kubeInPrompt(head); if (p && (p.ctx !== t.kset?.ctx || p.ns !== t.kset?.ns || t.kset.old)) setKube(t, p, "prompt", false);
}
function kubeReports(t) {
  t.term.parser.registerOscHandler(7337, d => {
    const [ctx, ns = "", ...file] = String(d).slice(0, 2000).split(";");
    if ((ctx && !KUBE_WORD.test(ctx)) || (ns && !KUBE_WORD.test(ns))) return true;
    t.kubeSaid = performance.now(); clearTimeout(t.kubeTimer);            // it comes before the prompt, which tells whose it is
    t.kubeTimer = setTimeout(() => { if (!S.tabs.has(t.id)) return; ops.where(t); if (!ctx) { if (t.kset) setKube(t, { gone: true }, "shell", true); } else setKube(t, { ctx, ns: ns || "default", file: file.join(";") }, "shell", false); }, 120);
    return true;
  });
}
const kubeGone = t => { t.kset = null; t.kubes = null; t.kubeWho = undefined; clearTimeout(t.kubeTimer); paintTab(t); };

/** What to show: {ctx, ns, sure, tip}, or null. */
function kubeNow(t) {
  if (t.info.status !== "connected" && t.info.status !== "running") return null;
  const s = t.kset, k = t.kube;
  if (s && (s.ctx || s.ns)) {
    const time = new Date(s.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const other = k && (k.ctx || k.ns) && ((k.ctx && k.ctx !== s.ctx) || (k.ns && s.ns && k.ns !== s.ns)) ? `\nYour last command used: ${[k.ctx, k.ns].filter(Boolean).join(" / ")}` : "";
    return { ctx: s.ctx, ns: s.ns, sure: s.how !== "seen" && !s.old, set: true, old: s.old, tip: `Kubernetes context ${s.ctx || "not known"}, namespace ${s.ns || "not known"}\n${s.old ? `As of ${time}. It may have changed since, here or in another terminal`
      : s.how === "shell" ? "Reported by your shell at the last prompt" : s.how === "prompt" ? "From your prompt" : `Seen in the output of a command at ${time}. DVSynq does not notice a change by an alias or script that prints nothing`}${other}` };
  }
  return k && (k.ctx || k.ns) ? { ctx: k.ctx, ns: k.ns, sure: false, set: false, tip: `Kubernetes context ${k.ctx || "not known"}, namespace ${k.ns || "not known"}\nUsed by your last command here. What is set in this shell is not known` } : null;
}
const kubeText = v => "⎈ " + [v.ctx || (v.set ? "?" : ""), v.ns || (v.set ? "?" : "")].filter(Boolean).join(" / ") + (v.old ? " ?" : "");

// ---- the facts on a tab, the most important first
const TAB_FACTS = { root: "Root", fail: "Failed command and its exit code", run: "Running command and its time", tun: "Tunnels that do not run", errs: "Errors in the last output", kube: "Kubernetes context and namespace", far: "Another host than the session's", git: "Git branch", done: "Time of a long command", dir: "Folder, when there is nothing else" };
const shortCmd = (c, last) => { const p = /['"`(]/.test(c) && !last ? [c] : c.split(/\s*(?:;|&&)\s*/).filter(Boolean), s = (last ? p.at(-1) : p.find(x => !/^cd\s/.test(x))) || c, w = s.replace(/^\s*(?:sudo|time|nohup|watch|[A-Z_]\w*=\S*)\s+/, "").split(/\s+/).filter(x => !x.startsWith("-")); return cut((w[0] || c).split("/").pop() + (/^(?:kubectl|helm|flux|git|docker|podman|terraform|ansible-playbook|systemctl|npm|make|oc|k)$/.test(w[0]) && w[1] ? " " + w[1] : ""), 22); };
/** [{k, html, cls, tip}] of a terminal. Only what is known; nothing is asked. */
function tabFacts(t) {
  const i = t.info; if (i.status !== "connected" && i.status !== "running") return [];
  const w = t.where, r = t.run?.inner ? null : t.run, d = r ? null : t.done, ms = r ? performance.now() - r.from : 0, out = [], add = (k, html, tip, cls = "") => { if (!(S.settings?.tab_hide || []).includes(k)) out.push({ k, html, tip, cls }); };
  if (w?.root) add("root", "ROOT", "You are root here", "bad");
  if (d?.code > 0 && d.code !== 130) add("fail", `✖ ${d.code} ${esc(shortCmd(d.cmd, true))}`, `Failed with exit code ${d.code}${exitWord(d.code)}: ${cut(d.cmd, 200)}`, "bad");
  if (r && ms > 3000) add("run", `▶ ${esc(shortCmd(r.cmd))} <span class="tm">${took(Math.floor(ms / 1000) * 1000).replace(".0", "")}</span>`, `Runs for ${took(ms)}: ${cut(r.cmd, 200)}`, "run");
  const tn = i.tunnels || [], down = tn.filter(x => !x.running).length; if (down) add("tun", `⇄ ${tn.length - down}/${tn.length}`, `${down} of ${tn.length} port forwards do not run`, "bad");
  if (d?.errs && !(d.code > 0)) add("errs", `${d.errs}${d.errs > 98 ? "+" : ""} error${d.errs === 1 ? "" : "s"}`, `Lines with an error in the output of: ${cut(d.cmd, 200)}`, "bad");
  const k = kubeNow(t); if (k) add("kube", `<i>⎈</i>${k.ctx || k.set ? `<span class="kc">${esc(k.ctx || "?")}</span>` : ""}${k.ns || k.set ? `<span class="kn">${k.ctx || k.set ? "/ " : ""}${esc(k.ns || "?")}</span>` : ""}${k.old ? "<b>?</b>" : ""}`, [kubeText(k), ...k.tip.split("\n").slice(1)].join("\n"), k.sure ? "" : "unsure");
  if (w?.far) add("far", `↪ ${esc(cut(w.host, 26))}`, "You went further to " + w.host);
  if (w?.git) add("git", `⑂ ${esc(cut(w.git, 22))}`, "Git branch " + w.git);
  if (d && d.ms >= 15000 && !(d.code > 0) && !d.errs) add("done", `⏱ ${took(d.ms)}`, `${cut(d.cmd, 200)}: took ${took(d.ms)}`);
  if (!out.length && w?.dir) add("dir", esc(cutLeft(w.dir, 34)), "Folder " + w.dir, "dim");
  return out;
}
function paintTab(t, drawn = null) {
  if (t.hud && !drawn) hudDraw(t);
  const el = drawn || $(`.tab[data-tid="${CSS.escape(t.id)}"]`), box = el && $(".t-facts", el); if (!box) return;
  const all = tabFacts(t), html = cleanOn() ? "" : all.map(x => `<span class="tf tf-${x.k} ${x.cls}">${x.html}</span>`).join(""), tip = all.map(x => x.tip).join("\n");
  if (box._html !== html) { box._html = html; box.innerHTML = html; }
  if (t.factTip !== tip) t.factTip = tip;
}
const paintTabs = () => { for (const t of S.tabs.values()) paintTab(t); };
setInterval(() => {                                         // the time of a running command; and what the prompt says, also in tabs you do not see
  if (document.hidden) return;
  for (const t of S.tabs.values()) { if (t.term.buffer.active.type !== "alternate" && t.info.status === "connected" && !(infoOn() && t.id === S.active)) ops.where(t); paintTab(t); }
}, 1000);
const setClean = guard(async on => { S.settings = await post("/api/settings", { clean_look: on }); applySettings(); paintTabs(); renderStatus(); S.tabs.forEach(LineTimes.paint); requestAnimationFrame(() => S.tabs.forEach(fitTab)); });
const toggleMode = () => setClean(!cleanOn());
function drawLookToggle() {
  const b = $("#look-toggle"), on = cleanOn(); b.setAttribute("aria-checked", !on); delete b._title;
  b.title = on ? "Normal mode: a plain terminal, with only the name of each session.\nClick for DevOps mode: Kubernetes context, commands, errors, tunnels and times (Ctrl+Shift+F12)" : "DevOps mode: Kubernetes context, commands, errors, tunnels and times on the tabs and above the terminal.\nClick for Normal mode: a plain terminal (Ctrl+Shift+F12)";
}
$("#look-toggle").onclick = toggleMode;
document.addEventListener("keydown", e => { if (e.key === "F12" && e.ctrlKey && e.shiftKey && !e.altKey) { e.preventDefault(); e.stopImmediatePropagation(); if (!e.repeat) toggleMode(); } }, true);
/** SAFE: questions before red commands, before several lines are pasted and before a new production server is trusted. Off: a terminal without them. */
const safeOn = () => S.settings?.prod_guard !== false;
const setSafe = guard(async on => {
  await setSetting({ prod_guard: on }); drawSafeToggle();
  toast(on ? "Safe is on: DVSynq asks before red commands on production or on several terminals, and before it pastes several lines" : "Safe is off: commands and pasted lines go straight to the terminal, also on production", on ? "ok" : "warn", "", 5000);
});
function drawSafeToggle() {
  const b = $("#safe-toggle"), on = safeOn(); b.setAttribute("aria-checked", on); $("span", b).textContent = on ? "Safe on" : "Safe off"; delete b._title;
  b.title = on ? "Safe: DVSynq asks before red commands on production or on several terminals, and before it pastes several lines.\nClick to turn these questions off" : "Safe is off: commands and pasted lines go straight to the terminal, also on production.\nClick to turn the questions on";
}
$("#safe-toggle").onclick = () => setSafe(!safeOn());
const tabFactMenu = () => { const h = S.settings.tab_hide || []; return [...Object.entries(TAB_FACTS).map(([k, n]) => [ck(!h.includes(k)) + n, async () => { await setSetting({ tab_hide: h.includes(k) ? h.filter(x => x !== k) : [...h, k] }); paintTabs(); }]), "-", ["Show everything", async () => { await setSetting({ tab_hide: [] }); paintTabs(); }]]; };
function kubeMenu(t) {
  const v = kubeNow(t) || {}, copy = s => [`Copy  ${cut(s, 40)}`, () => { clipWrite(s); toast("Copied", "ok", "", 1000); }], open = (title, values = {}) => [title, () => { if (t.id !== S.active) activate(t.id); deck({ title, values }); }];
  return [...(v.ctx ? [copy(v.ctx)] : []), ...(v.ns ? [copy(v.ns)] : []), ...(v.ctx || v.ns ? ["-"] : []), open("Contexts"), open("Switch the context"), open("Set the default namespace"), "-",
    open("Show the current Kubernetes context on the tab, exactly (bash)"), open("Show the current Kubernetes context on the tab, exactly (zsh)")];
}
