/* Checks that need no AI: a YAML file before it goes to Git, the certificate of an address, and what the Kubernetes panel finds
   (health sweep, the blocker of Flux and Helm, certificates in secrets). The rules are in dvsynq/yamlcheck.py, certs.py, gitops.py and kube.py.
   Commands that change something are only typed at the prompt. */
"use strict";
const CK_MARK = { error: "✕", warn: "!", info: "i", ok: "✓" };
const ckLine = (n, text = `line ${n}`) => n ? `<button class="mc-line" data-line="${n}" title="Show it in the file">${text}</button> ` : "";
/** Drop and choose files: a button, a hidden input and the window itself. */
function ckDrop(m, take) {
  const box = $(".modal", m.el);
  box.addEventListener("dragover", e => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); e.stopPropagation(); box.classList.add("mc-drag"); } });
  box.addEventListener("dragleave", e => { if (!box.contains(e.relatedTarget)) box.classList.remove("mc-drag"); });
  box.addEventListener("drop", e => { box.classList.remove("mc-drag"); if (e.dataTransfer.files.length) { e.preventDefault(); e.stopPropagation(); take([...e.dataTransfer.files]); } });
}

// ------------------------------------------------------------------ YAML
const YV = { error: "Do not commit this yet", warn: "Look at the remarks first", ok: "No problem found" };
function yamlCheck(opt = {}) {
  const st = { files: null, old: null, results: [], open: 0, seq: 0 };
  const m = family("checks", "yaml", modal("✔ Check YAML", `<div class="mc-src">
      <div class="row"><button class="btn" id="yc-attach">📎 Attach files</button><input type="file" id="yc-file" multiple hidden accept=".yaml,.yml,.json,.txt,.tpl"><span class="grow"></span>
        <button class="btn" id="yc-oldfile" title="Attach the file as it is in Git now. DVSynq then shows what changes, and what Kubernetes refuses to change">📎 Version before…</button><input type="file" id="yc-old" multiple hidden></div>
      <div class="yc-two"><label>YAML to check<textarea id="yc-text" rows="9" spellcheck="false" placeholder="Paste it here, or drop files on this window"></textarea></label>
        <label>Version before <span class="muted">(optional, shows forbidden changes)</span><textarea id="yc-before" rows="9" spellcheck="false" placeholder="Paste the version that runs now"></textarea></label></div></div>
    <div id="yc-out"><p class="mc-hint">Broken YAML, also inside a ConfigMap, keys that are there twice, numbers that must be text, selectors that do not fit, and changes that Kubernetes refuses.<br><span class="muted">DVSynq reads the text on this PC. It runs nothing and asks no cluster.</span></p></div>`,
    [["Copy report", "", () => report(false)], ["Save report", "", () => report(true)], ["Check", "primary", () => run()]], { wide: true, cls: "mopcheck yamlcheck" }));
  const q = s => $(s, m.el), out = q("#yc-out"), foot = [...m.el.querySelectorAll(".mf button")], cur = () => st.results[st.open];
  const buttons = () => foot.slice(0, 2).forEach(b => { b.disabled = !st.results.length; });
  const names = () => { q("#yc-attach").textContent = st.files ? `📎 ${st.files.length === 1 ? st.files[0].name : st.files.length + " files"}` : "📎 Attach files"; q("#yc-oldfile").textContent = st.old ? `📎 Before: ${st.old.length === 1 ? st.old[0].name : st.old.length + " files"}` : "📎 Version before…"; };
  buttons();
  async function run() {
    const text = q("#yc-text").value, before = q("#yc-before").value, seq = ++st.seq;
    if (!st.files && !text.trim()) { toast("Attach a file or paste the YAML first", "warn"); q("#yc-text").focus(); return; }
    out.innerHTML = `<p class="mc-hint"><span class="spinner"></span> Reading…</p>`;
    try {
      const fd = new FormData();
      if (st.files) st.files.forEach(f => fd.append("file", f, encodeURIComponent(f.name))); else fd.append("file", text);
      if (st.old) st.old.forEach(f => fd.append("old", f, encodeURIComponent(f.name))); else if (before.trim()) fd.append("old", before);
      const r = await api("/api/yaml/check", { body: fd });
      if (seq !== st.seq || !m.el.isConnected) return;
      st.results = r.results; st.limit = r.limit; st.open = r.results.length > 1 ? -1 : 0; draw();
    } catch (e) { if (seq === st.seq) { st.results = []; out.innerHTML = `<p class="mc-hint fail-t">${esc(/fetch|network/i.test(e.message) && st.files ? "The file has changed or was moved. Attach it again." : e.message)}</p>`; } }
    buttons();
  }
  const tally = r => ["error", "warn", "info"].filter(l => r.count[l]).map(l => `<span class="mc-n ${l}">${CK_MARK[l]} ${r.count[l]}</span>`).join(" ") || `<span class="mc-n ok">✓</span>`;
  function draw() {
    const r = cur();
    if (!r) {
      const rank = x => x.error ? 0 : ["error", "warn", "ok"].indexOf(x.verdict);
      out.innerHTML = `<table class="mc-list"><tr><th>File</th><th>Result</th><th>Objects</th></tr>${st.results.map((x, i) => [x, i]).sort((a, b) => rank(a[0]) - rank(b[0])).map(([x, i]) => `<tr data-i="${i}" tabindex="0"><td><b>${esc(x.name)}</b></td><td>${x.error ? `<span class="fail-t">${esc(x.error)}</span>` : `${tally(x)} ${YV[x.verdict]}`}</td><td>${x.error ? "" : x.objects.length || x.docs}</td></tr>`).join("")}</table>`; return;
    }
    const back = st.results.length > 1 ? `<button class="btn small" data-back>← All ${st.results.length}</button> ` : "";
    if (r.error) { out.innerHTML = `${back}<p class="mc-hint fail-t">${esc(r.name)}: ${esc(r.error)}</p>`; return; }
    const ch = r.changes;
    out.innerHTML = `${back}<div class="mc-verdict ${r.verdict}"><b>${YV[r.verdict]}</b><span class="mc-title">${esc(r.name)}</span><span class="grow"></span>${r.count.error + r.count.warn + r.count.info ? tally(r) : ""}</div>
      ${r.findings.map(f => `<div class="mc-f ${f.level}"><span class="mc-n ${f.level}">${CK_MARK[f.level]}</span><div>${ckLine(f.line)}<b>${esc(f.title)}</b>${f.quote ? `<div><code>${esc(f.quote)}</code></div>` : ""}<div class="mc-why">${esc(f.note)}</div>${f.fix ? `<div class="mc-fix">→ ${esc(f.fix)}</div>` : ""}</div></div>`).join("")}
      ${ch ? ch.length ? `<details class="mc-cmds" open><summary>${ch.length} change${ch.length === 1 ? "" : "s"} against the version before</summary><table class="yc-ch"><tr><th></th><th>Field</th><th>Before</th><th>After</th></tr>${ch.slice(0, 300).map(c => `<tr><td>${ckLine(c.line, c.line)}</td><td><code>${esc(c.path || c.object)}</code>${c.path && r.objects.length > 1 ? `<div class="muted small">${esc(c.object)}</div>` : ""}</td><td><code class="was">${esc(c.old)}</code></td><td><code class="now">${esc(c.new)}</code></td></tr>`).join("")}</table>${ch.length > 300 ? `<p class="muted small">and ${ch.length - 300} more</p>` : ""}</details>` : `<p class="small">Nothing changes against the version before.</p>` : ""}
      ${r.objects.length ? `<p class="small muted">${r.objects.length} object${r.objects.length === 1 ? "" : "s"}: ${esc(r.objects.slice(0, 12).join(", "))}${r.objects.length > 12 ? " …" : ""}</p>` : ""}
      <details class="mc-doc"><summary>The file</summary><pre class="kbdoc"></pre></details><p class="muted small">${esc(st.limit)}</p>`;
  }
  function showLine(n) {
    const d = q(".mc-doc"), pre = $("pre", d), r = cur(), bad = new Map(r.findings.filter(f => f.line).reverse().map(f => [f.line, f.level]));
    if (!pre.childElementCount) pre.innerHTML = r.text.split(/\r\n|\r|\n/).slice(0, 20000).map((l, i) => `<span data-n="${i + 1}" class="${bad.has(i + 1) ? "mc-" + bad.get(i + 1) : ""}"><i>${i + 1}</i>${esc(l) || " "}</span>`).join("");
    if (!n) return;
    d.open = true; $$(".hl", pre).forEach(x => x.classList.remove("hl"));
    const el = $(`[data-n="${n}"]`, pre); if (el) { el.classList.add("hl"); el.scrollIntoView({ block: "center" }); }
  }
  async function report(save) {
    const r = await post("/api/yaml/report", { results: (st.open < 0 ? st.results : [cur()]).map(x => ({ ...x, text: "" })), save });
    if (save) toast("Saved " + r.files.join(", "), "ok"); else { clipWrite(r.text); toast("Report copied", "ok", "", 1500); }
  }
  const files = list => { if (list.length) { st.files = [...list]; names(); run(); } };
  q("#yc-attach").onclick = () => q("#yc-file").click(); q("#yc-oldfile").onclick = () => q("#yc-old").click();
  q("#yc-file").onchange = e => { files(e.target.files); e.target.value = ""; };
  q("#yc-old").onchange = e => { if (e.target.files.length) { st.old = [...e.target.files]; names(); if (st.files || q("#yc-text").value.trim()) run(); } e.target.value = ""; };
  q("#yc-text").oninput = () => { st.files = null; names(); }; q("#yc-before").oninput = () => { st.old = null; names(); };
  ckDrop(m, files);
  out.addEventListener("click", e => {
    const t = e.target.closest("[data-line],[data-back],[data-i]"); if (!t) return;
    if (t.dataset.line) showLine(+t.dataset.line); else if (t.dataset.back !== undefined) { st.open = -1; draw(); } else { st.open = +t.dataset.i; draw(); }
  });
  out.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.dataset.i) { st.open = +e.target.dataset.i; draw(); } });
  out.addEventListener("toggle", e => { if (e.target.classList.contains("mc-doc") && e.target.open) showLine(0); }, true);
  if (opt.text) { q("#yc-text").value = opt.text; run(); } else q("#yc-text").focus();
  return m;
}

