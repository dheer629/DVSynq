/* DVSynq "Pro Max" tool belt: the hot-button toolbar above the terminals and Notepad++-style tools that work
   on terminal output - Find in all tabs (results panel), Mark all, Bookmarks, Filter lines, Compare tabs,
   Text workbench (sort / dedupe / JSON / Base64 / JWT / epoch / extract IPs...), Regex tester, Save / copy output.
   Loaded after app.js. */
"use strict";

S.searches = [];          // newest first: {id, q, flags, scope, when, groups:[{tab,title,hits:[{row,col,len,text}]}], total}
S.bookmarks = {};         // tab id -> [{marker, deco, text}]
let findOpts = { regex: false, mc: false, ww: false, scope: "all" };
try { Object.assign(findOpts, JSON.parse(localStorage.getItem("dt_findopts") || "{}")); } catch (e) { }

// ------------------------------------------------------------------ buffer helpers
function tabOrder() { return S.order.filter(id => S.tabs.has(id)); }
function logicalLines(t) {
  // terminal buffer as logical lines (soft-wrapped rows joined); row = first buffer row of the line.
  // Kept until the terminal changes (at most 10 s): find, filter, jump and copy read the same lines again. Do not change them
  const b = t.term.buffer.active, out = [];
  if (!t.linesWatch) { t.linesWatch = true; const old = () => { t.lines = null; }; t.term.onWriteParsed(old); t.term.onResize(old); t.term.buffer.onBufferChange(old); }
  if (t.lines && t.linesAt === b.length + ":" + b.type) return t.lines;
  for (let y = 0; y < b.length; y++) {
    const l = b.getLine(y); if (!l) continue;
    const s = l.translateToString(true);
    if (l.isWrapped && out.length) { const p = out[out.length - 1]; p.text += s; p.parts.push(s.length); }
    else out.push({ row: y, text: s, parts: [s.length] });
  }
  while (out.length && !out[out.length - 1].text.trim()) out.pop();
  t.lines = out; t.linesAt = b.length + ":" + b.type; clearTimeout(t.linesT); t.linesT = setTimeout(() => { t.lines = null; }, 10000);
  return out;
}
function bufferText(t) { return logicalLines(t).map(l => l.text.replace(/\s+$/, "")).join("\n"); }
function buildRegex(q, o, global = true) {
  if (!q) throw new Error("Type something to find");
  let src = o.regex ? q : q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  if (o.ww) src = `\\b(?:${src})\\b`;
  return new RegExp(src, (global ? "g" : "") + (o.mc ? "" : "i"));
}
function scopeTabs(scope) {
  if (scope === "active") return [S.active].filter(Boolean);
  if (scope === "selected") { const s = selectedTabs(); return s.length ? s : [S.active].filter(Boolean); }
  return tabOrder();
}
function selOrBuffer(t) { return (t && t.term.getSelection()) || ""; }
function revealHit(tid, row, col = 0, len = 0) {
  const t = S.tabs.get(tid); if (!t) return;
  if (S.active !== tid) activate(tid);
  const cols = t.term.cols, r = row + Math.floor(col / cols), c = col % cols;
  t.term.scrollToLine(Math.max(0, r - Math.floor(t.term.rows / 3)));
  if (len) t.term.select(c, r, len);
  t.wrap.classList.remove("flash"); void t.wrap.offsetWidth; t.wrap.classList.add("flash");
}

