/* DVSynq frontend - vanilla JS, xterm.js 6 (vendored, offline). Built by Dheeraj. */
"use strict";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const S = {
  state: null, settings: null, tabs: new Map(), order: [], active: null, view: "tabs", multiexec: false,
  panel: null, sftp: { tab: null, path: "." }, agentBusy: false, cmdHist: [], cmdIdx: -1, collapsed: new Set(), expanded: new Set(),
  diag: {}, msgs: new Map(),
};

// ------------------------------------------------------------------ API
/** A request that was on its way while AI features were turned off. */
class AiIsOff extends Error { }
async function api(path, opts = {}) {
  const o = { method: opts.method || (opts.body !== undefined ? "POST" : "GET"), headers: {} };
  if (opts.body instanceof FormData) o.body = opts.body;
  else if (opts.body !== undefined) { o.body = JSON.stringify(opts.body); o.headers["Content-Type"] = "application/json"; }
  const r = await fetch(path, o);
  const ct = r.headers.get("Content-Type") || "";
  const d = ct.includes("json") ? await r.json() : await r.text();
  // throws: false - the caller reads the error itself, also with a status such as 409 "already exists"
  if (d && d.error ? opts.throws !== false : !r.ok) throw new (d && d.ai_off ? AiIsOff : Error)((d && d.error) || r.statusText);
  return d;
}
const post = (p, b) => api(p, { body: b ?? {} });
function toast(msg, level = "info", link = "", ms = 6000) {
  const t = document.createElement("div");
  t.className = "toast " + level;
  t.innerHTML = esc(msg) + (link ? ` <a href="#" data-l="${esc(link)}">open</a>` : "");
  t.onclick = e => { if (e.target.dataset.l) { e.preventDefault(); const l = e.target.dataset.l; l.startsWith("launch:") ? launch("explorer", l.slice(7)) : window.open(l, "_blank"); } t.remove(); };
  $("#toasts").append(t);
  setTimeout(() => t.remove(), level === "error" || link ? ms * 2 : ms);
}
/** Runs a handler and shows its error. What fails only because its window was closed in the meantime is of no interest. */
const guard = fn => async (...a) => { const done = working(a[0]), win = a[0] instanceof Event ? a[0].target.closest?.(".overlay") : null; let ok = false; try { const r = await fn(...a); ok = true; return r; } catch (e) { if (e instanceof TypeError) { if (win && !win.isConnected) return; console.error(e.stack); } toast(e.message, "error"); } finally { done(ok); } };

// ------------------------------------------------------------------ WebSocket
let ws, wsRetry = 0;
function connectWS() {
  ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");
  ws.onopen = () => { wsRetry = 0; sendUI(); wsSend({ t: "agent_state" }); };   // shows a running task again after a reload
  ws.onmessage = e => { try { onEvent(JSON.parse(e.data)); } catch (err) { console.error(err); } };
  ws.onclose = () => { stopRouting("Terminal link lost."); setTimeout(connectWS, Math.min(5000, 300 * ++wsRetry)); };
}
const wsSend = m => ws && ws.readyState === 1 && ws.send(JSON.stringify(m));
function sendUI() {
  wsSend({ t: "ui_state", active_tab: S.active, selected_tabs: selectedTabs(), view: S.view });
}

/** What a terminal says by itself when a program asks: cursor position, kind of terminal, colours, focus. */
const ANSWER = /^\x1b(?:\[[?>=]?[\d;]*(?:\$y|[cRntIO])|\]|P)/;
/** Writes output with the time when each piece arrived, and tells the engine what is on the screen, so a flood waits on the server and not in this window (outbox.py). */
function drawn(t, d, at, ack = true) {
  const n = d.length, tell = () => { if (!ack) return; t.told = (t.told || 0) + n; if (t.told >= 30000) { wsSend({ t: "ack", tab: t.id, n: t.told }); t.told = 0; } }, hidden = document.hidden;
  const list = at?.length ? at : [[Date.now(), n]];
  if (!ack) t.again = (t.again || 0) + 1;        // earlier output, drawn a second time
  for (let i = 0, p = 0; i < list.length; i++) {
    const last = i === list.length - 1, piece = last ? d.slice(p) : d.slice(p, p += list[i][1]);
    t.ats.push(list[i][0]); t.term.write(piece, () => { t.ats.shift(); if (last && !ack) t.again--; if (last && !hidden) tell(); });
  }
  if (hidden) tell();      // a minimized window draws late: do not hold the server up
}
function onEvent(m) {
  switch (m.t) {
    case "out": { const t = S.tabs.get(m.tab); if (t) { drawn(t, m.d, m.at); hudData(t, m.d.length); if (m.tab !== S.active && !t.activity) { t.activity = true; markActivity(m.tab); } } break; }
    case "replay":
      ensureTab(m.tab);
      if (!S.active) activate(m.tab.id);
      drawn(S.tabs.get(m.tab.id), m.d, m.at, false);
      break;
    case "tab_opened": ensureTab(m.tab); activate(m.tab.id, true); break;
    case "tab": ensureTab(m.tab); if (typeof panelVisible === "function" && panelVisible("tunnels")) renderTunnels(); break;
    case "tab_closed": removeTab(m.tab); break;
    case "need_password": if (m.inline) { const t = S.tabs.get(m.tab); if (t) activate(m.tab, true); } else askPassword(m); break;
    case "sessions": S.state.sessions = m.data; renderSessions(); break;
    case "identities": S.state.identities = m.data; break;
    case "browser_auth": $("#a-prov")?.dispatchEvent(new CustomEvent("account", {detail: m})); break;
    case "settings": S.settings = m.settings; applySettings(); break;
    case "tunnels": refreshTunnels(); break;
    case "snippets": reloadState(["snippets"]); break;
    case "macros": S.state.macros = m.data; renderMacros(); break;
    case "layouts": S.state.layouts = m.data.filter(x => x !== "__last__"); break;
    case "documents": if (panelVisible("docs")) renderDocs(); break;
    case "kb": if (panelVisible("kb")) kbSearch(); break;
    case "input_rejected": stopRouting(m.msg); break;
    case "toast": toast(m.msg, m.level, m.link); break;
    case "ui": uiAction(m); if (m.action === "focus" && m.tab) activate(m.tab); break;
    case "history": historyChanged(); break;
    case "xfer": typeof xfProgress === "function" && xfProgress(m); break;
    case "agent": agentEvent(m); break;
    case "script_log": scriptOut(m.msg + "\n"); break;
    case "script_done": scriptOut(`\n--- ${m.status} ---\n${m.output || ""}`); toast(`Script ${m.status}`, m.status === "finished" ? "ok" : "warn"); break;
  }
}

async function reloadState(keys) {
  const st = await api("/api/state");
  if (!keys) S.state = st; else keys.forEach(k => S.state[k] = st[k]);
  if (!keys || keys.includes("snippets")) { renderSnippets(); renderButtonBar(); }
}

// ------------------------------------------------------------------ themes (app + terminal)
const P = (bg, fg, cur, sel, c) => ({ background: bg, foreground: fg, cursor: cur, cursorAccent: bg, selectionBackground: sel,
  black: c[0], red: c[1], green: c[2], yellow: c[3], blue: c[4], magenta: c[5], cyan: c[6], white: c[7],
  brightBlack: c[8], brightRed: c[9], brightGreen: c[10], brightYellow: c[11], brightBlue: c[12], brightMagenta: c[13], brightCyan: c[14], brightWhite: c[15] });
const THEMES = {
  dvsynq: P("#07090D", "#E6F1F7", "#00E5FF", "#3b1f63", ["#141a24", "#ff5d7a", "#2ee59d", "#ffc857", "#3aa0ff", "#A855F7", "#00E5FF", "#d7e3ee", "#5c6b80", "#ff8199", "#6effc0", "#ffe08a", "#7cc0ff", "#c99bff", "#6ff3ff", "#ffffff"]),
  midnight: P("#0b0e14", "#d6deeb", "#7fdbca", "#264f78", ["#1e2430", "#ef5350", "#22da6e", "#ffd866", "#82aaff", "#c792ea", "#21c7a8", "#d6deeb", "#637777", "#ff6e6e", "#5af78e", "#f4f99d", "#9cc4ff", "#e1acff", "#7fdbca", "#ffffff"]),
  // white background, Windows-console-like ANSI colours darkened for contrast on white (WCAG AA)
  white: P("#ffffff", "#1b1b1b", "#0067c0", "#add6ff", ["#1b1b1b", "#c42b1c", "#0f7b0f", "#8a5a00", "#0037da", "#881798", "#007a87", "#5c5c5c", "#767676", "#e74856", "#13a10e", "#9d5d00", "#3b78ff", "#b4009e", "#0e8a99", "#1b1b1b"]),
  "one-half-light": P("#fafafa", "#383a42", "#4f525d", "#bfceff", ["#383a42", "#e45649", "#4b974a", "#b57c01", "#0184bc", "#a626a4", "#0997b3", "#fafafa", "#4f525d", "#d2666e", "#708f59", "#9d8454", "#5191c7", "#ae69c3", "#4796a0", "#ffffff"]),
  campbell: P("#0c0c0c", "#cccccc", "#ffffff", "#264f78", ["#0c0c0c", "#c50f1f", "#13a10e", "#c19c00", "#2756e0", "#9a3ba8", "#3a96dd", "#cccccc", "#767676", "#e74856", "#16c60c", "#f9f1a5", "#3b78ff", "#ba14a6", "#61d6d6", "#f2f2f2"]),
  putty: P("#000000", "#bbbbbb", "#00ff00", "#555555", ["#000000", "#c01414", "#00bb00", "#bbbb00", "#5757d2", "#bb00bb", "#00bbbb", "#bbbbbb", "#555555", "#ff5555", "#55ff55", "#ffff55", "#5555ff", "#ff55ff", "#55ffff", "#ffffff"]),
  "solarized-light": P("#fdf6e3", "#586e75", "#586e75", "#eee8d5", ["#073642", "#dc322f", "#7d9000", "#aa8100", "#268bd2", "#d33682", "#27978f", "#eee8d5", "#002b36", "#cb4b16", "#586e75", "#657b83", "#7b8b8d", "#6c71c4", "#7a8686", "#fdf6e3"]),
  "solarized-dark": P("#002b36", "#839496", "#93a1a1", "#073642", ["#073642", "#dc322f", "#859900", "#b58900", "#268bd2", "#d33682", "#2aa198", "#eee8d5", "#586e75", "#cb4b16", "#859900", "#b58900", "#268bd2", "#6c71c4", "#2aa198", "#fdf6e3"]),
  dracula: P("#282a36", "#f8f8f2", "#f8f8f2", "#44475a", ["#21222c", "#ff5555", "#50fa7b", "#f1fa8c", "#bd93f9", "#ff79c6", "#8be9fd", "#f8f8f2", "#6272a4", "#ff6e6e", "#69ff94", "#ffffa5", "#d6acff", "#ff92df", "#a4ffff", "#ffffff"]),
  nord: P("#2e3440", "#d8dee9", "#d8dee9", "#434c5e", ["#3b4252", "#bf616a", "#a3be8c", "#ebcb8b", "#81a1c1", "#b48ead", "#88c0d0", "#e5e9f0", "#4c566a", "#bf616a", "#a3be8c", "#ebcb8b", "#81a1c1", "#b48ead", "#8fbcbb", "#eceff4"]),
  "high-contrast": P("#000000", "#ffffff", "#ffff00", "#1aebff", ["#000000", "#ff6b6b", "#3ff23f", "#ffff00", "#6fa8ff", "#ff6bff", "#1aebff", "#ffffff", "#c0c0c0", "#ff8a8a", "#7dff7d", "#ffff80", "#9cc4ff", "#ff9cff", "#80f7ff", "#ffffff"]),
  matrix: P("#000800", "#33ff66", "#33ff66", "#0f4f1f", ["#001100", "#ff5555", "#33ff66", "#ccff66", "#33ccff", "#cc66ff", "#33ffcc", "#b7f7b7", "#336633", "#ff7777", "#66ff99", "#eeff99", "#66ddff", "#dd99ff", "#66ffdd", "#ffffff"]),
  graphite: P("#17181a", "#e4e6e9", "#8ab4f8", "#36435a", ["#27292d", "#f28b82", "#81c995", "#e6c07b", "#8ab4f8", "#c9a5f7", "#78d0db", "#d5d8dc", "#7b8088", "#ffa29a", "#a0dcae", "#f5d695", "#adcbfa", "#dcc2fb", "#9ee1e9", "#ffffff"]),
  paper: P("#fbf8f1", "#2b2721", "#94411f", "#e6d9b8", ["#2b2721", "#a8281e", "#3f6b2c", "#7f5500", "#2a5a94", "#83407f", "#1e6a6a", "#5f584b", "#7a7264", "#bf3428", "#467a30", "#8a5e00", "#336bb0", "#964c91", "#247676", "#2b2721"]),
  arctic: P("#ffffff", "#17222e", "#0b63c4", "#c6defa", ["#17222e", "#bd2236", "#0e7048", "#875400", "#0b5fc0", "#7a3cb8", "#0a7078", "#526476", "#6e7f90", "#cf3348", "#12805a", "#946000", "#1f74d6", "#8d4fcb", "#0e7f88", "#17222e"]),
  "deep-sea": P("#081e2b", "#dcedf3", "#2dd4bf", "#17506a", ["#123243", "#ff8080", "#4ade9b", "#f5c563", "#5cb8f5", "#c3a0ff", "#2dd4bf", "#cfe3ea", "#6d8f9e", "#ff9f9f", "#7eeab8", "#ffd98a", "#8ccdfa", "#d8c0ff", "#73e8d8", "#ffffff"]),
  pine: P("#18201c", "#dfe6da", "#a3c585", "#3a5146", ["#27332d", "#ea8f80", "#a3c585", "#dfbd72", "#8fb8d8", "#cba6d0", "#87c5b8", "#d3dbce", "#75857b", "#f5a99c", "#bbd9a1", "#ecd193", "#afcfe6", "#dcc0e0", "#a8d8cd", "#ffffff"]),
  ember: P("#1a1412", "#f3e6dc", "#ffa94d", "#5c3d22", ["#31251f", "#ff7f6e", "#a9cf6b", "#ffd166", "#82b1e8", "#e29ad0", "#7fcfc0", "#e6d6ca", "#8c766a", "#ff9f92", "#c2e08c", "#ffe08f", "#a6c9f2", "#efb8e1", "#a3e0d5", "#ffffff"]),
  aurora: P("#0f0d1f", "#ebe8fa", "#7cf5c4", "#43357a", ["#211d3b", "#ff7fa3", "#7cf5a4", "#ffd479", "#80a8ff", "#c49bff", "#6fe6ee", "#dcd8f0", "#7c75a3", "#ff9dba", "#a5fbc2", "#ffe3a3", "#a9c4ff", "#d9bfff", "#9cf1f6", "#ffffff"]),
  ink: P("#ffffff", "#111111", "#111111", "#d4d4d4", ["#111111", "#b3201f", "#17692c", "#7d5200", "#1d4f91", "#70367c", "#1b666b", "#595959", "#737373", "#c93a34", "#237d3b", "#8c5f00", "#2f66b0", "#864794", "#26777d", "#111111"]),
  blueprint: P("#0d2649", "#eaf3ff", "#ffffff", "#33639f", ["#1a3b6b", "#ffa39a", "#8ff0b5", "#ffe07a", "#93c8ff", "#dcb8ff", "#85e8f2", "#dbe8f9", "#7f9cc4", "#ffbdb6", "#b2f7cd", "#ffeba6", "#b7daff", "#e9d1ff", "#aef1f7", "#ffffff"]),
  linen: P("#fcfbf9", "#24211d", "#5141ad", "#dcd8f6", ["#24211d", "#a62f3c", "#2c6a33", "#7d5500", "#28549c", "#6c3f9e", "#17665a", "#5d574e", "#7b7469", "#b63c49", "#34743b", "#875e00", "#2f60b3", "#7a4bb0", "#1c7063", "#24211d"]),
  "clear-sight": P("#12161b", "#eef2f5", "#f0e442", "#2d4d68", ["#242b33", "#ff9440", "#56b4e9", "#f0e442", "#8c9eff", "#e6a5cf", "#5fd6c0", "#dde3e9", "#7d8994", "#ffb27a", "#8accf2", "#f7ef86", "#b0bcff", "#f2c6e2", "#93e5d5", "#ffffff"]),
};
THEMES.light = THEMES["one-half-light"];
// app theme -> [label, isLight, default terminal scheme, swatch colours, style of the shapes: flat | line | pill | block | glow (app.css); none = as always]
const APP_THEMES = {
  "dvsynq": ["DVSynq (brand default) – midnight black, cyan, violet", false, "dvsynq", ["#0D1118", "#07090D", "#00E5FF", "#A855F7"]],
  "system": ["System (follow Windows light/dark)", null, null, ["#ffffff", "#f3f3f3", "#0067c0", "#202020"]],
  "windows-light": ["Windows light – white, system colours", true, "white", ["#ffffff", "#f3f3f3", "#0067c0", "#1b1b1b"]],
  "windows-dark": ["Windows dark", false, "campbell", ["#2b2b2b", "#202020", "#4cc2ff", "#ffffff"]],
  "light": ["GitHub light", true, "one-half-light", ["#ffffff", "#f6f8fa", "#0969da", "#1f2328"]],
  "midnight": ["Midnight", false, "midnight", ["#161b22", "#0d1117", "#2f81f7", "#e6edf3"]],
  "solarized-light": ["Solarized light", true, "solarized-light", ["#fdf6e3", "#eee8d5", "#268bd2", "#586e75"]],
  "solarized-dark": ["Solarized dark", false, "solarized-dark", ["#002b36", "#00252e", "#268bd2", "#93a1a1"]],
  "dracula": ["Dracula", false, "dracula", ["#282a36", "#21222c", "#bd93f9", "#f8f8f2"]],
  "nord": ["Nord", false, "nord", ["#2e3440", "#272c36", "#88c0d0", "#eceff4"]],
  "high-contrast": ["High contrast", false, "high-contrast", ["#000000", "#000000", "#1aebff", "#ffffff"]],
  "matrix": ["Matrix", false, "matrix", ["#051205", "#020a02", "#22c55e", "#b7f7b7"]],
  "graphite": ["Graphite \u2013 neutral grey, quiet and flat", false, "graphite", ["#1b1c1f", "#141517", "#8ab4f8", "#e8e9eb"], "flat"],
  "linen": ["Linen \u2013 light with warm sides, soft violet and quiet headings", true, "linen", ["#fcfbf9", "#f1ebe6", "#5141ad", "#24211d"], "soft"],
  "paper": ["Paper \u2013 warm white, for long reading", true, "paper", ["#fbf8f1", "#f4f0e7", "#94411f", "#2b2721"], "line"],
  "arctic": ["Arctic \u2013 cool white with soft round shapes", true, "arctic", ["#ffffff", "#eef3f8", "#0b63c4", "#17222e"], "pill"],
  "deep-sea": ["Deep sea \u2013 navy with teal, round", false, "deep-sea", ["#0b2331", "#071a26", "#2dd4bf", "#e1f0f5"], "pill"],
  "pine": ["Pine \u2013 quiet green, easy on the eyes", false, "pine", ["#1b2420", "#151c18", "#a3c585", "#e2e8dd"], "flat"],
  "ember": ["Ember \u2013 warm dark with amber blocks", false, "ember", ["#211916", "#181210", "#ffa94d", "#f5e9e0"], "block"],
  "aurora": ["Aurora \u2013 violet and green with a glow", false, "aurora", ["#151228", "#0e0c1c", "#7cf5c4", "#ece9fb"], "glow"],
  "ink": ["Ink \u2013 black on white, colour only for a status", true, "ink", ["#ffffff", "#f7f7f7", "#111111", "#111111"], "line"],
  "blueprint": ["Blueprint \u2013 engineering blue on a grid", false, "blueprint", ["#112c54", "#0c2344", "#ffffff", "#eef5ff"], "block"],
  "clear-sight": ["Clear sight \u2013 safe for colour blindness", false, "clear-sight", ["#171c22", "#101418", "#56b4e9", "#f2f5f8"], "line"],
};
const TERM_SCHEMES = { auto: "Match app theme", dvsynq: "DVSynq brand", white: "White (system colours)", "one-half-light": "One Half Light", campbell: "Campbell (Windows Terminal)",
  putty: "PuTTY classic", midnight: "Midnight", "solarized-light": "Solarized light", "solarized-dark": "Solarized dark", dracula: "Dracula", nord: "Nord", "high-contrast": "High contrast", matrix: "Matrix",
  graphite: "Graphite", linen: "Linen", paper: "Paper", arctic: "Arctic", "deep-sea": "Deep sea", pine: "Pine", ember: "Ember", aurora: "Aurora", ink: "Ink", blueprint: "Blueprint", "clear-sight": "Clear sight" };
const darkMQ = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null;
const forcedMQ = window.matchMedia ? matchMedia("(forced-colors: active)") : null;
forcedMQ && forcedMQ.addEventListener && forcedMQ.addEventListener("change", () => S.settings && applySettings());
function resolvedAppTheme() {
  // Windows High Contrast: follow the OS (white CLI for a light contrast theme, black for a dark one)
  if (forcedMQ && forcedMQ.matches) return darkMQ && !darkMQ.matches ? "windows-light" : "high-contrast";
  const t = S.settings.theme || "dvsynq";
  if (t === "system") return darkMQ && darkMQ.matches ? "windows-dark" : "windows-light";
  return APP_THEMES[t] ? t : "dvsynq";
}
function termTheme() {
  const ts = S.settings.term_theme || "auto";
  if (ts !== "auto" && THEMES[ts]) return THEMES[ts];
  return THEMES[APP_THEMES[resolvedAppTheme()][2]] || THEMES.dvsynq;
}
darkMQ && darkMQ.addEventListener && darkMQ.addEventListener("change", () => S.settings && S.settings.theme === "system" && applySettings());
let settingsShown = "", viewShown = "";
function applySettings() {
  Motion.apply(S.settings.motion);
  const st = S.settings, app = resolvedAppTheme(), { ai, info_hide, info_line, tree_hosts, futuristic, ...look } = st;
  const all = JSON.stringify(st) + app + !!forcedMQ?.matches, view = JSON.stringify(look) + app;      // a change arrives twice, as the answer and as news to all windows: draw it once
  if (all === settingsShown) return;
  settingsShown = all;
  document.body.className = "theme-" + app + (APP_THEMES[app][1] ? " is-light" : "") + (APP_THEMES[app][4] ? " st st-" + APP_THEMES[app][4] : "");
  const tt = termTheme();
  document.documentElement.classList.toggle("tree-hosts", !!st.tree_hosts);
  if (view !== viewShown) { viewShown = view; for (const t of S.tabs.values()) { applyTabView(t, true); LineTimes.paint(t); } }
  syncTypography();
  applyAi();
  applyFuture();
  $("#agent-mode").value = st.ai.mode;
  $("#agent-model").title = "Change the AI model"; $("#agent-model").textContent = `${st.ai.provider} · ${st.ai.model}${st.ai.has_key || ["ollama", "lmstudio", "custom"].includes(st.ai.provider) ? "" : "  ⚠ no API key (Settings → AI)"}`;
  const cst = st.ai.profiles?.[st.ai.provider]?.custom;
  $("#st-ai").textContent = `AI: ${cst ? (cst.local ? "🖥 " : "") + cst.name : st.ai.provider}/${st.ai.model.split("/").pop()} · ${st.ai.mode}`;
  // Mirroring is armed only by explicit confirmation in this window.
}
const setTheme = guard(async (theme, term_theme) => {
  const body = { theme }; if (term_theme) body.term_theme = term_theme;
  S.settings = await post("/api/settings", body); applySettings();
});
/** All themes as small pictures. A click applies one at once; terminal colours can differ from the window. */
function themeDlg() {
  const card = ([k, v]) => {
    const real = k === "system" ? (darkMQ?.matches ? "windows-dark" : "windows-light") : k, t = THEMES[APP_THEMES[real][2]], [bar, bg, acc] = v[3], [name, about = ""] = v[0].split(" – ");
    return `<button class="thc p-${v[4] || "std"}" data-v="${k}" data-kind="${APP_THEMES[real][1] ? "light" : "dark"}" title="${esc(v[0])}" style="--b:${bar};--g:${bg};--a:${acc};--t:${t.background};--f:${t.foreground}">
      <span class="thp"><span class="thb"><i class="on"></i><i></i><i></i></span><span class="tht"><span style="color:${t.green}">web-01</span> <span style="color:${t.blue}">~/app</span> $ status<br><span style="color:${t.green}">ready</span> <span style="color:${t.yellow}">waiting</span> <span style="color:${t.red}">failed</span></span></span>
      <b>${esc(name)}</b><small>${esc(about)}</small></button>`;
  };
  const rank = (k, v) => k === "dvsynq" ? 0 : k === "system" ? 1 : v[4] ? 2 : 3;
  const m = modal("◐ Themes", `<div class="row" id="th-kind"><div class="seg">${[["", "All"], ["dark", "Dark"], ["light", "Light"]].map(([k, n]) => `<button data-k="${k}" class="${k ? "" : "on"}">${n}</button>`).join("")}</div><span class="grow"></span>
    <label for="th-term">Terminal colours</label><select id="th-term">${Object.entries(TERM_SCHEMES).map(([k, n]) => `<option value="${k}">${esc(n)}</option>`).join("")}</select></div>
    <div id="th-list">${Object.entries(APP_THEMES).sort(([a, x], [b, y]) => rank(a, x) - rank(b, y)).map(card).join("")}</div>`, [["Close", "primary", () => true]], { wide: true, cls: "th-win" });
  const mark = () => { const now = S.settings.theme || "dvsynq"; $$(".thc", m.el).forEach(b => { b.classList.toggle("sel", b.dataset.v === now); b.setAttribute("aria-pressed", b.dataset.v === now); }); $("#th-term", m.el).value = S.settings.term_theme || "auto"; };
  $$(".thc", m.el).forEach(b => b.onclick = async () => { await setTheme(b.dataset.v); mark(); });
  $("#th-term", m.el).onchange = async e => { await setTheme(S.settings.theme, e.target.value); mark(); };
  $$("#th-kind [data-k]", m.el).forEach(b => b.onclick = () => { $$("#th-kind [data-k]", m.el).forEach(x => x.classList.toggle("on", x === b)); $$(".thc", m.el).forEach(c => { c.hidden = !!b.dataset.k && c.dataset.kind !== b.dataset.k; }); });
  mark(); setTimeout(() => { const s = $(".thc.sel", m.el); s?.focus(); s?.scrollIntoView({ block: "nearest" }); }, 0);
}
function swatches(sel, kind) {
  const src = kind === "app" ? Object.entries(APP_THEMES).map(([k, v]) => [k, v[0], v[3]])
    : Object.entries(TERM_SCHEMES).map(([k, v]) => { const t = k === "auto" ? termTheme() : THEMES[k]; return [k, v, [t.background, t.red, t.green, t.blue, t.foreground]]; });
  return `<div class="theme-swatches" data-kind="${kind}">${src.map(([k, label, cols]) => `<div class="swatch ${k === sel ? "sel" : ""}" data-v="${k}" title="${esc(label)}"><div class="p">${cols.map(c => `<span style="background:${c}"></span>`).join("")}</div><div class="n">${esc(label)}</div></div>`).join("")}</div>`;
}

