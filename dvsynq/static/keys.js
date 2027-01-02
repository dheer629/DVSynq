/* Keys for everything, the way Windows and Office do it:
   1. menus: every entry has an underlined letter   2. hovering: name, what it does, and its keys   3. Alt: a key on every visible button and field.
   menu() in app.js uses directKey() and underlineKeys(). */
"use strict";

// Direct shortcuts by command name. Menus, tooltips and the command palette all read them here.
const DIRECT_KEYS = {
  "Change Settings": "Ctrl+Shift+O", "Check tunnels": "Ctrl+Shift+U", "Duplicate": "Ctrl+Shift+D", "Duplicate session": "Ctrl+Shift+D", "Reconnect": "Ctrl+Shift+R",
  "Close": "Ctrl+W", "Screenshot": "Ctrl+Shift+J", "Copy": "Ctrl+Shift+C", "Paste": "Ctrl+Shift+V", "Select all": "Ctrl+A", "Find": "Ctrl+F", "Replace in copy": "Ctrl+H",
  "Explain selection with AI": "Ctrl+Shift+E", "Open SFTP": "Ctrl+Shift+8", "Record macro": "Ctrl+Shift+F9", "Stop macro recording": "Ctrl+Shift+F9",
  "Sessions": "Ctrl+Shift+1", "Snippets": "Ctrl+Shift+3", "Transfer": "Ctrl+Shift+8", "Health": "Ctrl+Shift+5", "Memory": "Ctrl+Shift+6", "Brain": "Ctrl+Shift+A", "Tunnels": "Ctrl+Shift+2", "Kubernetes": "Ctrl+Shift+4",
  "Memory (knowledge base, history)": "Ctrl+Shift+6", "Documents / MOPs": "Ctrl+Shift+7", "Knowledge base": "Ctrl+Shift+6", "Documents": "Ctrl+Shift+7", "SFTP": "Ctrl+Shift+8", "AI agent": "Ctrl+Shift+A",
  "Screenshots of all tabs": "Ctrl+Shift+F10", "All tabs": "Ctrl+Shift+F10", "Screenshot of the DVSynq window": "Ctrl+Shift+F11", "The whole DVSynq window": "Ctrl+Shift+F11",
  "Export output of terminals": "Ctrl+Shift+S", "Export output": "Ctrl+Shift+S", "Export terminal output": "Ctrl+Shift+S",
  "New session": "Ctrl+N", "Commands": "Ctrl+Shift+Q", "Last output as table or tree": "Ctrl+Shift+9", "Print": "Ctrl+P", "Full screen": "F11", "Reopen closed tab": "Ctrl+Shift+T", "Settings": "Ctrl+,", "Import sessions / restore configuration": "Ctrl+Shift+I", "Help": "F1", "Toggle MultiExec": "Ctrl+Shift+M", "Save tab output to file": "Ctrl+S",
  "View: grid": "Ctrl+Shift+G", "DevOps mode": "Ctrl+Shift+F12", "Slim view": "Ctrl+F1", "Toolbar (all buttons)": "Ctrl+F1", "Toolbar": "Ctrl+F1", "File transfer": "Ctrl+Shift+8", "Connect to a host": "Ctrl+T",
};
const PANEL_KEYS = ["sessions", "tunnels", "snippets", "kube", "pulse", "kb", "docs", "sftp"];   // Ctrl+Shift+1 … 8
const plainLabel = s => s.replace(/^[^\p{L}\p{N}]+/u, "").replace(/\s*\(\d+\)$/, "").replace(/…$/, "").trim();
const directKey = label => DIRECT_KEYS[plainLabel(label)] || "";