// ------------------------------------------------------------------ hot-button toolbar
const HOT = [
  ["grp", "Session"],
  ["hb-new", "＋", "New session (Ctrl+Shift+N)", () => editSession({})],
  ["hb-dup", "⧉", "Duplicate active tab (Ctrl+Shift+D)", () => S.active && tabAction(S.active, "duplicate")],
  ["hb-recon", "⟳", "Reconnect active tab (Ctrl+Shift+R)", () => S.active && tabAction(S.active, "reconnect")],
  ["hb-close", "✕", "Close active tab (Ctrl+Shift+W)", () => S.active && closeTab(S.active)],
  ["find"],
  ["grp", "Mark"],
  ["hb-mark", "🖍", "Mark all: highlight every match in every tab", () => markAll()],
  ["hb-unmark", "⌫", "Clear marks and selection highlights", () => clearMarks()],
  ["hb-bm", "🔖", "Toggle bookmark on the selected / cursor line (Ctrl+F2)", () => toggleBookmark()],
  ["hb-bmprev", "⇡", "Previous bookmark (Shift+F2)", () => gotoBookmark(-1)],
  ["hb-bmnext", "⇣", "Next bookmark (F2)", () => gotoBookmark(1)],
  ["hb-bmlist", "☰", "List all bookmarks in the Search results panel", () => listBookmarks()],
  ["grp", "Tools"],
  ["hb-filter", "⧩", "Filter lines: grep the active tab's output (Ctrl+Shift+L)", () => filterDlg()],
  ["hb-compare", "⇋", "Compare two tabs / outputs side by side (Ctrl+Shift+K)", () => compareDlg()],
  ["hb-text", "Tт", "Text workbench: sort, dedupe, JSON, Base64, JWT, epoch, extract IPs... (Ctrl+Shift+Y)", () => textWorkbench()],
  ["hb-regex", ".*", "Regex tester", () => regexDlg()],
  ["hb-net", "📡", "Network tools: TCP check, port scan, ping, DNS, who uses a port", () => networkDlg()],
  ["hb-jwt", "🔐", "JWT decoder", () => jwtDlg()],
  ["grp", "Output"],
  ["hb-save", "💾", "Save the active tab's output to a .txt file (Ctrl+S)", () => saveOutput()],
  ["hb-copy", "📋", "Copy the active tab's whole output", () => copyOutput()],
  ["hb-clear", "🧹", "Clear the active tab's scrollback", () => { const t = S.tabs.get(S.active); t && (t.term.clear(), toast("Scrollback cleared", "ok", "", 1200)); }],
  ["hb-fminus", "A−", "Smaller font (Ctrl+-)", () => changeFont(-1)],
  ["hb-fplus", "A+", "Bigger font (Ctrl+=)", () => changeFont(1)],
  ["hb-multi", "📢", "MultiExec · Check the current terminal and at least one other, then confirm (Ctrl+Shift+M)", () => setMultiExec(!S.multiexec)],
  ["grp", "AI", "ai"],
  ["hb-explain", "✦?", "Explain the selected output with AI (Ctrl+Shift+E)", () => explainSelection()],
  ["hb-aifind", "✦🔎", "Ask AI to analyse the latest search results", () => askAboutResults()],
  ["hb-aidiag", "✦🩺", "Ask AI to diagnose the active tab (errors, failing pods, root cause)", () => diagnoseTab()],
];
function renderHotbar() {
  const hb = $("#hotbar");
  hb.innerHTML = HOT.map(h => {
    if (h[0] === "grp") return `<span class="hb-sep ${h[2] ? "ai-only" : ""}" title="${h[1]}"></span>`;
    if (h[0] === "find") return `<span class="hb-find" role="search">
        <input id="hb-q" placeholder="Find in all tabs…  (Ctrl+Shift+H)" spellcheck="false" autocomplete="off" title="Enter = Find all (results panel), Shift+Enter = find previous in active tab">
        <button class="hbt tog ${findOpts.mc ? "on" : ""}" data-fo="mc" title="Match case">Aa</button>
        <button class="hbt tog ${findOpts.ww ? "on" : ""}" data-fo="ww" title="Whole word">W</button>
        <button class="hbt tog ${findOpts.regex ? "on" : ""}" data-fo="regex" title="Regular expression">.*</button>
        <select id="hb-scope" title="Where to search"><option value="all">All tabs</option><option value="active">Active tab</option><option value="selected">Ticked tabs</option></select>
        <button class="hbt" id="hb-findprev" title="Find previous in active tab (Shift+Enter)">↑</button>
        <button class="hbt" id="hb-findnext" title="Find next in active tab">↓</button>
        <button class="hbt primary" id="hb-findall" title="Find all in the selected tabs - results open in the Search results panel">Find all</button></span>`;
    return `<button class="hbt ${["hb-explain", "hb-aifind", "hb-aidiag"].includes(h[0]) ? "ai-only" : ""}" id="${h[0]}" title="${h[2]}">${h[1]}</button>`;
  }).join("") + `<span class="dgrow"></span><button class="hbt" id="hb-more" title="More tools / customise">⋯</button>`;
  for (const h of HOT) if (h[0].startsWith("hb-")) $("#" + h[0]).onclick = guard(h[3]);
  $("#hb-scope").value = findOpts.scope;
  $("#hb-scope").onchange = e => { findOpts.scope = e.target.value; saveFindOpts(); };
  $$("[data-fo]", hb).forEach(b => b.onclick = () => { findOpts[b.dataset.fo] = !findOpts[b.dataset.fo]; b.classList.toggle("on", findOpts[b.dataset.fo]); saveFindOpts(); });
  const q = $("#hb-q");
  q.onkeydown = e => {
    if (e.key === "Enter") { e.preventDefault(); e.shiftKey ? findStep(-1) : findAll(); }
    if (e.key === "Escape") { q.blur(); clearMarks(); if (L.findOnly) { L.findOnly = false; toggleBar("hotbar"); } S.active && S.tabs.get(S.active).term.focus(); }
  };
  $("#hb-findall").onclick = () => findAll();
  $("#hb-findnext").onclick = () => findStep(1);
  $("#hb-findprev").onclick = () => findStep(-1);
  $("#hb-more").onclick = e => menu(e, [
    ["🔎 Find in all tabs   Ctrl+Shift+H", () => SearchUI.allTabs()], ["⧩ Filter lines…   Ctrl+Shift+L", filterDlg],
    ["⇋ Compare tabs…   Ctrl+Shift+K", compareDlg], ["Tт Text workbench…   Ctrl+Shift+Y", () => textWorkbench()], [".* Regex tester…", () => regexDlg()],
    "-", ["🔖 Toggle bookmark   Ctrl+F2", toggleBookmark], ["☰ List bookmarks", listBookmarks], ["Clear all bookmarks", clearBookmarks],
    "-", ["📜 Session logs…", logsDlg], ["🧾 Scripts…", scriptsDlg], ["📋 New MOP", newMop], ["✔ Check a MOP…", () => mopCheck()], ["🗒 New cheat sheet", newCheatsheet],
    "-", ["Hide this toolbar (View menu brings it back)", () => toggleBar("hotbar")],
  ]);
}
/** An unfinished expression such as "(" gets a hint. The terminal would keep it and fail again with each new line of output. */
function regexOk(q, o) { try { buildRegex(q, o); return true; } catch (e) { toast(e.message.replace("Invalid regular expression", "This expression is not complete"), "warn"); return false; } }
function saveFindOpts() { try { localStorage.setItem("dt_findopts", JSON.stringify(findOpts)); } catch (e) { } }
const SEARCH_DECO = { matchBackground: "#614d00", activeMatchBackground: "#a40e26", matchOverviewRuler: "#d29922", activeMatchColorOverviewRuler: "#f85149" };
function findStep(dir) {
  const t = S.tabs.get(S.active); if (!t) return toast("No active tab", "warn");
  const q = $("#hb-q").value; if (!q || !regexOk(q, findOpts)) return;
  const o = { regex: findOpts.regex, caseSensitive: findOpts.mc, wholeWord: findOpts.ww, decorations: SEARCH_DECO };
  const ok = dir > 0 ? t.search.findNext(q, o) : t.search.findPrevious(q, o);
  if (!ok) toast(`"${q}" not found in ${t.info.title}`, "warn", "", 1500);
}

