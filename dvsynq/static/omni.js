/* The box at the top: a host, a command, or what you want to do. One place instead of quick connect, command palette and command search.
   It opens sessions, tabs, windows and documents. A command from the library opens filled in, a saved command is typed at the prompt:
   nothing chosen here runs on a host before you press Enter in the terminal.
   @ / > at the start look only for hosts, commands or features. Right arrow: what else can be done with the selected line. */
"use strict";

/** Every setting, so that the box finds it: field, name, page, more words. tests/test_box.py compares this list with the window. */
const SETTING_LIST = [
  ["s-theme", "App theme", "g", "window colours look dark light"], ["s-termtheme", "Terminal colours", "g", "scheme theme"], ["s-future", "Futuristic look", "g", "glow frame"], ["s-info", "Info line above the terminal", "g", "facts"],
  ["s-tabcolors", "Tab colours", "g", "folder"], ["s-minimal", "Always start in the slim view", "g", "minimal"], ["s-treehosts", "Show host and IP in the session tree", "g", "address"], ["s-motion", "Motion", "g", "animation movement effects"],
  ["s-hover", "Hover help", "g", "tooltip hints boxes"], ["s-proto", "Default protocol", "g", "ssh telnet"], ["s-user", "Default username", "g", "login name"], ["s-ka", "Keepalive", "g", "idle timeout disconnect seconds"],
  ["s-restore", "Restore the last layout at startup", "g", "reopen tabs"], ["s-sftp", "Open SFTP when a session connects", "g", "files automatic"], ["s-latency", "Show live latency on tabs", "g", "ping delay"],
  ["s-prodguard", "Safety questions", "g", "production guard confirm"], ["s-hostkeys", "New servers: trust of host keys", "g", "fingerprint known hosts"], ["s-confirm", "Confirm before closing connected tabs", "g", "ask close"],
  ["s-logall", "Log all sessions", "g", "record file"], ["s-logts", "Time before each line in log files", "g", "timestamp date log"], ["s-logms", "Milliseconds and time zone in log files", "g", "timestamp exact iso log"], ["s-utc", "Times in UTC", "g", "timestamp zone gmt log lines"], ["s-mopmem", "Save every new MOP to Memory", "g", "rag runbook"], ["s-csmem", "Save every new cheat sheet to Memory", "g", "rag"],
  ["s-putty", "PuTTY path", "g", "program exe"], ["s-winscp", "WinSCP path", "g", "program exe"],
  ["s-font", "Font family", "t", "typeface terminal"], ["s-fs", "Font size", "t", "text bigger smaller terminal"], ["s-sb", "Scrollback lines", "t", "history buffer how many"], ["s-ltimes", "Times beside the lines", "t", "timestamp clock milliseconds date gap terminal"], ["s-blink", "Blinking cursor", "t", ""],
  ["s-cos", "Copy on select", "t", "mouse clipboard putty"], ["s-rcp", "Right-click pastes", "t", "mouse clipboard putty menu"], ["s-hl", "Keyword highlighting", "h", "colour words error rules"],
  ["a-prov", "AI provider", "ai", "company gateway"], ["a-key", "AI key", "ai", "api token"], ["a-model", "AI model", "ai", ""], ["a-mode", "AI mode: read-only, ask or auto", "ai", "approval"], ["a-stream", "Stream replies", "ai", "ai"],
  ["a-mask", "Redact secrets before sending to AI", "ai", "mask passwords"], ["a-masksub", "Replace subscriber numbers for AI", "ai", "mask imsi msisdn"], ["a-full", "Full output to AI", "ai", "truncation"], ["a-media", "Send pictures and PDF to AI", "ai", "vision"],
  ["a-url", "AI base URL", "ai", "address endpoint"], ["a-temp", "AI temperature", "ai", ""], ["a-maxtok", "AI max tokens", "ai", "length"], ["a-steps", "AI max steps", "ai", ""], ["a-maxout", "AI max output characters", "ai", ""],
  ["a-proxy", "AI proxy", "ai", "network"], ["a-ca", "CA bundle for AI", "ai", "certificate pem tls"], ["a-to", "AI timeout", "ai", "seconds"], ["a-dang", "Extra dangerous commands", "ai", "regex red"], ["a-safe", "Extra safe commands", "ai", "prefix green"],
];
/** Opens Settings on the right page, with the field selected. */
function settingAt(id, page) {
  settingsDlg();
  setTimeout(() => {
    $(`.mtabs [data-mt=${page}]`)?.click();
    const e = $("#" + id); if (!e) return;
    const fold = e.closest("details"); if (fold) fold.open = true;
    const row = e.type === "hidden" ? e.parentElement : e.closest("label") || e, at = e.type === "hidden" ? $("button,[tabindex]", row) : e;
    row.scrollIntoView({ block: "center" }); at?.focus(); row.classList.add("om-here"); setTimeout(() => row.classList.remove("om-here"), 2500);
  }, 60);
}