// One key per label: its first letter, else the first letter of another word, else any letter of it. When a short label finds all its
// letters taken, the others move to another letter of theirs. Only a label with no letter left gets a free one.
const KEY_POOL = "abcdefghijklmnopqrstuvwxyz0123456789";
function assignKeys(labels) {
  const wish = labels.map(raw => {
    const l = raw.toLowerCase(), num = l.match(/^\W*(\d)\s{2}/), words = [...l.matchAll(/(^|[^\p{L}\p{N}])([a-z0-9])/gu)].map(m => m[2]);
    return [...new Set([...(num ? [num[1]] : []), ...words, ...l].filter(c => KEY_POOL.includes(c)))];
  });
  const owner = new Map(), out = labels.map(() => "");
  const give = (n, tried) => {
    for (const c of wish[n]) if (!owner.has(c)) { owner.set(c, n); out[n] = c; return true; }
    for (const c of wish[n]) { if (tried.has(c)) continue; tried.add(c); if (give(owner.get(c), tried)) { owner.set(c, n); out[n] = c; return true; } }
    return false;
  };
  const left = labels.map((_, n) => n).filter(n => !give(n, new Set()));
  for (const n of left) { const c = [...KEY_POOL].find(x => !owner.has(x)) || ""; if (c) owner.set(c, n); out[n] = c; }
  return out;
}
function underlineKeys(items) {
  const labels = items.map(d => d.firstChild.textContent), keys = assignKeys(labels);
  items.forEach((d, n) => {
    const k = keys[n], s = d.firstChild, t = labels[n], u = document.createElement("u");
    if (!k) return;
    d.dataset.key = k;
    let at = [...t.matchAll(/[a-z0-9]/gi)].find(m => m[0].toLowerCase() === k && !/[\p{L}\p{N}]/u.test(t[m.index - 1] || " "))?.index;
    if (at === undefined) at = t.toLowerCase().indexOf(k);
    if (at < 0) { u.textContent = k.toUpperCase(); s.append(" (", u, ")"); return; }
    u.textContent = t[at]; s.replaceChildren(t.slice(0, at), u, t.slice(at + 1));
  });
}

