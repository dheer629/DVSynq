/* DVSynq AI product modules: brand (hero, About + ecosystem, LinkedIn), DVSynq Kube, DVSynq Pulse,
   DVSynq Memory command history, DVSynq Insight, DVSynq Flow shortcuts.  Loaded after app.js. */
"use strict";

// ------------------------------------------------------------------ brand
const BRAND = () => (S.state && S.state.brand) || { product: "DVSynq AI", tagline: "Think. Connect. Command.", developer: "Dheeraj Vishwakarma",
  linkedin: "https://www.linkedin.com/in/dheeraj-vishwakarma-61350918", modules: [] };
const LI_SVG = `<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><rect width="24" height="24" rx="4" fill="#0A66C2"/><path fill="#fff" d="M6.9 9.4h-3v10h3v-10zM5.4 4.6a1.7 1.7 0 1 0 0 3.5 1.7 1.7 0 0 0 0-3.5zM20.5 13.6c0-3-1.6-4.4-3.8-4.4-1.7 0-2.5 1-2.9 1.6V9.4h-3v10h3v-5.3c0-1.4.3-2.7 2-2.7s1.7 1.6 1.7 2.8v5.2h3v-5.8z"/></svg>`;
const openLinkedIn = guard(async () => {
  const url = BRAND().linkedin;
  try { await post("/api/open_url", { url }); } catch (e) { window.open(url, "_blank"); }
});
const MODULE_OPEN = {
  main: () => brandAbout(), brain: () => showPanel("agent"), agents: () => showPanel("agent"), connect: () => showPanel("sessions"),
  transfer: () => showPanel("sftp"), kube: () => showPanel("kube"), flow: () => showPanel("snippets"), pulse: () => showPanel("pulse"),
  insight: () => insightDlg(), vault: () => tool("identities"), memory: () => showPanel("kb"),
};
const brandModules = () => BRAND().modules.filter(m => aiOn() || !["brain", "agents", "insight"].includes(m.key));
function renderHero() {
  const box = $("#hero-modules"); if (!box) return;
  box.innerHTML = brandModules().filter(m => m.key !== "main").map(m =>
    `<button data-k="${m.key}" title="${esc(m.module)} — ${esc(m.capability)}\n${esc(m.where)}"><b>${esc(m.name.replace("DVSynq ", ""))}</b> · ${esc(m.capability)}</button>`).join("");
}
// the developer's name and LinkedIn live in About only (logo in the toolbar, version in the status bar)
$("#hero-modules")?.addEventListener("click", e => { const b = e.target.closest("[data-k]"); if (b && MODULE_OPEN[b.dataset.k]) MODULE_OPEN[b.dataset.k](); });
$("#brand").onclick = () => brandAbout();
if ($("#st-about")) $("#st-about").onclick = () => brandAbout();

