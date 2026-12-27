/* The Help window: everything about DVSynq in one place, one search box for all tabs. Loaded after menubar.js, keys.js and aiswitch.js.
   Shortcuts come from shortcutGroups() in shortcuts.js, commands from the command deck, features from the menus, the guide and
   troubleshooting from the built-in knowledge base. So the window cannot fall behind the program. */
"use strict";

// what every menu entry does. tests/e2e/help_sweep.py fails when a menu entry has no line here
const HELP_WHAT = {
  "New session": "Save the address, user and settings of a host", "Quick connect": "Type user@host and press Enter, nothing is saved", "Import sessions / restore configuration": "From PuTTY, SuperPuTTY, MobaXterm, SecureCRT, OpenSSH or a DVSynq file",
  "Export configuration (backup)": "Everything in one file. Passwords only with a passphrase", "Credential vault": "One user name with password or key for many sessions", "Session layouts": "Save a set of open tabs and open it again", "Session logs": "Recordings of terminal sessions",
  "Open text file": "Open any text file in the text workbench", "Save tab output to file": "The output of this tab as a text file", "Export output of terminals": "One or all tabs, in one or separate files, or to the clipboard", "Print": "The selection, or the output of this tab",
  "Open data folder": "Settings, sessions, logs and documents on this PC", "Settings": "Themes, terminal, highlighting, AI", "Copy": "Copy the selection", "Paste": "Asks first when the text has several lines", "Select all": "The whole output of this tab", "Find in this tab": "With case, whole words and regular expressions",
  "Replace in copy": "Search and replace in an editable copy, the terminal stays as it is", "Find next": "Next match", "Find previous": "Previous match", "Go to line": "Jump to a line of the output", "Pass Ctrl and Alt keys to shell": "For nano, emacs, tmux and other programs that need Ctrl and Alt keys",
  "Find in all tabs": "Search every open terminal at once", "Toggle bookmark": "Mark a line and come back to it", "List bookmarks": "All marked lines", "Copy all output": "Everything in the scrollback of this tab", "Clear scrollback": "Remove earlier output from this tab", "Send Ctrl+C": "Interrupt the running program",
  "Change Settings": "All settings of the current session, as in PuTTY", "Tunnels / port forwarding": "Local, remote and SOCKS forwards of this session", "Check tunnels": "Test the proxy and every forward of this session", "Duplicate session": "Open the same host in another tab", "Reconnect": "Connect again in the same tab",
  "Rename tab": "Another name for this tab", "Tab colour": "Another colour for this tab", "Save as session": "Keep a quick connection", "Open file transfer for this session": "Copy files with SFTP or SCP", "Record macro": "Record what you type and replay it later", "Stop macro recording": "End the recording and name it", "Start logging": "Write this session to a file", "Stop logging": "End the log file", "Close tab": "End this session",
  "Tabs": "One terminal at a time", "Grid": "All terminals next to each other", "Split vertical": "Two terminals side by side", "Split horizontal": "Two terminals above each other", "Find a tab": "Type part of a name or host", "Reopen closed tab": "Open the tab you closed last", "Next part of the window": "Move between menu, panels and terminal with the keyboard", "Next tab": "The tab to the right", "Previous tab": "The tab to the left", "Close all tabs": "Asks first",
  "Minimal look (SuperPuTTY style)": "Only menus, sessions and terminals", "Quick-access toolbar (all buttons)": "A button for every tool", "Always show host/IP in the session tree": "Otherwise only when you point at a session", "Command bar (bottom)": "Send a command to one, some or all tabs", "Command bar": "Send a command to one, some or all tabs", "Always start in the minimal view": "Ignore the last arrangement at the start",
  "Sessions": "The tree of your saved sessions", "Tunnels": "Start, stop and repair port forwards", "Snippets / Flow": "Saved commands, macros and scripts", "Transfer (SFTP/SCP)": "Copy, edit and rename files on the server", "Kube": "Pods, logs, events and health of a cluster", "Pulse (monitoring)": "Load, memory and disk of your hosts", "Memory (knowledge base, history)": "Search your documents and earlier commands", "Documents / MOPs": "Procedures, cheat sheets and reports",
  "Hot-button toolbar": "Search, bookmarks and text tools above the terminal", "Button bar (snippet buttons)": "Your starred snippets as buttons", "Focus terminals": "Hide everything except the terminals", "Full screen": "The window without title bar and taskbar", "Reset view to default": "Put all panels back in their place", "Theme": "12 themes, light and dark", "AI features": "Turn all AI off or on", "Futuristic look": "Live header, glowing frame and cursor",
  "Command deck": "160 DevOps commands, filled in from the screen", "Last output as table or tree": "Sort, filter and copy output. JSON as a tree", "Filter lines (grep output)": "Only the lines that match, with ready-made filters", "Compare tabs (diff)": "Differences between two terminals", "Screenshot of this terminal": "Also with earlier output", "Screenshots of all tabs": "One picture per terminal", "Screenshot of the DVSynq window": "The window with its panels",
  "Text workbench": "Sort, clean, format, encode and extract text", "Regex tester": "Try a regular expression and get the grep command", "Multi-tab command mode": "Run one command on several hosts and compare the results", "MultiExec (mirror keystrokes)": "Type in several terminals at the same time", "New tunnel": "A port forward that does not belong to a session", "Network tools": "Ping, port check, port scan, DNS, who uses a port", "JWT decoder": "Claims and expiry of a token", "Scripts": "Python scripts that control your sessions",
  "New MOP": "Write a procedure with steps, checks and rollback", "Check a MOP": "Find missing sections, blanks, unsafe commands and passwords in a procedure", "New cheat sheet": "A short list of commands to print or keep", "Safe diagnosis · Evidence only": "Masks the output and shows you every line before anything is sent", "Command palette": "Find any action, session or theme by name",
  "DVSynq Brain (AI assistant)": "Ask about what is on your screen", "Explain selected output": "Select text first", "Diagnose the active tab": "Find the cause of an error on the screen", "Insight - root cause analysis": "Ready-made investigations", "AI settings (provider, key, sign in)": "Choose the AI and test it", "Turn off AI features": "Hides all AI and sends nothing",
  "Help": "This window", "Show the key of every button": "A yellow key on every button and field", "Keyboard shortcuts": "Every key in one list", "Command builder": "Choose a task and options, and get the finished command", "DevOps commands": "The library of the command deck, to read and copy", "Tips and tricks": "Faster ways to do everyday things", "User guide": "The whole guide, offline", "Troubleshooting": "Symptoms and what to do",
  "Releases and updates on GitHub": "Download a newer version", "Open data and log folder": "Settings, sessions, logs and documents on this PC", "About DVSynq AI": "Version and licences",
};
const inShell = t => `<code>${esc(t)}</code>`;
// one line of help: [what, text (html), button, action, "ai"]
const HELP_START = {
  "First steps": [
    ["Connect to a host", "Type <code>user@host</code> in the box at the top and press Enter. <code>local://</code> opens a shell on this PC.", "Quick connect", () => { $("#qc-target").focus(); $("#qc-target").select(); }],
    ["Save a host", "Give it a name and a folder. A double-click on it connects.", "New session", () => editSession({})],
    ["Bring your sessions", "From PuTTY, SuperPuTTY, MobaXterm, SecureCRT or OpenSSH, with keys, tunnels and folders.", "Import", () => importDlg()],
    ["Get the right command", "The command deck has more than 160 DevOps commands. It fills in the pods, addresses and files it finds on your screen.", "Command deck", () => deck()],
    ["Build a command", "Choose a task, tick options and watch the command appear, with its colour and an explanation.", "Command builder", () => helpCenter("build")],
    ["Find any action", "Type a few letters of what you want to do.", "Command palette", () => palette()],
    ["Work without the mouse", "Tap <kbd>Alt</kbd>: every button and field shows a key. Type it to press the button.", "Show keys", () => setTimeout(() => KeyTips.show(), 0)],
    ["Ask about your screen", "Brain reads the terminal and proposes commands. Nothing runs before you approve it.", "Open Brain", () => showPanel("agent"), "ai"],
    ["Make a backup", "One file with all sessions and settings, for another PC too.", "Export", () => exportDlg()],
  ],
  "The window": [
    ["Menu bar", "Every feature. <kbd>Alt</kbd> and the underlined letter opens a menu."],
    ["AI ON / AI OFF", "Next to the logo. Turns all AI on or off, for every tab."],
    ["Left panels", "Sessions, tunnels, snippets and tools."],
    ["Tabs", "One per terminal. Right-click for the menu."],
    ["Header of a terminal", "State, session, Kubernetes context, time of the last command, output and time online."],
    ["Command bar", "At the bottom. Sends a command to the current, the checked or all tabs."],
    ["Right panels", "Transfer, Kube, Pulse, Memory, Documents and Brain. Open them from <b>View</b>."],
  ],
  "Rules DVSynq follows": [
    ["No hidden commands", "Every command runs in a terminal you can see. There is no background command channel."],
    ["You press Enter", "The command deck and Ctrl + click only type at your prompt."],
    ["Your data stays here", "Sessions, history and documents are on this PC. Passwords and keys are encrypted for your Windows account.", "Open data folder", () => tool("datadir")],
  ],
};
const HELP_TRICKS = {
  "Terminal": [
    ["Copy and paste as in PuTTY", "Select text to copy it, right-click to paste. <kbd>Shift</kbd> + right-click opens the menu."],
    ["Reconnect fast", "Press Enter in a tab whose connection has ended."],
    ["Zoom", "<kbd>Ctrl</kbd> + mouse wheel changes the text size of all tabs. <kbd>Ctrl+0</kbd> resets it."],
    ["Open what you closed", "<kbd>Ctrl+Shift+T</kbd> brings back the tab you closed last."],
    ["Go to one of many tabs", "<kbd>Ctrl+Shift+Space</kbd>, then part of a name or host.", "Try it", () => findTerminal()],
    ["Use tmux, nano or emacs", "Turn on <b>Edit → Pass Ctrl and Alt keys to shell</b>. Full-screen programs keep their F1 and Alt keys in any case."],
    ["Read long output", "<b>Page view</b> above the terminal shows it as a page with a reading font."],
    ["Only terminals", "<kbd>Ctrl+Shift+Z</kbd> hides everything else. The same keys bring it back.", "Try it", () => toggleFocus()],
    ["Lost a panel?", "<kbd>Ctrl+Shift+0</kbd> puts all panels back in their place.", "Reset view", () => resetLayout()],
  ],
  "Kubernetes and DevOps": [
    ["Click on a pod", "<kbd>Ctrl</kbd> + click a pod, deployment, service, node, address, unit or file in the output. The menu has the right commands, with the namespace of that line."],
    ["Sort kubectl output", "<kbd>Ctrl+Shift+9</kbd> opens the last output as a table. Click a heading: ages and restarts sort by value.", "Try it", () => outputView()],
    ["Leave rows out", "In the table filter, <code>error -test</code> shows rows with error and without test."],
    ["Get a jq path", "Print JSON, press <kbd>Ctrl+Shift+9</kbd>, find the value and click its name. The path is copied."],
    ["Jump to the next error", "<kbd>Ctrl+Alt+PgDn</kbd> and <kbd>Ctrl+Alt+PgUp</kbd>. With the arrow keys you jump between commands."],
    ["Compare two sites", "<kbd>Ctrl+Shift+K</kbd> with <b>ignore numbers / ages / timestamps</b> shows only what really differs.", "Compare tabs", () => compareDlg()],
    ["See only problems", "<kbd>Ctrl+Shift+L</kbd> has filters for errors, Kubernetes problems, HTTP errors and addresses.", "Filter lines", () => filterDlg()],
    ["Protect production", "Right-click a tab and choose <b>Production system</b>. The tab turns red and a red command asks first."],
    ["Know when it is done", "Start a long command and change to another tab. DVSynq tells you when it is finished."],
  ],
  "Several hosts": [
    ["One command, all results side by side", "<kbd>Ctrl+Shift+B</kbd>, choose the tabs and <b>Collect</b>. Lines that differ are highlighted.", "Try it", () => setMultiTab(true)],
    ["Choose a whole site", "<b>Site folder</b> in the multi-tab bar checks every open tab of a folder."],
    ["Type everywhere at once", "Check the tabs and press <kbd>Ctrl+Shift+M</kbd>. Turn it off before you type a password."],
    ["Open a set of hosts", "<b>File → Session layouts</b> saves the open tabs and opens them again.", "Layouts", () => layoutsDlg()],
  ],
  "Snippets, macros and scripts": [
    ["Ask for a value", "<code>{{pod}}</code> in a snippet asks for text, <code>{{context:dev|test|prod}}</code> offers a choice."],
    ["A command as a button", "★ on a snippet puts it on the button bar."],
    ["Send to several tabs", "<kbd>Shift</kbd> + click a snippet sends it to the checked tabs."],
    ["Save a command from the deck", "Fill it in and choose <b>Save as snippet</b>.", "Command deck", () => deck()],
    ["Repeat your typing", "<kbd>Ctrl+Shift+F9</kbd> starts and stops the recording of a macro."],
  ],
  "Search and text": [
    ["Search every tab", "<kbd>Ctrl+Shift+H</kbd>, then <kbd>F4</kbd> for the next result."],
    ["Mark a place", "<kbd>Ctrl+F2</kbd> sets a bookmark, <kbd>F2</kbd> goes to the next one."],
    ["Pull out all addresses", "The text workbench extracts IP addresses, URLs, pod names and error lines.", "Text workbench", () => textWorkbench()],
    ["Count repeated lines", "Text workbench: <b>count duplicates</b> works like <code>sort | uniq -c</code>."],
    ["Read a token", "The JWT decoder shows claims and expiry. It works offline.", "JWT decoder", () => jwtDlg()],
  ],
  "Files and tunnels": [
    ["Copy with the keyboard", "<kbd>Ctrl+C</kbd> on one side of Transfer, <kbd>Ctrl+V</kbd> on the other."],
    ["Use Windows Explorer", "Drop files from Explorer into Transfer, or drag a remote file out."],
    ["Edit a file on the server", "The edit button in its row opens it. <kbd>Ctrl+S</kbd> writes it back."],
    ["Test a tunnel", "<kbd>Ctrl+Shift+U</kbd> checks the proxy and every forward of the tab."],
    ["Hosts behind a gateway", "Open the host directly. DVSynq connects the gateway session first and waits for its tunnel."],
    ["Reach a cluster from your PC", "Local forward <code>6443</code> to the API server, then <code>https://127.0.0.1:6443</code> as the server."],
  ],
  "Share and keep": [
    ["Pictures for a ticket", "<kbd>Ctrl+Shift+J</kbd> takes this terminal. <b>Hide IP addresses and user@host</b> covers them, and you can black out more."],
    ["Output of all tabs", "<kbd>Ctrl+Shift+S</kbd>: one file or one per tab, or straight to the clipboard."],
    ["Write a procedure", "<b>Tools → New MOP</b>. It is also kept in Memory, where you can search it.", "New MOP", () => newMop()],
    ["Check a procedure before the change", "Choose it from Memory, or drop a Word, PDF or text file. No AI is needed and nothing is run.", "Check a MOP", () => mopCheck()],
    ["Find an old command", "<b>Memory → Command history</b> has what you sent from DVSynq, with host and result.", "Open Memory", () => showPanel("kb")],
  ],
};
const mark = (cls, t) => `<span class="${cls}">${t}</span>`;
const HELP_MARKS = {
  "Colour of a command": [
    [riskTag("safe"), "Only reads."], [riskTag("normal"), "Changes something, can show secrets, or DVSynq does not know it. Read it first."], [riskTag("dangerous"), "Can delete, stop or restart something."],
    ["Who decides", "Fixed rules in DVSynq, not the AI. The rules can be wrong: read the command, also when it is green."],
  ],
  "Marks on a tab": [
    ["CURRENT", "This terminal receives your typing."], ["NEW", "Output you have not seen yet."], ["Check mark", "The tab is selected for commands to several hosts."], ["AI", "AI features are on.", "", null, "ai"], ["NO AI", "AI features are off."],
    [mark("prod-tag", "PROD"), "A production system. A red command asks first."], ["Brain asks", "An approval waits for this tab.", "", null, "ai"], ["Colour of the tab", "Each tab has its own colour, also on the frame of its terminal. Change it with a right-click."],
  ],
  "Header of a terminal": [
    ["ONLINE, LINKING, SIGN IN, OFFLINE, FAILED", "State of the connection."], [mark("prod-tag", "PRODUCTION"), "The session is a production system."], ["⎈ context / namespace", "From your last kubectl, helm or flux command, as you typed it."], ["⏱ 3.2 s", "Time of the last command."],
    ["Graph and ↓", "Output of the last 40 seconds, and per second."], ["UP", "Time since you signed in."], ["142×43", "Columns and lines."],
  ],
  "Output": [["Red, yellow, green", "Errors, warnings and success. Change the rules in <b>Settings → Highlighting</b>."], ["Underlined when you point at it", "<kbd>Ctrl</kbd> + click opens commands for it, or the web page."]],
  "Session list": [["Green bar", "The session is open."], ["Closed folders", "Type in <b>Filter sessions</b> to open every folder with a match."]],
};
const ask = q => ["“" + q + "”", "", "Put in Brain", () => { showPanel("agent"); const i = $("#agent-input"); i.value = q; i.dispatchEvent(new Event("input", { bubbles: true })); i.focus(); }];
const HELP_BRAIN = {
  "Ask": ["Why does this pod keep restarting?", "Explain the last error on this screen", "Compare the disk usage of all open tabs", "My tunnel to port 6443 fails. Find out why.", "Write a procedure of what we did", "Which certificates on this host expire in the next 30 days?"].map(ask),
  "Approve": [
    ["Nothing runs without you", "Every shell command waits on a card with its colour, its target and what it does."], ["<kbd>Alt+Y</kbd> · <kbd>Alt+N</kbd>", "Approve, reject."], ["Reject with a note", "Tell Brain what to do instead."], ["Approve read-only for this task", "Further commands that only read run in the same terminal until the task ends."],
    ["Copy command + summary", "To have a command checked by somebody else."],
  ],
  "While Brain works": [["Enter", "Puts your message in the queue. While an approval waits, it declines the card and sends the message."], ["<kbd>Ctrl+Enter</kbd>", "Sends it now, and Brain changes course."], ["<kbd>Esc</kbd> in an empty box", "Stops the task."], ["<kbd>↑</kbd> in an empty box", "Edits your last message."]],
  "Modes": [["Read-only", "Refuses every change."], ["Ask before changes", "The default. Asks before every shell command."], ["Auto", "Harmless steps in DVSynq itself run without a question. Shell commands still ask."]],
  "Shortcuts to Brain": [["Select text, <kbd>Ctrl+Shift+E</kbd>", "Explains it."], ["<code># show pods that are not running</code>", "In the command bar: Brain writes the command, you decide."], ["📎, drag or <kbd>Ctrl+V</kbd>", "Attach logs, pictures, PDF and Office files."],
    ["Only chosen lines", "Safe diagnosis masks the output and shows you every line before it is sent.", "Safe diagnosis", () => safeDiagnosis()], ["Which AI", "A cloud provider, your company's gateway or a model on this PC.", "AI settings", () => { settingsDlg(); setTimeout(() => $(".mtabs [data-mt=ai]")?.click(), 50); }]],
};
const cli = (c, t, ai) => [inShell(c), t, "Copy", () => { clipWrite(c); toast("Copied", "ok", "", 1000); return false; }, ai];
const HELP_CLI = {
  "Quick connect: what you can type": [["user@host", "SSH"], ["user@host:2222", "SSH on another port"], ["ssh -p 2222 -i key.pem user@host", "The options -p, -l and -i work"], ["telnet://host:23", "Telnet, not encrypted"], ["raw://host:7000", "A raw TCP connection"], ["serial://COM3@115200", "A serial port"], ["local://", "A shell on this PC"]].map(x => cli(...x)),
  "In a Windows console": [["dvsynq", "Opens the window"], ["dvsynq connect web-01", "Opens a session in the window"], ["dvsynq sessions", "Lists saved sessions. --json for scripts"], ["dvsynq kube web-01 -n shop", "Health of a cluster"], ["dvsynq kube web-01 logs -n shop --pod web-0", "One check: nodes, pods, notrunning, restarts, events, top, deploy, svc, pvc, logs, previous, describe, contexts"],
    ["dvsynq monitor web-01 web-02 --watch 30", "Load, memory and disk, every 30 seconds"], ["dvsynq sftp web-01 ls /var/log", "Files of a folder on the server"], ["dvsynq sftp web-01 get /var/log/messages C:\\Temp\\messages", "Download"], ["dvsynq sftp web-01 put C:\\Temp\\fix.yaml /home/ops/fix.yaml", "Upload. dvsynq scp uses SCP"], ["dvsynq check-mop upgrade.docx", "Check a procedure. --reference FILE compares it, exit code 1 when something must be fixed"], ["dvsynq history kubectl --unique", "Search the command history"],
    ["dvsynq config --export D:\\backup\\dvsynq.json", "Backup without passwords. --passphrase adds them, encrypted"], ["dvsynq config --import D:\\backup\\dvsynq.json", "Restore. --replace makes it identical to the file"], ["dvsynq --help", "Everything else"]].map(x => cli(...x)),
  "Brain in the console": [["dvsynq ai --session web-01", "A conversation. /exit ends it", "ai"], ["dvsynq ask \"Why are my pods restarting?\" --session web-01", "One question", "ai"], ["dvsynq ask \"Find the root cause\" --attach C:\\Temp\\app.log", "A question about a file", "ai"]].map(x => cli(...x)),
  "Start options": [["DVSynq.exe --open web-01", "Opens a session"], ["DVSynq.exe --browser", "Uses an Edge or Chrome window"], ["DVSynq.exe --data-dir D:\\DVSynqData", "Uses another data folder"], ["DVSynq.exe --smoke", "Checks the installation and exits"], ["DVSynq.exe --selftest", "Runs a longer self test"], ["DVSynq.exe --version", "Shows the version"]].map(x => cli(...x)),
  "In a Python script (Tools → Scripts)": [["dt.open(\"web-01\")", "Opens a saved session and returns its tab"], ["dt.run(tab, \"uptime\")", "Runs a command and returns its result"], ["dt.sendline(tab, text)", "Types a line into the terminal"], ["dt.wait_for(tab, r\"\\$ $\", 20)", "Waits for output, here up to 20 seconds"], ["dt.screen(tab, 50)", "Reads the last lines of the screen"], ["dt.broadcast(text)", "Types into several terminals"], ["dt.log(...)", "Writes to the output of the script"]].map(x => cli(...x)),
};
const HELP_TABS = [["start", "Start here"], ["keys", "Keyboard shortcuts"], ["cmds", "DevOps commands"], ["build", "Command builder"], ["tricks", "Tips and tricks"], ["menus", "All features"], ["marks", "Colours and marks"], ["brain", "Brain (AI)", "ai"], ["cli", "Command line"], ["fix", "Troubleshooting"], ["guide", "User guide"]];
const HELP_DOCS = { fix: ["02_troubleshooting.md", "03_tunnels.md"], guide: ["01_user_guide.md", "06_workspace_and_tools.md", "04_ai_agent.md"] };

