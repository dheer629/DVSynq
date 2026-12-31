/* The box at the top: a host, a command, or what you want to do. One place instead of quick connect, command palette and command search.
   It opens sessions, tabs, windows and documents. A command from the library opens filled in, a saved command is typed at the prompt:
   nothing chosen here runs on a host before you press Enter in the terminal. */
"use strict";

const Omni = (() => {
  const box = $("#qc-target"), wrap = $("#qc"), list = document.createElement("div");
  list.id = "pal-l"; list.className = "omni"; list.setAttribute("role", "listbox"); list.setAttribute("aria-label", "Results"); list.hidden = true;
  document.body.append(list);
  for (const [k, v] of Object.entries({ role: "combobox", "aria-expanded": "false", "aria-controls": "pal-l", "aria-autocomplete": "list", "aria-label": "Host, command or action" })) box.setAttribute(k, v);
  let cur = [], sel = 0, back = null, seq = 0, all = null;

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
    const add = (kind, label, more, fn, o = {}) => out.push({ kind, label, more: more || "", fn, words: (label + " " + (more || "") + " " + (o.w || "") + " " + kind).toLowerCase().replace(/\s+/g, " "), ...o });
    for (const s of st.sessions.sessions) add("Session", s.name, [s.folder, s.username && s.host ? s.username + "@" + s.host : s.host].filter(Boolean).join(" · "), () => openSession(s.id), { base: 6, w: "connect open" });
    for (const id of S.order) if (id !== S.active) add("Open tab", S.tabs.get(id).info.title, S.tabs.get(id).info.host, () => { if (!S.tabs.has(id)) return toast("This tab was closed", "warn"); activate(id); revealCurrent(); }, { base: 7, w: "go to tab" });
    for (const id of Object.keys(ACTIONS)) if (actionOn(id)) { const a = ACTIONS[id], o = a[4] || {}; add("Action", plain(actionLabel(id)), a[2], () => runAction(id), { base: 8, id, key: o.k || directKey(actionLabel(id)), w: (o.w || "") + " " + a[0], state: o.on ? (o.on() ? "on" : "off") : "" }); }
    for (const c of st.snippets) add("My command", c.name, c.command, () => useSnippet(c), { base: 4, cmd: c.command, w: c.folder });
    for (const d of DECK) add("Command", d.title, deckFill(d.cmd, {}), () => deck({ title: d.title }), { base: 2, cmd: deckFill(d.cmd, DECK_EG), w: d.area });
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

  const rx = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const FILLER = /^(a|an|the|of|to|in|on|for|my|me|how|do|i|is|with|and|want|can|please|show|active|current)$/;
  function search(q) {
    const typed = q.toLowerCase().replace(/[():,;…]+/g, " ").split(/\s+/).filter(w => /[^\/·|,…]/.test(w)), real = typed.filter(w => !FILLER.test(w)), words = real.length ? real : typed, full = typed.join(" ");
    const at = (w, text) => new RegExp("(^|[^a-z0-9])" + rx(w)).test(text), scored = [], part = [];
    for (const i of all) {
      const L = i.label.toLowerCase(); let n = i.base, found = 0;
      for (const w of words) {
        if (L.includes(w)) n += at(w, L) ? 12 : 5; else if (i.words.includes(w)) n += at(w, i.words) ? 3 : 1; else continue;
        found++;
      }
      if (words.every(w => new RegExp("(^|[^a-z0-9])" + rx(w) + "([^a-z0-9]|$)").test(L))) n += 4;
      if (L === full) n += 40; else if (L.startsWith(full)) n += 14; else if (typed.length > 1 && L.includes(full)) n += 8;
      if (found === words.length) scored.push([n - L.length / 60, i]); else if (found && found >= words.length / 2) part.push([n + found * 10 - L.length / 60, i]);
    }
    const best = l => l.sort((x, y) => y[0] - x[0]).map(x => x[1]);
    return [...best(scored), ...(scored.length < 4 ? best(part).slice(0, 8) : [])];       // few full matches: also those with most of the words
  }
  const START = ["newSession", "importCfg", "commands", "tabFiles", "diagnose", "multiTab", "settings", "help"];
  function find(q) {
    if (q.startsWith("?") && aiOn()) { const t = q.slice(1).trim(); return [{ kind: "Brain", label: t ? "Ask: " + t : "Ask Brain a question", more: "", fn: () => t ? askAgent(t) : showPanel("agent") }]; }
    if (!q) return [...all.filter(i => i.kind === "Open tab").slice(0, 5), ...all.filter(i => i.kind === "Session").slice(0, 8), ...START.filter(actionOn).filter(id => !ACTIONS[id][4]?.tab || curTab()).map(id => all.find(i => i.id === id))];
    const hits = search(q).slice(0, 40), to = plus => ({ kind: "Connect", label: (plus ? "Connect and save " : "Connect to ") + q, more: plus ? "Keep it in the session tree" : proto() === "ssh" && !/^\w+:\/\//.test(q) ? "SSH" : "", fn: () => connect(q, plus) });
    if (isAddress(q)) { const own = hits.filter(i => i.kind === "Session" && i.words.includes(q.toLowerCase())), keep = !L.minimal && $("#qc-save").checked; return [to(keep), to(!keep), ...own, ...hits.filter(i => !own.includes(i))].slice(0, 40); }
    if (!couldBeHost(q)) return hits;
    return q.includes(".") && !hits.some(i => i.kind === "Session") ? [to(false), to(true), ...hits] : [...hits, to(!L.minimal && $("#qc-save").checked)];
  }
  function draw() {
    const mine = ++seq, q = box.value.trim(), ai = aiOn();
    cur = find(q); sel = Math.max(0, Math.min(sel, cur.length - 1));
    list.innerHTML = cur.map((i, n) => `<div class="pi" role="option" id="om-${n}" data-i="${n}" data-kind="${esc(i.kind)}" aria-selected="${n === sel}"><span class="om-r">${i.cmd ? "·" : ""}</span><b>${esc(i.label)}</b><span class="om-m">${esc(i.more)}</span>${i.state ? `<i class="om-s ${i.state}">${i.state}</i>` : ""}${i.key ? `<kbd>${esc(i.key)}</kbd>` : ""}<span class="k">${esc(i.kind)}</span></div>`).join("")
      + (cur.length ? "" : `<p class="muted">Nothing found.${ai ? " Start with <kbd>?</kbd> to ask Brain." : ""}</p>`)
      + (q ? "" : `<p class="om-tip">Type a host (<code>user@host</code>), a command (<code>pod logs</code>) or what you want to do (<code>screenshot</code>).${ai ? " Start with <kbd>?</kbd> to ask Brain." : ""}</p>`);
    mark();
    const cmds = cur.map((i, n) => [i.cmd, n]).filter(x => x[0]);
    if (cmds.length) risksOf(cmds.map(x => x[0])).then(rs => { if (mine !== seq) return; rs.forEach((r, k) => { const e = $(".om-r", list.children[cmds[k][1]]); if (!e) return; const c = riskOf(r); e.dataset.r = c; e.textContent = "●"; e.title = RISK[c].join(": "); }); }).catch(() => { /* engine restarting: no colours */ });
  }
  function mark() {
    $$(".pi", list).forEach((e, n) => { e.classList.toggle("sel", n === sel); e.setAttribute("aria-selected", n === sel); if (n === sel) e.scrollIntoView({ block: "nearest" }); });
    cur.length ? box.setAttribute("aria-activedescendant", "om-" + sel) : box.removeAttribute("aria-activedescendant");
  }
  box.addEventListener("transitionend", () => { if (list.offsetWidth) place(); });          // the box grows when it is used
  function place() { const r = box.getBoundingClientRect(), w = Math.min(Math.max(r.width, 640), innerWidth - 16); Object.assign(list.style, { left: Math.max(8, Math.min(r.left, innerWidth - w - 8)) + "px", top: r.bottom + 4 + "px", width: w + "px" }); }
  function show() { if (!S.state) return; if (list.hidden) { all = items(); sel = 0; list.hidden = false; box.setAttribute("aria-expanded", "true"); api("/api/state").then(s => { if (!list.hidden && s.kb && JSON.stringify(s.kb) !== JSON.stringify(S.state.kb)) { S.state.kb = s.kb; all = items(); draw(); } }).catch(() => { /* offline: the list we have */ }); } place(); draw(); }
  function hide() { list.hidden = true; seq++; box.setAttribute("aria-expanded", "false"); box.removeAttribute("aria-activedescendant"); }
  function open(text) {
    if (!S.state || $("#modal-root .overlay")) return;
    if (document.activeElement !== box) back = document.activeElement;
    if (text !== undefined) box.value = text;
    $("#ctxmenu").classList.add("hidden");
    box.focus(); box.select(); show();
    setTimeout(() => { if (document.activeElement !== box) { box.focus(); show(); } }, 0);               // opened from inside a terminal: after its key handler
  }
  function leave() { hide(); box.value = ""; const t = curTab(); if (t) t.term.focus(); else if (back?.isConnected) back.focus(); back = null; }
  function choose(n) { const i = cur[n]; if (!i) return toast(box.value.includes("@") ? "Use user@host:port" : "Nothing found for this. Try another word, or user@host.", "warn"); const t = curTab(); hide(); box.value = ""; box.blur(); if (t && i.kind !== "Connect") t.term.focus(); i.fn(); }

  box.addEventListener("input", () => { sel = 0; show(); });
  box.addEventListener("blur", hide);
  box.addEventListener("click", () => { if (list.hidden) show(); });
  box.addEventListener("keydown", e => {
    if (e.isComposing) return;
    const step = { ArrowDown: 1, ArrowUp: -1, PageDown: 8, PageUp: -8 }[e.key];
    if (step) { e.preventDefault(); if (list.hidden) return show(); sel = Math.max(0, Math.min(cur.length - 1, sel + step)); mark(); }
    else if (e.key === "Enter") { e.preventDefault(); if (list.hidden) { if (!box.value.trim()) return show(); show(); } choose(sel); }
    else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); if (!box.value && list.hidden) return leave(); if (box.value && !list.hidden) { box.value = ""; sel = 0; draw(); } else leave(); }
    else if (e.key === "Tab") hide();
  });
  list.addEventListener("mousedown", e => e.preventDefault());              // the box keeps the focus
  list.addEventListener("click", e => { const i = e.target.closest("[data-i]"); if (i) choose(+i.dataset.i); });
  document.addEventListener("pointerdown", e => { if (!list.hidden && !list.contains(e.target) && !wrap.contains(e.target)) hide(); }, true);
  window.addEventListener("resize", () => { if (!list.hidden) place(); });
  wrap.onsubmit = e => {                                                     // the Connect button of the full toolbar
    e.preventDefault();
    const v = box.value.trim(); if (!v && proto() !== "local") return open();
    const save = $("#qc-save").checked; hide(); box.value = ""; connect(v, save);
  };
  return { open, hide, items, find: q => { all = items(); return find(q); } };
})();
const palette = () => Omni.open("");
$("#btn-palette").onclick = palette;
