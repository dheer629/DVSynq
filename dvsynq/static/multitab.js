/* DVSynq multi-tab command mode + tab colours.
   Multi-tab (Ctrl+Shift+B): pick target tabs with colour chips / site folder / All / None / Invert, then
     Type    - Enter types the command into every selected terminal (dangerous commands ask first)
     Collect - Enter runs it on every selected tab in parallel, in its terminal -> Multi-run panel, side by side, diffs highlighted
     #...    - DVSynq Brain writes/runs the command on the selected tabs (run_on_many) and compares the results.  */
"use strict";

S.multiTab = false;
S.multiMode = (() => { try { return localStorage.getItem("dvs-multimode") || "type"; } catch (e) { return "type"; } })();
const TAB_COLOURS = ["#00E5FF", "#A855F7", "#2EE59D", "#FFB020", "#FF5D7A", "#3B82F6", "#F472B6", "#A3E635",
  "#FB923C", "#22D3EE", "#C084FC", "#FACC15", "#14B8A6", "#F87171", "#818CF8", "#4ADE80"];

function connectedTabs() { return S.order.filter(id => S.tabs.get(id).info.status === "connected"); }
function setMultiTab(on) {
  S.multiTab = !!on; S.barForMirror = false;
  $("#multibar").hidden = !S.multiTab;
  $("#btn-multitab").classList.toggle("on", S.multiTab);
  applyBars();                                                                      // multi-tab needs the command bar
  requestAnimationFrame(() => S.tabs.forEach(fitTab));
  document.body.classList.toggle("multitab", S.multiTab);
  if (S.multiTab && !selectedTabs().length) { const a = S.active; if (a && S.tabs.has(a)) S.tabs.get(a).sel = true; }
  renderTabbar(); renderMultibar(); sendUI();
  if (S.multiTab) $("#cmd-input").focus();
}
function setMultiMode(m) {
  S.multiMode = m === "collect" ? "collect" : "type";
  try { localStorage.setItem("dvs-multimode", S.multiMode); } catch (e) { }
  renderMultibar();
}
function renderMultibar() {
  const chips = $("#mt-chips"); if (!chips) return;
  $$("#mt-mode button").forEach(b => b.classList.toggle("on", b.dataset.m === "mirror" ? S.multiexec : b.dataset.m === S.multiMode));
  chips.innerHTML = S.order.map(id => {
    const t = S.tabs.get(id), i = t.info, c = i.color || "var(--mut)";
    return `<button type="button" class="mt-chip ${t.sel ? "on" : ""} ${i.status !== "connected" ? "off" : ""}" data-tid="${id}" style="--tc:${esc(c)}" title="${esc(i.title)} - ${esc(i.username ? i.username + "@" : "")}${esc(i.host || "")} [${esc(i.status)}]">${esc(i.title)}</button>`;
  }).join("") || `<span class="muted small">no tabs open</span>`;
  const sel = selectedTabs().filter(id => S.tabs.get(id).info.status === "connected");
  $("#mt-count").textContent = `${sel.length} of ${connectedTabs().length} selected`;
  const leaf = S.order.map(id => (S.state.sessions.sessions.find(x => x.id === S.tabs.get(id).info.session_id) || {}).folder).filter(Boolean);
  const folders = [...new Set(leaf.flatMap(f => f.split("/").map((_, k, a) => a.slice(0, k + 1).join("/"))))].sort();   // PROD, PROD/ALPHA, ...
  const fs = $("#mt-folder"), cur = fs.value;
  fs.innerHTML = `<option value="">Site folder…</option>` + folders.map(f => `<option ${f === cur ? "selected" : ""}>${esc(f)}</option>`).join("");
  const inp = $("#cmd-input");
  inp.placeholder = S.multiTab
    ? (S.multiMode === "collect" ? `Collect: Enter runs on ${sel.length} tab(s) in parallel, results side by side.${aiOn() ? "  # = ask Brain to do it on these tabs" : ""}`
      : `Type: Enter types into ${sel.length} tab(s).${aiOn() ? "  # = ask Brain to run and compare on these tabs" : ""}`)
    : "Command bar - Enter sends to target." + (aiOn() ? "  Start with # to ask AI for a command." : "");
  renderDestinations();
}
function renderDestinations() {
  const mode = $("#cmd-target");
  mode.hidden = S.multiTab;
  const ids = targets(S.multiTab ? "selected" : mode.value);
  const names = list => list.map(id => S.tabs.get(id).info.title).join(", ");
  const dot = $("#cmd-tabdot");
  dot.textContent = ids.length === 1 ? names(ids) : ids.length ? ids.length + " targets" : "No target";
  dot.title = names(ids) || "Select a connected terminal";
  dot.classList.toggle("many", ids.length > 1);
  dot.classList.toggle("none", !ids.length);
  const stop = $("#broadcast-stop");
  stop.hidden = !S.multiexec;
  if (S.multiexec) {
    if (!mirrorValid()) {
      setMultiExec(false);
      return toast("MultiExec stopped. Check the recipients before enabling again.", "warn");
    }
    const live = S.mirror.ids;
    stop.textContent = "Turn off MultiExec · Keyboard → " + live.length + "   ·   " + names(live);
    stop.title = "Stop typing into multiple terminals — " + names(live);
  }
}
$("#cmd-target").onchange = renderDestinations;
$("#broadcast-stop").onclick = () => setMultiExec(false);
$("#btn-multitab").onclick = () => setMultiTab(!S.multiTab);
$("#mt-mode").addEventListener("click", e => { const b = e.target.closest("[data-m]"); if (b) b.dataset.m === "mirror" ? mirrorKeys() : setMultiMode(b.dataset.m); });
$("#mt-chips").addEventListener("click", e => {
  const b = e.target.closest("[data-tid]"); if (!b) return;
  const t = S.tabs.get(b.dataset.tid); if (!t) return;
  if (e.altKey) { activate(t.id); return; }
  t.sel = !t.sel; renderTabbar(); renderMultibar(); sendUI();
});
$("#mt-all").onclick = () => { connectedTabs().forEach(id => S.tabs.get(id).sel = true); renderTabbar(); renderMultibar(); sendUI(); };
$("#mt-none").onclick = () => { S.order.forEach(id => S.tabs.get(id).sel = false); renderTabbar(); renderMultibar(); sendUI(); };
$("#mt-inv").onclick = () => { S.order.forEach(id => { const t = S.tabs.get(id); t.sel = !t.sel && t.info.status === "connected"; }); renderTabbar(); renderMultibar(); sendUI(); };
$("#mt-folder").onchange = e => {
  const f = e.target.value; if (!f) return;
  for (const id of S.order) {
    const t = S.tabs.get(id), s = S.state.sessions.sessions.find(x => x.id === t.info.session_id);
    t.sel = !!s && (s.folder === f || (s.folder || "").startsWith(f + "/")) && t.info.status === "connected";
  }
  renderTabbar(); renderMultibar(); sendUI();
};

