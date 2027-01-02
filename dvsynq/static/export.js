/* Where an export goes (Downloads, a file or folder, the end of a log file), and the export of terminal output. */
function whereHtml() {
  return `<fieldset class="xw"><legend>Save to</legend>
    <label><input type="radio" name="xw" value="downloads" checked> New file in Downloads</label>
    <label><input type="radio" name="xw" value="file"> <span class="xw-l">A file I choose</span></label>
    <label class="xw-a"><input type="radio" name="xw" value="append"> The end of a log file, as plain text</label>
    <div class="row hidden xw-p"><input id="xw-path" spellcheck="false" aria-label="Path"><button class="btn" type="button" id="xw-pick">Choose…</button></div></fieldset>`;
}
// name(): suggested file name. several(): true when the export makes several files, which need a folder.
function whereInit(root, mode, name, several = () => false) {
  const $w = s => $(s, root), cur = () => $w("[name=xw]:checked").value;
  let last = {}; try { last = JSON.parse(localStorage.getItem("dt_where")) || {}; } catch (e) { }
  const kind = () => cur() === "append" ? "append" : several() ? "folder" : "file";
  let shown = "";
  const show = () => {
    const f = several();
    $w(".xw-l").textContent = f ? "A folder I choose" : "A file I choose"; $w(".xw-a").classList.toggle("hidden", f);
    if (f && cur() === "append") $w("[name=xw][value=downloads]").checked = true;
    $w(".xw-p").classList.toggle("hidden", cur() === "downloads");
    if (cur() !== "downloads" && shown !== kind()) { shown = kind(); $w("#xw-path").value = shown === "file" ? "" : last[shown] || ""; $w("#xw-path").placeholder = shown === "folder" ? "C:\\Logs" : shown === "append" ? "C:\\Logs\\shift.log" : "C:\\Logs\\" + name(); }
  };
  $w(`[name=xw][value=${mode}]`).checked = true; show();
  root.addEventListener("change", show);
  $w("#xw-pick").onclick = guard(async () => {
    const r = await api("/api/pick", { body: { kind: { append: "open", folder: "folder", file: "save" }[kind()], name: name() }, throws: false });
    if (r.error) { toast(r.error, "warn"); return $w("#xw-path").focus(); }
    if (r.path) { $w("#xw-path").value = r.path; $w("#xw-path").dataset.ok = kind() === "file" ? r.path : ""; }      // Windows already asked about replacing it
  });
  return () => {
    const path = $w("#xw-path").value.trim(), k = kind();
    if (cur() === "downloads") return { mode: "downloads" };
    if (!path) { toast(k === "folder" ? "Choose a folder" : "Choose a file", "warn"); $w("#xw-path").focus(); return null; }
    if (k !== "file") { last[k] = path; try { localStorage.setItem("dt_where", JSON.stringify(last)); } catch (e) { } }
    return { mode: k, path, replace: k === "file" && $w("#xw-path").dataset.ok === path };
  };
}
async function saveAsk(url, body) {                 // asks before an existing file is replaced; null when nothing was written
  let r = await api(url, { body, throws: false });
  if (r.exists) { if (!confirm(`${r.exists}\n\nThis file already exists. Replace it?`)) return null; r = await api(url, { body: { ...body, to: { ...body.to, replace: true } }, throws: false }); }
  if (r.error) { toast(r.error, "error"); return null; }
  return r;
}
function savedToast(r, to) {
  toast(to.mode === "append" ? "Added to: " + r.path : r.paths.length > 1 ? `Saved ${r.paths.length} files in ${r.path.replace(/[\\/][^\\/]*$/, "")}` : "Saved: " + r.path, "ok", r.downloads ? "launch:pc-downloads" : "");
}

