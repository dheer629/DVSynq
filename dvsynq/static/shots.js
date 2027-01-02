/* Screenshots: a terminal, all tabs, or the DVSynq window. Terminals are drawn from their buffer, so background tabs and earlier output work
   without switching, and names or addresses can be hidden before anything is saved. */
const SHOTS = [];                                   // {id, title, canvas, tid, rows}: kept until the user removes them or closes DVSynq
const SHOT_ROWS = 600, SHOT_MAX = 16000;            // rows of earlier output, and the tallest picture a browser can draw
const shotOpt = Object.assign({ names: true, mask: false }, (() => { try { return JSON.parse(localStorage.getItem("dt_shots")); } catch (e) { return null; } })());
const MASK_RX = [/\b(?:\d{1,3}\.){3}\d{1,3}\b/g, /\b[0-9a-f]{0,4}(?::[0-9a-f]{0,4}){3,7}\b/gi, /[\w.-]+@[\w.-]+/g];

function paletteColour(n, th) {
  const base = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"];
  if (n < 8) return th[base[n]] || "#ccc";
  if (n < 16) return th["bright" + base[n - 8][0].toUpperCase() + base[n - 8].slice(1)] || th[base[n - 8]] || "#fff";
  if (n < 232) { const v = [0, 95, 135, 175, 215, 255]; n -= 16; return `rgb(${v[Math.floor(n / 36)]},${v[Math.floor(n / 6) % 6]},${v[n % 6]})`; }
  const g = 8 + (n - 232) * 10; return `rgb(${g},${g},${g})`;
}
const rgbHex = n => "#" + n.toString(16).padStart(6, "0");