async function confirmDanger(cmd, targets) {
  const c = await post("/api/classify", { command: cmd });
  if (c.risk !== "dangerous") return true;
  return new Promise(res => {
    modal("⚠ Dangerous command on several tabs", `<p>You are about to run on <b>${targets.length}</b> tab(s):</p>
      <pre class="out" data-risk>${esc(cmd)}</pre><ul>${(c.impact || []).map(x => `<li class="fail-t">${esc(x)}</li>`).join("")}</ul>
      <p>${targets.map(id => `<span class="mt-chip on" style="--tc:${esc(S.tabs.get(id).info.color || "var(--mut)")}">${esc(S.tabs.get(id).info.title)}</span>`).join(" ")}</p>`,
      [["Cancel", "", async () => { res(false); return true; }], ["Run on all of them", "danger", async () => { res(true); return true; }]],
      { onclose: () => res(false) });
  });
}
const multiSend = guard(async cmd => {
  const r0 = captureRoute(selectedTabs());
  if (!r0) return;
  const {ids, connections} = r0, mode = S.multiMode, enter = $("#cmd-enter").checked;
  if (!(await confirmDanger(cmd, ids)) || !routeValid(r0) || !S.multiTab || mode !== S.multiMode ||
      selectedTabs().join() !== ids.join() || !reviewRoute(r0, "Send " + mode + " command"))
    return toast("Cancelled. Verify the selected terminals.", "warn");
  if ($("#cmd-input").value !== cmd) return toast("Draft changed. Review before sending.", "warn");
  $("#cmd-input").value = "";
  S.draftDestination = null;
  if (mode === "type") {
    sendRoute(r0, cmd + (enter ? "\r" : ""), "multitab");
    return;
  }
  showPanel("multirun");
  $("#mr-cmd").textContent = `$ ${cmd}   ·   running on ${ids.length} tab(s)…`;
  $("#mr-grid").innerHTML = ids.map(id => { const i = S.tabs.get(id).info; return `<div class="mr-card" style="--tc:${esc(i.color || "var(--mut)")}"><div class="mr-h"><b>${esc(i.title)}</b><span class="spinner"></span></div></div>`; }).join("");
  try { showMultirun(await post("/api/multirun", { tabs: ids, connections, command: cmd, confirmed: true })); }
  catch (e) {
    $("#mr-cmd").textContent = `$ ${cmd}   ·   did not run: ${e.message}`;
    $$("#mr-grid .spinner").forEach(x => x.remove());
    throw e;
  }
});
function multiAsk(q) {
  const ids = selectedTabs().filter(id => S.tabs.get(id).info.status === "connected");
  if (!ids.length) return toast("Multi-tab: tick at least one connected tab", "warn");
  const names = ids.map(id => `"${S.tabs.get(id).info.title}" (id ${id})`).join(", ");
  askAgent(`Multi-tab request for tabs ${names}: ${q}\nUse run_on_many with tabs=[${ids.map(x => `"${x}"`).join(", ")}] (literal commands, read-only unless I asked for a change), then compare the results per tab in a table and point out every difference.`);
}

