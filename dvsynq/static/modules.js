/* About, Kubernetes, Health, command history. Loaded after app.js. */
"use strict";

// ------------------------------------------------------------------ about
const BRAND = () => (S.state && S.state.brand) || { product: "DVSynq AI", tagline: "Think. Connect. Command.", developer: "", linkedin: "" };
const openLinkedIn = guard(async () => { const url = BRAND().linkedin; try { await post("/api/open_url", { url }); } catch (e) { window.open(url, "_blank"); } });
$("#brand").onclick = () => brandAbout();
if ($("#st-about")) $("#st-about").onclick = () => brandAbout();
// the developer's name lives here only
function brandAbout() {
  const b = BRAND(), st = S.state || {};
  const m = modal(`About ${esc(b.product)}`, `<div class="devcard"><img src="/static/logo.svg" alt="DVSynq logo">
      <div style="flex:1"><div style="font-size:20px;font-weight:800">${esc(b.product)} <span class="muted" style="font-size:13px;font-weight:400">v${esc(st.version || "")}</span></div>
        <div class="muted">Terminal for Windows with sessions, tunnels, file transfer and an AI assistant that asks before every command</div></div></div>
    <table class="grid"><tr><td>Data folder</td><td><code>${esc(st.data_dir || "")}</code></td></tr>
      <tr><td>Updates</td><td><button type="button" class="btn small" id="ab-new" title="Asks GitHub once whether there is a newer version. DVSynq never looks by itself">Check now</button> <button type="button" class="btn small" id="ab-up">Releases on GitHub</button></td></tr>
      <tr><td>Installation</td><td><button type="button" class="btn small" id="ab-files" title="Is every file of the program here, and as it was built? Finds what a virus scanner took away">Check the files</button> <span class="muted" id="ab-said" role="status"></span></td></tr>
      <tr><td>Built with</td><td>xterm.js · paramiko · aiohttp · RapidOCR <button type="button" class="btn small" id="ab-lic" title="The programs inside DVSynq and their licences">Licences</button></td></tr>
      <tr><td>Developer</td><td>${esc(b.developer)} <button type="button" class="btn small" id="ab-li">LinkedIn</button></td></tr></table>`, [["Open data folder", "", () => { tool("datadir"); return false; }]]);
  $("#ab-li", m.el).onclick = openLinkedIn;
  $("#ab-up", m.el).onclick = () => runAction("updates");
  $("#ab-new", m.el).onclick = () => checkNewer();
  $("#ab-files", m.el).onclick = async () => {
    const out = $("#ab-said", m.el); out.textContent = "Checking…";
    try { const r = await api("/api/installation"); out.textContent = r.said[0].toUpperCase() + r.said.slice(1) + "."; out.style.color = r.ok ? "" : "var(--red)"; } catch (e) { out.textContent = e.message; }
  };
  $("#ab-lic", m.el).onclick = async () => {
    const t = await fetch("/api/licences").then(r => r.text()).catch(e => String(e));
    modal("Licences", `<pre class="lic">${esc(t)}</pre>`, [], { wide: true });
  };
}
/** One question to GitHub, only after a click. */
async function checkNewer() {
  toast("Asking GitHub…", "ok", "", 1500);
  const r = await api("/api/update").catch(e => ({ error: e.message }));
  if (!r.error && !r.newer) return toast(`You have the latest version (${r.mine})`, "ok");
  const page = () => { runAction("updates"); return true; };
  modal(r.error ? "No answer" : `DVSynq ${esc(r.latest)} is available`, r.error ? `<p>${esc(r.error)}</p><p class="muted">Open the page in your browser instead.</p>`
    : `<p>You have ${esc(r.mine)}. Version ${esc(r.latest)} is from ${esc(r.date)}.</p><pre class="lic">${esc(r.notes)}</pre>
      <p class="muted">Download the setup on the next page and open it. It goes over this version: your sessions and settings stay, open connections end.</p>`, [["Open the download page", "primary", page]]);
}

// ------------------------------------------------------------------ snippets panel
$("#flow-scripts").onclick = () => tool("scripts");
$("#flow-multiexec").onclick = () => mirrorKeys();
$("#flow-record").onclick = () => { if (!S.active) return toast("Open a tab first", "warn"); tabAction(S.active, S.tabs.get(S.active).info.recording ? "record_stop" : "record_start"); };

// ------------------------------------------------------------------ Kubernetes
const KUBE_READ = [["health", "Health sweep"], ["blocker", "Find the blocker"], ["certs", "Certificates"], ["nodes", "Nodes"], ["pods", "Pods"], ["notrunning", "Not running"], ["restarts", "Restarting"],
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
    $("#kube-ctx").value = $("#kube-ns").value = $("#kube-pod").value = $("#kube-deploy").value = ""; KS.auto = null;
  }
  // what is set in this terminal, until you write something else
  const v = t && kubeNow(t), c = $("#kube-ctx"), n = $("#kube-ns");
  if (v?.set && !v.old && c.value === (KS.auto?.[0] ?? "") && n.value === (KS.auto?.[1] ?? "")) { KS.auto = [v.ctx || "", v.ns || ""]; [c.value, n.value] = KS.auto; }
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
  if (body.action === "certs" && !body.namespace) { $("#kube-ns").focus(); return toast("Enter a namespace. Secrets are read one namespace at a time.", "warn"); }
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
  skeleton(out, 7, `running on ${esc(t.info.title)}`);
  let r; try { r = await post(`/api/kube/${t.id}`, body); } catch (err) { if (sequence === KS.sequence) out.innerHTML = `<p class="fail-t">${esc(err.message)}</p>`; return; }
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
  const special = r.sections ? [`health sweep: ${Object.keys(r.commands).length} read-only commands`, healthHtml] : r.action === "blocker" ? ["What holds Flux and Helm up", blockerHtml] : r.action === "certs" ? [`Certificates in the secrets of ${body.namespace}`, secretsHtml] : null;
  if (special) { KS.ctxFlag = body.context ? ` --kube-context ${body.context}` : ""; $("#kube-cmd").textContent = special[0]; out.innerHTML = special[1](r); return; }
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
  const text = l.result ? JSON.stringify(l.result, null, 1) : l.sections ? Object.entries(l.sections).map(([k, v]) => `## ${k}\n${v}`).join("\n") : (l.stdout || "") + "\n" + (l.stderr || "");
  askAgent(`Kubernetes result from ${l.tab}${l.command ? ` (\`${l.command}\`)` : l.action === "health" ? " (health sweep)" : ` (${l.action})`} — explain it, find the root cause of any problem (use k8s_logs/describe if needed) and give literal fix commands:\n\`\`\`\n${text.slice(0, 8000)}\n\`\`\``);
};

