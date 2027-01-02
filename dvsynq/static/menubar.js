/* Everything DVSynq can do, in one list. The menus, the box at the top (omni.js) and Help are built from it, so none of them can fall behind.
   A new feature gets one line here. It gets no button: the box finds it.
   ACTIONS: id: [group, label, what it does, function, { k: key, ai: needs AI, tab: needs a terminal, on: () => is it on, w: more words to find it }] */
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
const setSetting = guard(async o => { const r = await post("/api/settings", o); S.settings = r.settings || r; applySettings(); });
const aiSettings = () => { settingsDlg(); setTimeout(() => $(".mtabs [data-mt=ai]")?.click(), 50); };

const ACTIONS = {
  // ---- sessions and configuration
  newSession: ["Sessions", "New session…", "Save the address, user and settings of a host", () => editSession({}), { w: "add host" }],
  quickConnect: ["Sessions", "Connect to a host…", "Type user@host in the box at the top. Nothing is saved", () => Omni.open(), { w: "quick connect ssh open" }],
  localShell: ["Sessions", "Local shell", "PowerShell, cmd or bash on this PC", () => openSession(parseQuick("", "local")), { w: "powershell cmd bash windows terminal" }],
  newFolder: ["Sessions", "New folder…", "A folder in the session tree", () => newFolder()],
  importCfg: ["Sessions", "⤓ Import sessions / restore configuration…", "From PuTTY, SuperPuTTY, MobaXterm, SecureCRT, OpenSSH or a DVSynq file", () => importDlg()],
  exportCfg: ["Sessions", "⤒ Export configuration (backup)…", "Everything in one file. Passwords only with a passphrase", () => exportDlg()],
  vault: ["Sessions", "Credential vault…", "One user name with password or key for many sessions", () => identitiesDlg(), { w: "identity password key" }],
  layouts: ["Sessions", "Session layouts…", "Save a set of open tabs and open it again", () => layoutsDlg(), { w: "workspace save load" }],
  logs: ["Sessions", "Session logs…", "Recordings of terminal sessions", () => logsDlg()],
  settings: ["Sessions", "Settings…", "Themes, terminal, highlighting and more", () => settingsDlg(), { w: "options preferences" }],
  // ---- the current terminal
  tabSettings: ["This terminal", "Change Settings…", "All settings of the current session, as in PuTTY", t => tabSettings(t), { tab: 1 }],
  tabTunnels: ["This terminal", "Tunnels / port forwarding…", "Local, remote and SOCKS forwards of this session", t => tabSettings(t, "tunnels"), { tab: 1 }],
  checkTunnels: ["This terminal", "Check tunnels", "Test the proxy and every forward of this session", t => checkTunnels(t), { tab: 1 }],
  duplicate: ["This terminal", "Duplicate session", "Open the same host in another tab", t => tabAction(t.id, "duplicate"), { tab: 1 }],
  reconnect: ["This terminal", "Reconnect", "Connect again in the same tab", t => tabAction(t.id, "reconnect"), { tab: 1 }],
  renameTab: ["This terminal", "Rename tab…", "Another name for this tab", t => renameTab(t), { tab: 1 }],
  tabColour: ["This terminal", "Tab colour…", "Another colour for this tab", t => colourPicker(t), { tab: 1, w: "color" }],
  saveAsSession: ["This terminal", "Save as session…", "Keep a quick connection", t => saveAsSession(t), { tab: 1 }],
  tabFiles: ["This terminal", "Open file transfer for this session", "Copy files with SFTP or SCP", t => { S.sftp.tab = t.id; S.sftp.path = "."; showPanel("sftp"); }, { tab: 1, w: "sftp scp upload download" }],
  macro: ["This terminal", () => curTab()?.info.recording ? "■ Stop macro recording" : "● Record macro", "Record what you type and replay it later", t => recordMacro(t), { tab: 1, k: "Ctrl+Shift+F9" }],
  logStart: ["This terminal", "Start logging", "Write this session to a file", async t => { const r = await tabAction(t.id, "log_start"); r && toast("Logging to " + r.file, "ok"); }, { tab: 1 }],
  logStop: ["This terminal", "Stop logging", "End the log file", t => tabAction(t.id, "log_stop"), { tab: 1 }],
  closeTab: ["This terminal", "Close tab", "End this session", t => closeTab(t.id), { tab: 1, k: "Ctrl+W" }],
  copy: ["This terminal", "Copy", "Copy the selection", t => clipWrite(t.term.getSelection()), { tab: 1 }],
  paste: ["This terminal", "Paste", "Asks first when the text has several lines", t => pasteInto(t), { tab: 1 }],
  selectAll: ["This terminal", "Select all", "The whole output of this tab", t => t.term.selectAll(), { tab: 1 }],
  clear: ["This terminal", "Clear scrollback", "Remove earlier output from this tab", t => t.term.clear(), { tab: 1 }],
  ctrlC: ["This terminal", "Send Ctrl+C", "Interrupt the running program", t => wsSend({ t: "in", tab: t.id, connection: t.info.connection_id, d: "\x03" }), { tab: 1, w: "stop interrupt" }],
  shellKeys: ["This terminal", "Pass Ctrl and Alt keys to shell", "For nano, emacs, tmux and other programs that need Ctrl and Alt keys", () => toggleShellKeys(), { on: () => shellKeys() }],
  // ---- find
  find: ["Find", "Find in this tab…", "With case, whole words and regular expressions", t => findBox(t), { tab: 1, k: "Ctrl+F", w: "search" }],
  findAll: ["Find", "Find in all tabs…", "Search every open terminal at once", () => SearchUI.allTabs(), { k: "Ctrl+Shift+H", w: "search" }],
  replace: ["Find", "Replace in copy…", "Search and replace in an editable copy, the terminal stays as it is", t => SearchUI.open(true, t), { tab: 1 }],
  findNext: ["Find", "Find next", "Next match", () => SearchUI.step(false), { k: "F3" }],
  findPrev: ["Find", "Find previous", "Previous match", () => SearchUI.step(true), { k: "Shift+F3" }],
  goLine: ["Find", "Go to line…", "Jump to a line of the output", () => SearchUI.goToLine(), { k: "Ctrl+G" }],
  bookmark: ["Find", "Toggle bookmark", "Mark a line and come back to it", () => toggleBookmark(), { k: "Ctrl+F2" }],
  bookmarks: ["Find", "List bookmarks", "All marked lines", () => listBookmarks()],
  markAll: ["Find", "Mark all matches", "Colour every match of the search in all tabs", () => markAll()],
  clearMarks: ["Find", "Clear marks", "Remove the colours again", () => clearMarks()],
  // ---- output
  outputView: ["Output", "Last output as table or tree…", "Sort, filter and copy output. JSON as a tree", () => outputView(), { w: "json kubectl" }],
  exportOut: ["Output", "Export output of terminals…", "One or all tabs, in one or separate files, or to the clipboard", () => exportTerminals(), { w: "save log" }],
  saveOut: ["Output", "Save tab output to file", "The output of this tab as a text file", () => saveOutput(), { k: "Ctrl+S" }],
  copyOut: ["Output", "Copy all output", "Everything in the scrollback of this tab", () => copyOutput()],
  print: ["Output", "Print…", "The selection, or the output of this tab", () => printCurrent()],
  shotTab: ["Output", "Screenshot of this terminal", "Also with earlier output", () => shoot("tab"), { k: "Ctrl+Shift+J", w: "picture image" }],
  shotAll: ["Output", "Screenshots of all tabs", "One picture per terminal", () => shoot("all")],
  shotWindow: ["Output", "Screenshot of the DVSynq window", "The whole window as a picture", () => shoot("window")],
  pageView: ["Output", "Page view", "Long output as a page with a reading font", t => pageView(t), { tab: 1, w: "read document" }],
  // ---- commands, text, network
  commands: ["Tools", "Commands…", "160 DevOps commands filled in from your screen, a builder, your own commands and scripts", () => deck(), { k: "Ctrl+Shift+Q", w: "command deck library kubectl helm" }],
  builder: ["Tools", "Command builder…", "Choose a task and options, and get the finished command", () => commandBuilder()],
  myCommands: ["Tools", "My commands…", "Your saved commands and macros", () => myCommands(), { w: "snippets macros" }],
  scripts: ["Tools", "Scripts…", "Python scripts that drive terminals", () => scriptsDlg(), { w: "python automation" }],
  textTools: ["Tools", "Text tools…", "Sort, clean, format, encode and extract text. Filter, compare, regular expressions, tokens", () => textWorkbench(), { k: "Ctrl+Shift+Y", w: "text workbench base64 json yaml epoch" }],
  openText: ["Tools", "Open text file…", "Open any text file in the text tools", () => $("#tw-file", textWorkbench("").el).click(), { k: "Ctrl+O" }],
  filter: ["Tools", "Filter lines (grep output)…", "Only the lines that match, with ready-made filters", () => filterDlg(), { k: "Ctrl+Shift+L" }],
  compare: ["Tools", "Compare tabs (diff)…", "Differences between two terminals", () => compareDlg(), { k: "Ctrl+Shift+K" }],
  regex: ["Tools", "Regex tester…", "Try a regular expression and get the grep command", () => regexDlg()],
  jwt: ["Tools", "JWT decoder…", "Claims and expiry of a token, offline", () => jwtDlg(), { w: "token" }],
  network: ["Tools", "Network tools…", "Ping, port check, port scan, DNS, certificate", () => networkDlg(), { w: "ping dns port tls" }],
  newTunnel: ["Tools", "New tunnel…", "A port forward that does not belong to a session", () => editTunnel({}), { w: "forward socks" }],
  multiTab: ["Tools", "Multi-tab…", "One command for several hosts: send it, collect the results side by side, or mirror your typing", () => setMultiTab(!S.multiTab), { on: () => S.multiTab, k: "Ctrl+Shift+B", w: "broadcast several hosts multi-tab command mode" }],
  mirror: ["Tools", "Mirror my typing to several terminals", "Every key goes to all checked tabs (MultiExec)", () => mirrorKeys(), { on: () => S.multiexec, k: "Ctrl+Shift+M", w: "multiexec broadcast keystrokes toggle" }],
  newMop: ["Tools", "New MOP…", "Write a procedure with steps, checks and rollback", () => newMop(), { w: "runbook procedure" }],
  checkMop: ["Tools", "Check a MOP…", "Find missing sections, blanks, unsafe commands and passwords in a procedure", () => mopCheck(), { w: "validate runbook procedure" }],
  checkYaml: ["Tools", "Check YAML or a certificate…", "Before a commit: broken YAML, double keys, changes that Kubernetes refuses. Certificate of an address: expiry, name, chain", () => yamlCheck(), { w: "yml manifest helm flux values gitops lint indentation immutable" }],
  checkCert: ["Tools", "Check a certificate…", "Expiry, names and chain of an address, from this PC or from a host", () => certCheck(), { w: "tls ssl x509 https expiry expired openssl" }],
  cheatsheet: ["Tools", "New cheat sheet…", "A short list of commands to print or keep", () => newCheatsheet()],
  // ---- AI
  brain: ["Brain (AI)", "Brain…", "Ask about what is on your screen. Every command waits for your approval", () => togglePanel("agent"), { ai: 1, on: () => panelVisible("agent"), k: "Ctrl+Shift+A", w: "ai assistant agent chat dvsynq" }],
  diagnose: ["Brain (AI)", "Diagnose…", "Find the cause of a problem: selection, terminal, host, cluster, tunnels or a trace ID", () => diagnoseDlg(), { w: "root cause analysis insight troubleshoot why ai tab problem" }],
  explain: ["Brain (AI)", "Explain selected output", "Select text first", () => explainSelection(), { ai: 1, k: "Ctrl+Shift+E" }],
  evidence: ["Brain (AI)", "Safe diagnosis · Evidence only…", "Checks output on this PC. You see every masked line before anything is sent", () => safeDiagnosis(), { w: "incident root cause" }],
  askResults: ["Brain (AI)", "Ask Brain about the search results", "The latest results of Find in all tabs", () => askAboutResults(), { ai: 1, w: "analyse latest search results ai" }],
  exportChats: ["Brain (AI)", "Export chats…", "Chats, commands and summaries as files", () => exportChats(), { ai: 1 }],
  aiSettings: ["Brain (AI)", "AI settings…", "Choose the AI, enter a key or sign in, and test it", () => aiSettings(), { ai: 1, w: "provider key model sign in" }],
  aiOn: ["Brain (AI)", "AI features", "Turn all AI off or on", () => setAi(!aiOn()), { on: () => aiOn(), w: "turn off turn on" }],
  // ---- view
  pSessions: ["View", "Sessions", "The tree of your saved sessions", () => togglePanel("sessions"), { on: () => panelVisible("sessions") }],
  pTunnels: ["View", "Tunnels", "Start, stop and repair port forwards", () => togglePanel("tunnels"), { on: () => panelVisible("tunnels") }],
  pSnippets: ["View", "Snippets", "Saved commands, macros and scripts", () => togglePanel("snippets"), { on: () => panelVisible("snippets"), w: "flow" }],
  pFiles: ["View", "File transfer", "Copy, edit and rename files on the server", () => togglePanel("sftp"), { on: () => panelVisible("sftp"), w: "sftp scp" }],
  pKube: ["View", "Kubernetes", "Pods, logs, events and health of a cluster", () => togglePanel("kube"), { on: () => panelVisible("kube"), w: "kube" }],
  pHealth: ["View", "Health", "Load, memory and disk of your hosts", () => togglePanel("pulse"), { on: () => panelVisible("pulse"), w: "pulse monitoring" }],
  pMemory: ["View", "Memory", "Search your documents and earlier commands", () => togglePanel("kb"), { on: () => panelVisible("kb"), w: "knowledge base rag history articles" }],
  pDocs: ["View", "Documents", "Procedures, cheat sheets and reports you made", () => togglePanel("docs"), { on: () => panelVisible("docs"), w: "mop files" }],
  vTabs: ["View", "Tabs", "One terminal at a time", () => setView("tabs"), { on: () => S.view === "tabs", r: 1 }],
  vGrid: ["View", "Grid", "All terminals next to each other", () => setView("grid"), { on: () => S.view === "grid", r: 1, k: "Ctrl+Shift+G" }],
  vSplitV: ["View", "Split vertical", "Two terminals side by side", () => setView("split-v"), { on: () => S.view === "split-v", r: 1 }],
  vSplitH: ["View", "Split horizontal", "Two terminals above each other", () => setView("split-h"), { on: () => S.view === "split-h", r: 1 }],
  cmdbar: ["View", "Command bar", "A line at the bottom that sends a command to the terminal", () => toggleBar("cmdbar"), { on: () => L.cmdbar }],
  formatBar: ["View", "Format bar", "Font, size and style above the terminal", () => toggleBar("typebar"), { on: () => L.typebar, w: "bold italic font" }],
  toolbar: ["View", "Toolbar", "All buttons, for those who prefer them", () => toggleQuickbar(), { on: () => !L.minimal, k: "Ctrl+F1", w: "quick quick-access access all buttons minimal look superputty style full" }],
  buttonBar: ["View", "Button bar", "Your starred snippets as buttons", () => toggleBar("buttonbar"), { on: () => L.buttonbar }],
  hotbar: ["View", "Search and text buttons", "Search, bookmarks and text tools above the terminal", () => { const all = L.hotbar && L.findOnly; L.findOnly = false; if (all) { renderLayout(); saveLayout(); } else toggleBar("hotbar"); }, { on: () => L.hotbar && !L.findOnly, w: "hot-button toolbar" }],
  focus: ["View", "Focus terminals", "Hide everything except the terminals", () => toggleFocus(), { on: () => L.focus, k: "Ctrl+Shift+Z", w: "only terminals hide all panels" }],
  fullScreen: ["View", "Full screen", "The window without title bar and taskbar", () => fullScreen()],
  resetView: ["View", "⟲ Reset view to default", "Put all panels back in their place", () => resetLayout(), { k: "Ctrl+Shift+0" }],
  theme: ["View", "◐ Theme…", "Light and dark themes for window and terminal", () => themeDlg(), { w: "colours dark light" }],
  devopsMode: ["View", "DevOps mode", "Kubernetes context, commands, errors, tunnels and times on the tabs and above the terminal. Off: Normal mode, a plain terminal. The same as the switch at the top", () => toggleMode(), { on: () => !cleanOn(), w: "normal simple minimal clean look details geek facts plain superputty" }],
  safeMode: ["View", "Safety questions", "Ask before red commands on production or on several terminals, and before several lines are pasted. Off: a normal terminal. The same as the switch at the top", () => setSafe(!safeOn()), { on: () => safeOn(), w: "safe normal guard production paste confirm ask disable" }],
  lineTimes: ["View", "Times beside terminal lines", "When each line was finished, also for lines that are there already. Click the times to choose: milliseconds, date, seconds since the line before, UTC", () => LineTimes.toggle(), { on: () => LineTimes.on(), w: "timestamps clock when date hour milliseconds gap slow utc" }],
  infoLine: ["View", "Info line", "Facts above the terminal: user, folder, Kubernetes, last command, errors, tunnels. Right-click it to choose", () => setInfoLine(!infoOn()), { on: () => infoOn(), w: "header status geek hud exit code" }],
  futuristic: ["View", "Futuristic look", "Frame and glow around the terminal, in the themes that have it", () => setFuture(!S.settings.futuristic), { on: () => !!S.settings.futuristic }],
  treeHosts: ["View", "Always show host/IP in the session tree", "Otherwise only when you point at a session", () => setSetting({ tree_hosts: !S.settings.tree_hosts }), { on: () => !!S.settings.tree_hosts }],
  startMinimal: ["View", "Always start in the minimal view", "Ignore the last arrangement at the next start", () => setSetting({ start_minimal: S.settings.start_minimal === false }), { on: () => S.settings.start_minimal !== false }],
  // ---- tabs
  findTab: ["Tabs", "Find a tab…", "Type part of a name or host", () => findTerminal(), { k: "Ctrl+Shift+Space", w: "switch terminal go to" }],
  reopenTab: ["Tabs", "Reopen closed tab", "Open the tab you closed last", () => reopenTab()],
  nextTab: ["Tabs", "Next tab", "The tab to the right", () => cycleTab(1), { k: "Ctrl+Tab" }],
  prevTab: ["Tabs", "Previous tab", "The tab to the left", () => cycleTab(-1), { k: "Ctrl+Shift+Tab" }],
  nextPart: ["Tabs", "Next part of the window", "Move between menu, panels and terminal with the keyboard", () => nextPart(false), { k: "F6" }],
  closeAll: ["Tabs", "Close all tabs", "Asks first", () => { if (S.order.length && confirm(`Close all ${S.order.length} tabs?`)) [...S.order].forEach(id => closeTab(id)); }],
  // ---- help
  help: ["Help", "Help", "Everything about DVSynq, with a search", () => helpCenter(), { k: "F1", w: "tips tricks troubleshooting user guide devops commands colours marks" }],
  shortcuts: ["Help", "Keyboard shortcuts", "Every key in one list", () => helpCenter("keys"), { k: "Ctrl+/" }],
  showKeys: ["Help", "Show the key of every button", "A yellow key on every button and field", () => setTimeout(() => KeyTips.show(), 0), { k: "Alt" }],
  newer: ["Help", "Is there a newer version?", "Asks GitHub once, now. DVSynq never looks by itself", () => checkNewer(), { w: "check update upgrade latest release" }],
  boxForget: ["Help", "Forget what the box has learned", "The box at the top lists what you use often first. This empties its list", () => Omni.forget(), { w: "reset recent used last history search" }],
  updates: ["Help", "Releases and updates on GitHub", "Download a newer version", () => post("/api/open_url", { url: "https://github.com/dheer629/DVSynq/releases/latest" }).catch(e => toast(e.message, "err"))],
  dataDir: ["Help", "Open data and log folder", "Settings, sessions, logs and documents on this PC", () => tool("datadir")],
  about: ["Help", "About DVSynq AI", "Version and licences", () => brandAbout()],
};
const actionLabel = id => { const l = ACTIONS[id][1]; return typeof l === "function" ? l() : l; };
const actionOn = id => !(ACTIONS[id][4]?.ai && !aiOn());
function runAction(id) {
  const [, , , fn, o = {}] = ACTIONS[id];
  if (o.ai && !aiOn()) return aiOffHint();
  const t = curTab();
  if (o.tab && !t) return toast("Open a session first", "warn");
  return fn(t);
}
// The menus: the everyday part. All the rest is one word away in the box
const MENU_ITEMS = {
  file: "newSession quickConnect - importCfg exportCfg - vault layouts logs - exportOut print - settings",
  edit: "copy paste selectAll - find findAll goLine bookmark - clear shellKeys",
  view: "pSessions pTunnels pSnippets pFiles pKube pHealth pMemory pDocs - vTabs vGrid vSplitV vSplitH - infoLine cmdbar formatBar toolbar - focus fullScreen resetView - devopsMode theme",
  session: "tabSettings tabTunnels checkTunnels - duplicate reconnect saveAsSession tabFiles - macro logStart logStop - reopenTab closeTab closeAll",
  tools: "commands multiTab outputView textTools shotTab network - newMop checkMop checkYaml cheatsheet - brain diagnose aiSettings aiOn",
  help: "help shortcuts showKeys - newer dataDir - about",
};
// No button on the menu bar, but Alt+A and Alt+W open them, as in 1.1
const KEY_MENUS = {
  ai: "brain explain diagnose evidence - askResults exportChats - aiSettings aiOn",
  window: "vTabs vGrid vSplitV vSplitH - findTab reopenTab nextPart nextTab prevTab closeAll",
};
const menuOf = ids => ids.split(" ").map(id => {
  if (id === "-") return "-";
  const o = ACTIONS[id][4] || {}, mark = o.on ? (o.r ? (o.on() ? "◉ " : "○ ") : ck(o.on())) : "", lab = actionLabel(id);
  return [mark + lab + (o.k ? "   " + o.k : ""), () => runAction(id), o.ai ? "ai" : ""];
});
const MENUS = Object.fromEntries(Object.entries(MENU_ITEMS).map(([name, ids]) => [name, () => menuOf(ids)]));
const openTabs = () => S.order.slice(0, 20).map((id, n) => [(id === S.active ? "● " : "   ") + (n < 9 ? `${n + 1}  ` : "") + S.tabs.get(id).info.title + (n < 9 ? `   Alt+${n + 1}` : ""), () => activate(id)]);
for (const b of $$("#menubar [data-menu]")) {
  b.onclick = e => { e.stopPropagation(); if (openMenuName === b.dataset.menu) { $("#ctxmenu").classList.add("hidden"); return; } openMenu(b.dataset.menu); };
  b.onmouseenter = () => { if (openMenuName && openMenuName !== b.dataset.menu) openMenu(b.dataset.menu); };
}

// ---- Windows-style keyboard access: Alt+F/E/V/S/T/A/W/H, arrows move, Enter runs, Esc closes
const MENU_KEYS = { f: "file", e: "edit", v: "view", s: "session", t: "tools", h: "help", a: "ai", w: "window" };
let openMenuName = null;
function openMenu(name) {
  const b = $(`#menubar [data-menu=${KEY_MENUS[name] ? (name === "ai" ? "tools" : "view") : name}]`);
  if (!b || !b.offsetParent || (name === "ai" && !aiOn())) return false;
  menuAt(b, KEY_MENUS[name] ? [...menuOf(KEY_MENUS[name]), ...(name === "window" && S.order.length ? ["-", ...openTabs()] : [])] : MENUS[name]()); openMenuName = name;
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
  const names = $$("#menubar [data-menu]").map(b => b.dataset.menu), k = names.indexOf(openMenuName === "ai" ? "tools" : openMenuName === "window" ? "view" : openMenuName);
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
