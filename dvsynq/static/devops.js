/* DevOps features of the terminal: command deck, commands for what you Ctrl+click, output as table or tree, question before a red command on production,
   time of the last command, Kubernetes context, jumping between commands and errors. All of it reads the screen of this window.
   Commands are only typed at the prompt. The user presses Enter. Loaded after tools.js. */
"use strict";

// ---- reading the screen
const PROMPT = /^((?:\([\w.\- ]{1,40}\) ?)?(?:\[[^\]\n]{1,90}\]|PS [^>\n]{1,160}|[A-Za-z]:\\[^>\n]{0,160}|[\w.\-]+@[\w.\-]+[^$#%>❯\n]{0,120}|(?:ba|z|k|da)?sh-[\d.]+|[\w.\-]{1,30}(?=[>=#$]))?[ ]?(?:[$#%❯➜>]|=[#>]) )(.*)$/;
const splitPrompt = line => { const m = PROMPT.exec(line) || /^([A-Za-z]:\\[^>\n]{0,160}>)(.*)$/.exec(line); return m ? { head: m[1], cmd: m[2] } : null; };
function cursorLine(t) {
  const b = t.term.buffer.active; let y = b.baseY + b.cursorY, s = "";
  while (y > 0 && b.getLine(y)?.isWrapped) y--;
  for (let i = y; i === y || b.getLine(i)?.isWrapped; i++) s += b.getLine(i)?.translateToString(false) ?? "";
  return { row: y, text: s.trimEnd() + (/ $/.test(s) ? " " : "") };
}
const promptKey = head => (/^(?:\([^)]*\) ?)?(\[?[\w.\-]+@[\w.\-]+|PS |[A-Za-z]:\\|[\w.\-]*)/.exec(head)?.[1] || "") + head.trim().at(-1);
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
  const c = done.at(-1); if (!c) return null;
  return { cmd: c.cmd, text: lines.slice(c.from, c.to + 1).map(l => l.text.trimEnd()).join("\n") };
}

// ---- what is what: pods, services, addresses …
const HASH = "[bcdfghjklmnpqrstvwxz2456789]", RX_POD = new RegExp(`\\b[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?-(?:[a-f0-9]{8,10}|${HASH}{8,10})-${HASH}{5}\\b`, "g");
const TOKENS = [
  ["pod", RX_POD], ["unit", /\b[\w@.\-]+\.(?:service|timer|socket|mount|target)\b/g], ["image", /\b(?:[\w.\-]+(?::\d+)?\/)+[\w.\-]+(?::[\w.\-]+|@sha256:[a-f0-9]{64})/g],
  ["ip", /(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?::\d{1,5})?(?![\d.])/g], ["path", /(?<![\w.:/~-])~?\/[\w.@+-]+(?:\/[\w.@+-]+)*/g],
];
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
    for (const [kind, rx] of TOKENS) for (const m of text.matchAll(rx)) { if (kind === "ip") { const [ip, port] = m[0].split(":"); add("ip", ip); add("port", port); } else add(kind, m[0]); }
    const c = /^(?:commit )?([0-9a-f]{7,40})\b/.exec(text); if (c && /[a-f]/.test(c[1]) && /\d/.test(c[1])) add("commit", c[1]);
    for (const m of text.matchAll(/\bhttps?:\/\/[\w.\-:/~]+/g)) { add("url", m[0]); add("host", m[0].split("/")[2].split(":")[0]); }
  }
  return got;
}
function kubeOf(line) {
  const ctx = /(?:--context[ =]|\buse-context |\bkubectx )(['"]?)([\w.@:/\-]+)\1/.exec(line)?.[2] || "";
  const ns = /\b(?:kubectl|helm|flux|oc|k)\b.*?\s(?:-n[ =]?|--namespace[ =])(['"]?)([a-z0-9][a-z0-9\-]*)\1/.exec(line)?.[2] || /\bkubens ([a-z0-9][a-z0-9\-]*)/.exec(line)?.[1] || "";
  return { ctx, ns, kube: /\b(?:kubectl|helm|flux|oc|kubectx|kubens)\b/.test(line) };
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
  const m = modal(`⌨ Command deck <span class="muted small">${DECK.length} commands. They are typed at your prompt; you press Enter</span>`, `<input id="dk-q" type="search" placeholder="Find: pod logs, restart, certificate, port …" aria-label="Find a command" spellcheck="false" autocomplete="off">
    <div id="dk-areas" class="row wrap">${["All", ...areas].map(a => `<button type="button" class="btn small" data-a="${a === "All" ? "" : a}">${a}</button>`).join("")}</div>
    <div class="dk"><div id="dk-list" role="listbox" aria-label="Commands"></div><div id="dk-side"><div class="form" id="dk-form"></div><label class="muted small">Command <span id="dk-risk"></span></label><pre class="out" id="dk-prev"></pre></div></div>`,
    [["Type at the prompt", "primary", () => use(c => typeCommand(c))], ["Copy", "", () => use(c => { clipWrite(c); toast("Copied", "ok", "", 1000); return true; })],
     ["Save as snippet", "", () => use(async c => { S.state.snippets.push({ id: "u" + Date.now().toString(36), name: cur.title, command: c, folder: "Deck" }); saveSnippets(); toast("Saved in Snippets, folder Deck", "ok"); return true; })]], { wide: true });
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
    ["More in the command deck…", () => deck({ values, kinds: [field] })]], false);
}
function tokensAt(t, y) {                                  // y = buffer row (from 0); → [{kind, name, ns, start, end, row, parts}]
  const b = t.term.buffer.active; let row = y; while (row > 0 && b.getLine(row)?.isWrapped) row--;
  const parts = []; for (let i = row; i === row || b.getLine(i)?.isWrapped; i++) { const l = b.getLine(i); if (!l) break; parts.push(l.translateToString(false)); }
  const text = parts.join("").trimEnd(), out = [], free = (a, z) => !out.some(o => a < o.end && z > o.start);
  if (!text) return out;
  let head = "";
  if (!splitPrompt(text + " ")) for (let i = row - 1, n = 0; i >= 0 && n < 600; i--, n++) { const s = b.getLine(i)?.translateToString(true) || ""; if (!s.trim() || splitPrompt(s + " ")) break; if (HEADS.some(([rx]) => rx.test(s))) { head = s; break; } }
  const r = head && rowOf(head, text);
  if (r && SAFE_VALUE.test(r.name)) { const start = r.kind === "container" ? text.lastIndexOf(r.name) : text.indexOf(r.name, r.ns && r.kind !== "release" ? text.indexOf(r.ns) + r.ns.length : 0); if (start >= 0) out.push({ ...r, start, end: start + r.name.length }); }
  const mine = kubeOf(text).ns;
  for (const [kind, rx] of TOKENS) for (const m of text.matchAll(rx)) {
    if (!free(m.index, m.index + m[0].length)) continue;
    if (kind === "path" && /https?:$/.test(text.slice(0, m.index))) continue;
    const [name, port] = kind === "ip" ? m[0].split(":") : [m[0]];
    out.push({ kind, name, port, ns: kind === "pod" ? r?.ns || mine : "", start: m.index, end: m.index + m[0].length });
  }
  return out.map(o => ({ ...o, row, cols: t.term.cols }));
}

// ---- output as a table or a tree
function parseTable(text) {
  let rows = text.replace(/\t/g, "    ").split("\n").map(l => l.trimEnd()).filter(l => l.trim() && !/^[\s|+\-─═]+$/.test(l));
  if (rows.length < 2) return null;
  if (rows[0].split("|").length > 2 && rows[1].includes("|")) { const c = rows.map(l => l.replace(/^\s*\||\|\s*$/g, "").split("|").map(x => x.trim())); const n = c[0].length; return { head: c[0], rows: c.filter((x, i) => i && x.length === n) }; }
  const k = rows.findIndex(l => (l.match(/\b[A-Z][A-Z%()-]{1,}\b/g) || []).length >= 2 || /^\s*(Filesystem|USER|PID|Netid|State)\b/.test(l)); if (k > 0) rows = rows.slice(k);
  const h = rows[0], starts = []; for (const m of h.matchAll(/\S+(?: \S+)*/g)) starts.push(m.index);
  if (starts.length > 1 && rows.slice(1).every(l => starts.slice(1).every(s => l.length < s || l[s - 1] === " "))) {
    const cut = l => starts.map((s, i) => l.slice(i ? s : 0, starts[i + 1]).trim()); return { head: cut(h), rows: rows.slice(1).map(cut) };
  }
  const head = h.replace("Mounted on", "Mounted_on").trim().split(/\s+/).map(x => x.replace("_on", " on"));
  if (head.length < 2) return null;
  const body = rows.slice(1).map(l => { const w = l.trim().split(/\s+/); return w.length > head.length ? [...w.slice(0, head.length - 1), w.slice(head.length - 1).join(" ")] : w; }).filter(w => w.length === head.length);
  return body.length >= (rows.length - 1) * 0.6 ? { head, rows: body } : null;
}
const UNIT = { k: 1e3, m: 1e6, g: 1e9, t: 1e12, ki: 1024, mi: 1048576, gi: 1073741824, ti: 1099511627776 }, AGE = { d: 86400, h: 3600, m: 60, s: 1, w: 604800, y: 31536000 };
function sortValue(v, title = "") {
  if (/age|since|duration|uptime/i.test(title)) { const p = [...v.matchAll(/(\d+)([ywdhms])/g)]; if (p.length) return p.reduce((a, x) => a + x[1] * AGE[x[2]], 0); }
  let m; if ((m = /^(\d+)\/(\d+)$/.exec(v))) return m[1] / (+m[2] || 1);
  if (/^cpu/i.test(title) && (m = /^(\d+)m$/.exec(v))) return m[1] / 1000;
  if ((m = /^(-?\d+(?:\.\d+)?)\s*([kmgt]i?)?b?%?(?:\s*\(.*\))?$/i.exec(v))) return m[1] * (UNIT[(m[2] || "").toLowerCase()] || 1);
  return null;
}
function outputView(given) {
  const t = S.tabs.get(S.active), o = given || (t && lastOutput(t)); if (!o?.text?.trim()) return toast("There is no finished output on this screen. Select the lines first.", "warn");
  let json = null; const at = o.text.search(/^\s*[[{]/m);
  if (at >= 0) { const raw = o.text.slice(at).trim(); try { json = JSON.parse(raw); } catch (e) { try { json = raw.split("\n").filter(Boolean).map(x => JSON.parse(x)); } catch (x) { /* not JSON */ } } }
  if (json !== null && typeof json === "object") return jsonView(o, json);
  const tb = parseTable(o.text); if (!tb) return toast("This output is neither a table nor JSON. The Text workbench can edit it.", "warn");
  let by = -1, dir = 1, shown = [];
  const lines = sep => [tb.head, ...shown].map(r => r.map(c => sep === "," && /[",\n]/.test(c) ? `"${c.replace(/"/g, '""')}"` : c).join(sep)).join("\n");
  const copy = s => { clipWrite(s); toast("Copied", "ok", "", 1000); };
  const m = modal(`▦ Table <code class="small">${esc(o.cmd.slice(0, 90))}</code>`, `<div class="row"><input id="tv-q" type="search" placeholder="Filter rows: words, or -word to leave out" aria-label="Filter rows" style="flex:1" spellcheck="false"><span class="muted small" id="tv-n"></span></div><div class="tv"><table class="eco"><thead><tr>${tb.head.map((h, i) => `<th data-c="${i}" tabindex="0" title="Sort by this column">${esc(h)} <span></span></th>`).join("")}</tr></thead><tbody></tbody></table></div>`,
    [["Copy as Markdown", "", () => copy([tb.head, tb.head.map(() => "---"), ...shown].map(r => "| " + r.map(c => c.replace(/\|/g, "\\|")).join(" | ") + " |").join("\n"))], ["Copy as JSON", "", () => copy(JSON.stringify(shown.map(r => Object.fromEntries(tb.head.map((h, i) => [h, r[i] ?? ""]))), null, 2))],
     ["Save as CSV", "", () => { download(`table_${Date.now()}.csv`, "\ufeff" + lines(",").replace(/\n/g, "\r\n")); }]], { wide: true });
  const draw = () => {
    const q = $("#tv-q", m.el).value.toLowerCase().split(/\s+/).filter(Boolean);
    shown = tb.rows.filter(r => { const s = r.join(" ").toLowerCase(); return q.every(w => w[0] === "-" && w.length > 1 ? !s.includes(w.slice(1)) : s.includes(w)); });
    if (by >= 0) shown = shown.map(r => [sortValue(r[by] || "", tb.head[by]), r]).sort(([a, x], [b, y]) => dir * (a !== null && b !== null ? a - b : a !== null ? -1 : b !== null ? 1 : (x[by] || "").localeCompare(y[by] || "", undefined, { numeric: true }))).map(x => x[1]);
    $("tbody", m.el).innerHTML = shown.slice(0, 2000).map(r => `<tr>${r.map(c => `<td${/^(CrashLoopBackOff|Error|Failed|Evicted|OOMKilled|ImagePullBackOff|ErrImagePull|NotReady|failed|Unknown|CreateContainer\w*Error|Exited.*)$/.test(c) ? ' class="fail-t"' : /^(Running|Ready|Completed|Succeeded|active|deployed|Bound|True|Up .*)$/.test(c) ? ' class="ok-t"' : ""}>${esc(c)}</td>`).join("")}</tr>`).join("");
    $("#tv-n", m.el).textContent = `${shown.length} of ${tb.rows.length} rows`;
    $$("th", m.el).forEach((h, i) => { $("span", h).textContent = i === by ? (dir > 0 ? "▲" : "▼") : ""; h.setAttribute("aria-sort", i === by ? (dir > 0 ? "ascending" : "descending") : "none"); });
  };
  const sort = e => { const h = e.target.closest("th"); if (!h || (e.type === "keydown" && e.key !== "Enter")) return; e.preventDefault(); const c = +h.dataset.c; dir = c === by ? -dir : 1; by = c; draw(); };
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
const ERROR_LINE = /\b(error|failed|failure|fatal|exception|panic|critical|traceback|denied|refused|timed out|unreachable|CrashLoopBackOff|OOMKilled|ImagePullBackOff|ErrImagePull|Evicted|NotReady)\b/i;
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
const took = ms => ms < 9950 ? (ms / 1000).toFixed(1) + " s" : ms < 60000 ? Math.round(ms / 1000) + " s" : `${Math.floor(ms / 60000)} m ${Math.round(ms / 1000) % 60} s`;
/** The colour of a command, at once. The engine is on this PC and answers in a few milliseconds; the key must not go out before the answer. */
function riskNow(cmds) {
  const ask = cmds.filter(c => !riskSeen.has(c));
  if (ask.length) try { const x = new XMLHttpRequest(); x.open("POST", "/api/classify", false); x.setRequestHeader("Content-Type", "application/json"); x.send(JSON.stringify({ commands: ask })); JSON.parse(x.responseText).risks.forEach((r, i) => riskSeen.set(ask[i], r)); } catch (e) { return cmds.map(() => "unknown"); }
  return cmds.map(c => riskSeen.get(c));
}
function prodQuestion(t, cmds) {
  if (!t.info.prod || S.settings.prod_guard === false) return true;
  const list = [...new Set(cmds.flatMap(c => [c.trim(), ...c.split("\n").map(x => x.trim())]).filter(Boolean))], rs = riskNow(list), red = list.filter((_, i) => rs[i] === "dangerous" || rs[i] === "unknown");
  if (!red.length) return true;
  const show = red.reduce((a, b) => a.length <= b.length ? a : b).replace(/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/g, " ").slice(0, 600);
  return confirm(`PRODUCTION: ${t.info.title}\n\nThis command is NOT SAFE:\n\n${show}\n\nIt can delete, stop or restart something. Run it?`);
}
const ops = {
  /** Every key typed into a terminal goes through here first. false = do not send it. */
  typed(t, d) {
    if (t.term.buffer.active.type === "alternate") return true;
    if (d.length === 1 || !d.startsWith("\x1b")) {
      if (/[\r\n]/.test(d)) {
        const pasted = d.length > 1 ? d : "", line = cursorLine(t).text, p = splitPrompt(line), cmds = [p ? p.cmd : line, (t.input || "") + pasted.replace(/\r/g, "\n")];
        if (!prodQuestion(t, cmds)) { t.term.focus(); return false; }
        const echo = (p?.cmd || "").trim(), keys = (t.input || "").trim(), cmd = keys.startsWith(echo) ? keys : echo; t.input = "";     // typed faster than the server echoes: the keys know more
        if (p && cmd) this.began(t, cmd, p.head);
        return true;
      }
      if (d === "\x7f" || d === "\b") t.input = (t.input || "").slice(0, -1);
      else if (d === "\x03" || d === "\x15" || d === "\x04") t.input = "";
      else if (d >= " ") t.input = ((t.input || "") + d).slice(-20000);
    } else if (d.startsWith("\x1b[200~")) t.input = ((t.input || "") + d.replace(/\x1b\[20[01]~/g, "").replace(/\r/g, "\n")).slice(-20000);
    return true;
  },
  /** Commands from the command bar, snippets and buttons. */
  sent(r, d) {
    if (!/[\r\n]/.test(d)) return true;
    for (const id of r.ids) {
      const t = S.tabs.get(id); if (!t || t.term.buffer.active.type === "alternate") continue;
      const p = splitPrompt(cursorLine(t).text), before = d.trim() ? "" : p?.cmd || t.input || "";
      if (!prodQuestion(t, [before + d.replace(/\r/g, "\n")])) return false;
      const cmd = (before + d).trim(); t.input = ""; if (p && cmd) this.began(t, cmd, p.head);
    }
    return true;
  },
  began(t, cmd, head) {
    t.run = { cmd, key: promptKey(head), from: performance.now() }; t.took = null;
    const k = kubeOf(cmd);
    if (k.kube && (k.ctx || k.ns || !t.kube)) t.kube = { ctx: k.ctx || t.kube?.ctx || "", ns: k.ns || (k.ctx ? "" : t.kube?.ns) || "", flag: /--context/.test(cmd) || (!k.ctx && !!t.kube?.flag) };
  },
  /** Output arrived: when the prompt is back, the command is done. */
  output(t) {
    if (!t.run) return;
    t.run.last = performance.now(); clearTimeout(t.run.timer);
    t.run.timer = setTimeout(() => {
      const r = t.run; if (!r || t.term.buffer.active.type === "alternate") return;
      const p = splitPrompt(cursorLine(t).text); if (!p || p.cmd.trim() || promptKey(p.head) !== r.key) return;
      const ms = r.last - r.from; t.run = null; t.took = ms; hudDraw(t);
      if (ms >= 15000 && (t.id !== S.active || document.hidden || !document.hasFocus())) toast(`${t.info.title}: finished after ${took(ms)}\n${r.cmd.slice(0, 120)}`, "ok", "", 15000);
    }, 150);
  },
  hud(t, h) {
    const k = t.kube, c = $(".hud-ctx", h), m = $(".hud-cmd", h);
    c.textContent = k && (k.ctx || k.ns) ? `⎈ ${[k.ctx, k.ns].filter(Boolean).join(" / ")}` : "";
    m.textContent = t.info.status !== "connected" ? "" : t.run ? (performance.now() - t.run.from > 1500 ? "⏱ " + took(performance.now() - t.run.from) + " …" : "") : t.took != null ? "⏱ " + took(t.took) : "";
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