// ------------------------------------------------------------------ tabs
function ensureTab(info) {
  let t = S.tabs.get(info.id);
  if (!t) {
    const wrap = document.createElement("div");
    wrap.className = "tw"; wrap.dataset.id = info.id;
    wrap.innerHTML = `<div class="th"><span class="dot"></span><span class="tt"></span><span class="thx"></span><span class="grow"></span><button class="icon small" data-a="max" title="Focus">&#9634;</button></div><div class="hud" aria-hidden="true"></div><div class="tx"></div>`;
    $("#terms").append(wrap);
    const st = S.settings;
    const term = new Terminal({
      fontSize: st.font_size, fontFamily: st.font_family, scrollback: st.scrollback, cursorBlink: st.cursor_blink,
      theme: termTheme(), allowProposedApi: true, macOptionIsMeta: true, rightClickSelectsWord: false,
    });
    const fit = new FitAddon.FitAddon(), search = new SearchAddon.SearchAddon();
    term.loadAddon(fit); term.loadAddon(search);
    term.loadAddon(new WebLinksAddon.WebLinksAddon((e, uri) => window.open(uri, "_blank")));
    // Browser paste (Ctrl+V, Shift+Insert) must have the same guard as clipboard actions.
    wrap.addEventListener("paste", e => {
      const text = e.clipboardData?.getData("text/plain");
      if (text == null) return;
      e.preventDefault(); e.stopImmediatePropagation();
      const clean = cleanPaste(text);
      if (clean && allowPaste(t, clean)) term.paste(clean);
    }, true);
    term.open($(".tx", wrap));
    t = { id: info.id, info, term, fit, search, wrap, cols: 0, rows: 0 };
    S.tabs.set(info.id, t); S.order.push(info.id);
    term.onData(d => {
      if (t.again && ANSWER.test(d)) return;          // the server asked this long ago and has its answer: a second one would stand at the prompt
      if (t.info.status === "connected") t.info.bytes_out = (t.info.bytes_out || 0) + d.length;
      const tv = t.info.view || {};
      if (tv.backspace === "ctrl-h") d = d.replace(/\x7f/g, "\b");
      if (tv.local_echo === "on" && !S.multiexec && !["telnet", "raw"].includes(t.info.protocol)) term.write(d.replace(/\r/g, "\r\n"));
      if (S.multiexec) {
        if (info.id !== S.active || !mirrorValid()) return setMultiExec(false);
        sendRoute(S.mirror, d);
      } else { if (!ops.typed(t, d)) return; wsSend({ t: "in", tab: info.id, connection: t.info.connection_id, d }); }
    });
    ops.links(t); ops.reports(t); LineTimes.watch(t);
    let selT = 0;
    term.onSelectionChange(() => { const cs = (t.info.view || {}).copy_on_select; if ((cs ? cs === "on" : S.settings.copy_on_select) && term.hasSelection()) { clearTimeout(selT); selT = setTimeout(() => term.hasSelection() && clipWrite(term.getSelection()), 120); } });
    term.attachCustomKeyEventHandler(e => keyHandler(e, t));
    term.onBell(() => ringBell(t));
    let titleT = 0;                                      // some programs change the title many times a second: only the last one counts
    term.onTitleChange(title => { if (!(t.info.view || {}).remote_title || !title) return; clearTimeout(titleT); titleT = setTimeout(() => S.tabs.has(t.id) && tabAction(t.id, "rename", { title }), 200); });
    wrap.addEventListener("mousedown", () => activate(info.id));
    wrap.addEventListener("focusin", e => {
      if (S.active !== info.id && e.target.closest(".xterm") && wrap.offsetWidth) activate(info.id);
    });
    wrap.addEventListener("contextmenu", e => { e.preventDefault(); termMenu(e, t); });
    $("[data-a=max]", wrap).onclick = () => { setView("tabs"); activate(info.id); };
    new ResizeObserver(() => fitTab(t)).observe($(".tx", wrap));
  }
  const was = t.info && t.info.status;
  if (t.info && (t.info.connection_id !== info.connection_id || info.status !== "connected")) t.sel = false;
  t.info = info;
  if (S.active === info.id && typeof kubeTab === "function") kubeTab();
  applyTabView(t);
  if (was !== info.status) { clearTimeout(S._liveT); S._liveT = setTimeout(renderSessions, 150); }   // live marker in the tree
  if (was && was !== info.status && info.status === "closed") {   // PuTTY "Close window on exit"
    const coe = (info.view || {}).close_on_exit;
    if (coe === "always" || (coe === "clean" && /exited \(0\)|^closed$/.test(info.reason || ""))) setTimeout(() => S.tabs.has(info.id) && closeTab(info.id), 400);
  }
  if (info.color) t.wrap.style.setProperty("--tc", info.color); else t.wrap.style.removeProperty("--tc");
  t.wrap.classList.toggle("coloured", !!info.color);
  $(".tt", t.wrap).textContent = info.title;
  t.wrap.classList.toggle("prod", !!info.prod);
  $(".dot", t.wrap).className = "dot " + info.status;
  hudState(t, was);
  renderTabbar(); renderStatus(); updateEmpty(); typeof renderMultibar === "function" && renderMultibar();
  return t;
}
// per-session window / terminal settings (PuTTY Window, Appearance, Colours, Keyboard, Bell); "" / 0 = the global setting
function applyTabView(t, force) {
  const v = (t.info && t.info.view) || {}, st = S.settings, o = t.term.options;
  const key = JSON.stringify(v) + "|" + st.font_size + st.font_family + st.scrollback + st.cursor_blink + (st.term_theme || "") + (st.theme || "");
  if (!force && t.viewKey === key) return;
  t.viewKey = key;
  applyTypography(t);
  o.scrollback = +v.scrollback || st.scrollback;
  o.cursorStyle = v.cursor_style || "block";
  o.cursorBlink = v.cursor_blink ? v.cursor_blink === "on" : st.cursor_blink;
  o.convertEol = !!v.convert_eol;
  o.ignoreBracketedPasteMode = !!v.no_bracketed_paste;
  fitTab(t);
}
function ringBell(t) {
  const how = (t.info.view || {}).bell || S.settings.bell || "visual";
  if (how === "none") return;
  if (how === "sound") {
    try { const a = new (window.AudioContext || window.webkitAudioContext)(), o = a.createOscillator(), g = a.createGain(); o.frequency.value = 880; g.gain.value = 0.08; o.connect(g); g.connect(a.destination); o.start(); o.stop(a.currentTime + 0.12); } catch (e) { }
    return;
  }
  t.wrap.classList.add("bell"); setTimeout(() => t.wrap.classList.remove("bell"), 220);
}
function fitTab(t) {
  if (!t.wrap.offsetParent) return;
  LineTimes.room(t);
  const v = (t.info && t.info.view) || {};
  if (+v.cols > 0 || +v.rows > 0) {                      // PuTTY fixed window size. Only one of them set: the other one fits the tab
    const room = (+v.cols > 0 && +v.rows > 0 ? null : t.fit.proposeDimensions()) || { cols: 120, rows: 32 }, c = +v.cols || room.cols, r = +v.rows || room.rows;
    if (t.term.cols !== c || t.term.rows !== r) t.term.resize(c, r);
  } else {
    // Anchor the first visible buffer row across resizing and soft-wrap reflow.
    const buf = t.term.buffer.active, top = buf.viewportY;
    const atEnd = top >= buf.baseY;
    const marker = !atEnd && buf.type === "normal" ? t.term.registerMarker(top - buf.baseY - buf.cursorY) : null;
    try { t.fit.fit(); } catch (e) { marker?.dispose(); return; }
    // never let the last row hide under the bars below (DPI rounding on scaled Windows displays)
    const box = $(".tx", t.wrap).getBoundingClientRect(), scr = $(".xterm-screen", t.wrap);
    if (scr && t.term.rows > 2 && scr.getBoundingClientRect().bottom > box.bottom - 1) t.term.resize(t.term.cols, t.term.rows - 1);
    if (atEnd) t.term.scrollToBottom();
    else t.term.scrollToLine(marker && !marker.isDisposed ? marker.line : top);
    marker?.dispose();
  }
  if (t.term.cols !== t.cols || t.term.rows !== t.rows) {
    t.cols = t.term.cols; t.rows = t.term.rows;
    wsSend({ t: "resize", tab: t.id, cols: t.cols, rows: t.rows });
  }
}
function removeTab(id) {
  const t = S.tabs.get(id); if (!t) return;
  if (S.active === id && !$("#modal-root .overlay")) SearchUI.close(false);
  t.term.dispose(); t.wrap.remove(); S.tabs.delete(id); delete S.bookmarks[id]; S.order = S.order.filter(x => x !== id); clearTimeout(S._liveT); S._liveT = setTimeout(renderSessions, 150);
  if (S.active === id) {
    const next = S.tabs.has(S.prevActive) ? S.prevActive : S.order.at(-1);
    S.prevActive = null;
    activate(next);
  }
  if (S.sftp.tab === id) { S.sftp.tab = null; renderSftp(); }
  renderTabbar(); renderStatus(); updateEmpty(); layoutView();
}
function markActivity(id) {            // background tab got new output: a small marker until you look at it
  const el = $(`#tabbar .tab[data-tid="${id}"]`); const visible = currentInView();
  if (el) el.classList.add("activity");
  updateTabCount();
  if (visible) revealCurrent();
}
/** The terminal takes the focus a moment later, but never from a field somebody types in by then: the rest of the text would land at the prompt. */
function typingElsewhere(before, auto) {
  const f = document.activeElement;
  if (!f?.matches("input,textarea,select") || f.closest(".xterm")) return false;
  return f !== before || f.id === "qc-target" || (auto && f.id === "agent-input" && !!f.value);
}
function activate(id, auto = false) {
  const before = document.activeElement;
  if (id !== S.active) {
    routeEpoch++;
    if (S.multiexec) setMultiExec(false);
  }
  if (!id || !S.tabs.has(id)) { S.active = null; if (typeof kubeTab === "function") kubeTab(); document.title = "DVSynq AI"; renderTabbar(); layoutView(); renderStatus(); sendUI(); return; }
  const prev = S.active;
  if (prev !== id && !$("#modal-root .overlay")) SearchUI.close(false);
  S.active = id;
  if (typeof kubeTab === "function") kubeTab();
  if (prev && prev !== id && S.tabs.has(prev)) S.prevActive = prev;
  const t = S.tabs.get(id);
  t.activity = false;
  renderTabbar(); layoutView(); renderStatus(); sendUI();
  document.title = `${t.info.title} – DVSynq AI`;              // the Windows taskbar shows which session you are in
  $("#terms").style.setProperty("--atc", t.info.color || "var(--acc)");
  $$("#sess-tree .item.current").forEach(x => x.classList.remove("current"));
  if (t.info.session_id) $$(`#sess-tree .item[data-sid="${t.info.session_id}"]`).forEach(x => x.classList.add("current"));     // twice when it is pinned
  setTimeout(() => { if (S.active === id && !$("#modal-root .overlay")) { fitTab(t); if (!typingElsewhere(before, auto)) t.term.focus(); } }, 0);
  if (panelVisible("sftp") && t.info.supports_sftp && S.sftp.tab !== id) { S.sftp.tab = id; S.sftp.path = "."; renderSftp(); }
}
function renderTabbar() {
  const bar = $("#tabbar"), scroll = bar.scrollLeft, visible = currentInView();
  const focused = document.activeElement?.closest("#tabbar .tab");
  const part = focused && (document.activeElement.matches("input") ? "input" : document.activeElement.matches(".x") ? ".x" : ".t-title");
  const waiting = waitingTabs();
  bar.replaceChildren();
  $("#session-strip").hidden = !S.order.length;
  updateTabCount();
  for (const id of S.order) {
    const t = S.tabs.get(id), i = t.info;
    const el = document.createElement("div");
    el.className = "tab" + (id === S.active ? " active" : "") + (i.color ? " coloured" : "") + (t.sel ? " sel" : "") + (t.activity && id !== S.active ? " activity" : "") + (waiting.has(id) ? " asked" : "");
    el.dataset.tid = id;
    if (i.color) el.style.setProperty("--tc", i.color); else el.style.removeProperty("--tc");
    el.title = `${i.title} · ${i.protocol} ${i.username ? i.username + "@" : ""}${i.host || ""}  [${i.status}${i.reason ? ": " + i.reason : ""}]`;
    el.onmouseenter = () => { const o = infoOf(t), more = [o.who?.[0], t.factTip, t.done && !t.run && o.cmd ? `Last command: ${cut(t.done.cmd, 60)}: ${o.cmd[0]}` : "", o.via?.[0], o.up?.[0]].filter(Boolean).join("\n"); const s = `${i.title} · ${i.protocol} ${i.username ? i.username + "@" : ""}${i.host || ""}  [${i.status}]${more ? "\n" + more : ""}`; if (el._title) el._title = s; else el.title = s; };
    const n = bar.childElementCount + 1;
    const current = id === S.active;
    const state = i.status === "connected" ? "" : (i.status || "opening").replaceAll("_", " ");
    el.innerHTML = `${i.color ? `<span class="cbar"></span>` : ""}<span class="tn" title="${n <= 9 ? 'Alt+' + n : 'Tab ' + n}">${n}</span><input type="checkbox" aria-label="Select ${esc(i.title)} for multiple targets" title="Select for Multi-tab / MultiExec" ${t.sel ? "checked" : ""}>
      <span class="dot ${i.status}"></span><span class="t-two"><button class="t-title" aria-current="${current}" aria-label="${esc(i.title)} · ${esc(i.status)}">${esc(i.title)}</button><span class="t-facts"></span></span>
      ${current ? '<b class="current-tag">Current</b>' : '<b class="unread-tag">New</b>'}
      <b class="ai-mark" title="${aiOn() ? "AI is on. Brain can work in this tab, after you approve each command" : "AI is off. Nothing from this tab goes to an AI"}">${aiOn() ? "AI" : "NO AI"}</b>
      ${i.prod ? '<b class="prod-tag" title="Production system. DVSynq asks before a red command is sent here. Right-click the tab to change it.">PROD</b>' : ""}${waiting.has(id) ? '<b class="asked-tag" title="Brain asks to use this tab. See the card in the chat.">Brain asks</b>' : ""}${state ? `<b class="tab-state">${esc(state)}</b>` : ""}${i.recording ? '<span class="rec">●REC</span>' : ""}<button class="x" title="Close" aria-label="Close ${esc(i.title)}">✕</button>`;
    el.onclick = e => { if (e.target.type === "checkbox") { t.sel = e.target.checked; sendUI(); renderTabbar(); renderMultibar(); return; } if (e.target.classList.contains("x")) return closeTab(id); activate(id); };
    el.oncontextmenu = e => { e.preventDefault(); tabMenu(e, t); };
    el.ondblclick = () => renameTab(t);
    el.onauxclick = e => { if (e.button === 1) closeTab(id); };
    bar.append(el); paintTab(t, el);
    if (focused?.dataset.tid === id) el.querySelector(part).focus({preventScroll:true});
  }
  bar.scrollLeft = scroll; glideFrom("tabs", $(".tab.active", bar), S.active);
  if ((visible && !focused) || bar.dataset.current !== S.active) {
    bar.dataset.current = S.active || "";
    revealCurrent();
  }
}
function currentInView() {
  const r = $("#tabbar .active")?.getBoundingClientRect(), b = $("#tabbar").getBoundingClientRect();
  return r && r.left >= b.left - 1 && r.right <= b.right + 1;
}
function revealCurrent() {
  const bar = $("#tabbar"), el = $(".tab.active", bar);
  if (!el) return;
  const r = el.getBoundingClientRect(), b = bar.getBoundingClientRect();
  if (r.left < b.left || r.width > b.width) bar.scrollLeft += r.left - b.left;
  else if (r.right > b.right) bar.scrollLeft += r.right - b.right;
}
new ResizeObserver(revealCurrent).observe($("#tabbar"));
const selectedTabs = () => S.order.filter(id => S.tabs.get(id).sel);
// A route is tied to this socket and each original connection, never to a display name.
let routeEpoch = 0;
function captureRoute(ids) {
  if (!ids.length || ws?.readyState !== WebSocket.OPEN ||
      ids.some(id => !S.tabs.get(id)?.info.connection_id || S.tabs.get(id).info.status !== "connected")) {
    toast("Choose connected terminals first.", "warn");
    return null;
  }
  const connections = Object.fromEntries(ids.map(id => [id, S.tabs.get(id).info.connection_id]));
  return {ids: [...ids], connections, socket: ws, epoch: routeEpoch};
}
function routeValid(r) {
  return r && r.epoch === routeEpoch && r.socket === ws && ws.readyState === WebSocket.OPEN &&
    r.ids.every(id => S.tabs.get(id)?.info.status === "connected" &&
      S.tabs.get(id).info.connection_id === r.connections[id]);
}
function stopRouting(message) {
  routeEpoch++;
  if (S.multiexec) setMultiExec(false);
  toast(message, "error");
}
function reviewRoute(r, action) {
  const names = r.ids.map(id => {
    const i = S.tabs.get(id).info;
    return [i.title, i.session_name, i.username, i.host || i.protocol, id].filter(Boolean)
      .map(v => String(v).replace(/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/g, "?")).join(" · ");
  });
  return confirm([action + " — " + names.length + " terminals", ...names].join("\n"));
}
function sendRoute(r, d, hist) {
  if (!routeValid(r)) {
    toast("Sending stopped. A terminal changed. Check prior output before retrying.", "error");
    return false;
  }
  if (!ops.sent(r, d)) return false;
  wsSend({ t: "in", tabs: r.ids, connections: r.connections, d, hist });
  return true;
}
function mirrorValid() {
  const r = S.mirror, selected = selectedTabs();
  return routeValid(r) && r.ids.includes(S.active) && selected.length === r.ids.length &&
    selected.every(id => r.ids.includes(id));
}
function updateEmpty() { $("#empty").style.display = S.tabs.size ? "none" : ""; }
function setView(v) {
  S.view = v; $("#terms").className = "view-" + v;
  $$("#viewbtns .icon").forEach(b => b.classList.toggle("on", b.dataset.view === v));
  layoutView(); sendUI();
}
function layoutView() {
  const terms = $("#terms");
  for (const t of S.tabs.values()) t.wrap.classList.toggle("active", t.id === S.active);
  if (S.view === "grid") {
    const n = S.tabs.size || 1, cols = Math.ceil(Math.sqrt(n)), rows = Math.ceil(n / cols);
    terms.style.gridTemplateColumns = `repeat(${cols},minmax(0,1fr))`; terms.style.gridTemplateRows = `repeat(${rows},minmax(0,1fr))`;
    S.order.forEach(id => S.tabs.get(id).wrap.style.order = "");
  } else if (S.view.startsWith("split")) {
    terms.style.gridTemplateColumns = ""; terms.style.gridTemplateRows = "";
    const other = (S.prevActive && S.tabs.has(S.prevActive) && S.prevActive !== S.active) ? S.prevActive : S.order.find(x => x !== S.active);
    // Keep both panes stationary when switching focus within the same pair.
    if (!S.splitPair?.includes(S.active) || !S.splitPair.includes(other)) S.splitPair = [S.active, other];
    for (const t of S.tabs.values()) {
      const shown = t.id === S.active || t.id === other;
      t.wrap.classList.toggle("shown", shown); t.wrap.style.display = shown ? "" : "none";
      t.wrap.style.order = t.id === S.splitPair[0] ? 0 : 1;
    }
  } else { terms.style.gridTemplateColumns = ""; terms.style.gridTemplateRows = ""; }
  if (!S.view.startsWith("split")) S.splitPair = null;
  if (S.view !== "split-v" && S.view !== "split-h") for (const t of S.tabs.values()) { t.wrap.style.order = ""; t.wrap.style.display = ""; t.wrap.classList.remove("shown"); }
  requestAnimationFrame(() => S.tabs.forEach(fitTab));
}
const closeTab = guard(async id => {
  const t = S.tabs.get(id);
  const cc = (t.info.view || {}).confirm_close;
  if ((cc ? cc === "on" : S.settings.confirm_close_tab) && t.info.status === "connected" && !confirm(`Close "${t.info.title}"?`)) return;
  await post(`/api/tabs/${id}/action`, { action: "close" }).catch(e => { if (!/tab not found/.test(e.message)) throw e; removeTab(id); });
});
const tabAction = guard(async (id, action, extra = {}) => post(`/api/tabs/${id}/action`, { action, ...extra }));
function saveAsSession(t) { const name = prompt("Name of the new session", t.info.title); if (name && name.trim()) tabAction(t.id, "save_as_session", { name }); }
function renameTab(t) { const n = prompt("Tab title", t.info.title); if (n) tabAction(t.id, "rename", { title: n }); }
function renderStatus() {
  if (S.cards) composerState();
  syncTypography();
  if (typeof renderMultibar === "function") renderMultibar();
  const t = S.active && S.tabs.get(S.active);
  if (!t) { $("#st-tab").textContent = `No tab · ${S.tabs.size} open`; return; }
  const i = t.info, kb = n => n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : (n / 1024).toFixed(1) + " KB";
  const facts = !cleanOn();                                // Normal mode: who, where and whether it is connected
  $("#st-tab").innerHTML = `${i.color ? `<span class="st-chip" style="background:${esc(i.color)}"></span>` : ""}<span class="dot ${i.status}"></span> ${esc(i.protocol.toUpperCase())} ${esc(i.username ? i.username + "@" : "")}${esc(i.host || i.title)} · ${esc(i.status)}${facts && i.latency_ms != null ? ` · ${i.latency_ms} ms` : ""}${facts ? ` · <span id="st-io">↓${kb(i.bytes_in)} ↑${kb(i.bytes_out)}</span>` : ""}${facts && i.tunnels?.length ? ` · ${i.tunnels.length} tunnel(s)` : ""}${i.recording ? " · ● REC" : ""}${S.multiexec ? " · MULTIEXEC" : ""}${facts ? ` · ${S.tabs.size} tab(s)` : ""}`;
}

// ------------------------------------------------------------------ open sessions
async function openSession(sessOrId, password) {
  const body = typeof sessOrId === "string" ? { session_id: sessOrId } : { session: sessOrId };
  const cur = S.active && S.tabs.get(S.active);
  body.cols = cur?.term.cols || 120; body.rows = cur?.term.rows || 32;
  if (password) body.password = password;
  try {
    const r = await post("/api/tabs/open", body);
    if (r.launched) toast("Launched: " + r.launched, "ok");
  } catch (e) { toast(e.message, "error"); }
}
function parseQuick(str, proto) {
  str = str.trim();
  let m = str.match(/^(ssh|telnet|raw|serial|local):\/\/(.*)$/i);
  if (m) { proto = m[1].toLowerCase(); str = m[2]; }
  const s = { protocol: proto };
  if (/^ssh\s/i.test(str)) {                                // a pasted "ssh -p 2222 user@host" command line
    let port = "", key = "", user = "", jump = "", host = "";
    const w = str.split(/\s+/).slice(1);
    for (let i = 0; i < w.length; i++) {
      const f = w[i].match(/^-([pilJ])(.*)$/);
      if (f) { const v = f[2] || w[++i] || ""; if (f[1] === "p") port = v; else if (f[1] === "i") key = v; else if (f[1] === "l") user = v; else jump = v; }
      else if (w[i].startsWith("-")) throw new Error(`Quick connect does not know the option ${w[i]}. Use New session for more settings.`);
      else if (!host) host = w[i];
      else throw new Error("Quick connect opens a terminal. It does not run a command after the host name.");
    }
    if (jump) throw new Error("Use New session > Proxy > SSH jump host for -J.");
    str = (user && !host.includes("@") ? user + "@" : "") + host + (port && !/:\d+$/.test(host) ? ":" + port : "");
    s.protocol = proto = "ssh"; if (key) { s.auth = "key"; s.key_file = key; }
  }
  if (proto === "local") { s.name = "Local shell"; s.shell = str; return s; }
  if (proto === "serial") { const [p, b] = str.split("@"); s.serial_port = p || "COM1"; s.baud = +b || 115200; s.name = `${s.serial_port}@${s.baud}`; return s; }
  m = str.match(/^(?:([^@\s]+)@)?(\[[^\]]+\]|[^:\s]+)(?::(\d+))?$/);
  if (!m) throw new Error("Use user@host:port");
  if (m[3] && !(+m[3] >= 1 && +m[3] <= 65535)) throw new Error(`${m[3]} is not a port. Use 1 to 65535.`);
  s.username = m[1] || S.settings.default_username || ""; s.host = m[2].replace(/[\[\]]/g, ""); s.port = +m[3] || { ssh: 22, telnet: 23, raw: 23 }[proto];
  s.name = (s.username ? s.username + "@" : "") + s.host + (m[3] ? ":" + m[3] : "");
  return s;
}
function askPassword(m) {
  const t = S.tabs.get(m.tab);
  modal(`Password for ${esc(m.session || t?.info.title || "")}`, `
    <p class="muted">${esc(m.reason)}</p>
    <div class="form"><label>Password / passphrase</label><input type="password" id="pw" autofocus>
    <label></label><label class="chk"><input type="checkbox" id="pw-save"> save (DPAPI encrypted)</label></div>`,
    [["Connect", "primary", async () => { await tabAction(m.tab, "password", { password: $("#pw").value, save: $("#pw-save").checked }); return true; }]],
    { onopen: () => $("#pw").focus() });
}

// ------------------------------------------------------------------ sessions tree
function renderSessions() {
  const box = $("#sess-tree"), q = $("#sess-filter").value.toLowerCase();
  const live = new Set([...S.tabs.values()].filter(t => t.info.status === "connected").map(t => t.info.session_id));
  const cur = S.active && S.tabs.get(S.active) ? S.tabs.get(S.active).info.session_id : "";
  const { folders, sessions } = S.state.sessions;
  const root = { children: {}, items: [] };
  const node = path => { let n = root; for (const p of path ? path.split("/") : []) n = n.children[p] ||= { children: {}, items: [], path: (n.path ? n.path + "/" : "") + p }; return n; };
  folders.forEach(f => node(f));
  sessions.filter(s => !q || JSON.stringify([s.name, s.host, s.folder, s.username]).toLowerCase().includes(q))
    .forEach(s => node(s.folder).items.push(s));
  const row = (s, top) => `<div class="item${live.has(s.id) ? " live" : ""}${cur && cur === s.id ? " current" : ""}" draggable="true" data-sid="${s.id}"${top ? ' data-top="1"' : ""}>${sessionIcon(s)}<span class="nm">${esc(s.name)}</span>
        <button class="pinb${s.pinned ? " pinned" : ""}" data-pin tabindex="-1" title="${s.pinned ? "Unpin" : "Pin to the top"}" aria-pressed="${!!s.pinned}">${pinMark(s.pinned, s.id)}</button>${s.protocol === "ssh" ? "" : `<span class="proto ${s.protocol}">${s.protocol.toUpperCase()}</span>`}<span class="meta">${esc(s.protocol === "serial" ? s.serial_port : s.protocol === "local" ? (s.shell || "") : s.host || "")}</span></div>`;
  const build = (n, depth) => {
    let h = "";
    for (const [name, c] of Object.entries(n.children).sort((a, b) => a[0].localeCompare(b[0]))) {
      const col = !S.expanded.has(c.path) && !q;          // folders start collapsed, like SuperPuTTY
      const inner = col ? "" : build(c, depth + 1);       // the rows of a closed folder are made when it opens: thousands of sessions stay quick
      if (q && !inner) continue;
      h += `<div class="folder${col ? " collapsed" : ""}" data-folder="${esc(c.path)}"><div class="row" draggable="false">${icon("chevron")}${folderIcon(c.path)}<b>${esc(name)}</b><span class="muted small">${countIn(c)}</span></div><div class="children">${inner}</div></div>`;
    }
    for (const s of n.items.sort((a, b) => a.name.localeCompare(b.name))) h += row(s);
    return h;
  };
  const countIn = n => n.items.length + Object.values(n.children).reduce((a, c) => a + countIn(c), 0);
  const pins = q ? [] : sessions.filter(s => s.pinned).sort((a, b) => a.name.localeCompare(b.name));
  box.innerHTML = (pins.length ? `<div class="tree-h">Pinned</div>${pins.map(s => row(s, true)).join("")}<div class="tree-h">Sessions</div>` : "") + build(root, 0) || `<p class="muted">No sessions yet.</p><p><button class="btn primary" data-go="import">⤓ Import sessions / restore configuration</button></p><p class="muted small">From a DVSynq export, PuTTY, SuperPuTTY, MobaXterm, SecureCRT or ssh config - or use + for a new session.</p>`;
}
$("#sess-filter").oninput = renderSessions;
$("#sess-tree").addEventListener("click", e => {
  const pin = e.target.closest("[data-pin]"); if (pin) return void pinSession(findSession(pin.closest(".item").dataset.sid));
  const row = e.target.closest(".folder>.row");
  if (row) { const f = row.parentElement.dataset.folder; S.expanded.has(f) ? S.expanded.delete(f) : S.expanded.add(f); renderSessions(); }
});
$("#sess-tree").addEventListener("dblclick", e => { if (e.target.closest("[data-pin]")) return; const it = e.target.closest(".item"); if (it) openSession(it.dataset.sid); });
$("#sess-tree").addEventListener("contextmenu", e => {
  e.preventDefault();
  const it = e.target.closest(".item"), fo = e.target.closest(".folder");
  if (it) sessionMenu(e, findSession(it.dataset.sid));
  else if (fo) folderMenu(e, fo.dataset.folder);
  else menu(e, [["New session", () => editSession({})], ["New folder", newFolder], "-",
    ["Expand all folders", expandAllSessions],
    ["Collapse all folders", () => { S.expanded.clear(); renderSessions(); }]]);
});
$("#sess-tree").addEventListener("dragstart", e => { const it = e.target.closest(".item"); if (it) { e.dataTransfer.setData("sid", it.dataset.sid); dragCard(e, $("svg", it).outerHTML + esc($(".nm", it).textContent)); } });
$("#sess-tree").addEventListener("dragover", e => { const f = e.target.closest(".folder>.row, #sess-tree"); if (f) { e.preventDefault(); } });
$("#sess-tree").addEventListener("drop", guard(async e => {
  e.preventDefault();
  const sid = e.dataTransfer.getData("sid"); if (!sid) return;
  const fo = e.target.closest(".folder");
  await post("/api/folders", { action: "move", session: sid, new_path: fo ? fo.dataset.folder : "" });
}));
const findSession = id => S.state.sessions.sessions.find(s => s.id === id);
function sessionMenu(e, s) {
  menu(e, [
    ["▶ Connect   Enter", () => openSession(s.id)],
    ["Connect ×N (multi)", () => { const n = +prompt("How many tabs?", "2"); for (let i = 0; i < n; i++) openSession(s.id); }],
    ["Change Settings…   Alt+Enter", () => editSession(s)],
    ["Rename…   F2", () => Tree.rename($(`#sess-tree .item[data-sid="${s.id}"]`))],
    ["Tunnels…", () => editSession(s, { cat: "tunnels" })],
    ["Icon…", () => sessionIconDlg(s)], [s.pinned ? "Unpin" : "Pin to the top", () => pinSession(s)],
    ["Duplicate", guard(async () => { const c = { ...s, id: "", pinned: false, name: s.name + " (copy)" }; await post("/api/sessions", c); })],
    ["Move to folder…", guard(async () => { const f = prompt("Folder (a/b, empty = root)", s.folder); if (f !== null) await post("/api/folders", { action: "move", session: s.id, new_path: f }); })],
    "-",
    ["Open in PuTTY", () => launch("putty", s.id)], ["Open in WinSCP", () => launch("winscp", s.id)],
    ["Copy as ssh command", () => { clipWrite(`ssh ${s.port && s.port !== 22 ? "-p " + s.port + " " : ""}${s.username ? s.username + "@" : ""}${s.host}`); toast("Copied", "ok"); }],
    ["Ask AI about this host", () => askAgent(`Open session "${s.name}" and give me a quick health overview (uptime, disk, memory, failed services, and Kubernetes status if kubectl exists).`), "ai"],
    "-",
    ["Delete   Del", guard(async () => { if (await holdAsk(`Delete session "${s.name}"?`)) await api(`/api/sessions/${s.id}`, { method: "DELETE" }); })],
  ], false);
}
function folderMenu(e, f) {
  const inside = S.state.sessions.sessions.filter(s => s.folder === f || s.folder.startsWith(f + "/"));
  menu(e, [
    [`▶ Connect all (${inside.length})`, () => inside.forEach(s => openSession(s.id))],
    [`▶ Connect all in grid`, () => { setView("grid"); inside.forEach(s => openSession(s.id)); }],
    ["New session here", () => editSession({ folder: f })],
    ["New subfolder", () => newFolder(f + "/")],
    ["Icon…", () => folderIconDlg(f)],
    ["Rename…", guard(async () => { const n = prompt("New folder path", f); if (n) await post("/api/folders", { action: "rename", path: f, new_path: n }); })],
    ["Delete folder (keep sessions)", guard(async () => post("/api/folders", { action: "delete", path: f }))],
    ["Delete folder AND sessions", guard(async () => { if (await holdAsk(`Delete ${inside.length} sessions?\n${inside.slice(0, 12).map(x => x.name).join("\n")}${inside.length > 12 ? "\n…" : ""}`)) await post("/api/folders", { action: "delete", path: f, delete_sessions: true }); })],
  ], false);
}
const newFolder = guard(async (prefix = "") => { const p = prompt("Folder path (use / for nesting)", typeof prefix === "string" ? prefix : ""); if (p) await post("/api/folders", { action: "create", path: p }); });
// Session hover card: host/IP, user, proxy and who provides it, tunnels, notes - the tree itself stays clean
(function sessionHoverCard() {
  let timer = 0, card = null;
  const hide = () => { clearTimeout(timer); card && card.remove(); card = null; };
  const tree = $("#sess-tree");
  tree.addEventListener("mouseover", e => {
    const it = e.target.closest(".item[data-sid]");
    if (!it || (card && card.dataset.sid === it.dataset.sid)) return;
    hide();
    timer = setTimeout(() => {
      const s = S.state.sessions.sessions.find(x => x.id === it.dataset.sid); if (!s) return;
      const byId = id => (S.state.sessions.sessions.find(x => x.id === id) || {}).name;
      const tabs = [...S.tabs.values()].filter(t => t.info.session_id === s.id);
      const px = s.proxy || {}, tn = s.tunnels || [];
      const rows = [
        ["Host", s.protocol === "serial" ? `${s.serial_port} @ ${s.baud}` : s.protocol === "local" ? (s.shell || "default shell") : `${s.host}${s.port && s.port !== 22 ? ":" + s.port : ""}`],
        ["User", s.username || "(asked: login as:)"],
        ["Type", s.protocol.toUpperCase() + (s.folder ? `  ·  ${s.folder}` : "")],
        px.type ? ["Proxy", `${px.type.toUpperCase()} ${px.host}:${px.port}${s.connect_first ? ` ← ${byId(s.connect_first)}` : ""}`] : null,
        s.jump_session ? ["Jump", byId(s.jump_session) || "?"] : null,
        tn.length ? ["Tunnels", tn.slice(0, 4).map(t => t.type === "D" ? `D${t.listen_port}` : `${t.type}${t.listen_port}→${t.dest_host}:${t.dest_port}`).join("  ") + (tn.length > 4 ? `  +${tn.length - 4}` : "")] : null,
        tabs.length ? ["Open", tabs.map(t => `${t.info.status}`).join(", ") + ` (${tabs.length} tab${tabs.length > 1 ? "s" : ""})`] : null,
        s.notes ? ["Notes", s.notes] : null,
      ].filter(Boolean);
      card = document.createElement("div"); card.className = "sess-card"; card.dataset.sid = s.id;
      card.innerHTML = `<b>${esc(s.name)}</b>` + rows.map(([k, v]) => `<div><span>${k}</span><code>${esc(v)}</code></div>`).join("") + `<div class="hint">Double-click to open · right-click for settings</div>`;
      document.body.appendChild(card);
      const r = it.getBoundingClientRect(), h = card.offsetHeight;
      card.style.left = (r.right + 8) + "px";
      card.style.top = Math.max(6, Math.min(r.top - 4, innerHeight - h - 8)) + "px";
    }, 380);
  });
  tree.addEventListener("mouseleave", hide); tree.addEventListener("scroll", hide, { passive: true });
  tree.addEventListener("mousedown", hide);
})();
function expandAllSessions() {
  const add = f => (f || "").split("/").forEach((_, i, a) => S.expanded.add(a.slice(0, i + 1).join("/")));
  S.state.sessions.folders.forEach(add); S.state.sessions.sessions.forEach(x => add(x.folder)); renderSessions();
}
$("#btn-new-folder").onclick = () => newFolder();
$("#btn-new-session").onclick = () => editSession({});