// ------------------------------------------------------------------ Find in all tabs -> Search results panel
function findAll(q = $("#hb-q").value, opt = {}) {
  const o = Object.assign({}, findOpts, opt);
  let rx;
  try { rx = buildRegex(q, o); } catch (e) { return toast(e.message.replace(/^Invalid regular expression: /, "Bad regex: "), "error"); }
  const groups = []; let total = 0;
  for (const id of scopeTabs(o.scope)) {
    const t = S.tabs.get(id); if (!t) continue;
    const hits = [];
    logicalLines(t).forEach((l, i) => {
      rx.lastIndex = 0; let m; const marks = [];
      while ((m = rx.exec(l.text)) && marks.length < 50) { if (!m[0].length) { rx.lastIndex++; continue; } marks.push([m.index, m[0].length]); }
      if (marks.length && total < 5000) { hits.push({ line: i + 1, row: l.row, text: l.text.replace(/\s+$/, ""), marks }); total += marks.length; }
    });
    if (hits.length) groups.push({ tab: id, title: t.info.title, hits });
  }
  const rec = { id: Date.now(), q, flags: (o.mc ? "Aa " : "") + (o.ww ? "W " : "") + (o.regex ? ".*" : ""), scope: o.scope, when: new Date().toLocaleTimeString(), groups, total, kind: "find" };
  pushResults(rec);
  if (!total) toast(`No match for "${q}"`, "warn", "", 1800);
  if (o.mark !== false) markAll(q, o, true);
  return rec;
}
function pushResults(rec) {
  S.searches.unshift(rec); S.searches = S.searches.slice(0, 12);
  if (!panelVisible("search")) showPanel("search", { silent: true });
  renderResults();
}
function hl(text, marks) {
  let out = "", p = 0;
  for (const [s, n] of marks) { if (s < p) continue; out += esc(text.slice(p, s)) + `<mark>${esc(text.slice(s, s + n))}</mark>`; p = s + n; }
  return out + esc(text.slice(p));
}
function renderResults() {
  const box = $("#sr-list"); if (!box) return;
  if (!S.searches.length) { box.innerHTML = `<p class="muted" style="padding:10px">Use <b>Find all</b> in the toolbar above the terminals (Ctrl+Shift+H). Results from every tab appear here, grouped by tab - click a line to jump to it, like Notepad++'s <i>Search results</i>.</p>`; return; }
  box.innerHTML = S.searches.map((s, si) => `<div class="sr-search ${si ? "collapsed" : ""}" data-si="${si}">
    <div class="sr-head" title="Click to expand / collapse">${s.kind === "bookmarks" ? "🔖 Bookmarks" : s.kind === "filter" ? "⧩ Filter" : "🔎 Search"} <b>"${esc(s.q)}"</b>
      <span class="muted">(${s.total} hit${s.total === 1 ? "" : "s"} in ${s.groups.length} tab${s.groups.length === 1 ? "" : "s"}) ${esc(s.flags || "")} · ${s.when}</span></div>
    ${s.groups.map((g, gi) => `<div class="sr-tab" data-gi="${gi}"><div class="sr-th">▾ ${esc(g.title)} <span class="muted">(${g.hits.length} line${g.hits.length === 1 ? "" : "s"})</span></div>
      ${g.hits.slice(0, 2000).map((h, hi) => `<div class="sr-hit" data-tab="${g.tab}" data-row="${h.row}" data-col="${h.marks[0] ? h.marks[0][0] : 0}" data-len="${h.marks[0] ? h.marks[0][1] : 0}" data-k="${si}:${gi}:${hi}"><span class="ln">Line ${h.line}:</span> <span class="tx">${hl(h.text, h.marks)}</span></div>`).join("")}</div>`).join("")}</div>`).join("");
}
function resultsText(s = S.searches[0]) {
  if (!s) return "";
  return `Search "${s.q}" (${s.total} hits in ${s.groups.length} tabs)\r\n` + s.groups.map(g => `  ${g.title} (${g.hits.length} lines)\r\n` +
    g.hits.map(h => `    Line ${h.line}: ${h.text}`).join("\r\n")).join("\r\n") + "\r\n";
}
function askAboutResults() {
  const s = S.searches[0];
  if (!s) return toast("Run Find all first", "warn");
  askAgent(`Analyse these search results from my terminal tabs (pattern "${s.q}"). Group them by root cause, say which tabs/hosts are affected, what is wrong and the exact next commands to run.\n\n\`\`\`\n${resultsText(s).slice(0, 12000)}\n\`\`\``);
}
document.addEventListener("click", e => {
  const hit = e.target.closest(".sr-hit");
  if (hit) { $$(".sr-hit.sel").forEach(x => x.classList.remove("sel")); hit.classList.add("sel"); revealHit(hit.dataset.tab, +hit.dataset.row, +hit.dataset.col, +hit.dataset.len); return; }
  const th = e.target.closest(".sr-th"); if (th) { th.parentElement.classList.toggle("collapsed"); return; }
  const sh = e.target.closest(".sr-head"); if (sh) { sh.parentElement.classList.toggle("collapsed"); return; }
  const a = e.target.closest("[data-sr]"); if (!a) return;
  const s = S.searches[0];
  ({
    copy: () => { clipWrite(resultsText(s)); toast("Results copied", "ok", "", 1200); },
    save: () => s && download(`search_${s.q.replace(/\W+/g, "_").slice(0, 30)}_${Date.now()}.txt`, resultsText(s)),
    ai: askAboutResults,
    clear: () => { S.searches = []; renderResults(); clearMarks(); },
    collapse: () => $$(".sr-search").forEach(x => x.classList.add("collapsed")),
    expand: () => $$(".sr-search").forEach(x => x.classList.remove("collapsed")),
  })[a.dataset.sr]();
});
document.addEventListener("keydown", e => {   // F4 / Shift+F4 = next / previous result (Notepad++)
  if (e.key !== "F4" || e.ctrlKey || e.metaKey || e.altKey || $("#modal-root .overlay") || !S.searches.length) return;
  const all = $$(".sr-search:not(.collapsed) .sr-hit"); if (!all.length) return;
  const i = all.findIndex(x => x.classList.contains("sel"));
  const n = all[i < 0 ? (e.shiftKey ? all.length - 1 : 0) : (i + (e.shiftKey ? -1 : 1) + all.length) % all.length];
  e.preventDefault(); e.stopImmediatePropagation(); n.scrollIntoView({ block: "nearest" }); n.click();
}, true);

// ------------------------------------------------------------------ Mark all
function markAll(q = $("#hb-q").value, o = findOpts, quiet = false) {
  if (!q) return toast("Type the text to mark in the find box", "warn");
  if (!regexOk(q, o)) return;
  let n = 0;
  for (const id of scopeTabs(o.scope)) {
    const t = S.tabs.get(id); if (!t) continue;
    t.search.clearDecorations();
    if (t.search.findNext(q, { regex: o.regex, caseSensitive: o.mc, wholeWord: o.ww, decorations: SEARCH_DECO, incremental: false })) n++;
    t.term.clearSelection();
  }
  S.marked = q;
  if (!quiet) toast(`Marked "${q}" in ${n} tab(s)`, n ? "ok" : "warn", "", 1500);
}
function clearMarks() { S.tabs.forEach(t => { try { t.search.clearDecorations(); t.term.clearSelection(); } catch (e) { } }); S.marked = ""; }

// ------------------------------------------------------------------ Bookmarks
function curRow(t) {
  const p = t.term.getSelectionPosition();
  if (p) return p.start.y;
  const b = t.term.buffer.active; return b.baseY + b.cursorY;
}
function toggleBookmark(tid = S.active, row) {
  const t = S.tabs.get(tid); if (!t) return toast("No active tab", "warn");
  row = row ?? curRow(t);
  const list = S.bookmarks[tid] = (S.bookmarks[tid] || []).filter(b => !b.marker.isDisposed);
  const ex = list.find(b => b.marker.line === row);
  if (ex) { ex.deco && ex.deco.dispose(); ex.marker.dispose(); S.bookmarks[tid] = list.filter(b => b !== ex); toast("Bookmark removed", "ok", "", 1000); return; }
  const b = t.term.buffer.active, off = row - (b.baseY + b.cursorY);
  const marker = t.term.registerMarker(off);
  if (!marker) return toast("Can't bookmark that line (outside scrollback)", "warn");
  const deco = t.term.registerDecoration({ marker, width: t.term.cols, backgroundColor: "#1f6feb33", layer: "bottom", overviewRulerOptions: { color: "#58a6ff", position: "left" } });
  deco && deco.onRender(el => { el.classList.add("bm-line"); el.title = "Bookmark"; });
  const text = (b.getLine(row)?.translateToString(true) || "").trim();
  list.push({ marker, deco, text }); S.bookmarks[tid] = list;
  toast(`🔖 Bookmarked line ${row + 1}: ${text.slice(0, 50)}`, "ok", "", 1400);
}
function gotoBookmark(dir) {
  const t = S.tabs.get(S.active); if (!t) return;
  const list = (S.bookmarks[S.active] || []).filter(b => !b.marker.isDisposed).sort((a, b) => a.marker.line - b.marker.line);
  if (!list.length) return toast("No bookmarks in this tab (Ctrl+F2 adds one)", "warn");
  const top = t.term.buffer.active.viewportY + Math.floor(t.term.rows / 3);
  const n = dir > 0 ? (list.find(b => b.marker.line > top) || list[0]) : ([...list].reverse().find(b => b.marker.line < top) || list[list.length - 1]);
  revealHit(S.active, n.marker.line, 0, t.term.cols);
}
function listBookmarks() {
  const groups = [];
  for (const id of tabOrder()) {
    const l = (S.bookmarks[id] || []).filter(b => !b.marker.isDisposed).sort((a, b) => a.marker.line - b.marker.line);
    if (l.length) groups.push({ tab: id, title: S.tabs.get(id).info.title, hits: l.map(b => ({ line: b.marker.line + 1, row: b.marker.line, text: b.text, marks: [] })) });
  }
  pushResults({ id: Date.now(), q: "bookmarks", kind: "bookmarks", when: new Date().toLocaleTimeString(), groups, total: groups.reduce((a, g) => a + g.hits.length, 0) });
}
function clearBookmarks() { Object.values(S.bookmarks).flat().forEach(b => { b.deco && b.deco.dispose(); b.marker.dispose(); }); S.bookmarks = {}; toast("Bookmarks cleared", "ok", "", 1000); }
document.addEventListener("keydown", e => {
  if (e.key !== "F2") return;
  if (e.ctrlKey) { e.preventDefault(); e.stopPropagation(); toggleBookmark(); return; }
  if ((S.bookmarks[S.active] || []).some(b => !b.marker.isDisposed)) { e.preventDefault(); e.stopPropagation(); gotoBookmark(e.shiftKey ? -1 : 1); }
}, true);