/** The guide is written with short lines. Join them, so that they fill the window; lists, tables and code stay. */
function joinLines(s) {
  let code = false;
  return s.split("\n").reduce((out, l) => {
    const fence = /^```/.test(l), prev = out.at(-1), t = l.trim();
    if (!fence && !code && t && prev?.trim() && !/^(```|#|\|)/.test(prev.trim()) && !/^([-*] |\d+\. |#|\|)/.test(t)) out[out.length - 1] = prev.trimEnd() + " " + t; else out.push(code || fence ? l : l.replace(/^\s+(?=[-*] )/, ""));
    if (fence) code = !code;
    return out;
  }, []).join("\n");
}
function menuHelp() {                                       // every entry of every menu, as it is now
  const ai = aiOn(), out = {};
  for (const [name, make] of Object.entries(MENUS)) {
    if (name === "ai" && !ai) continue;
    const rows = [];
    for (const it of make()) {
      if (it === "-" || (it[2] === "ai" && !ai)) continue;
      if (name === "window" && rows.at(-1)?.[5] === "Close all tabs") break;      // the open tabs follow
      const [, lab, own] = it[0].match(/^(\s*.*?)(?:\s{3,}(\S.*))?$/), label = plainLabel(lab);
      if (label === "Help" && name === "help") continue;
      rows.push([esc(label), esc(HELP_WHAT[label] || ""), "Open", it[1], "", label, own || directKey(lab)]);
    }
    out[$(`#menubar [data-menu=${name}]`).textContent.trim()] = rows;
  }
  return out;
}