// PuTTY-style session settings: the familiar category tree (Session, Terminal, Window, Connection, SSH, Tunnels…).
// Opened for a saved session (Save / Open) or for an open tab (Change Settings → Apply: new tunnels start at once,
// fonts / colours / size change at once, the rest applies on the next connect).
function editSession(s, opt = {}) {
  const live = opt.tab ? S.tabs.get(opt.tab) : null;
  const d = Object.assign({ protocol: S.settings.default_protocol || "ssh", port: 22, auth: "auto", term_type: "xterm-256color", encoding: "utf-8", keepalive: 30, highlight: true, baud: 115200, data_bits: 8, parity: "N", stop_bits: 1, serial_port: "COM1", logon_actions: [], tunnels: [], env: {} }, s);
  const st = S.settings;
  const sessList = S.state.sessions.sessions.filter(x => x.protocol === "ssh" && x.id !== d.id);
  const sessOpt = (cur, none) => `<option value="">${none}</option>` + sessList.map(x => `<option value="${x.id}" ${cur === x.id ? "selected" : ""}>${esc((x.folder ? x.folder + "/" : "") + x.name)}</option>`).join("");
  const idOpts = (S.state.identities || []).map(i => `<option value="${i.id}" ${d.identity === i.id ? "selected" : ""}>${esc(i.name)} (${esc(i.username)})</option>`).join("");
  const ports = (S.state.serial_ports || []).map(p => `<option>${esc(p)}</option>`).join("");
  const sel = (id, opts, v) => `<select id="${id}">${opts.map(o => `<option value="${o[0]}" ${String(v ?? "") === String(o[0]) ? "selected" : ""}>${o[1]}</option>`).join("")}</select>`;
  const radios = (name, opts, v) => `<div class="radios">${opts.map(o => `<label class="chk"><input type="radio" name="${name}" value="${o[0]}" ${String(v ?? "") === String(o[0]) ? "checked" : ""}> ${o[1]}</label>`).join("")}</div>`;
  const la = (d.logon_actions || []).map(a => `${a.expect} => ${a.send}`).join("\n");
  const env = Object.entries(d.env || {}).map(([k, v]) => `${k}=${v}`).join("\n");
  const px = d.proxy || {};
  let tun = (d.tunnels || []).map(t => ({ ...t }));
  const cats = [["session", "Session", 0], ["logging", "Logging", 1],
    ["terminal", "Terminal", 0], ["keyboard", "Keyboard", 1], ["bell", "Bell", 1], ["features", "Features", 1],
    ["window", "Window", 0], ["appearance", "Appearance", 1], ["behaviour", "Behaviour", 1], ["translation", "Translation", 1], ["selection", "Selection", 1], ["colours", "Colours", 1],
    ["connection", "Connection", 0], ["data", "Data", 1], ["proxy", "Proxy", 1], ["ssh", "SSH", 1], ["kex", "Kex & Cipher", 2], ["hostkeys", "Host keys", 2], ["auth", "Auth", 2], ["x11", "X11", 2], ["tunnels", "Tunnels", 2],
    ["serial", "Serial", 1], ["telnet", "Telnet / Raw", 1], ["localsh", "Local shell", 1], ["automation", "Automation", 0]];
  const start = opt.cat || "session";
  const pane = (k, h) => `<div class="mtab ${k === start ? "active" : ""}" data-mt="${k}"><div class="form">${h}</div></div>`;
  const title = live ? `${esc(live.info.title)} – Change Settings` : d.id ? `Session settings – ${esc(d.name)}` : "New session";
  const body = `<div class="pcfg"><div class="mtabs ptree">${cats.map(([k, l, lvl]) => `<button data-mt="${k}" class="lv${lvl} ${k === start ? "active" : ""}">${l}</button>`).join("")}</div><div class="pcfg-body">
  ${pane("session", `<h4>Specify the destination you want to connect to</h4>
    <label>Host name (or IP)</label><div class="row"><input id="f-host" value="${esc(d.host || "")}" spellcheck="false" style="flex:1"><span>Port</span><input id="f-port" type="number" style="width:80px" value="${d.port || ""}"></div>
    <label>Connection type</label><div class="row">${radios("f-ct", [["ssh", "SSH"], ["serial", "Serial"], ["other", "Other:"]], ["ssh", "serial"].includes(d.protocol) ? d.protocol : "other")}
      ${sel("f-protocol", [["telnet", "Telnet"], ["raw", "Raw TCP"], ["local", "Local shell"], ["rdp", "RDP (mstsc)"], ["vnc", "VNC (viewer)"], ["ssh", "SSH"], ["serial", "Serial"]], d.protocol)}</div>
    <h4>Load, save or delete a stored session</h4>
    <label>Saved session</label><div class="row"><input id="f-name" value="${esc(d.name || "")}" style="flex:1" placeholder="name"><input id="f-folder" value="${esc(d.folder || "")}" list="dl-folders" placeholder="folder (PROD/ALPHA)" style="width:170px"></div><datalist id="dl-folders">${S.state.sessions.folders.map(f => `<option value="${esc(f)}">`).join("")}</datalist>
    <label></label><div class="savedsess"><div class="col" style="flex:1"><input id="f-sfind" placeholder="Filter saved sessions…"><select id="f-slist" size="7"></select></div>
      <div class="col"><button type="button" id="f-sload">Load</button><button type="button" id="f-ssave">Save</button><button type="button" id="f-sdel">Delete</button></div></div>
    <label>Close window on exit</label>${radios("f-coe", [["always", "Always"], ["", "Never"], ["clean", "Only on clean exit"]], d.close_on_exit)}
    <label>Tab colour</label><div class="row"><input id="f-color" type="color" value="${esc(d.color || "#2f81f7")}"><label class="chk"><input type="checkbox" id="f-nocolor" ${d.color ? "" : "checked"}> automatic</label></div>
    <label>Production system</label><select id="f-prod" title="Production gets a red PROD mark, and DVSynq asks before it sends a red command">${[["", "By its name, folder or host"], ["on", "Yes"], ["off", "No"]].map(([k, l]) => `<option value="${k}" ${(d.production || "") === k ? "selected" : ""}>${l}</option>`).join("")}</select>
    <label>Notes</label><textarea id="f-notes" rows="2">${esc(d.notes || "")}</textarea>`)}
  ${pane("logging", `<h4>Session logging</h4>
    <label></label><label class="chk"><input type="checkbox" id="f-log" ${d.log_session ? "checked" : ""}> log all session output to a file (Logs folder)</label>
    <label></label><span class="small">Logs are written to %APPDATA%\\DVSynq\\logs. A tab can also start/stop logging from its right-click menu.</span>`)}
  ${pane("terminal", `<h4>Options controlling the terminal emulation</h4>
    <label></label><label class="chk"><input type="checkbox" id="f-eol" ${d.convert_eol ? "checked" : ""}> implicit CR in every LF</label>
    <label></label><label class="chk"><input type="checkbox" id="f-hl" ${d.highlight !== false ? "checked" : ""}> keyword highlighting (errors, warnings, IPs)</label>
    <label>Local echo</label>${radios("f-lecho", [["", "Auto"], ["on", "Force on"], ["off", "Force off"]], d.local_echo)}
    <label></label><span class="small">Auto: what you type is shown here when the other side does not echo it. Telnet and Raw then send whole lines, as PuTTY does.</span>`)}
  ${pane("keyboard", `<h4>Options controlling the effects of keys</h4>
    <label>The Backspace key</label>${radios("f-bs", [["", "Control-? (127)"], ["ctrl-h", "Control-H"]], d.backspace)}`)}
  ${pane("bell", `<h4>Options controlling the terminal bell</h4>
    <label>Action on bell</label>${radios("f-bell", [["", "Use global setting"], ["none", "None (bell disabled)"], ["visual", "Visual bell (flash tab)"], ["sound", "Beep"]], d.bell)}`)}
  ${pane("features", `<h4>Enabling and disabling advanced terminal features</h4>
    <label></label><label class="chk"><input type="checkbox" id="f-nobp" ${d.no_bracketed_paste ? "checked" : ""}> disable bracketed paste mode</label>
    <label></label><label class="chk"><input type="checkbox" id="f-rtitle" ${d.remote_title ? "checked" : ""}> let the server set the tab title (xterm title sequence)</label>`)}
  ${pane("window", `<h4>Options controlling the window</h4>
    <label>Columns</label><input id="f-cols" type="number" min="0" max="1000" value="${d.cols || 0}">
    <label>Rows</label><input id="f-rows" type="number" min="0" max="200" value="${d.rows || 0}">
    <label></label><span class="small">0 = as many as fit in the tab (like PuTTY "change the number of rows and columns").</span>
    <label>Lines of scrollback</label><div class="row"><input id="f-sb" type="number" min="0" max="1000000" style="width:140px" value="${d.scrollback || st.scrollback}"><button type="button" data-go="max" data-of="f-sb">Max</button><span class="small">global: ${st.scrollback.toLocaleString()}</span></div>
    <label>Window title</label><input id="f-wt" value="${esc(d.window_title || "")}" placeholder="(session name)">`)}
  ${pane("appearance", `<h4>Font and cursor</h4>
    <label>Font</label><input id="f-font" value="${esc(d.font_family || "")}" placeholder="global: ${esc(st.font_family)}" list="dl-fonts"><datalist id="dl-fonts">${["Cascadia Mono", "Consolas", "Courier New", "Lucida Console", "JetBrains Mono", "DejaVu Sans Mono"].map(f => `<option value="${f}">`).join("")}</datalist>
    <label>Font size</label><input id="f-fs" type="number" min="0" max="72" value="${d.font_size || 0}" title="0 = global (${st.font_size})">
    <label>Cursor appearance</label>${radios("f-cur", [["", "Global"], ["block", "Block"], ["underline", "Underline"], ["bar", "Vertical line"]], d.cursor_style)}
    <label>Cursor blinks</label>${radios("f-blink", [["", "Global"], ["on", "Yes"], ["off", "No"]], d.cursor_blink)}`)}
  ${pane("behaviour", `<h4>Window behaviour</h4>
    <label>Warn before closing</label>${radios("f-cc", [["", "Global setting"], ["on", "Yes"], ["off", "No"]], d.confirm_close)}
    <label></label><label class="chk"><input type="checkbox" id="f-reconnect2" ${d.auto_reconnect ? "checked" : ""}> reconnect automatically when the connection drops</label>`)}
  ${pane("translation", `<h4>Character set translation</h4>
    <label>Remote character set</label>${sel("f-enc", [["utf-8", "UTF-8"], ["latin-1", "ISO-8859-1"], ["cp1252", "Windows-1252"], ["cp437", "CP437"], ["cp850", "CP850"], ["koi8-r", "KOI8-R"], ["shift_jis", "Shift-JIS"], ["gb18030", "GB18030"],
      ...(["utf-8", "latin-1", "cp1252", "cp437", "cp850", "koi8-r", "shift_jis", "gb18030"].includes(d.encoding || "utf-8") ? [] : [[d.encoding, d.encoding.toUpperCase()]])], d.encoding)}`)}
  ${pane("selection", `<h4>Options controlling copy and paste</h4>
    <label>Right mouse button</label>${radios("f-rc", [["", "Global setting"], ["paste", "Paste (PuTTY)"], ["menu", "Context menu"]], d.right_click)}
    <label>Copy on select</label>${radios("f-cos", [["", "Global setting"], ["on", "Yes"], ["off", "No"]], d.copy_on_select)}
    <label></label><span class="small">Shift + right-click always opens the menu.</span>`)}
  ${pane("colours", `<h4>Terminal colours</h4>
    <label>Colour scheme</label>${sel("f-tt", [["", "Use global setting"], ...Object.entries(TERM_SCHEMES).filter(([k]) => k !== "auto")], d.term_theme)}`)}
  ${pane("connection", `<h4>Options controlling the connection</h4>
    <label>Seconds between keepalives</label><input id="f-ka" type="number" min="0" value="${d.keepalive === 30 ? st.keepalive_seconds : d.keepalive}"><label></label><span class="small">0 = off</span>
    <label></label><label class="chk"><input type="checkbox" id="f-reconnect" ${d.auto_reconnect ? "checked" : ""}> reconnect automatically when the connection drops</label>
    <label></label><label class="chk"><input type="checkbox" id="f-nodelay" ${d.tcp_nodelay !== false ? "checked" : ""}> disable Nagle's algorithm (TCP_NODELAY)</label>`)}
  ${pane("data", `<h4>Data to send to the server</h4>
    <label>Auto-login username</label><input id="f-username" value="${esc(d.username || "")}" placeholder="(ask: login as:)">
    <label>Terminal-type string</label><input id="f-term" value="${esc(d.term_type)}">
    <label>Environment variables</label><textarea id="f-env" rows="3" placeholder="KEY=value per line">${esc(env)}</textarea>`)}
  ${pane("proxy", `<h4>Options controlling proxy usage</h4>
    <label>Proxy type</label>${sel("f-pxt", [["", "None"], ["socks4", "SOCKS 4"], ["socks5", "SOCKS 5"], ["http", "HTTP"], ["telnet", "Telnet"], ["cmd", "Local (command)"]], px.type || "")}
    <label>Proxy hostname</label><input id="f-pxh" value="${esc(px.host || "")}" placeholder="localhost">
    <label>Port</label><input id="f-pxp" type="number" value="${esc(String(px.port || ""))}" placeholder="1080">
    <label>Exclude hosts/IPs</label><input id="f-pxx" value="${esc(px.exclude || "")}">
    <label></label><label class="chk"><input type="checkbox" id="f-pxl" ${px.localhost ? "checked" : ""}> consider proxying local host connections</label>
    <label>Username</label><input id="f-pxu" value="${esc(px.username || "")}">
    <label>Password</label><input id="f-pxw" type="password" value="${esc(px.password || "")}" placeholder="${px.has_password ? "(saved – leave empty to keep)" : ""}">
    <label>Telnet / local command</label><input id="f-pxc" value="${esc(px.command || "")}" placeholder="plink -load jump -nc %host:%port">
    <label></label><div class="row"><button type="button" id="f-pxtest">Test proxy now</button><span class="small" id="f-pxres"></span></div>
    <h4>Interdependent sessions</h4>
    <label>Connect this session first</label><select id="f-cf">${sessOpt(d.connect_first, "Automatic – the session that forwards the proxy port")}</select>
    <label></label><span class="small">A proxy on localhost is usually another session's tunnel (for example D1080). DVSynq connects that session first and waits for the port – the way you would by hand in SuperPuTTY.</span>
    <label>SSH jump host</label><select id="f-jump">${sessOpt(d.jump_session, "— direct —")}</select>`)}
  ${pane("ssh", `<h4>Options controlling SSH connections</h4>
    <label></label><label class="chk"><input type="checkbox" id="f-comp" ${d.compression ? "checked" : ""}> enable compression</label>
    <label></label><label class="chk"><input type="checkbox" id="f-noshell" ${d.no_shell ? "checked" : ""}> don't start a shell or command at all</label>
    <label></label><span class="small">For a session that is only there for its tunnels, or for an account that may not have a shell.</span>`)}
  ${pane("kex", `<h4>Key exchange, ciphers and MACs</h4>
    <label></label><span class="small">DVSynq negotiates the strongest algorithms both sides support, in this order of preference:</span>
    <label>Key exchange</label><div class="algo" id="f-akex">…</div><label>Ciphers</label><div class="algo" id="f-acip">…</div><label>MACs</label><div class="algo" id="f-amac">…</div>`)}
  ${pane("hostkeys", `<h4>Host keys</h4>
    <label>Preferred types</label><div class="algo" id="f-ahk">…</div>
    <label></label><span class="small">New host keys are recorded in DVSynq's known-hosts store on first connect; a changed key is reported in the terminal.</span>`)}
  ${pane("auth", `<h4>Authentication</h4>
    <label>Method</label>${sel("f-auth", [["auto", "Auto (agent → keys → password)"], ["password", "Password / keyboard-interactive"], ["key", "Private key file"], ["agent", "SSH agent / Pageant"]], d.auth)}
    <label>Private key file</label><div style="display:flex;gap:6px"><input id="f-key" value="${esc(d.key_file || "")}" placeholder="C:\\Users\\me\\.ssh\\id_ed25519, a PuTTY .ppk or an EC2 .pem" spellcheck="false" style="flex:1"><button class="btn" type="button" data-keyimport="f-key" title="Import a PuTTY .ppk, OpenSSH or .pem private key into DVSynq">Import key…</button></div>
    <label>Identity (vault)</label><select id="f-identity"><option value="">— none —</option>${idOpts}</select>
    <label>Password</label><input id="f-pw" type="password" placeholder="${d.has_password ? "(saved – leave empty to keep)" : "(asked when connecting)"}">
    <label></label><label class="chk"><input type="checkbox" id="f-savepw" ${d.save_password ? "checked" : ""}> save the password (encrypted)</label>
    <label></label><label class="chk"><input type="checkbox" id="f-agentfwd" ${d.agent_forward ? "checked" : ""}> allow agent forwarding</label>`)}
  ${pane("x11", `<h4>X11 forwarding</h4>
    <label></label><label class="chk"><input type="checkbox" id="f-x11" ${d.x11 ? "checked" : ""}> enable X11 forwarding</label>
    <label>X display location</label><input id="f-x11d" value="${esc(d.x11_display || "localhost:0")}">`)}
  ${pane("tunnels", `<h4>Options controlling SSH port forwarding</h4>
    <label></label><label class="chk"><input type="checkbox" id="f-lall" ${d.local_accept_all ? "checked" : ""}> local ports accept connections from other hosts</label>
    <label></label><label class="chk"><input type="checkbox" id="f-rall" ${d.remote_accept_all ? "checked" : ""}> remote ports do the same (SSH-2 only)</label>
    <label>Forwarded ports</label><div class="tunlist"><select id="f-tl" multiple size="8"></select><div class="col"><button type="button" id="f-trm">Remove</button><button type="button" id="f-tup">▲</button><button type="button" id="f-tdn">▼</button></div></div>
    <label>Add new forwarded port</label><div class="tunadd">
      <div class="row"><span>Source port</span><input id="f-tsp" style="width:90px" placeholder="1080"><span>Destination</span><input id="f-tdst" style="flex:1" placeholder="10.0.0.5:22"><button type="button" id="f-tadd" class="primary">Add</button></div>
      ${radios("f-ttyp", [["L", "Local"], ["R", "Remote"], ["D", "Dynamic"]], "L")}
    </div>
    <label></label><div class="row"><button type="button" id="f-tcheck" ${live ? "" : "disabled title='Open the session first'"}>Check tunnels now</button><span class="small">listening here? reaching the destination through the server?</span></div>
    <label></label><span class="small" id="f-tnote">${live ? "Apply starts new forwards on this connection at once and stops removed ones." : "Forwards start when the session connects."}</span>`)}
  ${pane("telnet", `<h4>Telnet and raw TCP</h4>
    <label></label><span class="small">Telnet negotiation is automatic. Local echo is set under Terminal.</span>`)}
  ${pane("automation", `<h4>Logon automation</h4>
    <label>Logon actions<br><span class="small">expect => send</span></label><textarea id="f-logon" rows="4" placeholder="assword: => mypassword\\r&#10;\\$ $ => sudo -i\\r">${esc(la)}</textarea>
    <label>Remote commands</label><textarea id="f-startup" rows="4" placeholder="one command per line, sent after login">${esc(d.startup_commands || "")}</textarea>`)}
  ${pane("serial", `<h4>Options controlling local serial lines</h4>
    <label>Serial line</label><input id="f-sport" value="${esc(d.serial_port)}" list="dl-ports"><datalist id="dl-ports">${ports}</datalist>
    <label>Speed (baud)</label><input id="f-baud" type="number" value="${d.baud}">
    <label>Data bits</label><input id="f-dbits" type="number" value="${d.data_bits}">
    <label>Parity</label>${sel("f-parity", [["N", "None"], ["E", "Even"], ["O", "Odd"], ["M", "Mark"], ["S", "Space"]], d.parity)}
    <label>Stop bits</label>${sel("f-sbits", [["1", "1"], ["1.5", "1.5"], ["2", "2"]], d.stop_bits)}
    <label>Flow control</label>${sel("f-sflow", [["", "None"], ["xonxoff", "XON/XOFF"], ["rtscts", "RTS/CTS"], ["dsrdtr", "DSR/DTR"]], d.flow_control || "")}
`)}
  ${pane("localsh", `<h4>Local shell</h4>
    <label>Shell</label><input id="f-shell" value="${esc(d.shell || "")}" placeholder="pwsh.exe / powershell.exe / cmd.exe / wsl.exe / bash">`)}
  </div></div>`;
  const saved = !!(d.id && S.state.sessions.sessions.some(x => x.id === d.id));
  const buttons = live ? [
    ["Cancel", "", () => true],
    ["Apply", "primary", async () => { await applyLive(); return true; }],
  ] : [
    ["Save", "", async () => { await saveSess(); return true; }],
    ["Open", "primary", async () => { const pw = $("#f-pw").value, s2 = await saveSess(); openSession(s2.id, pw); return true; }],
  ];
  modal(title, body, buttons, { wide: true, cls: "putty", onopen: root => {
    mtabs(root);
    const p = $("#f-protocol");
    const setPort = v => { const def = { ssh: 22, telnet: 23, raw: 23, rdp: 3389, vnc: 5900 }[v]; if (def) $("#f-port").value = def; };
    p.onchange = () => { const r = $(`input[name="f-ct"][value="${["ssh", "serial"].includes(p.value) ? p.value : "other"}"]`); if (r) r.checked = true; setPort(p.value); };
    $$('input[name="f-ct"]', root).forEach(r => r.onchange = () => {
      if (r.value === "other") { if (["ssh", "serial"].includes(p.value)) p.value = "telnet"; } else p.value = r.value;
      setPort(p.value); if (r.value === "serial") $(".ptree [data-mt=serial]").click();
    });
    // Saved Sessions box: Load / Save / Delete, like PuTTY
    const all = () => S.state.sessions.sessions.slice().sort((a, b) => ((a.folder || "") + "/" + a.name).localeCompare((b.folder || "") + "/" + b.name));
    const fillList = () => { const q = $("#f-sfind").value.toLowerCase(); $("#f-slist").innerHTML = all().filter(x => !q || ((x.folder || "") + "/" + x.name + " " + x.host).toLowerCase().includes(q)).map(x => `<option value="${x.id}" ${x.id === d.id ? "selected" : ""}>${esc((x.folder ? x.folder + "/" : "") + x.name)}</option>`).join(""); };
    fillList(); $("#f-sfind").oninput = fillList;
    const picked = () => all().find(x => x.id === $("#f-slist").value);
    const load = () => { const x = picked(); if (!x) return toast("Pick a saved session", "warn"); root.closest(".overlay").remove(); editSession(x, { cat: "session" }); };
    $("#f-sload").onclick = load; $("#f-slist").ondblclick = load;
    if (live) { $("#f-sload").disabled = true; $("#f-sload").title = "Close Change Settings and use the session list to load another session"; }
    $("#f-ssave").onclick = guard(async () => { const r = await saveSess(); d.id = r.id; toast(`Saved "${r.name}"`, "ok"); setTimeout(() => root.isConnected && fillList(), 300); });
    $("#f-sdel").onclick = guard(async () => { const x = picked(); if (!x) return toast("Pick a saved session", "warn"); if (!await holdAsk(`Delete saved session "${x.name}"?`)) return; await api(`/api/sessions/${x.id}`, { method: "DELETE" }); S.state.sessions.sessions = S.state.sessions.sessions.filter(y => y.id !== x.id); fillList(); });
    $("#f-reconnect2").onchange = e => { $("#f-reconnect").checked = e.target.checked; };
    $("#f-reconnect").onchange = e => { $("#f-reconnect2").checked = e.target.checked; };
    api("/api/ssh_algorithms").then(a => { const f = (id, l) => { const el = $("#" + id); if (el) el.textContent = l.join("  ·  "); }; f("f-akex", a.kex); f("f-acip", a.ciphers); f("f-amac", a.macs); f("f-ahk", a.hostkeys); }).catch(() => { });
    $("#f-pxtest").onclick = guard(async () => {
      const r = await post("/api/proxy_test", { session: collect() });
      $("#f-pxres").innerHTML = `${r.ok ? "✔" : "✖"} ${esc(r.detail)}`; $("#f-pxres").className = "small " + (r.ok ? "ok" : "bad");
    });
    $("#f-tcheck").onclick = guard(async () => {
      $("#f-tcheck").disabled = true; $("#f-tcheck").textContent = "Checking…";
      try { showCheck(await post(`/api/tabs/${live.id}/action`, { action: "check_tunnels" }), live.info.title); }
      finally { $("#f-tcheck").disabled = false; $("#f-tcheck").textContent = "Check tunnels now"; }
    });
    const running = new Set(((live && live.info.tunnels) || []).filter(x => x.running !== false).map(x => `${x.type}${x.listen_port}`));
    const label = t => (t.type === "D" ? `D${t.listen_port}` : `${t.type}${t.listen_host && !["127.0.0.1", "localhost", ""].includes(t.listen_host) ? t.listen_host + ":" : ""}${t.listen_port}\t${t.dest_host}:${t.dest_port}`)
      + (live ? (running.has(`${t.type}${t.listen_port}`) ? "   ✔ running" : "   – not running") : "");
    const draw = () => { const l = $("#f-tl"); l.innerHTML = tun.map((t, i) => `<option value="${i}">${esc(label(t)).replace("\t", "&emsp;")}</option>`).join(""); };
    draw();
    $("#f-tadd").onclick = () => {
      const typ = ($('input[name="f-ttyp"]:checked') || {}).value || "L";
      const sp = $("#f-tsp").value.trim(), dst = $("#f-tdst").value.trim();
      const m = sp.match(/^(?:(.+):)?(\d+)$/);
      if (!m) return toast("Source port: a number, or address:port", "warn");
      const t = { type: typ, listen_host: m[1] || (typ === "R" ? "" : "127.0.0.1"), listen_port: +m[2] };
      if (typ !== "D") {
        const i = dst.lastIndexOf(":");
        if (i < 1 || !/^\d+$/.test(dst.slice(i + 1))) return toast("Destination: host:port", "warn");
        t.dest_host = dst.slice(0, i).replace(/^\[|\]$/g, ""); t.dest_port = +dst.slice(i + 1);
      }
      if (tun.some(x => x.type === t.type && +x.listen_port === t.listen_port)) return toast(`${t.type}${t.listen_port} is already in the list`, "warn");
      tun.push(t); $("#f-tsp").value = ""; $("#f-tdst").value = ""; draw();
    };
    $$('input[name="f-ttyp"]', root).forEach(r => r.onchange = () => { $("#f-tdst").disabled = r.value === "D" && r.checked; });
    const selIdx = () => [...$("#f-tl").selectedOptions].map(o => +o.value);
    $("#f-trm").onclick = () => { const s = new Set(selIdx()); tun = tun.filter((_, i) => !s.has(i)); draw(); };
    const move = dir => { const i = selIdx()[0]; const j = i + dir; if (i === undefined || j < 0 || j >= tun.length) return; [tun[i], tun[j]] = [tun[j], tun[i]]; draw(); $("#f-tl").options[j].selected = true; };
    $("#f-tup").onclick = () => move(-1); $("#f-tdn").onclick = () => move(1);
    $("#f-tl").ondblclick = () => { const i = selIdx()[0]; if (i === undefined) return; const t = tun[i]; $("#f-tsp").value = (t.listen_host && t.listen_host !== "127.0.0.1" ? t.listen_host + ":" : "") + t.listen_port; $("#f-tdst").value = t.type === "D" ? "" : `${t.dest_host}:${t.dest_port}`; const r = $(`input[name="f-ttyp"][value="${t.type}"]`); if (r) r.checked = true; tun.splice(i, 1); draw(); };
  } });
  function collect() {
    const v = id => $("#" + id).value, c = id => $("#" + id).checked, rv = n => ($(`input[name="${n}"]:checked`) || {}).value || "";
    const logon = v("f-logon").split("\n").filter(x => x.includes("=>")).map(x => { const [a, ...b] = x.split("=>"); return { expect: a.trim(), send: b.join("=>").trim() }; });
    const envv = Object.fromEntries(v("f-env").split("\n").filter(x => x.includes("=")).map(x => [x.split("=")[0].trim(), x.split("=").slice(1).join("=")]));
    const lall = c("f-lall"), rall = c("f-rall");
    const tunnels = tun.map(t => {
      const x = { ...t };
      if (x.type !== "R" && ["127.0.0.1", "0.0.0.0", "", "localhost"].includes(x.listen_host || "")) x.listen_host = lall ? "0.0.0.0" : "127.0.0.1";
      if (x.type === "R" && ["", "0.0.0.0"].includes(x.listen_host || "")) x.listen_host = rall ? "0.0.0.0" : "";
      return x;
    });
    const pxt = v("f-pxt");
    const body = {
      ...d, name: v("f-name"), folder: v("f-folder"), protocol: v("f-protocol"), host: v("f-host").trim(), port: +v("f-port"), username: v("f-username").trim(),
      color: c("f-nocolor") ? "" : v("f-color"), notes: v("f-notes"), production: v("f-prod"), close_on_exit: rv("f-coe"), log_session: c("f-log"), highlight: c("f-hl"), encoding: v("f-enc"),
      convert_eol: c("f-eol"), local_echo: rv("f-lecho"), no_bracketed_paste: c("f-nobp"), remote_title: c("f-rtitle"), confirm_close: rv("f-cc"),
      right_click: rv("f-rc"), copy_on_select: rv("f-cos"), tcp_nodelay: c("f-nodelay"),
      backspace: rv("f-bs"), bell: rv("f-bell"), cols: +v("f-cols") || 0, rows: +v("f-rows") || 0, scrollback: (+v("f-sb") === st.scrollback ? 0 : Math.min(+v("f-sb") || 0, 1000000)), window_title: v("f-wt").trim(),
      font_family: v("f-font").trim(), font_size: +v("f-fs") || 0, cursor_style: rv("f-cur"), cursor_blink: rv("f-blink"), term_theme: v("f-tt"),
      keepalive: +v("f-ka"), auto_reconnect: c("f-reconnect"), term_type: v("f-term"), env: envv,
      proxy: pxt ? { ...px, type: pxt, host: v("f-pxh") || "localhost", port: +v("f-pxp") || ({ http: 8080, telnet: 23 }[pxt] || 1080), exclude: v("f-pxx"), localhost: c("f-pxl"), username: v("f-pxu"), password: v("f-pxw"), command: v("f-pxc") } : {},
      connect_first: v("f-cf"), jump_session: v("f-jump"), compression: c("f-comp"), no_shell: c("f-noshell"),
      auth: v("f-auth"), key_file: v("f-key").trim(), identity: v("f-identity"), save_password: c("f-savepw"), agent_forward: c("f-agentfwd"),
      x11: c("f-x11"), x11_display: v("f-x11d"), tunnels, local_accept_all: lall, remote_accept_all: rall,
      logon_actions: logon, startup_commands: v("f-startup"),
      serial_port: v("f-sport"), baud: +v("f-baud"), data_bits: +v("f-dbits"), parity: v("f-parity"), stop_bits: +v("f-sbits"), flow_control: v("f-sflow"), shell: v("f-shell"),
    };
    delete body.has_password;
    if (v("f-pw")) body.password = v("f-pw"); else delete body.password;
    return body;
  }
  async function saveSess() {
    const b = collect();
    if (!b.password && !b.save_password) b.password = "";
    return await post("/api/sessions", b);
  }
  async function applyLive() {
    const b = collect();
    const r = await post(`/api/tabs/${live.id}/action`, { action: "settings", session: b, save: saved });
    const bits = [];
    if (r.started) bits.push(`${r.started} forward(s) started`);
    if (r.stopped) bits.push(`${r.stopped} stopped`);
    if ((r.errors || []).length) bits.push(`${r.errors.length} could not start – see the tab`);
    toast(`Settings applied${r.saved ? " and saved" : ""}${bits.length ? ": " + bits.join(", ") : ""}`, (r.errors || []).length ? "warn" : "ok");
  }
}
function showCheck(r, title) {
  const row = (ok, a, b, c) => `<tr class="${ok ? "ok" : "bad"}"><td>${ok ? "✔" : "✖"}</td><td>${esc(a)}</td><td>${esc(b)}</td><td>${esc(c)}</td></tr>`;
  const rows = [];
  if (r.proxy) rows.push(row(r.proxy.ok, "Proxy", r.proxy.what, r.proxy.detail));
  for (const t of r.tunnels) rows.push(row(t.ok, `${t.type} ${t.listen}`, t.dest, `${t.detail}${t.connections ? ` (${t.connections} conn)` : ""}`));
  const good = rows.length && !rows.some(x => x.includes('class="bad"'));
  modal(`Tunnel check – ${esc(title)}`, rows.length ? `<p class="${good ? "ok" : "bad"}">${good ? "Everything this session needs and forwards is working." : "Some items need attention:"}</p>
    <table class="chk-table"><tr><th></th><th>Item</th><th>Destination</th><th>Result</th></tr>${rows.join("")}</table>`
    : `<p>This session has no proxy and no port forwards.</p>`, [["Close", "primary", () => true]], { wide: true });
}
const checkTunnels = guard(async t => showCheck(await post(`/api/tabs/${t.id}/action`, { action: "check_tunnels" }), t.info.title));
const tabSettings = guard(async (t, cat) => {
  const r = await post(`/api/tabs/${t.id}/action`, { action: "session" });
  const saved = S.state.sessions.sessions.find(x => x.id === r.id);
  editSession({ ...r, has_password: saved ? saved.has_password : false }, { tab: t.id, cat });
});

// ------------------------------------------------------------------ menus & modals
function menu(e, items, keys = true) {                 // keys: false when the entries act on something else than the current tab
  if (e && e.stopPropagation) e.stopPropagation();  // opened from a button click: don't let the same click close it
  const m = $("#ctxmenu"); m.innerHTML = "";
  if (!aiOn()) items = items.filter((it, n) => it[2] !== "ai" && !(it === "-" && items[n + 1]?.[2] === "ai" && items.slice(n + 1).every(x => x[2] === "ai")));
  for (const it of items) {
    if (it === "-") { m.append(document.createElement("hr")); continue; }
    const d = document.createElement("div"), s = document.createElement("span");
    const [, lab, own] = it[0].match(/^(\s*.*?)(?:\s{3,}(\S.*))?$/);        // "Label   Ctrl+Shift+X" -> label + right-aligned shortcut
    const key = own || (keys ? directKey(lab) : "");
    s.textContent = lab; d.append(s);
    if (key) { const k = document.createElement("span"); k.className = "mk"; k.textContent = key; d.append(k); d.setAttribute("aria-keyshortcuts", key.replace(/Ctrl/g, "Control")); }
    d.onclick = () => { Tip.hide(); m.classList.add("hidden"); it[1](); };
    m.append(d);
  }
  underlineKeys($$(":scope > div", m));
  m.classList.remove("hidden");
  const x = Math.min(e.clientX, innerWidth - m.offsetWidth - 8), y = Math.min(e.clientY, innerHeight - m.offsetHeight - 8);
  m.style.left = x + "px"; m.style.top = y + "px"; growFrom(m, e.clientX, e.clientY);
}
document.addEventListener("click", e => { if (!e.target.closest("#ctxmenu")) $("#ctxmenu").classList.add("hidden"); });
/** Two windows with the same fields cannot be open together: one would read and save the values of the other. The open one stays. */
class WindowIsOpen extends Error { }
for (const ev of ["error", "unhandledrejection"]) addEventListener(ev, e => { const x = e.error || e.reason; if (x instanceof WindowIsOpen || x instanceof AiIsOff) { e.preventDefault(); toast(x.message, "warn"); } });
function modal(title, html, buttons = [], opt = {}) {
  const ov = document.createElement("div"); ov.className = "overlay";
  ov.innerHTML = `<div class="modal ${opt.wide ? "wide" : ""} ${opt.cls || ""}"><div class="mh">${title}<span class="grow"></span><button class="icon" data-close>✕</button></div><div class="mb">${html}</div>${buttons.length ? `<div class="mf"></div>` : ""}</div>`;
  const open = $$("[id]", ov).map(x => document.getElementById(x.id)?.closest("#modal-root .overlay")).find(Boolean);
  if (open) { open.firstElementChild.classList.remove("nudge"); void open.offsetWidth; open.firstElementChild.classList.add("nudge"); throw new WindowIsOpen(`Close "${$(".mh", open).innerText.split("\n")[0].trim()}" first. Both windows use the same fields`); }
  const before = document.activeElement;
  const close = () => { if (opt.stay?.()) return; ov.remove(); opt.onclose && opt.onclose(); if (before?.isConnected && before !== document.body && (!document.activeElement || document.activeElement === document.body)) before.focus({ preventScroll: true }); };      // the focus goes back to where it was
  ov.addEventListener("mousedown", e => { if (e.target === ov) close(); });
  $("[data-close]", ov).onclick = close;
  for (const [label, cls, fn, ai] of buttons) {
    if (ai && !aiOn()) continue;
    const b = document.createElement("button"); b.className = "btn " + cls; b.textContent = label;
    b.onclick = async () => { const done = working(b); b.disabled = true; try { if (await fn(ov)) close(); } catch (e) { toast(e.message, "error"); } b.disabled = false; done(); };
    $(".mf", ov).append(b);
  }
  ov.addEventListener("keydown", e => { if (e.key === "Escape") close(); });
  $("#modal-root").append(ov); growWindow(ov.firstElementChild);
  opt.onopen && opt.onopen(ov);
  setTimeout(() => { if (!ov.contains(document.activeElement)) { const f = ov.querySelector("input:not([type=hidden]):not([type=checkbox]),textarea,select"); f && f.focus(); } }, 0);
  return { el: ov, close };
}
function mtabs(root) {
  $$(".mtabs button", root).forEach(b => b.onclick = () => {
    $$(".mtabs button", root).forEach(x => x.classList.toggle("active", x === b));
    $$(".mtab", root).forEach(x => x.classList.toggle("active", x.dataset.mt === b.dataset.mt));
  });
}
function tabMenu(e, t) {
  const i = t.info;
  menu(e, [
    ["Change Settings…", () => tabSettings(t)],
    ["Tunnels / port forwarding…", () => tabSettings(t, "tunnels")],
    ["Check tunnels", () => checkTunnels(t)],
    "-",
    ["Duplicate", () => tabAction(t.id, "duplicate")],
    ["Reconnect", () => tabAction(t.id, "reconnect")],
    ["Rename…", () => renameTab(t)],
    ["Colour…", () => colourPicker(t)],
    ["Kubernetes context…", () => menu(e, kubeMenu(t), false)],
    ["Shown on the tabs…", () => menu(e, tabFactMenu(), false)],
    [(i.prod ? "☑ " : "☐ ") + "Production system", () => tabAction(t.id, "production", { value: i.prod ? "off" : "on" })],
    "-",
    [i.recording ? "■ Stop macro recording" : "● Record macro", () => i.recording ? tabAction(t.id, "record_stop", { name: prompt("Macro name", "macro-" + Date.now() % 100000) || "" }) : tabAction(t.id, "record_start")],
    ["Start logging", async () => { const r = await tabAction(t.id, "log_start"); r && toast("Logging to " + r.file, "ok"); }],
    ["Stop logging", () => tabAction(t.id, "log_stop")],
    ["📷 Screenshot", () => shoot("tab", t)],
    ["Export output…", () => exportTerminals("this", t.id)],
    ["Save as session…", () => saveAsSession(t)],
    ["Open SFTP", () => { S.sftp.tab = t.id; S.sftp.path = "."; showPanel("sftp"); }],
    "-",
    ["Ask AI: analyze this screen", () => askAgent(`Analyze the last 300 lines of tab "${i.title}" (id ${t.id}): what is happening, any errors, and what should I do?`), "ai"],
    ["Close", () => closeTab(t.id)],
    ["Close others", () => { const o = S.order.filter(x => x !== t.id); if (o.length && confirm(`Close ${o.length} other tab${o.length > 1 ? "s" : ""}?`)) o.forEach(x => tabAction(x, "close")); }],
  ], t.id === S.active);
}
// ---- clipboard: the system clipboard through DVSynq (works in the native window without permission prompts),
// falling back to the browser clipboard
/** The copy that is still on its way: a paste right after it waits, otherwise it would paste what was there before. */
let clipBusy = null;
function clipWrite(text) { const p = clipPut(text); clipBusy = p.catch(() => { }); return p; }
async function clipPut(text) {
  if (!text) return;
  try { const r = await post("/api/clipboard", { text }); if (!r.error) return; } catch (e) { }
  try { await navigator.clipboard.writeText(text); } catch (e) { toast("Copy blocked by the browser", "warn"); }
}
async function clipRead() {
  await Promise.race([clipBusy, new Promise(r => setTimeout(r, 3000))]);
  try { const r = await api("/api/clipboard"); if (!r.error) return r.text || ""; } catch (e) { }
  return await navigator.clipboard.readText();
}
function termMenu(e, t) {
  const sel = t.term.getSelection();
  // PuTTY: right-click pastes (a fresh selection is copied first, so select + right-click = paste it); Shift+right-click = menu
  const rc = (t.info.view || {}).right_click;
  if ((rc ? rc === "paste" : S.settings.right_click_paste) && !e.shiftKey) {
    (async () => { if (sel) { await clipWrite(sel); t.term.clearSelection(); } pasteInto(t); })();
    return;
  }
  menu(e, [
    ["Copy", () => clipWrite(sel)], ...(sel ? [["Copy with times", () => LineTimes.copy(t)]] : []), ["Paste", () => pasteInto(t)],
    ["Explain selection with AI", () => explainSelection(), "ai"],
    ["Commands…", () => deck()], ["Last output as table or tree…", () => outputView()],
    ["Find…", () => findBox(t)], ["Replace in copy…", () => SearchUI.open(true,t)], ["Select all", () => t.term.selectAll()], ["Clear scrollback", () => t.term.clear()],
    ["Times beside the lines…", () => LineTimes.choose(e)],
    ["Send Ctrl+C", () => wsSend({ t: "in", tab: t.id, connection: t.info.connection_id, d: "\x03" })],
    "-",
    ["Change Settings…", () => tabSettings(t)],
  ]);
}
/** A page can put more on the clipboard than it shows. Escape codes could end the "this is pasted text" mode of the shell and press Enter. */
const PASTE_TRICKS = /\x1b\[20[01]~|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u00ad\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff]/g;
function cleanPaste(text) {
  const out = text.replace(PASTE_TRICKS, ""), n = text.length - out.length;
  if (n) toast(`${n} hidden character${n > 1 ? "s were" : " was"} removed from the pasted text`, "warn", "", 5000);
  return out;
}
function pasteText(text) {
  const lines = text.replace(/\r\n?/g, "\n").replace(/\n$/, "").split("\n"), full = lines.filter(l => l.trim()), risk = riskNow(full);
  const note = l => /^\s*#/.test(l);                             // a comment: usually does nothing, but zsh can run what follows ; in it
  const red = full.filter((l, i) => risk[i] === "dangerous" && !(note(l) && !/[;&|`]|\$\(/.test(l))).sort((a, b) => note(a) - note(b)), row = l => l.length > 110 ? l.slice(0, 107) + "…" : l;
  return `Paste ${lines.length} line${lines.length > 1 ? "s" : ""}. Each line break can run a command at once.\n${red.length ? `\n${red.length} NOT SAFE:\n${red.slice(0, 5).map(l => "!! " + row(l)).join("\n")}\n` : ""}\n${
    lines.slice(0, 10).map(row).join("\n")}${lines.length > 10 ? `\n… ${lines.length - 10} more` : ""}\n\nInto`;
}
function allowPaste(t, text) {
  if (!t || t.id !== S.active || S.tabs.get(t.id) !== t) return false;
  if (!S.multiexec && (!safeOn() || !/[\r\n]/.test(text))) return true;
  const route = S.multiexec ? S.mirror : captureRoute([t.id]);
  return routeValid(route) && (!S.multiexec || mirrorValid()) &&
    reviewRoute(route, pasteText(text)) &&
    routeValid(route);
}
async function pasteInto(t) {
  try {
    const connection = t.info.connection_id, mirror = S.mirror, epoch = routeEpoch;
    if (S.active !== t.id) return toast("Activate the destination before pasting.", "warn");
    const txt = cleanPaste(await clipRead());
    if (epoch !== routeEpoch || S.active !== t.id || S.tabs.get(t.id)?.info.connection_id !== connection || S.mirror !== mirror)
      return toast("Destination changed. Paste cancelled.", "warn");
    if (allowPaste(t, txt)) { t.term.paste(txt); t.term.focus(); }        // from a menu too: the next key goes to the terminal
  } catch (e) { toast("Clipboard read blocked - use Ctrl+Shift+V", "warn"); }
}
function findBox(t) { SearchUI.open(false,t); }