function brandAbout() {
  const b = BRAND(), st = S.state || {};
  const m = modal(`About ${esc(b.product)}`, `
    <div class="devcard"><img src="/static/logo.svg" alt="DVSynq logo">
      <div style="flex:1"><div style="font-size:20px;font-weight:800">${esc(b.product)} <span class="muted" style="font-size:13px;font-weight:400">v${esc(st.version || "")}</span></div>
        <div style="color:var(--acc);letter-spacing:1.5px;text-transform:uppercase;font-size:12px">${esc(b.tagline)}</div>
        <div class="muted small" style="margin-top:4px">${esc(b.architecture || "")}</div></div>
      <div style="text-align:right"><div class="muted small">Developer</div><div style="font-weight:700">${esc(b.developer)}</div>
        <button class="li-pill" id="ab-li" style="margin-top:6px">${LI_SVG} Connect on LinkedIn</button></div>
    </div>
    <h4 class="sub">Product ecosystem <span class="muted small">(click a row to open it)</span></h4>
    <table class="eco"><tr><th>Module</th><th>Brand name</th><th>Capabilities</th><th>In the app</th></tr>
    ${brandModules().map(x => `<tr data-k="${x.key}"><td>${esc(x.module)}</td><td><b>${esc(x.name)}</b></td><td>${esc(x.capability)}</td><td class="muted">${esc(x.where)}</td></tr>`).join("")}</table>
    <h4 class="sub">Identity</h4>
    <table class="eco"><tr><td>Executable</td><td><code>${esc(b.exe || "DVSynq.exe")}</code></td><td>CLI</td><td><code>${esc(b.cli || "dvsynq")}</code></td></tr>
    <tr><td>Configuration</td><td><code>${esc((st.data_dir || "") + sepOf(st.data_dir) + (b.config || "dvsynq.yaml"))}</code></td><td>Local database</td><td><code>${esc(b.database || "dvsynq.db")}</code> · ${(st.history && st.history.count) || 0} commands</td></tr>
    <tr><td>Brand colours</td><td colspan="3">${Object.entries(b.colours || {}).map(([k, v]) => `<span style="display:inline-flex;align-items:center;gap:5px;margin-right:12px"><span style="width:14px;height:14px;border-radius:3px;background:${v};border:1px solid var(--bd)"></span>${esc(k.replace(/_/g, " "))} <code>${v}</code></span>`).join("")}</td></tr></table>
    <p class="muted small" style="margin-top:10px">xterm.js · paramiko · aiohttp · RapidOCR · Built by ${esc(b.developer)}.</p>`, [], { wide: true });
  $("#ab-li", m.el).onclick = openLinkedIn;
  $(".eco", m.el).addEventListener("click", e => { const r = e.target.closest("tr[data-k]"); if (r && MODULE_OPEN[r.dataset.k] && r.dataset.k !== "main") { m.close(); MODULE_OPEN[r.dataset.k](); } });
}
const sepOf = p => (p || "").includes("\\") ? "\\" : "/";

// ------------------------------------------------------------------ DVSynq Insight (AI root cause)
function insightDlg() {
  const t = S.active && S.tabs.get(S.active);
  const m = modal("DVSynq Insight — AI root cause analysis", `<button class="btn primary" id="safe-start">Safe diagnosis · Evidence only</button>
    <p>Review existing output locally. Optional AI analysis has no tools or command access.</p>
    <hr><strong>Brain workflows · Tools available</strong>
    <p>These separate workflows can request shell commands and other agent actions.</p>
    <div class="tools-grid">
      <button class="tool" data-i="screen">🖥 Analyze the active screen${t ? ` (${esc(t.info.title)})` : ""}</button>
      <button class="tool" data-i="pods">☸ Why are my pods restarting?</button>
      <button class="tool" data-i="pulse">💓 Root cause of Pulse warnings</button>
      <button class="tool" data-i="tunnel">⇄ Tunnel doctor</button>
      <button class="tool" data-i="certs">🔐 Certificates expiring in 30 days</button>
      <button class="tool" data-i="trace">🧵 Trace an ID across tabs</button>
    </div>`);
  m.el.addEventListener("click", e => {
    if (e.target.id === "safe-start") { m.close(); safeDiagnosis(); return; }
    const b = e.target.closest("[data-i]"); if (!b) return;
    const k = b.dataset.i; m.close();
    if (k === "screen") askAgent("DVSynq Insight: analyze the last 300 lines of the active terminal, find the root cause with evidence and give literal fix commands.");
    if (k === "pods") askAgent("DVSynq Insight: why are my Kubernetes pods restarting? Use k8s_health and k8s_logs (previous container) on the active tab, find the root cause per pod with evidence, and give literal fix commands.");
    if (k === "pulse") pulseInsight();
    if (k === "tunnel") askAgent("List my tunnels, diagnose any that are not running, and propose fixes.");
    if (k === "certs") askAgent("DVSynq Insight: find certificates on the active host that expire within 30 days (check /etc/pki, /etc/ssl, /etc/kubernetes/pki, /var/lib/rancher/rke2 and kubernetes TLS secrets if kubectl works) with openssl, and list file/secret, subject, expiry date and days left in a table.");
    if (k === "trace") { const v = prompt("ID / string to trace across all connected tabs' logs"); if (v) askAgent(`Trace "${v}" across all connected tabs with trace_id and explain the timeline.`); }
  });
}