// ---- Multi-run results panel
let MR = null;
function showMultirun(r) {
  if (!r || !r.results) return;
  MR = r;
  if (!panelVisible("multirun")) showPanel("multirun");
  const base = (r.results.find(x => !x.error) || {}).stdout || "";
  const baseSet = new Set(base.split("\n"));
  const diffOnly = $("#mr-diff").checked;
  const pill = $("#mr-pill");
  const bad = r.results.filter(x => x.error || (x.exit_code !== 0 && x.exit_code !== null)).length;
  pill.className = "pill " + (bad ? "crit" : r.identical ? "ok" : "warn");
  pill.textContent = bad ? `${bad} failed` : r.identical ? "identical on all tabs" : "outputs differ";
  $("#mr-cmd").textContent = `$ ${r.command}   ·   ${r.results.length} tab(s)${r.source === "agent" ? "   ·   run by DVSynq Brain" : ""}`;
  $("#mr-grid").innerHTML = r.results.map((x, k) => {
    const lines = (x.stdout || "").replace(/\n$/, "").split("\n");
    const body = lines.map(l => { const d = k > 0 && !baseSet.has(l); return diffOnly && !d && k > 0 ? "" : `<div class="${d ? "dl" : ""}">${esc(l) || "&nbsp;"}</div>`; }).join("");
    const ok = !x.error && (x.exit_code === 0);
    return `<div class="mr-card" style="--tc:${esc(x.color || "var(--mut)")}" data-tid="${esc(x.id)}">
      <div class="mr-h"><b title="${esc(x.host)}">${esc(x.title)}</b><span class="pill ${ok ? "ok" : "crit"}">${x.error ? "error" : "exit " + (x.exit_code ?? "?")}</span><span class="muted small">${x.seconds}s</span></div>
      <div class="mr-out">${body}${x.stderr ? `<div class="err">${esc(x.stderr)}</div>` : ""}</div></div>`;
  }).join("");
}
$("#mr-diff").onchange = () => MR && showMultirun(MR);
$("#mr-grid").addEventListener("dblclick", e => { const c = e.target.closest("[data-tid]"); if (c && S.tabs.get(c.dataset.tid)) activate(c.dataset.tid); });
const mrText = () => MR ? MR.results.map(x => `===== ${x.title} (${x.host}) exit ${x.exit_code ?? "?"} =====\n$ ${MR.command}\n${x.stdout || ""}${x.stderr ? "\n[stderr]\n" + x.stderr : ""}`).join("\n\n") : "";
$("#mr-copy").onclick = async () => { await clipWrite(mrText()).catch(() => { }); toast("Copied", "ok", "", 1500); };
$("#mr-save").onclick = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([mrText()], { type: "text/plain" })); a.download = `multirun_${Date.now()}.txt`; a.click(); };
$("#mr-ai").onclick = () => { if (!MR) return; askAgent(`Compare these results of \`${MR.command}\` across ${MR.results.length} tabs; list every difference per tab, say which tab looks wrong and why, and give literal fix commands:\n\`\`\`\n${mrText().slice(0, 12000)}\n\`\`\``); };