// ------------------------------------------------------------------ keys
function keyHandler(e, t) {
  const ov = $("#modal-root .overlay");
  if (ov) {  // a dialog is open: never type into the shell behind it - forward the key to the dialog
    if (e.type === "keydown") {
      const inp = ov.querySelector("input:not([type=hidden]):not([type=checkbox]):not([type=file]),textarea");
      if (inp) {
        if (document.activeElement !== inp) inp.focus();
        if (e.key.length === 1 && !e.ctrlKey && !e.altKey && !e.metaKey) { inp.value += e.key; inp.dispatchEvent(new Event("input", { bubbles: true })); }
        else if (e.key === "Backspace") { inp.value = inp.value.slice(0, -1); inp.dispatchEvent(new Event("input", { bubbles: true })); }
        else if (["Enter", "ArrowDown", "ArrowUp", "Escape", "Tab"].includes(e.key)) inp.dispatchEvent(new KeyboardEvent("keydown", { key: e.key, bubbles: true }));
      }
    }
    e.preventDefault && e.preventDefault();
    return false;
  }
  if (e.type !== "keydown") return true;
  const k = e.key.toLowerCase();
  if (e.ctrlKey && e.shiftKey && e.code === "Digit0") { resetLayout(); return false; }
  if (e.ctrlKey && e.shiftKey) {
    if (k === "c") { clipWrite(t.term.getSelection()); return false; }
    if (k === "v") { pasteInto(t); return false; }
    if (["p", "n", "t", "h", "b"].includes(k)) t.term.blur();
    if (globalShortcut(e)) return false;
  }
  if (e.ctrlKey && k === "tab") { cycleTab(e.shiftKey ? -1 : 1); e.preventDefault(); return false; }
  if (e.altKey && !e.ctrlKey && /^Digit[1-9]$/.test(e.code)) { const id = S.order[+e.code.slice(5) - 1]; if (id) { activate(id); return false; } }
  if (e.ctrlKey && (k === "=" || k === "+" || k === "-")) { changeFont(k === "-" ? -1 : 1); e.preventDefault(); return false; }
  return true;
}
const globalShortcutsExtra = {};   // filled by tools.js
function globalShortcut(e) {
  const k = e.code === "Digit0" ? "0" : e.key.toLowerCase();
  const map = {
    " ": findTerminal, p: palette, t: () => reopenTab(), n: () => editSession({}), w: () => S.active && closeTab(S.active),
    d: () => S.active && tabAction(S.active, "duplicate"), f: () => S.active && findBox(S.tabs.get(S.active)),
    m: () => mirrorKeys(), a: () => togglePanel("agent"), s: () => exportTerminals(), g: () => setView(S.view === "grid" ? "tabs" : "grid"),
    e: explainSelection, z: toggleFocus, ")": resetLayout, "0": resetLayout, b: () => setMultiTab(!S.multiTab),
  };
  const f = map[k] || globalShortcutsExtra[k];
  if (f) { e.preventDefault(); f(); return true; }
  return false;
}
document.addEventListener("keydown", e => {
  if ($("#modal-root .overlay")) { if (e.ctrlKey && e.shiftKey && /^[ntwp]$/i.test(e.key)) e.preventDefault(); return; }        // an open window has the keyboard: nothing behind it is closed, copied or changed
  if (e.altKey && !e.ctrlKey && !e.shiftKey && /^Digit[1-9]$/.test(e.code)) { const id = S.order[+e.code.slice(5) - 1]; if (id) { e.preventDefault(); activate(id); } return; }
  if (e.ctrlKey && e.shiftKey && !e.target.closest(".xterm")) globalShortcut(e);
  else if (e.ctrlKey && e.key === "Tab" && !e.target.closest(".xterm")) { e.preventDefault(); cycleTab(e.shiftKey ? -1 : 1); }
});
function cycleTab(d) { if (!S.order.length) return; const i = S.order.indexOf(S.active); activate(S.order[(i + d + S.order.length) % S.order.length]); }
const changeFont = d => adjustTypography(d > 0 ? "plus" : "minus");
function setMultiExec(on) {
  if (on) {
    const ids = selectedTabs();
    if (ids.length < 2 || !ids.includes(S.active)) {
      toast("Check the current terminal and at least one other terminal to mirror typing.", "warn");
      return;
    }
    const r = captureRoute(ids);
    if (!r || !reviewRoute(r, "Mirror every keystroke, including pasted text") || !routeValid(r)) return;
    S.mirror = r;
  } else { S.mirror = null; if (S.multiexec && S.barForMirror) setMultiTab(false); }          // the bar came only for this
  S.multiexec = !!on;
  $("#btn-multiexec").classList.toggle("on", !!on);
  document.body.classList.toggle("mirroring", !!on); renderMultibar();
  renderStatus();
}
$("#btn-multiexec").onclick = () => setMultiExec(!S.multiexec);
$$("#viewbtns .icon").forEach(b => b.onclick = () => setView(b.dataset.view));

// ------------------------------------------------------------------ command bar & button bar
// A draft can outlive a focus change, reconnect or an asynchronous AI response.
function draftDestination() {
  const mode = S.multiTab ? "selected" : L.minimal ? "active" : $("#cmd-target").value;
  return JSON.stringify(targets(mode).map(id => [id, S.tabs.get(id).info.connection_id]));
}
$("#cmd-input").addEventListener("input", e => {
  if (!e.target.value.trim()) S.draftDestination = null;
  else S.draftDestination ??= draftDestination();
});
$("#cmdbar").onsubmit = guard(async e => {
  e.preventDefault();
  const inp = $("#cmd-input"), v = inp.value;
  if (!v.trim()) return;
  if (v.startsWith("#") && aiOn() && S.multiTab) { inp.value = ""; return multiAsk(v.slice(1).trim()); }
  if (v.startsWith("#") && aiOn()) { return nl2cmd(v.slice(1).trim()); }
  if (!targets(S.multiTab ? "selected" : $("#cmd-target").value).length)
    return toast("Choose a connected target first. Your command is still in the bar.", "warn");
  S.cmdHist.push({text: v, destination: S.draftDestination || draftDestination()}); S.cmdIdx = S.cmdHist.length;
  if (S.multiTab) return multiSend(v);
  if ($("#cmd-target").value === "active" && S.draftDestination && S.draftDestination !== draftDestination()) {
    const route = captureRoute([S.active]);
    if (!route || !reviewRoute(route, "Destination changed. Send this draft to the new terminal?")) return;
  }
  if (sendText(v + ($("#cmd-enter").checked ? "\r" : ""), $("#cmd-target").value, "cmdbar")) {
    inp.value = "";
    S.draftDestination = null;
  }
});
$("#cmd-input").onkeydown = e => {
  if (!S.cmdHist.length || !["ArrowUp", "ArrowDown"].includes(e.key)) return;
  S.cmdIdx = Math.max(0, Math.min(S.cmdHist.length, S.cmdIdx + (e.key === "ArrowUp" ? -1 : 1)));
  const prior = S.cmdHist[S.cmdIdx];
  e.target.value = prior?.text || "";
  S.draftDestination = prior?.destination || null;
  e.preventDefault();
};
function targets(mode) {
  const ids = mode === "all" ? S.order : mode === "selected" ? selectedTabs() : [S.active];
  return ids.filter(id => S.tabs.get(id)?.info.status === "connected");
}
function sendText(text, mode = "active", hist = "") {
  const r = captureRoute(mode === "selected" ? selectedTabs() : targets(mode));
  if (!r || (mode !== "active" && !reviewSend(r, "Send command", text))) return false;
  return sendRoute(r, text, hist);
}
function nl2cmd(q) {
  const inp = $("#cmd-input");
  if (S.agentBusy) return toast("DVSynq Brain is working on a task. Send this once it has finished, or press Stop.", "warn");
  inp.value = ""; inp.placeholder = "AI is writing the command…";
  S.nl2cmdPending = true;
  S.aiDraftDestination = draftDestination();
  askAgent(`Write ONE shell command for: ${q}\nTarget: ${S.active ? S.tabs.get(S.active).info.title : "generic Linux"}. Reply with only the command inside a single \`\`\`bash code block, fully literal, no explanation. Do not run it.`, { quiet: true });
}
function renderButtonBar() {
  const bar = $("#buttonbar"); bar.innerHTML = "";
  for (const sn of S.state.snippets.filter(s => s.pinned)) {
    const b = document.createElement("button"); b.className = "btn"; b.textContent = sn.name; b.title = sn.command + "\n(Shift+click: send to selected tabs)";
    b.onclick = e => runSnippet(sn, e.shiftKey ? "selected" : "active");
    bar.append(b);
  }
}

// ------------------------------------------------------------------ snippets & macros
function renderSnippets() {
  const q = $("#snip-filter").value.toLowerCase(), box = $("#snip-list");
  const groups = {};
  S.state.snippets.filter(s => !q || (s.name + s.command + s.folder).toLowerCase().includes(q)).forEach(s => (groups[s.folder || "General"] ||= []).push(s));
  box.innerHTML = Object.keys(groups).sort().map(g => `<div class="folder ${S.collapsed.has("sn:" + g) && !q ? "collapsed" : ""}" data-g="${esc(g)}"><div class="row">📁 <b>${esc(g)}</b> <span class="muted small">${groups[g].length}</span></div><div class="children">` +
    groups[g].map(s => `<div class="item" data-id="${s.id}" title="${esc(s.command)}"><button class="pinb" data-pin title="${s.pinned ? "Unpin from the button bar" : "Pin to the button bar"}" aria-pressed="${!!s.pinned}">${pinMark(s.pinned, s.id)}</button><span>${esc(s.name)}</span><span class="meta" data-risk>${esc(s.command)}</span></div>`).join("") + `</div></div>`).join("");
}
$("#snip-filter").oninput = renderSnippets;
$("#snip-list").addEventListener("click", e => {
  const row = e.target.closest(".folder>.row");
  if (row) { const g = "sn:" + row.parentElement.dataset.g; S.collapsed.has(g) ? S.collapsed.delete(g) : S.collapsed.add(g); return renderSnippets(); }
  const it = e.target.closest(".item"); if (!it) return;
  const sn = S.state.snippets.find(s => s.id === it.dataset.id);
  if (e.target.closest("[data-pin]")) { sn.pinned = !sn.pinned; pouring = sn.pinned ? sn.id : ""; return saveSnippets(); }
  runSnippet(sn, e.shiftKey ? "selected" : "active");
});
$("#snip-list").addEventListener("contextmenu", e => {
  const it = e.target.closest(".item"); if (!it) return; e.preventDefault();
  const sn = S.state.snippets.find(s => s.id === it.dataset.id);
  menu(e, [["Send to active", () => runSnippet(sn, "active")], ["Send to selected", () => runSnippet(sn, "selected")], ["Send to all", () => runSnippet(sn, "all")],
    ["Ask AI to run & explain", () => askAgent(`Run snippet "${sn.name}" (${sn.command}) on the active tab and explain the result.`), "ai"],
    ["Edit…", () => editSnippet(sn)], [sn.pinned ? "Unpin from button bar" : "Pin to button bar", () => { sn.pinned = !sn.pinned; saveSnippets(); }],
    ["Delete", async () => { if (!await holdAsk(`Delete the snippet "${sn.name}"?\n${sn.command}`)) return; S.state.snippets = S.state.snippets.filter(x => x !== sn); saveSnippets(); }]]);
});
$("#btn-new-snippet").onclick = () => editSnippet({});
const saveSnippets = guard(async () => { await post("/api/snippets", { snippets: S.state.snippets }); renderSnippets(); renderButtonBar(); });
function editSnippet(sn) {
  modal(sn.id ? "Edit snippet" : "New snippet", `<div class="form">
    <label>Name</label><input id="sn-name" value="${esc(sn.name || "")}">
    <label>Folder</label><input id="sn-folder" value="${esc(sn.folder || "")}">
    <label>Command</label><textarea id="sn-cmd" rows="4" spellcheck="false">${esc(sn.command || "")}</textarea>
    <label></label><span class="small muted">Placeholders: {{namespace}} or {{since:15m|1h|6h}} (choices). Multi-line = several commands.</span>
    <label></label><label class="chk"><input type="checkbox" id="sn-pin" ${sn.pinned ? "checked" : ""}> pin to button bar</label></div>`,
    [["Save", "primary", async () => {
      const n = { ...sn, id: sn.id || "u" + Date.now().toString(36), name: $("#sn-name").value, folder: $("#sn-folder").value, command: $("#sn-cmd").value, pinned: $("#sn-pin").checked };
      S.state.snippets = S.state.snippets.filter(x => x.id !== n.id).concat([n]); await saveSnippets(); return true;
    }]]);
}
function runSnippet(sn, mode) {
  const ph = [...new Set([...sn.command.matchAll(/\{\{\s*([\w.-]+)(?::([^}]*))?\s*\}\}/g)].map(m => m[1] + "\u0000" + (m[2] || "")))];
  const route = captureRoute(mode === "selected" ? selectedTabs() : targets(mode));
  if (!route) return;
  const send = async cmd => {
    if (!routeValid(route)) return toast("The original connection changed. Snippet cancelled.", "warn");
    if (!reviewSend(route, "Send snippet", cmd)) return;
    for (const line of cmd.split(/\r?\n/)) {
      if (!sendRoute(route, line + "\r", "flow")) return;
      await new Promise(resolve => setTimeout(resolve, 150));
    }
  };
  if (!ph.length) return send(sn.command);
  const fields = ph.map(p => { const [n, ch] = p.split("\u0000"); const last = localStorage.getItem("ph:" + n) || "";
    return `<label>${esc(n)}</label>` + (ch ? `<select data-ph="${esc(n)}">${ch.split("|").map(c => `<option ${c === last ? "selected" : ""}>${esc(c)}</option>`).join("")}</select>` : `<input data-ph="${esc(n)}" value="${esc(last)}" spellcheck="false">`); }).join("");
  modal(`Command builder – ${esc(sn.name)}`, `<div class="form">${fields}<label>Preview</label><pre class="out" id="ph-prev"></pre></div>`,
    [["Send", "primary", async ov => {
      const vals = Object.fromEntries($$("[data-ph]", ov).map(i => [i.dataset.ph, i.value]));
      if (Object.values(vals).some(v => !v.trim())) throw new Error("Fill all fields");
      Object.entries(vals).forEach(([k, v]) => { try { localStorage.setItem("ph:" + k, v); } catch (e) { } });
      send(fill(vals)); return true;
    }]], { onopen: ov => { const upd = () => $("#ph-prev", ov).textContent = fill(Object.fromEntries($$("[data-ph]", ov).map(i => [i.dataset.ph, i.value || `<${i.dataset.ph}>`]))); $$("[data-ph]", ov).forEach(i => i.oninput = i.onchange = upd); upd(); } });
  function fill(vals) { return sn.command.replace(/\{\{\s*([\w.-]+)(?::[^}]*)?\s*\}\}/g, (_, n) => vals[n] ?? ""); }
}
function renderMacros() {
  $("#macro-list").innerHTML = (S.state.macros || []).map(m => `<div class="card"><div class="title">⏺ ${esc(m.name)} <span class="muted small">${m.steps} steps</span><span class="grow"></span>
    <button class="icon" data-play="${esc(m.name)}" title="Play on active tab">▶</button><button class="icon" data-del="${esc(m.name)}" title="Delete">🗑</button></div></div>`).join("") || `<p class="muted small">Tab menu → Record macro</p>`;
}
$("#macro-list").addEventListener("click", guard(async e => {
  if (e.target.dataset.play) { if (!S.active) throw new Error("No active tab"); await tabAction(S.active, "play_macro", { name: e.target.dataset.play, connection: S.tabs.get(S.active).info.connection_id }); }
  if (e.target.dataset.del) { await api(`/api/macros/${encodeURIComponent(e.target.dataset.del)}`, { method: "DELETE" }); S.state.macros = S.state.macros.filter(m => m.name !== e.target.dataset.del); renderMacros(); }
}));

// ------------------------------------------------------------------ tunnels
async function refreshTunnels() {
  const [tn, st] = await Promise.all([api("/api/tunnels"), api("/api/state")]);
  S.state.tunnels = tn;
  for (const i of st.tabs || []) { const t = S.tabs.get(i.id); if (t) t.info.tunnels = i.tunnels; }   // live connection counts
  renderTunnels();
}
setInterval(() => { if (typeof panelVisible === "function" && panelVisible("tunnels") && document.visibilityState === "visible") refreshTunnels().catch(() => { }); }, 5000);
function renderTunnels() {
  const sessName = id => (findSession(id) || {}).name || id;
  const box = $("#tunnel-list");
  const tabT = [...S.tabs.values()].flatMap(t => (t.info.tunnels || []).map(x => ({ ...x, tab: t.info.title })));
  box.innerHTML = (S.state.tunnels || []).map(t => `<div class="card"><div class="title"><span class="dot ${t.running ? "running" : t.error ? "error" : ""}"></span>${esc(t.name || t.id)}</div>
    <div class="small muted">${t.type === "D" ? `SOCKS ${esc(t.listen_host)}:${t.listen_port}` : `-${t.type} ${esc(t.listen_host || "")}:${t.listen_port} → ${esc(t.dest_host)}:${t.dest_port}`} via ${esc(sessName(t.session))}${t.autostart ? " · autostart" : ""}${t.running ? ` · ${t.connections} conn` : ""}</div>
    ${t.error ? `<div class="err-text">${esc(t.error)}</div>` : ""}
    <div class="acts"><button class="btn" data-ta="${t.running ? "stop" : "start"}" data-id="${t.id}">${t.running ? "Stop" : "Start"}</button><button class="btn" data-ta="diagnose" data-id="${t.id}">🩺 Diagnose</button>
    <button class="btn ai-only" data-ta="ai" data-id="${t.id}">✦ AI fix</button><button class="btn" data-ta="edit" data-id="${t.id}">Edit</button><button class="btn" data-ta="del" data-id="${t.id}">🗑</button></div></div>`).join("")
    + (tabT.length ? `<h4 class="sub">Running inside tabs</h4>` + tabT.map(t => `<div class="card small"><span class="dot ${t.running ? "running" : "error"}"></span> ${esc(t.tab)}: ${t.type === "D" ? `SOCKS5 -D ${esc(t.listen_host || "127.0.0.1")}:${t.listen_port}` : `-${t.type} ${esc(t.listen_host || (t.type === "R" ? "server" : "127.0.0.1"))}:${t.listen_port} → ${esc(t.dest_host)}:${t.dest_port}`}${t.running ? ` <span class="muted">· ${t.connections || 0} conn</span>` : ""} ${t.error ? `<div class="err-text">${esc(t.error)}</div>` : ""}</div>`).join("") : "")
    || `<p class="muted">No tunnels. Click + to add a local (-L), remote (-R) or SOCKS (-D) tunnel.</p>`;
}
$("#tunnel-list").addEventListener("click", guard(async e => {
  const a = e.target.dataset.ta, id = e.target.dataset.id; if (!a) return;
  const t = S.state.tunnels.find(x => x.id === id);
  if (a === "start" || a === "stop") { const r = await api(`/api/tunnels/${id}/${a}`, { body: {}, throws: false }); if (r && r.error) { toast(r.error + " — running Tunnel Doctor…", "error"); diagnoseTunnel(id, r.error); } }
  if (a === "diagnose") diagnoseTunnel(id);
  if (a === "ai") askAgent(`Tunnel "${t.name}" (id ${id}) has a problem. Run diagnose_tunnel, explain the root cause and which port/config is right, propose fixes with impact, and ask me before applying anything.`);
  if (a === "edit") editTunnel(t);
  if (a === "del" && await holdAsk("Delete tunnel?")) await api(`/api/tunnels/${id}`, { method: "DELETE" });
  refreshTunnels();
}));
$("#btn-new-tunnel").onclick = () => editTunnel({});
function editTunnel(t) {
  const opts = S.state.sessions.sessions.filter(s => s.protocol === "ssh").map(s => `<option value="${s.id}" ${t.session === s.id ? "selected" : ""}>${esc((s.folder ? s.folder + "/" : "") + s.name)}</option>`).join("");
  modal(t.id ? "Edit tunnel" : "New SSH tunnel", `<div class="form">
    <label>Name</label><input id="tn-name" value="${esc(t.name || "")}" placeholder="kube-api ALPHA">
    <label>Via SSH session</label><select id="tn-sess">${opts}</select>
    <label>Type</label><select id="tn-type"><option value="L">Local (-L) this PC → remote service</option><option value="R">Remote (-R) server → this PC service</option><option value="D">Dynamic SOCKS5 (-D)</option></select>
    <label>Listen host</label><input id="tn-lh" value="${esc(t.listen_host || "127.0.0.1")}">
    <label>Listen port</label><div style="display:flex;gap:6px"><input id="tn-lp" type="number" value="${t.listen_port || ""}"><button class="btn" type="button" id="tn-free">Find free</button></div>
    <label>Destination host</label><input id="tn-dh" value="${esc(t.dest_host || "127.0.0.1")}" placeholder="as resolved on the SSH server (for -L)">
    <label>Destination port</label><input id="tn-dp" type="number" value="${t.dest_port || ""}">
    <label></label><label class="chk"><input type="checkbox" id="tn-auto" ${t.autostart ? "checked" : ""}> start automatically when DVSynq starts</label></div>`,
    [["Save & start", "primary", async () => {
      const spec = { ...t, name: $("#tn-name").value, session: $("#tn-sess").value, type: $("#tn-type").value, listen_host: $("#tn-lh").value, listen_port: +$("#tn-lp").value, dest_host: $("#tn-dh").value, dest_port: +$("#tn-dp").value, autostart: $("#tn-auto").checked };
      const saved = await post("/api/tunnels", spec);
      const r = await api(`/api/tunnels/${saved.id}/start`, { body: {}, throws: false });
      if (r.error) { toast("Start failed: " + r.error, "error"); diagnoseTunnel(saved.id, r.error); } else toast(`Tunnel listening on ${r.listen_host}:${r.listen_port}`, "ok");
      refreshTunnels(); return true;
    }]], { onopen: () => { $("#tn-type").value = t.type || "L"; $("#tn-free").onclick = guard(async () => { $("#tn-lp").value = (await post("/api/net", { tool: "find_free_port", port: +$("#tn-lp").value || 10000 })).result.free_port; }); } });
}
async function diagnoseTunnel(id, failed = "") {
  const plan = await post(`/api/tunnels/${id}/diagnose`, { plan: true }).catch(() => ({}));
  const server = !!plan.tab && confirm(`Check the SSH server too?\n\nThis read-only command will be typed into the tab "${plan.title}", where you can see it:\n\n${plan.command}\n\nCancel checks this PC only.`);
  const m = modal("🩺 Diagnose — Tunnel Doctor", `<p><span class="spinner"></span> Running checks…</p>`, [], { wide: true });
  try {
    const d = await post(`/api/tunnels/${id}/diagnose`, { server });
    S.diag[id] = d;
    const body = `<p><b>${d.status === "ok" ? '<span class="ok-t">✔ Healthy</span>' : '<span class="fail-t">✖ Problems found</span>'}</b> — ${esc(d.summary)} <span class="muted small">(${esc(d.checked_at)})</span></p>
      ${failed ? `<h4>What the server answered</h4><div class="diag-cause">${esc(failed)}</div>` : ""}
      <table class="grid"><tr><th>Check</th><th>Result</th><th>Detail</th></tr>${d.checks.map(c => `<tr><td>${esc(c.name)}</td><td class="${c.ok ? "ok-t" : "fail-t"}">${c.ok ? "PASS" : "FAIL"}</td><td>${esc(c.detail)}</td></tr>`).join("")}</table>
      ${d.root_causes.length ? `<h4>Root cause${d.root_causes.length > 1 ? "s" : ""}</h4>${d.root_causes.map(c => `<div class="diag-cause">${esc(c)}</div>`).join("")}` : ""}
      ${d.server_unchecked ? `<p class="warn-t">The server side was not checked. ${plan.tab ? "" : `Open <b>${esc(plan.session || "the tunnel's session")}</b>, then diagnose again.`}</p>` : ""}
      ${Object.keys(d.recommended || {}).length ? `<h4>Recommended configuration</h4><pre class="out">${esc(JSON.stringify(d.recommended, null, 2))}</pre>` : ""}
      ${d.fixes.length ? `<h4>Proposed fixes (each needs your confirmation)</h4>${d.fixes.map(f => `<div class="fix"><b>${esc(f.title)}</b>${f.optional ? ' <span class="badge">optional</span>' : ""}<div class="small">${esc(f.why)}</div>
        ${f.command ? `<pre class="out" data-risk>${esc(f.command)}</pre>` : `<pre class="out">${esc(JSON.stringify(f.patch))}</pre>`}
        ${(f.impact || []).map(i => `<div class="imp">⚠ ${esc(i)}</div>`).join("")}
        <div style="text-align:right"><button class="btn primary" data-fix="${esc(f.id)}">Apply this fix</button></div></div>`).join("")}` : ""}`;
    $(".mb", m.el).innerHTML = body;
    $(".mb", m.el).insertAdjacentHTML("beforeend", `<div style="text-align:right;margin-top:8px"><button class="btn ai-only" data-dg="ai">✦ Let the AI agent handle it</button> <button class="btn" data-dg="mop">📋 MOP of these fixes</button></div>`);
    $("[data-dg=ai]", m.el).onclick = () => { m.close(); askAgent(`Tunnel id ${id}: Tunnel Doctor found: ${d.root_causes.join(" | ") || "no root cause"}. Re-run diagnose_tunnel, explain, recommend the right ports/config, and ask me before applying fixes.`); };
    $("[data-dg=mop]", m.el).onclick = () => { m.close(); askAgent(`Create a MOP (txt + pdf) to fix tunnel id ${id} based on diagnose_tunnel results: pre-checks, each fix as a step with literal commands, impact, expected result and rollback.`); };
    $$("[data-fix]", m.el).forEach(b => b.onclick = guard(async () => {
      const f = d.fixes.find(x => x.id === b.dataset.fix);
      if (!confirm(`Apply "${f.title}"?\n\n${f.command ? `This command runs in a terminal you can see:\n${f.command}\n\n` : ""}${(f.impact || []).join("\n")}`)) return;
      b.disabled = true;
      const r = await post(`/api/tunnels/${id}/fix`, { fix_id: f.id });
      toast(r.restart_error ? "Applied, restart failed: " + r.restart_error : `Applied ${f.id}${r.exit_code != null ? " (exit " + r.exit_code + ")" : ""}`, r.restart_error || r.exit_code ? "warn" : "ok");
      if (r.output) b.insertAdjacentHTML("afterend", `<pre class="out">${esc(r.output)}</pre>`);
      refreshTunnels();
    }));
  } catch (e) { $(".mb", m.el).innerHTML = `<p class="fail-t">${esc(e.message)}</p>`; }
}