// ------------------------------------------------------------------ certificate of an address
function certCheck(opt = {}) {
  const hosts = [...S.tabs.values()].filter(t => t.info.status === "connected" && t.info.protocol !== "serial"), here = curTab();
  const m = family("checks", "cert", modal("🔏 Check a certificate", `<div class="form"><label>Address</label><input id="ct-a" placeholder="shop.example.net  or  192.0.2.10:8443" spellcheck="false">
      <label>Host name</label><input id="ct-n" placeholder="only if the address is an IP or a load balancer" spellcheck="false" title="The name that is asked for (SNI) and that must be in the certificate">
      <label>Look from</label><select id="ct-v"><option value="">This PC</option>${hosts.map(t => `<option value="${esc(t.id)}">${esc(t.info.title)} (runs openssl there)</option>`).join("")}</select></div>
    <div id="ct-out"><p class="mc-hint">Expiry, names, and whether the chain is complete and trusted.<br><span class="muted">For the secrets of a namespace use View → Kubernetes → Certificates.</span></p></div>`,
    [["Check", "primary", () => { run(); }]], { wide: true, cls: "mopcheck" }));
  const q = s => $(s, m.el), out = q("#ct-out"); let seq = 0;
  if (here && hosts.includes(here)) q("#ct-v").value = opt.via ?? "";
  const run = async () => {
    const n = ++seq, a = q("#ct-a").value.trim(), v = q("#ct-v").value; if (!a) { q("#ct-a").focus(); return; }
    out.innerHTML = `<p class="mc-hint"><span class="spinner"></span> Asking ${esc(a)}…</p>`;
    let r; try { r = await post("/api/cert", { address: a, name: q("#ct-n").value.trim(), tab: v, connection: v ? S.tabs.get(v)?.info.connection_id : "" }); } catch (e) { if (n === seq) out.innerHTML = `<p class="mc-hint fail-t">${esc(e.message)}</p>`; return; }
    if (n !== seq || !m.el.isConnected) return;
    out.innerHTML = `<div class="mc-verdict ${r.level}"><b>${{ error: "There is a problem", warn: "Look at this", ok: "No problem found" }[r.level]}</b><span class="mc-title">${esc(r.address)}, seen from ${esc(r.where)}</span></div>
      ${r.findings.map(f => `<div class="mc-f ${f.level}"><span class="mc-n ${f.level}">${CK_MARK[f.level]}</span><div><b>${esc(f.text)}</b>${f.fix ? `<div class="mc-fix">→ ${esc(f.fix)}</div>` : ""}</div></div>`).join("")}
      <table class="mc-list ct-chain"><tr><th>Certificate</th><th>Valid until</th><th>Signed by</th></tr>${r.chain.map((c, i) => `<tr><td><b>${esc(c.subject)}</b>${c.names.length ? `<div class="muted small">${esc(c.names.slice(0, 12).join(", "))}${c.names.length > 12 ? " …" : ""}</div>` : i ? "" : `<div class="muted small">no list of names</div>`}</td><td><span class="mc-n ${c.level}">${esc(c.life)}</span><div class="muted small">${esc(new Date(c.until).toLocaleString())}</div></td><td>${esc(c.self ? "itself (root)" : c.issuer)}<div class="muted small">${esc(c.key)}</div></td></tr>`).join("")}</table>
      <details><summary class="small">Serial number and fingerprint</summary>${r.chain.map(c => `<p class="small"><b>${esc(c.subject)}</b><br><code>${esc(c.serial)}</code><br><code>SHA-256 ${esc(c.sha256)}</code></p>`).join("")}</details>`;
  };
  m.el.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); run(); } });
  if (opt.address) { q("#ct-a").value = opt.address; run(); }
  q("#ct-a").focus();
  return m;
}