// ---- colour picker for a tab
function colourPicker(t) {
  const m = modal(`Tab colour – ${esc(t.info.title)}`, `<div class="cp-grid">${TAB_COLOURS.map(c => `<button type="button" class="cp" data-c="${c}" style="background:${c}" title="${c}"></button>`).join("")}</div>
    <div class="row" style="margin-top:10px;gap:8px"><label>Custom</label><input type="color" id="cp-custom" value="${esc(t.info.color || "#00E5FF")}">
    <button class="btn small" id="cp-auto" type="button">Auto (next free colour)</button><button class="btn small" id="cp-none" type="button">No colour</button></div>`);
  const set = async c => { await tabAction(t.id, "color", { color: c }); m.close(); };
  m.el.addEventListener("click", e => { const b = e.target.closest("[data-c]"); if (b) set(b.dataset.c); });
  $("#cp-custom", m.el).onchange = e => set(e.target.value);
  $("#cp-auto", m.el).onclick = () => set("auto");
  $("#cp-none", m.el).onclick = () => set("");
}

Object.assign(PANEL_HOOKS, { multirun: () => MR && showMultirun(MR) });
setMultiTab(false);

// Keep the open-tab index independent of saved sessions and terminal contents.
function updateTabCount() {
  const unread = S.order.filter(id => S.tabs.get(id).activity).length;
  $("#tab-finder").textContent = "Tabs " + S.order.length + (unread ? " · " + unread + " new" : "") + " ▾";
  $("#tab-finder").classList.toggle("unread", !!unread);
  $("#tab-finder").classList.toggle("many", S.order.length > 6);
  document.body.classList.toggle("has-sel", S.order.some(id => S.tabs.get(id).sel));
  $("#tab-results")?.dispatchEvent(new Event("refresh"));
}
$("#tab-finder").onclick = findTerminal;
function findTerminal() {
  if ($("#modal-root .overlay")) return;
  const prior = document.activeElement;
  const dlg = modal("Switch terminal", `
    <input id="tab-query" aria-label="Find a terminal" placeholder="Search name, host, protocol, status, selected or new" autocomplete="off">
    <div id="tab-results" aria-label="Open terminals"></div>`, [], {onclose: () => prior?.focus()});
  const input = $("#tab-query"), list = $("#tab-results");
  function draw() {
    const focus = document.activeElement.closest("#tab-results button")?.dataset.id;
    const q = input.value.toLowerCase().trim().split(/\s+/);
    list.replaceChildren();
    S.order.forEach((id, index) => {
      const t = S.tabs.get(id), i = t.info;
      const tags = [id === S.active && "Current", t.sel && "Selected", t.activity && "New", i.recording && "Recording"].filter(Boolean);
      const detail = [i.protocol, i.username, i.host, i.status, ...tags].filter(Boolean).join(" · ");
      const haystack = [index+1, i.title, detail].join(" ").toLowerCase();
      if (!q.every(word => haystack.includes(word))) return;
      const b = document.createElement("button");
      b.dataset.id = id;
      b.setAttribute("aria-current", String(id === S.active));
      b.innerHTML = '<strong>' + (index+1) + ' ' + esc(i.title) + '</strong><small>' + esc(detail) + '</small>';
      b.onclick = () => { if (S.tabs.has(id)) { dlg.close(); activate(id); revealCurrent(); } };
      list.append(b);
      if (id === focus) b.focus({preventScroll:true});
    });
    if (!list.childElementCount) list.textContent = "No matching terminals";
    if (focus && !list.contains(document.activeElement)) input.focus();
  }
  input.oninput = draw;
  list.addEventListener("refresh", draw);
  dlg.el.addEventListener("keydown", e => {
    if (e.key === "Enter" && e.target === input) { e.preventDefault(); list.querySelector("button")?.click(); }
    if (!["ArrowDown","ArrowUp"].includes(e.key)) return;
    e.preventDefault();
    const rows = [input, ...list.querySelectorAll("button")];
    rows[(rows.indexOf(e.target) + (e.key === "ArrowDown" ? 1 : -1) + rows.length) % rows.length].focus();
  });
  draw();
  input.focus();
}
