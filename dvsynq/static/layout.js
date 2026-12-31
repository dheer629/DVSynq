/* DVSynq dockable workspace: every panel can be resized, docked left / right / bottom (as tabs or in
   split panes), floated as a window, closed and re-opened. Layout persists per user; View -> Reset view
   restores the default at any time.  Loaded before app.js; app.js registers PANEL_HOOKS. */
"use strict";

const PANELS = {
  sessions: { title: "Sessions", full: "Sessions — saved hosts in folders", icon: "🖧", svg: "server", home: "left" },
  tunnels: { title: "Tunnels", full: "Tunnels — SSH port forwards", icon: "⇄", svg: "flow", home: "left" },
  snippets: { title: "Snippets", full: "Snippets — saved commands, macros, scripts", icon: "⚡", svg: "bolt", home: "left" },
  tools: { title: "Tools", full: "Tools — vault, network, tokens, logs, MOPs", icon: "🧰", svg: "box", home: "left" },
  agent: { title: "Brain", full: "Brain — AI assistant. Every command waits for your approval", icon: "✦", svg: "spark", home: "right" },
  sftp: { title: "Transfer", full: "File transfer — SFTP and SCP", icon: "🗂", svg: "folder", home: "right" },
  kube: { title: "Kubernetes", full: "Kubernetes — pods, logs, events, health", icon: "☸", svg: "cluster", home: "right" },
  pulse: { title: "Health", full: "Health — load, memory and disk of your hosts", icon: "💓", svg: "pulse", home: "right" },
  kb: { title: "Memory", full: "Memory — your documents and command history", icon: "📖", svg: "book", home: "right" },
  docs: { title: "Documents", full: "Documents — procedures, cheat sheets, reports", icon: "📋", svg: "sheet", home: "right" },
  search: { title: "Search results", full: "Search results — find in all tabs", icon: "🔎", svg: "look", home: "bottom" },
  multirun: { title: "Results", full: "Results — one command on several hosts, side by side", icon: "⧉", svg: "panes", home: "bottom" },
};
const PANEL_EL = { sessions: "side-sessions", tunnels: "side-tunnels", snippets: "side-snippets", tools: "side-tools",
  agent: "rp-agent", sftp: "rp-sftp", kube: "rp-kube", pulse: "rp-pulse", kb: "rp-kb", docs: "rp-docs", search: "sr-panel", multirun: "rp-multirun" };
const PANEL_HOOKS = {};   // pid -> fn() run when a panel becomes visible (set by app.js)
const LAYOUT_VERSION = 2;
// Minimal (SuperPuTTY-like) look is the default: menu bar + quick connect + sessions + terminals. View -> "Full toolbar" shows everything.
const UI_DEFAULT_MINIMAL = () => (window.DVSYNQ_UI || "minimal") !== "full";
const DEFAULT_LAYOUT = () => ({
  v: LAYOUT_VERSION,
  docks: {
    left: { size: 280, hidden: false, groups: [{ id: "g1", panels: ["sessions", "tunnels", "snippets", ...(UI_DEFAULT_MINIMAL() ? [] : ["tools"])], active: "sessions", w: 1 }] },
    right: { size: 440, hidden: false, groups: [] },
    bottom: { size: 260, hidden: false, groups: [] },
  },
  floating: {},          // pid -> {x, y, w, h, z}
  closed: [...(UI_DEFAULT_MINIMAL() ? ["tools"] : []), "agent", "sftp", "kube", "pulse", "kb", "docs", "search", "multirun"],
  last: {},              // pid -> last dock ("left" | "right" | "bottom")
  buttonbar: !UI_DEFAULT_MINIMAL(), cmdbar: !UI_DEFAULT_MINIMAL(), typebar: !UI_DEFAULT_MINIMAL(), hotbar: !UI_DEFAULT_MINIMAL(), focus: false, minimal: UI_DEFAULT_MINIMAL(), slim: 1,
});
const DOCK_MIN = { left: 180, right: 260, bottom: 110 }, DOCK_MAX_FRAC = { left: 0.6, right: 0.7, bottom: 0.75 };
let L = DEFAULT_LAYOUT(), zTop = 60, saveT = 0;
const lq = (s, r = document) => r.querySelector(s), lqa = (s, r = document) => [...r.querySelectorAll(s)];

