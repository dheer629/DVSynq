/* The keys that every Windows program has: lists and trees (arrows, Enter, F2, Del, F5, Alt+Enter, typing a name), dialogs (Enter, Tab, Ctrl+Tab),
   F6 between the parts of the window, F10 and Shift+F10 for menus, F11 full screen, Ctrl+P, and reopening a closed tab. Loaded after keys.js. */
"use strict";

// At the shell prompt these keys are free. A full-screen program (vim, htop, mc) and "Pass Ctrl and Alt keys to shell" keep them.
function programNeedsKeys(e) {
  const t = e.target.closest?.(".xterm") && S.tabs.get(S.active);
  return !!t && (shellKeys() || t.term.buffer.active.type === "alternate");
}
const isText = el => !!el?.matches?.("textarea,select,[contenteditable=true],input:not([type=checkbox]):not([type=radio]):not([type=button]):not([type=color]):not([type=range]):not([type=file])");
const shown = el => !!el && el.offsetParent !== null && !el.disabled;
const openTerminal = () => S.tabs.get(S.active)?.term;

// ---- session tree
const Tree = (() => {
  const box = $("#sess-tree"); box.tabIndex = 0; box.setAttribute("role", "tree"); box.setAttribute("aria-label", "Sessions");
  let cur = "", typed = "", typedAt = 0;
  const rows = () => $$(".folder>.row,.item", box).filter(r => r.offsetParent);
  const keyOf = r => r.matches(".item") ? (r.dataset.top ? "p:" : "s:") + r.dataset.sid : "f:" + r.parentElement.dataset.folder;
  const find = () => rows().find(r => keyOf(r) === cur);
  function mark(r, scroll = true) {
    cur = r ? keyOf(r) : "";
    $$(".kcur", box).forEach(x => x.classList.toggle("kcur", x === r));
    if (r) { r.classList.add("kcur"); if (scroll) r.scrollIntoView({ block: "nearest" }); }
  }
  new MutationObserver(() => { const r = find(); if (r && !r.classList.contains("kcur")) r.classList.add("kcur"); }).observe(box, { childList: true });      // after a redraw
  for (const ev of ["mousedown", "contextmenu"]) box.addEventListener(ev, e => { const r = e.target.closest(".folder>.row,.item"); if (r) mark(r, false); });
  box.addEventListener("focus", () => { if (!find()) mark($(".item.current", box) || rows()[0]); });
  const session = r => findSession(r.dataset.sid), folder = r => r.parentElement.dataset.folder;
  const rename = guard(async r => {
    if (r.matches(".item")) {
      const s = session(r), n = prompt("Session name", s.name);
      if (n && n.trim() && n.trim() !== s.name) await post("/api/sessions", { ...s, name: n.trim() });
    } else {
      const f = folder(r), at = f.lastIndexOf("/"), n = prompt("Folder name", f.slice(at + 1));
      if (n && n.trim() && n.trim() !== f.slice(at + 1)) { const to = f.slice(0, at + 1) + n.trim(); await post("/api/folders", { action: "rename", path: f, new_path: to }); for (const x of [...S.expanded]) if (x === f || x.startsWith(f + "/")) { S.expanded.delete(x); S.expanded.add(to + x.slice(f.length)); } cur = "f:" + to; renderSessions(); }      // open folders stay open under the new name
    }
  });
  const remove = guard(async r => {
    if (r.matches(".item")) { const s = session(r); if (await holdAsk(`Delete session "${s.name}"?`)) await api(`/api/sessions/${s.id}`, { method: "DELETE" }); }
    else { const f = folder(r); if (await holdAsk(`Delete the folder "${f}"?\nIts sessions are kept.`)) await post("/api/folders", { action: "delete", path: f }); }
  });
  function toggle(r, open) { const f = folder(r); if (S.expanded.has(f) !== open) { open ? S.expanded.add(f) : S.expanded.delete(f); renderSessions(); mark(find()); } }
  function openMenuAt(r) {
    const b = r.getBoundingClientRect(), e = { clientX: b.left + 30, clientY: b.bottom, shiftKey: true, stopPropagation() { }, preventDefault() { } };
    r.matches(".item") ? sessionMenu(e, session(r)) : folderMenu(e, folder(r));
  }
  box.addEventListener("keydown", e => {
    if (e.target !== box || e.ctrlKey || e.metaKey) return;
    const all = rows(), r = find(), i = all.indexOf(r), isFolder = r && !r.matches(".item");
    const take = () => { e.preventDefault(); e.stopPropagation(); };
    if (e.altKey) { if (e.key === "Enter" && r && !isFolder) { take(); editSession(session(r)); } return; }
    const page = Math.max(1, Math.floor(box.clientHeight / 26) - 1);
    const go = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: all.length - 1, PageDown: i + page, PageUp: i - page }[e.key];
    if (go !== undefined) { take(); if (all.length) mark(all[Math.max(0, Math.min(all.length - 1, go))]); return; }
    if (!r) return;
    if (e.key === "ArrowRight") { take(); if (isFolder) { S.expanded.has(folder(r)) ? all[i + 1] && r.parentElement.contains(all[i + 1]) && mark(all[i + 1]) : toggle(r, true); } }
    else if (e.key === "ArrowLeft") { take(); if (isFolder && S.expanded.has(folder(r))) toggle(r, false); else { const p = (isFolder ? r.parentElement : r).parentElement.closest(".folder"); if (p) mark($(":scope > .row", p)); } }
    else if (e.key === "Enter") { take(); isFolder ? toggle(r, !S.expanded.has(folder(r))) : openSession(r.dataset.sid); }
    else if (e.key === "F2") { take(); rename(r); }
    else if (e.key === "Delete") { take(); remove(r); }
    else if (e.key.length === 1 && (e.key !== " " || (typed && Date.now() - typedAt < 900))) {                                   // type a name to go to it
      take(); typed = Date.now() - typedAt < 900 ? typed + e.key.toLowerCase() : e.key.toLowerCase(); typedAt = Date.now();
      const from = typed.length > 1 ? i : i + 1, name = x => ($(".nm,b", x)?.textContent || "").toLowerCase();
      const hit = [...all.slice(from), ...all.slice(0, from)].find(x => name(x).startsWith(typed)); if (hit) mark(hit);
    }
  });
  $("#sess-filter").addEventListener("keydown", e => {
    if (e.key === "ArrowDown") { e.preventDefault(); box.focus(); mark($(".item", box) && rows().find(x => x.matches(".item")) || rows()[0]); }
    if (e.key === "Escape" && e.target.value) { e.preventDefault(); e.stopPropagation(); e.target.value = ""; renderSessions(); }
  });
  return { box, find, rename, openMenuAt };
})();