function hideAddresses(text) { return MASK_RX.reduce((s, rx) => s.replace(rx, m => "█".repeat(Math.min(m.length, 12))), text); }
function terminalText(t, much, count, times = false) {
  const b = t.term.buffer.active;
  if (times) { const l = logicalLines(t).filter(x => much !== "screen" || x.row + x.parts.length > b.viewportY && x.row < b.viewportY + t.term.rows); return (much === "last" ? l.slice(-count) : l).map(x => LineTimes.lineWith(t, x)).join("\n"); }
  if (much === "screen") { let s = ""; for (let y = b.viewportY; y < Math.min(b.length, b.viewportY + t.term.rows); y++) { const l = b.getLine(y); s += (y > b.viewportY && !l.isWrapped ? "\n" : "") + l.translateToString(true); } return s.trimEnd(); }
  const all = bufferText(t);
  return much === "last" ? all.split("\n").slice(-count).join("\n") : all;
}
const exportTerminals = (scope = "", tid = S.active) => {
  const ids = tabOrder(); if (!ids.length) return toast("Open a terminal first", "warn");
  let o = {}; try { o = JSON.parse(localStorage.getItem("dt_termout")) || {}; } catch (e) { }
  const sel = ids.filter(i => S.tabs.get(i).sel), on = i => scope === "this" ? i === tid : sel.length ? sel.includes(i) : true;
  const m = modal("⇩ Export terminal output", `<div class="xp"><fieldset><legend>Which terminals</legend>
      <div class="row wrap"><button class="btn small" type="button" data-all>All (${ids.length})</button><button class="btn small" type="button" data-cur>Only the current one</button><button class="btn small" type="button" data-no>None</button></div>
      <div id="xt-list">${ids.map(i => { const t = S.tabs.get(i); return `<label><input type="checkbox" value="${i}" ${on(i) ? "checked" : ""}> <span>${esc(t.info.title)}</span> <span class="muted small">${esc(t.info.host || "")} · ${logicalLines(t).length} lines</span></label>`; }).join("")}</div></fieldset>
    <fieldset><legend>How much</legend><label><input type="radio" name="xt" value="all"> All output that DVSynq still has</label><label><input type="radio" name="xt" value="last"> The last <input id="xt-n" type="number" min="1" max="1000000" value="${+o.n || 500}" style="width:90px" aria-label="Number of lines"> lines</label><label><input type="radio" name="xt" value="screen"> Only what is visible now</label></fieldset>
    <fieldset><legend>Files</legend><label><input type="radio" name="xs2" value="one"> All in one file</label><label><input type="radio" name="xs2" value="each"> A separate file for each terminal</label>
      <label>Type <select id="xt-f"><option value="log">.log</option><option value="txt">.txt</option></select></label>
      <label><input type="checkbox" id="xt-h"> Heading with name, host and time</label><label><input type="checkbox" id="xt-t"> Time before each line</label><label><input type="checkbox" id="xt-m"> Hide IP addresses and user@host</label></fieldset>
    ${whereHtml()}<p class="muted small">Terminal output can contain passwords, host names and customer data. Read it before you share it.</p></div>`,
    [["Copy to clipboard", "", () => run(false)], ["Save", "primary", () => run(true)]], { wide: true });
  const $m = s => $(s, m.el), boxes = $$("#xt-list input", m.el), chosen = () => boxes.filter(x => x.checked).map(x => S.tabs.get(x.value)).filter(Boolean);
  const set = f => { boxes.forEach(x => x.checked = f(x.value)); $m(".xp").dispatchEvent(new Event("change", { bubbles: true })); };
  $m("[data-all]").onclick = () => set(() => true); $m("[data-cur]").onclick = () => set(i => i === S.active); $m("[data-no]").onclick = () => set(() => false);
  $m(`[name=xt][value=${o.much || "all"}]`).checked = true; $m(`[name=xs2][value=${o.files || "one"}]`).checked = true;
  $m("#xt-f").value = o.format || "log"; $m("#xt-h").checked = o.heading !== false; $m("#xt-m").checked = !!o.mask; $m("#xt-t").checked = o.times ?? LineTimes.on();
  $m("#xt-n").onfocus = () => { $m("[name=xt][value=last]").checked = true; };
  const each = () => $m("[name=xs2]:checked").value === "each" && chosen().length > 1;
  const place = whereInit(m.el, "downloads", () => `${chosen().length === 1 ? chosen()[0].info.title.replace(/[^\w-]+/g, "_") : "dvsynq_terminals"}.${$m("#xt-f").value}`, each);
  async function run(save) {
    const ts = chosen(); if (!ts.length) { toast("Choose at least one terminal", "warn"); return false; }
    const much = $m("[name=xt]:checked").value, n = Math.max(1, +$m("#xt-n").value || 500), heading = $m("#xt-h").checked, mask = $m("#xt-m").checked, times = $m("#xt-t").checked;
    try { localStorage.setItem("dt_termout", JSON.stringify({ much, n, files: $m("[name=xs2]:checked").value, format: $m("#xt-f").value, heading, mask, times })); } catch (e) { }
    const hide = s => mask ? hideAddresses(s) : s;
    const items = ts.map(t => ({ title: t.info.title, host: mask ? "" : [t.info.username, t.info.host].filter(Boolean).join("@"), text: hide(terminalText(t, much, n, times)) }));
    if (!save) {
      const line = "=".repeat(78), when = new Date().toLocaleString();
      await clipWrite(items.map(i => (heading || items.length > 1 ? `${line}\n${[i.title, i.host, when].filter(Boolean).join(" · ")}\n${line}\n` : "") + i.text).join("\n\n") + "\n");
      toast(`Copied the output of ${items.length} terminal${items.length > 1 ? "s" : ""}`, "ok", "", 2000); return false;
    }
    const to = place(); if (!to) return false;
    const r = await saveAsk("/api/export/terminals", { items, separate: each(), format: $m("#xt-f").value, heading, to });
    if (!r) return false;
    savedToast(r, to); return true;
  }
};
