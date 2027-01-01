/* DevOps features of the terminal: command deck, commands for what you Ctrl+click, output as table or tree, question before a red command on production,
   time of the last command, Kubernetes context, jumping between commands and errors. All of it reads the screen of this window.
   Commands are only typed at the prompt. The user presses Enter. Loaded after tools.js. */
"use strict";

// ---- reading the screen
const PROMPT = /^((?:\((?:[\w.\- ]{1,40}|⎈[^)\n]{1,200})\) ?)?(?:\[[^\]\n]{1,90}\]|PS [^>\n]{1,160}|[A-Za-z]:\\[^>\n]{0,160}|[\w.\-]+@[\w.\-]+[^$#%>❯\n]{0,120}|(?:ba|z|k|da)?sh-[\d.]+|[\w.\-]{1,30}(?=[>=#$]))?[ ]?(?:[$#%❯➜>]|=[#>]) )(.*)$/;
// Prompts of zsh and fish themes. Each has a mark that program output hardly ever has in this place
const THEMED = [
  /^([^\n]*\ue0b0 )(.*)$/,                                              // powerline: agnoster and its relatives
  /^(➜ {1,2}[\w.\-]+@[\w.\-]+ {1,2}\S+ (?:git:\([^)\n]*\) (?:[^\w\s$#~\/.\-] )?)?)(.*)$/,
  /^(➜ {2}\S+ (?:(?:git:)?\([^)\n]*\) (?:[^\w\s$#~\/.\-] )?)?)(.*)$/,                                                        // robbyrussell, the default of Oh My Zsh
  /^([╰└][─-]*(?:\[[^\]\n]{1,60}\][─-]*(?: ?<[^>\n]{1,80}>)?[$#%>❯➤±➜]{0,2}|[$#%>❯➤±➜]{1,2}) )(.*)$/,              // two lines: bira, Kali. Not └── of tree
  /^((?:(?=[^\n»⇒➤➭ᐅ]*[~\/@:‹(•])[^\n»⇒➤➭ᐅ]{0,120}[^\n»⇒➤➭ᐅ\w,;.])?[»⇒➤➭ᐅ] )(.*)$/,
  /^((?=[^\n]{0,120}?(?:[~\/([‹]))(?:[\w.\-]+:(?=[\w~\/]))?(?:[~\/]?[\w.\-~]+(?:\/[\w.\-]*)*|~|(?:\[[^\]\n]{1,80}\])+) {0,2}(?:[(\[‹][\w.\-\/]+[^\w)\]›\n]{0,4}[)\]›])? ?[$%] )(.*)$/,     // ~/shop (main) $
];
const splitPrompt = line => {
  if (!/[$#%❯➜>\ue0b0»⇒➤➭ᐅ╰└]/.test(line) || /^\s?-+> (?!%)/.test(line)) return null;      // -> Running in 3f2a
  let m = /^[➜\ue0b0╰└]/.test(line) ? null : PROMPT.exec(line);
  for (let i = 0; !m && i < THEMED.length; i++) m = THEMED[i].exec(line);
  m ||= PROMPT.exec(line) || /^([A-Za-z]:\\[^>\n]{0,160}>)(.*)$/.exec(line);
  return m ? { head: m[1], cmd: m[2] } : null;
};
function cursorLine(t) {
  const b = t.term.buffer.active; let y = b.baseY + b.cursorY, s = "";
  while (y > 0 && b.getLine(y)?.isWrapped) y--;
  for (let i = y; i === y || (i < b.length && b.getLine(i)?.isWrapped); i++) s += b.getLine(i)?.translateToString(false) ?? "";      // after a clear, xterm still hands out old lines beyond b.length
  // a prompt on the right side (time, branch) is not part of the line
  if (s.trimEnd().length >= t.term.cols - 2 && s.length <= t.term.cols) { const m = /^(.*?\S) {4,}\S(?:.{0,78}\S)?\s*$/.exec(s), at = b.cursorX; if (m && m[1].length <= at + 60 && s.slice(at).trimStart() !== s.slice(at)) s = m[1] + " "; }
  return { row: y, text: s.trimEnd() + (/ $/.test(s) ? " " : "") };
}
const lineAbove = t => { const c = cursorLine(t).row; return c ? t.term.buffer.active.getLine(c - 1)?.translateToString(true).replace(/ {4,}\S.*$/, "") || "" : ""; };
const promptKey = head => /^➜/.test(head) ? "➜" : /^[╰└]/.test(head) ? head[0] : /\ue0b0/.test(head) ? "\ue0b0" : (/^(?:\([^)]*\) ?)?(\[?[\w.\-]+@[\w.\-]+|PS |[A-Za-z]:\\|[\w.\-]*)/.exec(head)?.[1] || "") + head.trim().at(-1);
/** The commands on the screen: [{row, head, cmd, from, to}], from..to = its output as lines of logicalLines. */
function screenCommands(t, lines = logicalLines(t)) {
  const now = splitPrompt(cursorLine(t).text), key = now ? promptKey(now.head) : null, out = [];
  lines.forEach((l, i) => {
    const p = splitPrompt(l.text + " "); if (!p || (key && promptKey(p.head) !== key)) return;
    if (out.length) out.at(-1).to = i - 1;
    out.push({ i, row: l.row, head: p.head, cmd: p.cmd.trim(), from: i + 1, to: lines.length - 1 });
  });
  return out;
}
function lastOutput(t) {
  const sel = t.term.getSelection(); if (sel.includes("\n")) return { cmd: "Selection", text: sel };
  const lines = logicalLines(t), done = screenCommands(t, lines).filter(c => c.cmd && c.to >= c.from);
  const c = done.at(-1);
  if (!c) {                                                // "clear; kubectl get pods" wipes its own line: everything above the prompt is the output
    const here = cursorLine(t), above = splitPrompt(here.text) ? lines.filter(l => l.row < here.row).map(l => l.text.trimEnd()).join("\n").trim() : "";
    return above && !screenCommands(t, lines).some(x => x.row < here.row) ? { cmd: "Screen", text: above } : null;
  }
  return { cmd: c.cmd, text: lines.slice(c.from, c.to + 1).map(l => l.text.trimEnd()).join("\n") };
}

// ---- what is what: pods, services, addresses …
const HASH = "[bcdfghjklmnpqrstvwxz2456789]", RX_POD = new RegExp(`\\b[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?-(?:[a-f0-9]{8,10}|${HASH}{8,10})-${HASH}{5}\\b`, "g");
const TOKENS = [
  ["pod", RX_POD], ["unit", /\b[\w@.\-]+\.(?:service|timer|socket|mount|target)\b/g], ["image", /(?<![\w.\-/])(?:[a-z0-9][a-z0-9.\-]*(?::\d+)?\/)(?:[a-z0-9][\w.\-]*\/)*(?!\d+(?:[.:]\d+)|[\w.\-]*\.(?:log|txt|out|java|go|py|js|c|cpp|conf|yaml|yml|json|xml):\d)[a-z][\w.\-]*(?::[A-Za-z0-9_][\w.\-]*(?:@sha256:[a-f0-9]{64})?|@sha256:[a-f0-9]{64})/g],
  ["ip", /(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?::\d{1,5})?(?![\d.])/g], ["path", /(?<![\w.:/~-])(?!\/\d{1,3}(?:\.\d{1,3}){3}(?![\w.]))~?\/[\w.@+-]+(?:\/[\w.@+-]+)*(?<!\.)/g],
];
const KIND_NAME = /(?<![\w./-])(pods?|po|deployments?(?:\.apps)?|deploy|services?|svc|nodes?|no)\/([a-z0-9](?:[a-z0-9.\-]*[a-z0-9])?)(?![\w/:])/g, KIND_OF = { po: "pod", no: "node", sv: "service", se: "service", de: "deployment" };
const HEADS = [[/^(NAMESPACE\s+)?NAME\s+READY\s+STATUS/, "pod"], [/^(NAMESPACE\s+)?NAME\s+READY\s+UP-TO-DATE/, "deployment"], [/^(NAMESPACE\s+)?NAME\s+TYPE\s+CLUSTER-IP/, "service"], [/^()NAME\s+STATUS\s+ROLES/, "node"],
  [/^()NAME\s+STATUS\s+AGE\s*$/, "namespace"], [/^()NAME\s+NAMESPACE\s+REVISION/, "release"], [/^()CONTAINER ID\s+IMAGE/, "container"], [/^(CURRENT\s+)NAME\s+CLUSTER/, "context"]];
const SAFE_VALUE = /^[\w.\-:/@~+=,]+$/;
function rowOf(head, text) {                               // one line of a kubectl, helm or docker table
  for (const [rx, kind] of HEADS) {
    const m = rx.exec(head); if (!m) continue;
    const w = text.trim().split(/\s+/);
    if (kind === "container") { const name = /(\S+)\s*$/.exec(text)?.[1]; return name ? { kind, name } : null; }
    if (kind === "context") { const n = text.replace(/^\*/, " ").trim().split(/\s+/)[0]; return n ? { kind, name: n } : null; }
    if (kind === "release") return w[1] ? { kind, name: w[0], ns: w[1] } : null;
    return m[1] ? (w[1] ? { kind, name: w[1], ns: w[0] } : null) : w[0] ? { kind, name: w[0] } : null;
  }
  return null;
}
function harvest(t) {                                      // newest first
  const got = {}, add = (k, v) => { if (v && SAFE_VALUE.test(v) && v.length < 200) { const a = got[k] ||= []; const i = a.indexOf(v); if (i >= 0) a.splice(i, 1); a.unshift(v); } };
  let head = "", cmdNs = "";
  for (const { text } of logicalLines(t).slice(-4000)) {
    if (splitPrompt(text + " ")) { head = ""; const p = kubeOf(text); cmdNs = p.ns; if (p.ns) add("namespace", p.ns); if (p.ctx) add("context", p.ctx); }
    if (HEADS.some(([rx]) => rx.test(text))) { head = text; continue; }
    if (!text.trim()) head = "";
    const r = head && rowOf(head, text); if (r) { add(r.kind, r.name); if (r.ns) { add("namespace", r.ns); (got.nsOf ||= {})[r.name] = r.ns; } else if (cmdNs) (got.nsOf ||= {})[r.name] = cmdNs; }
    for (const m of text.matchAll(KIND_NAME)) add(KIND_OF[m[1].slice(0, 2)], m[2]);
    for (const [kind, rx] of TOKENS) for (const m of text.matchAll(rx)) { if (kind === "ip") { const [ip, port] = m[0].split(":"); add("ip", ip); add("port", port); } else add(kind, m[0]); }
    const c = /^(?:commit )?([0-9a-f]{7,40})\b/.exec(text); if (c && /[a-f]/.test(c[1]) && /\d/.test(c[1])) add("commit", c[1]);
    for (const m of text.matchAll(/\bhttps?:\/\/[\w.\-:/~]+/g)) { add("url", m[0]); add("host", m[0].split("/")[2].split(":")[0]); }
  }
  return got;
}
function kubeOf(line) {                                    // only from the kubectl part: not from "| head -n 3" or from a command inside a container
  const parts = line.replace(/'[^']*'|"[^"]*"/g, q => /^.[\w.@:/\-]+.$/.test(q) ? q.slice(1, -1) : "''").split(/\|\||&&|[;|]/).map(p => p.split(/ -- | --$/)[0]).filter(p => /(?:^|[\s/$#%>❯])(?:kubectl|helm|flux|oc|k|kubectx|kubens)\s/.test(p + " "));
  let ctx = "", ns = "";
  for (const p of parts) {
    ctx = /(?:--context[ =]|--kube-context[ =]|\buse-context |\bkubectx )([\w.@:/\-]+)(?=\s|$)/.exec(p)?.[1] || ctx;
    ns = /\s(?:-n[ =]?|--namespace[ =])([a-z0-9][a-z0-9\-]*)(?=\s|$)/.exec(p)?.[1] || /\bkubens ([a-z0-9][a-z0-9\-]*)(?=\s|$)/.exec(p)?.[1] || ns;
  }
  return { ctx, ns, kube: parts.length > 0 };
}

// ---- typing at the prompt, never running
function typeCommand(cmd, t = S.tabs.get(S.active)) {
  if (!t || t.info.status !== "connected") { clipWrite(cmd); toast("No connected terminal here. The command was copied.", "warn"); return false; }
  const p = t.term.buffer.active.type === "alternate" ? null : splitPrompt(cursorLine(t).text);
  if (!p || p.cmd.trim()) { clipWrite(cmd); toast(p ? "There is already text at the prompt. The command was copied instead." : "The terminal is busy. The command was copied instead.", "warn"); return false; }
  const clean = cmd.replace(/[\x00-\x1f\x7f]+/g, " ");       // one line, without Enter
  t.input = (t.input || "") + clean;
  const r = captureRoute([t.id]); if (!r) return false;
  sendRoute(r, clean); t.term.scrollToBottom(); t.term.focus();
  return true;
}
const shellQuote = v => SAFE_VALUE.test(v) ? v : "'" + v.replace(/'/g, "'\\''") + "'";
function deckFill(cmd, vals) {
  let out = "", i = 0, quote = "";
  const rx = /\{(\w+)\}/y;
  while (i < cmd.length) {
    rx.lastIndex = i; const m = rx.exec(cmd);
    if (m && DECK_FIELDS[m[1]]) {
      const n = m[1], v = String(vals[n] ?? "").replace(/[\x00-\x1f\x7f]+/g, " ").trim();
      if (n === "ctx" || n === "ns") out += v ? (n === "ctx" ? " --context " : " -n ") + shellQuote(v) : "";
      else if (!v) out += `<${DECK_FIELDS[n][0].toLowerCase()}>`;
      else out += quote === "'" ? v.replace(/'/g, "'\\''") : shellQuote(v);         // inside '…' only a quote can end the text
      i = rx.lastIndex; continue;
    }
    const ch = cmd[i++]; if (ch === "'" && quote !== '"') quote = quote ? "" : "'"; else if (ch === '"' && quote !== "'") quote = quote ? "" : '"';
    out += ch;
  }
  return out;
}
const deckFields = cmd => [...new Set([...cmd.matchAll(/\{(\w+)\}/g)].map(m => m[1]).filter(n => DECK_FIELDS[n]))];

// ---- command deck
function deck(preset = {}) {
  const t = S.tabs.get(S.active), seen = t ? harvest(t) : {}, known = { ctx: t?.kube?.flag ? t.kube.ctx : "", ns: t?.kube?.ns || "", ...preset.values };
  let recent = []; try { recent = JSON.parse(localStorage.getItem("dvsynq_deck") || "[]"); } catch (e) { /* private mode */ }
  const areas = [...new Set(DECK.map(d => d.area))]; let area = "", list = [], cur = null;
  const m = family("commands", "library", modal(`⌨ Commands <span class="muted small">${DECK.length} commands. They are typed at your prompt; you press Enter</span>`, `<input id="dk-q" type="search" placeholder="Find: pod logs, restart, certificate, port …" aria-label="Find a command" spellcheck="false" autocomplete="off">
    <div id="dk-areas" class="row wrap">${["All", ...areas].map(a => `<button type="button" class="btn small" data-a="${a === "All" ? "" : a}">${a}</button>`).join("")}</div>
    <div class="dk"><div id="dk-list" role="listbox" aria-label="Commands"></div><div id="dk-side"><div class="form" id="dk-form"></div><label class="muted small">Command <span id="dk-risk"></span></label><pre class="out" id="dk-prev"></pre></div></div>`,
    [["Type at the prompt", "primary", () => use(c => typeCommand(c))], ["Copy", "", () => use(c => { clipWrite(c); toast("Copied", "ok", "", 1000); return true; })],
     ["Save as snippet", "", () => use(async c => { S.state.snippets.push({ id: "u" + Date.now().toString(36), name: cur.title, command: c, folder: "Deck" }); saveSnippets(); toast("Saved in Snippets, folder Deck", "ok"); return true; })]], { wide: true }));
  const el = s => $(s, m.el), vals = () => Object.fromEntries($$("[data-f]", m.el).map(i => [i.dataset.f, i.value]));
  function use(fn) {
    if (!cur) return false;
    const empty = $$("[data-f]", m.el).find(i => !i.value.trim() && !["ctx", "ns"].includes(i.dataset.f));
    if (empty) { empty.focus(); toast(`Fill in: ${DECK_FIELDS[empty.dataset.f][0]}`, "warn"); return false; }
    try { localStorage.setItem("dvsynq_deck", JSON.stringify([cur.title, ...recent.filter(x => x !== cur.title)].slice(0, 12))); } catch (e) { /* private mode */ }
    const c = deckFill(cur.cmd, vals()); m.close(); return fn(c);
  }
  async function preview() {
    if (!cur) { el("#dk-prev").textContent = ""; el("#dk-risk").innerHTML = ""; return; }
    const c = deckFill(cur.cmd, vals()); el("#dk-prev").textContent = c;
    try { const [r] = await risksOf([c]); if (el("#dk-prev")?.textContent === c) el("#dk-risk").innerHTML = riskTag(r) + (t?.info.prod && riskOf(r) === "danger" ? ' <b class="prod-tag">PROD</b>' : ""); } catch (e) { /* engine restarting */ }
  }
  function choose(d) {
    cur = d; $$(".dk-i", m.el).forEach((x, i) => { x.classList.toggle("sel", list[i] === d); x.setAttribute("aria-selected", list[i] === d); if (list[i] === d) x.scrollIntoView({ block: "nearest" }); });
    el("#dk-form").innerHTML = !d ? "" : deckFields(d.cmd).map(n => {
      const [label, eg, kinds] = DECK_FIELDS[n], opts = [...new Set(kinds.flatMap(k => seen[k] || []))].slice(0, 40), v = known[n] ?? DECK_DEFAULT[n] ?? (kinds.length === 1 && !["ctx", "ns", "path", "port"].includes(n) ? opts[0] || "" : "");
      return `<label>${esc(label)}</label><input data-f="${n}" value="${esc(v)}" list="dk-l-${n}" placeholder="${esc(eg)}" spellcheck="false" autocomplete="off"><datalist id="dk-l-${n}">${opts.map(o => `<option value="${esc(o)}">`).join("")}</datalist>`;
    }).join("");
    $$("[data-f]", m.el).forEach(i => i.oninput = () => { known[i.dataset.f] = i.value; preview(); });
    preview();
  }
  function show() {
    const words = el("#dk-q").value.toLowerCase().split(/\s+/).filter(Boolean);
    list = DECK.filter(d => (!area || d.area === area) && (!preset.kinds || words.length || area || preset.kinds.some(k => d.cmd.includes(`{${k}}`))) && words.every(w => (d.area + " " + d.title + " " + d.cmd).toLowerCase().includes(w)));
    const at = d => { const i = recent.indexOf(d.title); return i < 0 ? 99 : i; }, inTitle = d => words.length && words.every(w => d.title.toLowerCase().includes(w)) ? 0 : 1;
    list.sort((a, b) => words.length ? inTitle(a) - inTitle(b) || at(a) - at(b) : at(a) - at(b));
    el("#dk-list").innerHTML = list.map((d, i) => `<div class="dk-i" role="option" data-i="${i}"><b>${esc(d.title)}</b><span class="muted small">${at(d) < 99 && !words.length ? "recent · " : ""}${esc(d.area)}</span></div>`).join("") || `<p class="muted">Nothing found.</p>`;
    $$("#dk-areas .btn", m.el).forEach(b => b.classList.toggle("on", b.dataset.a === area));
    choose(list[0] || null);
  }
  el("#dk-q").oninput = show;
  el("#dk-q").onkeydown = e => {
    const i = list.indexOf(cur), go = { ArrowDown: 1, ArrowUp: -1, PageDown: 8, PageUp: -8 }[e.key];
    if (go) { e.preventDefault(); choose(list[Math.max(0, Math.min(list.length - 1, i + go))] || null); }
    else if (e.key === "Enter") { e.preventDefault(); $(".mf .btn.primary", m.el).click(); }
  };
  el("#dk-areas").onclick = e => { const b = e.target.closest("[data-a]"); if (b) { area = b.dataset.a; show(); el("#dk-q").focus(); } };
  el("#dk-list").onclick = e => { const x = e.target.closest(".dk-i"); if (x) choose(list[+x.dataset.i]); };
  el("#dk-list").ondblclick = e => { if (e.target.closest(".dk-i")) $(".mf .btn.primary", m.el).click(); };
  if (preset.title) el("#dk-q").value = preset.title;
  show(); if (preset.title) choose(list.find(d => d.title === preset.title) || list[0]);
  el("#dk-q").focus();
}

// ---- Ctrl + click on something in the output
const CLICK = {
  pod: ["Describe a pod", "Follow the log of a pod", "Log of the container before the restart", "Errors in the log of a pod", "Events of one pod", "Why did it stop: last state of every container", "Open a shell in a pod", "YAML of a pod", "Delete a pod (it is created again)"],
  deployment: ["Watch a rollout", "History of a rollout", "Log of a deployment", "Restart a deployment", "Roll back a deployment"], service: ["Pods behind a service", "Forward a local port to a service"],
  node: ["Describe a node", "Pods on a node", "Take no new pods on a node", "Empty a node for maintenance"], unit: ["Status of a service", "Journal of a service, follow", "Definition of a service", "Restart a service"],
  release: ["Status of a release", "History of a release", "Values that were set"], container: ["Follow the log of a container", "Open a shell in a container", "State, IP and mounts of a container", "Restart a container"],
  ip: ["Is a port open", "Which way to an address", "Watch traffic of a host"], path: ["Follow a system log file", "Biggest folders", "Search in all files of a folder", "Who uses a file or folder"], image: ["Layers of an image"], context: ["Switch the context"], namespace: ["Set the default namespace"],
};
const FIELD_OF = { deployment: "deploy" };
async function clickMenu(e, hit, t) {
  const field = FIELD_OF[hit.kind] || hit.kind, values = { [field]: hit.name, ctx: t.kube?.flag ? t.kube.ctx : "", ns: hit.ns || t.kube?.ns || "", ...(hit.port ? { port: hit.port } : {}) };
  const items = (CLICK[hit.kind] || []).map(x => DECK.find(d => d.title === x)).filter(Boolean), filled = items.map(d => deckFill(d.cmd, { ...DECK_DEFAULT, ...values }));
  let risks = []; try { risks = await risksOf(filled); } catch (x) { /* engine restarting: no colours */ }
  await new Promise(ok => setTimeout(ok));                  // the click that belongs to this mouse button must be over, it closes menus
  menu(e, [["Copy " + hit.name, () => clipWrite(hit.name)], "-",
    ...items.map((d, i) => { const open = /<[a-z ()]+>/.test(filled[i]);
      return [`${{ safe: "🟢", check: "🟠", danger: "🔴" }[riskOf(risks[i])] || ""} ${d.title.replace(/ \(.*\)$/, "")}${open ? "…" : ""}`, () => open ? deck({ values, kinds: [field] }) : typeCommand(filled[i], t)]; }), "-",
    ["More commands…", () => deck({ values, kinds: [field] })]], false);
}
function tokensAt(t, y) {                                  // y = buffer row (from 0); → [{kind, name, ns, start, end, row, parts}]
  const b = t.term.buffer.active; let row = y; while (row > 0 && b.getLine(row)?.isWrapped) row--;
  const parts = []; for (let i = row; i === row || (i < b.length && b.getLine(i)?.isWrapped); i++) { const l = b.getLine(i); if (!l) break; parts.push(l.translateToString(false)); }
  const text = parts.join("").trimEnd(), out = [], free = (a, z) => !out.some(o => a < o.end && z > o.start);
  if (!text) return out;
  let head = "";
  if (!splitPrompt(text + " ")) for (let i = row - 1, n = 0; i >= 0 && n < 600; i--, n++) { const s = b.getLine(i)?.translateToString(true) || ""; if (!s.trim() || splitPrompt(s + " ")) break; if (HEADS.some(([rx]) => rx.test(s))) { head = s; break; } }
  const r = head && rowOf(head, text);
  if (r && SAFE_VALUE.test(r.name)) { const start = r.kind === "container" ? text.lastIndexOf(r.name) : text.indexOf(r.name, r.ns && r.kind !== "release" ? text.indexOf(r.ns) + r.ns.length : 0); if (start >= 0) out.push({ ...r, start, end: start + r.name.length }); }
  const mine = kubeOf(text).ns;
  for (const m of text.matchAll(KIND_NAME)) if (free(m.index, m.index + m[0].length)) out.push({ kind: KIND_OF[m[1].slice(0, 2)], name: m[2], ns: mine || r?.ns || "", start: m.index, end: m.index + m[0].length });
  for (const [kind, rx] of TOKENS) for (const m of text.matchAll(rx)) {
    if (!free(m.index, m.index + m[0].length)) continue;
    if (kind === "path" && /https?:$/.test(text.slice(0, m.index))) continue;
    const [name, port] = kind === "ip" ? m[0].split(":") : [m[0]];
    out.push({ kind, name, port, ns: kind === "pod" ? r?.ns || mine : "", start: m.index, end: m.index + m[0].length });
  }
  return out.map(o => ({ ...o, row, cols: t.term.cols }));
}

// ---- output as a table or a tree
/** All tables in an output: [{title, head, rows}]. No line of a table is left out. Checked against real outputs of 40 programs in tests/test_v152.py. */
function parseTables(text) {
  const lines = text.replace(/\r/g, "").split("\n").map(l => l.replace(/\t+/g, m => "  ".repeat(m.length)).trimEnd()), blocks = [[]];
  const rule = l => /^[\s|+\-=─═]+$/.test(l) && /[-=─═]/.test(l), words = l => [...l.matchAll(/\S+/g)].map(m => ({ w: m[0], a: m.index, z: m.index + m[0].length }));
  for (const l of lines) { if (/^(Warning: |Defaulted container |Flag --|W\d{4} \d\d:)/.test(l)) continue;      // kubectl puts these above the table
    if (!l.trim()) { if (blocks.at(-1).length) blocks.push([]); continue; } if (/^(Active [A-Z]|Chain |Kernel )/.test(l) && blocks.at(-1).length) blocks.push([]); blocks.at(-1).push(l); }
  const KNOWN = /^\s*(num\s+)?(pkts\s+bytes\s+)?target\s+prot\s+opt\b|^Filesystem\s|^\s*total\s+used\s+free\b|^Netid\s+State\b|^\s*[A-Z]*\s*PID\s|\bCPU\s+(%|intr|\S+\/s)/;
  // a line of names: no numbers, addresses, paths or assignments in it, and either capitals or numbers in the lines below
  const names = (l, below, b) => {
    const w = words(l).map(x => x.w); if (b && rule(b)) return w.length > 1; if (KNOWN.test(l) || w.filter(x => /^%[a-z]/i.test(x)).length > 2) return true; if (w.length < 2 || w.length > 60 || /^(Active|Chain|Kernel|Linux|procs|disk-)\b/.test(l.trim()) || w.some(x => /^[\d.,:/~\-<"'\[]|=|^\S{40}/.test(x) && !/^\d+m?$|^%/.test(x) && x !== "-") || w.some(x => /^\d+$/.test(x))) return false;
    const caps = w.filter(x => /^[A-Z][A-Z%()/:_-]+$/.test(x)).length;
    return caps >= 2 || (caps && w.length === 2 && /^[A-Z ]+$/.test(l.trim())) || (w.length > 2 && below.some(x => /\d/.test(x)) && !/^\S+:?\s+\S+\s+(on|at|from)\s/.test(l) && !/[.!?:]$/.test(l));
  };
  const tables = [];
  for (const b of blocks) {
    if (b[0]?.split("|").length > 2 && b.length > 1) {      // psql, mysql, Markdown
      const c = b.filter(l => l.includes("|") && !rule(l)).map(l => l.replace(/^\s*\||\|\s*$/g, "").split("|").map(x => x.trim())), n = c[0]?.length;
      if (c.length > 1 && c.filter(x => x.length === n).length >= c.length * .8) { tables.push({ head: c[0], rows: c.slice(1).map(x => [...x.slice(0, n - 1), x.slice(n - 1).join("|")]) }); continue; }
    }
    if (b.length < 4 && KNOWN.test(b.at(-1))) continue;       // names, and nothing below
    const k = b.slice(0, 4).findIndex((l, i) => b.length > i + 1 && names(l, b.slice(i + 1, i + 8), b[i + 1]));
    if (k >= 0) { const rows = b.slice(k + 1).filter(l => !rule(l)); if (rows.length) tables.push({ title: k ? b.slice(0, k).find(l => !/^\s*(procs|disk)?-/.test(l))?.trim() : "", named: true, ...columns(b[k], rows) }); }
    else { const t = nameless(b); if (t) tables.push(t); }
  }
  const named = tables.filter(t => t.named); return named.length ? named : tables;

  function columns(h, rows) {
    const TWO = /^(Mounted on|(Local|Foreign|Peer) Address(:Port)?|PID.Program name|Next Hop|Network Destination|CONTAINER ID|IMAGE ID|NOMINATED NODE|READINESS GATES|CREATED (BY|AT)|UNIT FILE|(VENDOR )?PRESET|APP VERSION|POD ID|DISK USAGE|CONTENT SIZE)$/;
    h = h.replace("Address:PortProcess", "Address:Port Process");
    const hw = [], all = rows.map(words);
    for (const x of words(h)) { const last = hw.at(-1); if (last && x.a - last.z === 1 && TWO.test(last.w + " " + x.w)) { last.w += " " + x.w; last.z = x.z; } else hw.push(x); }
    // 0. kubectl, docker, helm: names divided by two or more spaces, everything starts under its name. "LAST SEEN" is one name, unless its cells have two words too
    const big = [...h.matchAll(/\S+(?: \S+)*/g)].map(m => ({ x: m.index, n: m[0] }));
    if (big.length > 1 && !/[a-z]{3}/.test(h.replace(/\(\w+\)/g, "")) && rows.every(l => big.every((c, i) => !i || l.length <= c.x || l[c.x - 1] === " "))) {
      const cut = rows.map(l => big.map((c, i) => l.slice(i ? c.x : 0, big[i + 1]?.x).trim())), half = c => c.n.split(" ").length;
      if (!big.some((c, i) => half(c) > 1 && !/[/%]/.test(c.n) && cut.every(r => r[i].split(/\s+/).length >= half(c)))) return { head: big.map(c => c.n), rows: cut };
    }
    // 1. as many words as names in every line
    if (all.every(r => r.length === hw.length)) return { head: hw.map(x => x.w), rows: all.map(r => r.map(x => x.w)) };
    // 2. positions that are blank in (nearly) every line divide the columns
    const width = Math.max(h.length, ...rows.map(l => l.length)), used = new Int32Array(width + 1);
    for (const l of [h, ...rows]) for (let i = 0; i < l.length; i++) if (l[i] !== " ") used[i]++;
    for (const slack of [0, Math.floor(rows.length * .03)]) {
      const seg = []; let a = -1;
      for (let i = 0; i <= width; i++) { const on = i < width && (used[i] > slack || h[i] > " "); if (on && a < 0) a = i; if (!on && a >= 0) { seg.push([a, i]); a = -1; } }
      const cols = [];                                      // a strip without a name belongs to the column before it
      for (const [x, z] of seg) { const n = h.slice(x, z).trim(), same = cols.length && hw.some(w => w.a < cols.at(-1).z && w.z > x); if ((!n || same) && cols.length) cols.at(-1).z = z; else cols.push({ x, z, n }); }
      // a strip under several names: its words go to them one by one, the rest to the last
      for (const c of cols) c.names = hw.filter(w => w.a < c.z && w.z > c.x).map(w => w.w);
      if (cols.length < 2) continue;
      const cells = all.map(r => { const c = cols.map(() => []); let i = 0; for (const t of r) { while (i < cols.length - 1 && t.a >= cols[i + 1].x) i++; c[i].push(t.w); } return c; });
      if (cells.some(r => r.some((c, i) => cols[i].names.length > 1 && c.length < cols[i].names.length))) continue;
      if (slack && all.some(r => r.some(t => cols.some((c, i) => i && t.a < c.x - 1 && t.z > c.x)))) { const n = hw.length; if (all.some((r, q) => r.length < n && r.some(t => cols.some((c, i) => i && t.a < c.x - 1 && t.z > c.x)))) continue; }
      return { head: cols.flatMap(c => c.names.length ? c.names : [" "]), rows: cells.map(r => r.flatMap((c, i) => { const k = cols[i].names.length; return k > 1 ? [...c.slice(0, k - 1), c.slice(k - 1).join(" ")] : [c.join(" ")]; })) };
    }
    // 3. word by word: a word goes under the name it stands under; when a line has enough words, in order, and the rest into the last column
    const n = hw.length;
    return { head: hw.map(x => x.w), rows: all.map(r => {
      if (r.length >= n) return [...r.slice(0, n - 1).map(x => x.w), r.slice(n - 1).map(x => x.w).join(" ")];
      const c = hw.map(() => []); let i = 0;
      r.forEach((t, j) => { const left = r.length - j; let best = i, d = 1e9; for (let q = i; q <= n - left; q++) { const g = Math.max(0, hw[q].a - t.z, t.a - hw[q].z); if (g < d) { d = g; best = q; } } c[best].push(t.w); i = Math.min(best + 1, n - 1); });
      return c.map(x => x.join(" "));
    }) };
  }
  function nameless(b) {
    const pair = b.map(l => /^\s*([A-Za-z][\w.\-/[\] ()]*?):\s+(\S.*)$/.exec(l)); if (b.length > 1 && pair.filter(Boolean).length === b.length) return { head: ["Name", "Value"], rows: pair.map(m => [m[1], m[2]]) };                                    // ls -l, du, mount, wc, who: a table without names
    const rows = b.filter(l => !/^total \d/.test(l)).map(l => words(l).map(x => x.w)); if (rows.length < 2) return null;
    const count = rows.map(r => r.length).sort((x, y) => x - y), n = count[Math.floor(count.length * .1)];
    if (n < 2 || n > 24 || count.at(-1) > n * 4 + 8 || !b.some(l => /\d|\//.test(l)) || b.some(l => /^\s*[{}\]]|^\s*\[?\s*$/.test(l)) || b.filter(l => /=/.test(l)).length > b.length / 2 && n < 3) return null;
    const ls = rows.every(r => /^[-dlbcpsD?][-rwxsStTl?]{9}/.test(r[0])) && n >= 8, mount = rows.every(r => r[1] === "on" && r.includes("type")), du = n === 2 && rows.every(r => /^[\d.]+[BKMGT]?$/.test(r[0]));
    const head = ls ? (n === 8 ? ["Rights", "Links", "Owner", "Group", "Size", "Date", "Time", "Name"] : ["Rights", "Links", "Owner", "Group", "Size", "Month", "Day", "Time", "Name"]) : du ? ["Size", "Path"] : Array.from({ length: mount ? 6 : n }, (_, i) => mount ? ["Device", "on", "Path", "type", "Type", "Options"][i] : "Column " + (i + 1)), m = head.length;
    return { head, rows: rows.map(r => [...r.slice(0, m - 1), ...Array(Math.max(0, m - 1 - r.length)).fill(""), r.slice(m - 1).join(" ")]) };
  }
}
const UNIT = { "": 1, b: 1, k: 1e3, m: 1e6, g: 1e9, t: 1e12, p: 1e15, e: 1e18, ki: 1024, mi: 1048576, gi: 1073741824, ti: 1099511627776, pi: 1125899906842624, ei: 1152921504606846976 }, AGE = { y: 31536000, w: 604800, d: 86400, h: 3600, m: 60, s: 1 }, MONTHS = "janfebmaraprmayjunjulaugsepoctnovdec";
/** What a cell is worth when sorting: ages, sizes, shares, counts. null = sort as text. */
function sortValue(v, title = "") {
  v = v.trim(); let m;
  if (/^(<none>|<unset>|n\/a|-|--)?$/i.test(v)) return null;
  if ((m = /\b(an?|\d+)\s+(second|minute|hour|day|week|month|year)s?\b/i.exec(v)) && /ago|^up|about|less|^\S+ \S+$/i.test(v)) return (+m[1] || 1) * { second: 1, minute: 60, hour: 3600, day: 86400, week: 604800, month: 2592000, year: 31536000 }[m[2].toLowerCase()];      // docker: Up 2 hours, 3 weeks ago
  if (/age|seen|since|duration|uptime|schedule/i.test(title) && /^(\d+[ywdhms])+$/.test(v)) return [...v.matchAll(/(\d+)([ywdhms])/g)].reduce((a, x) => a + x[1] * AGE[x[2]], 0);
  if (/^month$/i.test(title) && v.length === 3 && (m = MONTHS.indexOf(v.toLowerCase())) >= 0) return m / 3;
  if ((m = /^(\d+)\/(\d+)$/.exec(v))) return m[1] / (+m[2] || 1);
  if (/^cpu/i.test(title) && (m = /^(\d+)([mun])$/.exec(v))) return m[1] / { m: 1e3, u: 1e6, n: 1e9 }[m[2]];
  if ((m = /^\+?(-?[\d.]*\d)\s*([kmgtpe]i?|)b?%?(?:\s*\(.*\))?$/i.exec(v)) && !/\..*\./.test(m[1])) return m[1] * UNIT[m[2].toLowerCase()];
  return null;
}
function outputView(given) {
  const t = S.tabs.get(S.active), o = given || (t && lastOutput(t)); if (!o?.text?.trim()) return toast("There is no finished output on this screen. Select the lines first.", "warn");
  let json = null; const at = o.text.search(/^\s*[[{]/m);
  if (at >= 0) { const raw = o.text.slice(at).trim(); try { json = JSON.parse(raw); } catch (e) { try { json = raw.split("\n").filter(Boolean).map(x => JSON.parse(x)); } catch (x) { /* not JSON */ } } }
  if (json !== null && typeof json === "object") return jsonView(o, json);
  const found = parseTables(o.text), most = found.reduce((a, b) => b.rows.length > a.rows.length ? b : a, found[0]); let tb = most; if (!tb) return toast("This output is neither a table nor JSON. The Text workbench can edit it.", "warn");
  let by = -1, dir = 1, shown = [];
  const lines = sep => [tb.head, ...shown].map(r => r.map(c => sep === "," && /[",\n]/.test(c) ? `"${c.replace(/"/g, '""')}"` : c).join(sep)).join("\n");
  const copy = s => { clipWrite(s); toast("Copied", "ok", "", 1000); };
  const m = modal(`▦ Table <code class="small">${esc(o.cmd.slice(0, 90))}</code>`, `<div class="row"><input id="tv-q" type="search" placeholder="Filter rows: words, or -word to leave out" aria-label="Filter rows" style="flex:1" spellcheck="false"><span class="muted small" id="tv-n"></span></div>${found.length > 1 ? `<div class="row wrap bd-c" id="tv-t">${found.map((t, i) => `<button type="button" data-t="${i}">${esc((t.title || t.head.slice(0, 3).join(" ")).slice(0, 60))} (${t.rows.length})</button>`).join("")}</div>` : ""}<div class="tv"><table class="eco"><thead></thead><tbody></tbody></table></div>`,
    [["Copy as Markdown", "", () => copy([tb.head, tb.head.map(() => "---"), ...shown].map(r => "| " + r.map(c => c.replace(/\|/g, "\\|")).join(" | ") + " |").join("\n"))], ["Copy as JSON", "", () => copy(JSON.stringify(shown.map(r => Object.fromEntries(tb.head.map((h, i) => [h, r[i] ?? ""]))), null, 2))],
     ["Save as CSV", "", () => { download(`table_${Date.now()}.csv`, "\ufeff" + lines(",").replace(/\n/g, "\r\n")); }]], { wide: true });
  const draw = () => {
    const q = $("#tv-q", m.el).value.toLowerCase().split(/\s+/).filter(Boolean);
    shown = tb.rows.filter(r => { const s = r.join(" ").toLowerCase(); return q.every(w => w[0] === "-" && w.length > 1 ? !s.includes(w.slice(1)) : s.includes(w)); });
    if (by >= 0) shown = shown.map(r => [sortValue(r[by] || "", tb.head[by]), r]).sort(([a, x], [b, y]) => dir * (a !== null && b !== null ? a - b : a !== null ? -1 : b !== null ? 1 : (x[by] || "").localeCompare(y[by] || "", undefined, { numeric: true }))).map(x => x[1]);
    $("tbody", m.el).innerHTML = shown.slice(0, 2000).map(r => `<tr>${r.map(c => `<td${/^(CrashLoopBackOff|Error|Failed|Evicted|OOMKilled|ImagePullBackOff|ErrImagePull|NotReady|failed|Unknown|CreateContainer\w*Error|Exited.*)$/.test(c) ? ' class="fail-t"' : /^(Running|Ready|Completed|Succeeded|active|deployed|Bound|True|Up .*)$/.test(c) ? ' class="ok-t"' : ""}>${esc(c)}</td>`).join("")}</tr>`).join("");
    $("#tv-n", m.el).textContent = `${shown.length} of ${tb.rows.length} rows`;
    $("thead", m.el).innerHTML = `<tr>${tb.head.map((h, i) => `<th data-c="${i}" tabindex="0" title="Sort by this column">${esc(h)} <span></span></th>`).join("")}</tr>`;
    $$("#tv-t button", m.el).forEach((b, i) => b.setAttribute("aria-pressed", found[i] === tb));
    $$("th", m.el).forEach((h, i) => { $("span", h).textContent = i === by ? (dir > 0 ? "▲" : "▼") : ""; h.setAttribute("aria-sort", i === by ? (dir > 0 ? "ascending" : "descending") : "none"); });
  };
  const sort = e => { const h = e.target.closest("th"); if (!h || (e.type === "keydown" && e.key !== "Enter")) return; e.preventDefault(); const c = +h.dataset.c; dir = c === by ? -dir : 1; by = c; draw(); if (e.type === "keydown") $(`th[data-c="${c}"]`, m.el).focus(); };
  if (found.length > 1) $("#tv-t", m.el).onclick = e => { const b = e.target.closest("[data-t]"); if (b) { tb = found[+b.dataset.t]; by = -1; draw(); } };
  $("thead", m.el).onclick = sort; $("thead", m.el).onkeydown = sort; $("#tv-q", m.el).oninput = draw; draw(); $("#tv-q", m.el).focus();
}
function jsonView(o, json) {
  const key = k => /^[A-Za-z_]\w*$/.test(k) ? "." + k : `["${k.replace(/["\\]/g, "\\$&")}"]`;
  const m = modal(`{ } JSON <code class="small">${esc(o.cmd.slice(0, 90))}</code>`, `<div class="row"><input id="jv-q" type="search" placeholder="Find a key or value" aria-label="Find a key or value" style="flex:1" spellcheck="false"><span class="muted small" id="jv-n">Click a line to copy its jq path</span></div><div class="tv mono" id="jv"></div>`,
    [["Copy pretty JSON", "", () => { clipWrite(JSON.stringify(json, null, 2)); toast("Copied", "ok", "", 1000); }], ["Open in Text workbench", "", () => { textWorkbench(JSON.stringify(json, null, 2)); return true; }]], { wide: true });
  const line = (k, v, path) => {
    const d = document.createElement("div"); d.className = "jl"; d.dataset.p = path || ".";
    d.innerHTML = `<b>${esc(k)}</b>: <span class="jv-${v === null ? "null" : typeof v}">${esc(JSON.stringify(v))}</span>`; return d;
  };
  function node(k, v, path, open) {                        // children are made when a branch is opened
    if (v === null || typeof v !== "object") return line(k, v, path);
    const d = document.createElement("details"), s = document.createElement("summary"), arr = Array.isArray(v), keys = Object.keys(v); s.dataset.p = path || ".";
    s.innerHTML = `<b>${esc(k)}</b> <span class="muted small">${arr ? `[${keys.length}]` : `{${keys.length}}`}${arr && v[0]?.metadata?.name ? "" : v.metadata?.name ? " " + esc(v.metadata.name) : v.name && typeof v.name === "string" ? " " + esc(v.name) : ""}</span>`;
    d.append(s); let made = false;
    const fill = () => { if (made || !d.open) return; made = true; keys.slice(0, 3000).forEach(c => d.append(node(arr ? `[${c}]` : c, v[c], path + (arr ? `[${c}]` : key(c)), false))); };
    d.addEventListener("toggle", fill); if (open) { d.open = true; fill(); } return d;
  }
  const box = $("#jv", m.el), draw = () => {
    const q = $("#jv-q", m.el).value.trim().toLowerCase(); box.replaceChildren();
    if (!q) { box.append(node("(root)", json, "", true)); $("#jv-n", m.el).textContent = "Click a line to copy its jq path"; return; }
    let n = 0; const walk = (v, path, k) => { if (n > 500) return; if (v === null || typeof v !== "object") { if ((k + " " + v).toLowerCase().includes(q)) { n++; box.append(line(path, v, path)); } return; } Object.keys(v).forEach(c => walk(v[c], path + (Array.isArray(v) ? `[${c}]` : key(c)), c)); };
    walk(json, "", ""); $("#jv-n", m.el).textContent = n > 500 ? "more than 500 found" : `${n} found`;
  };
  box.addEventListener("click", e => { const x = e.target.closest("[data-p]"); if (x && e.target.closest("b")) { e.preventDefault(); clipWrite(x.dataset.p); toast("Copied: " + x.dataset.p, "ok", "", 2000); } });
  $("#jv-q", m.el).oninput = draw; draw(); $("#jv-q", m.el).focus();
}

// ---- jumping
const ERROR_LINE = { test: s => /(?<!\b(?:no|0|without|zero)\s)\b(errors?|failed|failures?|fatal|severe|exception(?! support)|panic|critical|traceback|denied|refused|timed out|unreachable|CrashLoopBackOff|OOMKilled|ImagePullBackOff|ErrImagePull|Evicted|NotReady)\b(?!["']?\s*[=:]\s*["']?(?:0|none|null|false|nil)\b)/i.test(s) || /^[EF]\d{4} \d\d:\d\d|^(?:\d{4}-)?\d\d-\d\d \d\d:\d\d:\d\d\.\d+\s+\d+\s+\d+ [EF] /.test(s) };      // also klog (E0127 …) and logcat (… E Tag)
function jump(what, dir) {
  const t = S.tabs.get(S.active); if (!t) return;
  const b = t.term.buffer.active, lines = logicalLines(t), rows = (what === "error" ? lines.filter(l => ERROR_LINE.test(l.text)) : screenCommands(t, lines).filter(c => c.cmd)).map(x => x.row);
  const here = t.jumpAt?.view === b.viewportY && t.jumpAt.what === what ? t.jumpAt.row : dir < 0 ? b.baseY + b.cursorY : b.viewportY - 1;
  const to = dir < 0 ? rows.findLast(r => r < here) : rows.find(r => r > here);
  if (to === undefined) return toast(what === "error" ? "No more errors in this direction" : "No more commands in this direction", "info", "", 1500);
  t.term.scrollToLine(Math.max(0, to - (what === "error" ? 3 : 0)));
  t.jumpAt = { row: to, view: b.viewportY, what };
  const mk = t.term.registerMarker(to - b.baseY - b.cursorY), dc = mk && t.term.registerDecoration({ marker: mk, width: t.term.cols, backgroundColor: what === "error" ? "#7a1f35" : "#0f4a63", layer: "bottom" });
  setTimeout(() => { dc?.dispose(); mk?.dispose(); }, 1600);
}
window.addEventListener("keydown", e => {
  if (!e.ctrlKey || !e.altKey || e.shiftKey || e.metaKey || $("#modal-root .overlay") || programNeedsKeys(e)) return;
  const j = { ArrowUp: ["cmd", -1], ArrowDown: ["cmd", 1], PageUp: ["error", -1], PageDown: ["error", 1] }[e.key]; if (!j) return;
  e.preventDefault(); e.stopImmediatePropagation(); jump(...j);
}, true);
window.addEventListener("keydown", e => {
  if (!e.ctrlKey || !e.shiftKey || e.altKey || e.metaKey || $("#modal-root .overlay")) return;
  if (e.key.toLowerCase() === "q") { e.preventDefault(); e.stopImmediatePropagation(); deck(); }
  else if (e.code === "Digit9") { e.preventDefault(); e.stopImmediatePropagation(); outputView(); }
}, true);

// ---- what happens in a terminal: production, time of a command, Kubernetes context
const took = ms => ms < 95 ? "<0.1 s" : ms < 9950 ? (ms / 1000).toFixed(1) + " s" : ms < 60000 ? Math.round(ms / 1000) + " s" : `${Math.floor(ms / 60000)} m ${Math.round(ms / 1000) % 60} s`;
/** The colour of a command, at once. The engine is on this PC and answers in a few milliseconds; the key must not go out before the answer. */
const lossSeen = new Map(), impactSeen = new Map();             // what a command destroys for good; what it does
function riskNow(cmds) {
  const ask = cmds.filter(c => !riskSeen.has(c) || !lossSeen.has(c));
  if (ask.length) try { const x = new XMLHttpRequest(); x.open("POST", "/api/classify", false); x.setRequestHeader("Content-Type", "application/json"); x.send(JSON.stringify({ commands: ask })); const r = JSON.parse(x.responseText); r.risks.forEach((v, i) => { riskSeen.set(ask[i], v); lossSeen.set(ask[i], r.losses[i]); impactSeen.set(ask[i], r.impacts[i]); }); } catch (e) { return cmds.map(() => "unknown"); }
  return cmds.map(c => riskSeen.get(c));
}
const PROD_WORD = /(?<![a-z])(prod|production|prd|live)(?![a-z])/i, KUBE_CMD = /\b(kubectl|oc|helm|flux|k)\s/;
/** The red commands in what is about to be sent, as they are run (whole, without what hides text). */
function redOf(cmds, all = false) {
  const list = [...new Set(cmds.flatMap(c => [c.trim(), ...c.split("\n").map(x => x.trim())]).filter(Boolean))], rs = riskNow(list), red = list.filter((_, i) => rs[i] === "dangerous" || rs[i] === "unknown");
  const whole = red.filter(c => !red.some(x => x !== c && x.startsWith(c)));                      // the screen may still lack the end of what was typed
  return whole.length ? { show: all ? whole.slice(0, 6).map(c => noTricks(c).slice(0, 200)).join("\n") + (whole.length > 6 ? `\n… and ${whole.length - 6} more` : "") : noTricks(whole.reduce((a, b) => a.length <= b.length ? a : b)).slice(0, 600), loss: whole.map(c => lossSeen.get(c)).find(Boolean) || "", impact: whole.map(c => impactSeen.get(c)).find(Boolean) || "It can delete, stop or restart something." } : null;
}
const noTricks = s => s.replace(/[\x00-\x08\x0a-\x1f\x7f-\x9f\u00ad\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff]/g, " ");
/** Where the kubectl, helm and flux commands go: the options of a command count, then what is known of this shell. Each command by itself, and one on production is
    enough. The first text can be the screen of a slow line, which still lacks the end of what was typed ("--context shop-pr"): such a beginning does not count. */
function kubeTarget(t, cmd) {
  if (!KUBE_CMD.test(cmd)) return null;
  const whole = cmd.replace(/\\\r?\n\s*/g, " "), now = typeof kubeNow === "function" ? kubeNow(t) : null;
  const lines = [...new Set(whole.split("\n").map(x => x.trim()))].filter(x => x && KUBE_CMD.test(x + " ")), full = lines.filter(x => !lines.some(y => y !== x && y.startsWith(x)));
  const opt = (c, re) => re.exec(c)?.[1]?.replace(/["']/g, "") || "", CTX = /\s--(?:kube-)?context[=\s]+(\S+)/;
  const list = full.flatMap(l => l.split(/&&|\|\||[;|]/)).filter(c => KUBE_CMD.test(c + " ")).map(c => {
    const own = opt(c, /\s(?:-n|--namespace)[=\s]*(\S+)/), all = /\s(-A|--all-namespaces)\b/.test(c), said = opt(c, CTX);
    return { ctx: said || now?.ctx || "", said, own, all, ns: all ? "ALL NAMESPACES" : own || now?.ns || "" };
  });
  const named = full.flatMap(l => [...l.matchAll(new RegExp(CTX, "g"))].map(m => m[1].replace(/["']/g, ""))).find(c => PROD_WORD.test(c));        // also when a ; stands in quotes
  const k = list.find(x => PROD_WORD.test(x.ctx)) || list[0] || { ctx: now?.ctx || "", ns: now?.ns || "" }; if (named && !PROD_WORD.test(k.ctx)) k.ctx = k.said = named;
  return { ctx: k.ctx, prod: PROD_WORD.test(k.ctx), text: `Context: ${k.ctx || "NOT KNOWN"}${now?.old && !k.said ? " (may have changed)" : ""}\nNamespace: ${k.ns || "NOT KNOWN"}${k.ns && !k.own && !k.all ? " (not in the command, the current one is used)" : ""}\n` };
}
/** A word must be typed: Enter, pressed once too often, never answers yes. */
const typed = (text, word) => (prompt(text) || "").trim().toLowerCase() === word.trim().toLowerCase();
function prodQuestion(t, cmds, all = false) {
  if (S.settings.prod_guard === false) return true;
  const k = kubeTarget(t, cmds.join("\n"));
  if (!t.info.prod && !k?.prod) return true;
  const red = redOf(cmds, all); if (!red) return true;
  const name = noTricks(t.info.prod ? t.info.title : k.ctx), word = red.loss ? name : "yes";
  return typed(`PRODUCTION: ${name}\n${k ? k.text : ""}\nThis command is NOT SAFE:\n\n${red.show}\n\n${red.loss ? `It destroys ${red.loss}. This cannot be undone.` : red.impact}\n\nTo run it, type ${red.loss ? "the name of the system: " + name : "yes"}`, word);
}
/** One red command for several terminals: name them all, once, and ask for their number. */
function manyQuestion(ts, cmds, all = false) {
  if (S.settings.prod_guard === false) return true;
  const red = redOf(cmds, all); if (!red) return true;
  const row = t => { const k = kubeTarget(t, red.show); return `${t.info.prod || k?.prod ? "PRODUCTION  " : ""}${noTricks(t.info.title)}${k ? `  (${k.ctx || "context not known"})` : ""}`; };
  return typed(`This command is NOT SAFE and goes to ${ts.length} terminals:\n\n${red.show}\n\n${ts.slice(0, 15).map(row).join("\n")}${ts.length > 15 ? `\n… and ${ts.length - 15} more` : ""}\n\n${red.loss ? `It destroys ${red.loss}. This cannot be undone.` : red.impact}\n\nTo run it on all of them, type their number: ${ts.length}`, String(ts.length));
}
/** One question for all that is sent now, before the first line goes out: half of a snippet must not run. */
function reviewSend(r, action, text) {
  const ts = r.ids.map(id => S.tabs.get(id)), lines = text.split(/\r?\n/).filter(l => l.trim()), guardOn = S.settings.prod_guard !== false;
  const ok = ts.length === 1 ? prodQuestion(ts[0], lines, true) : guardOn && redOf(lines) ? manyQuestion(ts, lines, true) : reviewRoute(r, action);
  if (ok) r.asked = true;
  return ok;
}
const ops = {
  /** Every key typed into a terminal goes through here first. false = do not send it. */
  typed(t, d) {
    if (t.term.buffer.active.type === "alternate") return true;
    if (d.length === 1 || !d.startsWith("\x1b")) {
      if (/[\r\n]/.test(d)) {
        const pasted = d.length > 1 ? d : "", line = cursorLine(t).text, p = splitPrompt(line), all = (t.input || "") + pasted.replace(/\r/g, "\n"), seen = (p ? p.cmd : line).trimEnd();
        // typed faster than the server echoes: the screen has only the beginning ("… delete pod x" without "--dry-run"), the keys have it all
        const cmds = !t.edited && seen && all.startsWith(seen) ? [all] : [seen, all];
        if (!prodQuestion(t, cmds)) { t.term.focus(); return false; }
        const echo = (p?.cmd || "").trim(), keys = (t.input || "").trim(), cmd = (keys && !t.edited) || keys.startsWith(echo) ? keys : echo; t.input = ""; t.edited = false;     // typed faster than the server echoes, or the shell shows a suggestion: the keys know more
        if (p && cmd) this.began(t, cmd, p.head);
        else if (!p && t.run && keys.length > 3) this.unknown(t, keys);
        return true;
      }
      if (d < " " && d !== "\b") t.edited = !/[\x03\x15\x04]/.test(d);             // Tab, Ctrl+W …: the shell changes the line, only the screen knows it
      if (d === "\x7f" || d === "\b") t.input = (t.input || "").slice(0, -1);
      else if (d === "\x03" || d === "\x15" || d === "\x04") t.input = "";
      else if (d >= " ") t.input = ((t.input || "") + d).slice(-20000);
    } else if (!d.startsWith("\x1b[200~")) t.edited = true;
    else t.input = ((t.input || "") + d.replace(/\x1b\[20[01]~/g, "").replace(/\r/g, "\n")).slice(-20000);
    return true;
  },
  /** Commands from the command bar, snippets and buttons. */
  sent(r, d) {
    if (!/[\r\n]/.test(d)) return true;
    const live = r.ids.map(id => S.tabs.get(id)).filter(t => t && t.term.buffer.active.type !== "alternate"), many = live.length > 1;
    const open = t => d.trim() ? "" : splitPrompt(cursorLine(t).text)?.cmd || t.input || "";
    if (many && !r.asked && !manyQuestion(live, [...new Set(live.map(t => open(t) + d.replace(/\r/g, "\n")))])) return false;
    for (const id of r.ids) {
      const t = S.tabs.get(id); if (!t || t.term.buffer.active.type === "alternate") continue;
      const p = splitPrompt(cursorLine(t).text), before = d.trim() ? "" : p?.cmd || t.input || "";
      if (!many && !r.asked && !prodQuestion(t, [before + d.replace(/\r/g, "\n")])) return false;
      const cmd = (before + d).trim(); t.input = ""; if (p && cmd) this.began(t, cmd, p.head);
    }
    return true;
  },
  /** Text and Enter at a prompt that is not known. When the server has shown the text it was a command (a password is not shown), so the one before has ended. */
  unknown(t, keys) {
    const r = t.run, m = t.term.registerMarker(0);
    setTimeout(() => {
      const l = m && m.line >= 0 ? t.term.buffer.active.getLine(m.line)?.translateToString(true) : ""; m?.dispose();
      if (t.run === r && l?.trimEnd().endsWith(keys)) { r.mark?.dispose(); t.run = null; hudDraw(t); }
    }, 400);
  },
  began(t, cmd, head) {
    t.run?.mark?.dispose();
    t.run = { cmd, key: promptKey(head), from: performance.now(), mark: t.term.registerMarker(0) }; t.took = null; t.code = null; t.cwd = null; t.done = null;
    const k = kubeOf(cmd);
    if (k.kube && (k.ctx || k.ns || !t.kube)) t.kube = { ctx: k.ctx || t.kube?.ctx || "", ns: k.ns || (k.ctx ? "" : t.kube?.ns) || "", flag: /--context/.test(cmd) || (!k.ctx && !!t.kube?.flag) };
    paintTab(t);
  },
  /** Output arrived: when the prompt is back, the command is done. */
  output(t) {
    if (!t.run) return;
    t.run.last = performance.now(); clearTimeout(t.run.timer);
    t.run.timer = setTimeout(() => {
      const r = t.run; if (!r || t.term.buffer.active.type === "alternate") return;
      const p = splitPrompt(cursorLine(t).text); if (!p || p.cmd.trim() || promptKey(p.head) !== r.key) return;
      const ms = (r.last ?? performance.now()) - r.from; t.run = null; t.took = ms; t.done = { cmd: r.cmd, ms, code: t.code, errs: this.errors(t, r.mark) }; this.where(t); if (!(t.kubeSaid > r.from)) kubeAfter(t, r.cmd, r.mark); paintTab(t); r.mark?.dispose(); hudDraw(t);
      if (ms >= 15000 && (t.id !== S.active || document.hidden || !document.hasFocus())) toast(`${t.info.title}: finished after ${took(ms)}\n${r.cmd.slice(0, 120)}`, "ok", "", 15000);
    }, 150);
  },
  /** Lines with an error between the command and its prompt, 3,000 lines at most. */
  errors(t, mark) {
    const b = t.term.buffer.active, end = b.baseY + b.cursorY; if (!mark) return 0;      // no line any more: cleared or scrolled away, so all that is left is output
    let n = 0;
    for (let y = Math.max(mark.line + 1, 0, end - 3000); y < end && n < 99;) {
      let s = "", l = b.getLine(y);                       // a long line takes several rows: the word can be in any of them
      do { s += l?.translateToString(!b.getLine(y + 1)?.isWrapped) ?? ""; l = b.getLine(++y); } while (l?.isWrapped && y < end);
      if (ERROR_LINE.test(s)) n++;
    }
    return n;
  },
  /** Where am I: from the prompt on the last line. Kept while a command runs. */
  where(t) {
    const p = splitPrompt(cursorLine(t).text); if (!p) return;
    if (t.run) t.run.inner = promptKey(p.head) !== t.run.key;      // ssh, sudo -i, a database: its own prompt waits for you
    if (p.head === t.whereHead) return;
    t.whereHead = p.head; const w = readPrompt(/^[╰└]/.test(p.head) ? lineAbove(t) + " " + p.head : p.head), told = t.cwd && w.host && (t.cwd.host === w.host || !t.cwd.host) ? t.cwd.dir : "";
    t.homeHost ||= w.host; w.far = !!(w.host && t.homeHost && w.host !== t.homeHost); if (told && !/^[~\/]/.test(w.dir || "")) w.dir = told;      // what the prompt says itself comes first
    t.where = w; kubeAtPrompt(t, p.head);
  },
  /** Shells that report by themselves: exit code of the last command (OSC 133 or 633) and folder (OSC 7). */
  reports(t) {
    // the first report after a command counts: a second one would be the code of the first
    const code = d => { const m = /^D(?:;(\d+))?/.exec(d); if (m && m[1] !== undefined) { if (t.run) t.code ??= +m[1]; else if (t.done && t.done.code == null) { t.done.code = +m[1]; hudDraw(t); } } return false; };
    t.term.parser.registerOscHandler(133, code); t.term.parser.registerOscHandler(633, code);
    kubeReports(t);
    t.term.parser.registerOscHandler(7, d => { const m = /^file:\/\/([^/]*)(\/.*)$/.exec(d); if (m) try { t.cwd = { host: m[1], dir: decodeURIComponent(m[2]) }; t.whereHead = ""; } catch (e) { /* not a folder */ } return false; });
  },
  links(t) {
    t.term.registerLinkProvider({ provideLinks(y, cb) {
      if (t.term.buffer.active.type === "alternate") return cb(undefined);
      const found = tokensAt(t, y - 1).map(o => {
        const pos = i => ({ x: i % o.cols + 1, y: o.row + Math.floor(i / o.cols) + 1 });
        return { text: o.name, range: { start: pos(o.start), end: pos(o.end - 1) }, decorations: { underline: true, pointerCursor: false }, activate: e => { if (e.ctrlKey || e.metaKey) clickMenu(e, o, t); } };
      }).filter(l => l.range.start.y <= y && l.range.end.y >= y);
      cb(found.length ? found : undefined);
    } });
  },
};