// ---- file lists: the keys of Windows Explorer
let xfClip = null;                                     // {side, paths, tab}: files copied with Ctrl+C
for (const side of ["local", "remote"]) {
  const pane = $("#xf-" + side), list = $(side === "local" ? "#lc-list" : "#sftp-list"), join = side === "local" ? ljoin : sjoin;
  const press = (tr, what) => $(side === "local" ? `[data-la=${what}]` : `[data-fa=${what}]`, tr)?.click();
  const remove = guard(async trs => {
    if (trs.length === 1) return press(trs[0], "del");
    if (!await holdAsk(`Delete these ${trs.length} files and folders ${side === "local" ? "from this PC" : "from the server"}?\n\n${trs.slice(0, 10).map(t => t.dataset.n).join("\n")}${trs.length > 10 ? "\n…" : ""}`)) return;
    const failed = [];
    for (const t of trs) {
      const r = side === "local" ? await api("/api/local/op", { body: { action: "delete", path: join(t.dataset.n) }, throws: false })
        : await api(`/api/sftp/${S.sftp.tab}/op${via("?")}`, { body: { action: t.dataset.d === "1" ? "rmdir" : "delete", path: join(t.dataset.n) }, throws: false });
      if (r.error) failed.push(r.error);
    }
    if (failed.length) toast(failed.join("\n"), "error");
    side === "local" ? renderLocal() : renderSftp();
  });
  list.addEventListener("click", () => pane.focus({ preventScroll: true }));
  pane.addEventListener("keydown", e => {
    if (e.target.matches("input,select,textarea,button")) return;
    const trs = $$("tr", list), sel = S.xsel[side], chosen = trs.filter(t => sel.has(t.dataset.n)), k = e.key.toLowerCase();
    const at = trs.findIndex(t => t.dataset.n === pane.dataset.at) >= 0 && chosen.length ? trs.findIndex(t => t.dataset.n === pane.dataset.at) : trs.indexOf(chosen.at(-1));
    const take = () => { e.preventDefault(); e.stopPropagation(); };
    const up = () => (side === "local" ? $("#lc-up") : $("#sftp-up")).click();
    if (e.altKey) { if (e.key === "ArrowUp") { take(); up(); } return; }
    if (e.ctrlKey && !e.shiftKey && k === "c") { take(); if (chosen.length) { xfClip = { side, paths: chosen.map(t => join(t.dataset.n)), tab: S.sftp.tab }; toast(`${chosen.length} copied. Press Ctrl+V on the other side.`, "ok", "", 2500); } return; }
    if (e.ctrlKey && !e.shiftKey && k === "v") {
      take();
      if (!xfClip) return toast("Copy files with Ctrl+C first", "warn");
      if (xfClip.side === side) return toast(`Press Ctrl+V on the ${side === "local" ? "Remote" : "Local"} side`, "warn");
      if (xfClip.side === "remote" && xfClip.tab !== S.sftp.tab) return toast("The files were copied from another terminal. Copy them again.", "warn");
      return void xfTransfer(side === "local" ? "download" : "upload", xfClip.paths);
    }
    if (e.ctrlKey && e.shiftKey && k === "n") { take(); return (side === "local" ? $("#lc-mkdir") : $("#sftp-mkdir")).click(); }
    if (e.ctrlKey && k !== "home" && k !== "end") return;
    const go = { ArrowDown: at + 1, ArrowUp: at < 0 ? 0 : at - 1, Home: 0, End: trs.length - 1, PageDown: at + 12, PageUp: at - 12 }[e.key];
    if (go !== undefined) {
      take(); if (!trs.length) return;
      const t = trs[Math.max(0, Math.min(trs.length - 1, go))];
      pane.dataset.at = t.dataset.n; xfSelect(side, t.dataset.n, { shiftKey: e.shiftKey }); t.scrollIntoView({ block: "nearest" });
    }
    else if (e.key === "F5") { take(); side === "local" ? renderLocal() : renderSftp(); }
    else if (e.key === "Enter" && chosen.length) { take(); chosen.length === 1 ? chosen[0].dispatchEvent(new MouseEvent("dblclick", { bubbles: true })) : (side === "local" ? $("#xf-upload") : $("#xf-download")).click(); }
    else if (e.key === "F2" && chosen.length) { take(); press(chosen.at(-1), "ren"); }
    else if (e.key === "Delete" && chosen.length) { take(); remove(chosen); }
    else if (e.key.length === 1 && e.key !== " " && !e.ctrlKey) {
      take(); const hit = [...trs.slice(at + 1), ...trs.slice(0, at + 1)].find(t => t.dataset.n.toLowerCase().startsWith(k));
      if (hit) { pane.dataset.at = hit.dataset.n; xfSelect(side, hit.dataset.n, {}); hit.scrollIntoView({ block: "nearest" }); }
    }
  });
}

