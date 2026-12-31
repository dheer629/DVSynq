/* File transfer - WinSCP-style dual pane: Local (this PC) | Remote (the tab's host).
   Click selects (Ctrl/Shift for many), double-click opens a folder or transfers a file to the other side,
   drag & drop between panes (files and folders, recursive), drop files from Windows Explorer onto either pane,
   drag remote files out to Explorer/desktop, Upload -> / <- Download buttons, Ctrl+C and Ctrl+V between the panes (winkeys.js). */
"use strict";

S.xsel = { local: new Set(), remote: new Set() };
S.local = (() => { try { return { path: localStorage.getItem("dvs-local-path") || "" }; } catch (e) { return { path: "" }; } })();
S.local.entries = [];
let xfLastClick = { local: null, remote: null };
const XF_MIME = "application/x-dvsynq-files";

// ------------------------------------------------------------------ local pane
let localAsk = 0, localWant = null;                    // only the answer to the latest question is shown: a slow folder never replaces a newer one
async function renderLocal(path) {
  const box = $("#lc-list"), ask = ++localAsk;
  localWant = path ?? localWant ?? S.local.path;
  try {
    const d = await api("/api/local/list?path=" + encodeURIComponent(localWant));
    if (ask !== localAsk) return;
    localWant = null;
    S.local.path = d.path; S.local.parent = d.parent; S.local.entries = d.entries; S.local.sep = d.sep || "\\";
    try { localStorage.setItem("dvs-local-path", d.path); } catch (e) { }
    showLocalPath(d.path || "This PC");
    const pl = $("#lc-places");
    pl.innerHTML = `<option value="">Places…</option>` + Object.entries(d.places || {}).map(([k, v]) => `<option value="${esc(v)}">${esc(k)}</option>`).join("")
      + (d.drives && d.drives.length > 1 ? (d.drives || []).map(x => `<option value="${esc(x)}">💽 ${esc(x)}</option>`).join("") : "");
    S.xsel.local = new Set([...S.xsel.local].filter(n => d.entries.some(e => e.name === n)));
    box.innerHTML = `<table class="ftable">${d.entries.map(f => `<tr data-n="${esc(f.name)}" data-d="${f.dir ? 1 : 0}" draggable="true" class="${S.xsel.local.has(f.name) ? "sel" : ""}">
      <td class="n">${icon(f.drive ? "drive" : f.dir ? "folder" : "file")} ${esc(f.name)}</td><td>${f.dir ? "" : xfSize(f.size)}</td><td class="muted">${f.mtime ? new Date(f.mtime * 1000).toLocaleString() : ""}</td>
      <td class="acts">${f.drive ? "" : `<button data-la="ren" title="Rename (F2)">✏</button><button data-la="del" title="Delete (Del)">🗑</button>`}</td></tr>`).join("")}</table>`;
    xfStatus();
  } catch (e) { if (ask !== localAsk) return; localWant = null; box.innerHTML = `<p class="fail-t" style="padding:10px">${esc(e.message)}</p>`; }
}
const xfSize = n => n > 1073741824 ? (n / 1073741824).toFixed(1) + "G" : n > 1048576 ? (n / 1048576).toFixed(1) + "M" : n > 1024 ? (n / 1024).toFixed(0) + "K" : String(n);
const ljoin = n => !S.local.path ? n : S.local.path.replace(/[\\/]+$/, "") + (S.local.sep || "\\") + n;
function xfStatus() {
  const ls = S.xsel.local.size, rs = S.xsel.remote.size;
  $("#lc-status").textContent = `${S.local.entries.length} items${ls ? ` · ${ls} selected` : ""}`;
  $("#rm-status").textContent = `${(S.sftp.entries || []).length} items${rs ? ` · ${rs} selected` : ""}${S.sftp.via ? ` · ${S.sftp.via.toUpperCase()}` : ""}`;
  $("#xf-upload").disabled = !ls; $("#xf-download").disabled = !rs;
}
function xfRemoteRendered(t, d) {
  $("#rm-host").textContent = t ? `${t.info.username ? t.info.username + "@" : ""}${t.info.host || ""}` : "";
  S.xsel.remote = new Set([...S.xsel.remote].filter(n => d.entries.some(e => e.name === n)));
  setTimeout(xfStatus, 0);
}