// ------------------------------------------------------------------ DVSynq Flow shortcuts
$("#flow-scripts").onclick = () => tool("scripts");
$("#flow-multiexec").onclick = () => setMultiExec(!S.multiexec);
$("#flow-record").onclick = () => { if (!S.active) return toast("Open a tab first", "warn"); tabAction(S.active, S.tabs.get(S.active).info.recording ? "record_stop" : "record_start"); };

// ------------------------------------------------------------------ DVSynq Kube
const KUBE_READ = [["health", "Health sweep"], ["nodes", "Nodes"], ["pods", "Pods"], ["notrunning", "Not running"], ["restarts", "Restarting"],
  ["events", "Warnings"], ["top", "Top pods"], ["deploy", "Deployments"], ["svc", "Services"], ["pvc", "PVCs"], ["logs", "Logs"],
  ["previous", "Prev. logs"], ["describe", "Describe"], ["contexts", "Contexts"]];
const KUBE_WRITE = [["rollout_restart", "Rollout restart…"], ["delete_pod", "Delete pod…"], ["scale", "Scale…"]];
const KS = { last: null, target: null, sequence: 0 };
$("#kube-acts").innerHTML = KUBE_READ.map(([k, l]) => `<button class="btn small" data-ka="${k}">${l}</button>`).join("")
  + KUBE_WRITE.map(([k, l]) => `<button class="btn small w" data-ka="${k}" title="Typed into the terminal for you to review - not executed">${l}</button>`).join("");