// ---- dialogs: Enter = main button, Tab stays inside, Ctrl+Tab = next page, Esc also when nothing has the focus
document.addEventListener("keydown", e => {
  const ov = $$("#modal-root .overlay").at(-1); if (!ov || e.defaultPrevented || e.isComposing || e.altKey) return;
  const el = e.target;
  if (e.key === "Escape" && !ov.contains(el)) { e.preventDefault(); $("[data-close]", ov)?.click(); return; }
  if (e.key !== "Enter" || e.ctrlKey || e.shiftKey || (ov.contains(el) && !el.matches("input"))) return;
  if (el.matches("input") && (el.type === "search" || /\b(find|filter|search|replace)\b/i.test(el.placeholder + " " + (el.getAttribute("aria-label") || "")))) return;
  const add = el.matches("#f-tsp,#f-tdst") && $("#f-tadd", ov), main = add || $(".mf .btn.primary", ov);
  if (shown(main)) { e.preventDefault(); main.click(); }
});
window.addEventListener("keydown", e => {
  const ov = $$("#modal-root .overlay").at(-1); if (!ov || e.altKey || e.metaKey || KeyTips.active()) return;
  const take = () => { e.preventDefault(); e.stopImmediatePropagation(); };
  if (e.ctrlKey && ["Tab", "PageDown", "PageUp"].includes(e.key)) {
    take();
    const pages = $$(".mtabs [data-mt]", ov).length ? $$(".mtabs [data-mt]", ov) : $$(".ptree [data-mt]", ov); if (!pages.length) return;
    const now = $(".mtab.active", ov)?.dataset.mt, i = pages.findIndex(p => p.dataset.mt === now), back = e.key === "PageUp" || (e.key === "Tab" && e.shiftKey);
    return pages[(i + (back ? -1 : 1) + pages.length) % pages.length].click();
  }
  if (e.key !== "Tab" || e.ctrlKey) return;
  const f = $$("a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex]:not([tabindex='-1'])", ov).filter(shown); if (!f.length) return;
  const a = document.activeElement;
  if (!ov.contains(a)) { take(); f[e.shiftKey ? f.length - 1 : 0].focus(); }
  else if (!e.shiftKey && a === f.at(-1)) { take(); f[0].focus(); }
  else if (e.shiftKey && a === f[0]) { take(); f.at(-1).focus(); }
}, true);