// ------------------------------------------------------------------ panels (docking engine lives in layout.js)
Object.assign(PANEL_HOOKS, {
  sftp: () => { if (!S.sftp.tab && S.active && S.tabs.get(S.active).info.supports_sftp) S.sftp.tab = S.active; renderSftp(); },
  docs: () => renderDocs(),
  kb: () => kbSearch(),
  agent: () => setTimeout(() => $("#agent-input").focus(), 0),
  tunnels: () => refreshTunnels(),
});
$$(".right-toggles .btn").forEach(b => b.onclick = () => togglePanel(b.dataset.panel));
$("#btn-view").onclick = e => viewMenu(e);
$("#btn-focus").onclick = () => toggleFocus();
$("#btn-resetview").onclick = () => resetLayout();

// ---- SFTP / SCP (File transfer)
const via = sep => { const v = ($("#sftp-via") || {}).value || "auto"; return v === "auto" ? "" : `${sep}via=${v}`; };
// The folder field of a panel. An answer from the server never changes what you are typing; leaving the field without Enter shows the real folder again
function pathField(sel, now, go) {
  const f = $(sel); let typing = false;
  const back = () => { if (typing) { typing = false; f.value = now(); } };
  f.oninput = () => { typing = true; };
  f.onblur = back;
  f.onkeydown = e => { if (e.key === "Enter") { typing = false; go(f.value); } else if (e.key === "Escape") back(); };
  return v => { if (!typing) f.value = v; };
}
let sftpAsk = 0;                                       // a slow answer from one server must never show up under another tab
async function renderSftp() {
  const box = $("#sftp-list"), ask = ++sftpAsk;
  const t = S.sftp.tab && S.tabs.get(S.sftp.tab);
  $("#sftp-tab").textContent = t ? t.info.title : "";
  if (!t || !t.info.supports_sftp) { box.innerHTML = `<p class="muted" style="padding:10px">Activate a connected SSH tab to browse files.</p>`; return; }
  skeleton(box, 9, "Reading the folder");
  try {
    const d = await api(`/api/sftp/${t.id}/list?path=${encodeURIComponent(S.sftp.path)}${via('&')}`);
    if (ask !== sftpAsk) return;
    if (d.need_scp) {
      S.sftp.entries = []; S.sftp.via = ""; $("#rm-status").textContent = "";
      box.innerHTML = `<div style="padding:10px"><p><b>${esc(t.info.title)}</b> has no SFTP.</p><p>SCP works too. Its folder commands (<code>ls</code>, <code>mkdir</code>, <code>mv</code>, <code>rm</code>) are typed into the terminal of this tab, where you see them.</p><button class="btn primary" id="use-scp">Use SCP for this tab</button></div>`;
      $("#use-scp").onclick = guard(async () => { await api(`/api/sftp/${t.id}/list?use_scp=1&path=${encodeURIComponent(S.sftp.path)}`); renderSftp(); });
      return;
    }
    S.sftp.path = d.path; showSftpPath(d.path);
    const sz = n => n > 1073741824 ? (n / 1073741824).toFixed(1) + "G" : n > 1048576 ? (n / 1048576).toFixed(1) + "M" : n > 1024 ? (n / 1024).toFixed(0) + "K" : n;
    S.sftp.entries = d.entries; S.sftp.via = d.via || "";
    if (typeof xfRemoteRendered === "function") xfRemoteRendered(t, d);
    box.innerHTML = `<table class="ftable">${d.entries.map(f => `<tr data-n="${esc(f.name)}" data-d="${f.dir ? 1 : 0}" draggable="true" class="${S.xsel && S.xsel.remote.has(f.name) ? "sel" : ""}"><td class="n">${f.dir ? icon("folder") : f.link ? "🔗" : icon("file")} ${esc(f.name)}</td><td>${f.dir ? "" : sz(f.size)}</td><td class="muted">${new Date(f.mtime * 1000).toLocaleString()}</td><td class="muted">${f.mode}</td>
      <td class="acts">${f.dir ? "" : `<button data-fa="dl" title="Download">⬇</button><button data-fa="edit" title="Edit">✎</button><button data-fa="tail" title="Tail -f in terminal">⤓</button><button class="ai-only" data-fa="ai" title="Analyze with AI">✦</button>`}<button data-fa="ren" title="Rename (F2)">✏</button><button data-fa="chmod" title="chmod">🔒</button><button data-fa="del" title="Delete (Del)">🗑</button></td></tr>`).join("")}</table>`;
  } catch (e) { if (ask !== sftpAsk) return; box.innerHTML = `<p class="fail-t" style="padding:10px">${esc(e.message)}</p>`; }
}
const sjoin = n => (S.sftp.path === "/" ? "" : S.sftp.path) + "/" + n;
$("#sftp-list").addEventListener("click", guard(async e => {
  const tr = e.target.closest("tr"); if (!tr) return;
  const name = tr.dataset.n, p = sjoin(name), tid = S.sftp.tab, a = e.target.dataset.fa;
  if (!a) { xfSelect("remote", name, e); return; }        // WinSCP: click selects, double-click opens / transfers
  if (a === "dl") window.open(`/api/sftp/${tid}/download?path=${encodeURIComponent(p)}${via('&')}`);
  if (a === "edit") editRemote(tid, p);
  if (a === "tail") {
    if (/[\x00-\x1f\x7f]/.test(p)) return toast("The name of this file has control characters. It is not typed into the terminal.", "warn");
    activate(tid); sendText(`tail -n 200 -f -- ${shellQuote(p)}\r`);              // the name comes from the server: it must stay one word
  }
  if (a === "ai") askAgent(`Analyze log file ${p} on tab ${tid} with log_digest, then explain the top problems with evidence and fixes.`);
  if (a === "ren") {
    const n = prompt("New name", name); if (!n) return;
    let r = await api(`/api/sftp/${tid}/op${via('?')}`, { body: { action: "rename", path: p, new_path: sjoin(n) }, throws: false });
    if (r.exists && confirm(`${n} already exists. Overwrite it?`)) r = await post(`/api/sftp/${tid}/op${via('?')}`, { action: "rename", path: p, new_path: sjoin(n), overwrite: true });
    else if (r.error && !r.exists) throw new Error(r.error);
    renderSftp();
  }
  if (a === "chmod") { const m = prompt("Octal mode", "644"); if (m) { await post(`/api/sftp/${tid}/op${via('?')}`, { action: "chmod", path: p, new_path: m }); renderSftp(); } }
  if (a === "del" && await holdAsk(`Delete ${p}?`)) { await post(`/api/sftp/${tid}/op${via('?')}`, { action: tr.dataset.d === "1" ? "rmdir" : "delete", path: p }); renderSftp(); }
}));
$("#sftp-up").onclick = () => { S.sftp.path = S.sftp.path.replace(/\/[^/]*$/, "") || "/"; renderSftp(); };
$("#sftp-refresh").onclick = renderSftp;
const showSftpPath = pathField("#sftp-path", () => S.sftp.path, v => { S.sftp.path = v; renderSftp(); });
$("#sftp-mkdir").onclick = guard(async () => { const n = prompt("Folder name"); if (n) { await post(`/api/sftp/${S.sftp.tab}/op${via('?')}`, { action: "mkdir", path: sjoin(n) }); renderSftp(); } });
// files out of an Explorer drop. A folder comes as a "file" that cannot be read: say so instead of failing
function droppedFiles(dt) {
  const dirs = new Set([...dt.items].map(i => i.webkitGetAsEntry?.()).filter(x => x?.isDirectory).map(x => x.name));
  if (dirs.size) toast(`Folders are not copied this way: ${[...dirs].join(", ")}. Open the folder on the This PC side and use Upload`, "warn");
  return [...dt.files].filter(f => !dirs.has(f.name));
}
async function uploadFiles(files) {
  const tab = S.sftp.tab, dir = S.sftp.path;      // fixed now: you may switch to another tab during the upload
  if (!tab) return toast("No SFTP tab", "warn");
  if (!files.length) return;
  const have = new Set(((await api(`/api/sftp/${tab}/list?path=${encodeURIComponent(dir)}${via('&')}`)).entries || []).map(x => x.name)), old = files.filter(f => have.has(f.name));
  if (old.length && !confirm(`${old.length} file(s) already exist in ${dir} on ${S.tabs.get(tab)?.info.title || "the server"}:\n\n${old.slice(0, 8).map(f => f.name).join("\n")}${old.length > 8 ? "\n…" : ""}\n\nOverwrite them?`))
    return toast("Upload cancelled - nothing was overwritten", "warn");
  for (const f of files) {
    const fd = new FormData(); fd.append("path", dir); fd.append("file", f, f.name);
    toast(`Uploading ${f.name}…`);
    await api(`/api/sftp/${tab}/upload${via('?')}`, { body: fd });
  }
  toast(`Uploaded ${files.length} file(s)`, "ok"); renderSftp();
}
$("#sftp-upload").onchange = guard(async e => { await uploadFiles([...e.target.files]); e.target.value = ""; });
const sl = $("#sftp-list");
sl.addEventListener("dragover", e => { e.preventDefault(); sl.classList.add("dragover"); });
sl.addEventListener("dragleave", () => sl.classList.remove("dragover"));
sl.addEventListener("drop", guard(async e => { e.preventDefault(); sl.classList.remove("dragover"); await uploadFiles(droppedFiles(e.dataTransfer)); }));
async function editRemote(tid, p) {
  const d = await api(`/api/sftp/${tid}/read?path=${encodeURIComponent(p)}${via('&')}`);
  const why = d.truncated ? "Only the first 5 MB are shown. Saving is disabled." : d.binary ? "This is not a text file. Saving is disabled, it would destroy the file." : "";
  const about = [d.encoding === "latin-1" ? "not UTF-8, saved in its own encoding" : "", d.crlf ? "Windows line ends, they stay" : "", d.mixed ? "mixed line ends: saving makes them all the same" : ""].filter(Boolean).join(" · ");
  let sha = d.sha;
  const save = async again => {
    const r = await api(`/api/sftp/${tid}/write${via('?')}`, { body: { path: p, content: ed.value, encoding: d.encoding, crlf: d.crlf, sha: again ? "" : sha }, throws: false });
    if (r.changed) return confirm(`${r.error}. Overwrite the other change?`) ? save(true) : false;
    if (r.error) { toast(r.error, "error"); return false; }
    sha = r.sha; was = ed.value; toast("Saved " + p, "ok"); return false;
  };
  const m = modal(`✎ ${esc(p)}`, `${why ? `<p class="fail-t">${why}</p>` : ""}${about && !why ? `<p class="muted small">${about}</p>` : ""}<textarea id="ed" style="width:100%;height:60vh" spellcheck="false"${why ? " readonly" : ""}></textarea>`,
    why ? [] : [["Save (Ctrl+S)", "primary", () => save()]], { wide: true, stay: () => ed.value !== was && !confirm("Close without saving your changes?") });
  const ed = $("#ed", m.el);
  ed.value = d.content; let was = ed.value; ed.setSelectionRange(0, 0);
  ed.onkeydown = e => { if (e.ctrlKey && e.key === "s") { e.preventDefault(); $(".mf .primary", m.el)?.click(); } };
}

// ---- KB
let kbSeq = 0;
async function kbStats() {
  try { const st = await api("/api/kb/stats"); $("#kb-stats").textContent = `${st.documents} docs · ${st.chunks} passages`; $("#kb-stats").title = "KB folder: " + st.folder; } catch (e) { }
}
function kbHl(text, q) {
  const words = q.toLowerCase().split(/[^\p{L}\p{N}_.\-/]+/u).filter(w => w.length > 2).map(w => w.length > 4 ? w.replace(/(?:ies|ing|ed|es|s|e|y)$/, "").replace(/([bdgmnprt])\1$/, "$1") : w).filter(Boolean);
  let h = esc(text);
  if (words.length) h = h.replace(new RegExp(`(${words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})[\\w.-]*`, "gi"), "<mark>$&</mark>");
  return h;
}
const KB_ICON = { ".pdf": "📕", ".docx": "📘", ".xlsx": "📗", ".pptx": "📙", ".png": "🖼", ".jpg": "🖼", ".jpeg": "🖼", ".gif": "🖼", ".bmp": "🖼", ".webp": "🖼", ".tif": "🖼", ".tiff": "🖼" };
const KB_IMG = [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"];
async function kbSearch() {
  const seq = ++kbSeq;
  const q = $("#kb-q").value.trim(), box = $("#kb-results");
  kbStats();
  if (!q) {
    skeletonIfEmpty(box, 5);
    const docs = await api("/api/kb/docs");
    if (seq !== kbSeq) return;  // a newer search finished first
    box.innerHTML = docs.map(d => `<div class="kbhit" data-doc="${esc(d.doc)}"><b>${KB_ICON[d.ext] || "📄"} ${esc(d.title)}</b> <span class="src ${d.source}">${d.source}</span>${d.ocr ? ` <span class="src ocr" title="text recognised locally (OCR)">OCR</span>` : ""} <span class="muted small">${d.sections} passages</span>${d.error ? `<div class="err-text small">⚠ ${esc(d.error)}</div>` : ""}</div>`).join("");
    return;
  }
  const hits = await api(`/api/kb/search?q=${encodeURIComponent(q)}`);
  if (seq !== kbSeq) return;
  box.innerHTML = (hits.length ? hits.map(h => `<div class="kbhit" data-doc="${esc(h.doc)}" data-line="${h.line}"><b>${esc(h.heading)}</b> <span class="src ${h.source}">${h.source}</span>${h.ocr ? ` <span class="src ocr">OCR</span>` : ""}
      <div class="muted small">${esc(h.title)} · <code>${esc(h.cite)}</code></div><div class="ex">${kbHl(h.excerpt.slice(0, 600), q)}</div></div>`).join("")
    : `<p class="muted">No passage in the local knowledge base matches "${esc(q)}".</p>`)
    + `<div style="margin-top:8px"><button class="btn ai-only" id="kb-ask">✦ Ask the agent about "${esc(q)}"</button></div>`;
  $("#kb-ask").onclick = () => askAgent(`Answer from my local knowledge base (kb_search; cite passages as [doc:line]): ${q}`);
}
let kbT; $("#kb-q").oninput = () => { clearTimeout(kbT); kbT = setTimeout(kbSearch, 250); };
$("#kb-results").addEventListener("click", guard(async e => { const h = e.target.closest(".kbhit"); if (h) await openKbDoc(h.dataset.doc, +h.dataset.line || 0); }));
async function openKbDoc(doc, line = 0) {
  const d = await api(`/api/kb/doc?doc=${encodeURIComponent(doc)}`);
  const del = !doc.startsWith("builtin:"), bin = [".pdf", ".docx", ".xlsx", ".pptx", ...KB_IMG].includes(d.ext);
  const img = KB_IMG.includes(d.ext) && d.ext !== ".tif" && d.ext !== ".tiff" ? `<img class="kbimg" src="/api/kb/doc?doc=${encodeURIComponent(doc)}&raw=1" alt="${esc(d.name)}"><div class="muted small">Text recognised locally (OCR):</div>` : "";
  const body = img + (d.ext === ".md" ? `<div class="msg ai">${md(d.content)}</div>`
    : `<pre class="kbdoc">${d.content.split(/\r\n|\r|\n/).map((l, i) => `<span id="kbl-${i + 1}" class="${line && i + 1 >= line && i + 1 < line + 6 ? "hl" : ""}"><i>${i + 1}</i>${esc(l) || " "}</span>`).join("")}</pre>`);
  const btns = [];
  if (bin) btns.push(["Open original " + d.ext, "", () => { window.open(`/api/kb/doc?doc=${encodeURIComponent(doc)}&raw=1`); }]);
  if (del) btns.push(["Check as MOP", "", () => { mopCheck(doc); return true; }]);
  if (del) btns.push(["Delete", "danger", async () => { if (await holdAsk("Delete this document?")) { await post("/api/kb", { action: "delete", doc }); kbSearch(); return true; } }]);
  modal(`${KB_ICON[d.ext] || "📄"} ${esc(d.name)} <span class="muted small">${esc(doc)}</span>`, body, btns, { wide: true, onopen: ov => { const el = line && ($("#kbl-" + line, ov) || kbPlace(ov, d.content, line)); el && el.scrollIntoView({ block: "center" }); } });
}
/** The place of a line in a Markdown page that is shown formatted: the smallest element with its text. */
function kbPlace(ov, text, line) {
  const box = $(".msg.ai", ov), plain = x => x.replace(/^[\s>#|*+-]+|^\d+\.\s+/g, "").replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").replace(/[*`|#\s]+/g, "");
  if (!box) return null;
  const lines = text.split(/\r\n|\r|\n/), all = [...box.querySelectorAll("h1,h2,h3,li,tr,pre,code,b,div")].map(e => [e, plain(e.textContent)]);
  for (let i = line - 1; i < Math.min(lines.length, line + 5); i++) {
    const want = plain(lines[i] || ""); if (want.length < 3) continue;
    const hit = all.filter(([, t]) => t.includes(want)).sort((a, b) => a[1].length - b[1].length)[0]?.[0];
    if (hit) { hit.classList.add("kb-here"); return hit; }
    const walk = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);                    // a line of a paragraph
    for (let n; (n = walk.nextNode());) if (plain(n.data).length > 2 && (plain(n.data).includes(want) || want.startsWith(plain(n.data)))) { const m = document.createElement("mark"); m.className = "kb-here"; n.replaceWith(m); m.append(n); return m; }
  }
  return null;
}
document.addEventListener("click", guard(async e => { const c = e.target.closest?.("a.cite"); if (!c) return; e.preventDefault(); await openKbDoc(c.dataset.doc, +c.dataset.line || 0); }));
$("#kb-add").onclick = () => modal("Add knowledge-base article", `<div class="form"><label>Title</label><input id="kb-t"><label>Markdown</label><textarea id="kb-c" rows="14"></textarea></div>`,
  [["Save", "primary", async () => { await post("/api/kb", { title: $("#kb-t").value, content: $("#kb-c").value }); kbSearch(); return true; }]], { wide: true });
$("#kb-upload").onchange = guard(async e => {
  const fd = new FormData(); for (const f of e.target.files) fd.append("file", f);
  toast(`Indexing ${e.target.files.length} file(s)…`, "info", "", 1500);
  const r = await api("/api/kb", { body: fd });
  const bad = r.files.filter(f => f.error), good = r.files.filter(f => !f.error);
  if (r.files.length > 3) {   // one summary; per-file reasons are shown in the document list
    toast(`Indexed ${good.length} of ${r.files.length} file(s), ${good.reduce((a, f) => a + f.chunks, 0)} passages` + (bad.length ? ` - ${bad.length} need attention: ` + bad.map(f => f.doc.replace(/^user:/, "")).slice(0, 4).join(", ") + (bad.length > 4 ? "…" : "") : ""), bad.length ? "warn" : "ok", "", 6000);
  } else {
    good.forEach(f => toast(`Indexed ${f.doc} (${f.chunks} passages)${f.replaced ? " - replaced the previous version" : ""}${f.ocr ? " - text read by local OCR" : ""}`, "ok", "", 3500));
    bad.forEach(f => toast(`${f.doc}: ${f.error}`, "error", "", 6000));
  }
  e.target.value = ""; kbSearch();
});
$("#kb-reindex").onclick = guard(async () => { const r = await post("/api/kb", { action: "reindex" }); toast(`Re-indexed: ${r.chunks} passages`, "ok", "", 1500); kbSearch(); });

// ---- Documents
async function renderDocs() {
  skeletonIfEmpty($("#docs-list"), 4);
  const docs = await api("/api/documents");
  const groups = {};
  docs.forEach(d => (groups[d.name.replace(/\.[^.]+$/, "")] ||= []).push(d));
  const best = files => ["md", "txt", "html", "pdf"].map(x => files.find(f => f.name.endsWith("." + x))).find(Boolean)?.name;
  $("#docs-list").innerHTML = Object.entries(groups).map(([base, files]) => `<div class="card"><div class="title">${base.startsWith("CS-") ? "🗒" : "📋"} ${esc(base)}</div><div class="small muted">${new Date(files[0].modified * 1000).toLocaleString()}</div>
    <div class="acts">${files.filter(f => !f.name.endsWith(".json")).map(f => `<button class="btn" data-open="${esc(f.name)}">${esc(f.name.split(".").pop().toUpperCase())}</button>`).join("")}
    ${base.startsWith("CS-") || !best(files) ? "" : `<button class="btn" data-check="${esc(best(files))}" title="Look for missing sections, unsafe commands and blanks">✔ Check</button>`}<button class="btn" data-dl="${esc(base)}">⬇ all</button><button class="btn" data-ddel="${esc(base)}">🗑</button></div></div>`).join("") || `<p class="muted">No documents yet. ${aiOn() ? "Ask the agent for a MOP, or click +." : "Click + to write a MOP."}</p>`;
  S.docGroups = groups;
}
$("#docs-list").addEventListener("click", guard(async e => {
  const o = e.target.dataset.open, dl = e.target.dataset.dl, del = e.target.dataset.ddel;
  if (e.target.dataset.check) mopCheck("document:" + e.target.dataset.check);
  if (o) window.open(`/api/documents/${encodeURIComponent(o)}?inline=${/\.(html|pdf|txt|md)$/.test(o) ? 1 : ""}`);
  if (dl) S.docGroups[dl].forEach((f, i) => setTimeout(() => window.open(`/api/documents/${encodeURIComponent(f.name)}`), i * 300));
  if (del && await holdAsk("Delete all formats of this document?")) { for (const f of S.docGroups[del]) await api(`/api/documents/${encodeURIComponent(f.name)}`, { method: "DELETE" }); renderDocs(); }
}));
$("#docs-new").onclick = () => newMop();
$("#docs-new-cs") && ($("#docs-new-cs").onclick = () => newCheatsheet());
$("#docs-check").onclick = () => mopCheck();
$("#docs-folder").onclick = () => launch("explorer", "documents");
function newCheatsheet() {
  family("mop", "cheat", modal("📋 Cheat sheet", `<div class="form">
    <label>Title</label><input id="cs-title" placeholder="Kubernetes quick reference">
    <label>Environment</label><input id="cs-env" placeholder="Production, context prod-cluster">
    <label>For</label><input id="cs-aud" placeholder="On-call engineers">
    <label>Intro</label><textarea id="cs-intro" rows="2"></textarea>
    <label>Commands</label><textarea id="cs-items" rows="10" placeholder="## Pods&#10;kubectl --context prod-cluster -n shop get pods :: List pods&#10;## Logs&#10;kubectl --context prod-cluster -n shop logs deploy/web --tail=200 :: Last 200 log lines"></textarea>
    <label>Tips</label><textarea id="cs-tips" rows="2" placeholder="one per line"></textarea>
    <label>Formats</label><div>${["md", "txt", "html", "pdf"].map(f => `<label class="chk" style="display:inline-flex;margin-right:8px"><input type="checkbox" class="cs-fmt" value="${f}" ${["md", "html", "pdf"].includes(f) ? "checked" : ""}> ${f}</label>`).join("")}</div>
    <label>Memory</label><div><label class="chk" style="display:inline-flex;gap:6px"><input type="checkbox" id="cs-mem" ${S.settings.cheatsheet_to_memory !== false ? "checked" : ""}> also save to the local RAG folder (Memory → Cheatsheets)${aiOn() ? ", so Brain can find and cite it" : ""}</label></div>
    <p class="small muted" style="grid-column:1/-1">One command per line as <code>command :: what it does</code>. Start a line with <code>##</code> for a new section.</p></div>`,
    [["✦ Let AI write it", "", async () => { askAgent(`Write a user cheat sheet titled "${$("#cs-title").value}" for ${$("#cs-env").value || "my environment"}${$("#cs-aud").value ? ", for " + $("#cs-aud").value : ""}. ${$("#cs-intro").value} Group literal commands (real names, no shell variables) by topic with one-line descriptions and add tips. Create it with create_cheatsheet in formats ${$$(".cs-fmt:checked").map(x => x.value).join(",")}.`); return true; }, "ai"],
    ["Create", "primary", async () => {
      const sections = [];
      $("#cs-items").value.split("\n").map(x => x.trim()).filter(Boolean).forEach(l => {
        if (l.startsWith("#")) { sections.push({ title: l.replace(/^#+\s*/, ""), items: [] }); return; }
        if (!sections.length) sections.push({ title: "Commands", items: [] });
        const i = l.lastIndexOf(" :: ");                  // with spaces: "::" alone is part of an IPv6 address
        sections[sections.length - 1].items.push(i < 0 ? { command: l } : { command: l.slice(0, i).trim(), description: l.slice(i + 4).trim() });
      });
      const cheatsheet = { title: $("#cs-title").value, environment: $("#cs-env").value, audience: $("#cs-aud").value, intro: $("#cs-intro").value, sections,
        tips: $("#cs-tips").value.split("\n").map(x => x.trim()).filter(Boolean) };
      const r = await post("/api/cheatsheet", { cheatsheet, formats: $$(".cs-fmt:checked").map(x => x.value), memory: $("#cs-mem").checked });
      toast("Created " + r.files.join(", ") + (r.memory ? ". Saved to Memory: " + r.memory.path : ""), "ok");
      if (r.memory_error) toast("Not saved to Memory: " + r.memory_error, "warn"); showPanel("docs"); return true;
    }]], { wide: true }));
}
function newMop() {
  family("mop", "new", modal("📋 New MOP", `<div class="form">
    <label>Title</label><input id="m-title" placeholder="Restart the web pods">
    <label>Environment</label><input id="m-env" placeholder="Production, context prod-cluster, namespace shop">
    <label>Purpose</label><textarea id="m-purpose" rows="2"></textarea>
    <label>Impact</label><input id="m-impact">
    <label>Prerequisites</label><textarea id="m-pre" rows="2" placeholder="one per line"></textarea>
    <label>Steps</label><textarea id="m-steps" rows="8" placeholder="Step title :: command one ;; command two&#10;Verify pods :: kubectl --context prod-cluster -n shop get pods"></textarea>
    <label>Verification</label><textarea id="m-ver" rows="2"></textarea>
    <label>Rollback</label><textarea id="m-rb" rows="2"></textarea>
    <label>Formats</label><div>${["txt", "pdf", "html", "md", "sh", "ps1"].map(f => `<label class="chk" style="display:inline-flex;margin-right:8px"><input type="checkbox" class="m-fmt" value="${f}" ${["txt", "pdf", "html"].includes(f) ? "checked" : ""}> ${f}</label>`).join("")}</div>
    <label>Memory</label><div><label class="chk" style="display:inline-flex;gap:6px"><input type="checkbox" id="m-mem" ${S.settings.mop_to_memory !== false ? "checked" : ""}> also save to the local RAG folder (Memory → MOP)${aiOn() ? ", so Brain can find and cite it" : ""}</label></div></div>`,
    [["✦ Let AI write it", "", async () => { askAgent(`Write a complete MOP titled "${$("#m-title").value}" for ${$("#m-env").value}. Purpose: ${$("#m-purpose").value}. Use literal commands only and create it with create_mop in formats ${$$(".m-fmt:checked").map(x => x.value).join(",")}.`); return true; }, "ai"],
    ["Create", "primary", async () => {
      const lines = id => $(id).value.split("\n").map(x => x.trim()).filter(Boolean);
      const mop = { title: $("#m-title").value, environment: $("#m-env").value, purpose: $("#m-purpose").value, impact: $("#m-impact").value, prerequisites: lines("#m-pre"),
        steps: lines("#m-steps").map(l => { const i = l.indexOf("::"), t = i < 0 ? l : l.slice(0, i), c = i < 0 ? "" : l.slice(i + 2); return { title: t.trim(), commands: c.split(";;").map(x => x.trim()).filter(Boolean) }; }),
        verification: lines("#m-ver"), rollback: lines("#m-rb") };
      const r = await post("/api/mop", { mop, formats: $$(".m-fmt:checked").map(x => x.value), memory: $("#m-mem").checked });
      toast("Created " + r.files.join(", ") + (r.memory ? ". Saved to Memory: " + r.memory.path : ""), "ok");
      if (r.memory_error) toast("Not saved to Memory: " + r.memory_error, "warn"); showPanel("docs"); return true;
    }]], { wide: true }));
}

// ------------------------------------------------------------------ AI agent (Claude-style)
function md(src) {
  const blocks = [];
  let s = String(src || "").replace(/```(\w*)\n?([\s\S]*?)```/g, (_, l, c) => {
    blocks.push(`<pre data-lang="${esc(l)}"><span class="cbtns"><button class="btn cb" data-cb="run" title="Send to active terminal">▶ run</button><button class="btn cb" data-cb="wrap">wrap</button><button class="btn cb" data-cb="save">save</button><button class="btn cb" data-cb="copy">copy</button></span><code>${esc(c.replace(/\n$/, ""))}</code></pre>`);
    return `\u0000${blocks.length - 1}\u0000`;
  });
  s = esc(s);
  s = s.replace(/^((?:\|.*\|[ \t]*(?:\n|$))+)/gm, tbl => {
    const rows = tbl.trim().split("\n").filter(r => !/^\|\s*:?-{2,}/.test(r));
    return `<div class="tblwrap"><span class="cbtns"><button class="btn cb" data-cb="tsv">copy TSV</button><button class="btn cb" data-cb="csv">save CSV</button></span><table>${rows.map((r, i) => `<tr>${r.replace(/^\||\|$/g, "").split("|").map(c => i ? `<td>${c.trim()}</td>` : `<th>${c.trim()}</th>`).join("")}</tr>`).join("")}</table></div>`;
  });
  s = s.replace(/^### (.*)$/gm, "<h3>$1</h3>").replace(/^## (.*)$/gm, "<h2>$1</h2>").replace(/^# (.*)$/gm, "<h1>$1</h1>")
    .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/`([^`\n]+)`/g, "<code>$1</code>")
    .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, '<a href="$2" title="$2" target="_blank" rel="noopener noreferrer">$1</a>')
    .replace(/\[((?:user|builtin):(?:[^\]\n]|\[OCR\])*)\]/g, (all, x) => {                                // a source: [user:MOP/web.md:12]
      const one = p => { const m = /^((?:user|builtin):.+?)(?::(\d+)(?:\s*[-–]\s*\d+)?)?((?: \((?:page|slide|sheet) [^)]*\))?(?: \[OCR\])?)$/.exec(p.trim()); return m && `<a href="#" class="cite" data-doc="${m[1]}" data-line="${m[2] || 0}" title="Open this place in the document">${p.trim()}</a>`; };
      const parts = x.split(/[;,]\s*(?=(?:user|builtin):)/).map(one); return parts.every(Boolean) ? `[${parts.join("; ")}]` : all; })
    .replace(/^(?:[-*] .*(?:\n|$))+/gm, m => `<ul>${m.trim().split("\n").map(l => `<li>${l.slice(2)}</li>`).join("")}</ul>`)
    .replace(/^(?:\d+\. .*(?:\n|$))+/gm, m => `<ol>${m.trim().split("\n").map(l => `<li>${l.replace(/^\d+\.\s/, "")}</li>`).join("")}</ol>`)
    .replace(/\n{2,}/g, "<p></p>").replace(/\n/g, "<br>");
  return s.replace(/\u0000(\d+)\u0000/g, (_, i) => blocks[i]);
}
const log = () => $("#agent-log");
const atEnd = () => { const l = log(); return l.scrollHeight - l.scrollTop - l.clientHeight < 260; };
$("#agent-log").addEventListener("scroll", () => $("#agent-latest").classList.toggle("hidden", atEnd()));
$("#agent-latest").onclick = () => { log().scrollTop = 1e9; };
const scrollLog = () => { const l = log(); if (l.scrollHeight - l.scrollTop - l.clientHeight < 260) l.scrollTop = 1e9; };
function addMsg(cls, html) { const d = document.createElement("div"); d.className = "msg " + cls; d.innerHTML = html; log().append(d); log().scrollTop = 1e9; return d; }
function download(name, text, mime = "text/plain") { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: mime })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }
$("#agent-log").addEventListener("click", e => {
  const b = e.target.closest("[data-cb]"); if (!b) return;
  const kind = b.dataset.cb;
  if (["tsv", "csv"].includes(kind)) {
    const rows = $$("tr", b.closest(".tblwrap")).map(tr => $$("th,td", tr).map(c => c.textContent.trim()));
    if (kind === "tsv") { clipWrite(rows.map(r => r.join("\t")).join("\n")); toast("Table copied (paste into Excel)", "ok", "", 1500); }
    else download("table_" + Date.now() + ".csv", rows.map(r => r.map(c => /[",\n]/.test(c) ? `"${c.replace(/"/g, '""')}"` : c).join(",")).join("\r\n"), "text/csv");
    return;
  }
  const pre = b.closest("pre"), code = $("code", pre).textContent;
  if (kind === "copy") { clipWrite(code); toast("Copied", "ok", "", 1500); }
  if (kind === "wrap") pre.classList.toggle("wrap");
  if (kind === "save") download("snippet_" + Date.now() + ({ bash: ".sh", sh: ".sh", powershell: ".ps1", ps1: ".ps1", yaml: ".yaml", json: ".json", python: ".py" }[pre.dataset.lang] || ".txt"), code);
  if (kind === "run") { if (!S.active) return toast("No active tab", "warn"); if (confirm((pre.classList.contains("risk-danger") ? "⛔ NOT SAFE: this can delete, stop or restart something.\n\n" : "") + "Send to " + S.tabs.get(S.active).info.title + "?\n\n" + code)) sendText(code.split("\n").join("\r") + "\r"); }
});

// ---- attachments (📎, drag & drop, paste screenshots, terminal capture)
S.pending = [];
function renderPending() {
  $("#agent-atts").innerHTML = S.pending.map((p, i) => `<span class="chip">${p.thumb ? `<img src="${p.thumb}">` : kindIcon(p.kind || guessKind(p.name))} ${esc(p.name)} <span class="muted">${fmtSize(p.size)}</span><b data-rm="${i}" title="Remove">✕</b></span>`).join("");
}
const fmtSize = n => n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : n > 1024 ? (n / 1024).toFixed(0) + " KB" : n + " B";
const guessKind = n => /\.(png|jpe?g|gif|webp|bmp)$/i.test(n) ? "image" : /\.pdf$/i.test(n) ? "pdf" : /\.(zip|tar|tgz|gz)$/i.test(n) ? "archive" : /\.(docx|xlsx|pptx)$/i.test(n) ? "office" : "text";
const kindIcon = k => ({ image: "🖼", pdf: "📕", archive: "🗜", gzip: "🗜", office: "📄", text: "📝", binary: "📦" }[k] || "📎");
function addFiles(files) {
  for (const f of files) {
    if (f.size > 200 * 1048576) { toast(`${f.name}: larger than 200 MB`, "error"); continue; }
    const p = { file: f, name: f.name || "pasted.png", size: f.size, kind: guessKind(f.name || "x.png") };
    if (p.kind === "image") p.thumb = URL.createObjectURL(f);
    S.pending.push(p);
  }
  renderPending(); showPanel("agent"); $("#agent-input").focus();
}
$("#agent-atts").addEventListener("click", e => { if (e.target.dataset.rm !== undefined) { S.pending.splice(+e.target.dataset.rm, 1); renderPending(); } });
$("#agent-file").onchange = e => { addFiles([...e.target.files]); e.target.value = ""; };
$("#agent-attach-term").onclick = guard(async () => {
  if (!S.active) throw new Error("No active tab");
  const t = S.tabs.get(S.active), sel = t.term.getSelection();
  const r = sel ? await post("/api/attachments", { text: sel, name: t.info.title.replace(/\W+/g, "_") + "_selection.txt", source: "terminal" })
    : await post("/api/attachments", { tab: S.active, lines: 2000 });
  S.pending.push({ id: r[0].id, name: r[0].name, size: r[0].size, kind: r[0].kind }); renderPending();
});
$("#agent-input").addEventListener("paste", e => {
  const files = [...(e.clipboardData?.items || [])].filter(i => i.kind === "file").map(i => i.getAsFile()).filter(Boolean);
  if (files.length) { e.preventDefault(); addFiles(files.map((f, i) => f.name && f.name !== "image.png" ? f : new File([f], `screenshot_${new Date().toISOString().slice(11, 19).replace(/:/g, "")}${i ? "_" + i : ""}.png`, { type: f.type }))); }
});
const ap = $("#rp-agent");
ap.addEventListener("dragover", e => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); ap.classList.add("dragover"); } });
ap.addEventListener("dragleave", e => { if (!ap.contains(e.relatedTarget)) ap.classList.remove("dragover"); });
ap.addEventListener("drop", e => { if (e.dataTransfer.files.length) { e.preventDefault(); ap.classList.remove("dragover"); addFiles([...e.dataTransfer.files]); } });
async function uploadPending() {
  const ids = S.pending.filter(p => p.id).map(p => p.id), up = S.pending.filter(p => !p.id);
  if (up.length) {
    const fd = new FormData(); up.forEach(p => fd.append("files", p.file, p.name));
    $("#agent-send").textContent = "Uploading…";
    const r = await api("/api/attachments", { body: fd }); ids.push(...r.map(m => m.id));
  }
  S.pending.forEach(p => p.thumb && URL.revokeObjectURL(p.thumb)); S.pending = []; renderPending();
  return ids;
}