function resetKubeResult() {
  KS.last = null;
  KS.sequence++;
  $("#kube-out").textContent = $("#kube-cmd").textContent = "";
}
for (const id of ["kube-ctx", "kube-ns", "kube-pod", "kube-deploy"]) {
  $("#" + id).addEventListener("input", () => {
    resetKubeResult();
    if (id === "kube-ctx" || id === "kube-ns") {
      $("#kube-pod").value = $("#kube-deploy").value = "";
    }
  });
}
function kubeTab() {
  const t = S.active && S.tabs.get(S.active);
  const target = t && t.info.status === "connected" ? t.info.connection_id : null;
  if (KS.target !== target) {
    KS.target = target;
    resetKubeResult();
    $("#kube-ctx-list").textContent = "";
    $("#kube-ctx").value = $("#kube-ns").value = $("#kube-pod").value = $("#kube-deploy").value = "";
  }
  $("#kube-tab").textContent = t ? "on " + [t.info.title, t.info.host].filter(Boolean).join(" · ") : "";
  return t;
}
$("#kube-acts").addEventListener("click", guard(async e => {
  const b = e.target.closest("[data-ka]"); if (!b) return;
  const t = kubeTab();
  if (!t || t.info.status !== "connected") return toast("Activate a connected tab on a host with kubectl", "warn");
  const body = { action: b.dataset.ka, context: $("#kube-ctx").value.trim(), namespace: $("#kube-ns").value.trim(),
    pod: $("#kube-pod").value.trim(), deploy: $("#kube-deploy").value.trim() };
  const route = captureRoute([t.id]);
  if (!route) return;
  body.connection = route.connections[t.id];
  const change = KUBE_WRITE.find(([action]) => action === body.action);
  if (change && (!body.context || !body.namespace))
    return toast("Specify both context and namespace before staging a Kubernetes change.", "warn");
  if (body.action === "scale") { const n = prompt(`Replicas for deployment ${body.deploy || "?"}`, "1"); if (n === null) return; body.replicas = +n; }
  if (change) {
    const resource = body.action === "delete_pod" ? body.pod : body.deploy;
    const detail = body.action === "scale" ? " → " + body.replicas : "";
    if (S.multiexec) return toast("Turn off MultiExec before staging a Kubernetes change.", "warn");
    if (!resource) return toast("Specify the resource name.", "warn");
    if (!reviewRoute(route, `Stage ${change[1]} ${resource}${detail}\nContext ${body.context} · namespace ${body.namespace}`)) return;
  }
  if (!routeValid(route) || S.active !== t.id) return;
  resetKubeResult();
  const sequence = KS.sequence;
  const out = $("#kube-out");
  out.innerHTML = `<p><span class="spinner"></span> running on ${esc(t.info.title)}…</p>`;
  const r = await post(`/api/kube/${t.id}`, body);
  if (sequence !== KS.sequence || !routeValid(route) || S.active !== t.id) {
    if (r.typed) toast("A command was staged on the original terminal. Check it before pressing Enter.", "warn");
    return;
  }
  KS.last = { tab: t.info.title, ...r };
  if (r.typed) {
    $("#kube-cmd").textContent = "$ " + r.command;
    out.innerHTML = `<p class="warn-t">Typed into <b>${esc(t.info.title)}</b> — review it and press Enter to run. DVSynq never runs changing kubectl commands silently.</p>`;
    activate(t.id); return;
  }
  if (r.sections) {
    const s = r.summary;
    $("#kube-cmd").textContent = `health sweep: ${Object.keys(r.commands).length} read-only commands`;
    out.innerHTML = `<div class="kube-sum"><span class="pill ${s.nodes_not_ready ? "crit" : "ok"}">nodes ${s.nodes}${s.nodes_not_ready ? ` · ${s.nodes_not_ready} NotReady` : ""}</span>
      <span class="pill ${s.not_running ? "crit" : "ok"}">not running ${s.not_running}</span><span class="pill ${s.high_restarts ? "warn" : "ok"}">restarts&gt;3 ${s.high_restarts}</span>
      <span class="pill ${s.warnings ? "warn" : "ok"}">warning events ${s.warnings}</span></div>`
      + Object.entries(r.sections).map(([k, v]) => `<h5 title="${esc(r.commands[k])}">${esc(k.replace(/_/g, " "))}</h5><pre>${esc(v)}</pre>`).join("");
    return;
  }
  $("#kube-cmd").textContent = "$ " + r.command;
  if (body.action === "contexts") $("#kube-ctx-list").innerHTML = (r.stdout || "").split("\n").slice(1).map(l => l.replace(/^\*/, "").trim().split(/\s+/)[0]).filter(Boolean).map(c => `<option value="${esc(c)}">`).join("");
  const text = (r.stdout || "") + (r.stderr ? "\n" + r.stderr : "");
  out.innerHTML = (r.note ? `<p class="warn-t small">ⓘ ${esc(r.note)}<br><span class="muted">tried: ${esc(r.fallback_from)}</span></p>` : "")
    + `<div class="muted small">exit ${r.exit_code ?? "?"} · ${r.seconds ?? "?"} s · double-click a pod name to select it</div><pre>${esc(text.trim() || "(no output)")}</pre>`;
}));
$("#kube-out").addEventListener("dblclick", () => {
  const w = String(window.getSelection() || "").trim();
  if (/^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$/.test(w)) { const isDep = KS.last && KS.last.action === "deploy"; $(isDep ? "#kube-deploy" : "#kube-pod").value = w; toast(`${isDep ? "Deployment" : "Pod"}: ${w}`, "ok", "", 2000); }
});
$("#kube-ai").onclick = () => {
  const l = KS.last; if (!l) return askAgent("Run a Kubernetes health sweep on the active tab and summarise problems in a table.");
  const text = l.sections ? Object.entries(l.sections).map(([k, v]) => `## ${k}\n${v}`).join("\n") : (l.stdout || "") + "\n" + (l.stderr || "");
  askAgent(`DVSynq Kube result from ${l.tab}${l.command ? ` (\`${l.command}\`)` : " (health sweep)"} — explain it, find the root cause of any problem (use k8s_logs/describe if needed) and give literal fix commands:\n\`\`\`\n${text.slice(0, 8000)}\n\`\`\``);
};