// ------------------------------------------------------------------ Health
const PS = { ok: false, last: null, busy: false };
const bar = (pct, lv) => `<div class="pbar ${lv || ""}"><i style="width:${Math.max(2, Math.min(100, pct || 0))}%"></i></div>`;
const lvOf = (v, w, c) => v == null ? "" : v >= c ? "crit" : v >= w ? "warn" : "";
async function pulseRefresh() {
  if (PS.busy) return;
  const on = [...S.tabs.values()].filter(t => t.info.status === "connected" && t.info.protocol === "ssh");
  if (on.length && !PS.ok) {                                // Health never starts by itself: say where it runs and what
    const { command } = await api("/api/pulse");
    if (!confirm(`Health runs one read-only command on ${on.length} connected host${on.length > 1 ? "s" : ""}. It is typed into these terminals, where you see it:\n\n${on.map(t => "• " + t.info.title).join("\n")}\n\nCommand:\n${command}\n\nRun it now? You will not be asked again until you restart DVSynq.`)) return;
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
  } catch (e) { $("#pulse-when").textContent = "Health check failed: " + e.message; }
  finally { PS.busy = false; }
}
const fmtUp = s => { const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60); return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`; };
$("#pulse-refresh").onclick = pulseRefresh;
$("#pulse-hosts").addEventListener("click", e => { const c = e.target.closest("[data-tab]"); if (c && S.tabs.get(c.dataset.tab)) activate(c.dataset.tab); });
function pulseInsight() {
  const bad = PS.last ? PS.last.hosts.filter(h => h.level && h.level !== "ok") : [];
  if (!bad.length) return askAgent(DIAGNOSE.hosts[3](""));
  askAgent(`The Health panel flags these hosts:\n${bad.map(h => `- ${h.title} (${h.host}): ${h.issues.join("; ")}`).join("\n")}\nFind the root cause on each host with read-only commands (top processes, largest folders on full filesystems, journal errors, failed units) and give literal fix commands.`);
}
$("#pulse-ai").onclick = pulseInsight;

// ------------------------------------------------------------------ Memory: command history (dvsynq.db)
$("#mem-tabs").addEventListener("click", e => {
  const b = e.target.closest("[data-mt]"); if (!b) return;
  $$("#mem-tabs button").forEach(x => x.classList.toggle("on", x === b));
  $("#mem-kb").hidden = b.dataset.mt !== "kb"; $("#mem-hist").hidden = b.dataset.mt !== "hist";
  if (b.dataset.mt === "hist") historyLoad();
});
let histT = 0, histSeq = 0;
async function historyLoad() {
  const seq = ++histSeq; skeletonIfEmpty($("#hist-list"), 6);
  const q = new URLSearchParams({ q: $("#hist-q").value.trim(), source: $("#hist-src").value, unique: $("#hist-uniq").checked ? "1" : "0", limit: "300" });
  const d = await api("/api/history?" + q);
  if (seq !== histSeq) return;
  $("#hist-stats").innerHTML = `${d.stats.count} commands in <code>dvsynq.db</code> · ${Object.entries(d.stats.by_source).map(([k, v]) => `${k} ${v}`).join(" · ")} <a href="#" id="hist-clear">clear</a>`;
  $("#hist-clear").onclick = guard(async ev => { ev.preventDefault(); if (await holdAsk("Delete the whole command history?")) { await post("/api/history", { action: "clear" }); historyLoad(); } });
  $("#hist-list").innerHTML = d.items.length ? d.items.map(h => `<div class="hist-row" data-c="${esc(h.command)}" title="Click: put in the command bar">
      <span class="src ${esc(h.source)}">${esc(h.source)}</span> <code data-risk>${esc(h.command)}</code>
      <div class="meta">${new Date(h.ts * 1000).toLocaleString()} · ${esc(h.session || "-")}${h.host ? " · " + esc(h.host) : ""}${h.exit_code != null ? ` · exit ${h.exit_code}` : ""}
        <span style="float:right"><button class="icon" data-h="run" title="Run in the active tab">▶</button><button class="icon" data-h="copy" title="Copy">📋</button></span></div></div>`).join("")
    : `<p class="muted">No commands yet. Everything sent from the command bar, snippets, ${aiOn() ? "Brain, " : ""}Kubernetes, Transfer and the CLI is remembered here.</p>`;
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
  if (!L.cmdbar) toggleBar("cmdbar");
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
  if (S.state) { if (S.state.config_error) toast(S.state.config_error, "warn"); return; }
  setTimeout(waitState, 100);
})();
