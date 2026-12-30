/* The info line above each terminal, and the futuristic look (glow, frame, faint grid) for the themes that have it.
   Everything in the line is real and is read in this window: the state of the connection, the prompt, the commands you typed, their output and its speed.
   DVSynq runs nothing on the server for it. Exit codes and folders are exact when the shell reports them (OSC 133, 633 and 7); else errors are counted in the output.
   On and off: View -> Info line, View -> Futuristic look. Right-click on the line to choose what it shows. */
"use strict";

const cleanOn = () => !!S.settings?.clean_look;
const infoWanted = () => S.settings?.info_line ?? S.settings?.futuristic !== false;
const infoOn = () => infoWanted() && !cleanOn();
const futureOn = () => !cleanOn() && S.settings?.futuristic !== false && resolvedAppTheme() !== "high-contrast" && [undefined, "glow"].includes(APP_THEMES[resolvedAppTheme()][4]) && !forcedMQ?.matches;
const HUD_WORD = { connected: "ONLINE", running: "ONLINE", connecting: "LINKING", need_password: "SIGN IN", need_answer: "YOUR ANSWER", error: "FAILED", closed: "OFFLINE" };
const HUD_N = 40;                                          // seconds in the graph
// what the line can show: key -> [name in the menu, explanation]
const INFO = {
  name: ["Session", "Name of the session and its protocol"], who: ["User, host and folder", "From the prompt. Another host than the session's is marked: you went further from there"],
  git: ["Git branch", "When your prompt shows it"], kube: ["Kubernetes context and namespace", "What is set in this shell, else what your last kubectl, helm or flux command used"],
  cmd: ["Command and its time", "The running or the last command, how long it took and how it ended"], errs: ["Errors", "Lines with an error in the output of the last command"],
  tun: ["Tunnels", "Port forwards of this session that run"], via: ["Way", "Jump host or proxy"], rec: ["Recording and log", "A macro is recorded or a log file is written"],
  ping: ["Latency", "When Settings → General → Show live latency is on"], graph: ["Graph", "Output of the last 40 seconds"], rate: ["Speed", "Output per second"], up: ["Time online", "Since you signed in"], size: ["Size", "Columns and lines"],
};
const infoShown = k => !(S.settings?.info_hide || []).includes(k);

function applyFuture() {
  const root = document.documentElement, was = root.className;
  root.classList.toggle("future", futureOn()); root.classList.toggle("info-line", infoOn()); root.classList.toggle("clean", cleanOn()); drawLookToggle(); drawSafeToggle();
  if (root.className !== was) requestAnimationFrame(() => S.tabs.forEach(fitTab));
  for (const t of S.tabs.values()) { if (t.hud) t.hud.sig = ""; hudState(t); }
}
const setFuture = guard(async on => { S.settings = await post("/api/settings", { futuristic: on, info_line: infoWanted(), clean_look: on ? false : cleanOn() }); applySettings(); });
const setInfoLine = guard(async on => { S.settings = await post("/api/settings", { info_line: on, clean_look: on ? false : cleanOn() }); applySettings(); });

const HUD_HTML = `<span class="hud-led"></span><b class="hud-state"></b><span class="hud-name" data-i="name"></span><b class="hud-prod">PRODUCTION</b><b class="hud-root" title="You are root here">ROOT</b><span class="hud-who" data-i="who"></span>`
  + `<span class="hud-git" data-i="git"></span><span class="hud-ctx" data-i="kube"></span><span class="hud-line"></span><span class="hud-cmd" data-i="cmd"></span><span class="hud-errs" data-i="errs"></span><span class="hud-tun" data-i="tun"></span>`
  + `<span class="hud-via" data-i="via"></span><span class="hud-rec" data-i="rec"></span><span class="hud-ping" data-i="ping"></span><canvas width="120" height="14" data-i="graph"></canvas><span class="hud-rate" data-i="rate"></span><span class="hud-up" data-i="up"></span><span class="hud-size" data-i="size"></span>`;