// ------------------------------------------------------------------ DVSynq Pulse
const PS = { ok: false, last: null, busy: false };
const bar = (pct, lv) => `<div class="pbar ${lv || ""}"><i style="width:${Math.max(2, Math.min(100, pct || 0))}%"></i></div>`;
const lvOf = (v, w, c) => v == null ? "" : v >= c ? "crit" : v >= w ? "warn" : "";
async function pulseRefresh() {
  if (PS.busy) return;
  const on = [...S.tabs.values()].filter(t => t.info.status === "connected" && t.info.protocol === "ssh");
  if (on.length && !PS.ok) {                                // Pulse never starts by itself: say where it runs and what
    const { command } = await api("/api/pulse");
    if (!confirm(`Pulse runs one read-only command on ${on.length} connected host${on.length > 1 ? "s" : ""}. It is typed into these terminals, where you see it:\n\n${on.map(t => "• " + t.info.title).join("\n")}\n\nCommand:\n${command}\n\nRun it now? You will not be asked again until you restart DVSynq.`)) return;
    PS.ok = true;
  }
  PS.busy = true;
  try {
    const d = await post("/api/pulse", { probe: true });
    PS.last = d;
    const ov = $("#pulse-overall"); ov.className = "pill " + d.overall; ov.textContent = { ok: "all healthy", warn: "attention", crit: "problem" }[d.overall];
    $("#pulse-when").textContent = `probed ${new Date(d.ts * 1000).toLocaleTimeString()} · ${d.hosts.length} host(s) · warn ≥ load ${d.thresholds.warn.load}/CPU, ${d.thresholds.warn.mem}% mem, ${d.thresholds.warn.disk}% disk`;
    $("#pulse-hosts").innerHTML = d.hosts.length ? d.hosts.map(h => `<div class="pcard ${h.level || "ok"}" data-tab="${h.id}" title="Click to open the tab">
      <div class="h"><span>${esc(h.title)}</span><span class="pill ${h.level || "ok"}">${h.level || "ok"}</span></div>
      <div class="kv"><span>${esc(h.hostname || h.host || h.protocol)}</span><span>${h.latency_ms != null ? h.latency_ms + " ms" : h.status}</span></div>
      ${h.load1 != null ? `<div class="kv"><span>load ${h.load1} / ${h.cpus || "?"} CPU</span><span>${Math.round((h.load_per_cpu || 0) * 100)}%</span></div>${bar((h.load_per_cpu || 0) * 50, lvOf(h.load_per_cpu, 1, 2))}` : ""}
      ${h.mem_pct != null ? `<div class="kv"><span>memory ${Math.round(h.mem_used_mb / 1024 * 10) / 10} / ${Math.round(h.mem_total_mb / 1024 * 10) / 10} GB</span><span>${h.mem_pct}%</span></div>${bar(h.mem_pct, lvOf(h.mem_pct, 85, 95))}` : ""}
      ${h.disk_pct != null ? `<div class="kv"><span>disk ${Object.entries(h.disks || {}).map(([m, p]) => `${m} ${p}%`).join(" · ")}</span><span>${h.disk_pct}%</span></div>${bar(h.disk_pct, lvOf(h.disk_pct, 85, 95))}` : ""}
      ${h.uptime_s ? `<div class="kv"><span>uptime</span><span>${fmtUp(h.uptime_s)}</span></div>` : ""}
      ${(h.issues || []).length ? `<div class="iss">⚠ ${esc(h.issues.join(" · "))}</div>` : ""}</div>`).join("")
      : `<p class="muted" style="padding:8px">Open sessions to monitor them. Press Probe now to check them.</p>`;
    $("#pulse-tunnels").innerHTML = d.tunnels.length ? d.tunnels.map(t => `<div class="kv" style="padding:2px 10px;display:flex;justify-content:space-between"><span>${esc(t.name || t.id)} <span class="muted small">${esc(t.type || "")} ${esc(String(t.listen_port || ""))}</span></span><span class="pill ${t.status === "running" ? "ok" : t.autostart ? "warn" : ""}">${esc(t.status || "stopped")}</span></div>`).join("") : `<p class="muted small" style="padding:0 10px">No tunnels.</p>`;
  } catch (e) { $("#pulse-when").textContent = "Pulse error: " + e.message; }
  finally { PS.busy = false; }
}
const fmtUp = s => { const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60); return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`; };
$("#pulse-refresh").onclick = pulseRefresh;
$("#pulse-hosts").addEventListener("click", e => { const c = e.target.closest("[data-tab]"); if (c && S.tabs.get(c.dataset.tab)) activate(c.dataset.tab); });
function pulseInsight() {
  const d = PS.last;
  const bad = d ? d.hosts.filter(h => h.level && h.level !== "ok") : [];
  if (!bad.length) return askAgent("DVSynq Insight: run a read-only health check (load, memory, disk, failed units, recent errors in journal) on every connected tab and report anything wrong with root cause and literal fixes.");
  askAgent(`DVSynq Insight: Pulse flags these hosts:\n${bad.map(h => `- ${h.title} (${h.host}): ${h.issues.join("; ")}`).join("\n")}\nFind the root cause on each host with read-only commands (top processes, largest dirs on full filesystems, journal errors, failed unit logs), cite evidence, and give literal fix commands with impact.`);
}
$("#pulse-ai").onclick = pulseInsight;

// ------------------------------------------------------------------ DVSynq Memory: command history (dvsynq.db)
$("#mem-tabs").addEventListener("click", e => {
  const b = e.target.closest("[data-mt]"); if (!b) return;
  $$("#mem-tabs button").forEach(x => x.classList.toggle("on", x === b));
  $("#mem-kb").hidden = b.dataset.mt !== "kb"; $("#mem-hist").hidden = b.dataset.mt !== "hist";
  if (b.dataset.mt === "hist") historyLoad();
});
let histT = 0, histSeq = 0;
async function historyLoad() {
  const seq = ++histSeq;
  const q = new URLSearchParams({ q: $("#hist-q").value.trim(), source: $("#hist-src").value, unique: $("#hist-uniq").checked ? "1" : "0", limit: "300" });
  const d = await api("/api/history?" + q);
  if (seq !== histSeq) return;
  $("#hist-stats").innerHTML = `${d.stats.count} commands in <code>dvsynq.db</code> · ${Object.entries(d.stats.by_source).map(([k, v]) => `${k} ${v}`).join(" · ")} <a href="#" id="hist-clear">clear</a>`;
  $("#hist-clear").onclick = guard(async ev => { ev.preventDefault(); if (confirm("Delete the whole command history?")) { await post("/api/history", { action: "clear" }); historyLoad(); } });
  $("#hist-list").innerHTML = d.items.length ? d.items.map(h => `<div class="hist-row" data-c="${esc(h.command)}" title="Click: put in the command bar">
      <span class="src ${esc(h.source)}">${esc(h.source)}</span> <code data-risk>${esc(h.command)}</code>
      <div class="meta">${new Date(h.ts * 1000).toLocaleString()} · ${esc(h.session || "-")}${h.host ? " · " + esc(h.host) : ""}${h.exit_code != null ? ` · exit ${h.exit_code}` : ""}
        <span style="float:right"><button class="icon" data-h="run" title="Run in the active tab">▶</button><button class="icon" data-h="copy" title="Copy">📋</button></span></div></div>`).join("")
    : `<p class="muted">No commands yet. Everything sent from the command bar, Flow snippets, ${aiOn() ? "Brain/Agents, " : ""}Kube, Transfer and the CLI is remembered here.</p>`;
}
$("#hist-list").addEventListener("click", guard(async e => {
  const r = e.target.closest(".hist-row"); if (!r) return;
  const c = r.dataset.c, a = e.target.dataset.h;
  if (a === "run") {
    const route = captureRoute([S.active]);
    if (route && reviewRoute(route, "Replay history command on this destination?")) sendRoute(route, c + "\r", "cmdbar");
    return;
  }
  if (a === "copy") { await clipWrite(c).catch(() => { }); return toast("Copied", "ok", "", 1500); }
  S.draftDestination = "history"; // Review even if no original connection was recorded.
  $("#cmd-input").value = c; $("#cmd-input").focus();
}));
["#hist-q"].forEach(s => $(s).oninput = () => { clearTimeout(histT); histT = setTimeout(historyLoad, 200); });
["#hist-src", "#hist-uniq"].forEach(s => $(s).onchange = historyLoad);
function historyChanged() { if (!$("#mem-hist").hidden && panelVisible("kb")) { clearTimeout(histT); histT = setTimeout(historyLoad, 400); } }

// ------------------------------------------------------------------ hooks
Object.assign(PANEL_HOOKS, {
  kube: () => kubeTab(),
});
(function waitState() {
  if (S.state) { renderHero(); if (S.state.config_error) toast(S.state.config_error, "warn"); return; }
  setTimeout(waitState, 100);
})();