const Omni = (() => {
  const box = $("#qc-target"), wrap = $("#qc"), list = document.createElement("div");
  list.id = "pal-l"; list.className = "omni"; list.setAttribute("role", "listbox"); list.setAttribute("aria-label", "Results"); list.hidden = true;
  document.body.append(list);
  for (const [k, v] of Object.entries({ role: "combobox", "aria-expanded": "false", "aria-controls": "pal-l", "aria-autocomplete": "list", "aria-label": "Host, command or action" })) box.setAttribute(k, v);
  let cur = [], sel = 0, back = null, seq = 0, all = null, deep = null, past = [];
  // ---- what you choose often comes first. Only names of entries, only on this PC (box.json); "Forget what the box has learned" empties it
  let used = {}, usedT = 0;
  const keyOf = i => i.kind + "|" + (i.id || i.label);
  const habit = i => { const u = used[keyOf(i)]; return u ? Math.min(6, 2 * Math.log2(1 + u[0])) * Math.pow(0.5, (Date.now() / 1000 - u[1]) / (30 * 86400)) : 0; };
  api("/api/box").then(d => { used = d.used || {}; }).catch(() => { /* engine starting: nothing learned yet */ });
  function learn(i) {
    if (["Connect", "Brain", "Used before", "More"].includes(i.kind)) return;                 // addresses, questions and old commands are not kept here
    const k = keyOf(i), u = used[k] || [0, 0]; used[k] = [Math.min(999, u[0] + 1), Math.round(Date.now() / 1000)];
    clearTimeout(usedT); usedT = setTimeout(() => post("/api/box", { used }).catch(() => { /* next time */ }), 400);
  }
  function forget() { used = {}; post("/api/box", { used }).then(() => toast("The box starts from the beginning", "ok")).catch(e => toast(e.message, "error")); }

  const plain = s => plainLabel(s.replace(/…$/, ""));
  const proto = () => L.minimal ? "ssh" : $("#qc-proto").value;             // the field is only visible with the toolbar
  /** An address, not a word: user@host, host:port, an IP, ssh://…, "ssh -p 22 host" */
  const isAddress = v => /^(ssh|telnet|raw|serial|local):\/\//i.test(v) || /^ssh\s+\S/i.test(v) || /^[^@\s]+@[^@\s]+$/.test(v) || /^[\w.-]+:\d+$/.test(v) || /^\d{1,3}(\.\d{1,3}){3}$/.test(v) || /^\[?[0-9a-f]*:[0-9a-f:]+\]?(:\d+)?$/i.test(v) || (proto() !== "ssh" && !!v);
  const couldBeHost = v => /^[a-z0-9]([\w.-]*[a-z0-9])?$/i.test(v) && !/^\d+$/.test(v);
  const connect = guard(async (v, save) => {
    let s = parseQuick(v, proto());
    if (save) s = await post("/api/sessions", s);
    openSession(s);
  });

  function items() {
    const st = S.state, out = [];
    const add = (kind, label, more, fn, o = {}) => out.push({ kind, label, more: more || "", fn, low: label.toLowerCase(), words: (label + " " + (more || "") + " " + (o.w || "") + " " + kind).toLowerCase().replace(/\s+/g, " "), ...o });
    for (const s of st.sessions.sessions) add("Session", s.name, [s.folder, s.username && s.host ? s.username + "@" + s.host : s.host].filter(Boolean).join(" · "), () => openSession(s.id), { base: 6, w: "connect open", id: s.id, menu: () => [
      ["Change the settings…", "Address, user, tunnels and more", () => editSession(s)], ["Tunnels…", "Port forwards of this session", () => editSession(s, { cat: "tunnels" })],
      [s.pinned ? "Unpin" : "Pin to the top", "In the session tree", () => pinSession(s)],
      ...(s.host && s.protocol === "ssh" ? [["Copy as ssh command", "For another terminal", () => { clipWrite(`ssh ${s.port && s.port !== 22 ? "-p " + s.port + " " : ""}${s.username ? s.username + "@" : ""}${s.host}`); toast("Copied", "ok"); }]] : []),
      ...(s.host ? [["Copy the address", s.host, () => { clipWrite(s.host); toast("Copied", "ok"); }]] : [])] });
    const dirs = {}; for (const s of st.sessions.sessions) if (s.folder) (dirs[s.folder] ||= []).push(s);
    for (const [f, l] of Object.entries(dirs)) if (l.length > 1) add("Folder", f, l.length + " sessions", () => open("@" + f), { base: 1, ask: true, w: "all site", menu: () => [
      [`Connect all ${l.length}`, l.slice(0, 6).map(s => s.name).join(", ") + (l.length > 6 ? " …" : ""), () => l.forEach(s => openSession(s.id))],
      [`Connect all ${l.length} side by side`, "One window with all terminals", () => { setView("grid"); l.forEach(s => openSession(s.id)); }], ["New session here…", f, () => editSession({ folder: f })]] });
    for (const id of S.order) if (id !== S.active) add("Open tab", S.tabs.get(id).info.title, S.tabs.get(id).info.host, () => { if (!S.tabs.has(id)) return toast("This tab was closed", "warn"); activate(id); revealCurrent(); }, { base: 7, w: "go to tab", id, menu: () => S.tabs.has(id) ? [
      ...(S.tabs.get(id).info.protocol === "ssh" ? [["Open its files", "SFTP or SCP", () => { S.sftp.tab = id; S.sftp.path = "."; showPanel("sftp"); }]] : []),
      ["Duplicate", "A second connection", () => tabAction(id, "duplicate")], ["Reconnect", "", () => tabAction(id, "reconnect")], ["Close", "Ends the connection", () => closeTab(id)]] : [] });
    for (const id of Object.keys(ACTIONS)) if (actionOn(id)) { const a = ACTIONS[id], o = a[4] || {}; add("Action", plain(actionLabel(id)), a[2], () => runAction(id), { base: 8, id, key: o.k || directKey(actionLabel(id)), w: (o.w || "") + " " + a[0], state: o.on ? (o.on() ? "on" : "off") : "" }); }
    for (const c of st.snippets) add("My command", c.name, readable(c.command), () => useSnippet(c), { base: 4, cmd: c.command, id: c.id, w: c.folder, menu: () => [copyIt(c.command)] });
    for (const d of DECK) add("Command", d.title, deckFill(d.cmd, {}), () => deck({ title: d.title }), { base: 2, cmd: deckFill(d.cmd, DECK_EG), w: d.area, menu: () => [
      ...(deckFields(d.cmd).every(f => ["ctx", "ns"].includes(f)) ? [["Type it at the prompt", "You press Enter there", () => typeCommand(deckFill(d.cmd, hereNow()))]] : []), copyIt(deckFill(d.cmd, hereNow()))] });
    for (const c of past) add("Used before", c.command, [c.session, ago(c.ts)].filter(Boolean).join(" · "), () => typeCommand(c.command), { base: 1, cmd: c.command, w: c.host, menu: () => [copyIt(c.command)] });
    for (const [id, name, page, w] of SETTING_LIST) if (page !== "ai" || aiOn()) add("Setting", name, { g: "Settings → General", t: "Settings → Terminal", h: "Settings → Highlighting", ai: "Settings → AI agent" }[page], () => settingAt(id, page), { base: -2, id, w });
    for (const d of st.kb || []) if (aiOn() || !/ai_agent/.test(d.doc)) add("Document", d.title, "Memory", guard(() => openKbDoc(d.doc)), { base: 3, w: "read" });
    for (const n of st.layouts || []) if (n !== "__last__") add("Layout", n, "Open these tabs again", () => post("/api/layouts", { action: "load", name: n }), { base: 3, w: "load layout" });
    for (const [k, v] of Object.entries(APP_THEMES)) add("Theme", v[0], "Window", () => setTheme(k), { base: 0 });
    for (const [k, v] of Object.entries(TERM_SCHEMES)) add("Theme", v, "Terminal colours", () => setTheme(S.settings.theme, k), { base: 0 });
    for (const [d, n] of [["left", "left"], ["right", "right"], ["bottom", "bottom"]]) if (L.docks[d].groups.length) add("Panel", `${L.docks[d].hidden ? "Show" : "Hide"} the ${n} side`, "All panels there", () => toggleDock(d), { base: 9, w: "dock hide/show show/hide view" });
    for (const [p, v] of panelList()) for (const w of ["left", "right", "bottom", "float"]) add("Panel", `${v.title}: ${w === "float" ? "as a window" : "dock " + w}`, "Move this panel", () => movePanel(p, w), { base: -4, w: "view float" });
    return out;
  }
  const DECK_EG = Object.fromEntries(Object.entries(DECK_FIELDS).map(([k, v]) => [k, v[1] || (["ctx", "ns"].includes(k) ? "" : "x")]));
  const useSnippet = c => useSaved(c);
  const hereNow = () => { const t = curTab(); return { ctx: t?.kube?.flag ? t.kube.ctx : "", ns: t?.kube?.ns || "" }; };
  const copyIt = c => ["Copy", readable(c), () => { clipWrite(c); toast("Copied", "ok", "", 1000); }];
  const readable = c => c.replace(/\{\{\s*([\w .-]+?)\s*(?:[:=|][^}]*)?\}\}/g, "<$1>");        // {{namespace:a|b}} is for the program, <namespace> for people
  /** What a saved command can become: each choice of a placeholder counts, the worst one gives the colour. */
  const variants = c => { let out = [c]; for (const m of c.matchAll(/\{\{\s*[\w .-]+?\s*(?::([^}]*))?\}\}/g)) { const o = (m[1] || "x").split("|").slice(0, 6); out = out.flatMap(x => o.map(v => x.replace(m[0], () => v.trim() || "x"))).slice(0, 12); } return out; };
  const ago = ts => { const m = (Date.now() / 1000 - ts) / 60; return m < 60 ? "just now" : m < 1440 ? Math.round(m / 60) + " h ago" : Math.round(m / 1440) + " d ago"; };

  const rx = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const FILLER = /^(a|an|the|of|to|in|on|for|my|me|how|do|i|is|with|and|want|can|please|show|active|current)$/;
  let hitWords = [], guessed = false;
  function search(q, pool) {
    const typed = q.toLowerCase().replace(/[():,;…]+/g, " ").split(/\s+/).filter(w => /[^\/·|,…]/.test(w)), real = typed.filter(w => !FILLER.test(w)), words = real.length ? real : typed, full = typed.join(" ");
    const start = words.map(w => new RegExp("(^|[^a-z0-9])" + rx(w))), whole = words.map(w => new RegExp("(^|[^a-z0-9])" + rx(w) + "([^a-z0-9]|$)")), scored = [], part = [];
    hitWords = words; guessed = false;
    if (!words.length) return [];
    for (const i of pool) {
      const L = i.low; let n = i.base, found = 0;
      words.forEach((w, k) => { if (L.includes(w)) n += start[k].test(L) ? 12 : 5; else if (i.words.includes(w)) n += start[k].test(i.words) ? 3 : 1; else return; found++; });
      if (!found) continue;
      if (whole.every(r => r.test(L))) n += 4;
      if (L === full) n += 40; else if (L.startsWith(full)) n += 14; else if (typed.length > 1 && L.includes(full)) n += 8;
      n += habit(i);
      if (found === words.length) scored.push([n - L.length / 60, i]); else if (found >= words.length / 2) part.push([n + found * 10 - L.length / 60, i]);
    }
    const best = l => l.sort((x, y) => y[0] - x[0]).map(x => x[1]);
    // the first letters of the parts of a name: lw1 is lon-web-01
    if (words.length === 1 && /^[a-z][a-z0-9]{1,7}$/.test(words[0]) && scored.length < 4) {
      const short = new RegExp("(?:^|[-_. ])" + [...words[0]].map(rx).join("(?:|[^-_. ]*[-_. ](?:[^-_. ]*[-_. ])*?0*)")), has = new Set(scored.map(x => x[1]));
      for (const i of pool) if ((i.kind === "Session" || i.kind === "Open tab") && !has.has(i) && short.test(i.low)) scored.push([i.base - 20 + habit(i) - i.label.length / 60, i]);
    }
    if (!scored.length) { const g = near(words, pool); if (g.length) { guessed = true; return best(g).slice(0, 8); } }
    return [...best(scored), ...(scored.length < 4 ? best(part).slice(0, 8) : [])];       // few full matches: also those with most of the words
  }
  /** Typing mistakes: one in a word of 4 to 7 letters, two in a longer one. Digits must be right: web-02 is never a mistyped web-01. */
  function near(words, pool) {
    if (!words.some(w => w.length > 3)) return [];
    const digits = s => s.replace(/\D+/g, " ").trim(), out = [], memo = words.map(() => new Map());
    const cost = (w, k, x) => {
      if (memo[k].has(x)) return memo[k].get(x);
      const max = w.length > 7 ? 2 : w.length > 3 ? 1 : 0; let d = 9;
      if (x.startsWith(w)) d = 0;
      else if (max && digits(w) === digits(x) && Math.abs(x.length - w.length) <= max) d = typos(w, x);
      if (d > max) d = 9; memo[k].set(x, d); return d;
    };
    for (const i of pool) {
      const parts = i.parts ||= { l: i.low.split(/[^a-z0-9]+/).concat(i.low.split(/\s+/)).filter(x => x.length > 1), w: i.words.split(/[^a-z0-9]+/).filter(x => x.length > 1) };
      let n = i.base + habit(i), ok = true;
      words.forEach((w, k) => { if (!ok) return; const a = Math.min(9, ...parts.l.map(x => cost(w, k, x))), b = a < 9 ? 9 : Math.min(9, ...parts.w.map(x => cost(w, k, x))); if (a < 9) n += 12 - 3 * a; else if (b < 9) n += 3 - b; else ok = false; });
      if (ok) out.push([n - i.label.length / 60, i]);
    }
    return out;
  }
  /** Letters that are wrong, missing, too many, or two that changed places. */
  function typos(a, b) {
    let p2 = [], p = [...Array(b.length + 1).keys()];
    for (let i = 1; i <= a.length; i++) {
      const r = [i];
      for (let j = 1; j <= b.length; j++) { const c = a[i - 1] === b[j - 1] ? 0 : 1; r[j] = Math.min(p[j] + 1, r[j - 1] + 1, p[j - 1] + c); if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) r[j] = Math.min(r[j], p2[j - 2] + 1); }
      p2 = p; p = r;
    }
    return p[b.length];
  }
  const ONLY = { "@": ["Hosts", ["Session", "Open tab", "Folder"]], "/": ["Commands", ["My command", "Command", "Used before"]], ">": ["Features", ["Action", "Setting", "Document", "Layout", "Theme", "Panel"]] };
  const START = ["newSession", "importCfg", "commands", "tabFiles", "diagnose", "multiTab", "settings", "help"];
  function find(q) {
    if (q.startsWith("?") && aiOn()) { const t = q.slice(1).trim(); return [{ kind: "Brain", label: t ? "Ask: " + t : "Ask Brain a question", more: "", fn: () => t ? askAgent(t) : showPanel("agent") }]; }
    guessed = false; hitWords = [];
    if (!q) {
      const under = (head, l) => l.map((i, n) => ({ ...i, head: n ? "" : head })), last = all.filter(i => used[keyOf(i)] && i.kind !== "Open tab" && i.id !== "boxForget").sort((a, b) => used[keyOf(b)][1] - used[keyOf(a)][1]).slice(0, 6), had = new Set(last);
      return [...under("Open tabs", all.filter(i => i.kind === "Open tab").slice(0, 5)), ...under("Used last", last), ...under("Sessions", all.filter(i => i.kind === "Session" && !had.has(i)).slice(0, last.length ? 5 : 8)),
        ...under("Start here", START.filter(actionOn).filter(id => !ACTIONS[id][4]?.tab || curTab()).map(id => all.find(i => i.id === id)).filter(i => !had.has(i)))];
    }
    const only = ONLY[q[0]];
    if (only) {
      const pool = all.filter(i => only[1].includes(i.kind)), rest = q.slice(1).trim();
      return (rest ? search(rest, pool) : pool.map((i, n) => [habit(i), -n, i]).sort((a, b) => b[0] - a[0] || b[1] - a[1]).map(x => x[2])).slice(0, 60);
    }
    const hits = search(q, all).slice(0, 40), to = plus => ({ kind: "Connect", label: (plus ? "Connect and save " : "Connect to ") + q, more: plus ? "Keep it in the session tree" : proto() === "ssh" && !/^\w+:\/\//.test(q) ? "SSH" : "", fn: () => connect(q, plus) });
    if (isAddress(q)) { const own = hits.filter(i => i.kind === "Session" && i.words.includes(q.toLowerCase())), keep = !L.minimal && $("#qc-save").checked; return [to(keep), to(!keep), ...own, ...hits.filter(i => !own.includes(i))].slice(0, 40); }
    if (!couldBeHost(q)) return hits;
    // a name that DVSynq only guessed is no reason to connect to another host with Enter
    if (guessed && ["Session", "Open tab", "Folder"].includes(hits[0].kind)) return [to(!L.minimal && $("#qc-save").checked), ...hits];
    return q.includes(".") && !hits.some(i => i.kind === "Session") ? [to(false), to(true), ...hits] : [...hits, to(!L.minimal && $("#qc-save").checked)];
  }
  /** The name, with the letters you typed marked. */
  function marked(label) {
    const ws = [...new Set(hitWords)].filter(w => w.length > 1).sort((a, b) => b.length - a.length);
    if (!ws.length) return esc(label);
    return label.split(new RegExp("(" + ws.map(rx).join("|") + ")", "i")).map((x, n) => n % 2 ? `<mark>${esc(x)}</mark>` : esc(x)).join("");
  }
  function draw() {
    const mine = ++seq, q = box.value.trim(), ai = aiOn();
    cur = deep ? deep.list : find(q); if (deep) hitWords = []; sel = Math.max(0, Math.min(sel, cur.length - 1));
    const on = ONLY[q[0]] ? q[0] : "";
    list.innerHTML = (deep ? `<div class="om-top"><button type="button" class="btn small" data-back>‹ Back</button> <b>${esc(deep.label)}</b></div>`
      : `<div class="om-top" role="group" aria-label="Look only for">${[["", "All"], ...Object.entries(ONLY).map(([k, v]) => [k, v[0]])].map(([k, n]) => `<button type="button" tabindex="-1" class="btn small ${k === on ? "on" : ""}" aria-pressed="${k === on}" data-only="${esc(k)}" title="${k ? `Only ${n.toLowerCase()}. The same as ${esc(k)} at the start` : "Everything"}">${n}${k ? ` <kbd>${esc(k)}</kbd>` : ""}</button>`).join("")}${guessed ? '<span class="muted">Nothing is spelled like this. Did you mean:</span>' : ""}</div>`)
      + cur.map((i, n) => `${i.head ? `<div class="om-h">${esc(i.head)}</div>` : ""}<div class="pi" role="option" id="om-${n}" data-i="${n}" data-kind="${esc(i.kind)}" aria-selected="${n === sel}"><span class="om-r">${i.cmd ? "·" : ""}</span><b>${marked(i.label)}</b><span class="om-m">${esc(i.more)}</span>${i.state ? `<i class="om-s ${i.state}">${i.state}</i>` : ""}${i.key ? `<kbd>${esc(i.key)}</kbd>` : ""}<span class="k">${esc(i.kind === "More" ? "" : i.kind)}</span>${i.menu ? `<span class="om-more" data-more title="What else you can do with it (right arrow)">›</span>` : deep ? "" : '<span class="om-more none"></span>'}</div>`).join("")
      + (cur.length ? "" : `<p class="muted">Nothing found.${ai ? " Start with <kbd>?</kbd> to ask Brain." : ""}</p>`)
      + (q || deep ? "" : `<p class="om-tip">Type a host (<code>user@host</code>), a command (<code>pod logs</code>) or what you want to do (<code>screenshot</code>).${ai ? " Start with <kbd>?</kbd> to ask Brain." : ""}</p>`)
      + `<div class="om-foot" aria-live="polite"></div>`;
    mark();
    const cmds = cur.flatMap((i, n) => i.cmd ? variants(i.cmd).map(c => [c, n]) : []);
    if (cmds.length) risksOf(cmds.map(x => x[0])).then(rs => { if (mine !== seq) return; const worst = {}, rank = { safe: 0, check: 1, danger: 2 };
      rs.forEach((r, k) => { const c = riskOf(r), n = cmds[k][1]; if (!(rank[worst[n]] >= rank[c])) worst[n] = c; });
      for (const [n, c] of Object.entries(worst)) { const e = $(`[data-i="${n}"] .om-r`, list); if (!e) continue; e.dataset.r = c; e.textContent = "●"; e.title = RISK[c].join(": "); } }).catch(() => { /* engine restarting: no colours */ });
  }
  /** One line for the selected entry: the whole command, and what Enter does. */
  function foot() {
    const f = $(".om-foot", list), i = cur[sel]; if (!f) return; f.hidden = !i; if (!i) return;
    const t = curTab(), where = t ? `<b>${esc(t.info.title)}</b>${t.info.prod ? ' <b class="prod-tag">PROD</b>' : ""}` : "";
    const does = { Command: "opens it filled in. You run it.", "My command": /\n./.test(i.cmd?.trim() || "") ? "shows all lines and asks first." : /\{\{/.test(i.cmd || "") ? "asks for the values first." : where ? `types it at the prompt of ${where}. You run it.` : "copies it. No terminal is open.",
      "Used before": where ? `types it at the prompt of ${where}. You run it.` : "copies it. No terminal is open.", Session: "connects.", "Open tab": "goes there.", Folder: "shows what you can do with all of them.", Setting: "opens Settings at this place.",
      Connect: "connects.", Brain: "asks Brain.", Document: "opens it.", Layout: "opens these tabs.", Theme: "uses it now." }[i.kind] || (i.state ? `turns it ${i.state === "on" ? "off" : "on"}.` : "does it.");
    f.innerHTML = (i.cmd ? `<code>${esc(readable(i.cmd).slice(0, 400))}</code>` : "") + `<span><kbd>Enter</kbd> ${does}${i.menu && !deep ? " <kbd>→</kbd> more" : ""}${deep ? " <kbd>←</kbd> back" : ""}</span>`;
  }
  function dive(n) { const i = cur[n], l = i?.menu?.(); if (!l?.length) return false; deep = { label: i.label, from: n, list: l.map(([label, more, fn]) => ({ kind: "More", label, more, fn })) }; sel = 0; draw(); return true; }
  function surface() { const n = deep.from; deep = null; sel = n; draw(); }
  function mark() {
    $$(".pi", list).forEach((e, n) => { e.classList.toggle("sel", n === sel); e.setAttribute("aria-selected", n === sel); if (n === sel) e.scrollIntoView({ block: "nearest" }); });
    if (!sel) list.scrollTop = 0;
    cur.length ? box.setAttribute("aria-activedescendant", "om-" + sel) : box.removeAttribute("aria-activedescendant"); foot();
  }
  box.addEventListener("transitionend", () => { if (list.offsetWidth) place(); });          // the box grows when it is used
  function place() { const r = box.getBoundingClientRect(), w = Math.min(Math.max(r.width, 640), innerWidth - 16); Object.assign(list.style, { left: Math.max(8, Math.min(r.left, innerWidth - w - 8)) + "px", top: r.bottom + 4 + "px", width: w + "px" }); }
  function show() { if (!S.state) return; if (list.hidden) { all = items(); sel = 0; deep = null; list.hidden = false; recall(); box.setAttribute("aria-expanded", "true"); api("/api/state").then(s => { if (!list.hidden && s.kb && JSON.stringify(s.kb) !== JSON.stringify(S.state.kb)) { S.state.kb = s.kb; all = items(); draw(); } }).catch(() => { /* offline: the list we have */ }); } place(); draw(); }
  /** Commands you sent before, from Memory on this PC. Several lines in one are left out: they cannot stand at a prompt. */
  function recall() {
    api("/api/history?unique=1&limit=300").then(d => {
      const own = new Set(S.state.snippets.map(c => c.command.trim())), l = d.items.filter(h => h.source !== "transfer" && !/[\r\n]/.test(h.command) && h.command.length < 400 && !own.has(h.command)).slice(0, 200);
      const same = l.length === past.length && l[0]?.id === past[0]?.id; past = l;
      if (!same && !list.hidden) { all = items(); if (box.value.trim() && !deep) draw(); }
    }).catch(() => { /* engine restarting: without them */ });
  }
  function hide() { list.hidden = true; deep = null; seq++; box.setAttribute("aria-expanded", "false"); box.removeAttribute("aria-activedescendant"); }
  let settle = 0;
  // Who chooses or leaves before the box has settled does not want it again. On the window: other parts of the program see Escape before the box does.
  window.addEventListener("keydown", e => { if (e.target === box && (e.key === "Enter" || e.key === "Escape")) clearTimeout(settle); }, true);
  function open(text) {
    if (!S.state || $("#modal-root .overlay")) return;
    if (document.activeElement !== box) back = document.activeElement;
    if (text !== undefined) box.value = text;
    $("#ctxmenu").classList.add("hidden");
    box.focus(); box.select(); show();
    clearTimeout(settle); settle = setTimeout(() => { if (document.activeElement !== box) { box.focus(); show(); } }, 0);               // opened from inside a terminal: after its key handler
  }
  function leave() { hide(); box.value = ""; const t = curTab(); if (t) t.term.focus(); else if (back?.isConnected) back.focus(); back = null; }
  function choose(n) { const i = cur[n]; if (!i) return toast(box.value.includes("@") ? "Use user@host:port" : "Nothing found for this. Try another word, or user@host.", "warn"); if (i.ask && !deep) { learn(i); return dive(n); } learn(deep ? { kind: "More" } : i); const t = curTab(); hide(); box.value = ""; box.blur(); if (t && i.kind !== "Connect") t.term.focus(); i.fn(); }

  box.addEventListener("input", () => { sel = 0; deep = null; show(); });
  box.addEventListener("blur", hide);
  box.addEventListener("click", () => { if (list.hidden) show(); });
  box.addEventListener("keydown", e => {
    if (e.isComposing) return;
    const step = { ArrowDown: 1, ArrowUp: -1, PageDown: 8, PageUp: -8 }[e.key];
    if (step) { e.preventDefault(); if (list.hidden) return show(); sel = Math.max(0, Math.min(cur.length - 1, sel + step)); mark(); }
    else if (e.key === "ArrowRight" && !list.hidden && !deep && !e.shiftKey && !e.ctrlKey && box.selectionStart === box.value.length && box.selectionEnd === box.value.length) { if (dive(sel)) e.preventDefault(); }
    else if (deep && !list.hidden && (e.key === "ArrowLeft" || e.key === "Escape")) { e.preventDefault(); e.stopPropagation(); surface(); }
    else if (e.key === "Enter") { e.preventDefault(); if (list.hidden) { if (!box.value.trim()) return show(); show(); } choose(sel); }
    else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); if (!box.value && list.hidden) return leave(); if (box.value && !list.hidden) { box.value = ""; sel = 0; draw(); } else leave(); }
    else if (e.key === "Tab") hide();
  });
  list.addEventListener("mousedown", e => e.preventDefault());              // the box keeps the focus
  list.addEventListener("click", e => {
    const only = e.target.closest("[data-only]"), i = e.target.closest("[data-i]");
    if (only) { const q = box.value.trim(); box.value = only.dataset.only + (ONLY[q[0]] ? q.slice(1).trim() : q); box.focus(); sel = 0; draw(); }
    else if (e.target.closest("[data-back]")) surface();
    else if (i && e.target.closest("[data-more]")) dive(+i.dataset.i);
    else if (i) choose(+i.dataset.i);
  });
  document.addEventListener("pointerdown", e => { if (!list.hidden && !list.contains(e.target) && !wrap.contains(e.target)) hide(); }, true);
  window.addEventListener("resize", () => { if (!list.hidden) place(); });
  wrap.onsubmit = e => {                                                     // the Connect button of the full toolbar
    e.preventDefault();
    const v = box.value.trim(); if (!v && proto() !== "local") return open();
    const save = $("#qc-save").checked; clearTimeout(settle); hide(); box.value = ""; connect(v, save);
  };
  return { open, hide, items, forget, find: q => { all = items(); return find(q); } };
})();
const palette = () => Omni.open("");
$("#btn-palette").onclick = palette;