function hudState(t, was) {
  const h = $(".hud", t.wrap); if (!h) return;
  if (!h.firstChild) {
    h.innerHTML = HUD_HTML; t.hud = { now: 0, secs: [], sig: "" };
    h.addEventListener("click", e => infoClick(e, t)); h.addEventListener("contextmenu", e => { e.preventDefault(); e.stopPropagation(); infoMenu(e); });
  }
  const st = t.info.status || "connecting";
  h.dataset.st = HUD_WORD[st] ? st : "connecting";
  $(".hud-state", h).textContent = HUD_WORD[st] || String(st).replaceAll("_", " ").toUpperCase();
  if (was && was !== "connected" && st === "connected" && futureOn()) { t.wrap.classList.add("linked"); setTimeout(() => t.wrap.classList.remove("linked"), 900); }
  if (st !== "connected" && st !== "running") { t.where = null; t.run = null; kubeGone(t); }
  hudDraw(t);
}
function hudData(t, n) { ops.output(t); t.info.bytes_in = (t.info.bytes_in || 0) + n; if (t.hud) t.hud.now += n; }
const hudRate = n => n >= 1048576 ? (n / 1048576).toFixed(1) + " MB/s" : n >= 1024 ? (n / 1024).toFixed(1) + " KB/s" : n + " B/s";
function hudTime(from) {
  const s = Math.max(0, Math.floor(Date.now() / 1000 - from)), p = n => String(n).padStart(2, "0"), d = Math.floor(s / 86400);
  return (d ? d + "d " : "") + `${p(Math.floor(s / 3600) % 24)}:${p(Math.floor(s / 60) % 60)}:${p(s % 60)}`;
}
const cut = (s, n) => s.length > n ? s.slice(0, n - 1) + "…" : s, cutLeft = (s, n) => s.length > n ? "…" + s.slice(1 - n) : s;