// ------------------------------------------------------------------ Filter lines (grep the output)
function filterDlg(preset = {}) {
  const tabs = tabOrder(); if (!tabs.length) return toast("Open a tab first", "warn");
  const sel = S.tabs.get(S.active)?.term.getSelection().trim();
  const m = family("text", "filter", modal("Tт Text tools · Filter lines", `<div class="form-grid">
      <label>Tab</label><select id="fl-tab">${tabs.map(id => `<option value="${id}" ${id === S.active ? "selected" : ""}>${esc(S.tabs.get(id).info.title)}</option>`).join("")}<option value="*">All tabs</option></select>
      <label>Pattern</label><input id="fl-q" value="${esc(preset.q || (sel && !sel.includes("\n") ? sel : ""))}" placeholder="e.g. ERROR|CrashLoopBackOff|Evicted" spellcheck="false">
      <label>Options</label><div class="row wrap"><label><input type="checkbox" id="fl-rx" checked> regex</label><label><input type="checkbox" id="fl-mc"> match case</label>
        <label><input type="checkbox" id="fl-inv"> invert (lines NOT matching, grep -v)</label><label>context ±<input id="fl-ctx" type="number" min="0" max="20" value="0" style="width:52px"></label>
        <label><input type="checkbox" id="fl-ln" checked> line numbers</label><label><input type="checkbox" id="fl-dd"> remove duplicates</label></div>
      <label>Presets</label><div class="row wrap">${[["Errors", "error|fail|fatal|exception|panic|refused|denied|timeout|timed out|unreachable|no route to host|reset by peer|broken pipe|unable to|critical|severe"], ["Warnings", "warn"], ["K8s problems", "CrashLoopBackOff|Error|Evicted|OOMKilled|ImagePull|Pending|Terminating|0/\\d+"],
      ["HTTP 4xx/5xx", "\\s[45]\\d\\d\\s"], ["IPs", "\\b\\d{1,3}(\\.\\d{1,3}){3}\\b"], ["Timestamps", "\\d{4}-\\d\\d-\\d\\d[T ]\\d\\d:\\d\\d"]].map(([n, p]) => `<button class="btn small" type="button" data-fp="${esc(p)}">${n}</button>`).join("")}</div>
    </div><div class="muted small" id="fl-stat"></div><textarea id="fl-out" class="mono" rows="16" readonly spellcheck="false"></textarea>`,
    [["Show as search results", "", () => { const q = $("#fl-q", m.el).value; if (!q) return false; findAll(q, { regex: $("#fl-rx", m.el).checked, mc: $("#fl-mc", m.el).checked, ww: false, scope: $("#fl-tab", m.el).value === "*" ? "all" : "active" }); return true; }],
     ["Open in Text workbench", "", () => { textWorkbench($("#fl-out", m.el).value); return true; }],
     ["Copy", "", () => { clipWrite($("#fl-out", m.el).value); toast("Copied", "ok", "", 1000); }],
     ["Save .txt", "", () => download(`filtered_${Date.now()}.txt`, $("#fl-out", m.el).value.replace(/\n/g, "\r\n"))],
     ["Ask AI", "primary", () => { askAgent(`Analyse these filtered terminal lines (pattern "${$("#fl-q", m.el).value}"). What is wrong and what should I run next?\n\n\`\`\`\n${$("#fl-out", m.el).value.slice(0, 12000)}\n\`\`\``); return true; }, "ai"]], { wide: true }));
  const run = () => {
    const q = $("#fl-q", m.el).value, inv = $("#fl-inv", m.el).checked, ctx = +$("#fl-ctx", m.el).value || 0, tid = $("#fl-tab", m.el).value;
    let rx; try { rx = q ? buildRegex(q, { regex: $("#fl-rx", m.el).checked, mc: $("#fl-mc", m.el).checked }, false) : null; } catch (e) { $("#fl-stat", m.el).textContent = "⚠ " + e.message; return; }
    const out = []; let n = 0, total = 0;
    for (const id of tid === "*" ? tabOrder() : [tid]) {
      const t = S.tabs.get(id); if (!t) continue;
      const ls = logicalLines(t); total += ls.length;
      const keep = new Set();
      ls.forEach((l, i) => { if (!rx || (rx.test(l.text) !== inv)) { n++; for (let k = Math.max(0, i - ctx); k <= Math.min(ls.length - 1, i + ctx); k++) keep.add(k); } });
      if (tid === "*" && keep.size) out.push(`==== ${t.info.title} ====`);
      let prev = -2;
      [...keep].sort((a, b) => a - b).forEach(i => { if (ctx && prev >= 0 && i > prev + 1) out.push("--"); out.push(($("#fl-ln", m.el).checked ? String(i + 1).padStart(5) + ": " : "") + ls[i].text.replace(/\s+$/, "")); prev = i; });
    }
    let res = out;
    if ($("#fl-dd", m.el).checked) { const seen = new Set(); res = out.filter(l => { const k = l.replace(/^\s*\d+: /, ""); if (seen.has(k)) return false; seen.add(k); return true; }); }
    $("#fl-out", m.el).value = res.join("\n");
    $("#fl-stat", m.el).textContent = `${n} matching line(s) of ${total}${inv ? " (inverted)" : ""}`;
  };
  $$("input,select", m.el).forEach(x => x.addEventListener("input", run));
  $$("[data-fp]", m.el).forEach(b => b.onclick = () => { $("#fl-q", m.el).value = b.dataset.fp; $("#fl-rx", m.el).checked = true; run(); });
  run();
  return m;
}