// ---- Alt: a key on every visible button and field
const KeyTips = (() => {
  const AREAS = [["q", "#toolbar"], ["r", "#typebar"], ["b", "#hotbar"], ["m", "#multibar"], ["n", "#buttonbar"], ["c", "#cmdbar"], ["l", "#dock-left"], ["g", "#dock-right"], ["d", "#dock-bottom"], ["o", "#floats"],
    ["p", "#session-strip, #broadcast-stop, #empty"], ["x", "#status"]];
  const WHAT = "button,select,textarea,summary,input:not([type=hidden]),label.icon,label.btn,[data-mt]:not(.mtab),.swatch,[role=button],[role=tab],.ptab,.dtab";
  let tips = [], typed = "", armed = false;

  function seen(el) {                                         // visible, enabled, and not scrolled away or covered
    if (el.disabled || el.closest("[hidden],.hidden,.xterm")) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4 || r.bottom < 0 || r.right < 0 || r.top > innerHeight || r.left > innerWidth) return false;
    const hit = document.elementFromPoint(Math.min(innerWidth - 1, Math.max(0, r.left + r.width / 2)), Math.min(innerHeight - 1, Math.max(0, r.top + r.height / 2)));
    return !!hit && (el.contains(hit) || (hit.closest("label")?.contains(el) ?? false));
  }
  function nameOf(el) {
    if (el.matches("[data-close]")) return "x";
    const own = el.matches("select,textarea,input") ? "" : el.textContent.trim();
    const lab = el.id && $(`label[for="${CSS.escape(el.id)}"]`)?.textContent || el.closest("label")?.textContent || "";
    const title = el.title || el._title || "";
    return (/[a-z]{2}/i.test(own) ? own : title || el.getAttribute("aria-label") || lab || el.placeholder || (el.previousElementSibling?.matches("label") ? el.previousElementSibling.textContent : "") || own || el.name || el.id).trim();
  }
  function controls(root) {
    const all = $$(WHAT, root).filter(el => !(el.matches("button,[role=button]") && el.parentElement.closest("button")) && !el.closest(".tab") && !(el.matches("input") && el.closest("label.btn,label.icon")) && seen(el));
    return [...all.filter(e => e.id), ...all.filter(e => !e.id)];                    // fixed controls first: their keys stay the same
  }
  function codes(list, prefix) {
    const names = list.map(nameOf);
    if (list.length <= KEY_POOL.length) return assignKeys(names).map(k => prefix + k);
    const groups = new Map();                                    // many controls: two characters each
    names.forEach((n, i) => { const c = (n.toLowerCase().match(/[a-z0-9]/) || ["z"])[0]; (groups.get(c) || groups.set(c, []).get(c)).push(i); });
    const out = [], spare = [];
    for (const [c, ids] of groups) { assignKeys(ids.slice(0, 36).map(i => names[i].slice(1))).forEach((k, n) => { out[ids[n]] = prefix + c + k; }); spare.push(...ids.slice(36)); }
    const free = [...KEY_POOL].filter(c => !groups.has(c));
    spare.forEach((i, n) => { const c = free[Math.floor(n / 36)]; out[i] = c ? prefix + c + KEY_POOL[n % 36] : ""; });
    return out;
  }
  // [{el, code, run}] for what can be used now: the front dialog, or the whole window
  function collect() {
    const dlg = $$("#modal-root .overlay").at(-1), out = [];
    const add = (root, prefix) => { const list = controls(root), c = codes(list, prefix); list.forEach((el, i) => c[i] && out.push({ el, code: c[i] })); };
    if (dlg) { add(dlg, ""); return out; }
    for (const b of $$("#menubar [data-menu]")) if (seen(b)) out.push({ el: b, code: b.title.slice(-1).toLowerCase() || b._title?.slice(-1).toLowerCase(), run: () => openMenu(b.dataset.menu) });
    $$("#tabbar .tab").slice(0, 9).forEach((el, i) => seen(el) && S.order[i] && out.push({ el, code: String(i + 1), run: () => activate(S.order[i]) }));
    for (const [p, sel] of AREAS) {
      const list = $$(sel).flatMap(controls).filter(el => !el.closest("#menubar")), c = codes(list, p);
      list.forEach((el, i) => c[i] && out.push({ el, code: c[i] }));
    }
    return out;
  }
  function press(t) {
    if (t.run) return t.run();
    const el = t.el, r = el.getBoundingClientRect();
    if (el.matches("textarea,select,input:not([type=checkbox]):not([type=radio]):not([type=button]):not([type=submit]):not([type=file]):not([type=color])")) {
      el.focus(); el.select?.();
      if (el.matches("select")) try { el.showPicker(); } catch (e) { /* the list opens with Alt+Down */ }
      return;
    }
    if (el.matches("input,.mf button,.modal button")) el.focus();
    el.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, view: window, clientX: r.left, clientY: r.bottom + 2 }));
  }
  function draw() {
    let box = $("#keytips");
    if (!box) { box = document.createElement("div"); box.id = "keytips"; box.setAttribute("aria-hidden", "true"); document.body.append(box); }
    box.replaceChildren(...tips.filter(t => t.code.startsWith(typed)).map(t => {
      const r = t.el.getBoundingClientRect(), b = document.createElement("kbd");
      b.textContent = t.code.slice(typed.length).toUpperCase(); b.dataset.code = t.code;
      const small = t.el.matches("input[type=checkbox],input[type=radio]"), wide = r.width > 160;
      b.style.left = Math.max(1, Math.min(innerWidth - 26, small ? r.left - 3 - 9 * b.textContent.length : wide ? r.left + 6 : r.left + r.width / 2 - 5 * b.textContent.length)) + "px";
      b.style.top = Math.max(1, Math.min(innerHeight - 17, small ? r.top - 3 : r.bottom - 9)) + "px";
      return b;
    }));
  }
  function show() { Tip.hide(); $("#ctxmenu").classList.add("hidden"); tips = collect(); typed = ""; draw(); }
  function hide() { tips = []; typed = ""; $("#keytips")?.replaceChildren(); }
  const active = () => tips.length > 0;

  // on window, before every other handler: a key that chooses a button must never reach the shell
  window.addEventListener("keydown", e => {
    if (e.key === "Alt") { if (!e.repeat) armed = !e.ctrlKey && !e.shiftKey && !e.metaKey; return; }
    armed = false;
    if (!active() || ["Shift", "Control", "Meta", "AltGraph", "CapsLock"].includes(e.key)) return;
    const take = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    if (e.key === "F10") { take(); return hide(); }
    if (e.key === "Escape" || e.key === "Backspace") { take(); if (typed) { typed = typed.slice(0, -1); draw(); } else hide(); return; }
    if (e.key.length !== 1 || e.ctrlKey || e.altKey || e.metaKey) return hide();                  // another shortcut: let it work
    const next = typed + e.key.toLowerCase(), left = tips.filter(t => t.code.startsWith(next));
    if (!left.length) { if (typed) take(); else hide(); return; }                          // no such key: normal typing goes on
    take();
    if (left.length === 1 && left[0].code === next) { const t = left[0]; hide(); press(t); } else { typed = next; draw(); }
  }, true);
  window.addEventListener("keyup", e => {
    if (e.key !== "Alt" || !armed) return;
    armed = false; e.preventDefault();
    if (!$("#ctxmenu").classList.contains("hidden")) { $("#ctxmenu").classList.add("hidden"); return; }
    active() ? hide() : show();
  }, true);
  for (const ev of ["mousedown", "wheel", "resize", "blur"]) window.addEventListener(ev, () => { armed = false; if (active()) hide(); }, { capture: true, passive: true });
  return { show, hide, active, collect, nameOf, codeOf: el => collect().find(t => t.el === el)?.code || "" };
})();

