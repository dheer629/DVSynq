/* DVSynq menu bar (File / View / Tools / AI / Help) - the minimal, SuperPuTTY-style way into every feature.
   Shown in the minimal look; View -> "Full toolbar" brings back all the buttons. Loaded last. */
"use strict";

function menuAt(btn, items) {
  const r = btn.getBoundingClientRect();
  menu({ clientX: r.left, clientY: r.bottom + 2, stopPropagation() { } }, items);
  const m = $("#ctxmenu");
  m.style.left = Math.min(r.left, innerWidth - m.offsetWidth - 8) + "px";
  m.style.top = (r.bottom + 2) + "px";
}
const ck = b => (b ? "☑ " : "☐ ");
const curTab = () => S.active && S.tabs.get(S.active);
function cycleTab(d) { if (!S.order.length) return; const i = S.order.indexOf(S.active); activate(S.order[(i + d + S.order.length) % S.order.length]); }
const MENUS = {
  file: () => [
    ["New session…   Ctrl+N", () => editSession({})],
    ["Quick connect   Ctrl+T", () => $("#qc-target").focus()],
    "-",
    ["⤓ Import sessions / restore configuration…   Ctrl+Shift+I", () => importDlg()],
    ["⤒ Export configuration (backup)…   Ctrl+Shift+X", () => exportDlg()],
    "-",
    ["Credential vault…", () => identitiesDlg()],
    ["Session layouts…", () => layoutsDlg()],
    ["Session logs…", () => logsDlg()],
    ["Open text file…   Ctrl+O", () => $("#tw-file",textWorkbench("").el).click()],
    ["Save tab output to file   Ctrl+S", () => saveOutput()],
    ["Export output of terminals…", () => exportTerminals()],
    ["Print…   Ctrl+P", () => printCurrent()],
    ["Open data folder", () => tool("datadir")],
    "-",
    ["Settings…   Ctrl+,", () => settingsDlg()],
  ],
  edit: () => {
    const t = curTab();
    const need = f => () => t ? f(t) : toast("Open a session first", "warn");
    return [
      ["Copy   Ctrl+Shift+C", need(t => clipWrite(t.term.getSelection()))],
      ["Paste   Ctrl+Shift+V", need(t => pasteInto(t))],
      ["Select all   Ctrl+A", need(t => t.term.selectAll())],
      "-",
      ["Find in this tab…   Ctrl+F", need(t => findBox(t))],
      ["Replace in copy…   Ctrl+H", need(t => SearchUI.open(true,t))],
      ["Find next   F3", () => SearchUI.step(false)],
      ["Find previous   Shift+F3", () => SearchUI.step(true)],
      ["Go to line…   Ctrl+G", SearchUI.goToLine],
      [ck(shellKeys()) + "Pass Ctrl and Alt keys to shell", toggleShellKeys],
      ["Find in all tabs…   Ctrl+Shift+H", () => { if (!L.hotbar) toggleBar("hotbar"); globalShortcutsExtra.h(); }],
      ["Toggle bookmark   Ctrl+F2", () => toggleBookmark()], ["List bookmarks", () => listBookmarks()],
      "-",
      ["Copy all output", () => copyOutput()],
      ["Clear scrollback", need(t => t.term.clear())],
      ["Send Ctrl+C", need(t => wsSend({ t: "in", tab: t.id, connection: t.info.connection_id, d: "\x03" }))],
    ];
  },
  session: () => {
    const t = curTab(), i = t && t.info;
    const need = f => () => t ? f(t) : toast("Open a session first", "warn");
    return [
      ["New session…   Ctrl+N", () => editSession({})],
      ["Change Settings…   Ctrl+Shift+O", need(t => tabSettings(t))],
      ["Tunnels / port forwarding…", need(t => tabSettings(t, "tunnels"))],
      ["Check tunnels   Ctrl+Shift+U", need(t => checkTunnels(t))],
      "-",
      ["Duplicate session   Ctrl+Shift+D", need(t => tabAction(t.id, "duplicate"))],
      ["Reconnect", need(t => tabAction(t.id, "reconnect"))],
      ["Rename tab…", need(t => renameTab(t))],
      ["Tab colour…", need(t => colourPicker(t))],
      ["Save as session…", need(saveAsSession)],
      "-",
      ["Open file transfer for this session", need(t => { S.sftp.tab = t.id; S.sftp.path = "."; showPanel("sftp"); })],
      [i && i.recording ? "■ Stop macro recording" : "● Record macro", need(t => t.info.recording ? tabAction(t.id, "record_stop", { name: prompt("Macro name", "macro-" + Date.now() % 100000) || "" }) : tabAction(t.id, "record_start"))],
      ["Start logging", need(async t => { const r = await tabAction(t.id, "log_start"); r && toast("Logging to " + r.file, "ok"); })],
      ["Stop logging", need(t => tabAction(t.id, "log_stop"))],
      "-",
      ["Close tab   Ctrl+W", need(t => closeTab(t.id))],
    ];
  },
  window: () => [
    ...[["tabs", "Tabs"], ["grid", "Grid   Ctrl+Shift+G"], ["split-v", "Split vertical"], ["split-h", "Split horizontal"]].map(([v, l]) => [(S.view === v ? "◉ " : "○ ") + l, () => setView(v)]),
    "-",
    ["Find a tab…   Ctrl+Shift+Space", findTerminal],
    ["Reopen closed tab   Ctrl+Shift+T", () => reopenTab()],
    ["Next part of the window   F6", () => nextPart(false)],
    ["Next tab   Ctrl+Tab", () => cycleTab(1)], ["Previous tab   Ctrl+Shift+Tab", () => cycleTab(-1)],
    ["Close all tabs", () => { if (S.order.length && confirm(`Close all ${S.order.length} tabs?`)) [...S.order].forEach(id => closeTab(id)); }],
    ...(S.order.length ? ["-"] : []),
    ...S.order.slice(0, 20).map((id, n) => [(id === S.active ? "● " : "   ") + (n < 9 ? `${n + 1}  ` : "") + S.tabs.get(id).info.title + (n < 9 ? `   Alt+${n + 1}` : ""), () => activate(id)]),
  ],
  view: () => [
    [(L.minimal ? "◉ " : "○ ") + "Minimal look (SuperPuTTY style)   Ctrl+F1", () => setUiMode("minimal")],
    [(!L.minimal ? "◉ " : "○ ") + "Quick-access toolbar (all buttons)   Ctrl+F1", () => setUiMode("full")],
    [ck(!!S.settings.tree_hosts) + "Always show host/IP in the session tree", guard(async () => { const r = await post("/api/settings", { tree_hosts: !S.settings.tree_hosts }); S.settings = r.settings || r; applySettings(); })],
    [ck(S.settings.show_cmdbar !== false) + "Command bar (bottom)", guard(async () => { const on = S.settings.show_cmdbar === false; const r = await post("/api/settings", { show_cmdbar: on }); S.settings = r.settings || r; applyCmdbar(); })],
    [ck(S.settings.start_minimal !== false) + "Always start in the minimal view", guard(async () => { const r = await post("/api/settings", { start_minimal: S.settings.start_minimal === false }); S.settings = r.settings || r; })],
    "-",
    [ck(panelVisible("sessions")) + "Sessions", () => togglePanel("sessions")],
    [ck(panelVisible("tunnels")) + "Tunnels", () => togglePanel("tunnels")],
    [ck(panelVisible("snippets")) + "Snippets / Flow", () => togglePanel("snippets")],
    [ck(panelVisible("sftp")) + "Transfer (SFTP/SCP)   Ctrl+Shift+8", () => togglePanel("sftp")],
    [ck(panelVisible("kube")) + "Kube", () => togglePanel("kube")],
    [ck(panelVisible("pulse")) + "Pulse (monitoring)", () => togglePanel("pulse")],
    [ck(panelVisible("kb")) + "Memory (knowledge base, history)", () => togglePanel("kb")],
    [ck(panelVisible("docs")) + "Documents / MOPs", () => togglePanel("docs")],
    "-",
    [ck(L.hotbar) + "Hot-button toolbar", () => toggleBar("hotbar")],
    [ck(L.buttonbar) + "Button bar (snippet buttons)", () => toggleBar("buttonbar")],
    [ck(L.cmdbar) + "Command bar", () => toggleBar("cmdbar")],
    "-",
    ...[["tabs", "Tabs"], ["grid", "Grid   Ctrl+Shift+G"], ["split-v", "Split vertical"], ["split-h", "Split horizontal"]].map(([v, l]) => [(S.view === v ? "◉ " : "○ ") + l, () => setView(v)]),
    [ck(L.focus) + "Focus terminals   Ctrl+Shift+Z", () => toggleFocus()],
    ["Full screen   F11", () => fullScreen()],
    ["⟲ Reset view to default   Ctrl+Shift+0", () => resetLayout()],
    "-",
    ["◐ Theme…", () => themeMenu({ clientX: 120, clientY: 60, stopPropagation() { } })],
    [ck(aiOn()) + "AI features", () => setAi(!aiOn())],
    [ck(S.settings.futuristic !== false) + "Futuristic look", () => setFuture(S.settings.futuristic === false)],
  ],
  tools: () => [
    ["Command deck…   Ctrl+Shift+Q", () => deck()],
    ["Command builder…", () => helpCenter("build")],
    ["Last output as table or tree…   Ctrl+Shift+9", () => outputView()],
    "-",
    ["Find in all tabs…   Ctrl+Shift+H", () => { if (!L.hotbar) toggleBar("hotbar"); globalShortcutsExtra.h(); }],
    ["Filter lines (grep output)…   Ctrl+Shift+L", () => filterDlg()],
    ["Compare tabs (diff)…   Ctrl+Shift+K", () => compareDlg()],
    ["Screenshot of this terminal   Ctrl+Shift+J", () => shoot("tab")],
    ["Screenshots of all tabs", () => shoot("all")],
    ["Screenshot of the DVSynq window", () => shoot("window")],
    ["Text workbench…   Ctrl+Shift+Y", () => textWorkbench()],
    ["Regex tester…", () => regexDlg()],
    "-",
    [ck(S.multiTab) + "Multi-tab command mode   Ctrl+Shift+B", () => setMultiTab(!S.multiTab)],
    [ck(S.multiexec) + "MultiExec (mirror keystrokes)   Ctrl+Shift+M", () => setMultiExec(!S.multiexec)],
    "-",
    ["New tunnel…", () => editTunnel({})],
    ["Network tools…", () => networkDlg()],
    ["JWT decoder…", () => jwtDlg()],
    ["Scripts…", () => scriptsDlg()],
    ["New MOP…", () => newMop()],
    ["Check a MOP…", () => mopCheck()],
    ["New cheat sheet…", () => newCheatsheet()],
    ...(aiOn() ? [] : [["Safe diagnosis · Evidence only…", () => safeDiagnosis()]]),       // its local part needs no AI
    "-",
    ["Command palette…   Ctrl+Shift+P", () => palette()],
  ],
  ai: () => [
    [ck(panelVisible("agent")) + "DVSynq Brain (AI assistant)   Ctrl+Shift+A", () => togglePanel("agent")],
    ["Explain selected output   Ctrl+Shift+E", () => explainSelection()],
    ["Diagnose the active tab", () => diagnoseTab()],
    ["Safe diagnosis · Evidence only…", () => safeDiagnosis()],
    ["Insight - root cause analysis…", () => insightDlg()],
    "-",
    ["AI settings (provider, key, sign in)…", () => { settingsDlg(); setTimeout(() => $(".mtabs [data-mt=ai]")?.click(), 50); }],
    ["Turn off AI features", () => setAi(false)],
  ],
  help: () => [
    ["Help   F1", () => helpCenter()],
    ["Keyboard shortcuts   Ctrl+/", () => helpCenter("keys")],
    ["DevOps commands", () => helpCenter("cmds")],
    ["Command builder", () => helpCenter("build")],
    ["Tips and tricks", () => helpCenter("tricks")],
    ["User guide", () => helpCenter("guide")],
    ["Troubleshooting", () => helpCenter("fix")],
    "-",
    ["Show the key of every button   Alt", () => setTimeout(() => KeyTips.show(), 0)],
    ["Command palette   Ctrl+Shift+P", () => palette()],
    "-",
    ["Releases and updates on GitHub", () => post("/api/open_url", { url: "https://github.com/dheer629/DVSynq/releases/latest" }).catch(e => toast(e.message, "err"))],
    ["Open data and log folder", () => tool("datadir")],
    "-",
    ["About DVSynq AI", () => brandAbout()],
  ],
};
for (const b of $$("#menubar [data-menu]")) {
  b.onclick = e => { e.stopPropagation(); if (openMenuName === b.dataset.menu) { $("#ctxmenu").classList.add("hidden"); return; } openMenu(b.dataset.menu); };
  b.onmouseenter = () => { if (openMenuName && openMenuName !== b.dataset.menu) openMenu(b.dataset.menu); };
}