// ------------------------------------------------------------------ selection (both panes)
function xfSelect(side, name, e) {
  const sel = S.xsel[side], list = side === "local" ? S.local.entries.map(x => x.name) : (S.sftp.entries || []).map(x => x.name);
  if (e.shiftKey && xfLastClick[side]) {
    const a = list.indexOf(xfLastClick[side]), b = list.indexOf(name);
    if (!e.ctrlKey) sel.clear();
    list.slice(Math.min(a, b), Math.max(a, b) + 1).forEach(n => sel.add(n));
  } else if (e.ctrlKey || e.metaKey) { sel.has(name) ? sel.delete(name) : sel.add(name); xfLastClick[side] = name; }
  else { sel.clear(); sel.add(name); xfLastClick[side] = name; }
  const box = side === "local" ? "#lc-list" : "#sftp-list";
  $$(`${box} tr`).forEach(tr => tr.classList.toggle("sel", sel.has(tr.dataset.n)));
  xfStatus();
}
$("#lc-list").addEventListener("click", guard(async e => {
  const tr = e.target.closest("tr"); if (!tr) return;
  const name = tr.dataset.n, p = ljoin(name), a = e.target.dataset.la;
  if (!a) return xfSelect("local", name, e);
  if (a === "ren") { const n = prompt("New name", name); if (n && n !== name) { await post("/api/local/op", { action: "rename", path: p, new_name: n }); renderLocal(); } }
  if (a === "del" && await holdAsk(`Delete ${p} from this PC${tr.dataset.d === "1" ? " (folder and everything in it)" : ""}?`)) { await post("/api/local/op", { action: "delete", path: p }); renderLocal(); }
}));
$("#lc-list").addEventListener("dblclick", e => {
  const tr = e.target.closest("tr"); if (!tr || e.target.dataset.la) return;
  if (tr.dataset.d === "1") { S.xsel.local.clear(); renderLocal(S.local.path ? ljoin(tr.dataset.n) : tr.dataset.n); }
  else xfTransfer("upload", [ljoin(tr.dataset.n)]);
});
$("#sftp-list").addEventListener("dblclick", e => {
  const tr = e.target.closest("tr"); if (!tr || e.target.dataset.fa) return;
  if (tr.dataset.d === "1") { S.xsel.remote.clear(); S.sftp.path = sjoin(tr.dataset.n); renderSftp(); }
  else xfTransfer("download", [sjoin(tr.dataset.n)]);
});
$("#lc-up").onclick = () => renderLocal(S.local.parent || "drives");
$("#lc-refresh").onclick = () => renderLocal();
const showLocalPath = pathField("#lc-path", () => S.local.path || "This PC", v => renderLocal(v));
$("#lc-places").onchange = e => { if (e.target.value) renderLocal(e.target.value); e.target.value = ""; };
$("#lc-mkdir").onclick = guard(async () => { const n = prompt("New local folder name"); if (n) { await post("/api/local/op", { action: "mkdir", path: ljoin(n) }); renderLocal(); } });
$("#lc-open").onclick = guard(async () => { await post("/api/local/op", { action: "open", path: S.local.path }); });
$("#xf-upload").onclick = () => xfTransfer("upload", [...S.xsel.local].map(ljoin));
$("#xf-download").onclick = () => xfTransfer("download", [...S.xsel.remote].map(sjoin));
$("#xf-wide").onclick = () => {
  // WinSCP-style wide view: Transfer gets the whole bottom dock (other bottom panels stay there as tabs behind it)
  if (findPanel("sftp").dock === "bottom") { movePanel("sftp", "right"); return; }
  movePanel("sftp", "bottom");
  const d = L.docks.bottom, all = d.groups.flatMap(g => g.panels);
  d.groups = [{ id: d.groups[0]?.id || "gb", panels: ["sftp", ...all.filter(p => p !== "sftp")], active: "sftp", w: 1 }];
  d.size = Math.max(d.size, Math.round(innerHeight * 0.42)); d.hidden = false;
  renderLayout(); saveLayout(); runHook("sftp");
};
["#xf-local", "#xf-remote"].forEach(id => $(id).addEventListener("keydown", e => {
  const side = $(id).dataset.side;
  if (e.key === "Backspace" && e.target.tagName !== "INPUT") { e.preventDefault(); side === "local" ? $("#lc-up").click() : $("#sftp-up").click(); }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "a" && e.target.tagName !== "INPUT") {
    e.preventDefault(); const ents = side === "local" ? S.local.entries : (S.sftp.entries || []);
    ents.forEach(x => S.xsel[side].add(x.name)); $$(`${side === "local" ? "#lc-list" : "#sftp-list"} tr`).forEach(tr => tr.classList.add("sel")); xfStatus();
  }
}));