// ---- hovering: name, what it does, and its keys
const Tip = (() => {
  let el = null, timer = 0, last = 0;
  const box = document.createElement("div"); box.id = "tip"; box.setAttribute("role", "tooltip"); box.hidden = true; document.body.append(box);
  const KEYS_RX = /\s*\((?=[^)]*(?:Ctrl|Alt|Shift|Enter|Esc|Backspace|\bDel\b|\bF\d))([^)]*)\)\s*$/;
  function hide() {
    clearTimeout(timer);
    if (!box.hidden) last = Date.now();
    box.hidden = true;
    if (el?._title) { if (!el.title) el.title = el._title; delete el._title; }
    el = null;
  }
  function show() {
    if (!el?.isConnected) return hide();
    const full = el._title || hintFor(el), m = full.match(KEYS_RX), about = (m ? full.slice(0, m.index) : full).trim();
    const own = el.matches("select,input,textarea") ? "" : el.textContent.trim().replace(/\s+/g, " ");
    const entry = el.parentElement?.id === "ctxmenu", menuKey = /^Alt\+\w$/.test(full), direct = menuKey ? full : el.matches("[data-close]") ? "Esc" : m ? m[1].trim() : entry ? "" : directKey(own);
    const code = entry || menuKey || el.closest("#tabbar .tab") ? "" : KeyTips.codeOf(el), text = menuKey ? own + " menu" : el.matches("[data-close]") ? "Close" : about || (own ? (own.length < 60 ? own : "") : KeyTips.nameOf(el).slice(0, 80));
    if (!text || (!full && !direct && !code)) return hide();
    const p = document.createElement("div"); p.className = "tip-t"; p.textContent = text; box.replaceChildren(p);
    if (direct || code) {
      const k = document.createElement("div"); k.className = "tip-k";
      const chip = s => { const b = document.createElement("kbd"); b.textContent = s; return b; };
      if (direct) k.append(chip(direct));
      if (direct && code) k.append(" or ");
      if (code) k.append(chip("Alt"), " then ", ...[...code.toUpperCase()].flatMap(c => [chip(c), " "]));
      box.append(k);
    }
    box.hidden = false;
    const r = el.getBoundingClientRect(), w = box.offsetWidth, h = box.offsetHeight;
    const at = (x, y) => { box.style.left = Math.max(4, Math.min(innerWidth - w - 4, x)) + "px"; box.style.top = Math.max(4, Math.min(innerHeight - h - 4, y)) + "px"; };
    const win = el.closest(".modal")?.getBoundingClientRect(), fits = x => x + w + 4 < innerWidth;
    if (entry) return at(fits(r.right + 8) ? r.right + 8 : r.left - w - 8, r.top);              // beside the menu
    if (win && el.matches("input,select,textarea")) {                                              // beside the window or the field, so that the next option stays readable
      if (fits(win.right + 6)) return at(win.right + 6, r.top);
      const next = document.elementFromPoint(Math.min(innerWidth - 2, r.right + 24), r.top + r.height / 2);
      if (fits(r.right + 8) && !next?.closest("button,input,select,label") && !el.matches("[type=checkbox],[type=radio]")) return at(r.right + 8, r.top);
    }
    box.style.left = Math.max(4, Math.min(innerWidth - w - 4, r.left)) + "px";
    box.style.top = (r.bottom + h + 8 < innerHeight ? r.bottom + 6 : Math.max(4, r.top - h - 6)) + "px";
  }
  const take = () => { if (el.title) { el._title = el.title; el.removeAttribute("title"); } };             // no second, grey tooltip from the browser
  /** Shift+F1, "What's this?" of Windows: the help of the control that has the focus. */
  function focused() {
    const a = document.activeElement; if (!a || a === document.body || a.closest(".xterm")) return false;
    hide(); el = a; take(); show(); return !box.hidden;
  }
  window.addEventListener("keydown", e => {
    if (e.key !== "F1" || !e.shiftKey || e.ctrlKey || e.altKey || document.activeElement?.closest(".xterm")) return;
    e.preventDefault(); e.stopImmediatePropagation(); if (!focused()) toast("There is no help for this. Press F1 for the Help window", "ok", "", 2500);
  }, true);
  document.addEventListener("mouseover", e => {
    if (S.settings?.hover_help === false) return hide();
    let t = e.target.closest?.("[title],button,select,input,textarea,summary,.btn,.icon,[data-mt]:not(.mtab),#ctxmenu > div");
    if (!t || t.matches(".overlay *") && !t.title && !t._title && !hintFor(t)) t = hintTarget(e.target) || t;      // the words beside a field explain it too
    if (t === el || (t && el && t.contains(el) && !t.title)) return;
    hide();
    if (!t || t.closest(".xterm,#keytips") || KeyTips.active()) return;
    el = t;
    take();
    timer = setTimeout(show, Date.now() - last < 400 ? 60 : 450);
  });
  document.addEventListener("mouseleave", hide);
  for (const ev of ["mousedown", "keydown", "wheel", "blur"]) window.addEventListener(ev, () => { if (el) { clearTimeout(timer); if (!box.hidden) { box.hidden = true; last = Date.now(); } } }, { capture: true, passive: true });
  return { hide };
})();

// ---- shortcuts that were missing
const recordMacro = t => t.info.recording ? tabAction(t.id, "record_stop", { name: prompt("Macro name", "macro-" + Date.now() % 100000) || "" }) : tabAction(t.id, "record_start");
window.addEventListener("keydown", e => {
  if (!e.ctrlKey || e.altKey || e.metaKey || e.isComposing || $("#modal-root .overlay")) return;
  const run = f => { e.preventDefault(); e.stopImmediatePropagation(); f(); }, t = S.tabs.get(S.active);
  if (e.shiftKey) {
    const n = /^Digit[1-8]$/.test(e.code) ? +e.code.slice(5) : 0;
    if (n) return run(() => togglePanel(PANEL_KEYS[n - 1]));
    const f = { F9: () => t ? recordMacro(t) : toast("Open a session first", "warn"), F10: () => shoot("all"), F11: () => shoot("window") }[e.key];
    if (f) return run(f);
    if (e.key.toLowerCase() === "r" && t) return run(() => { if (t.info.status !== "connected" || confirm(`Reconnect ${t.info.title}? The current connection ends.`)) tabAction(t.id, "reconnect"); });
    return;
  }
}, true);