// AI features on or off (View -> AI features). Off: no AI panel, menu, button or key, and the engine refuses AI requests.
const aiOn = () => typeof S === "undefined" || S.settings?.ai?.enabled !== false;
try { if (localStorage.getItem("dvsynq_ai") === "off") document.documentElement.classList.add("ai-off"); } catch (e) { /* private mode */ }      // known before the settings arrive: nothing flashes up
const panelList = () => Object.entries(PANELS).filter(([p]) => p !== "agent" || aiOn());

// ------------------------------------------------------------------ model helpers
function findPanel(pid) {
  if (L.floating[pid]) return { where: "float" };
  for (const [dn, d] of Object.entries(L.docks))
    for (const g of d.groups) if (g.panels.includes(pid)) return { where: "dock", dock: dn, group: g };
  return { where: "closed" };
}
function detach(pid) {
  delete L.floating[pid];
  L.closed = L.closed.filter(x => x !== pid);
  for (const [dn, d] of Object.entries(L.docks)) {
    for (const g of d.groups) {
      const i = g.panels.indexOf(pid);
      if (i >= 0) { L.last[pid] = dn; g.panels.splice(i, 1); if (g.active === pid) g.active = g.panels[Math.max(0, i - 1)] || g.panels[0]; }
    }
    d.groups = d.groups.filter(g => g.panels.length);
  }
}
const gid = () => "g" + Math.random().toString(36).slice(2, 8);
function normalize(x) {
  try {
    if (!x || x.v !== LAYOUT_VERSION || !x.docks) return DEFAULT_LAYOUT();
    const seen = new Set(), d0 = DEFAULT_LAYOUT();
    for (const dn of ["left", "right", "bottom"]) {
      x.docks[dn] = Object.assign({ size: d0.docks[dn].size, hidden: false, groups: [] }, x.docks[dn] || {});
      x.docks[dn].groups = (x.docks[dn].groups || []).map(g => ({ id: g.id || gid(), w: +g.w || 1, active: g.active,
        panels: (g.panels || []).filter(p => PANELS[p] && !seen.has(p) && seen.add(p)) })).filter(g => g.panels.length);
      x.docks[dn].groups.forEach(g => { if (!g.panels.includes(g.active)) g.active = g.panels[0]; });
    }
    x.floating = Object.fromEntries(Object.entries(x.floating || {}).filter(([p]) => PANELS[p] && !seen.has(p) && seen.add(p)));
    x.closed = (x.closed || []).filter(p => PANELS[p] && !seen.has(p) && seen.add(p));
    for (const p of Object.keys(PANELS)) if (!seen.has(p)) x.closed.push(p);   // never lose a panel
    x.last = x.last || {};
    if (x.slim !== 1) {                                  // saved before 1.2.0: once into the slim window. View brings each bar back
      x.slim = 1;
      if (x.minimal === false) { x.typebar = true; x.cmdbar = x.cmdbar !== false; }        // who keeps the toolbar keeps the bars
      else if (UI_DEFAULT_MINIMAL()) {
        x.cmdbar = x.typebar = false;
        const g = x.docks.left.groups.find(g => g.panels.includes("tools"));
        if (g && g.panels.length > 1) { g.panels = g.panels.filter(p => p !== "tools"); if (g.active === "tools") g.active = g.panels[0]; x.closed.push("tools"); }
      }
    }
    ["buttonbar", "cmdbar", "hotbar", "typebar"].forEach(k => { if (typeof x[k] !== "boolean") x[k] = !UI_DEFAULT_MINIMAL(); });
    if (typeof x.minimal !== "boolean") {                // layouts saved before the minimal look: switch once
      x.minimal = UI_DEFAULT_MINIMAL();
      if (x.minimal) { x.hotbar = false; x.buttonbar = false; }
    }
    x.focus = !!x.focus;
    return x;
  } catch (e) { return DEFAULT_LAYOUT(); }
}
function saveLayout() {
  clearTimeout(saveT);
  saveT = setTimeout(() => {
    const body = JSON.stringify(L);
    try { localStorage.setItem("dt_layout", body); } catch (e) { }
    fetch("/api/ui_layout", { method: "POST", headers: { "Content-Type": "application/json" }, body }).catch(() => { });
  }, 300);
}
async function initLayout() {
  let x = null;
  try { const r = await fetch("/api/ui_layout"); x = await r.json(); } catch (e) { }
  if (!x || !x.v) { try { x = JSON.parse(localStorage.getItem("dt_layout") || "null"); } catch (e) { } }
  L = normalize(x);
  // every start begins in the clean, minimal view (menus + quick connect + sessions + terminals), like SuperPuTTY;
  // panels keep their places and come back from the menus. Settings / View can turn this off.
  const sm = typeof S === "undefined" || !S.settings || S.settings.start_minimal !== false;
  if (UI_DEFAULT_MINIMAL() && sm) {
    if (!L.minimal) Object.assign(L, { cmdbar: false, typebar: false }, L.own);
    L.minimal = true; L.hotbar = L.findOnly = false; L.buttonbar = false; L.focus = false;
    L.docks.right.hidden = true; L.docks.bottom.hidden = true;
    for (const pid of Object.keys(L.floating)) { L.closed.push(pid); delete L.floating[pid]; }
  }
  zTop = Math.max(60, ...Object.values(L.floating).map(f => +f.z || 0));
  renderLayout();
}