// rows: "screen" = what is visible in the tab now, "all" = with earlier output (newest SHOT_ROWS lines)
function drawTerminal(t, rows = "screen", opt = shotOpt) {
  const term = t.term, buf = term.buffer.active, o = term.options, th = o.theme || {}, scale = 2;
  const size = o.fontSize, lh = Math.ceil(size * 1.2 * (o.lineHeight || 1)), pad = 10, head = opt.names ? 30 : 0;
  const cv = document.createElement("canvas"), g = cv.getContext("2d");
  g.font = `${size}px ${o.fontFamily}`;
  const cw = g.measureText("W".repeat(50)).width / 50 + (o.letterSpacing || 0);
  const tw = LineTimes.on() && buf.type !== "alternate" ? LineTimes.width() * cw + 14 : 0;                              // the times beside the lines
  let end = rows === "screen" ? Math.min(buf.length, buf.viewportY + term.rows) : buf.length;
  while (end > 1 && !(buf.getLine(end - 1)?.translateToString(true) || "").trim()) end--;       // no empty rows below the prompt
  let start = rows === "screen" ? buf.viewportY : Math.max(0, end - Math.min(SHOT_ROWS, Math.floor(SHOT_MAX / scale / lh) - 4));
  while (rows !== "screen" && start > 0 && buf.getLine(start)?.isWrapped) start++;
  end = Math.max(end, start + 1);
  cv.width = Math.ceil(term.cols * cw + tw + 2 * pad) * scale; cv.height = Math.ceil((end - start) * lh + 2 * pad + head) * scale;
  g.scale(scale, scale); g.textBaseline = "middle";
  g.fillStyle = th.background || "#000"; g.fillRect(0, 0, cv.width, cv.height);
  if (head) {
    const c = t.info.color || "#00a3b4", host = t.info.host ? `${t.info.username ? t.info.username + "@" : ""}${t.info.host}` : "";
    g.fillStyle = "#10151d"; g.fillRect(0, 0, cv.width, head); g.fillStyle = c; g.fillRect(0, 0, 5, head); g.fillRect(0, head - 2, cv.width, 2);
    g.font = "600 13px 'Segoe UI',Arial,sans-serif"; g.fillStyle = "#fff"; g.fillText(t.info.title, 14, head / 2);
    const x = 24 + g.measureText(t.info.title).width, when = new Date().toLocaleString();
    g.font = "12px 'Segoe UI',Arial,sans-serif"; g.fillStyle = "#aab4c0"; const wx = cv.width / scale - g.measureText(when).width - 12;
    if (host && !opt.mask && x + g.measureText(host).width < wx - 10) g.fillText(host, x, head / 2);
    if (wx > x) g.fillText(when, wx, head / 2);
  }
  const cell = buf.getNullCell();
  for (let y = start; y < end; y++) {
    const line = buf.getLine(y); if (!line) continue;
    const top = head + pad + (y - start) * lh, hide = new Set();
    if (opt.mask) {                                 // match on the whole wrapped line, so that an address split over two rows is found too
      let a = y, b = y; while (a > 0 && buf.getLine(a)?.isWrapped) a--; while (b + 1 < buf.length && buf.getLine(b + 1)?.isWrapped) b++;
      let txt = "", at = [];
      for (let r = a; r <= b; r++) { const l = buf.getLine(r); for (let x = 0; x < term.cols; x++) { const c = l.getCell(x, cell); if (!c || !c.getWidth()) continue; const ch = c.getChars() || " "; for (let k = 0; k < ch.length; k++) at.push([r, x]); txt += ch; } }
      for (const rx of MASK_RX) for (const h of txt.matchAll(rx)) for (let k = h.index; k < h.index + h[0].length; k++) if (at[k]?.[0] === y) hide.add(at[k][1]);
    }
    if (tw && !line.isWrapped) { const ms = LineTimes.of(t, y); g.font = `${size}px ${o.fontFamily}`; g.globalAlpha = 0.6; g.fillStyle = th.foreground || "#ddd"; g.textAlign = "right"; g.fillText(LineTimes.text(ms, LineTimes.before(t, y)), pad + tw - 14, top + lh / 2 + 0.5); g.textAlign = "left"; g.globalAlpha = 1; }
    for (let x = 0; x < term.cols; x++) {
      const c = line.getCell(x, cell); if (!c || !c.getWidth()) continue;
      const w = c.getWidth() * cw, left = pad + tw + x * cw;
      let fg = c.isFgDefault() ? th.foreground || "#ddd" : c.isFgRGB() ? rgbHex(c.getFgColor()) : paletteColour(c.getFgColor() + (c.isBold() && c.getFgColor() < 8 ? 8 : 0), th);
      let bg = c.isBgDefault() ? null : c.isBgRGB() ? rgbHex(c.getBgColor()) : paletteColour(c.getBgColor(), th);
      if (c.isInverse()) [fg, bg] = [bg || th.background || "#000", fg];
      if (bg) { g.fillStyle = bg; g.fillRect(left, top, w + 0.5, lh); }
      if (hide.has(x)) { g.fillStyle = "#6b7480"; g.fillRect(left, top + lh * 0.18, w + 0.5, lh * 0.64); continue; }
      const ch = c.getChars(); if (!ch.trim() || c.isInvisible()) continue;
      const bold = c.isBold() || ["bold", "700"].includes(String(o.fontWeight));
      g.font = `${c.isItalic() || t.wrap.classList.contains("term-italic") ? "italic " : ""}${bold ? "bold " : ""}${size}px ${o.fontFamily}`;
      g.globalAlpha = c.isDim() ? 0.6 : 1; g.fillStyle = fg; g.fillText(ch, left, top + lh / 2 + 0.5);
      if (c.isUnderline()) g.fillRect(left, top + lh - 2, w, 1);
      if (c.isStrikethrough()) g.fillRect(left, top + lh / 2, w, 1);
      g.globalAlpha = 1;
    }
  }
  return cv;
}
const imgCanvas = blob => createImageBitmap(blob).then(b => { const c = document.createElement("canvas"); c.width = b.width; c.height = b.height; c.getContext("2d").drawImage(b, 0, 0); return c; });
const shotBlob = s => new Promise(ok => s.canvas.toBlob(ok, "image/png"));