// ---- send / regenerate / edit
S.cards = new Map(); S.queue = []; S.queuePaused = false;
// While a task runs the composer stays open. The main button does the likelier thing, the second one the other:
// working -> Queue / Send now; an approval is waiting -> Send now (declines it and tells the AI what to do) / Queue.
const waitingCard = () => [...S.cards.values()].find(c => c.live);
function composerState() {
  const cur = S.tabs.get(S.active)?.info, tgt = $("#agent-target");
  tgt.textContent = cur ? `Current tab: ${cur.title}` : "No tab open";
  tgt.title = "A message works on the tab that is current when you send it. Brain asks before it uses any other tab.";
  const wait = !!waitingCard(), busy = !!S.agentBusy, main = !busy ? "send" : wait ? "now" : "queue";
  const label = { send: "Send", now: "Send now", queue: "Queue" }, tip = { send: "Enter", now: "The AI reads it at once. A waiting approval is declined; a command that is already running finishes first.", queue: "Runs when the current task has finished" };
  const send = $("#agent-send"), alt = $("#agent-alt"), other = main === "queue" ? "now" : "queue";
  send.dataset.mode = main; send.textContent = S.uploading ? "Uploading…" : label[main]; send.title = tip[main] + (main === "send" ? "" : " (Enter)"); send.disabled = !!S.uploading;
  alt.classList.toggle("hidden", !busy); alt.dataset.mode = other; alt.textContent = label[other]; alt.title = tip[other] + " (Ctrl+Enter)"; alt.disabled = !!S.uploading;
  $("#agent-stop").disabled = !busy; $("#agent-stop").classList.toggle("hidden", !busy);
  const st = $("#agent-status");
  st.className = wait ? "wait" : ""; st.hidden = !busy && !S.editing;
  if (S.editing) st.innerHTML = `<span>✎ Editing an earlier message.</span> <span class="muted">Enter continues from there, Esc cancels. The old answer is kept; commands that ran are not undone.</span>`;
  else if (busy) st.innerHTML = wait ? `<span>⚠ Waiting for your approval.</span> <span class="muted">Or type what to do instead.</span><span class="grow"></span><button class="btn cb" type="button" data-show>Show</button>`
    : `<span class="spinner"></span> <span class="muted">Working${S.taskHome ? " on " + esc(S.taskHome) : ""}. You can keep typing.</span>`;
}
function setBusy(b) { S.agentBusy = b; if (!b) for (const c of S.cards.values()) c.live = false; composerState(); }
$("#agent-status").onclick = e => { if (e.target.dataset.show !== undefined) waitingCard()?.el.scrollIntoView({ block: "center" }); };
function uiCtx() { const sel = S.active ? S.tabs.get(S.active).term.getSelection() : ""; return { active_tab: S.active, selected_tabs: selectedTabs(), selection: sel, view: S.view }; }
// mode: send | queue | now. Returns false when nothing was sent, so that the composer can keep the text.
async function askAgent(text, opt = {}) {
  if (!aiOn()) { aiOffHint(); return false; }
  if (!panelVisible("agent") && !opt.quiet) showPanel("agent");
  if (S.uploading) return false;
  const mode = opt.mode || (S.agentBusy ? "queue" : "send");
  let attachments = [];
  if (S.pending.length) {
    S.uploading = true; composerState();
    try { attachments = await uploadPending(); } catch (e) { toast("Upload failed: " + e.message, "error"); return false; } finally { S.uploading = false; composerState(); }
  }
  if (!wsSendOk()) { toast("Not connected to the DVSynq engine. Your message is still in the box.", "error"); return false; }
  if (S.editing) { const uid = S.editing; endEdit(); setBusy(true); wsSend({ t: "agent_regenerate", uid, text, ui: uiCtx() }); return true; }
  if (!S.agentBusy) setBusy(true);
  wsSend({ t: "agent_ask", mode, text, attachments, ui: uiCtx() });
  return true;
}
const wsSendOk = () => ws && ws.readyState === 1;
const saveDraft = () => { try { localStorage.setItem("dvsynq_draft", S.editing ? "" : $("#agent-input").value); } catch (e) { /* private mode */ } };
async function submitComposer(mode) {
  const inp = $("#agent-input"), v = inp.value.trim();
  if ((!v && !S.pending.length) || S.uploading) return;
  inp.value = "";
  const ok = await askAgent(v || "Please analyse the attached file(s).", { mode });
  if (!ok && !inp.value) inp.value = v;
  inp.dispatchEvent(new Event("input"));
}
function startEdit(uid, text) {
  S.editing = uid; const f = $("#agent-form"), inp = $("#agent-input"); f.classList.add("editing"); inp.value = text; inp.focus(); composerState();
}
function endEdit() { S.editing = ""; $("#agent-form").classList.remove("editing"); composerState(); }
$("#agent-form").onsubmit = e => { e.preventDefault(); submitComposer($("#agent-send").dataset.mode); };
$("#agent-alt").onclick = () => submitComposer($("#agent-alt").dataset.mode);
$("#agent-input").addEventListener("input", saveDraft);
$("#agent-input").onkeydown = e => {
  if (e.isComposing) return;
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submitComposer((e.ctrlKey && S.agentBusy ? $("#agent-alt") : $("#agent-send")).dataset.mode); }
  else if (e.key === "Escape") { if (S.editing) { endEdit(); e.target.value = ""; } else if (S.agentBusy && !e.target.value) wsSend({ t: "agent_stop" }); }
  else if (e.key === "ArrowUp" && !e.target.value && !S.agentBusy && !S.pending.length && S.lastUser?.dataset.uid) { e.preventDefault(); startEdit(S.lastUser.dataset.uid, S.lastUser.dataset.text); }
};
// Alt+Y / Alt+N answer the waiting approval from the chat panel. Dangerous actions always need the button.
$("#rp-agent").addEventListener("keydown", e => {
  if (!e.altKey || e.ctrlKey || !/^[yn]$/i.test(e.key)) return;
  const c = waitingCard(); if (!c) return;
  e.preventDefault();
  if (/y/i.test(e.key) && (c.risk === "dangerous" || c.other)) { c.el.scrollIntoView({ block: "center" }); return toast(c.other ? "This uses another tab: use the button to allow it." : "Dangerous action: use the button to approve it.", "warn"); }
  $(`[data-ok="${/y/i.test(e.key) ? 1 : 0}"]`, c.el)?.click();
});
const queueOp = (action, id = "", text = "") => wsSend({ t: "agent_queue", action, id, text });
function renderQueue() {
  const box = $("#agent-queue"), open = $("textarea", box), keep = open && { id: open.dataset.qe, v: open.value };
  box.hidden = !S.queue.length;
  box.innerHTML = S.queue.length ? `<div class="qh"><b>${S.queuePaused ? "⏸ Queue paused" : "Queued"}</b> <span class="muted">${S.queue.length}</span><span class="grow"></span>${S.queuePaused ? `<button class="btn cb" type="button" data-q="resume">Resume</button>` : ""}<button class="btn cb" type="button" data-q="clear">Clear</button></div>`
    + S.queue.map((q, i) => `<div class="qi" data-id="${esc(q.id)}"><span class="qt" title="${esc(q.text)}">${esc(q.text)}${q.files ? ` <span class="muted">📎 ${q.files}</span>` : ""}${q.tab ? ` <span class="muted">· ${esc(q.tab)}</span>` : ""}</span>
      <button class="btn cb" type="button" data-q="now" title="Send now: the AI reads it at once">Send now</button><button class="icon" type="button" data-q="up" title="Move up" aria-label="Move up" ${i ? "" : "disabled"}>↑</button><button class="icon" type="button" data-q="edit" title="Edit" aria-label="Edit">✎</button><button class="icon" type="button" data-q="remove" title="Remove" aria-label="Remove">✕</button></div>`).join("") : "";
  if (keep && S.queue.some(q => q.id === keep.id)) editQueued(keep.id, keep.v);
}
function editQueued(id, value) {
  const row = $(`#agent-queue [data-id="${CSS.escape(id)}"]`), t = document.createElement("textarea");
  t.dataset.qe = id; t.rows = 2; t.value = value; $(".qt", row).replaceWith(t); t.focus();
  t.onkeydown = e => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); const v = t.value.trim(); t.remove(); v ? queueOp("edit", id, v) : renderQueue(); }
    if (e.key === "Escape") { e.stopPropagation(); t.remove(); renderQueue(); }
  };
}
$("#agent-queue").onclick = e => {
  const op = e.target.closest("[data-q]")?.dataset.q, id = e.target.closest("[data-id]")?.dataset.id || ""; if (!op) return;
  if (op === "edit") { const open = $("#agent-queue textarea"); if (open?.dataset.qe === id) return open.focus(); renderQueue(); return editQueued(id, S.queue.find(q => q.id === id)?.text || ""); }
  queueOp(op, id);
};
$("#agent-stop").onclick = () => wsSend({ t: "agent_stop" });
$("#agent-reset").onclick = () => post("/api/agent/conversations", { action: "new" });
$("#agent-mop").onclick = () => askAgent("Create a MOP of everything done in this conversation (use commands_run): prerequisites, pre-checks, steps with literal commands, expected results, impact, verification and rollback. Formats txt, pdf, html.");
$("#agent-mode").onchange = guard(async e => { await post("/api/settings", { ai: { mode: e.target.value } }); });
$$("#agent-quick button[data-q]").forEach(b => b.onclick = () => askAgent(b.dataset.q));
$("#agent-explain").onclick = () => explainSelection();
$("#agent-export").onclick = e => menu(e, [["Copy whole chat to the clipboard", guard(async () => { const r = await post("/api/agent/doc", { what: "chat" }); await clipWrite(r.text); toast("Chat copied", "ok", "", 1500); })], ["Export… (this chat, chosen or all chats)", () => exportChats()], ["Add this chat to a log file…", () => exportChats("this", "", "append")], "-", ["Save whole chat to Downloads (Markdown)", () => saveDoc({ what: "chat", format: "md" })], ["Save whole chat to Downloads (text)", () => saveDoc({ what: "chat", format: "txt" })], ["Save whole chat to Downloads (JSON)", () => saveDoc({ what: "chat", format: "json" })], "-", ["Save all commands + summaries to Downloads", () => saveDoc({ what: "commands", format: "md" })]]);
$("#agent-history").onclick = guard(async () => {
  let d = await api("/api/agent/conversations");
  const rows = f => d.items.filter(c => (c.title || "").toLowerCase().includes(f)).map(c => `<tr data-cid="${esc(c.id)}"><td><button class="icon" data-star title="${c.starred ? "Remove star" : "Star: keep on top"}" aria-label="Star">${c.starred ? "★" : "☆"}</button> ${c.id === d.current ? "▶ " : ""}${esc(c.title || "(empty)")}</td><td class="muted small">${new Date(c.updated * 1000).toLocaleString()}</td><td><button class="btn" data-load>Open</button> <button class="btn" data-ren>Rename</button> <button class="btn" data-del aria-label="Delete">🗑</button></td></tr>`).join("") || "<tr><td class='muted'>No conversations found</td></tr>";
  const m = modal("🕘 Conversations", `<input id="cv-find" placeholder="Search conversations" aria-label="Search conversations" style="width:100%;margin-bottom:8px"><table class="grid" id="cv-list">${rows("")}</table>`, [["⇩ Export chats…", "", () => { setTimeout(() => exportChats("pick"), 0); return true; }]], { wide: true });
  const find = $("#cv-find", m.el), draw = () => { $("#cv-list", m.el).innerHTML = rows(find.value.trim().toLowerCase()); };
  find.oninput = draw; find.focus();
  const op = async b => { await post("/api/agent/conversations", b); d = await api("/api/agent/conversations"); draw(); };
  $("#cv-list", m.el).addEventListener("click", guard(async e => {
    const id = e.target.closest("[data-cid]")?.dataset.cid, c = d.items.find(x => x.id === id), b = e.target.closest("button"); if (!c || !b) return;
    if ("load" in b.dataset) { const r = await post("/api/agent/conversations", { action: "load", id }); m.close(); restoreChat(r); }
    if ("star" in b.dataset) await op({ action: "star", id, starred: !c.starred });
    if ("del" in b.dataset && await holdAsk(`Delete "${c.title}"?`)) await op({ action: "delete", id });
    if ("ren" in b.dataset) {
      const inp = document.createElement("input"); inp.value = c.title; inp.maxLength = 120; inp.style.width = "100%"; b.closest("tr").cells[0].replaceChildren(inp); inp.focus(); inp.select();
      inp.onkeydown = guard(async k => { if (k.key === "Escape") { k.stopPropagation(); draw(); } if (k.key === "Enter" && inp.value.trim()) { k.preventDefault(); await op({ action: "rename", id, name: inp.value.trim() }); } });
    }
  }));
});
$("#agent-model").onclick = guard(async () => {
  const cur = S.settings.ai.model;
  const m = modal("AI model", `<p class="muted small">Provider: ${esc(providerLabel(S.settings.ai.provider))}. Other providers, custom APIs and local AI: Settings → AI agent.</p><input id="mp-find" placeholder="Search models" aria-label="Search models" style="width:100%"><div id="mp-list" class="mplist">Loading…</div>`, [], {});
  const r = await api("/api/ai/models", { body: { provider: S.settings.ai.provider }, throws: false }), box = $("#mp-list", m.el);
  if (r.error) { box.textContent = r.error; return; }
  const ids = ["auto", ...(r.models || []).map(x => x.id)];
  const draw = () => { const f = $("#mp-find", m.el).value.toLowerCase(); box.innerHTML = ids.filter(x => x.toLowerCase().includes(f)).slice(0, 300).map(x => `<button type="button" class="${x === cur ? "on" : ""}" data-m="${esc(x)}">${esc(x)}${x === cur ? " ✓" : ""}</button>`).join("") || "<p class='muted'>No model found</p>"; };
  $("#mp-find", m.el).oninput = draw; draw(); $("#mp-find", m.el).focus();
  box.onclick = guard(async e => { const id = e.target.dataset.m; if (!id) return; await post("/api/settings", { ai: { model: id } }); m.close(); toast(`Model: ${id}${S.agentBusy ? " (from the next task)" : ""}`, "ok"); });
});
// Export: this chat, one question, chosen chats or all chats, with the sections the user ticks.
const EXPORT_PARTS = [["messages", "Questions and answers", "What you asked and what Brain answered"], ["commands", "Commands", "Exactly as proposed, with terminal, risk, time and outcome"],
  ["summaries", "Summaries", "What each command does, why it was needed, and its impact"], ["steps", "Step by step", "DVSynq's own reading of each command, without AI"], ["results", "Results", "What the terminal returned"]];
const exportChats = guard(async (scope = "this", uid = "", where = "downloads") => {
  const d = await api("/api/agent/conversations"), last = (() => { try { return JSON.parse(localStorage.getItem("dt_export")) || {}; } catch (e) { return {}; } })();
  const parts = last.parts || EXPORT_PARTS.map(p => p[0]), here = d.items.some(c => c.id === d.current);
  if (scope === "this" && !here) scope = "all";
  const m = modal("⇩ Export chats", `<div class="xp"><fieldset><legend>Which chats</legend>
      ${uid ? `<label><input type="radio" name="xs" value="turn"> Only this question, with its answer and commands</label>` : ""}
      <label><input type="radio" name="xs" value="this" ${here ? "" : "disabled"}> This chat</label>
      <label><input type="radio" name="xs" value="pick"> Chosen chats</label>
      <div id="xp-list" class="hidden">${d.items.map(c => `<label><input type="checkbox" value="${esc(c.id)}" ${c.id === d.current ? "checked" : ""}> <span>${c.starred ? "★ " : ""}${esc(c.title || "(empty)")}</span> <span class="muted small">${new Date(c.updated * 1000).toLocaleDateString()}</span></label>`).join("") || `<span class="muted">No saved chats</span>`}</div>
      <label><input type="radio" name="xs" value="all" ${d.items.length ? "" : "disabled"}> All chats (${d.items.length})</label></fieldset>
    <fieldset><legend>Sections</legend>${EXPORT_PARTS.map(([k, l, h]) => `<label title="${esc(h)}"><input type="checkbox" class="xp-p" value="${k}" ${parts.includes(k) ? "checked" : ""}> <span><b>${l}</b><br><span class="muted small">${h}</span></span></label>`).join("")}
      <div class="row wrap"><button class="btn small" type="button" data-pre="all">Everything</button><button class="btn small" type="button" data-pre="cmd">Commands + summaries</button><button class="btn small" type="button" data-pre="chat">Only the conversation</button></div></fieldset>
    <fieldset><legend>File</legend><label>Format <select id="xp-f"><option value="html">HTML: read, print, open in Word</option><option value="md">Markdown</option><option value="log">Log file (.log)</option><option value="txt">Text (.txt)</option><option value="json">JSON</option></select></label>
      <label id="xp-z"><input type="checkbox" id="xp-b"> One file per chat, in a ZIP</label></fieldset>
    ${whereHtml()}
    <p class="muted small">Exports can contain host names, user names and terminal output. Read them before you share them.</p></div>`,
    [["Copy to clipboard", "", () => run(false)], ["Save", "primary", () => run(true)]], { wide: true });
  const $m = s => $(s, m.el), sc = () => $m("[name=xs]:checked").value, picked = () => $$("#xp-list input:checked", m.el).map(x => x.value);
  const show = () => { $m("#xp-list").classList.toggle("hidden", sc() !== "pick"); $m("#xp-z").classList.toggle("hidden", !["pick", "all"].includes(sc())); };
  $m(`[name=xs][value=${scope}]`).checked = true; $m("#xp-f").value = last.format || "html"; show();
  const place = whereInit(m.el, where, () => $m("#xp-b").checked && ["pick", "all"].includes(sc()) ? "dvsynq_chats.zip" : `dvsynq_chat.${$m("#xp-f").value}`);
  $$("[name=xs]", m.el).forEach(x => x.onchange = show);
  $$("[data-pre]", m.el).forEach(b => b.onclick = () => { const on = { all: EXPORT_PARTS.map(p => p[0]), cmd: ["commands", "summaries", "steps"], chat: ["messages"] }[b.dataset.pre]; $$(".xp-p", m.el).forEach(x => x.checked = on.includes(x.value)); });
  async function run(save) {
    const p = $$(".xp-p:checked", m.el).map(x => x.value), format = $m("#xp-f").value, s = sc();
    if (!p.length) { toast("Choose at least one section", "warn"); return false; }
    if (s === "pick" && !picked().length) { toast("Choose at least one chat", "warn"); return false; }
    try { localStorage.setItem("dt_export", JSON.stringify({ parts: p, format })); } catch (e) { }
    const to = save ? place() : null; if (save && !to) return false;
    const typed = to?.mode === "file" && (to.path.match(/\.(html|md|txt|log|json)$/i)?.[1] || "").toLowerCase();      // the chosen file name decides
    const r = await saveAsk("/api/agent/export", { to, ids: s === "all" ? "all" : s === "pick" ? picked() : ["current"], uid: s === "turn" ? uid : "", parts: p, format: typed || (save || format !== "html" ? format : "md"), bundle: save && $m("#xp-b").checked && ["pick", "all"].includes(s) && to.mode !== "append", save });
    if (!r) return false;
    if (save) savedToast(r, to); else { await clipWrite(r.text); toast("Copied", "ok", "", 1500); }
    return save;
  }
});
function restoreChat(r) {
  log().innerHTML = ""; S.msgs.clear(); S.cards.clear(); S.run = null; S.lastUser = null; S.livePending = new Set(r.pending || []);
  S.replaying = true;
  try { for (const e of r.display || []) agentEvent(e); } finally { S.replaying = false; }
  S.queue = r.queue || []; S.queuePaused = !!r.paused; renderQueue();
  if (S.run && !r.busy) finishRun(null);
  setBusy(!!r.busy); log().scrollTop = 1e9;
}
function explainSelection() {
  const t = S.active && S.tabs.get(S.active);
  const sel = t ? t.term.getSelection() : "";
  if (!sel) return toast("Select text in a terminal first", "warn");
  askAgent(`Explain this output from tab "${t.info.title}". What does it mean, is anything wrong, and what should I do next?\n\n\`\`\`\n${sel.slice(0, 6000)}\n\`\`\``);
}