// ------------------------------------------------------------------ public API (used by app.js)
function panelVisible(pid) {
  if (L.focus && !L.floating[pid]) return false;
  const f = findPanel(pid);
  if (f.where === "float") return true;
  return f.where === "dock" && !L.docks[f.dock].hidden && f.group.active === pid;
}
function showPanel(pid, opt = {}) {
  if (!pid) return;
  if (!PANELS[pid]) return;
  if (pid === "agent" && !aiOn()) return aiOffHint();
  const f = findPanel(pid);
  if (f.where === "closed") {
    const dn = L.last[pid] || PANELS[pid].home;
    const d = L.docks[dn];
    d.hidden = false;
    if (d.groups.length) { d.groups[0].panels.push(pid); d.groups[0].active = pid; }
    else d.groups.push({ id: gid(), panels: [pid], active: pid, w: 1 });
    L.closed = L.closed.filter(x => x !== pid);
  } else if (f.where === "dock") { f.group.active = pid; L.docks[f.dock].hidden = false; }
  else if (f.where === "float") L.floating[pid].z = ++zTop;
  if (L.focus && f.where !== "float") L.focus = false;
  renderLayout(); saveLayout();
  if (!opt.silent) runHook(pid);
}
function hidePanel(pid) { detach(pid); L.closed.push(pid); renderLayout(); saveLayout(); }
function togglePanel(pid) { panelVisible(pid) ? hidePanel(pid) : showPanel(pid); }
function dockEmpty(dn) { return L.docks[dn].hidden || !L.docks[dn].groups.length; }
function movePanel(pid, target, opt = {}) {
  if (pid === "agent" && !aiOn()) return;
  // target: "left" | "right" | "bottom" (new pane at end, or as a tab when opt.tab) | "float" | {group: id}
  const wasActive = true;
  detach(pid);
  if (target === "float") {
    const r = lq("#main").getBoundingClientRect();
    const w = opt.w || 460, h = opt.h || 520;
    L.floating[pid] = { x: Math.max(8, Math.min((opt.x ?? r.left + r.width / 2 - w / 2), innerWidth - w - 8)),
      y: Math.max(48, Math.min((opt.y ?? r.top + 40), innerHeight - h - 30)), w, h, z: ++zTop };
  } else if (typeof target === "object" && target.group) {
    for (const d of Object.values(L.docks)) for (const g of d.groups) if (g.id === target.group) { g.panels.push(pid); g.active = pid; }
    if (findPanel(pid).where === "closed") L.closed = L.closed.filter(x => x !== pid), showPanel(pid);
  } else {
    const d = L.docks[target];
    d.hidden = false;
    if (opt.tab && d.groups.length) { d.groups[d.groups.length - 1].panels.push(pid); d.groups[d.groups.length - 1].active = pid; }
    else d.groups.push({ id: gid(), panels: [pid], active: pid, w: 1 });
  }
  L.focus = false;
  renderLayout(); saveLayout();
  if (wasActive) runHook(pid);
}
function resetLayout() {
  L = DEFAULT_LAYOUT();
  try { localStorage.removeItem("dt_layout"); } catch (e) { }
  fetch("/api/ui_layout", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reset: true }) }).catch(() => { });
  renderLayout();
  if (typeof toast === "function") toast("View reset to the default layout", "ok", "", 2500);
}
function toggleDock(dn) { L.docks[dn].hidden = !L.docks[dn].hidden; renderLayout(); saveLayout(); }
function toggleFocus() { L.focus = !L.focus; renderLayout(); saveLayout(); }
function toggleBar(k) { L[k] = !L[k]; renderLayout(); saveLayout(); }
/** Slim view: target and protocol cannot be seen, so they go back to the current terminal and SSH. */
function plainChoices() {
  const t = lq("#cmd-target"), p = lq("#qc-proto"), s = lq("#qc-save");
  if (L.minimal && t) { t.value = "active"; p.value = "ssh"; s.checked = false; }
}
function setUiMode(mode) {
  const was = L.minimal;
  L.minimal = mode === "minimal";
  if (!L.minimal && was) L.own = { cmdbar: L.cmdbar, typebar: L.typebar };          // what was on in the slim view comes back with it
  Object.assign(L, { findOnly: false, hotbar: !L.minimal, buttonbar: !L.minimal }, L.minimal ? { cmdbar: false, typebar: false, ...L.own } : { cmdbar: true, typebar: true });
  if (L.minimal) { L.docks.right.hidden = true; L.docks.bottom.hidden = true; }
  else { L.docks.right.hidden = false; L.docks.bottom.hidden = false; }
  renderLayout(); saveLayout();
  if (typeof toast === "function") toast(L.minimal ? "Slim view. The box at the top finds everything (Ctrl+Shift+P)" : "Toolbar shown. Ctrl+F1 or ▴ hides it", "ok", "", 3500);
}
function runHook(pid) { try { PANEL_HOOKS[pid] && PANEL_HOOKS[pid](); } catch (e) { console.error(e); } }
function fitTerms() { requestAnimationFrame(() => { try { S.tabs.forEach(fitTab); } catch (e) { } }); }

