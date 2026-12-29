/* One window for one job. Windows that belong together have the same row of pages at the top:
   Commands: library, builder, my commands, scripts.   Text tools: workbench, filter, compare, regex, token.   MOPs: write, check, cheat sheet.
   Diagnose is one question with a place to look at. */
"use strict";

const FAMILIES = {
  commands: [["library", "Library", () => deck()], ["build", "Build a command", () => commandBuilder()], ["mine", "My commands", () => myCommands()], ["scripts", "Scripts", () => scriptsDlg()]],
  text: [["bench", "Workbench", () => textWorkbench()], ["filter", "Filter lines", () => filterDlg()], ["compare", "Compare tabs", () => compareDlg()], ["regex", "Regular expression", () => regexDlg()], ["jwt", "Token (JWT)", () => jwtDlg()]],
  mop: [["new", "Write a MOP", () => newMop()], ["check", "Check a MOP", () => mopCheck()], ["cheat", "Cheat sheet", () => newCheatsheet()]],
  checks: [["yaml", "YAML", () => yamlCheck()], ["cert", "Certificate", () => certCheck()], ["mop", "MOP", () => mopCheck()]],
};
/** Puts the row of pages on top of a window. Returns the window. */
function family(name, page, m) {
  let typed = false;
  const row = document.createElement("div"); row.className = "fam"; row.setAttribute("role", "tablist");
  row.innerHTML = FAMILIES[name].map(([id, label]) => `<button type="button" role="tab" data-fam="${id}" aria-selected="${id === page}">${esc(label)}</button>`).join("");
  row.onclick = e => {
    const b = e.target.closest("[data-fam]"); if (!b || b.dataset.fam === page) return;
    if (typed && !confirm("Leave this page? What you typed here is not saved.")) return;
    m.close(); FAMILIES[name].find(x => x[0] === b.dataset.fam)[2]();
  };
  $(".mh", m.el).after(row);
  if (["scripts", "new", "cheat"].includes(page)) { m.el.addEventListener("input", () => { typed = true; }); m.el.addEventListener("click", e => { if (e.target.closest(".mf .btn")) typed = false; }); }
  return m;
}

function commandBuilder(q = "") {
  const m = modal("⌨ Commands · Command builder", `<div class="hp-top"><input id="cb-q" type="search" placeholder="What do you want to do? For example: logs of a pod, find big files, check a port" aria-label="Search a task" spellcheck="false" autocomplete="off"></div><div class="mtab active" data-mt="build"></div>`, [], { wide: true, cls: "cmd-win" });
  const pane = $(".mtab", m.el), box = $("#cb-q", m.el);
  builderPane(pane, m.close); family("commands", "build", m);
  box.oninput = () => pane.search(box.value.trim());
  if (q) { box.value = q; box.oninput(); }
  box.focus();
}

/** A saved command: typed at the prompt without Enter. Fields to fill in have their own window with a Send button.
    Several lines cannot wait at one prompt, so they are shown first and run only after a yes. */
