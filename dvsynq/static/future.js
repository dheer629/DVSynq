/* Futuristic look of the terminals: a thin live header, a frame with glowing corners, a faint grid and a glowing cursor.
   Everything shown is real: the state of the connection, the output of the last 40 seconds, its speed, and the time online. The numbers are counted
   here in the window; nothing is run on the server. Off: View -> Futuristic look. High contrast and forced colours always get the plain look. */
"use strict";

const futureOn = () => S.settings?.futuristic !== false && resolvedAppTheme() !== "high-contrast" && !forcedMQ?.matches;
const HUD_WORD = { connected: "ONLINE", running: "ONLINE", connecting: "LINKING", need_password: "SIGN IN", error: "FAILED", closed: "OFFLINE" };
const HUD_N = 40;                                          // seconds in the graph

function applyFuture() {
  const on = futureOn(), root = document.documentElement;
  if (root.classList.contains("future") !== on) { root.classList.toggle("future", on); requestAnimationFrame(() => S.tabs.forEach(fitTab)); }
  for (const t of S.tabs.values()) hudState(t);
}
const setFuture = guard(async on => { S.settings = await post("/api/settings", { futuristic: on }); applySettings(); });

function hudState(t, was) {
  const h = $(".hud", t.wrap); if (!h) return;
  if (!h.firstChild) {
    h.innerHTML = `<span class="hud-led"></span><b class="hud-state"></b><span class="hud-name"></span><b class="hud-prod">PRODUCTION</b><span class="hud-ctx" title="Kubernetes context and namespace of your last kubectl command here"></span><span class="hud-line"></span><span class="hud-cmd" title="Time of the last command"></span><canvas width="120" height="14"></canvas><span class="hud-rate"></span><span class="hud-up"></span><span class="hud-size"></span>`;
    t.hud = { now: 0, secs: [], sig: "" };
  }
  const st = t.info.status || "connecting";
  h.dataset.st = HUD_WORD[st] ? st : "connecting";
  $(".hud-state", h).textContent = HUD_WORD[st] || String(st).replaceAll("_", " ").toUpperCase();
  $(".hud-name", h).textContent = `${t.info.title} // ${String(t.info.protocol || "").toUpperCase()}`;
  if (was && was !== "connected" && st === "connected" && futureOn()) { t.wrap.classList.add("linked"); setTimeout(() => t.wrap.classList.remove("linked"), 900); }
  hudDraw(t);
}
function hudData(t, n) { ops.output(t); t.info.bytes_in = (t.info.bytes_in || 0) + n; if (t.hud) t.hud.now += n; }
const hudRate = n => n >= 1048576 ? (n / 1048576).toFixed(1) + " MB/s" : n >= 1024 ? (n / 1024).toFixed(1) + " KB/s" : n + " B/s";
function hudTime(from) {
  const s = Math.max(0, Math.floor(Date.now() / 1000 - from)), p = n => String(n).padStart(2, "0"), d = Math.floor(s / 86400);
  return (d ? d + "d " : "") + `${p(Math.floor(s / 3600) % 24)}:${p(Math.floor(s / 60) % 60)}:${p(s % 60)}`;
}
function hudDraw(t) {
  const h = $(".hud", t.wrap); if (!h?.offsetParent || !t.hud) return;
  const live = t.info.status === "connected", q = t.hud.secs;
  $(".hud-rate", h).textContent = live ? "↓ " + hudRate(q.at(-1) || 0) : "";
  $(".hud-up", h).textContent = live && t.info.connected_at ? "UP " + hudTime(t.info.connected_at) : "";
  ops.hud(t, h);
  $(".hud-size", h).textContent = `${t.term.cols}×${t.term.rows}`;
  const css = getComputedStyle(document.body), c1 = css.getPropertyValue("--acc").trim(), c2 = css.getPropertyValue("--acc2").trim(), sig = q.join() + c1 + c2;
  if (sig === t.hud.sig) return;                            // nothing new: nothing is drawn
  t.hud.sig = sig;
  const c = $("canvas", h), g = c.getContext("2d"), W = c.width, H = c.height, max = Math.log(1 + Math.max(200, ...q)), w = W / HUD_N;
  g.clearRect(0, 0, W, H);
  g.fillStyle = c2; g.globalAlpha = 0.35; g.fillRect(0, H - 1, W, 1); g.globalAlpha = 1;
  q.forEach((n, i) => { if (!n) return; const y = Math.max(2, Math.log(1 + n) / max * (H - 1)); g.fillStyle = i === q.length - 1 ? c1 : c2; g.fillRect(W - (q.length - i) * w, H - y, w - 1, y); });
}
setInterval(() => {
  for (const t of S.tabs.values()) if (t.hud) { t.hud.secs.push(t.hud.now); t.hud.now = 0; if (t.hud.secs.length > HUD_N) t.hud.secs.shift(); }
  const a = S.tabs.get(S.active), io = $("#st-io"), kb = n => n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : (n / 1024).toFixed(1) + " KB";
  if (a && io && !document.hidden) { const s = `↓${kb(a.info.bytes_in || 0)} ↑${kb(a.info.bytes_out || 0)}`; if (io.textContent !== s) io.textContent = s; }
  if (document.hidden || !document.documentElement.classList.contains("future")) return;
  for (const t of S.tabs.values()) hudDraw(t);
}, 1000);