// ------------------------------------------------------------------ rendering
function panelEl(pid) { return document.getElementById(PANEL_EL[pid]); }
function renderLayout() {
  const store = lq("#panel-store");
  for (const pid of Object.keys(PANELS)) { const el = panelEl(pid); if (el) { el.classList.remove("shown"); store.append(el); } }
  const main = lq("#main");
  for (const dn of ["left", "right", "bottom"]) {
    const d = L.docks[dn], el = lq("#dock-" + dn), sp = lq(`.dsplit[data-dock="${dn}"]`);
    const visible = !L.focus && !d.hidden && d.groups.length;
    el.classList.toggle("hidden", !visible); sp.classList.toggle("hidden", !visible);
    el.innerHTML = "";
    if (!visible) continue;
    clampDock(dn);
    if (dn === "bottom") el.style.height = d.size + "px"; else el.style.width = d.size + "px";
    d.groups.forEach((g, i) => {
      if (i) { const gs = document.createElement("div"); gs.className = "gsplit " + (dn === "bottom" ? "gv" : "gh"); gs.dataset.dock = dn; gs.dataset.i = i; el.append(gs); }
      const ge = document.createElement("div");
      ge.className = "dgroup"; ge.dataset.gid = g.id; ge.style.flex = `${g.w} 1 0`;
      ge.innerHTML = `<div class="dtabs">${g.panels.map(p => `<button class="dtab ${p === g.active ? "active" : ""}" data-pid="${p}" data-side="${p}" title="${PANELS[p].full || PANELS[p].title} - drag to move, right-click for options">
          <span class="di">${icon(PANELS[p].svg)}</span><span class="dl">${PANELS[p].title}</span><span class="dx" title="Close panel">✕</span></button>`).join("")}
        <span class="dgrow"></span><button class="icon dmenu" title="Panel options: dock left / right / bottom, float, split, close">⋮</button></div><div class="dbody"></div>`;
      el.append(ge);
      const pe = panelEl(g.active);
      if (pe) { lq(".dbody", ge).append(pe); pe.classList.add("shown"); }
      const bar = lq(".dtabs", ge), on = lq(".dtab.active", ge); if (on && bar.scrollWidth > bar.clientWidth) bar.scrollLeft = on.offsetLeft - bar.offsetLeft - (bar.clientWidth - on.offsetWidth) / 2;
      glideFrom("dock-" + dn + i, on, g.active);
    });
  }
  // floating windows
  const fl = lq("#floats"); fl.innerHTML = "";
  for (const [pid, f] of Object.entries(L.floating)) {
    clampFloat(f);
    const w = document.createElement("div");
    w.className = "fwin"; w.dataset.pid = pid;
    Object.assign(w.style, { left: f.x + "px", top: f.y + "px", width: f.w + "px", height: f.h + "px", zIndex: f.z || 60 });
    w.innerHTML = `<div class="fhead" title="Drag to move; drop on a dock edge to dock it"><span class="di">${icon(PANELS[pid].svg)}</span> <b>${PANELS[pid].title}</b><span class="dgrow"></span>
      <button class="icon" data-fdock="left" title="Dock left">⇤</button><button class="icon" data-fdock="bottom" title="Dock bottom">⤓</button>
      <button class="icon" data-fdock="right" title="Dock right">⇥</button><button class="icon" data-fclose title="Close">✕</button></div><div class="dbody"></div><div class="fres" title="Resize"></div>`;
    fl.append(w);
    const pe = panelEl(pid); lq(".dbody", w).append(pe); pe.classList.add("shown");
  }
  lq("#buttonbar").classList.toggle("off", !L.buttonbar);
  plainChoices(); applyBars();
  const hb = lq("#hotbar"); if (hb) { hb.classList.toggle("hidden", !L.hotbar); hb.classList.toggle("find-only", !!L.findOnly); }
  main.classList.toggle("focus-mode", L.focus);
  document.documentElement.classList.toggle("ui-minimal", !!L.minimal);
  // toolbar toggle states
  lqa(".right-toggles .btn[data-panel]").forEach(b => b.classList.toggle("on", panelVisible(b.dataset.panel)));
  const fb = lq("#btn-focus"); fb && fb.classList.toggle("on", L.focus);
  if (typeof S !== "undefined") S.panel = Object.keys(PANELS).find(p => PANELS[p].home === "right" && panelVisible(p)) || null;
  fitTerms();
}
/** Command bar and format bar. Multi-tab always has the command bar. */
function applyBars() {
  lq("#cmdbar").classList.toggle("hidden", !L.cmdbar && !(typeof S !== "undefined" && S.multiTab));
  document.documentElement.classList.toggle("no-typebar", !L.typebar);
}
function clampDock(dn) {
  const d = L.docks[dn], r = lq("#main").getBoundingClientRect();
  const total = dn === "bottom" ? r.height : r.width;
  d.size = Math.round(Math.max(DOCK_MIN[dn], Math.min(d.size, Math.max(DOCK_MIN[dn], total * DOCK_MAX_FRAC[dn]))));
}
function clampFloat(f) {
  f.w = Math.max(260, Math.min(f.w, innerWidth - 16)); f.h = Math.max(160, Math.min(f.h, innerHeight - 60));
  f.x = Math.max(0, Math.min(f.x, innerWidth - 80)); f.y = Math.max(44, Math.min(f.y, innerHeight - 40));
}