function helpCenter(tab = "start", q = "") {
  const old = $("#modal-root .help-win"); if (old) { if (HELP_TABS.some(x => x[0] === tab)) $(`.mtabs [data-mt=${tab}]`, old)?.click(); return; }
  const tabs = HELP_TABS.filter(x => !x[2] || aiOn()), acts = [];
  const m = modal(`❓ Help <span class="hp-name"></span>`, `<div class="hp-top"><input id="hp-q" type="search" placeholder="Search in all of Help: a key, a command, a problem …" aria-label="Search in Help" spellcheck="false" autocomplete="off"></div>
    <div class="mtabs" role="tablist">${tabs.map(([id, n]) => `<button type="button" role="tab" data-mt="${id}">${n}<i></i></button>`).join("")}</div>
    ${tabs.map(([id]) => `<div class="mtab ${id === "keys" ? "key-guide" : HELP_DOCS[id] ? "hp-side" : ""}" data-mt="${id}" role="tabpanel"><p class="muted">Loading …</p></div>`).join("")}`, [], { wide: true, cls: "help-win" });
  const el = m.el, pane = id => $(`.mtab[data-mt=${id}]`, el), box = $("#hp-q", el);
  const row = r => { if (r[4] === "ai" && !aiOn()) return ""; const n = r[2] ? acts.push(r[3]) - 1 : -1; return `<tr><td>${r[0]}</td><td>${r[1]}</td><td class="hp-k">${r[6] ? `<kbd>${esc(r[6])}</kbd>` : ""}</td><td class="hp-b">${n < 0 ? "" : `<button type="button" class="btn small" data-act="${n}">${esc(r[2])}</button>`}</td></tr>`; };
  const table = groups => Object.entries(groups).map(([g, rows]) => { const h = rows.map(row).join(""); return h && `<section><h3>${esc(g)}</h3><table class="grid">${h}</table></section>`; }).join("");
  const chips = html => { const names = [...html.matchAll(/<section[^>]*><h3>(.*?)<\/h3>/g)].map(x => x[1]); return names.length > 3 ? `<div class="hp-chips">${names.map((n, i) => `<button type="button" class="btn small" data-to="${i}">${n}</button>`).join("")}</div>` : ""; };
  const fill = (id, html, before = "") => { const p = pane(id); if (p) p.innerHTML = chips(html) + before + html; };
  const doc = groups => Object.entries(groups).map(([g, h]) => `<section class="hp-doc"><h3>${esc(g)}</h3><div>${h}</div></section>`).join("");

  fill("start", table(HELP_START));
  fill("keys", Object.entries(shortcutGroups()).map(([g, rows]) => `<section><h3>${esc(g)}</h3><table class="grid">${rows.map(([k, d]) => `<tr><td><kbd>${esc(k)}</kbd></td><td>${esc(d)}</td></tr>`).join("")}</table></section>`).join(""),
    `<p>Ctrl+C interrupts the shell when nothing is selected. For programs that need Ctrl and Alt keys, choose Edit → Pass Ctrl and Alt keys to shell.</p>`);
  const areas = {}; DECK.forEach(d => (areas[d.area] ||= []).push(d));
  const eg = Object.fromEntries(Object.entries(DECK_FIELDS).map(([k, v]) => [k, v[1] || (["ctx", "ns"].includes(k) ? "" : "x")]));
  fill("cmds", Object.entries(areas).map(([a, list]) => `<section><h3>${esc(a)}</h3><table class="grid">${list.map(d => `<tr><td><span class="hp-r" data-c="${esc(deckFill(d.cmd, eg))}"></span>${esc(d.title)}</td><td><code>${esc(deckFill(d.cmd, {}))}</code></td><td class="hp-b"><button type="button" class="btn small" data-act="${acts.push(() => deck({ title: d.title })) - 1}">Fill in</button><button type="button" class="btn small" data-act="${acts.push(() => { clipWrite(deckFill(d.cmd, {})); toast("Copied", "ok", "", 1000); return false; }) - 1}">Copy</button></td></tr>`).join("")}</table></section>`).join(""),
    `<p><b>Fill in</b> opens the command deck, takes names from your screen and types the command at your prompt. You press Enter.</p>`);
  builderPane(pane("build"), m.close);
  fill("tricks", table(HELP_TRICKS)); fill("menus", table(menuHelp())); fill("marks", table(HELP_MARKS)); fill("brain", table(HELP_BRAIN)); fill("cli", table(HELP_CLI));
  risksOf($$(".hp-r", el).map(x => x.dataset.c)).then(rs => $$(".hp-r", el).forEach((x, i) => { const k = riskOf(rs[i]); x.textContent = { safe: "🟢", check: "🟠", danger: "🔴" }[k]; x.title = RISK[k].join(": "); })).catch(() => { /* engine restarting: no colours */ });

  const ready = Promise.all(Object.entries(HELP_DOCS).map(async ([id, files]) => {
    const groups = {};
    for (const f of files) {
      if (f.startsWith("04") && !aiOn()) continue;
      try {
        const { content } = await api("/api/kb/doc?doc=" + encodeURIComponent("builtin:" + f));
        for (const part of content.split(/^## /m).slice(1)) { const at = part.indexOf("\n"), name = part.slice(0, at).trim(); if (aiOn() || !/\b(AI|Brain|chats)\b/.test(name)) groups[name] = (groups[name] || "") + md(joinLines(part.slice(at + 1).trim())); }
      } catch (e) { groups["Not available"] = esc(e.message); }
    }
    fill(id, doc(groups)); if (box.value) search();
  }));

  function show(id) {
    $$(".mtabs button", el).forEach(b => { const on = b.dataset.mt === id; b.classList.toggle("active", on); b.setAttribute("aria-selected", on); });
    $$(".mtab", el).forEach(p => p.classList.toggle("active", p.dataset.mt === id));
    $(".hp-name", el).textContent = "· " + HELP_TABS.find(x => x[0] === id)[1]; $(".mb", el).scrollTop = 0;
    box.placeholder = id === "build" ? "What do you want to do? For example: logs of a pod, find big files, check a port" : "Search in all of Help: a key, a command, a problem …";
  }
  const active = () => $(".mtabs .active", el).dataset.mt;
  function search(jump) {
    const typed = box.value.toLowerCase().split(/\s+/).filter(Boolean), real = typed.filter(w => !/^(a|an|the|of|to|in|on|for|my|me|how|do|i|is|with|and|want|can)$/.test(w)), words = real.length ? real : typed, hits = {}, has = s => { s = s.toLowerCase(); return words.every(w => s.includes(w)); };
    for (const [id] of tabs) {
      let n = 0;
      if (id === "build") n = pane(id).search(box.value.trim());
      else
      for (const s of $$("section", pane(id))) {
        const h = $("h3", s).textContent, rows = s.matches(".hp-doc") ? [] : $$("tr", s); let seen = 0;
        for (const r of rows) { const ok = has(h + " " + r.textContent); r.hidden = !ok; seen += ok; }
        if (!rows.length) seen = +has(s.textContent);
        s.hidden = !seen; n += seen;
      }
      hits[id] = n; const b = $(`.mtabs [data-mt=${id}]`, el); $("i", b).textContent = words.length ? n : ""; b.classList.toggle("none", !!words.length && !n);
      $(".hp-chips", pane(id))?.classList.toggle("hidden", !!words.length);
      $(".hp-no", pane(id))?.remove(); if (words.length && !n) pane(id).insertAdjacentHTML("beforeend", `<p class="hp-no muted">Nothing here. The numbers on the tabs show where it was found.</p>`);
    }
    if (jump && words.length && !hits[active()]) { const to = tabs.find(([id]) => hits[id]); if (to) show(to[0]); }
    $(".mb", el).scrollTop = 0;
  }
  $$(".mtabs button", el).forEach(b => b.onclick = () => show(b.dataset.mt));
  $(".mtabs", el).onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; e.preventDefault(); const l = $$(".mtabs button", el), b = l[(l.indexOf(document.activeElement) + d + l.length) % l.length]; b.focus(); b.click(); };
  let wait = 0; box.onkeydown = e => { if (e.key === "Enter" && active() === "build" && box.value.trim()) { e.preventDefault(); clearTimeout(wait); search(); $(".bd-hits [data-b]", pane("build"))?.click(); } };
  box.oninput = () => { clearTimeout(wait); wait = setTimeout(() => search(true), 80); };
  $(".mb", el).addEventListener("click", e => {
    const a = e.target.closest("[data-act]"), to = e.target.closest("[data-to]"), cb = e.target.closest("[data-cb=copy]");
    if (a) { const fn = acts[+a.dataset.act]; if (a.textContent === "Copy") return fn(); m.close(); fn(); }
    else if (to) $$("section", to.closest(".mtab"))[+to.dataset.to].scrollIntoView({ block: "start" });
    else if (cb) { clipWrite($("code", cb.closest("pre")).textContent); toast("Copied", "ok", "", 1000); }
  });
  show(tabs.some(x => x[0] === tab) ? tab : "start"); box.value = q; if (q) search(true);
  box.focus(); return { ...m, ready };
}
const shortcutGuide = () => helpCenter("keys");