async function windowShot() {
  await new Promise(ok => setTimeout(ok, 250));     // let the menu disappear first
  const r = await fetch("/api/screenshot/window", { method: "POST" });
  if (r.ok) return imgCanvas(await r.blob());
  if (!navigator.mediaDevices?.getDisplayMedia) throw new Error((await r.json()).error);
  const stream = await navigator.mediaDevices.getDisplayMedia({ video: true, preferCurrentTab: true });      // DVSynq in a browser: the browser asks which window
  try {
    const v = document.createElement("video"); v.srcObject = stream; v.muted = true; await v.play(); await new Promise(ok => setTimeout(ok, 300));
    const c = document.createElement("canvas"); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext("2d").drawImage(v, 0, 0); return c;
  } finally { stream.getTracks().forEach(x => x.stop()); }
}
const shoot = guard(async (what = "tab", tab) => {
  const id = () => "s" + Math.random().toString(36).slice(2, 9), cur = tab || S.tabs.get(S.active);
  if (what === "window") { SHOTS.push({ id: id(), title: "DVSynq window", canvas: await windowShot(), fresh: true }); return shotGallery(); }
  const list = what === "all" ? S.order.map(x => S.tabs.get(x)) : what === "checked" ? S.order.map(x => S.tabs.get(x)).filter(t => t.sel) : [cur].filter(Boolean);
  if (!list.length) return toast(what === "checked" ? "Check the tabs first" : "Open a terminal first", "warn");
  await document.fonts?.ready;
  for (const t of list) { const rows = what === "earlier" ? "all" : "screen"; SHOTS.push({ id: id(), title: t.info.title, tid: t.id, rows, canvas: drawTerminal(t, rows), fresh: true }); }
  shotGallery();
});
function shotMenu(e) {
  const n = S.order.length, sel = S.order.filter(x => S.tabs.get(x).sel).length;
  menu(e, [["This terminal   Ctrl+Shift+J", () => shoot("tab")], ["This terminal with earlier output", () => shoot("earlier")], [`All tabs (${n})`, () => shoot("all")],
    ...(sel ? [[`Checked tabs (${sel})`, () => shoot("checked")]] : []), ["The whole DVSynq window", () => shoot("window")], ...(SHOTS.length ? ["-", [`Open screenshots (${SHOTS.length})`, () => shotGallery()]] : [])]);
}
function shotGallery() {
  $$("#modal-root .overlay").filter(o => $(".shots", o)).forEach(o => $("[data-close]", o).click());
  SHOTS.forEach(s => { if (s.on === undefined || s.fresh) s.on = true; s.fresh = false; });
  const chosen = () => SHOTS.filter(s => s.on);
  const send = async action => {
    const f = new FormData(); f.append("action", action);
    for (const s of chosen()) f.append("shot", await shotBlob(s), `${s.title.replace(/[^\w-]+/g, "_")}.png`);
    return api("/api/screenshots", { body: f, throws: false });
  };
  const need = fn => async () => { if (!chosen().length) { toast("Choose at least one screenshot", "warn"); return false; } return fn(); };
  const save = kind => need(async () => { const r = await send(kind); if (r.error) toast(r.error, "error"); else toast(r.paths.length > 1 ? `Saved ${r.paths.length} pictures to Downloads` : "Saved: " + r.path, "ok", "launch:pc-downloads"); return false; });
  const m = modal("📷 Screenshots", `<div class="shots"><div class="row wrap"><button class="btn" data-add="tab">+ This terminal</button><button class="btn" data-add="all">+ All tabs</button><button class="btn" data-add="window">+ Window</button>
      <label class="chk"><input type="checkbox" id="sh-names" ${shotOpt.names ? "checked" : ""}> Show name and time</label><label class="chk" title="Covers IP addresses and user@host in terminal pictures. Other names stay visible."><input type="checkbox" id="sh-mask" ${shotOpt.mask ? "checked" : ""}> Hide IP addresses and user@host</label>
      <span class="grow"></span><button class="btn" data-clear>Remove all</button></div><div class="shot-grid"></div>
      <p class="muted small">Click a picture to enlarge it and black out parts. <span class="ai-only">Pictures sent to Brain go to your AI provider, and text in pictures is not masked automatically.</span></p></div>`,
    [["Attach to Brain", "", need(async () => { const fs = await Promise.all(chosen().map(async s => new File([await shotBlob(s)], `${s.title.replace(/[^\w-]+/g, "_")}.png`, { type: "image/png" }))); setTimeout(() => addFiles(fs), 0); return true; }), "ai"],
     ["Copy", "", need(async () => {
       if (chosen().length > 1) { toast("Choose one picture to copy, or save them", "warn"); return false; }
       const one = chosen()[0], r = await send("copy");            // it can be removed while the clipboard is busy
       if (r.fallback) { try { await navigator.clipboard.write([new ClipboardItem({ "image/png": shotBlob(one) })]); } catch (e) { toast("Could not copy: " + r.error, "error"); return false; } }
       toast("Picture copied", "ok", "", 1500); return false; })],
     ["Save as PDF", "", save("pdf")], ["Save to Downloads", "primary", save("png")]], { wide: true });
  const grid = $(".shot-grid", m.el);
  const draw = () => {
    grid.innerHTML = SHOTS.map(s => `<figure data-s="${s.id}" class="${s.on ? "on" : ""}"><button type="button" class="pic" title="Enlarge, black out parts"></button><figcaption><label><input type="checkbox" ${s.on ? "checked" : ""}> ${esc(s.title)}</label><button class="icon" data-rm title="Remove" aria-label="Remove ${esc(s.title)}">✕</button></figcaption></figure>`).join("") || `<p class="muted">No screenshots yet.</p>`;
    SHOTS.forEach(s => { const c = document.createElement("canvas"), k = Math.min(1, 640 / s.canvas.width); c.width = s.canvas.width * k; c.height = Math.min(s.canvas.height * k, 400); const g = c.getContext("2d"); g.drawImage(s.canvas, 0, 0, s.canvas.width, c.height / k, 0, 0, c.width, c.height); $(`[data-s="${s.id}"] .pic`, grid).append(c); });
  };
  draw();
  grid.onclick = e => {
    const f = e.target.closest("[data-s]"), s = SHOTS.find(x => x.id === f?.dataset.s); if (!s) return;
    if (e.target.closest("[data-rm]")) { SHOTS.splice(SHOTS.indexOf(s), 1); return draw(); }
    if (e.target.closest(".pic")) return shotEdit(s, draw);
    if (e.target.matches("input")) { s.on = e.target.checked; f.classList.toggle("on", s.on); }
  };
  const again = () => {
    Object.assign(shotOpt, { names: $("#sh-names", m.el).checked, mask: $("#sh-mask", m.el).checked }); try { localStorage.setItem("dt_shots", JSON.stringify(shotOpt)); } catch (e) { }
    const kept = SHOTS.filter(s => s.tid && S.tabs.has(s.tid) && !s.edited); kept.forEach(s => s.canvas = drawTerminal(S.tabs.get(s.tid), s.rows)); draw();
    const left = SHOTS.length - kept.length; if (left) toast(`${left} picture${left > 1 ? "s" : ""} not changed: window pictures, closed tabs and pictures you edited stay as they are.`, "warn");
  };
  $("#sh-names", m.el).onchange = $("#sh-mask", m.el).onchange = again;
  $$("[data-add]", m.el).forEach(b => b.onclick = () => { m.close(); setTimeout(() => shoot(b.dataset.add), 0); });
  $("[data-clear]", m.el).onclick = () => { SHOTS.length = 0; draw(); };
}
function shotEdit(s, done) {
  const work = document.createElement("canvas"); work.width = s.canvas.width; work.height = s.canvas.height; const g = work.getContext("2d"); g.drawImage(s.canvas, 0, 0);
  const undo = [];
  const m = modal("Black out parts · " + esc(s.title), `<p class="muted small">Drag over anything that must not be seen. It is removed from the picture, not just covered.</p><div class="shot-big"></div>`,
    [["Undo", "", () => { const u = undo.pop(); if (u) g.putImageData(u.d, u.x, u.y); return false; }], ["Done", "primary", () => { if (undo.length) { s.canvas = work; s.edited = true; } done(); return true; }]], { wide: true, cls: "shotedit" });
  $(".shot-big", m.el).append(work); const box = document.createElement("div"); box.className = "shot-box"; $(".shot-big", m.el).append(box);
  let a = null; const at = e => { const r = work.getBoundingClientRect(); return [Math.max(0, Math.min(r.width, e.clientX - r.left)), Math.max(0, Math.min(r.height, e.clientY - r.top)), work.width / r.width]; };
  work.onpointerdown = e => { a = at(e); work.setPointerCapture(e.pointerId); };
  work.onpointermove = e => { if (!a) return; const b = at(e); Object.assign(box.style, { display: "block", left: Math.min(a[0], b[0]) + work.offsetLeft + "px", top: Math.min(a[1], b[1]) + work.offsetTop + "px", width: Math.abs(a[0] - b[0]) + "px", height: Math.abs(a[1] - b[1]) + "px" }); };
  work.onpointerup = e => {
    if (!a) return; const b = at(e), k = b[2], x = Math.floor(Math.min(a[0], b[0]) * k), y = Math.floor(Math.min(a[1], b[1]) * k), w = Math.ceil(Math.abs(a[0] - b[0]) * k), h = Math.ceil(Math.abs(a[1] - b[1]) * k);
    a = null; box.style.display = "none"; if (w < 4 || h < 4) return;
    undo.push({ d: g.getImageData(x, y, w, h), x, y }); g.fillStyle = "#000"; g.fillRect(x, y, w, h);
  };
}
globalShortcutsExtra.j = () => shoot("tab");