// ------------------------------------------------------------------ interactions: splitters
function drag(e, onMove, onEnd, cursor) {
  e.preventDefault();
  let shield = null;   // created on first move so double-clicks still reach the element
  const mv = ev => {
    if (!shield) { shield = document.createElement("div"); shield.className = "drag-shield"; shield.style.cursor = cursor || "default"; document.body.append(shield); }
    onMove(ev);
  };
  const up = ev => { document.removeEventListener("pointermove", mv); document.removeEventListener("pointerup", up); shield && shield.remove(); onEnd && onEnd(ev); };
  document.addEventListener("pointermove", mv); document.addEventListener("pointerup", up);
}
document.addEventListener("pointerdown", e => {
  const sp = e.target.closest(".dsplit");
  if (sp) {   // dock size
    const dn = sp.dataset.dock, d = L.docks[dn], start = d.size, x0 = e.clientX, y0 = e.clientY;
    drag(e, ev => {
      d.size = dn === "left" ? start + (ev.clientX - x0) : dn === "right" ? start - (ev.clientX - x0) : start - (ev.clientY - y0);
      clampDock(dn);
      const el = lq("#dock-" + dn); if (dn === "bottom") el.style.height = d.size + "px"; else el.style.width = d.size + "px";
      fitTerms();
    }, () => saveLayout(), dn === "bottom" ? "row-resize" : "col-resize");
    return;
  }
  const gs = e.target.closest(".gsplit");
  if (gs) {   // split between two panes of one dock
    const d = L.docks[gs.dataset.dock], i = +gs.dataset.i, a = d.groups[i - 1], b = d.groups[i];
    const ea = gs.previousElementSibling, eb = gs.nextElementSibling, vert = gs.classList.contains("gv");
    const sa = vert ? ea.offsetWidth : ea.offsetHeight, sb = vert ? eb.offsetWidth : eb.offsetHeight, tw = a.w + b.w, p0 = vert ? e.clientX : e.clientY;
    drag(e, ev => {
      const dlt = (vert ? ev.clientX : ev.clientY) - p0, na = Math.max(60, Math.min(sa + sb - 60, sa + dlt));
      a.w = tw * na / (sa + sb); b.w = tw - a.w;
      ea.style.flex = `${a.w} 1 0`; eb.style.flex = `${b.w} 1 0`; fitTerms();
    }, () => saveLayout(), vert ? "col-resize" : "row-resize");
    return;
  }
  const fh = e.target.closest(".fhead");
  if (fh && !e.target.closest("button")) {   // move floating window (drop on a dock edge to dock it)
    const pid = fh.parentElement.dataset.pid, f = L.floating[pid], x0 = e.clientX - f.x, y0 = e.clientY - f.y, win = fh.parentElement;
    f.z = ++zTop; win.style.zIndex = f.z;
    let zone = null; const lean = tilt(win, 2.2);
    drag(e, ev => {
      lean.move(ev.clientX); f.x = ev.clientX - x0; f.y = ev.clientY - y0; clampFloat(f);
      win.style.left = f.x + "px"; win.style.top = f.y + "px";
      zone = dropZoneAt(ev.clientX, ev.clientY, true); showZones(zone);
    }, () => { lean.end(); hideZones(); if (zone && zone.kind !== "float") applyDrop(pid, zone); else saveLayout(); }, "grabbing");
    return;
  }
  const fr = e.target.closest(".fres");
  if (fr) {   // resize floating window
    const pid = fr.parentElement.dataset.pid, f = L.floating[pid], w0 = f.w, h0 = f.h, x0 = e.clientX, y0 = e.clientY, win = fr.parentElement;
    drag(e, ev => { f.w = w0 + ev.clientX - x0; f.h = h0 + ev.clientY - y0; clampFloat(f); win.style.width = f.w + "px"; win.style.height = f.h + "px"; },
      () => saveLayout(), "nwse-resize");
    return;
  }
  const tab = e.target.closest(".dtab");
  if (tab && e.button === 0 && !e.target.closest(".dx")) {   // drag a tab to re-dock / float
    const pid = tab.dataset.pid, x0 = e.clientX, y0 = e.clientY;
    let moving = false, zone = null, ghost = null, lean = null;
    drag(e, ev => {
      if (!moving && Math.hypot(ev.clientX - x0, ev.clientY - y0) < 7) return;
      if (!moving) { moving = true; ghost = document.createElement("div"); ghost.className = "dghost"; ghost.innerHTML = icon(PANELS[pid].svg) + PANELS[pid].title; document.body.append(ghost); lean = tilt(ghost); }
      ghost.style.left = ev.clientX + 12 + "px"; ghost.style.top = ev.clientY + 8 + "px"; lean.move(ev.clientX);
      zone = dropZoneAt(ev.clientX, ev.clientY); showZones(zone);
    }, ev => {
      ghost && ghost.remove(); hideZones();
      if (!moving) { showPanel(pid); return; }
      if (zone) applyDrop(pid, zone, ev);
    }, "grabbing");
  }
});
document.addEventListener("dblclick", e => {   // double-click a splitter: back to the default size
  const sp = e.target.closest(".dsplit");
  if (sp) { L.docks[sp.dataset.dock].size = DEFAULT_LAYOUT().docks[sp.dataset.dock].size; renderLayout(); saveLayout(); }
  const gs = e.target.closest(".gsplit");
  if (gs) { L.docks[gs.dataset.dock].groups.forEach(g => g.w = 1); renderLayout(); saveLayout(); }
});
document.addEventListener("click", e => {
  const x = e.target.closest(".dtab .dx"); if (x) { e.stopPropagation(); hidePanel(x.closest(".dtab").dataset.pid); return; }
  const m = e.target.closest(".dmenu"); if (m) { const g = m.closest(".dgroup"); panelMenu(e, lq(".dtab.active", g).dataset.pid); return; }
  const fd = e.target.closest("[data-fdock]"); if (fd) { movePanel(fd.closest(".fwin").dataset.pid, fd.dataset.fdock, { tab: true }); return; }
  const fc = e.target.closest("[data-fclose]"); if (fc) { hidePanel(fc.closest(".fwin").dataset.pid); return; }
  const fw = e.target.closest(".fwin"); if (fw) { const f = L.floating[fw.dataset.pid]; f.z = ++zTop; fw.style.zIndex = f.z; }
}, true);
document.addEventListener("contextmenu", e => { const t = e.target.closest(".dtab"); if (t) { e.preventDefault(); panelMenu(e, t.dataset.pid); } });
window.addEventListener("resize", () => { for (const dn of Object.keys(L.docks)) clampDock(dn); Object.values(L.floating).forEach(clampFloat); renderLayout(); });