// ---- Windows-style keyboard access: Alt+F/E/V/S/T/A/W/H, arrows move, Enter runs, Esc closes
const MENU_KEYS = { f: "file", e: "edit", v: "view", s: "session", t: "tools", a: "ai", w: "window", h: "help" };
let openMenuName = null;
function openMenu(name) {
  const b = $(`#menubar [data-menu=${name}]`);
  if (!b || !b.offsetParent) return false;
  openMenuName = name; menuAt(b, MENUS[name]());
  $$("#menubar button").forEach(x => x.classList.toggle("open", x === b));
  const first = $("#ctxmenu > div"); first && first.classList.add("hl");
  return true;
}
document.addEventListener("keydown", e => {
  const m = $("#ctxmenu"), open = !m.classList.contains("hidden"), key = e.key.toLowerCase();
  const toShell = shellKeys() && e.target.closest?.(".xterm");
  if (!toShell && e.altKey && !e.ctrlKey && !e.shiftKey && MENU_KEYS[key] && !$("#modal-root .overlay") && openMenu(MENU_KEYS[key])) { e.preventDefault(); e.stopPropagation(); return; }
  if (!open) return;
  const items = $$("#ctxmenu > div"), i = items.findIndex(x => x.classList.contains("hl")), n = items.length;
  const names = $$("#menubar [data-menu]").map(b => b.dataset.menu), k = names.indexOf(openMenuName);
  const mark = x => { items.forEach(y => y.classList.toggle("hl", y === x)); x?.scrollIntoView({ block: "nearest" }); };
  const take = () => { e.preventDefault(); e.stopImmediatePropagation(); };
  if (e.key === "ArrowDown") { take(); mark(items[(i + 1) % n]); }
  else if (e.key === "ArrowUp") { take(); mark(items[i < 1 ? n - 1 : i - 1]); }
  else if (e.key === "Home" || e.key === "End") { take(); mark(items.at(e.key === "Home" ? 0 : -1)); }
  else if ((e.key === "ArrowRight" || e.key === "ArrowLeft") && openMenuName) { take(); openMenu(names[(k + (e.key === "ArrowRight" ? 1 : -1) + names.length) % names.length]); }
  else if (e.key === "Enter") { take(); items[i]?.click(); }
  else if (e.key === "Escape") { take(); m.classList.add("hidden"); openMenuName = null; }
  else if (e.key.length === 1 && !e.ctrlKey && !e.altKey && !e.metaKey) { take(); items.find(x => x.dataset.key === key)?.click(); }      // the underlined letter; other letters never reach the shell
}, true);
new MutationObserver(() => { if ($("#ctxmenu").classList.contains("hidden")) { openMenuName = null; $$("#menubar button").forEach(x => x.classList.remove("open")); } })
  .observe($("#ctxmenu"), { attributes: true, attributeFilter: ["class"] });