// ------------------------------------------------------------------ drag & drop
function dragStart(side, e) {
  const tr = e.target.closest("tr"); if (!tr) return;
  if (!S.xsel[side].has(tr.dataset.n)) { S.xsel[side].clear(); S.xsel[side].add(tr.dataset.n); $$(`${side === "local" ? "#lc-list" : "#sftp-list"} tr`).forEach(x => x.classList.toggle("sel", x === tr)); }
  const names = [...S.xsel[side]];
  const paths = names.map(side === "local" ? ljoin : sjoin);
  e.dataTransfer.setData(XF_MIME, JSON.stringify({ side, paths, tab: S.sftp.tab }));
  e.dataTransfer.setData("text/plain", paths.join("\n"));
  e.dataTransfer.effectAllowed = "copy";
  if (side === "local" || names.length > 1 || tr.dataset.d === "1") dragCard(e, icon(names.length > 1 ? "panes" : tr.dataset.d === "1" ? "folder" : "file") + esc(names.length > 1 ? names.length + " items" : names[0]));      // a single remote file can go to Explorer: Windows needs its own picture there
  if (side === "remote" && names.length === 1 && tr.dataset.d !== "1") {   // drag a remote file out to Explorer / desktop
    const url = `${location.origin}/api/sftp/${S.sftp.tab}/download?path=${encodeURIComponent(paths[0])}${via("&")}`;
    e.dataTransfer.setData("DownloadURL", `application/octet-stream:${names[0]}:${url}`);
  }
  xfDragging = side;
}
let xfDragging = null;
$("#lc-list").addEventListener("dragstart", e => dragStart("local", e));
$("#sftp-list").addEventListener("dragstart", e => dragStart("remote", e));
document.addEventListener("dragend", () => { xfDragging = null; $$(".xf-list").forEach(x => x.classList.remove("dragover")); });
function dropTarget(side, e) {                      // dropping onto a folder row targets that folder
  const tr = e.target.closest("tr");
  if (tr && tr.dataset.d === "1") return side === "local" ? ljoin(tr.dataset.n) : sjoin(tr.dataset.n);
  return side === "local" ? S.local.path : S.sftp.path;
}
const lcl = $("#lc-list");
lcl.addEventListener("dragover", e => { if (xfDragging === "local") return; e.preventDefault(); e.dataTransfer.dropEffect = "copy"; lcl.classList.add("dragover"); });
lcl.addEventListener("dragleave", () => lcl.classList.remove("dragover"));
lcl.addEventListener("drop", guard(async e => {
  e.preventDefault(); lcl.classList.remove("dragover");
  const raw = e.dataTransfer.getData(XF_MIME);
  const dest = dropTarget("local", e);
  if (raw) { const d = JSON.parse(raw); if (d.side === "remote") return xfTransfer("download", d.paths, dest); return; }
  const files = droppedFiles(e.dataTransfer);
  let done = 0;
  if (!files.length) return;
  if (!dest) return toast("Open a folder on the Local side first", "warn");
  for (const f of files) {
    const fd = new FormData(); fd.append("path", dest); fd.append("file", f, f.name);
    const r = await api("/api/local/upload", { body: fd, throws: false });
    if (r.error) toast(r.error, "warn"); else done++;
  }
  if (done) toast(`Copied ${done} file(s) to ${dest}`, "ok");
  renderLocal();
}));
// the Remote pane already accepts files from Explorer (app.js uploadFiles); add pane-to-pane drops
$("#sftp-list").addEventListener("drop", guard(async e => {
  const raw = e.dataTransfer.getData(XF_MIME);
  if (!raw) return;
  e.stopImmediatePropagation(); e.preventDefault(); $("#sftp-list").classList.remove("dragover");
  const d = JSON.parse(raw);
  if (d.side === "local") await xfTransfer("upload", d.paths, dropTarget("remote", e));   // remote -> remote drops are ignored
}), true);