// ------------------------------------------------------------------ drop zones
function dropZoneAt(x, y, fromFloat) {
  const m = lq("#main").getBoundingClientRect(), c = lq("#center").getBoundingClientRect(), E = 56;
  if (x < m.left || x > m.right || y < m.top || y > m.bottom) return { kind: "float", x, y };
  for (const g of lqa(".dgroup")) {
    const r = g.getBoundingClientRect();
    if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) {
      const h = lq(".dtabs", g).getBoundingClientRect();
      if (y <= h.bottom + 26) return { kind: "group", gid: g.dataset.gid, rect: r, label: "Add as tab" };
      const dn = g.closest(".dock").id.replace("dock-", "");
      return { kind: "dock", dock: dn, rect: r, label: `New pane in ${dn} dock` };
    }
  }
  if (x - m.left < E) return { kind: "dock", dock: "left", rect: { left: m.left, top: m.top, width: E * 2, height: m.height }, label: "Dock left" };
  if (m.right - x < E) return { kind: "dock", dock: "right", rect: { left: m.right - E * 2, top: m.top, width: E * 2, height: m.height }, label: "Dock right" };
  if (x > c.left && x < c.right && c.bottom - y < E * 1.6) return { kind: "dock", dock: "bottom", rect: { left: c.left, top: c.bottom - E * 2, width: c.width, height: E * 2 }, label: "Dock bottom" };
  return { kind: "float", x, y, label: fromFloat ? "" : "Float as window" };
}
function showZones(z) {
  let o = lq("#dropzone"); if (!o) { o = document.createElement("div"); o.id = "dropzone"; document.body.append(o); }
  if (!z || z.kind === "float") { o.style.display = z && z.label ? "flex" : "none"; if (z && z.label) Object.assign(o.style, { left: z.x - 90 + "px", top: z.y - 16 + "px", width: "180px", height: "32px" }); o.textContent = z ? z.label || "" : ""; return; }
  const r = z.rect;
  Object.assign(o.style, { display: "flex", left: r.left + "px", top: r.top + "px", width: r.width + "px", height: r.height + "px" });
  o.textContent = z.label;
}
function hideZones() { const o = lq("#dropzone"); if (o) o.style.display = "none"; }
function applyDrop(pid, z, ev) {
  if (z.kind === "group") movePanel(pid, { group: z.gid });
  else if (z.kind === "dock") movePanel(pid, z.dock);
  else movePanel(pid, "float", { x: (ev ? ev.clientX : z.x) - 200, y: (ev ? ev.clientY : z.y) - 16 });
}