// ---- timeline rendering
function newRun() {
  const d = document.createElement("details"); d.className = "run"; d.open = true;
  d.innerHTML = `<summary><span class="spinner"></span> <span class="rs">Working…</span></summary><div class="steps"></div>`;
  log().append(d);
  S.run = { el: d, steps: $(".steps", d), t0: S.replaying ? 0 : Date.now(), answer: null };
  return S.run;
}
function addStep(html, cls = "") { const r = S.run || newRun(); const d = document.createElement("div"); d.className = "step " + cls; d.innerHTML = html; r.steps.append(d); scrollLog(); return d; }
function answerBubble() {
  const r = S.run || newRun();
  if (!r.answer) { r.answer = document.createElement("div"); r.answer.className = "msg ai answer"; r.answer.innerHTML = `<div class="body"></div>`; log().append(r.answer); }
  return r.answer;
}
function finishRun(secs, label = "") {
  const r = S.run; if (!r) return;
  const n = $$(".step.tool", r.el).length;
  secs = secs ?? (r.t0 ? ((Date.now() - r.t0) / 1000).toFixed(1) : null);
  if (!r.steps.children.length) r.el.remove();
  else { $("summary", r.el).innerHTML = `<span class="ok-t">✓</span> <span class="rs">${label || "Worked"}${secs != null ? ` for ${secs}s` : ""}${n ? ` · ${n} action${n > 1 ? "s" : ""}` : ""}</span>`; r.el.open = false; }
  if (r.answer && !$(".body", r.answer).textContent.trim()) r.answer.remove();
  S.run = null;
}
const HOW = { explain: ["muted", "? Explanation asked, not run"], home: ["muted", "↩ Kept on the current tab"], approved: ["ok-t", "✔ Approved"], rejected: ["fail-t", "✖ Rejected"], steer: ["muted", "↪ Not run, you sent a new message"], timeout: ["muted", "⏱ No answer, not run"], stop: ["muted", "■ Stopped, not run"] };
function settleCard(id, how, extra = "") {
  const c = S.cards.get(id); if (!c) return;
  const [cls, txt] = HOW[how] || HOW.rejected; c.live = false;
  c.el.className = "step"; c.el.innerHTML = `<span class="${cls}">${txt}</span> ${esc(c.title)}${extra ? `<div class="small muted">${esc(extra)}</div>` : ""}${c.tab ? "" : ` <button class="btn cb" type="button" data-doc="copy">⧉ Copy</button> <button class="btn cb" type="button" data-doc="save">⇩ Save</button>`}`;
  c.el.onclick = e => { if (e.target.dataset.doc) approvalDoc(id, e.target.dataset.doc); };
  composerState(); renderTabbar();
}
// Copy or save an approval card, all commands or the whole chat. The engine writes the file straight to the PC's Downloads folder.
const saveDoc = guard(async body => {
  const r = await api("/api/agent/doc", { body: { ...body, save: true }, throws: false });
  if (r.error) return toast(r.error, "error");
  toast("Saved: " + r.path, "ok", "launch:pc-downloads");
});
const approvalDoc = guard(async (id, how, command = "") => {
  if (how === "cmd") { await clipWrite(command); return toast("Command copied", "ok", "", 1500); }
  if (how === "save") return saveDoc({ what: "approval", id, command });
  const r = await api("/api/agent/doc", { body: { what: "approval", id, command }, throws: false });
  if (r.error) return toast(r.error, "error");
  await clipWrite(r.text); toast("Command and summary copied", "ok", "", 1500);
});
// Which tabs a card is about: spelled out on the card, and marked in the tab bar for as long as the card waits.
function whereList(m, read) {
  const n = m.where.length, tabs = m.where.filter(w => w.id).length;
  return `<div class="where"><b>${read ? "Will use" : m.terminal ? "Will run in" : "Will use"}${tabs > 1 ? ` these ${n} tabs` : ""}</b><ul>${m.where.map(w => {
    const i = S.order.indexOf(w.id) + 1;
    return `<li${w.id ? ` data-goto="${esc(w.id)}" title="Click to look at this tab"` : ""}>${i ? `<span class="tn">${i}</span>` : ""}<b>${esc(w.title)}</b>${w.host ? ` <span class="muted">${esc(w.host)}</span>` : ""}${
      w.id ? w.current ? ' <span class="wtag cur">Current tab</span>' : ' <span class="wtag oth">Other tab</span>' : ""}${w.prod ? ' <span class="wtag prod">PRODUCTION</span>' : ""}</li>`; }).join("")}</ul></div>`;
}
const waitingTabs = () => new Set([...S.cards.values()].filter(c => c.live).flatMap(c => c.where || []));
function approvalCard(m) {
  const args = { ...m.args }; delete args.reason; delete args._impact;
  const d = document.createElement("div"), title = m.title || m.tool, live = !S.replaying || S.livePending?.has(m.id);
  const other = m.other || [], names = other.map(esc).join(", "), tabAsk = m.kind === "tab", ses = m.kind === "sessions" ? m.sessions : null;
  const lg = $("#agent-log"), follow = lg.scrollHeight - lg.scrollTop - lg.clientHeight < 260;      // measured before the card makes the log longer
  S.cards.set(m.id, { el: d, title, risk: m.risk, live, other: other.length > 0, tab: tabAsk, where: (m.where || []).map(w => w.id) });
  (S.run || newRun()).steps.append(d);
  if (!live) { d.className = "step"; d.innerHTML = `<span class="muted">Approval asked: ${esc(title)}</span>`; return; }
  S.run.el.open = true; d.className = "approval risk-" + (ses ? "check" : riskOf(m.risk)) + " " + m.risk; d.dataset.aid = m.id;
  if (other.length) d.classList.add("othertab");
  d.innerHTML = `<div><b>${m.risk === "dangerous" ? "⛔ Dangerous action" : tabAsk ? "↗ Use another tab?" : ses ? `🖥 Open ${ses.length > 1 ? ses.length + " sessions" : "a new tab"}?` : "⚠ Approval needed"}</b>${ses ? "" : ": " + esc(title)} ${tabAsk || ses ? "" : riskTag(m.risk)}${m.prod ? ` <span class="badge prod">PRODUCTION</span>` : ""}</div>
    ${other.length ? `<div class="otherwarn">↗ <b>Not your current tab.</b> This task belongs to <b>${esc(m.home || "no tab")}</b>; this step wants to use <b>${names}</b>.</div>` : ""}
    ${(m.impact || []).length ? `<ul class="warnlist">${m.impact.map(i => `<li>${esc(i)}</li>`).join("")}</ul>` : ""}
    ${m.editable ? `<textarea class="cmd" aria-label="Command" rows="${Math.min(8, (args.command || "").split("\n").length + 1)}" spellcheck="false">${esc(args.command || "")}</textarea>` : tabAsk ? "" : ses ? `<div class="seslist">${ses.map(r => `<label><input type="checkbox" value="${esc(r.id)}" checked ${ses.length > 1 ? "" : "disabled"}> <span><b>${esc(r.name)}</b>${r.prod ? ` <span class="badge prod">PRODUCTION</span>` : ""} <span class="muted">${esc(r.address)}${r.folder ? " · " + esc(r.folder) : ""}</span>${r.open ? `<br><span class="small">Already open in ${r.open} tab${r.open > 1 ? "s" : ""}. This opens another one.</span>` : ""}${r.first ? `<br><span class="small muted">through ${esc(r.first)}</span>` : ""}${r.runs.length ? `<br><span class="small">Runs on opening: <code>${esc(r.runs.join("; "))}</code></span>` : ""}${r.logon ? `<br><span class="small">Then answers ${r.logon} login prompt${r.logon > 1 ? "s" : ""} automatically</span>` : ""}</span></label>`).join("")}</div>` : `<div class="args out">${esc(JSON.stringify(args, null, 1))}</div>`}
    ${m.where?.length && !ses ? whereList(m, tabAsk) : m.targets?.length && !ses ? `<div class="review-target">${tabAsk ? "Tab" : "Run in"} · ${m.targets.map(esc).join(" · ")}</div>` : args.tab ? `<div class="small muted">target: ${esc(args.tab)}</div>` : ""}
    ${tabAsk || ses ? "" : `<div class="apx"><button class="btn cb" type="button" data-doc="copy" title="Command, summary, reason, steps, target and risk, to check somewhere else">⧉ Copy command + summary</button>${args.command ? `<button class="btn cb" type="button" data-doc="cmd">⧉ Command only</button>` : ""}<button class="btn cb" type="button" data-doc="save" title="Saves a Markdown file in the Downloads folder of this PC">⇩ Save to Downloads</button>${(args.command || args.text) && (!m.summary || !m.reason) ? `<button class="btn cb" type="button" data-ok="0" data-scope="explain" title="Not run. The AI proposes it again with an explanation.">Ask AI to explain first</button>` : ""}</div>`}
    ${tabAsk || ses ? (m.reason ? `<div class="aps"><b>Why</b><div>${esc(m.reason)}</div></div>` : "") : `<div class="aps"><b>What it does</b> <span class="muted">· from the AI</span><div>${esc(m.summary || (args.command || args.text ? "The AI gave no description." : title))}</div></div>
    <div class="aps"><b>Why it is needed</b> <span class="muted">· from the AI</span><div>${esc(m.reason || "The AI gave no reason.")}</div></div>
    ${m.steps?.length ? `<details class="aps steps" ${!m.summary || m.steps.length < 4 ? "open" : ""}><summary><b>Step by step</b> <span class="muted">· read by DVSynq from the command, without AI</span></summary><ol>${m.steps.map(x => `<li><code class="rk" data-risk>${esc(x.cmd)}</code><div>${esc(x.text)}</div></li>`).join("")}</ol><div class="muted">${esc(m.why_risk || "")}</div></details>` : ""}`}
    <textarea class="fb hidden" rows="2" placeholder="What should it do instead? Enter sends" aria-label="What should it do instead"></textarea>
    <div class="row">${tabAsk ? "" : `<button class="btn" data-fb title="Reject and tell the AI what to do instead">Reject with a note…</button><button class="btn" data-ok="0" title="Alt+N">Reject</button>`}${other.length && (tabAsk || m.home) ? `<button class="btn" data-ok="0" data-scope="home" title="Keep this task on the current tab. Brain does not ask for ${names} again in this task.">${tabAsk ? (m.home ? "Stay on " + esc(m.home) : "No") : m.tool === "run_command" ? "Use " + esc(m.home) + " instead" : "Stay on " + esc(m.home)}</button>` : ""}${m.can_grant ? `<button class="btn" data-ok="1" data-scope="task" title="Also approve further read-only commands on this terminal until this task ends. Changes, dangerous commands and secrets still ask.">Approve read-only for this task</button>` : ""}<button class="btn ${m.risk === "dangerous" ? "danger" : "primary"}" data-ok="1" title="${m.risk === "dangerous" ? "" : "Alt+Y"}">${m.risk === "dangerous" ? "I understand – run it" + (other.length ? " on " + names : "") : tabAsk ? `Allow ${names} for this task` : ses ? (ses.length > 1 ? `Open ${ses.length} sessions` : "Open") : other.length ? `Run on ${names}` : "Approve"}</button></div>`;
  const ta = $(".cmd", d), fb = $(".fb", d);
  const answer = (ok, scope = "", feedback = "") => {
    if (ok && ta && !ta.value.trim()) return ta.focus();
    if (!wsSendOk()) return toast("Not connected to the DVSynq engine. Try again in a moment.", "error");
    const edited = ok && ta && ta.value !== args.command;
    wsSend({ t: "approve", id: m.id, ok, scope: edited ? "" : scope, feedback, edited: edited ? { command: ta.value } : ok && ses?.length > 1 ? { sessions: $$(".seslist input:checked", d).map(x => x.value) } : null });
    settleCard(m.id, ok ? "approved" : scope || "rejected", feedback || (edited ? "Edited. The new command is checked again." : ""));
  };
  if (m.risk === "dangerous") $$('[data-ok="1"]', d).forEach(b => holdButton(b, "approve this command"));
  if (ses?.length > 1) $(".seslist", d).onchange = () => { const n = $$(".seslist input:checked", d).length, b = $(".row [data-ok='1']", d); b.disabled = !n; b.textContent = n ? `Open ${n} session${n > 1 ? "s" : ""}` : "Open"; };
  if (ta) ta.addEventListener("input", () => { const ed = ta.value !== args.command; $$(".aps", d).forEach(x => x.classList.toggle("stale", ed)); d.classList.toggle("edited", ed); });
  d.onclick = e => {
    const go = e.target.closest("[data-goto]"); if (go && S.tabs.get(go.dataset.goto)) return activate(go.dataset.goto);
    if (e.target.dataset.doc) return approvalDoc(m.id, e.target.dataset.doc, ta ? ta.value : "");
    if (e.target.dataset.fb !== undefined) { if (fb.classList.contains("hidden") || !fb.value.trim()) { fb.classList.remove("hidden"); d.scrollIntoView({ block: "nearest" }); fb.focus(); } else answer(false, "", fb.value.trim()); }
    else if (e.target.dataset.ok !== undefined) answer(e.target.dataset.ok === "1", e.target.dataset.scope || "", e.target.dataset.ok === "0" ? fb.value.trim() : "");
  };
  fb.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && fb.value.trim()) { e.preventDefault(); answer(false, "", fb.value.trim()); } };
  composerState(); renderTabbar();
  if (follow) d.offsetHeight > lg.clientHeight ? d.scrollIntoView({ block: "start" }) : lg.scrollTop = 1e9;   // long card: read from the command down; the answer buttons stay in view
  if (!S.replaying) { if (!panelVisible("agent")) { showPanel("agent"); toast(`AI needs approval: ${title}`, m.risk === "dangerous" ? "error" : "warn"); } }   // no pop-up over the open chat: it would cover the message box
}
function agentEvent(m) {
  switch (m.ev) {
    case "user": {
      if (S.nl2cmdPending && !S.replaying) break;
      if (S.run) finishRun(null, m.steer ? "Your new message came in after working" : "");
      const atts = (m.attachments || []).map(a => a.kind === "image"
        ? `<a href="/api/attachments/${a.id}?inline=1" target="_blank"><img class="uimg" src="/api/attachments/${a.id}?inline=1" title="${esc(a.name)}"></a>`
        : `<a class="chip" href="/api/attachments/${a.id}?inline=1" target="_blank">${kindIcon(a.kind)} ${esc(a.name)} <span class="muted">${fmtSize(a.size || 0)}</span></a>`).join("");
      const u = addMsg("user", `<div>${esc(m.text)}</div>${atts ? `<div class="uatts">${atts}</div>` : ""}<div class="macts">${m.vn > 1 ? `<button class="icon" data-v="-1" title="Previous version" aria-label="Previous version" ${m.vi ? "" : "disabled"}>‹</button><span class="small">${m.vi + 1}/${m.vn}</span><button class="icon" data-v="1" title="Next version" aria-label="Next version" ${m.vi < m.vn - 1 ? "" : "disabled"}>›</button>` : ""}${m.uid ? `<button class="icon" data-edit title="Edit and continue from here">✎</button><button class="icon" data-exp title="Export this question with its answer and commands">⇩</button>` : ""}<button class="icon" data-copyu title="Copy">⧉</button></div>`);
      if (m.uid) { u.dataset.uid = m.uid; u.dataset.text = m.text; $("[data-edit]", u).onclick = () => startEdit(m.uid, m.text); $("[data-exp]", u).onclick = () => exportChats("turn", m.uid); }
      $$("[data-v]", u).forEach(v => v.onclick = () => S.agentBusy ? toast("Stop the running task first.", "warn") : wsSend({ t: "agent_version", uid: m.uid, index: m.vi + +v.dataset.v }));
      $("[data-copyu]", u).onclick = () => clipWrite(m.text);
      S.lastUser = u; S.taskHome = m.home || ""; newRun(); composerState();
      if (!S.replaying) setBusy(true);
      break;
    }
    case "restore": if (m.display.some(e => e.ev !== "reset") || S.lastUser || m.queue.length) restoreChat(m); break;
    case "queue": S.queue = m.items; S.queuePaused = m.paused; renderQueue(); break;
    case "approval_done": settleCard(m.id, m.home_only ? "home" : m.explain ? "explain" : m.how, m.feedback || (m.granted ? "Read-only commands on this terminal run without asking until this task ends." : m.edited ? "Edited. The new command is checked again." : "")); break;
    case "thinking": {
      const st = addStep(`<div class="sh"><span class="spinner"></span> <span class="t">Thinking…</span></div><pre class="tr hidden"></pre>`, "think");
      S.msgs.set(m.id, { step: st, text: "", reasoning: "" }); break;
    }
    case "delta": {
      const x = S.msgs.get(m.id); if (!x) break;
      if (m.kind === "reasoning") { x.reasoning += m.text; const tr = $(".tr", x.step); tr.classList.remove("hidden"); tr.textContent = x.reasoning; tr.scrollTop = 1e9; $(".t", x.step).textContent = "Thinking…"; }
      else { x.text += m.text; const a = answerBubble(); $(".body", a).innerHTML = md(x.text); }
      scrollLog(); break;
    }
    case "message": {
      let x = S.msgs.get(m.id);
      if (!x) { const st = (S.replaying && !m.reasoning) || m.id === "stop" || m.id === "limit" ? null : addStep(`<div class="sh"><span class="t"></span></div><pre class="tr hidden"></pre>`, "think"); x = { step: st }; }
      if (x.step) {
        $(".spinner", x.step)?.remove();
        const tr = $(".tr", x.step);
        if (m.reasoning) { tr.classList.remove("hidden"); tr.textContent = m.reasoning; $(".t", x.step).textContent = `Thought for ${m.seconds || 0}s`; x.step.classList.add("collapsible"); }
        else if (!m.final && !(m.text || "").trim()) x.step.remove();
        else if (!m.reasoning) x.step.remove();
      }
      if (S.run?.answer && !m.final) { S.run.answer.remove(); S.run.answer = null; }
      if (!m.final && (m.text || "").trim()) addStep(`<div class="note">${md(m.text)}</div>`, "noteStep");
      if (m.final && (m.text || "").trim()) {
        const a = answerBubble();
        $(".body", a).innerHTML = md(m.text) + `<div class="meta muted small">${m.model ? esc(m.model) + " · " : ""}${m.seconds ?? ""}${m.seconds != null ? "s" : ""}${m.usage?.total_tokens ? " · " + m.usage.total_tokens + " tokens" : ""}</div>
          <div class="macts"><button class="icon" data-c title="Copy">⧉</button><button class="icon" data-r title="Regenerate">↻</button></div>`;
        $("[data-c]", a).onclick = () => { clipWrite(m.text); toast("Copied", "ok", "", 1200); };
        $("[data-r]", a).onclick = () => { if (!S.agentBusy) { setBusy(true); wsSend({ t: "agent_regenerate", uid: a.dataset.uid, ui: uiCtx() }); } };
        a.dataset.uid = S.lastUser?.dataset.uid || "";
        S.run.answer = null;
        if (S.nl2cmdPending) {
          S.nl2cmdPending = false;
          const c = (m.text.match(/```(?:\w*)\n([\s\S]*?)```/) || [, m.text])[1].trim();
          S.draftDestination = S.aiDraftDestination;
          $("#cmd-input").value = c; $("#cmd-input").placeholder = "Command bar"; $("#cmd-input").focus();
        }
      }
      S.msgs.delete(m.id); scrollLog(); break;
    }
    case "note": addStep(`<div class="note">ℹ ${esc(m.text)}</div>`, "noteStep"); break;
    case "tool_call": {
      const args = { ...m.args }; delete args.reason;
      const st = addStep(`<div class="sh"><span class="st"><span class="spinner"></span></span> <span class="t">${esc(m.title || m.tool)}</span> ${riskTag(m.risk)}${m.granted ? ` <span class="badge" title="You approved read-only commands for this task">pre-approved</span>` : ""}<span class="grow"></span><span class="secs muted small"></span></div>
        <details class="sd"><summary class="muted small">${esc(m.tool)} · input</summary><pre class="args">${esc(JSON.stringify(args, null, 1).slice(0, 4000))}</pre></details>`, "tool");
      st.id = "tc-" + m.id; break;
    }
    case "tool_result": {
      const d = $("#tc-" + CSS.escape(m.id)); if (!d) break;
      d.classList.add(m.ok ? "ok" : "fail");
      $(".st", d).innerHTML = m.ok ? '<span class="ok-t">✓</span>' : '<span class="fail-t">✗</span>';
      $(".secs", d).textContent = m.seconds != null ? m.seconds + "s" : "";
      $(".sd", d).insertAdjacentHTML("beforeend", `<div class="muted small">result</div><pre class="res">${esc(m.summary)}</pre>`);
      if (!m.ok) $(".sd", d).open = true;
      break;
    }
    case "approval": approvalCard(m); if (!panelVisible("agent")) showPanel("agent"); break;      // a question must not wait unseen
    case "error": addMsg("err", "⚠ " + esc(m.message)); if (S.nl2cmdPending) { S.nl2cmdPending = false; $("#cmd-input").placeholder = "Command bar"; } break;
    case "done": {
      if (!S.replaying) setBusy(false);
      finishRun(m.seconds ?? null); break;
    }
    case "reset": log().innerHTML = ""; S.msgs.clear(); S.cards.clear(); S.run = null; S.lastUser = null; if (!S.replaying) { endEdit(); setBusy(false); } addMsg("ai", "New conversation. Attach logs, screenshots, PDFs or configs with 📎 / drag & drop / Ctrl+V."); break;
  }
}

// ------------------------------------------------------------------ UI actions from server/agent
function uiAction(m) {
  if (m.action === "focus_tab" && m.tab) activate(m.tab, true);
  if (m.action === "select_tabs") { const ids = new Set(m.value || []); for (const [id, t] of S.tabs) t.sel = ids.has(id); if (m.mode === "off") setMultiTab(false); else if (m.mode) { setMultiTab(true); setMultiMode(m.mode); } renderTabbar(); renderMultibar(); sendUI(); }
  if (m.action === "multirun" && m.data) showMultirun(m.data);
  if (m.action === "set_view") setView(m.value || "tabs");
  if (m.action === "open_sftp" && m.tab) { S.sftp.tab = m.tab; S.sftp.path = "."; showPanel("sftp"); }
  if (m.action === "sftp_ready" && m.tab && dockEmpty(findPanel("sftp").dock || L.last.sftp || "right") && !panelVisible("sftp")) { S.sftp.tab = m.tab; S.sftp.path = "."; showPanel("sftp"); }
  if (m.action === "reset_layout") resetLayout();
  if (m.action === "show_panel" && PANELS[m.value]) showPanel(m.value);
  if (m.action === "hide_panel" && PANELS[m.value]) hidePanel(m.value);
  if (m.action === "focus_mode") toggleFocus();
  if (m.action === "dock_panel") { const [p, w] = String(m.value || "").split(":"); if (PANELS[p] && ["left", "right", "bottom", "float"].includes(w)) movePanel(p, w); }
  if (m.action === "toggle_multiexec") setMultiExec(!S.multiexec);
  if (m.action === "find_all" && m.value) { $("#hb-q").value = m.value; findAll(m.value, { regex: true, scope: "all" }); }
}
const launch = guard(async (target, session) => { const r = await post("/api/launch", { target, session }); toast("Launched " + r.launched, "ok"); });

// ------------------------------------------------------------------ tools
$("#side-tools").addEventListener("click", e => { const t = e.target.closest("[data-tool]"); if (t) tool(t.dataset.tool); });
function tool(name) {
  ({
    import: importDlg, export: exportDlg,
    identities: identitiesDlg, network: networkDlg, jwt: jwtDlg, scripts: scriptsDlg, logs: logsDlg, layouts: layoutsDlg, mop: newMop, mopcheck: () => mopCheck(), cheatsheet: newCheatsheet,
    datadir: () => launch("explorer", "data"), help: () => helpCenter(), about: aboutDlg, insight: () => diagnoseDlg(),
  })[name]();
}
async function openKb(doc) { const d = await api(`/api/kb/doc?doc=${encodeURIComponent(doc)}`); modal("User guide", `<div class="msg ai">${md(d.content)}</div>`, [], { wide: true }); }
function importDlg() {
  const tn = t => t.type === "D" ? `-D ${t.listen_host || "127.0.0.1"}:${t.listen_port}` : `-${t.type} ${t.listen_host ? t.listen_host + ":" : ""}${t.listen_port} → ${t.dest_host}:${t.dest_port}`;
  modal("⤓ Import sessions / configuration", `<p>Pick one or more files - they are imported in order and linked together:</p>
    <ul class="small" style="margin:0 0 8px 18px;padding:0">
      <li><b>SuperPuTTY</b> <code>Sessions.XML</code> (%USERPROFILE%\\Documents\\SuperPuTTY) - folders, ExtraArgs <code>-L/-R/-D/-l/-i/-A/-X/-C/-N/-sercfg</code>, and the PuTTY session each one loads</li>
      <li><b>PuTTY / KiTTY</b> <code>.reg</code> export - tunnels (PortForwardings), keys, keepalive, X11/agent forwarding, SSH proxy → jump host.
        <br><span class="muted">Export: <code>reg export HKCU\\Software\\SimonTatham\\PuTTY\\Sessions putty.reg</code></span></li>
      <li><b>MobaXterm</b> <code>.mxtsessions</code> / <code>MobaXterm.ini</code>, <b>SecureCRT</b> <code>.ini</code> or zipped Sessions folder, <b>OpenSSH</b> config (LocalForward/RemoteForward/DynamicForward), DVSynq JSON</li></ul>
    <p class="row"><input type="file" id="imp-file" multiple accept=".xml,.reg,.ini,.mxtsessions,.zip,.json,.conf,config,*">
      ${S.state.is_windows ? `<button class="btn" data-src="putty_registry">PuTTY (this PC's registry)</button><button class="btn" data-src="securecrt_dir">SecureCRT (default folder)</button>` : ""}<button class="btn" data-src="ssh_config">~/.ssh/config</button></p>
    <div id="imp-res" class="out" style="margin-top:8px">Waiting…</div><div id="imp-table" class="tblwrap"></div>
    <h4 style="margin:14px 0 4px">DVSynq configuration (from ⤒ Export configuration)</h4>
    <p class="row"><input type="file" id="cfg-imp-file" accept=".json">
      <select id="cfg-mode"><option value="merge">Merge (keep mine, add/update theirs)</option><option value="replace">Replace everything</option></select>
      <input id="cfg-imp-pass" type="password" placeholder="passphrase (only if it has passwords)" autocomplete="off" style="width:240px"></p>
    <div id="cfg-imp-res" class="out" hidden></div>`, [], {
    wide: true,
    onopen: ov => {
      const all = [];
      const show = (label, r) => {
        $("#imp-res", ov).insertAdjacentHTML("beforeend", `<div><b>${esc(label)}</b>: found ${r.found}, added ${r.added}, skipped ${r.skipped_duplicates} duplicate(s)${r.linked_putty ? `, linked ${r.linked_putty} SuperPuTTY session(s) to their PuTTY session` : ""}, ${r.tunnels || 0} tunnel(s)</div>`);
        for (const x of r.sessions || []) { const i = all.findIndex(y => y.folder === x.folder && y.name === x.name); i >= 0 ? all[i] = x : all.push(x); }
        $("#imp-table", ov).innerHTML = all.length ? `<table class="grid imp"><thead><tr><th>Folder</th><th>Name</th><th>Host</th><th>User</th><th>PuTTY session</th><th>Tunnels</th></tr></thead><tbody>${all.map(x =>
          `<tr><td>${esc(x.folder)}</td><td>${esc(x.name)}</td><td>${x.protocol === "serial" ? `serial ${esc(x.serial_port || "")} @ ${x.baud || ""}` : `${esc(x.protocol)}://${esc(x.host)}:${x.port}`}</td><td>${esc(x.username)}</td><td>${esc(x.putty_session || "")}</td><td>${(x.tunnels || []).map(t => `<code>${esc(tn(t))}</code>`).join("<br>") || "<span class=muted>-</span>"}</td></tr>`).join("")}</tbody></table>` : "";
      };
      $("#imp-file", ov).onchange = guard(async e => {
        $("#imp-res", ov).textContent = "";
        for (const f of e.target.files) { const fd = new FormData(); fd.append("file", f); show(f.name, await api("/api/import", { body: fd })); }
      });
      $$("[data-src]", ov).forEach(b => b.onclick = guard(async () => { $("#imp-res", ov).textContent = ""; show(b.textContent, await post("/api/import", { source: b.dataset.src })); }));
      $("#cfg-imp-file", ov).onchange = guard(async e => { const f = e.target.files[0]; if (f) await importConfigFile(f, ov); e.target.value = ""; });
    }
  });
}
// ---- configuration export / import (one JSON: sessions + folders, vault, tunnels, snippets, hot buttons, layouts, settings)
const CFG_SECTIONS = [["sessions", "Sessions and folders"], ["identities", "Credential vault (users, keys)"], ["tunnels", "Tunnels"],
  ["snippets", "Snippets and pinned hot buttons"], ["macros", "Recorded macros"], ["layouts", "Saved layouts"], ["settings", "Settings (theme, fonts, AI, …)"]];
// "Import key…" next to any key-file box: upload a .ppk / OpenSSH / .pem key into the DVSynq data folder, fill the path.
document.addEventListener("click", e => {                       // buttons inside generated HTML
  const b = e.target.closest("[data-go]"); if (!b) return;
  if (b.dataset.go === "import") importDlg();
  else if (b.dataset.go === "max") document.getElementById(b.dataset.of).value = 1000000;
  else if (b.dataset.go === "log") window.open(`/api/logs/${encodeURIComponent(b.dataset.of)}?inline=1`);
});
document.addEventListener("click", e => {
  const b = e.target.closest("[data-keyimport]"); if (!b) return;
  const target = document.getElementById(b.dataset.keyimport);
  const inp = document.createElement("input"); inp.type = "file"; inp.accept = ".ppk,.pem,.key,*";
  inp.onchange = guard(async () => {
    const f = inp.files[0]; if (!f) return;
    const fd = new FormData(); fd.append("file", f);
    const r = await api("/api/keys", { body: fd, throws: false });
    if (r.error) { toast(r.error, "error"); return; }
    target.value = r.path; target.dispatchEvent(new Event("input"));
    const auth = document.getElementById(b.dataset.keyimport === "f-key" ? "f-auth" : "i-a");
    if (auth && auth.value === "password") auth.value = "key";
    toast(`${r.format} ${r.type || "key"} imported${r.encrypted ? " (asks for its passphrase when connecting)" : ""}${r.fingerprint ? " · " + r.fingerprint : ""}`, "ok", "", 6000);
  });
  inp.click();
});
const openFolder = guard(async p => post("/api/local/op", { action: "open", path: p.replace(/[\\/][^\\/]*$/, "") }));
function exportDlg() {
  modal("⤒ Export configuration", `<p>Saves everything to one file you can import on another PC, share, or keep as a backup.</p>
    <div class="cfg-secs">${CFG_SECTIONS.map(([k, l]) => `<label class="chk"><input type="checkbox" data-sec="${k}" checked> ${esc(l)}</label>`).join("")}</div>
    <label class="chk" style="margin-top:8px"><input type="checkbox" id="cfg-withpw"> Include saved passwords and API keys (encrypted with a passphrase)</label>
    <div class="form" id="cfg-pwrow" hidden><label>Passphrase</label><input id="cfg-pass" type="password" autocomplete="new-password"><label>Repeat</label><input id="cfg-pass2" type="password" autocomplete="new-password"></div>
    <p class="small muted">Without a passphrase no password or key ever leaves this PC. Other formats:
      <a href="#" id="cfg-json">sessions only (JSON)</a> · <a href="#" id="cfg-ssh">OpenSSH config</a></p>
    <div id="cfg-res" class="out" hidden></div>`, [["Export", "primary", async ov => {
      const sections = $$("[data-sec]", ov).filter(c => c.checked).map(c => c.dataset.sec);
      if (!sections.length) { toast("Pick at least one part to export", "warn"); return false; }
      let passphrase = "";
      if ($("#cfg-withpw", ov).checked) {
        passphrase = $("#cfg-pass", ov).value;
        if (passphrase.length < 8) { toast("Passphrase: at least 8 characters", "warn"); return false; }
        if (passphrase !== $("#cfg-pass2", ov).value) { toast("The passphrases do not match", "warn"); return false; }
      }
      const r = await post("/api/config/export", { sections, passphrase });
      const c = r.counts;
      $("#cfg-res", ov).hidden = false;
      $("#cfg-res", ov).innerHTML = `✔ Saved <b>${esc(r.path)}</b><br>${c.sessions} sessions · ${c.folders} folders · ${c.identities} identities · ${c.tunnels} tunnels · ${c.snippets} snippets · ${c.macros} macros · ${c.layouts} layouts${r.secrets ? ` · ${r.secrets} passwords/keys (encrypted)` : ""}
        <div class="row" style="margin-top:6px"><button class="btn" id="cfg-open">Open folder</button></div>`;
      $("#cfg-open", ov).onclick = () => openFolder(r.path);
      toast("Configuration exported to " + r.path, "ok");
      return false;
    }]], {
    onopen: ov => {
      $("#cfg-withpw", ov).onchange = e => { $("#cfg-pwrow", ov).hidden = !e.target.checked; };
      const legacy = fmt => guard(async e => { e.preventDefault(); const r = await post(`/api/export?fmt=${fmt}&save=1`, {}); toast("Saved " + r.path, "ok"); $("#cfg-res", ov).hidden = false; $("#cfg-res", ov).innerHTML = `✔ Saved <b>${esc(r.path)}</b>`; });
      $("#cfg-json", ov).onclick = legacy("json"); $("#cfg-ssh", ov).onclick = legacy("ssh_config");
    }
  });
}
async function importConfigFile(file, ov) {
  const res = $("#cfg-imp-res", ov);
  const send = async extra => { const fd = new FormData(); fd.append("file", file); for (const [k, v] of Object.entries(extra)) fd.append(k, v); return api("/api/config/import", { body: fd, throws: false }); };
  const pv = await send({ preview: "1" });
  if (pv.error) { res.hidden = false; res.textContent = "✖ " + pv.error; return; }
  const c = pv.counts || {}, mode = $("#cfg-mode", ov).value;
  let passphrase = "", skip = "";
  if (pv.has_secrets) {
    passphrase = $("#cfg-imp-pass", ov).value;
    if (!passphrase && !confirm("This file contains encrypted passwords/keys. Import WITHOUT them?\n\n(Cancel, type the passphrase, and pick the file again to include them.)")) return;
    if (!passphrase) skip = "1";
  }
  if (!confirm(`${mode === "replace" ? "REPLACE your configuration with" : "Merge into your configuration"}:\n${pv.app || ""} export from ${pv.exported || "?"}\n\n` +
    `${c.sessions || 0} sessions, ${c.folders || 0} folders, ${c.identities || 0} identities, ${c.tunnels || 0} tunnels, ${c.snippets || 0} snippets, ${c.macros || 0} macros, ${c.layouts || 0} layouts` +
    `${(pv.sections || []).includes("settings") ? ", settings" : ""}\n\nYour current configuration is backed up first.`)) return;
  const r = await send({ mode, passphrase, skip_secrets: skip });
  res.hidden = false;
  if (r.error) { res.textContent = "✖ " + r.error; return; }
  res.innerHTML = `✔ Imported (${esc(r.mode)}): ${r.sessions_added} sessions added, ${r.sessions_updated} updated, ${r.folders} folders, ${r.identities} identities, ${r.tunnels} tunnels, ${r.snippets} snippets, ${r.macros} macros, ${r.layouts} layouts${r.settings ? ", settings" : ""}${r.passwords ? `, ${r.passwords} passwords/keys` : ""}.
    ${(r.left_out || []).length ? `<br><b>Not taken over from the file, for your safety:</b><ul>${r.left_out.map(x => `<li>${esc(x)}</li>`).join("")}</ul>Set these yourself if you want them.` : ""}<br><span class="small muted">Previous configuration saved to ${esc(r.backup)}</span>`;
  toast("Configuration imported", "ok");
  S.state = await api("/api/state");
}
function identitiesDlg() {
  const render = ov => $("#id-list", ov).innerHTML = (S.state.identities || []).map(i => `<tr><td>${esc(i.name)}</td><td>${esc(i.username)}</td><td>${esc(i.auth)}</td><td>${esc(i.key_file || "")}</td><td>${i.has_password ? "🔒" : ""}</td><td><button class="icon" data-del="${i.id}">🗑</button></td></tr>`).join("");
  modal("🔑 Credential vault", `<table class="grid"><thead><tr><th>Name</th><th>User</th><th>Auth</th><th>Key</th><th>Pw</th><th></th></tr></thead><tbody id="id-list"></tbody></table>
    <h4>Add / update</h4><div class="form"><label>Name</label><input id="i-n"><label>Username</label><input id="i-u"><label>Auth</label><select id="i-a"><option>auto</option><option>password</option><option>key</option><option>agent</option></select>
    <label>Key file</label><div style="display:flex;gap:6px"><input id="i-k" style="flex:1" placeholder=".ppk, OpenSSH or .pem"><button class="btn" type="button" data-keyimport="i-k">Import key…</button></div><label>Password</label><input id="i-p" type="password"></div>`,
    [["Save identity", "primary", async ov => {
      await post("/api/identities", { name: $("#i-n").value, username: $("#i-u").value, auth: $("#i-a").value, key_file: $("#i-k").value, password: $("#i-p").value || null });
      S.state.identities = (await api("/api/state")).identities; render(ov); return false;
    }]], { onopen: ov => { render(ov); $("#id-list", ov).onclick = guard(async e => { if (e.target.dataset.del) { await api(`/api/identities/${e.target.dataset.del}`, { method: "DELETE" }); S.state.identities = S.state.identities.filter(i => i.id !== e.target.dataset.del); render(ov); } }); } });
}
function networkDlg() {
  modal("📡 Network tools", `<div class="form"><label>Tool</label><select id="n-t"><option value="tcp_check">TCP port check</option><option value="port_scan">Port scan</option><option value="ping">Ping</option><option value="dns">DNS lookup</option><option value="who_uses_port">Which process uses local port</option><option value="find_free_port">Find free local port</option></select>
    <label>Host</label><input id="n-h" placeholder="10.0.0.1"><label>Port</label><input id="n-p" type="number" placeholder="22"><label>Ports (scan)</label><input id="n-ps" placeholder="22,80,443,6443,8000-8100"></div>
    <pre class="out" id="n-out">Ready.</pre>`, [["✦ Ask AI", "", async () => { askAgent(`Use net_tool ${$("#n-t").value} host=${$("#n-h").value} port=${$("#n-p").value} ports=${$("#n-ps").value} and interpret the result.`); return true; }, "ai"],
    ["Run", "primary", async () => { $("#n-out").textContent = "Running…"; const r = await api("/api/net", { throws: false, body: { tool: $("#n-t").value, host: $("#n-h").value, port: +$("#n-p").value, ports: $("#n-ps").value } }).catch(e => ({ error: e.message })); $("#n-out").textContent = r.error ? "⚠ " + r.error : typeof r.result === "string" ? r.result : JSON.stringify(r.result, null, 2); return false; }]]);
}
function jwtDlg() {
  family("text", "jwt", modal("Tт Text tools · JWT decoder", `<textarea id="j-t" rows="5" style="width:100%" placeholder="Paste token (eyJ...) or 'Bearer eyJ...'"></textarea><div id="j-out"></div>`,
    [["Decode", "primary", async () => {
      const d = await post("/api/jwt", { token: $("#j-t").value });
      $("#j-out").innerHTML = `<table class="grid" style="margin-top:8px"><tr><th>Subject</th><td>${esc(d.subject)}</td></tr><tr><th>Status</th><td class="${d.status.startsWith("EXPIRED") ? "fail-t" : "ok-t"}">${esc(d.status)}</td></tr>
        <tr><th>Issuer</th><td>${esc(d.issuer)}</td></tr><tr><th>Audience</th><td>${esc(JSON.stringify(d.audience))}</td></tr><tr><th>Client (azp)</th><td>${esc(d.azp)}</td></tr><tr><th>Tenant</th><td>${esc(d.tenant || "")}</td></tr>
        <tr><th>Times</th><td>${esc(Object.entries(d.times).map(([k, v]) => k + ": " + v).join("  ·  "))}</td></tr><tr><th>Scopes</th><td>${esc(d.scopes)}</td></tr><tr><th>Roles</th><td>${esc(d.roles.join(", "))}</td></tr><tr><th>Groups</th><td>${esc(d.groups.join(", "))}</td></tr></table>
        <p class="muted small">${esc(d.note)}</p><pre class="out">${esc(JSON.stringify({ header: d.header, payload: d.payload }, null, 2))}</pre>`;
      return false;
    }]], { wide: true }));
}
let scriptOutEl = null;
function scriptOut(t) { if (scriptOutEl && document.body.contains(scriptOutEl)) { scriptOutEl.textContent += t; scriptOutEl.scrollTop = 1e9; } }
async function scriptsDlg() {
  const list = await api("/api/scripts");
  const m = family("commands", "scripts", modal("⌨ Commands · Scripts", `<div style="display:grid;grid-template-columns:200px 1fr;gap:10px">
    <div><div id="sc-list">${list.map(s => `<div class="kbhit" data-n="${esc(s.name)}">${esc(s.name)}</div>`).join("")}</div><button class="btn" id="sc-new">+ New</button></div>
    <div><input id="sc-name" style="width:100%" placeholder="name.py"><textarea id="sc-code" rows="16" style="width:100%" spellcheck="false" placeholder="tab = dt.open('my-session')\nr = dt.run(tab, 'uptime')\ndt.log(r['stdout'])"></textarea>
    <pre class="out" id="sc-out" style="height:140px">Output appears here.</pre></div></div>`,
    [["✦ AI: write script", "", async () => { askAgent(`Write a DVSynq Python script (dt API) that does: ${prompt("Describe what the script should do") || ""}. Save it with scripts action=write, show it to me, and do not run it until I approve.`); return true; }, "ai"],
    ["Delete", "danger", async () => { await post("/api/scripts", { action: "delete", name: $("#sc-name").value }); return true; }],
    ["Save", "", async () => { await post("/api/scripts", { name: $("#sc-name").value, code: $("#sc-code").value }); toast("Saved", "ok"); return false; }],
    ["Save & Run", "primary", async () => { await post("/api/scripts", { name: $("#sc-name").value, code: $("#sc-code").value }); $("#sc-out").textContent = ""; await post("/api/scripts", { action: "run", name: $("#sc-name").value }); return false; }]], { wide: true }));
  scriptOutEl = $("#sc-out", m.el);
  $("#sc-list", m.el).onclick = guard(async e => { const n = e.target.dataset.n; if (!n) return; const d = await api(`/api/scripts?name=${encodeURIComponent(n)}`); $("#sc-name").value = d.name; $("#sc-code").value = d.code; });
  $("#sc-new", m.el).onclick = () => { $("#sc-name").value = "new_script.py"; $("#sc-code").value = ""; };
}
async function logsDlg() {
  const files = await api("/api/logs");
  modal("🗎 Session logs", files.length ? `<table class="grid"><tr><th>File</th><th>Size</th><th></th></tr>${files.map(f => `<tr><td>${esc(f.name)}</td><td>${(f.size / 1024).toFixed(1)} KB</td><td>
    <button class="btn" data-go="log" data-of="${esc(f.name)}">Open</button>
    <button class="btn ai-only" data-ai="${esc(f.name)}">✦ Analyze</button></td></tr>`).join("")}</table>` : `<p class="muted">No logs. Enable logging in a tab menu or session settings.</p>`,
    [["Open folder", "", async () => { launch("explorer", "logs"); return false; }]], {
      wide: true, onopen: ov => ov.addEventListener("click", e => { if (e.target.dataset.ai) askAgent(`Read DVSynq session log ${e.target.dataset.ai} with session_logs and summarise errors, commands run and outcomes.`); })
  });
}
function layoutsDlg() {
  const names = S.state.layouts || [];
  modal("▦ Layouts", `<table class="grid">${names.map(n => `<tr><td>${esc(n)}</td><td><button class="btn" data-l="${esc(n)}">Load</button> <button class="btn" data-d="${esc(n)}">🗑</button></td></tr>`).join("") || "<tr><td class='muted'>No saved layouts</td></tr>"}</table>`,
    [["Save current as…", "primary", async () => { const n = prompt("Layout name"); if (n) { await post("/api/layouts", { action: "save", name: n }); S.state.layouts = [...new Set([...names, n])]; toast("Layout saved", "ok"); } return true; }]],
    { onopen: ov => ov.addEventListener("click", guard(async e => {
      if (e.target.dataset.l) { await post("/api/layouts", { action: "load", name: e.target.dataset.l }); ov.remove(); }
      if (e.target.dataset.d) { await post("/api/layouts", { action: "delete", name: e.target.dataset.d }); S.state.layouts = names.filter(x => x !== e.target.dataset.d); ov.remove(); layoutsDlg(); }
    })) });
}
$("#btn-layouts").onclick = layoutsDlg;
function aboutDlg() { brandAbout(); }