function useSaved(c) {
  const text = c.command.trim(), lines = text.split(/\r?\n/).filter(x => x.trim());
  if (/\{\{/.test(text)) return runSnippet(c, "active");
  if (lines.length < 2) return typeCommand(text);
  const t = curTab(); if (!t || t.info.status !== "connected") return toast("No connected terminal here", "warn");
  modal(`Run ${lines.length} commands?`, `<p><b>${esc(c.name)}</b> has several lines. They run one after the other in <b>${esc(t.info.title)}</b>${t.info.prod ? ' <b class="prod-tag">PROD</b>' : ""}.</p><pre class="out">${lines.map(l => `<code data-risk>${esc(l)}</code>`).join("\n")}</pre>`,
    [["Cancel", "", () => true], ["Run", "primary", () => { runSnippet(c, "active"); return true; }], ["Copy", "", () => { clipWrite(text); toast("Copied", "ok", "", 1000); return true; }]]);
}
function myCommands() {
  const m = modal("⌨ Commands · My commands", `<div class="row"><input id="mc-q" type="search" class="grow" placeholder="Find one of your commands" aria-label="Find one of your commands" spellcheck="false" autocomplete="off"><button type="button" class="btn" id="mc-new">+ New command</button></div><div id="mc-list"></div>`, [], { wide: true, cls: "cmd-win" });
  family("commands", "mine", m);
  const el = s => $(s, m.el);
  function draw() {
    const w = el("#mc-q").value.toLowerCase().split(/\s+/).filter(Boolean), has = s => w.every(x => s.toLowerCase().includes(x));
    const cmds = S.state.snippets.filter(s => has(s.name + " " + s.command + " " + (s.folder || ""))), macros = (S.state.macros || []).filter(x => has(x.name + " macro"));
    el("#mc-list").innerHTML = (cmds.length ? `<table class="grid"><tr><th>Name</th><th>Command</th><th></th></tr>${cmds.map(s => `<tr data-id="${esc(s.id)}"><td><b>${esc(s.name)}</b><br><span class="muted small">${esc(s.folder || "General")}</span></td><td><code data-risk>${esc(s.command)}</code></td><td class="hp-b"><button type="button" class="btn small primary" data-do="type">Type at the prompt</button> <button type="button" class="btn small" data-do="edit">Edit</button></td></tr>`).join("")}</table>` : `<p class="muted">No saved command${w.length ? " matches" : " yet. Choose Save as snippet in the library or the builder"}.</p>`)
      + (macros.length ? `<h4 class="sub">Macros (recorded typing)</h4><table class="grid">${macros.map(x => `<tr data-m="${esc(x.name)}"><td><b>${esc(x.name)}</b></td><td>${x.steps} steps</td><td class="hp-b"><button type="button" class="btn small" data-do="play">Play in this terminal</button></td></tr>`).join("")}</table>` : "");
  }
  el("#mc-q").oninput = draw;
  el("#mc-new").onclick = () => { m.close(); editSnippet({}); };
  el("#mc-list").onclick = guard(async e => {
    const r = e.target.closest("tr"), a = e.target.dataset.do; if (!a) return;
    if (a === "play") { const t = curTab(); if (!t) return toast("Open a session first", "warn"); m.close(); return tabAction(t.id, "play_macro", { name: r.dataset.m, connection: t.info.connection_id }); }
    const s = S.state.snippets.find(x => x.id === r.dataset.id); m.close();
    if (a === "edit") return editSnippet(s);
    useSaved(s);
  });
  draw(); el("#mc-q").focus();
}

// ---- mirror typing: opens Multi-tab when no terminals are checked yet
function mirrorKeys() {
  if (S.multiexec) return setMultiExec(false);
  if (selectedTabs().length < 2 && !S.multiTab) { setMultiTab(true); S.barForMirror = true; }
  setMultiExec(true);
}

// ---- Diagnose: what is wrong, and where to look
const DIAGNOSE = {
  text: ["The text I selected", "Explains it", () => !!curTab()?.term.getSelection().trim(), q => `${q}Find the cause of the problem in this output from tab "${curTab().info.title}", with evidence, and give literal fix commands:\n\`\`\`\n${curTab().term.getSelection().slice(0, 8000)}\n\`\`\``],
  screen: ["This terminal", "Reads the last 300 lines", () => !!curTab(), q => `${q}Analyze the last 300 lines of tab "${curTab().info.title}": find errors, failing pods or services, disk or network problems, find the root cause with evidence and give literal fix commands. Ask before anything that changes state.`],
  host: ["This host", "Load, memory, disk, failed services, recent errors", () => !!curTab(), q => `${q}Run a read-only health check of the host in tab "${curTab().info.title}" (load, memory, disk, failed units, recent errors in the journal), find the root cause of any problem and give literal fix commands.`],
  cluster: ["Kubernetes cluster", "Pods that restart or do not start, with their logs", () => !!curTab(), q => `${q}Which Kubernetes pods restart or do not run, and why? Use k8s_health and k8s_logs (previous container) on the active tab, find the root cause per pod with evidence, and give literal fix commands.`],
  hosts: ["All open hosts", "Compares their health", () => connectedTabs().length > 1, q => `${q}Run a read-only health check (load, memory, disk, failed units, recent errors in the journal) on every connected tab and report what is wrong, with root cause and literal fixes.`],
  tunnels: ["Tunnels", "Forwards that do not work", () => true, q => `${q}List my tunnels, diagnose any that are not running or do not work, and propose fixes.`],
  certs: ["Certificates", "Which expire within 30 days", () => !!curTab(), q => `${q}Find certificates on the active host that expire within 30 days (check /etc/pki, /etc/ssl, /etc/kubernetes/pki, /var/lib/rancher/rke2 and Kubernetes TLS secrets if kubectl works) with openssl, and list file or secret, subject and days left.`],
  trace: ["An ID in all open tabs", "Follows a request or subscriber through the logs", () => connectedTabs().length > 0, null],
};
function diagnoseDlg() {
  if (!aiOn()) return safeDiagnosis();
  const can = Object.entries(DIAGNOSE).filter(([, d]) => d[2]()), first = can[0][0];
  const m = modal("🔍 Diagnose", `<label for="dg-q">What is wrong?</label><textarea id="dg-q" rows="2" maxlength="1000" placeholder="Optional. For example: the web pods restart every few minutes since the upgrade"></textarea>
    <fieldset id="dg-where"><legend>Where should Brain look?</legend>${can.map(([k, d]) => `<label class="dg-w"><input type="radio" name="dg" value="${k}" ${k === first ? "checked" : ""}><span><b>${d[0]}</b><small>${d[1]}</small></span></label>`).join("")}</fieldset>
    <div id="dg-id" hidden><label for="dg-trace">ID or text to follow</label><input id="dg-trace" spellcheck="false" autocomplete="off"></div>
    <p class="muted small">Brain shows each command and waits for your approval. <b>Check only the text</b> runs no command: you see every masked line before anything is sent.</p>`,
    [["Check only the text", "", () => { m.close(); safeDiagnosis(); return false; }], ["Start", "primary", () => {
      const k = $("[name=dg]:checked", m.el).value, q = $("#dg-q", m.el).value.trim(), pre = q ? `Problem: ${q}\n` : "";
      if (k === "trace") { const v = $("#dg-trace", m.el).value.trim(); if (!v) { $("#dg-trace", m.el).focus(); toast("Enter the ID to follow", "warn"); return false; } askAgent(`${pre}Trace "${v}" across all connected tabs with trace_id and explain the timeline.`); }
      else askAgent(DIAGNOSE[k][3](pre));
      return true;
    }]], { cls: "dg" });
  $("#dg-where", m.el).onchange = e => { const t = e.target.value === "trace"; $("#dg-id", m.el).hidden = !t; if (t) $("#dg-trace", m.el).focus(); };
}