// ------------------------------------------------------------------ menus
function panelMenu(e, pid) {
  const f = findPanel(pid);
  const items = [
    ["⇤ Dock left (new pane)", () => movePanel(pid, "left")], ["⇥ Dock right (new pane)", () => movePanel(pid, "right")],
    ["⤓ Dock bottom (new pane)", () => movePanel(pid, "bottom")],
    ["⇤ Add as tab on the left", () => movePanel(pid, "left", { tab: true })], ["⇥ Add as tab on the right", () => movePanel(pid, "right", { tab: true })],
    ["⧉ Float as window", () => movePanel(pid, "float")],
  ];
  if (f.where === "dock" && f.group.panels.length > 1) items.push(["◫ Split into its own pane", () => movePanel(pid, f.dock)]);
  items.push("-", ["✕ Close panel", () => hidePanel(pid)], ["⟲ Reset view (default layout)", resetLayout]);
  menu(e, items);
}
function viewMenu(e) {
  const chk = b => (b ? "☑ " : "☐ ");
  menu(e, [
    [(L.minimal ? "◉ " : "○ ") + "Slim view", () => setUiMode("minimal")], [(!L.minimal ? "◉ " : "○ ") + "Toolbar (all buttons)", () => setUiMode("full")],
    "-",
    ...panelList().map(([p, v]) => [chk(findPanel(p).where !== "closed") + v.icon + " " + v.title, () => findPanel(p).where === "closed" ? showPanel(p) : hidePanel(p)]),
    "-",
    [chk(!L.docks.left.hidden) + "Left dock", () => toggleDock("left")], [chk(!L.docks.right.hidden) + "Right dock", () => toggleDock("right")],
    [chk(!L.docks.bottom.hidden) + "Bottom dock", () => toggleDock("bottom")],
    [chk(L.hotbar) + "Hot-button toolbar", () => toggleBar("hotbar")], [chk(L.buttonbar) + "Button bar", () => toggleBar("buttonbar")], [chk(L.cmdbar) + "Command bar", () => toggleBar("cmdbar")],
    "-", ...[["tabs", "Tabs"], ["grid", "Grid   Ctrl+Shift+G"], ["split-v", "Split vertical"], ["split-h", "Split horizontal"]].map(([v, l]) => [(S.view === v ? "◉ " : "○ ") + l, () => setView(v)]),
    "-", [chk(L.focus) + "Focus terminals (hide all panels)   Ctrl+Shift+Z", toggleFocus],
    ["⟲ Reset view to default   Ctrl+Shift+0", resetLayout],
    "-", ["◐ Theme…", () => themeDlg()],
  ]);
}