// ------------------------------------------------------------------ settings
$("#btn-settings").onclick = settingsDlg;
// import / export everywhere it is looked for: top bar, Connect panel, welcome screen, Settings, palette, Ctrl+Shift+I / X
for (const id of ["#btn-import", "#btn-sess-import", "#hero-import"]) { const b = $(id); if (b) b.onclick = () => importDlg(); }
for (const id of ["#btn-export", "#btn-sess-export", "#hero-export"]) { const b = $(id); if (b) b.onclick = () => exportDlg(); }
if ($("#hero-new")) $("#hero-new").onclick = () => editSession({});
Object.assign(globalShortcutsExtra, { i: () => importDlg(), x: () => exportDlg(),
  o: () => S.active && tabSettings(S.tabs.get(S.active)), u: () => S.active && checkTunnels(S.tabs.get(S.active)) });
$("#btn-theme").onclick = () => themeDlg();
function settingsDlg() {
  const st = S.settings, ai = st.ai;
  const provs = Object.keys(S.settings.ai.providers || S.state.providers);
  const hl = (st.highlight_rules || []).map((r, i) => hlRow(r, i)).join("");
  modal("⚙ Settings", `<div class="mtabs"><button class="active" data-mt="g">General</button><button data-mt="t">Terminal</button><button data-mt="h">Highlighting</button><button data-mt="ai">AI agent</button></div>
  <div class="mtab active" data-mt="g"><div class="form">
    <label>App theme</label><div>${swatches(st.theme || "midnight", "app")}<input type="hidden" id="s-theme" value="${esc(st.theme || "midnight")}"></div>
    <label>Terminal colours</label><div>${swatches(st.term_theme || "auto", "term")}<input type="hidden" id="s-termtheme" value="${esc(st.term_theme || "auto")}"></div>
    <label></label><label class="chk"><input type="checkbox" id="s-future" ${st.futuristic ? "checked" : ""}> futuristic look: glow and frame around the terminal, in the themes that have it (DevOps mode)</label>
    <label></label><label class="chk"><input type="checkbox" id="s-info" ${infoOn() ? "checked" : ""}> info line above the terminal: user, folder, Kubernetes, last command, errors, tunnels (right-click it to choose)</label>
    <label>Tab colours</label><select id="s-tabcolors"><option value="distinct">Every tab its own colour (default)</option><option value="folder">One colour per site folder (tabs of one folder alike)</option><option value="off">Off</option></select>
    <label>Backup &amp; restore</label><div><button class="btn" type="button" id="s-export">⤒ Export configuration</button> <button class="btn" type="button" id="s-import">⤓ Import / restore</button> <span class="muted small">sessions, vault, tunnels, snippets, macros, layouts, settings (Ctrl+Shift+X / I)</span></div>
    <label>Window layout</label><div><button class="btn" type="button" id="s-resetview">⟲ Reset view to default</button> <span class="muted small">panels, docks, sizes and floating windows (Ctrl+Shift+0)</span></div>
    <label></label><label class="chk"><input type="checkbox" id="s-minimal" ${st.start_minimal !== false ? "checked" : ""}> always start in the slim view</label>
    <label></label><label class="chk"><input type="checkbox" id="s-treehosts" ${st.tree_hosts ? "checked" : ""}> always show host/IP in the session tree</label>
    <label>Motion</label><select id="s-motion">${[["auto", "As Windows (Settings → Accessibility → Visual effects)"], ["on", "On: tabs glide, menus grow from the click, buttons show progress"], ["off", "Off: nothing moves"]].map(([k, l]) => `<option value="${k}" ${(st.motion || "auto") === k ? "selected" : ""}>${l}</option>`).join("")}</select>
    <label></label><label class="chk"><input type="checkbox" id="s-hover" ${st.hover_help !== false ? "checked" : ""}> hover help: explain a button or option when the mouse rests on it (Shift+F1 for the selected one)</label>
    <label>Default protocol</label><select id="s-proto"><option>ssh</option><option>telnet</option><option>serial</option><option>local</option></select>
    <label>Default username</label><input id="s-user" value="${esc(st.default_username)}">
    <label>Keepalive (s)</label><input id="s-ka" type="number" value="${st.keepalive_seconds}">
    <label></label><label class="chk"><input type="checkbox" id="s-restore" ${st.restore_last_layout ? "checked" : ""}> restore last layout at startup</label>
    <label></label><label class="chk"><input type="checkbox" id="s-sftp" ${st.sftp_auto_open ? "checked" : ""}> open SFTP panel when an SSH session connects (MobaXterm) - off = plain terminal, like PuTTY</label>
    <label></label><label class="chk"><input type="checkbox" id="s-latency" ${st.show_latency ? "checked" : ""}> show live latency on tabs (sends an SSH keepalive every 20 s)</label>
    <label></label><label class="chk"><input type="checkbox" id="s-prodguard" ${st.prod_guard !== false ? "checked" : ""}> safety questions: before red commands on production or on several terminals, before several lines are pasted, before a new production server is trusted (the switch SAFE / NORMAL at the top)</label>
    <label>New servers</label><select id="s-hostkeys">${[["prod", "Ask before trusting a new production system, show the key of others"], ["ask", "Ask before trusting any new server (PuTTY)"], ["show", "Trust new servers and show their key"]].map(([v, l]) => `<option value="${v}" ${(st.host_keys || "prod") === v ? "selected" : ""}>${l}</option>`).join("")}</select>
    <label></label><label class="chk"><input type="checkbox" id="s-confirm" ${st.confirm_close_tab ? "checked" : ""}> confirm before closing connected tabs</label>
    <label></label><label class="chk"><input type="checkbox" id="s-logall" ${st.log_all_sessions ? "checked" : ""}> log all sessions</label>
    <label></label><label class="chk"><input type="checkbox" id="s-logts" ${st.log_timestamps ? "checked" : ""}> log files: time before each line</label>
    <label></label><label class="chk"><input type="checkbox" id="s-logms" ${st.log_exact ? "checked" : ""}> log files: with milliseconds and time zone</label>
    <label></label><label class="chk"><input type="checkbox" id="s-utc" ${st.times_utc ? "checked" : ""}> times in UTC instead of the time of this PC (log files and beside terminal lines)</label>
    <label></label><label class="chk"><input type="checkbox" id="s-mopmem" ${st.mop_to_memory !== false ? "checked" : ""}> save every new MOP to Memory (local RAG folder)</label>
    <label></label><label class="chk"><input type="checkbox" id="s-csmem" ${st.cheatsheet_to_memory !== false ? "checked" : ""}> save every new cheat sheet to Memory (local RAG folder)</label>
    <label>PuTTY path</label><input id="s-putty" value="${esc(st.putty_path)}" placeholder="C:\\Program Files\\PuTTY\\putty.exe">
    <label>WinSCP path</label><input id="s-winscp" value="${esc(st.winscp_path)}" placeholder="C:\\Program Files (x86)\\WinSCP\\WinSCP.exe">
  </div></div>
  <div class="mtab" data-mt="t"><div class="form">
    <label>Font family</label><input id="s-font" value="${esc(st.font_family)}">
    <label>Font size</label><input id="s-fs" type="number" value="${st.font_size}">
    <label>Scrollback lines</label><div class="row"><input id="s-sb" type="number" min="1000" max="1000000" value="${st.scrollback}" style="width:140px"><button type="button" data-go="max" data-of="s-sb">Max</button></div>
    <label>Times beside the lines</label><select id="s-ltimes">${[["off", "Off"], ["time", "Time: 14:26:05"], ["ms", "With milliseconds: 14:26:05.123"], ["date", "With the date: 01-02 14:26:05"], ["gap", "Seconds since the line before: +2.4s"]].map(([k, n]) => `<option value="${k}" ${(st.line_times || "off") === k ? "selected" : ""}>${n}</option>`).join("")}</select>
    <label></label><label class="chk"><input type="checkbox" id="s-blink" ${st.cursor_blink ? "checked" : ""}> blinking cursor</label>
    <label></label><label class="chk"><input type="checkbox" id="s-cos" ${st.copy_on_select ? "checked" : ""}> copy on select (PuTTY)</label>
    <label></label><label class="chk"><input type="checkbox" id="s-rcp" ${st.right_click_paste ? "checked" : ""}> right-click pastes (Shift+right-click for menu)</label>
  </div></div>
  <div class="mtab" data-mt="h"><label class="chk"><input type="checkbox" id="s-hl" ${st.highlight_enabled ? "checked" : ""}> keyword highlighting enabled</label>
    <p class="small muted">Regex · ANSI color (1;31 red, 1;33 yellow, 32 green, 36 cyan, 35 magenta, 7 inverse) · ignore case · enabled</p>
    <div id="hl-rows">${hl}</div><button class="btn" id="hl-add">+ Rule</button></div>
  <div class="mtab" data-mt="ai">
    <label class="chk ai-switch"><input type="checkbox" id="a-on" ${ai.enabled !== false ? "checked" : ""}> <b>AI features</b></label>
    <p class="small muted">Applies at once. When off, DVSynq shows no AI and sends nothing to an AI provider. Terminals, Transfer, Tunnels, Kubernetes, Health and all other tools work as before. Your AI settings, keys and chats are kept.</p>
    <div class="form" id="a-form" ${ai.enabled === false ? "hidden" : ""}>
    <label for="a-prov">Provider</label><select id="a-prov">${provs.map(p => `<option value="${esc(p)}" ${p === ai.provider ? "selected" : ""}>${esc(providerLabel(p))}</option>`).join("")}</select>
    <label>Custom &amp; local</label><div style="display:flex;gap:6px;flex-wrap:wrap">
      <button class="btn" type="button" id="a-cadd" title="Any OpenAI- or Anthropic-compatible API: company gateway, other cloud, or a model server on this PC or the LAN">+ Add custom API</button>
      <button class="btn" type="button" id="a-local" title="Find Ollama, LM Studio, llama.cpp, vLLM, Jan and other servers running on this PC">🖥 Find local AI</button>
      <button class="btn" type="button" id="a-cedit">Edit this API…</button></div>
    <label>Browser</label><div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
        <button class="btn primary" id="a-orsign" type="button" title="Sign in in your browser (OAuth PKCE) - no key copy/paste">Sign in with OpenRouter</button>
        <button type="button" class="btn primary" id="a-login"></button>
        <button type="button" class="btn" id="a-portal"></button>
        <button type="button" class="btn" id="a-router-option">Switch to OpenRouter for browser sign-in</button>
        <button type="button" class="btn" id="a-logout">Sign out</button>
      </div>
      <div id="a-accounts" class="hidden" style="margin-top:6px"><select id="a-account" aria-label="ChatGPT registration"></select>
        <button type="button" class="btn" id="a-switch">Use account</button></div>
      <details id="a-registration" class="hidden" style="margin-top:6px">
        <summary>Desktop app registration</summary>
        <p id="a-instructions" class="small"></p>
        <button type="button" class="btn" id="a-import-client">Load Google Desktop JSON…</button>
        <input type="file" id="a-client-file" class="hidden" accept=".json,application/json">
        <input id="a-client" aria-label="Application client ID" placeholder="Application client ID" autocomplete="off">
        <input id="a-project" aria-label="Google Cloud project ID" placeholder="Google Cloud project ID">
        <input id="a-secret" aria-label="Google Desktop client secret" placeholder="Desktop client secret" type="password" autocomplete="off">
        <input id="a-tenant" aria-label="Microsoft tenant ID" placeholder="Tenant ID or domain (default organizations)">
        <button class="btn" type="button" id="a-setup">Open registration portal</button>
      </details>
      <div id="a-authstate" role="status" class="small" style="margin-top:6px"></div>
    </div>
    <label for="a-key">API key</label><div style="display:flex;gap:6px"><input id="a-key" type="password" autocomplete="off" placeholder="${ai.has_key ? "saved (" + ai.key_source + ") - leave empty to keep" : "paste key"}"><button class="btn" id="a-keyclear" type="button">Clear</button></div>
    <span></span><span class="small" id="a-hint" aria-live="polite"></span>
    <label for="a-model">Model</label><div><div style="display:flex;gap:6px"><input id="a-model" value="${esc(ai.model)}" spellcheck="false"><button class="btn" type="button" id="a-models">Browse…</button></div>
      <div id="a-pick" class="hidden"><div style="display:flex;gap:8px;margin-top:4px"><input id="a-mq" placeholder="search words…" style="flex:1"><label class="chk"><input type="checkbox" id="a-free"> free</label><label class="chk"><input type="checkbox" id="a-tools" checked> tools</label></div><div class="modelpick" id="a-mlist"></div></div></div>
    <label>Mode</label><select id="a-mode"><option value="readonly">Read-only</option><option value="ask">Ask before changes</option><option value="auto">Auto · CLI asks</option></select>
    <label></label><label class="chk"><input type="checkbox" id="a-stream" ${ai.stream !== false ? "checked" : ""}> stream replies (with Stop)</label>
    <label></label><label class="chk"><input type="checkbox" id="a-mask" ${ai.mask !== false ? "checked" : ""}> redact secrets before sending to AI</label>
    <label></label><label class="chk"><input type="checkbox" id="a-masksub" ${ai.mask_subscriber !== false ? "checked" : ""}> pseudonymize subscriber IDs (IMSI/MSISDN/IMEI)</label>
    <label></label><label class="chk"><input type="checkbox" id="a-full" ${ai.full_output ? "checked" : ""}> full output to AI (no truncation, more tokens)</label>
    <label></label><label class="chk"><input type="checkbox" id="a-media" ${ai.send_media !== false ? "checked" : ""}> send attached images / PDFs to the model (vision); text is always extracted locally</label>
    <label class="full"><details><summary>Advanced</summary><div class="form" style="margin-top:8px">
      <label>Base URL</label><input id="a-url" value="${esc(ai.base_url || "")}" placeholder="${esc(ai.effective_base_url)}">
      <label>Temperature</label><input id="a-temp" type="number" step="0.1" value="${ai.temperature}">
      <label>Max tokens (0=auto)</label><input id="a-maxtok" type="number" value="${ai.max_tokens || 0}">
      <label>Max steps</label><input id="a-steps" type="number" value="${ai.max_steps}">
      <label>Max output chars</label><input id="a-maxout" type="number" value="${ai.max_output_chars}">
      <label>Proxy</label><input id="a-proxy" value="${esc(ai.proxy || "")}" placeholder="http://proxy.corp:8080">
      <label>CA bundle (PEM)</label><input id="a-ca" value="${esc(ai.ca_file || "")}" placeholder="C:\\certs\\corp-root.pem">
      <label>Timeout (s)</label><input id="a-to" type="number" value="${ai.timeout || 300}">
      <label>Extra dangerous regex</label><textarea id="a-dang" rows="2">${esc((ai.extra_dangerous_patterns || []).join("\n"))}</textarea>
      <label>Extra safe prefixes</label><textarea id="a-safe" rows="2">${esc((ai.extra_safe_prefixes || []).join("\n"))}</textarea></div></details></label>
    <label></label><div><button class="btn" type="button" id="a-test">Test connection</button> <span id="a-testres" role="status" class="small"></span></div>
  </div></div>`, [["Save", "primary", async () => { await saveSettings(); return true; }]], {
    wide: true, onopen: ov => {
      mtabs(ov);
      $$(".theme-swatches", ov).forEach(g => g.onclick = e => { const sw = e.target.closest(".swatch"); if (!sw) return;
        $$(".swatch", g).forEach(x => x.classList.toggle("sel", x === sw));
        $(g.dataset.kind === "app" ? "#s-theme" : "#s-termtheme").value = sw.dataset.v;
        setTheme($("#s-theme").value, $("#s-termtheme").value); });
      $("#s-resetview").onclick = () => resetLayout();
      $("#s-export").onclick = () => exportDlg();
      $("#s-import").onclick = () => importDlg();
      $("#a-on").onchange = guard(async e => { const on = await setAi(e.target.checked); if (!e.target.isConnected) return; e.target.checked = on; $("#a-form").hidden = !on; });
      $("#s-proto").value = st.default_protocol; $("#a-mode").value = ai.mode; $("#s-tabcolors").value = st.tab_colors || "distinct";
      $("#hl-add").onclick = () => $("#hl-rows").insertAdjacentHTML("beforeend", hlRow({ pattern: "", color: "1;35", ignore_case: true, enabled: true }));
      $("#hl-rows").onclick = e => { if (e.target.dataset.rm !== undefined) e.target.closest(".hl-row").remove(); };
      const prov = $("#a-prov"), key = $("#a-key"), url = $("#a-url"), model = $("#a-model");
      const result = $("#a-testres"), picker = $("#a-pick"), list = $("#a-mlist");
      let revision = 0;
      function invalidate() {
        revision++;
        result.textContent = "";
        picker.classList.add("hidden");
        list.replaceChildren();
      }
      function selectProvider() {
        invalidate();
        const id = prov.value, profile = S.settings.ai.profiles[id], custom = profile.custom;
        $("#a-cedit").classList.toggle("hidden", !custom);
        const google = id === "gemini", azure = id === "azure", signed = !!profile.signed_in;
        const loginLabels = {openai: "Continue with ChatGPT", gemini: "Sign in with Google", azure: "Sign in with Microsoft"};
        const toggle = (selector, visible) => $(selector).classList.toggle("hidden", !visible);
        toggle("#a-login", !!loginLabels[id]);
        $("#a-login").textContent = loginLabels[id] || "";
        toggle("#a-portal", id !== "openrouter");
        toggle("#a-router-option", !loginLabels[id] && id !== "openrouter" && !!profile.env);
        $("#a-portal").textContent = ["ollama", "lmstudio", "custom"].includes(id) ? "Open setup guide" : "Open API key portal";
        toggle("#a-logout", signed);
        toggle("#a-registration", google || azure);
        $("#a-registration").open = false;
        toggle("#a-import-client", google);
        toggle("#a-project", google);
        toggle("#a-secret", google);
        toggle("#a-tenant", azure);
        for (const field of ["client", "project", "secret", "tenant"]) $("#a-" + field).value = "";
        $("#a-instructions").textContent = google ? "Use a Google Desktop client with the Gemini API enabled. Review the Cloud Platform permission before granting access."
          : "Register a public desktop client with the redirect http://localhost/oauth/azure/callback and Azure AI access.";
        const accounts = profile.accounts || [];
        toggle("#a-accounts", id === "openai" && accounts.length > 0);
        const picker = $("#a-account");
        picker.replaceChildren(new Option("Add a ChatGPT account", ""));
        for (const item of accounts) picker.add(new Option(item.label + (item.id === profile.account ? " · active" : ""), item.id));
        picker.value = profile.account || "";
        picker.onchange = () => { $("#a-switch").disabled = !accounts.some(item => item.connected && item.id === picker.value && item.id !== profile.account); };
        picker.onchange();
        $("#a-authstate").textContent = signed ? "Browser account connected · sign out to use an API key."
          : id === "openai" ? "ChatGPT plan access requires an eligible account and consent."
          : google || azure ? "Requires a registered desktop client. Expand registration below the buttons."
          : id === "openrouter" ? "Browser sign-in saves an OpenRouter key."
          : profile.env ? "Sign in on the provider website, then paste an API key here."
          : "Use the server’s own credentials if required.";
        key.disabled = signed;
        key.value = "";
        key.placeholder = profile.key_source === "saved" ? "Saved for " + id + " · leave blank to keep"
          : profile.key_source === "env" ? "Using " + profile.env
          : profile.env ? "Enter " + id + " API key" : "Optional if your server requires a key";
        $("#a-orsign").classList.toggle("hidden", id !== "openrouter");
        $("#a-keyclear").disabled = signed || profile.key_source !== "saved";
        url.value = profile.base_url;
        url.placeholder = S.state.providers[id] || (id === "azure" ? "https://RESOURCE.openai.azure.com/openai/v1" : "https://HOST/v1");
        model.value = profile.model;
        $("#a-mq").value = "";
        $("#a-free").checked = false;
        $("#a-tools").checked = id === "openrouter";
        $("#a-hint").textContent = id === "azure" ? "Set the resource URL in Advanced and enter your deployment name."
          : id === "custom" ? "Set your OpenAI-compatible API base URL in Advanced. Enter a model ID or browse."
          : !profile.env ? "Start the local server and load a model. Browse lists available models."
          : "Enter a key for " + id + " or set " + profile.env + ". Test before saving.";
        if (signed) {
          if (!azure) url.value = "";
          key.placeholder = "Browser session active";
          $("#a-hint").textContent = azure ? "Use your resource URL and deployment name." : "Use the official endpoint. Browse for a model and test before saving.";
        }
        if (custom) {
          url.value = custom.base_url; url.disabled = true;
          $("#a-portal").classList.add("hidden");
          $("#a-hint").textContent = `${custom.local ? "Local model server - nothing leaves this PC" : "Custom API"} · ${custom.protocol === "anthropic" ? "Anthropic Messages" : "OpenAI-compatible"} · key: ${custom.auth === "none" ? "none" : custom.auth}. Edit this API… changes URL, headers and TLS.`;
          $("#a-authstate").textContent = custom.local ? "Runs on your own hardware." : "Uses your own endpoint and credentials.";
          key.placeholder = custom.key_source === "sso" ? "Browser sign-in · Edit this API… to sign in or out"
            : custom.key_source === "command" ? "Token from a command · nothing to enter"
            : profile.key_source === "saved" ? "Saved in the vault · leave blank to keep" : custom.auth === "none" ? "No key needed" : "Enter the API key";
          key.disabled = custom.key_source !== "key";
          return;
        }
        url.disabled = false;
        if (!S.state.providers[id]) url.closest("details").open = true;
      }
      const refreshProviders = (select, use) => {
        const keep = prov.value;
        prov.innerHTML = Object.keys(S.settings.ai.providers).map(p => `<option value="${esc(p)}">${esc(providerLabel(p))}</option>`).join("");
        prov.value = select && (use || keep === select) ? select : (S.settings.ai.providers[keep] !== undefined ? keep : S.settings.ai.provider);
        selectProvider();
      };
      $("#a-cadd").onclick = () => customApiDlg({}, refreshProviders);
      $("#a-local").onclick = () => localAiDlg(refreshProviders);
      $("#a-cedit").onclick = () => { const c = S.settings.ai.profiles[prov.value]?.custom; if (c) customApiDlg(c, refreshProviders); };
      $("#a-import-client").onclick = () => $("#a-client-file").click();
      $("#a-client-file").onchange = guard(async e => {
        const file = e.target.files[0];
        e.target.value = "";
        if (!file || prov.value !== "gemini") return;
        if (file.size > 65536) throw new Error("Select the Google OAuth Desktop client JSON.");
        let installed;
        try { installed = JSON.parse(await file.text()).installed; } catch { /* show a generic error without file content */ }
        if (!installed?.client_id || !installed.client_secret || !installed.project_id)
          throw new Error("Select the Google OAuth Desktop client JSON.");
        if (prov.value !== "gemini" || !prov.isConnected) return;
        $("#a-client").value = installed.client_id;
        $("#a-project").value = installed.project_id;
        $("#a-secret").value = installed.client_secret;
        $("#a-authstate").textContent = "Desktop registration loaded. Check the project, then sign in with Google.";
      });
      $("#a-router-option").onclick = () => {
        prov.value = "openrouter";
        selectProvider();
        $("#a-authstate").textContent = "OpenRouter is a separate service. Sign in, browse its models and check routing and pricing before saving.";
        $("#a-orsign").focus();
      };
      prov.onchange = selectProvider;
      prov.addEventListener("account", ({detail}) => {
        if (detail.provider !== prov.value) return;
        if (!detail.ok) { $("#a-authstate").textContent = "Sign-in failed. Check the browser for details."; return; }
        const previous = [url.value, model.value];
        selectProvider();
        if (prov.value === "azure") [url.value, model.value] = previous;
        if (S.settings.ai.profiles[prov.value].signed_in && prov.value !== "azure") {
          url.value = "";
          model.value = "auto";
        }
      });
      async function browserAction(action) {
        const provider = prov.value, account = $("#a-account").value;
        const data = {provider, action, account};
        if (action === "start") {
          for (const field of ["client", "project", "secret", "tenant"]) data[field] = $("#a-" + field).value;
          $("#a-secret").value = "";
        }
        try {
          const r = await post("/api/ai/browser", data);
          if (r.url) toast(action === "start" ? "Complete sign-in in your browser." : "Continue in your browser.", "info", r.url, 12000);
        } catch (e) {
          if (prov.isConnected && provider === prov.value) {
            if (action === "start") $("#a-registration").open = true;
            $("#a-authstate").textContent = e.message;
          }
        }
      }
      for (const [button, action] of Object.entries({login:"start", portal:"portal", logout:"disconnect", setup:"setup", switch:"switch"}))
        $("#a-" + button).onclick = guard(() => browserAction(action));
      selectProvider();
      for (const el of [key, url, model, $("#a-proxy"), $("#a-ca"), $("#a-to"), $("#a-temp"), $("#a-maxtok")])
        el.oninput = invalidate;
      function draft() {
        return {provider: prov.value, api_key: key.value.trim(), model: model.value.trim() || "auto",
          base_url: url.value.trim(), proxy: $("#a-proxy").value.trim(), ca_file: $("#a-ca").value.trim(),
          timeout: +$("#a-to").value, temperature: +$("#a-temp").value, max_tokens: +$("#a-maxtok").value};
      }
      $("#a-orsign").onclick = guard(async () => { const r = await post("/api/ai/oauth/openrouter/start", { open: true }); toast("Finish signing in in your browser - DVSynq saves the key automatically.", "info", r.url, 12000); });
      $("#a-keyclear").onclick = guard(async () => {
        const id = prov.value;
        invalidate();
        const updated = await post("/api/ai/key", {provider: id, api_key: ""});
        S.settings.ai = updated;
        applySettings();
        if (prov.isConnected && id === prov.value) {
          const previous = [url.value, model.value];
          selectProvider();
          [url.value, model.value] = previous;
        }
        toast("Saved key cleared for " + id, "ok");
      });
      $("#a-test").onclick = guard(async () => {
        invalidate();
        const current = revision;
        result.textContent = "Testing " + providerLabel(prov.value) + "…";
        const r = await api("/api/ai/test", {body: draft(), throws: false});
        if (revision !== current || !prov.isConnected) return;
        if (r.ok && r.model) model.value = r.model;
        result.className = "small " + (r.ok ? "ok-t" : "fail-t");
        result.textContent = r.ok ? "Connected · " + model.value + " · " + r.seconds + "s · Save to apply" : r.error;
      });
      $("#a-models").onclick = guard(async () => {
        invalidate();
        const current = revision;
        picker.classList.remove("hidden");
        skeleton(list, 5);
        const r = await api("/api/ai/models", {body: draft(), throws: false});
        if (revision !== current || !prov.isConnected) return;
        if (r.error) { list.textContent = r.error + " You can enter the model manually."; return; }
        const models = r.models || [];
        const draw = () => { const words = $("#a-mq").value.toLowerCase().split(/\s+/).filter(Boolean);
          $("#a-mlist").innerHTML = models.filter(m => (!$("#a-free").checked || m.free) && (!$("#a-tools").checked || m.tools) && words.every(w => (m.id + " " + m.name).toLowerCase().includes(w))).slice(0, 400)
            .map(m => `<div data-m="${esc(m.id)}">${esc(m.name && m.name !== m.id ? m.name + " · " + m.id : m.id)}${m.free ? " · free" : ""}${m.vision ? " · vision" : ""}${m.context ? " · " + Math.round(m.context / 1000) + "k" : ""}</div>`).join("") || "<div class='muted'>no match</div>"; };
        $("#a-mq").oninput = $("#a-free").onchange = $("#a-tools").onchange = draw;
        $("#a-mq").onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); $("#a-mlist div[data-m]")?.click(); } };
        $("#a-mlist").onclick = e => { if (e.target.dataset.m) { model.value = e.target.dataset.m; invalidate(); } };
        draw(); $("#a-mq").focus();
      });
    }
  });
  async function saveSettings() {
    const v = id => $("#" + id).value, c = id => $("#" + id).checked;
    const rules = $$("#hl-rows .hl-row").map(r => ({ pattern: $(".p", r).value, color: $(".c", r).value, ignore_case: $(".i", r).checked, enabled: $(".e", r).checked })).filter(r => r.pattern);
    const body = {
      futuristic: c("s-future"), info_line: c("s-info"), start_minimal: c("s-minimal"), tree_hosts: c("s-treehosts"), hover_help: c("s-hover"), motion: v("s-motion"), prod_guard: c("s-prodguard"), host_keys: v("s-hostkeys"), theme: v("s-theme"), term_theme: v("s-termtheme"), tab_colors: v("s-tabcolors"), default_protocol: v("s-proto"), default_username: v("s-user"), keepalive_seconds: +v("s-ka"), restore_last_layout: c("s-restore"),
      sftp_auto_open: c("s-sftp"), show_latency: c("s-latency"), confirm_close_tab: c("s-confirm"), log_all_sessions: c("s-logall"), log_timestamps: c("s-logts"), log_exact: c("s-logms"), times_utc: c("s-utc"), line_times: v("s-ltimes"), mop_to_memory: c("s-mopmem"), cheatsheet_to_memory: c("s-csmem"), putty_path: v("s-putty"), winscp_path: v("s-winscp"),
      font_family: v("s-font"), font_size: +v("s-fs"), scrollback: Math.max(1000, Math.min(+v("s-sb") || 100000, 1000000)), cursor_blink: c("s-blink"), copy_on_select: c("s-cos"), right_click_paste: c("s-rcp"),
      highlight_enabled: c("s-hl"), highlight_rules: rules,
      ai: { provider: v("a-prov"), model: v("a-model").trim(), mode: v("a-mode"), stream: c("a-stream"), mask: c("a-mask"), mask_subscriber: c("a-masksub"), full_output: c("a-full"), send_media: c("a-media"),
        base_url: v("a-url").trim(), temperature: +v("a-temp"), max_tokens: +v("a-maxtok"), max_steps: +v("a-steps"), max_output_chars: +v("a-maxout"), proxy: v("a-proxy").trim(), ca_file: v("a-ca").trim(), timeout: +v("a-to"),
        extra_dangerous_patterns: v("a-dang").split("\n").filter(Boolean), extra_safe_prefixes: v("a-safe").split("\n").filter(Boolean) },
    };
    if (v("a-key").trim()) body.ai.api_key = v("a-key").trim();
    S.settings = await post("/api/settings", body); applySettings();
  }
}
function hlRow(r) {
  return `<div class="hl-row"><input class="p" value="${esc(r.pattern)}" spellcheck="false" placeholder="regex"><input class="c" value="${esc(r.color)}"><label class="chk"><input type="checkbox" class="i" ${r.ignore_case ? "checked" : ""}>Aa</label><label class="chk"><input type="checkbox" class="e" ${r.enabled ? "checked" : ""}>on</label><button class="icon" data-rm>✕</button></div>`;
}

// ------------------------------------------------------------------ boot
window.addEventListener("resize", () => S.tabs.forEach(fitTab));
setInterval(renderStatus, 5000);

try { $("#agent-input").value = localStorage.getItem("dvsynq_draft") || ""; } catch (e) { /* private mode */ }
(async function boot() {
  // the scripts after this one may still be on their way (slow disk, virus scanner). Without them the start would stop halfway and the window stay empty
  if (document.readyState === "loading") await new Promise(r => document.addEventListener("DOMContentLoaded", r, { once: true }));
  try {
    S.state = await api("/api/state");
  } catch (e) { document.body.innerHTML = `<p style="padding:30px">Cannot reach the DVSynq engine: ${esc(e.message)}</p>`; return; }
  S.settings = S.state.settings;
  restoreTypography(S.settings.terminal_format);
  $("#st-ver").textContent = "v" + S.state.version;
  window.DVSYNQ_UI = (S.state && S.state.ui_default) || "minimal";
  await initLayout();
  applySettings(); renderSessions(); renderSnippets(); renderButtonBar(); renderMacros(); renderTunnels(); setView("tabs");
  addMsg("ai", md(`Hi! I'm **DVSynq Brain**. Ask me about what is on your screen, attach a log or a picture (📎), or tell me what you want to do.\n**Every command waits for your approval** and runs in a terminal you can see. I work on your **current tab** and ask before I use another one. Mode: **${S.settings.ai.mode}**.`));
  composerState(); connectWS();
  if (S.state.has_last_layout && S.settings.restore_last_layout && !S.state.tabs.length) {
    $("#restore-box").innerHTML = `<button class="btn primary" id="restore-last">Restore last workspace</button>`;
    $("#restore-last").onclick = guard(async () => { await post("/api/layouts", { action: "load", name: "__last__" }); });
  }
})();