// ------------------------------------------------------------------ Compare tabs (diff)
function diffLines(a, b) {
  // Myers O(ND) on line arrays; returns ops [["=", ai, bi] | ["-", ai] | ["+", bi]]. Lines become numbers and the
  // steps small typed arrays, so two long outputs with nothing in common are compared in a moment
  const ids = new Map(), num = l => { let i = ids.get(l); if (i === undefined) ids.set(l, i = ids.size); return i; };
  const A = Int32Array.from(a, num), B = Int32Array.from(b, num), n = A.length, m = B.length, max = n + m, mid = Math.min(max, 4001) + 1;
  const v = new Int32Array(2 * mid + 1), trace = [];
  outer: for (let d = 0; d <= max; d++) {
    trace.push(v.slice(mid - d - 1, mid + d + 2));          // what the way back needs of this step: -d-1 … d+1
    for (let k = -d; k <= d; k += 2) {
      let x = (k === -d || (k !== d && v[mid + k - 1] < v[mid + k + 1])) ? v[mid + k + 1] : v[mid + k - 1] + 1, y = x - k;
      while (x < n && y < m && A[x] === B[y]) { x++; y++; }
      v[mid + k] = x;
      if (x >= n && y >= m) break outer;
    }
    if (d > 4000) return null;
  }
  const ops = []; let x = n, y = m;
  for (let d = trace.length - 1; d >= 0; d--) {
    const vv = trace[d], o = d + 1, k = x - y;
    const pk = (k === -d || (k !== d && vv[o + k - 1] < vv[o + k + 1])) ? k + 1 : k - 1;
    const px = vv[o + pk], py = px - pk;
    while (x > px && y > py) ops.push(["=", --x, --y]);
    if (d > 0) { if (x === px) ops.push(["+", --y]); else ops.push(["-", --x]); }
  }
  return ops.reverse();
}
function compareDlg() {
  const tabs = tabOrder();
  const opts = tabs.map(id => `<option value="${id}">${esc(S.tabs.get(id).info.title)}</option>`).join("") + `<option value="#paste">Pasted text…</option>`;
  const m = family("text", "compare", modal("Tт Text tools · Compare tabs", `<div class="row wrap">
      <label>Left <select id="cp-a">${opts}</select></label><label>Right <select id="cp-b">${opts}</select></label>
      <label><input type="checkbox" id="cp-ws" checked> ignore whitespace</label><label><input type="checkbox" id="cp-num"> ignore numbers / ages / timestamps</label>
      <label><input type="checkbox" id="cp-case"> ignore case</label><label><input type="checkbox" id="cp-only" checked> only differences (±3 lines)</label>
      <label>last <input id="cp-n" type="number" value="500" min="10" max="20000" style="width:70px"> lines</label></div>
    <div class="row hidden" id="cp-paste"><textarea id="cp-ta" class="mono" rows="5" placeholder="Left pasted text"></textarea><textarea id="cp-tb" class="mono" rows="5" placeholder="Right pasted text"></textarea></div>
    <div class="muted small" id="cp-stat"></div><div id="cp-out" class="diffview"></div>`,
    [["Copy unified diff", "", () => { clipWrite(S.lastDiff || ""); toast("Diff copied", "ok", "", 1000); }],
     ["Save .diff", "", () => download(`compare_${Date.now()}.diff`, (S.lastDiff || "").replace(/\n/g, "\r\n"))],
     ["Ask AI to explain", "primary", () => { askAgent(`Explain the differences between these two terminal outputs (left = ${S.diffNames[0]}, right = ${S.diffNames[1]}). Which differences matter operationally and what should I do?\n\n\`\`\`diff\n${(S.lastDiff || "").slice(0, 12000)}\n\`\`\``); return true; }, "ai"]], { wide: true, cls: "xwide" }));
  if (tabs.length > 1) $("#cp-b", m.el).value = tabs.find(x => x !== S.active) || tabs[1];
  $("#cp-a", m.el).value = S.active || tabs[0] || "#paste";
  const src = (sel, ta) => {
    const v = $(sel, m.el).value;
    if (v === "#paste") return $(ta, m.el).value.split(/\r?\n/);
    const t = S.tabs.get(v); return t ? bufferText(t).split("\n").slice(-(+$("#cp-n", m.el).value || 500)) : [];
  };
  const run = () => {
    const paste = [$("#cp-a", m.el).value, $("#cp-b", m.el).value].includes("#paste");
    $("#cp-paste", m.el).classList.toggle("hidden", !paste);
    const a = src("#cp-a", "#cp-ta"), b = src("#cp-b", "#cp-tb");
    const norm = s => { let x = s; if ($("#cp-ws", m.el).checked) x = x.replace(/\s+/g, " ").trim(); if ($("#cp-num", m.el).checked) x = x.replace(/\d+(\.\d+)?[smhd]?\b/g, "#"); if ($("#cp-case", m.el).checked) x = x.toLowerCase(); return x; };
    const ops = diffLines(a.map(norm), b.map(norm));
    if (!ops) { $("#cp-stat", m.el).textContent = "Too many differences to align - reduce the number of lines"; return; }
    let add = 0, del = 0, rows = [], uni = [];
    S.diffNames = [$("#cp-a", m.el).selectedOptions[0].text, $("#cp-b", m.el).selectedOptions[0].text];
    uni.push(`--- ${S.diffNames[0]}`, `+++ ${S.diffNames[1]}`);
    // pair consecutive -/+ as "changed" rows for the side-by-side view
    for (let i = 0; i < ops.length; i++) {
      const o = ops[i];
      if (o[0] === "=") { rows.push(["eq", o[1], a[o[1]], o[2], b[o[2]]]); uni.push(" " + a[o[1]]); continue; }
      const dels = [], adds = [];
      while (i < ops.length && ops[i][0] !== "=") { (ops[i][0] === "-" ? dels : adds).push(ops[i][1]); i++; }
      i--;
      for (let k = 0; k < Math.max(dels.length, adds.length); k++) {
        const da = dels[k], ab = adds[k];
        rows.push([da != null && ab != null ? "chg" : da != null ? "del" : "add", da, da != null ? a[da] : "", ab, ab != null ? b[ab] : ""]);
      }
      dels.forEach(x => uni.push("-" + a[x])); adds.forEach(x => uni.push("+" + b[x])); del += dels.length; add += adds.length;
    }
    S.lastDiff = uni.join("\n");
    let show = rows;
    if ($("#cp-only", m.el).checked) {
      const keep = new Set(); rows.forEach((r, i) => { if (r[0] !== "eq") for (let k = i - 3; k <= i + 3; k++) keep.add(k); });
      show = []; let prev = -1;
      rows.forEach((r, i) => { if (keep.has(i)) { if (prev >= 0 && i > prev + 1) show.push(["gap"]); show.push(r); prev = i; } });
    }
    $("#cp-stat", m.el).innerHTML = add + del ? `<span class="ok-t">+${add} added</span> · <span class="fail-t">−${del} removed</span> · ${rows.filter(r => r[0] === "chg").length} changed · ${a.length} vs ${b.length} lines` : `<span class="ok-t">✔ Identical</span> (${a.length} lines, with the selected ignore options)`;
    $("#cp-out", m.el).innerHTML = `<table class="diff"><tr><th></th><th>${esc(S.diffNames[0])}</th><th></th><th>${esc(S.diffNames[1])}</th></tr>${show.slice(0, 3000).map(r => r[0] === "gap" ? `<tr class="gap"><td colspan="4">⋯</td></tr>` :
      `<tr class="${r[0]}"><td class="ln">${r[1] != null ? r[1] + 1 : ""}</td><td>${esc(r[2] ?? "")}</td><td class="ln">${r[3] != null ? r[3] + 1 : ""}</td><td>${esc(r[4] ?? "")}</td></tr>`).join("")}</table>`;
  };
  $$("input,select,textarea", m.el).forEach(x => x.addEventListener("input", run));
  run();
  return m;
}