// ---- print
function printText(title, text) {
  const before = document.activeElement, f = document.createElement("iframe"); f.style.cssText = "position:fixed;width:0;height:0;border:0;visibility:hidden"; f.setAttribute("aria-hidden", "true"); document.body.append(f);
  const d = f.contentDocument, st = d.createElement("style"), h = d.createElement("h1"), p = d.createElement("pre");
  st.textContent = "@page{margin:14mm}body{color:#000;background:#fff}h1{font:600 13px 'Segoe UI',Arial,sans-serif;margin:0 0 8px;border-bottom:1px solid #888;padding-bottom:4px}pre{font:10.5px/1.35 Consolas,'Cascadia Mono',monospace;white-space:pre-wrap;overflow-wrap:anywhere;margin:0}";
  d.title = title; h.textContent = `${title} · ${new Date().toLocaleString()}`; p.textContent = text; d.head.append(st); d.body.append(h, p);
  const gone = () => setTimeout(() => f.remove(), 500);
  f.contentWindow.addEventListener("afterprint", gone); setTimeout(() => f.remove(), 600000);
  f.contentWindow.focus(); f.contentWindow.print();
  window.focus(); before?.focus?.({ preventScroll: true });                            // the next key belongs to the terminal again
}
function printCurrent() {
  const ov = $$("#modal-root .overlay").at(-1);
  if (ov) { const x = $("article", ov) || (document.activeElement?.matches("textarea") && ov.contains(document.activeElement) ? document.activeElement : $("textarea", ov)); const s = x && (x.value ?? x.textContent); return s ? printText($(".mh", ov)?.firstChild?.textContent || "DVSynq", s) : toast("There is nothing to print here", "warn"); }
  const t = S.tabs.get(S.active); if (!t) return toast("Open a session first", "warn");
  printText(t.info.title, t.term.getSelection() || bufferText(t));
}

// ---- the parts of the window: F6 and Shift+F6
function nextPart(back) {
  const inDock = d => { const p = $("#dock-" + d); return p.offsetWidth && p.offsetHeight ? $$("#sess-tree,#agent-input,.xf-pane,input:not([type=hidden]):not([type=checkbox]),textarea,select,button:not(.dtab):not(.dmenu)", p).find(x => shown(x)) && (["#sess-tree", "#agent-input", "#xf-remote"].map(s => $(s, p)).find(shown) || $$("input:not([type=hidden]):not([type=checkbox]),textarea,select,button:not(.dtab):not(.dmenu)", p).find(shown)) : null; };
  const parts = [["#dock-left", inDock("left")], ["#terms", openTerminal() ? { focus: () => openTerminal().focus() } : null], ["#dock-bottom", inDock("bottom")], ["#cmdbar", shown($("#cmd-input")) ? $("#cmd-input") : null], ["#dock-right", inDock("right")], ["#toolbar", $("#qc-target")]].filter(p => p[1]);
  const i = parts.findIndex(([s]) => $(s).contains(document.activeElement));
  parts[(i < 0 ? 0 : i + (back ? -1 : 1) + parts.length) % parts.length][1].focus();
}
const fullScreen = guard(async () => {
  const r = await api("/api/window/fullscreen", { method: "POST", throws: false });
  if (r.ok) return;
  document.fullscreenElement ? await document.exitFullscreen() : await document.documentElement.requestFullscreen();        // DVSynq in a browser
});
const reopenTab = guard(async () => { const r = await api("/api/tabs/reopen", { body: {}, throws: false }); if (r.error) toast(r.error, "warn"); });
const refreshList = guard(async () => {
  const p = document.activeElement?.closest(".panel")?.id;
  if (p === "rp-docs") await renderDocs();
  S.state = { ...S.state, ...await api("/api/state") }; renderSessions();
});

