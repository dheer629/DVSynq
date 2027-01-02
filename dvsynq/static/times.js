/* Times beside terminal lines. They stand in the margin: never part of the text, so copy, search and the server do not see them.
   A line has the time when it was finished; for a command that is the moment of Enter. The engine takes the time, the log has the same one.
   Times are always noted (one number a line), so they are there for earlier lines too when you turn them on. */
const LineTimes = (() => {
  const MODES = { off: ["Off", 0], time: ["Time", 8], ms: ["Time with milliseconds", 12], date: ["Date and time", 14], gap: ["Seconds since the line before", 7] };
  const mode = () => MODES[S.settings?.line_times] && !cleanOn() ? S.settings.line_times : "off", on = () => mode() !== "off", utc = () => !!S.settings?.times_utc;
  const two = n => String(n).padStart(2, "0"), parts = ms => {
    const d = new Date(ms); return utc() ? [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), d.getUTCHours(), d.getUTCMinutes(), d.getUTCSeconds(), d.getUTCMilliseconds()]
      : [d.getFullYear(), d.getMonth() + 1, d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds(), d.getMilliseconds()];
  };
  const zone = ms => { if (utc()) return "Z"; const z = -new Date(ms).getTimezoneOffset(), a = Math.abs(z); return (z < 0 ? "-" : "+") + two(Math.floor(a / 60)) + ":" + two(a % 60); };
  function gap(s) { return s < 0.05 ? "" : s < 99.95 ? "+" + s.toFixed(1) + "s" : s < 5999.5 ? `+${Math.floor(Math.round(s) / 60)}m${two(Math.round(s) % 60)}` : s < 360000 ? `+${Math.floor(s / 3600)}h${two(Math.floor(s % 3600 / 60))}` : `+${Math.floor(s / 86400)}d`; }
  function text(ms, before, m = mode()) {
    if (!ms) return "";
    if (m === "gap") return before ? gap((ms - before) / 1000) : "";
    const [, mo, d, h, mi, s, x] = parts(ms), t = `${two(h)}:${two(mi)}:${two(s)}`;
    return m === "ms" ? `${t}.${String(x).padStart(3, "0")}` : m === "date" ? `${two(mo)}-${two(d)} ${t}` : t;
  }
  /** As in a log file: [2027-01-02 14:26:05], or with milliseconds and zone. */
  function stamp(ms) {
    const exact = S.settings?.log_exact, n = exact ? (utc() ? 26 : 31) : utc() ? 22 : 21;
    if (!ms) return " ".repeat(n) + " ";
    const [y, mo, d, h, mi, s, x] = parts(ms), day = `${y}-${two(mo)}-${two(d)}`, t = `${two(h)}:${two(mi)}:${two(s)}`;
    return exact ? `[${day}T${t}.${String(x).padStart(3, "0")}${zone(ms)}] ` : `[${day} ${t}${utc() ? "Z" : ""}] `;
  }

  // ---- which row was finished when. Rows get a number that never changes: rows that have left the buffer + row. One marker tells how many have left.
  function watch(t) {
    const term = t.term, k = t.tm = { arr: [], off: 0, mk: null, at: 0, known: 0, row: 0 };
    t.ats = [];
    term.onLineFeed(() => {
      const b = term.buffer.active; if (b.type === "alternate") return;
      const y = b.baseY + b.cursorY; if (!y) return;
      const now = t.ats[0] ?? Date.now(), id = left(t) + y;
      put(k, id - 1, now, term.options.scrollback);
      if (k.mk && Math.abs(id - k.at) >= Math.min(200, term.rows >> 1)) { k.mk.dispose(); k.mk = null; k.known = id - y; }      // stays near the cursor, where nothing is cut off
    });
    const resize = term.resize.bind(term);
    term.resize = (c, r) => {
      if (c === term.cols || !k.arr.length) return resize(c, r);
      const old = read(t); resize(c, r); write(t, old);
    };
    term.onRender(() => paint(t));
  }
  function left(t) {
    const k = t.tm;
    if (k.mk && !k.mk.isDisposed && k.mk.line >= 0) return k.at - k.mk.line;
    const lost = k.mk ? k.off + k.arr.length : k.known;                      // the marker is gone: the screen was cleared. What is there now starts new
    if (t.term.buffer.active.type === "alternate") { k.mk = null; k.known = lost; return lost; }
    k.mk = t.term.registerMarker(0); k.at = lost + k.mk.line; k.known = lost; return lost;
  }
  function put(k, id, ms, keep) {
    let i = id - k.off; if (i < 0) return;
    if (i > k.arr.length + 5000) { k.arr = []; k.off = id; i = 0; }
    while (k.arr.length < i) k.arr.push(0);
    k.arr[i] = ms;
    if (k.arr.length > keep * 1.5 + 2000) { const cut = k.arr.length - keep - 1000; k.arr = k.arr.slice(cut); k.off += cut; }
  }
  const get = (k, id) => k.arr[id - k.off] || 0;
  /** Another width wraps long lines elsewhere: the times go with the lines, counted from the cursor upwards. */
  function read(t) {
    const b = t.term.buffer.normal, end = b.baseY + b.cursorY, n = left(t), out = [];
    for (let y = 0; y <= end; y++) { const v = get(t.tm, n + y); if (!out.length || !b.getLine(y)?.isWrapped) out.push(v); else if (v) out[out.length - 1] = v; }
    return out;
  }
  function write(t, old) {
    const k = t.tm, b = t.term.buffer.normal, end = b.baseY + b.cursorY, arr = new Array(end + 1).fill(0);
    for (let y = end, last = end, i = old.length - 1; y >= 0 && i >= 0; y--) if (!b.getLine(y)?.isWrapped) { arr[last] = old[i--]; last = y - 1; }
    k.mk?.dispose(); k.mk = null; k.known = 0; k.off = 0; k.arr = arr;
  }
  /** When the line that starts in this row was finished. 0: not finished, or nobody knows. */
  function of(t, row) {
    const b = t.term.buffer.normal, end = b.baseY + b.cursorY; let y = row;
    while (y < end && b.getLine(y + 1)?.isWrapped) y++;
    return y >= end ? 0 : get(t.tm, left(t) + y);
  }
  const before = (t, row) => row > 0 ? get(t.tm, left(t) + row - 1) : 0;

  // ---- the margin
  const ruler = document.createElement("canvas").getContext("2d");
  /** Makes room for the times; called before the terminal is fitted. */
  function room(t) {
    const o = t.term.options, m = mode(), key = [m, o.fontSize, o.fontFamily].join(); if (t.tmKey === key) return;
    t.tmKey = key; let el = $(".lt", t.wrap);
    t.wrap.classList.toggle("timed", on());
    if (!on()) { el?.remove(); return; }
    if (!el) {
      el = document.createElement("div"); el.className = "lt"; el.setAttribute("aria-hidden", "true"); $(".tx", t.wrap).prepend(el);
      const at = e => { const b = t.term.buffer.active, h = el.offsetHeight / t.term.rows; return b.viewportY + Math.floor(e.offsetY / h); };
      el.onmousemove = e => { const b = t.term.buffer.active; let y = at(e); if (b.type === "alternate") return void (el.title = ""); while (y > 0 && b.getLine(y)?.isWrapped) y--; el.title = about(t, y); };
      el.onclick = el.oncontextmenu = e => { e.preventDefault(); e.stopPropagation(); choose(e); };
      el.addEventListener("wheel", e => { t.term.scrollLines(Math.sign(e.deltaY) * 3); e.preventDefault(); }, { passive: false });
    }
    ruler.font = `${o.fontSize}px ${o.fontFamily}`; el.style.font = ruler.font;
    const w = Math.ceil(ruler.measureText("0".repeat(MODES[m][1])).width) + 22;
    t.wrap.style.setProperty("--lt", w + "px"); paint(t);
  }
  function about(t, row) {
    const ms = of(t, row), p = before(t, row); if (!ms) return "No time: the line is not finished, or it is from before this window";
    const d = new Date(ms), day = d.toLocaleDateString(undefined, { weekday: "short", year: "numeric", month: "long", day: "numeric", ...(utc() ? { timeZone: "UTC" } : {}) });
    return `${day}, ${text(ms, 0, "ms")} ${utc() ? "UTC" : "UTC" + zone(ms)}${p && ms - p >= 50 ? `\n${gap((ms - p) / 1000).slice(1)} after the line before` : ""}\nClick to choose what is shown`;
  }
  function paint(t) {
    if (!on() || t.tmDue) return;
    t.tmDue = requestAnimationFrame(() => {
      t.tmDue = 0; const el = $(".lt", t.wrap), scr = $(".xterm-screen", t.wrap); if (!el || !scr || !t.wrap.offsetParent) return;
      const b = t.term.buffer.active, rows = t.term.rows, h = scr.getBoundingClientRect().height / rows, end = b.baseY + b.cursorY; let html = "";
      if (b.type !== "alternate") for (let y = b.viewportY; y < b.viewportY + rows; y++) {
        const l = y < end && b.getLine(y), ms = l && !l.isWrapped ? of(t, y) : 0, p = ms ? before(t, y) : 0;
        html += (ms ? `<i${p && ms - p >= 5000 ? ' class="slow"' : ""}>${text(ms, p)}</i>` : "") + "\n";
      }
      el.style.lineHeight = h + "px"; el.style.height = h * rows + "px";
      if (t.tmHtml !== html || !el.firstChild) { t.tmHtml = html; el.innerHTML = html; }
    });
  }
  const set = m => setSetting(m === "off" ? { line_times: m } : { line_times: m, clean_look: false });      // they belong to DevOps mode
  function choose(e) {
    const ck = x => x ? "● " : "○ ";
    menu(e, [...Object.entries(MODES).map(([k, [n]]) => [ck(k === mode()) + n, () => set(k)]), "-", [(utc() ? "☑ " : "☐ ") + "UTC instead of the time of this PC", () => setSetting({ times_utc: !utc() })]], false);
  }
  /** The selected lines, each with its time in front, as in a log file. */
  function copy(t) {
    const r = t.term.getSelectionPosition(); if (!r) return toast("Select some lines first", "warn");
    const b = t.term.buffer.active, text = logicalLines(t).filter(l => l.row + l.parts.length > r.start.y && (l.row < r.end.y || l.row === r.end.y && r.end.x > 0)).map(l => lineWith(t, l, b)).join("\n");
    clipWrite(text); toast("Copied with times", "ok", "", 1500);
  }
  const lineWith = (t, l, b = t.term.buffer.active) => stamp(b.type === "alternate" ? 0 : of(t, l.row)) + l.text.replace(/\s+$/, "");
  return { watch, room, paint, choose, copy, lineWith, text, of, before, stamp, on, mode, width: () => MODES[mode()][1], toggle: () => set(on() ? "off" : "time") };
})();