/** user, host, folder, branch and root from a prompt. Only what is really written there. */
function readPrompt(head) {
  const p = { root: /#\s*$/.test(head) }, h = head.replace(/㉿/g, "@").replace(/^\((?!.*@.*\))[^)]*\)\s*/, "").replace(/^\[[\d.:]+\]\s*/, "");
  const at = /(?:^|[\s(\[─])([\w.\-\\]+)@([\w.\-]+)/.exec(h), marks = "[^\\w)\\]›>/]{0,6}", end = "[)\\]›]";
  if (at) { [, p.user, p.host] = at; if (p.user === "root") p.root = true; }
  const rest = at ? h.slice(at.index + at[0].length) : h, folder = "((?:~|\\/)[^\\s$#%>❯»()\\[\\]‹›|\ue0b0{}]*)";
  const w = !at && /^(?:PS )?([A-Za-z]:\\[^>]*)>/.exec(h), arrow = /^➜ {2}([\w.\-~\/]+) /.exec(h);
  p.dir = w ? w[1].trim() : new RegExp("(?:^|[\\s:(\\[{\ue0b0])" + folder).exec(rest)?.[1] || arrow?.[1] || (at && /^[:\s]+([\w.\-]+)(?=\]|\s\()/.exec(rest)?.[1]) || "";
  if (!at) p.root = p.root && !/^[\w.\-]*=#/.test(h);
  p.git = /\ue0a0 ?([\w.\-/]+)/.exec(h)?.[1] || /git:\(([\w.\-/]+)/.exec(h)?.[1] || new RegExp("‹([\\w.\\-/]+)" + marks + "›").exec(h)?.[1]
    || new RegExp("(?:~|/|\\]|\\w)\\s*[\\[(]([\\w.\\-/]+)" + marks + end + "\\]?\\s*[^\\w\\s]?\\s*[$#%❯➜>»]\\s*$").exec(h)?.[1] || "";
  return p;
}
/** What the line shows for a terminal: also for the tooltip of its tab and the header in grid and split view. */
function infoOf(t) {
  const i = t.info, live = i.status === "connected" || i.status === "running", o = {}, w = live ? t.where : null, r = t.run?.inner ? null : t.run, d = t.done, k = kubeNow(t);
  o.name = [`${i.title}${i.protocol && i.protocol !== "ssh" ? " · " + i.protocol.toUpperCase() : ""}`, `${i.title}: ${String(i.protocol || "").toUpperCase()} ${i.username ? i.username + "@" : ""}${i.host || ""}${i.port ? ":" + i.port : ""}. Click for its settings`];
  if (w && (w.user || w.dir)) o.who = [`${w.far ? "↪ " : ""}${w.user ? w.user + "@" + w.host : ""}${w.user && w.dir ? ":" : ""}${cutLeft(w.dir || "", 34)}`, `${w.far ? "You went further from " + (i.host || i.title) + ". " : ""}${w.user ? w.user + "@" + w.host + " " : ""}${w.dir || ""}. Click for folder commands`];
  if (w?.git) o.git = ["⑂ " + cut(w.git, 26), "Git branch: " + w.git + ". Click for Git commands"];
  if (k) o.kube = [cut(kubeText(k), 60), k.tip + "\nClick for commands", k.old ? "bad" : ""];
  if (live && r && performance.now() - r.from > 1500) o.cmd = [`▶ ${cut(r.cmd, 26)} ${took(performance.now() - r.from)}`, `Runs for ${took(performance.now() - r.from)}: ${cut(r.cmd, 300)}`, "run"];
  else if (live && d) o.cmd = [`${d.code === 0 ? "✔ " : d.code > 0 ? "✖ " + d.code + " " : "⏱ "}${took(d.ms)}`, `${cut(d.cmd, 300)}\n${took(d.ms)}${d.code != null ? ", exit code " + d.code + exitWord(d.code) : ""}. Click for its output as a table or tree`, d.code === 0 ? "ok" : d.code > 0 ? "bad" : ""];
  if (live && d?.errs && !r) o.errs = [`${d.errs}${d.errs > 98 ? "+" : ""} error${d.errs === 1 ? "" : "s"}`, `Lines with an error in the output of: ${cut(d.cmd, 200)}. Click to go to the last one`, "bad"];
  const tn = i.tunnels || [], up = tn.filter(x => x.running).length;
  if (live && tn.length) o.tun = [`⇄ ${up}/${tn.length}`, `${up} of ${tn.length} port forwards run${up < tn.length ? ": " + tn.filter(x => !x.running).map(x => `${x.type} ${x.listen_port}${x.error ? " " + x.error : ""}`).join("; ") : ""}. Click to test them`, up < tn.length ? "bad" : ""];
  if (live && i.via) o.via = ["via " + cut(i.via, 28), "The connection goes through " + i.via];
  if (i.recording || i.logging) o.rec = [[i.recording && "● REC", i.logging && "▤ LOG"].filter(Boolean).join(" "), [i.recording && "Your typing is recorded as a macro", i.logging && "The output is written to a log file"].filter(Boolean).join(". "), i.recording ? "bad" : ""];
  if (live && i.latency_ms != null) o.ping = [`${i.latency_ms < 10 ? i.latency_ms.toFixed(1) : Math.round(i.latency_ms)} ms`, "Round trip to the server", i.latency_ms > 300 ? "bad" : ""];
  if (live) { o.graph = ["", "Output of the last 40 seconds"]; o.rate = ["↓ " + hudRate(t.hud?.secs.at(-1) || 0), `Received ${hudRate(i.bytes_in || 0).slice(0, -2)}, sent ${hudRate(i.bytes_out || 0).slice(0, -2)}`]; }
  if (live && i.connected_at) o.up = ["UP " + hudTime(i.connected_at), "Signed in " + new Date(i.connected_at * 1000).toLocaleString()];
  o.size = [`${t.term.cols}×${t.term.rows}`, "Columns × lines"];
  return o;
}
const exitWord = c => ({ 1: " (general error)", 2: " (wrong use)", 126: " (may not be executed)", 127: " (command not found)", 130: " (stopped with Ctrl+C)", 137: " (killed, often out of memory)", 139: " (crashed)", 143: " (ended by a signal)" })[c] || "";
function hudDraw(t) {
  const h = $(".hud", t.wrap); if (!t.hud) return;
  const grid = !$("#terms").classList.contains("view-tabs");
  if (!h?.offsetParent && !(grid && t.wrap.offsetParent)) return;
  if (t.term.buffer.active.type !== "alternate" && (t.info.status === "connected" || t.info.status === "running")) ops.where(t);
  const o = infoOf(t);
  if (grid) { const x = $(".thx", t.wrap), s = ["who", "kube", "cmd", "errs"].filter(k => o[k] && infoShown(k) && infoOn()).map(k => o[k][0]).join("  ·  "); if (x && x.textContent !== s) x.textContent = s; return; }
  h.classList.toggle("as-root", !!t.where?.root && t.info.status === "connected");
  for (const e of $$("[data-i]", h)) {
    const v = infoShown(e.dataset.i) ? o[e.dataset.i] : null;
    e.hidden = !v; if (!v) { if (e.textContent) e.textContent = ""; continue; }
    if (e.tagName !== "CANVAS" && e.textContent !== v[0]) e.textContent = v[0];
    if (e.title !== v[1] && !e._title) e.title = v[1]; else if (e._title) e._title = v[1];
    const c = v[2] || ""; if (e.dataset.c !== c) e.dataset.c = c;
  }
  if (!o.graph || !infoShown("graph")) return;
  const q = t.hud.secs, css = getComputedStyle(document.body), c1 = css.getPropertyValue("--acc").trim(), c2 = css.getPropertyValue("--acc2").trim(), sig = q.join() + c1 + c2;
  if (sig === t.hud.sig) return;                            // nothing new: nothing is drawn
  t.hud.sig = sig;
  const c = $("canvas", h), g = c.getContext("2d"), W = c.width, H = c.height, max = Math.log(1 + Math.max(200, ...q)), w = W / HUD_N;
  g.clearRect(0, 0, W, H);
  g.fillStyle = c2; g.globalAlpha = 0.35; g.fillRect(0, H - 1, W, 1); g.globalAlpha = 1;
  q.forEach((n, i) => { if (!n) return; const y = Math.max(2, Math.log(1 + n) / max * (H - 1)); g.fillStyle = i === q.length - 1 ? c1 : c2; g.fillRect(W - (q.length - i) * w, H - y, w - 1, y); });
}

// ---- a click on a fact leads to what you do next. Commands only open filled in or are typed at the prompt
function infoClick(e, t) {
  const k = e.target.closest("[data-i]")?.dataset.i; if (!k) return;
  if (t.id !== S.active) activate(t.id);
  const cmd = (titles, values) => titles.map(x => [x, () => deck({ title: x, values })]);
  const copy = s => [`Copy  ${cut(s, 40)}`, () => { clipWrite(s); toast("Copied", "ok", "", 1000); }], w = t.where || {}, kb = kubeNow(t) || {};
  const path = w.dir && !/^[~A-Za-z]:?\\/.test(w.dir) ? w.dir : "", show = items => { e.stopPropagation(); menu(e, items, false); };
  if (k === "name") return tabSettings(t);
  if (k === "who") return show([...(w.dir ? [copy(w.dir)] : []), ...(w.host ? [copy(w.host)] : []), "-", ...(path ? cmd(["Biggest folders", "Biggest files", "Files changed in the last hour"], { path }) : []), ...cmd(["Load, memory, disk in one view", "Failed services"], {}), "-", ["Open file transfer for this session", () => runAction("tabFiles")]]);
  if (k === "git") return show([copy(w.git), "-", ...cmd(["State in short", "Last commits as a graph", "What changed since the last commit", "Branches, newest first"], {})]);
  if (k === "kube") { const v = { ctx: kb.ctx || "", ns: kb.ns || "" }; return show([...kubeMenu(t), "-", ...cmd(["List pods with node and IP", "Pods that are not healthy, all namespaces", "Pods sorted by restarts", "Warning events, newest last", "Load of nodes"], v), "-",
    ["Kubernetes panel", () => { showPanel("kube"); $("#kube-ctx").value = v.ctx; $("#kube-ns").value = v.ns; }]]); }
  if (k === "cmd") return t.run ? show([copy(t.run.cmd)]) : outputView();
  if (k === "errs") return jump("error", -1);
  if (k === "tun") return checkTunnels(t);
  if (k === "rec") return show([...(t.info.recording ? [["Stop macro recording", () => recordMacro(t)]] : []), ...(t.info.logging ? [["Stop logging", () => tabAction(t.id, "log_stop")]] : []), ["Session logs…", () => logsDlg()]]);
  if (k === "graph" || k === "rate" || k === "up" || k === "size" || k === "via" || k === "ping") return infoMenu(e);
}
function infoMenu(e) {
  const flip = k => setSetting({ info_hide: infoShown(k) ? [...(S.settings.info_hide || []), k] : (S.settings.info_hide || []).filter(x => x !== k) });
  menu(e, [...Object.entries(INFO).map(([k, [n]]) => [ck(infoShown(k)) + n, () => flip(k)]), "-", ["Show everything", () => setSetting({ info_hide: [] })], ["Hide the info line", () => setInfoLine(false)]], false);
}
setInterval(() => {
  for (const t of S.tabs.values()) if (t.hud) { t.hud.secs.push(t.hud.now); t.hud.now = 0; if (t.hud.secs.length > HUD_N) t.hud.secs.shift(); }
  const a = S.tabs.get(S.active), io = $("#st-io"), kb = n => n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : (n / 1024).toFixed(1) + " KB";
  if (a && io && !document.hidden) { const s = `↓${kb(a.info.bytes_in || 0)} ↑${kb(a.info.bytes_out || 0)}`; if (io.textContent !== s) io.textContent = s; }
  if (document.hidden || !infoOn()) return;
  for (const t of S.tabs.values()) hudDraw(t);
}, 1000);