let menuKey = 0;                                       // the menu key makes Windows send a "contextmenu" of its own: it must not paste
window.addEventListener("contextmenu", e => { if (Date.now() - menuKey < 700) { e.preventDefault(); e.stopImmediatePropagation(); menuKey = 0; } }, true);
window.addEventListener("keydown", e => {
  if (e.metaKey || e.isComposing) return;
  const run = f => { e.preventDefault(); e.stopImmediatePropagation(); f(); }, k = e.key, ctrl = e.ctrlKey, shift = e.shiftKey, dlg = $("#modal-root .overlay"), term = e.target.closest?.(".xterm"), low = k.toLowerCase();
  if (e.altKey) { if (k === "Enter" && !ctrl && !shift && !dlg && !term && !isText(e.target) && e.target !== Tree.box && S.tabs.has(S.active)) run(() => tabSettings(S.tabs.get(S.active))); return; }
  if (ctrl && !shift && low === "p") { if (programNeedsKeys(e)) return; return run(printCurrent); }
  if (k === "F11" && !ctrl && !shift) { if (programNeedsKeys(e)) return; return run(fullScreen); }
  if (k === "F10" && !ctrl && !shift) { if (programNeedsKeys(e)) return; return run(() => { const m = $("#ctxmenu"); if (!m.classList.contains("hidden")) m.classList.add("hidden"); else KeyTips.active() ? KeyTips.hide() : KeyTips.show(); }); }
  if ((k === "F5" && !term) || (ctrl && low === "r" && !term)) {                    // never reload the page under the open terminals
    if (k === "F5" && !ctrl && e.target.closest?.("#xf-local,#xf-remote") && !isText(e.target)) return;                                       // the list refreshes itself
    if (ctrl && shift) return;                                                          // Ctrl+Shift+R = reconnect
    return run(() => { if (!dlg) refreshList(); });
  }
  if (dlg) return;
  if (k === "ContextMenu" || (k === "F10" && shift && !ctrl)) {
    if (programNeedsKeys(e) || (isText(e.target) && !term)) return;
    const first = () => $("#ctxmenu > div")?.classList.add("hl");
    menuKey = Date.now();
    if (term) return run(() => { const t = S.tabs.get(S.active), r = t.wrap.getBoundingClientRect(); termMenu({ clientX: r.left + 40, clientY: r.top + 60, shiftKey: true, stopPropagation() { }, preventDefault() { } }, t); first(); });
    if (e.target === Tree.box && Tree.find()) return run(() => { Tree.openMenuAt(Tree.find()); first(); });
    const dock = e.target.closest?.(".dgroup"), pid = dock && $(".dtab.active", dock)?.dataset.pid;
    if (pid) return run(() => { const r = dock.getBoundingClientRect(); panelMenu({ clientX: r.left + 20, clientY: r.top + 30, stopPropagation() { } }, pid); first(); });
    menuKey = 0; return;
  }
  if (k === "F6") { if (programNeedsKeys(e)) return; return run(() => ctrl ? cycleTab(shift ? -1 : 1) : nextPart(shift)); }
  if (ctrl && shift && low === "t") return run(reopenTab);
  if (ctrl && shift && low === "s") return run(() => exportTerminals());
  if (term && ctrl && shift && ["Home", "End", "ArrowUp", "ArrowDown"].includes(k)) {
    const t = openTerminal(); return run(() => k === "Home" ? t.scrollToTop() : k === "End" ? t.scrollToBottom() : t.scrollLines(k === "ArrowUp" ? -1 : 1));
  }
  if (k === "Escape" && !ctrl && !shift && e.target.matches?.("#qc-target,#cmd-input,#sess-filter,#sess-tree") && !e.target.value && openTerminal() && $("#ctxmenu").classList.contains("hidden") && !KeyTips.active()) run(() => openTerminal().focus());
}, true);