// ------------------------------------------------------------------ transfer + queue
async function xfTransfer(direction, items, dest, overwrite = false) {
  if (!items || !items.length) return toast("Select files or folders first", "warn");
  if (!S.sftp.tab) return toast("Activate a connected SSH tab", "warn");
  const target = dest || (direction === "upload" ? S.sftp.path : S.local.path);
  if (!target) return toast(direction === "upload" ? "Open a remote folder first" : "Open a local folder first", "warn");
  const row = xfQueueRow(direction, items, target);
  const r = await api("/api/transfer", { body: { tab: S.sftp.tab, direction, items, dest: target, via: ($("#sftp-via") || {}).value || "auto", overwrite }, throws: false });
  if (r.conflicts) {
    row.remove();
    if (confirm(`${r.count} file(s) already exist at the destination:\n\n${r.conflicts.slice(0, 8).join("\n")}${r.count > 8 ? "\n…" : ""}\n\nOverwrite them?`))
      return xfTransfer(direction, items, dest, true);
    return toast("Transfer cancelled - nothing was overwritten", "warn");
  }
  if (r.error) { row.querySelector(".xq-s").textContent = "✗ " + r.error; row.classList.add("err"); return; }
  row.querySelector(".xq-s").textContent = `✓ ${r.files} file(s)${r.folders ? `, ${r.folders} folder(s)` : ""} · ${xfSize(r.bytes)}B · ${r.seconds}s · ${String(r.via).toUpperCase()}`;
  row.classList.add("ok"); row.querySelector(".xq-b i").style.width = "100%";
  setTimeout(() => row.remove(), 15000);
  if (direction === "upload") renderSftp(); else renderLocal();
  return r;
}
function xfQueueRow(direction, items, target) {
  const q = $("#xf-queue");
  const row = document.createElement("div"); row.className = "xq";
  row.innerHTML = `<span class="xq-d">${direction === "upload" ? "⬆" : "⬇"}</span><span class="xq-n" title="${esc(items.join("\n"))}">${esc(items.length === 1 ? items[0].split(/[\\/]/).pop() : items.length + " items")} → ${esc(target)}</span><span class="xq-b"><i></i></span><span class="xq-s muted small">starting…</span>`;
  q.prepend(row); S.xfRow = row;
  return row;
}
function xfProgress(m) {
  const row = S.xfRow; if (!row || m.status === "done") return;
  $$(".btn.busy").forEach(b => workingAt(b, m.total ? m.done / m.total : 0));
  row.querySelector(".xq-b i").style.width = (m.total ? Math.round(100 * m.done / m.total) : 0) + "%";
  row.querySelector(".xq-s").textContent = `${m.done}/${m.total} · ${String(m.file || "").split(/[\\/]/).pop()}`;
}
Object.assign(PANEL_HOOKS, { sftp: (orig => () => { orig && orig(); if (!S.local.entries.length) renderLocal(); })(PANEL_HOOKS.sftp) });