// ------------------------------------------------------------------ results in the Kubernetes panel
const ckUnread = (u, labels = {}) => Object.keys(u || {}).length ? `<div class="kb-un"><b>Not checked</b>${Object.entries(u).map(([k, why]) => `<div>${esc(labels[k] || k)}: ${esc(why)}</div>`).join("")}</div>` : "";
const ckCmds = c => `<details class="kb-cmds"><summary>${Object.keys(c).length} commands, they only read</summary>${Object.values(c).map(x => `<code>${esc(x)}</code>`).join("")}</details>`;
function healthHtml(r) {
  const s = r.summary, L = r.labels || {}, u = s.unread || {}, pill = (k, n, text, bad = "crit") => k in u ? `<span class="pill unk" title="${esc(u[k])}">${text} ?</span>` : `<span class="pill ${n ? bad : "ok"}">${text} ${n}</span>`;
  const flux = "flux_helmreleases" in u ? "flux_helmreleases" : "flux_kustomizations";
  return `<div class="kube-sum">${"nodes" in u ? pill("nodes", 0, "nodes") : `<span class="pill ${s.nodes_not_ready ? "crit" : "ok"}">nodes ${s.nodes}${s.nodes_not_ready ? ` · ${s.nodes_not_ready} NotReady` : ""}</span>`}
    ${pill("not_running_pods", s.not_running, "not ready")}${pill("high_restarts", s.high_restarts, "restarts&gt;3", "warn")}${pill("warning_events", s.warnings, "warning events", "warn")}${pill("pvc_not_bound", s.volumes, "volumes", "warn")}${pill("helm_failed", s.helm, "Helm")}${pill(flux, s.flux, "Flux")}</div>
    ${ckUnread(u, L)}${s.flux ? `<p><button class="btn small primary" data-blk>Find the blocker</button></p>` : ""}`
    + Object.entries(r.sections).map(([k, v]) => `<h5 title="${esc(r.commands[k])}">${esc(L[k] || k.replace(/_/g, " "))}</h5><pre>${esc(v)}</pre>`).join("");
}
const STATE = { failed: ["crit", "failed"], suspended: ["warn", "suspended"], working: ["warn", "in progress"], unknown: ["warn", "not started"] };
function blockerHtml(r) {
  const x = r.result, none = !x.blockers.length && !x.helm.length, denied = Object.values(x.unread).some(w => !/not installed in this cluster/.test(w));
  const head = none ? x.total ? `<p class="ok-t"><b>Nothing holds up Flux${"helm" in x.unread ? "" : " or Helm"}.</b> ${x.ready} of ${x.total} objects are ready.</p>` : denied ? `<p class="warn-t"><b>No answer.</b> See what was not checked.</p>` : x.flux ? `<p>No Flux objects here, and no failed Helm release.</p>` : `<p>Flux is not installed in this cluster${"helm" in x.unread ? "" : ", and no Helm release has failed"}.</p>`
    : `<p><b>${x.blockers.length + x.helm.length === 1 ? "This one is" : `These ${x.blockers.length + x.helm.length} are`} at the start.</b>${x.waiting ? ` ${x.waiting} other${x.waiting === 1 ? " waits" : "s wait"} for ${x.blockers.length === 1 ? "it" : "them"} and should follow by ${x.waiting === 1 ? "itself" : "themselves"}.` : ""}</p>`;
  return head + x.blockers.map(b => `<div class="kb-card ${STATE[b.state][0]}"><div class="kb-h"><b>${esc(b.kind)} ${esc(b.name)}</b> <span class="pill ${STATE[b.state][0]}">${STATE[b.state][1]}${b.age ? " for " + esc(b.age) : ""}</span></div><div class="muted small">${esc(b.ns)}${b.reason ? " · " + esc(b.reason) : ""}</div>
      <p>${esc(b.cause)}</p>${b.notes.map(n => `<p class="warn-t small">${esc(n)}</p>`).join("")}
      ${b.holds.length ? `<div class="small"><b>Holds up ${b.holds.length}:</b> ${esc(b.holds.slice(0, 15).map(h => h.name).join(", "))}${b.holds.length > 15 ? " …" : ""}</div>` : ""}
      ${b.message ? `<details><summary class="small">What Flux says</summary><pre>${esc(b.message)}</pre></details>` : ""}
      <div class="kb-steps">${b.steps.map(c => ckStep(c)).join("")}</div></div>`).join("")
    + x.helm.map(h => `<div class="kb-card crit"><div class="kb-h"><b>Helm release ${esc(h.name)}</b> <span class="pill crit">${esc(h.status)}</span></div><div class="muted small">${esc(h.ns)} · revision ${esc(h.revision)}</div><p>${/pending/.test(h.status) ? "A Helm run was cut off and left a lock. Look at the history, then roll back to the last revision that was deployed." : "The last upgrade or installation failed."}</p><div class="kb-steps">${ckStep(`helm${KS.ctxFlag || ""} -n ${h.ns} history ${h.name}`)}</div></div>`).join("")
    + (x.suspended.length ? `<p class="small muted">Suspended, but ready: ${esc(x.suspended.map(s => s.name).join(", "))}</p>` : "")
    + (x.pods.length ? `<h5>Pods not running or not ready</h5><pre>${esc(x.pods.join("\n"))}</pre>` : "") + ckUnread(x.unread, { helm: "Helm releases", pods: "Pods", sources: "Sources", kustomizations: "Kustomizations", helmreleases: "HelmReleases" }) + ckCmds(r.commands);
}
const ckStep = c => `<div class="kb-step"><code data-risk>${esc(c)}</code><button class="btn small" data-type="${esc(c)}" title="Typed at the prompt. You press Enter">type</button><button class="btn small" data-copy="${esc(c)}">copy</button></div>`;
function secretsHtml(r) {
  const x = r.result, bad = x.certs.filter(c => c.level !== "ok"), good = x.certs.filter(c => c.level === "ok");
  const row = c => `<tr><td><b>${esc(c.secret)}</b> <span class="muted small">${esc(c.key)}</span><div class="muted small">${esc(c.subject)}</div></td><td><span class="mc-n ${c.level}">${esc(c.life || "?")}</span>${c.until ? `<div class="muted small">${esc(new Date(c.until).toLocaleDateString())}</div>` : ""}</td>
    <td class="small">${c.findings.filter(f => f.text.toLowerCase() !== c.life).map(f => `<div class="${f.level === "error" ? "fail-t" : "warn-t"}">${esc(f.text)}</div>`).join("")}${c.uses.length ? `<div class="muted">${esc(c.uses.map(u => u.host).join(", "))}</div>` : ""}</td></tr>`;
  const table = l => `<table class="mc-list"><tr><th>Secret</th><th>Life</th><th>Remarks</th></tr>${l.map(row).join("")}</table>`;
  return `<p><b>${bad.length || x.missing.length ? `${bad.length + x.missing.length} need${bad.length + x.missing.length === 1 ? "s" : ""} a look` : x.certs.length ? "No certificate needs a look" : Object.keys(x.unread).length ? "No answer" : "No certificates in the secrets of this namespace"}</b>${x.certs.length ? `, ${x.certs.length} read` : ""}</p>`
    + x.missing.map(u => `<p class="fail-t">${esc(u.kind)} ${esc(u.name)} uses the secret <b>${esc(u.secret)}</b> for ${esc(u.host)}, but it has no certificate or does not exist</p>`).join("") + (bad.length ? table(bad) : "") + (good.length ? `<details${bad.length ? "" : " open"}><summary>${good.length} without remarks</summary>${table(good)}</details>` : "") + ckUnread(x.unread, { secrets: "Secrets", ingresses: "Ingresses", proxies: "HTTPProxies" }) + ckCmds(r.commands)
    + `<p class="muted small">Only names and dates are read out of the certificates. No key is shown.</p>`;
}
$("#kube-out").addEventListener("click", e => {
  const b = e.target.closest("[data-type],[data-copy],[data-blk]"); if (!b) return;
  if (b.dataset.type) typeCommand(b.dataset.type); else if (b.dataset.copy) { clipWrite(b.dataset.copy); toast("Copied", "ok", "", 1000); } else $('#kube-acts [data-ka="blocker"]').click();
});