// captured before the terminal takes it; full-screen programs (mc, htop, vim) and "Pass Ctrl and Alt keys to shell" keep their F1
document.addEventListener("keydown", e => {
  if (e.key !== "F1" || e.ctrlKey || e.altKey || e.shiftKey) return;
  const t = e.target.closest?.(".xterm") && curTab();
  if (t && (shellKeys() || t.term.buffer.active.type === "alternate")) return;
  e.preventDefault(); e.stopImmediatePropagation(); tool("help");
}, true);

// quick-access toolbar: one click (or Ctrl+F1, or double-click the empty menu-bar area) expands / minimises it - like a ribbon
function toggleQuickbar() { setUiMode(L.minimal ? "full" : "minimal"); }
$("#btn-quickbar").onclick = toggleQuickbar;
document.addEventListener("keydown", e => { if (e.key === "F1" && e.ctrlKey && !e.altKey && !e.shiftKey) { e.preventDefault(); e.stopImmediatePropagation(); toggleQuickbar(); } }, true);
$("#toolbar").addEventListener("dblclick", e => { if (e.target === e.currentTarget || e.target.id === "menubar") toggleQuickbar(); });

// Touchpad / wheel safety net for side panels: some touchpad drivers in the Windows WebView deliver wheel events
// that do not move nested scroll areas. If the browser did not scroll the nearest scrollable box, scroll it ourselves.
function scrollableParent(el) {
  for (let e = el; e && e !== document.body; e = e.parentElement) {
    if (e.closest(".xterm")) return null;                       // terminals handle their own wheel
    const cs = getComputedStyle(e);
    if (/(auto|scroll)/.test(cs.overflowY) && e.scrollHeight > e.clientHeight + 1) return e;
  }
  return null;
}
document.addEventListener("wheel", ev => {
  if (ev.ctrlKey || !ev.deltaY) return;                          // pinch-zoom / horizontal: leave alone
  const box = scrollableParent(ev.target);
  if (!box) return;
  if ((ev.deltaY < 0 && box.scrollTop <= 0) || (ev.deltaY > 0 && box.scrollTop + box.clientHeight >= box.scrollHeight - 1)) return;
  const dy = ev.deltaMode === 1 ? ev.deltaY * 16 : ev.deltaMode === 2 ? ev.deltaY * box.clientHeight : ev.deltaY;
  box._wheelPending = (box._wheelPending || 0) + dy;
  if (box._wheelTimer) return;                                     // one check per burst of wheel events
  let moved = false;
  const onScroll = () => { moved = true; };
  box.addEventListener("scroll", onScroll, { once: true, passive: true });
  box._wheelTimer = setTimeout(() => {
    box.removeEventListener("scroll", onScroll);
    if (!moved) box.scrollTop += box._wheelPending;                // the browser did not scroll it: do it ourselves
    box._wheelPending = 0; box._wheelTimer = 0;
  }, 160);
}, { passive: true, capture: true });