// ------------------------------------------------------------------ Text workbench
const b64e = s => btoa(String.fromCharCode(...new TextEncoder().encode(s)));
const b64d = s => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/").replace(/\s+/g, "") + "===".slice((s.replace(/\s+/g, "").length + 3) % 4)), c => c.charCodeAt(0)));
function toYaml(v, ind = "") {
  if (v === null) return "null";
  if (Array.isArray(v)) return v.length ? v.map(x => `\n${ind}- ` + (typeof x === "object" && x ? toYaml(x, ind + "  ").replace(/^\n\s*/, "") : toYaml(x, ind + "  "))).join("") : "[]";
  if (typeof v === "object") return Object.keys(v).length ? Object.entries(v).map(([k, x]) => `\n${ind}${/^[\w.-]+$/.test(k) ? k : JSON.stringify(k)}:` + (typeof x === "object" && x && Object.keys(x).length ? toYaml(x, ind + "  ") : " " + toYaml(x, ind + "  "))).join("") : "{}";
  if (typeof v === "string") return /^[\w./@:-][\w ./@:-]*$/.test(v) && !/^(true|false|null|yes|no|\d[\d.e+-]*)$/i.test(v) ? v : JSON.stringify(v);
  return String(v);
}
const linesOp = f => s => f(s.replace(/\r\n/g, "\n").split("\n")).join("\n");
const TEXT_OPS = [
  ["Lines", [
    ["Sort A→Z", linesOp(l => [...l].sort((a, b) => a.localeCompare(b)))], ["Sort Z→A", linesOp(l => [...l].sort((a, b) => b.localeCompare(a)))],
    ["Sort numeric", linesOp(l => [...l].sort((a, b) => (parseFloat(a.match(/-?\d+(\.\d+)?/)?.[0]) || 0) - (parseFloat(b.match(/-?\d+(\.\d+)?/)?.[0]) || 0)))],
    ["Remove duplicates", linesOp(l => [...new Set(l)])], ["Count duplicates (uniq -c)", linesOp(l => { const c = new Map(); l.forEach(x => c.set(x, (c.get(x) || 0) + 1)); return [...c].sort((a, b) => b[1] - a[1]).map(([x, n]) => String(n).padStart(6) + "  " + x); })],
    ["Remove blank lines", linesOp(l => l.filter(x => x.trim()))], ["Trim spaces", linesOp(l => l.map(x => x.trim()))], ["Reverse lines", linesOp(l => [...l].reverse())],
    ["Add line numbers", linesOp(l => l.map((x, i) => String(i + 1).padStart(5) + "  " + x))], ["Join lines with ,", s => s.split(/\r?\n/).filter(x => x.trim()).map(x => x.trim()).join(",")],
    ["Split on , ; |", s => s.split(/\s*[,;|]\s*/).join("\n")], ["Align columns", linesOp(l => { const rows = l.map(x => x.trim().split(/\s{2,}|\t/)); const w = []; rows.forEach(r => r.forEach((c, i) => w[i] = Math.max(w[i] || 0, c.length))); return rows.map(r => r.map((c, i) => c.padEnd(w[i])).join("  ").trimEnd()); })],
  ]],
  ["Case", [["UPPER", s => s.toUpperCase()], ["lower", s => s.toLowerCase()], ["Title Case", s => s.replace(/\w\S*/g, w => w[0].toUpperCase() + w.slice(1).toLowerCase())]]],
  ["Encode", [["Base64 encode", b64e], ["Base64 decode", b64d], ["URL encode", s => encodeURIComponent(s)], ["URL decode", s => decodeURIComponent(s)],
    ["Hex dump", s => [...new TextEncoder().encode(s)].map(b => b.toString(16).padStart(2, "0")).join(" ").replace(/((?:\w\w ){16})/g, "$1\n")],
    ["Strip ANSI / colours", s => s.replace(/\x1b\[[0-9;?]*[ -/]*[@-~]/g, "").replace(/\x1b\][^\x07]*\x07/g, "")], ["HTML escape", s => esc(s)]]],
  ["Data", [["JSON pretty", s => JSON.stringify(JSON.parse(s), null, 2)], ["JSON minify", s => JSON.stringify(JSON.parse(s))], ["JSON → YAML", s => toYaml(JSON.parse(s)).replace(/^\n/, "")],
    ["JWT decode", s => { const p = s.trim().split("."); if (p.length < 2) throw new Error("Not a JWT (header.payload.signature)"); const h = JSON.parse(b64d(p[0])), b = JSON.parse(b64d(p[1])); for (const k of ["exp", "iat", "nbf", "auth_time"]) if (b[k]) b[k + "_utc"] = new Date(b[k] * 1000).toISOString(); return "// header\n" + JSON.stringify(h, null, 2) + "\n// payload\n" + JSON.stringify(b, null, 2) + (b.exp ? `\n// ${b.exp * 1000 < Date.now() ? "EXPIRED" : "valid until"} ${new Date(b.exp * 1000).toISOString()}` : ""); }],
    ["Epoch → date", s => s.replace(/\b(1\d{9})(\d{3})?\b/g, (m, a, ms) => `${m} [${new Date(+a * 1000 + (ms ? +ms : 0)).toISOString()}]`)], ["Date → epoch", s => s.replace(/\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:?\d\d)?/g, m => `${m} [${Math.floor(Date.parse(m.replace(" ", "T")) / 1000)}]`)],
    ["SHA-256", async s => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, "0")).join("")],
    ["Stats", s => { const l = s.split(/\r?\n/); return `lines: ${l.length}\nnon-blank lines: ${l.filter(x => x.trim()).length}\nunique lines: ${new Set(l).size}\nwords: ${(s.match(/\S+/g) || []).length}\ncharacters: ${s.length}\nlongest line: ${Math.max(0, ...l.map(x => x.length))}`; }]]],
  ["Extract", [["IP addresses", s => [...new Set(s.match(/\b(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}(?::\d+)?\b/g) || [])].join("\n")],
    ["URLs", s => [...new Set(s.match(/\bhttps?:\/\/[^\s"'<>)]+/g) || [])].join("\n")], ["Error / warning lines", linesOp(l => l.filter(x => /error|fail|fatal|exception|panic|refused|denied|timeout|warn|crashloop|oomkilled|evicted/i.test(x)))],
    ["K8s pod names", s => [...new Set(s.match(/\b[a-z0-9]([a-z0-9-]{0,50}[a-z0-9])?-[a-z0-9]{8,10}-[a-z0-9]{5}\b|\b[a-z0-9][a-z0-9-]*-\d+\b(?=\s+\d+\/\d+)/g) || [])].join("\n")],
    ["Hostnames / FQDNs", s => [...new Set(s.match(/\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b/gi) || [])].join("\n")], ["Numbers", s => (s.match(/-?\d+(\.\d+)?/g) || []).join("\n")]]],
];
function textWorkbench(input) {
  const t = S.tabs.get(S.active);
  input = input ?? (selOrBuffer(t) || "");
  const m = family("text", "bench", modal("Tт Text tools · Workbench", `<div class="tw-grid">
      <div class="tw-col"><div class="row"><b>Input</b><span class="grow"></span><button class="btn small" type="button" id="tw-fromsel" title="Load the active tab's selection">⇤ selection</button>
        <button class="btn small" type="button" id="tw-fromtab" title="Load the whole output of the active tab">⇤ tab output</button><button class="btn small" type="button" id="tw-fromclip">⇤ clipboard</button>
        <label class="btn small" title="Open any text file (any encoding / EOL, like Notepad++)">⇤ file<input type="file" id="tw-file" hidden></label></div>
        <div class="muted small" id="tw-enc" title="Detected encoding and line endings (as Notepad++'s status bar shows them)"></div>
        <textarea id="tw-in" class="mono" spellcheck="false" placeholder="Paste text, or load a selection / a tab's output">${esc(input)}</textarea></div>
      <div class="tw-ops">${TEXT_OPS.map(([g, ops]) => `<div class="tw-g"><div class="muted small">${g}</div>${ops.map(([n]) => `<button class="btn small" type="button" data-op="${esc(n)}">${esc(n)}</button>`).join("")}</div>`).join("")}
        <div class="tw-g"><div class="muted small">Find / replace (regex, $1 groups)</div><input id="tw-f" placeholder="find" spellcheck="false"><input id="tw-r" placeholder="replace with" spellcheck="false">
          <button class="btn small" type="button" id="tw-rep">Replace all</button><input id="tw-col" placeholder="column N (awk)" style="width:110px"><button class="btn small" type="button" id="tw-colb">Column</button></div></div>
      <div class="tw-col"><div class="row"><b>Output</b> <select id="tw-save" title="Encoding / EOL used by Save .txt"><option value="utf8-crlf">UTF-8 · Windows (CR LF)</option><option value="utf8bom-crlf">UTF-8-BOM · Windows (CR LF)</option><option value="utf8-lf">UTF-8 · Unix (LF)</option><option value="utf8bom-lf">UTF-8-BOM · Unix (LF)</option></select> <span class="muted small" id="tw-stat"></span><span class="grow"></span><button class="btn small" type="button" id="tw-use" title="Use output as the next input (chain operations)">⇐ use as input</button></div>
        <textarea id="tw-out" class="mono" spellcheck="false"></textarea></div></div>`,
    [["Copy output", "", () => { clipWrite($("#tw-out", m.el).value); toast("Copied", "ok", "", 1000); }],
     ["Save .txt", "", () => saveText($("#tw-out", m.el).value || $("#tw-in", m.el).value, $("#tw-save", m.el).value, S.twName)],
     ["Send to terminal", "", () => { const v = $("#tw-out", m.el).value; if (!S.active) return toast("No active tab", "warn"); if (confirm(`Type ${v.split("\n").length} line(s) into ${S.tabs.get(S.active).info.title}?`)) { sendText(v.split("\n").join("\r")); return true; } }],
     ["Ask AI", "primary", () => { askAgent(`Look at this text and tell me what stands out (problems, anomalies, next steps):\n\n\`\`\`\n${($("#tw-out", m.el).value || $("#tw-in", m.el).value).slice(0, 12000)}\n\`\`\``); return true; }, "ai"]], { wide: true, cls: "xwide" }));
  const inp = $("#tw-in", m.el), out = $("#tw-out", m.el), stat = $("#tw-stat", m.el);
  const show = (v, n) => { out.value = v; stat.textContent = `${n}: ${v.split("\n").length} line(s)`; stat.className = "muted small"; };
  const fail = e => { stat.textContent = "⚠ " + e.message; stat.className = "fail-t small"; };
  $$("[data-op]", m.el).forEach(b => b.onclick = async () => {
    const f = TEXT_OPS.flatMap(g => g[1]).find(o => o[0] === b.dataset.op)[1];
    try { show(String(await f(inp.value)), b.dataset.op); } catch (e) { fail(e); }
  });
  $("#tw-rep", m.el).onclick = () => { try { show(inp.value.replace(new RegExp($("#tw-f", m.el).value, "g"), $("#tw-r", m.el).value), "Replace"); } catch (e) { fail(e); } };
  $("#tw-colb", m.el).onclick = () => { const n = +$("#tw-col", m.el).value || 1; show(inp.value.split(/\r?\n/).map(l => l.trim().split(/\s+/)[n - 1] ?? "").join("\n"), `Column ${n}`); };
  $("#tw-use", m.el).onclick = () => { inp.value = out.value; out.value = ""; };
  $("#tw-fromsel", m.el).onclick = () => { const s = selOrBuffer(S.tabs.get(S.active)); s ? inp.value = s : toast("Nothing selected in the active tab", "warn"); };
  $("#tw-fromtab", m.el).onclick = () => { const t = S.tabs.get(S.active); t ? inp.value = bufferText(t) : toast("No active tab", "warn"); };
  $("#tw-file", m.el).onchange = async e => {
    const f = e.target.files[0]; if (!f) return;
    const r = decodeText(new Uint8Array(await f.arrayBuffer()));
    if (r.binary) { stat.textContent = `⚠ ${f.name} is a binary file, not text`; stat.className = "fail-t small"; return; }
    inp.value = r.text.replace(/\r\n?/g, "\n"); S.twName = f.name;
    $("#tw-enc", m.el).textContent = `${f.name} · ${r.encoding} · ${r.eol} · ${inp.value ? inp.value.replace(/\n$/, "").split("\n").length : 0} lines`;
    $("#tw-save", m.el).value = (r.bom ? "utf8bom" : "utf8") + "-" + (r.eol === "Unix (LF)" ? "lf" : "crlf");
  };
  $("#tw-fromclip", m.el).onclick = async () => { try { inp.value = await clipRead(); } catch (e) { toast("Clipboard blocked - paste with Ctrl+V", "warn"); } };
  return m;
}
// Notepad++-style detection: BOM, BOM-less UTF-16, strict UTF-8, else ANSI (Windows-1252)
function decodeText(b) {
  const eolOf = t => { const crlf = (t.match(/\r\n/g) || []).length, lf = (t.match(/(^|[^\r])\n/g) || []).length, cr = (t.match(/\r(?!\n)/g) || []).length;
    const kinds = [crlf && "Windows (CR LF)", lf && "Unix (LF)", cr && "Macintosh (CR)"].filter(Boolean); return kinds.length > 1 ? "Mixed EOL: " + kinds.join(" + ") : kinds[0] || "Windows (CR LF)"; };
  const done = (text, encoding, bom = false) => ({ text: text.replace(/\u0000/g, ""), encoding, bom, eol: eolOf(text) });
  if (b[0] === 0xEF && b[1] === 0xBB && b[2] === 0xBF) return done(new TextDecoder("utf-8").decode(b.subarray(3)), "UTF-8-BOM", true);
  if (b[0] === 0xFF && b[1] === 0xFE) return done(new TextDecoder("utf-16le").decode(b.subarray(2)), "UTF-16 LE BOM", true);
  if (b[0] === 0xFE && b[1] === 0xFF) return done(new TextDecoder("utf-16be").decode(b.subarray(2)), "UTF-16 BE BOM", true);
  const s = b.subarray(0, 4096), even = s.filter((_, i) => i % 2 === 0), odd = s.filter((_, i) => i % 2 === 1);
  const z = a => a.length ? a.filter(x => x === 0).length / a.length : 0;
  if (s.length > 3 && z(odd) > .3 && z(even) < .05) return done(new TextDecoder("utf-16le").decode(b), "UTF-16 LE");
  if (s.length > 3 && z(even) > .3 && z(odd) < .05) return done(new TextDecoder("utf-16be").decode(b), "UTF-16 BE");
  const ctrl = s.filter(x => x < 32 && ![9, 10, 12, 13].includes(x)).length;
  if (s.length && ctrl / s.length > .1) return { binary: true };
  try { return done(new TextDecoder("utf-8", { fatal: true }).decode(b), "UTF-8"); } catch (e) { return done(new TextDecoder("windows-1252").decode(b), "ANSI (Windows-1252)"); }
}
function saveText(text, mode = "utf8-crlf", name) {
  const [enc, eol] = mode.split("-"), body = text.replace(/\r\n?/g, "\n").replace(/\n/g, eol === "lf" ? "\n" : "\r\n");
  const bytes = new TextEncoder().encode(body), out = enc === "utf8bom" ? new Uint8Array([0xEF, 0xBB, 0xBF, ...bytes]) : bytes;
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([out], { type: "text/plain" }));
  a.download = name ? name.replace(/(\.[^.]+)?$/, "_edited$1") : `text_${Date.now()}.txt`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
async function runTextOp(name, text) { const f = TEXT_OPS.flatMap(g => g[1]).find(o => o[0] === name); return f ? String(await f[1](text)) : null; }

// ------------------------------------------------------------------ Regex tester
function regexDlg(pat = "", sample) {
  sample = sample ?? (selOrBuffer(S.tabs.get(S.active)) || "2026-12-16 05:43:10 ERROR pod web-7d9f8b6c5d-x2k4q restarted 3 times\n2026-12-16 05:43:12 INFO  connected to 10.20.30.40:8443\n2026-12-16 05:44:01 WARN  disk 91% on /var/lib");
  const m = family("text", "regex", modal("Tт Text tools · Regular expression (regex)", `<div class="row wrap"><input id="rx-p" class="mono grow" value="${esc(pat)}" placeholder="pattern e.g. (ERROR|WARN)\\s+(.*)" spellcheck="false" style="min-width:320px">
      <label><input type="checkbox" id="rx-i" checked> i</label><label><input type="checkbox" id="rx-m" checked> m</label><label><input type="checkbox" id="rx-s"> s</label></div>
    <div class="muted small" id="rx-stat"></div>
    <div class="row" style="align-items:stretch"><textarea id="rx-t" class="mono" rows="9" spellcheck="false" style="flex:1">${esc(sample)}</textarea><div id="rx-v" class="rx-view mono" style="flex:1"></div></div>
    <div id="rx-g" class="rx-groups"></div><div class="muted small">grep: <code id="rx-grep"></code></div>`,
    [["Find all in tabs", "primary", () => { $("#hb-q").value = $("#rx-p", m.el).value; findOpts.regex = true; renderHotbar(); $("#hb-q").value = $("#rx-p", m.el).value; findAll(); return true; }],
     ["Copy grep command", "", () => { clipWrite($("#rx-grep", m.el).textContent); toast("Copied", "ok", "", 1000); }]], { wide: true }));
  const run = () => {
    const p = $("#rx-p", m.el).value, txt = $("#rx-t", m.el).value;
    const fl = "g" + ($("#rx-i", m.el).checked ? "i" : "") + ($("#rx-m", m.el).checked ? "m" : "") + ($("#rx-s", m.el).checked ? "s" : "");
    $("#rx-grep", m.el).textContent = `grep -${$("#rx-i", m.el).checked ? "i" : ""}nE '${p.replace(/'/g, "'\\''")}' <file>`;
    if (!p) { $("#rx-v", m.el).textContent = txt; $("#rx-stat", m.el).textContent = ""; $("#rx-g", m.el).innerHTML = ""; return; }
    let rx; try { rx = new RegExp(p, fl); } catch (e) { $("#rx-stat", m.el).innerHTML = `<span class="fail-t">⚠ ${esc(e.message)}</span>`; return; }
    const ms = [...txt.matchAll(rx)].filter(x => x[0].length).slice(0, 500);
    $("#rx-v", m.el).innerHTML = hl(txt, ms.map(x => [x.index, x[0].length]));
    $("#rx-stat", m.el).innerHTML = ms.length ? `<span class="ok-t">${ms.length} match(es)</span>` : `<span class="fail-t">no match</span>`;
    $("#rx-g", m.el).innerHTML = ms.length ? `<table class="ftable"><tr><th>#</th><th>match</th>${ms[0].slice(1).map((_, i) => `<th>$${i + 1}</th>`).join("")}${ms[0].groups ? Object.keys(ms[0].groups).map(k => `<th>${esc(k)}</th>`).join("") : ""}</tr>` +
      ms.slice(0, 50).map((x, i) => `<tr><td>${i + 1}</td><td>${esc(x[0])}</td>${x.slice(1).map(g => `<td>${esc(g ?? "")}</td>`).join("")}${x.groups ? Object.values(x.groups).map(g => `<td>${esc(g ?? "")}</td>`).join("") : ""}</tr>`).join("") + "</table>" : "";
  };
  $$("input,textarea", m.el).forEach(x => x.addEventListener("input", run));
  run();
  return m;
}

// ------------------------------------------------------------------ output helpers + AI
function saveOutput(tid = S.active) {
  const t = S.tabs.get(tid); if (!t) return toast("No active tab", "warn");
  download(`${t.info.title.replace(/[^\w.-]+/g, "_")}_${new Date().toISOString().replace(/[:T]/g, "-").slice(0, 19)}.txt`, bufferText(t).replace(/\n/g, "\r\n"));
}
function copyOutput() { const t = S.tabs.get(S.active); if (!t) return toast("No active tab", "warn"); clipWrite(bufferText(t)); toast(`Copied ${logicalLines(t).length} lines`, "ok", "", 1200); }
function diagnoseTab() {
  const t = S.tabs.get(S.active); if (!t) return toast("No active tab", "warn");
  askAgent(`Diagnose tab "${t.info.title}": read its recent output, find errors / failing pods / services / disk or network problems, explain the root cause and give the exact fix commands (ask before running anything that changes state).`);
}

// ------------------------------------------------------------------ wiring
renderHotbar();
renderResults();
Object.assign(globalShortcutsExtra, {
  h: () => SearchUI.allTabs(),
  l: () => filterDlg(), k: () => compareDlg(), y: () => textWorkbench(),
});
