/* Command builder: choose a program and a task, fill in options, get the finished command. A tab of the Help window (help.js).
   A task is a list of pieces in the order of the command: text, or an option made with F (field), C (choice) or K (check mark).
   Every value is quoted for the shell. The builder only types at the prompt; colour and explanation come from DVSynq's own rules. */
"use strict";
const F = (tpl, label, eg = "", o = {}) => ({ type: "field", tpl, label, eg, ...o });          // o: need, def, kinds (names on the screen that fit), id, raw
const C = (tpl, label, choices, o = {}) => ({ type: "choice", tpl, label, choices, ...o });    // a choice is "value" or ["value", "text"]
const K = (tpl, label, o = {}) => ({ type: "check", tpl, label, ...o });                        // o: on, over (id of a piece it replaces)
const need = { need: true };
const KC = F("--context {}", "Context", "london-k8s", { kinds: ["context"] }), KN = F("-n {}", "Namespace", "shop", { kinds: ["namespace"], id: "ns" }), KA = K("-A", "All namespaces", { over: "ns" });
const KPOD = F("{}", "Pod", "web-5b8d7f9c46-hx6rp", { need: true, kinds: ["pod"] }), KCON = F("-c {}", "Container", "app"), OUT = [["wide", "wide: more columns"], "yaml", "json", ["name", "name: only the names"]];
const BUILD = [
  ["kubectl", [
    ["Show resources", ["kubectl", KC, "get", C("{}", "Kind", ["pods", "deployments", "statefulsets", "daemonsets", "services", "ingresses", "nodes", "configmaps", "secrets", "pvc", "jobs", "cronjobs", "events", "all"], need), F("{}", "Name", "all of them", { kinds: ["pod", "deployment", "service", "node"] }), KN, KA,
      F("-l {}", "Label", "app=web"), F("--field-selector {}", "Field", "status.phase=Failed"), F("--sort-by={}", "Sort by", ".metadata.creationTimestamp"), C("-o {}", "Output", OUT), K("--show-labels", "Show labels"), K("-w", "Keep watching")]],
    ["Describe a resource", ["kubectl", KC, "describe", C("{}", "Kind", ["pod", "deployment", "service", "node", "ingress", "pvc", "job", "statefulset"], need), F("{}", "Name", "web", { need: true, kinds: ["pod", "deployment", "service", "node"] }), KN]],
    ["Logs of a pod", ["kubectl", KC, KN, "logs", KPOD, KCON, K("--all-containers", "All containers"), K("--previous", "Before the last restart"), F("--tail={}", "Last lines", "", { def: "200" }), F("--since={}", "Since", "15m, 2h"), K("--timestamps", "With time"), K("-f", "Follow")]],
    ["Logs of several pods", ["kubectl", KC, KN, "logs", F("-l {}", "Label", "app=web", need), K("--all-containers", "All containers", { on: true }), K("--prefix", "Name of the pod in every line", { on: true }), F("--tail={}", "Last lines of each", "", { def: "50" }), F("--since={}", "Since", "15m, 2h"), K("-f", "Follow")]],
    ["Run something in a pod", ["kubectl", KC, KN, "exec", K("-it", "Interactive", { on: true }), KPOD, KCON, "--", F("{}", "Command", "ls -l /", { need: true, def: "sh", raw: true })]],
    ["Forward a port", ["kubectl", KC, KN, "port-forward", F("{}", "Pod or service", "svc/web", { need: true, kinds: ["pod"] }), F("{}", "Port here : port there", "8080:80", need), F("--address {}", "Listen on", "127.0.0.1")]],
    ["Events", ["kubectl", KC, "get events", KN, KA, C("--field-selector type={}", "Type", ["Warning", "Normal"]), K("--sort-by=.lastTimestamp", "Newest last", { on: true })]],
    ["Load of pods or nodes", ["kubectl", KC, "top", C("{}", "Of", ["pods", "nodes"], need), KN, KA, C("--sort-by={}", "Sort by", ["cpu", "memory"]), K("--containers", "Each container (pods)")]],
    ["Rollout", ["kubectl", KC, KN, "rollout", C("{}", "Do", ["status", "history", "restart", "undo", "pause", "resume"], need), C("{}/", "Kind", ["deployment", "statefulset", "daemonset"], { need: true, glue: true }), F("{}", "Name", "web", { need: true, kinds: ["deployment"] })]],
    ["Scale", ["kubectl", KC, KN, "scale", C("{}/", "Kind", ["deployment", "statefulset"], { need: true, glue: true }), F("{}", "Name", "web", { need: true, kinds: ["deployment"] }), F("--replicas={}", "Replicas", "3", need)]],
    ["Compare a file with the cluster", ["kubectl", KC, KN, "diff", F("-f {}", "File or folder", "web.yaml", { need: true, kinds: ["path"] })]],
    ["Apply a file", ["kubectl", KC, KN, "apply", F("-f {}", "File or folder", "web.yaml", { need: true, kinds: ["path"] }), C("--dry-run={}", "Only test", ["server", "client"], { def: "server" })]],
    ["Delete a resource", ["kubectl", KC, KN, "delete", C("{}", "Kind", ["pod", "job", "deployment", "service", "configmap", "secret", "pvc"], need), F("{}", "Name", "web-5b8d7f9c46-hx6rp", { need: true, kinds: ["pod", "deployment", "service"] }), C("--dry-run={}", "Only test", ["server", "client"], { def: "server" })]],
  ]],
  ["helm", [
    ["List releases", ["helm list", F("-n {}", "Namespace", "shop", { kinds: ["namespace"], id: "ns" }), KA, K("--failed", "Only failed"), K("--pending", "Only pending"), C("-o {}", "Output", ["json", "yaml"])]],
    ["Look at a release", ["helm", C("{}", "Show", [["status", "status"], ["history", "history"], ["get values", "values that were set"], ["get manifest", "manifest"], ["get notes", "notes"]], { need: true, raw: true }), F("{}", "Release", "web", { need: true, kinds: ["release"] }), KN]],
    ["Upgrade or install", ["helm upgrade", K("--install", "Install when it is missing", { on: true }), F("{}", "Release", "web", { need: true, kinds: ["release"] }), F("{}", "Chart", "./chart or repo/web", { need: true, kinds: ["path"] }), KN, F("-f {}", "Values file", "values.yaml"), F("--version {}", "Version of the chart", "1.2.3"), F("--set {}", "One value", "image.tag=1.2"), K("--dry-run", "Only test", { on: true }), K("--atomic", "Go back if it fails"), F("--timeout {}", "Wait at most", "10m")]],
    ["Roll back", ["helm rollback", F("{}", "Release", "web", { need: true, kinds: ["release"] }), F("{}", "Revision", "the one before"), KN, K("--dry-run", "Only test", { on: true })]],
  ]],
  ["docker", [
    ["List containers", ["docker ps", K("-a", "Also stopped ones"), F("--filter {}", "Filter", "status=exited"), K("-s", "Size"), K("--no-trunc", "Do not shorten")]],
    ["Logs", ["docker logs", F("--tail {}", "Last lines", "", { def: "100" }), F("--since {}", "Since", "15m"), K("-t", "With time"), K("-f", "Follow"), F("{}", "Container", "web", { need: true, kinds: ["container"] })]],
    ["Run something in a container", ["docker exec", K("-it", "Interactive", { on: true }), F("-u {}", "As user", "root"), F("{}", "Container", "web", { need: true, kinds: ["container"] }), F("{}", "Command", "ls -l /", { need: true, def: "sh", raw: true })]],
    ["Start a container", ["docker run", K("--rm", "Remove it when it ends", { on: true }), K("-it", "Interactive"), K("-d", "In the background"), F("--name {}", "Name", "web"), F("-p {}", "Port here : port there", "8080:80"), F("-v {}", "Folder here : folder there", "/srv/data:/data"), F("-e {}", "Variable", "LEVEL=debug"), F("{}", "Image", "registry.example.net/web:1.2", { need: true, kinds: ["image"] }), F("{}", "Command", "", { raw: true })]],
  ]],
  ["Files", [
    ["Find files", ["find", F("{}", "In folder", "/var/log", { need: true, def: ".", kinds: ["path"] }), K("-xdev", "Stay on this disk"), F("-maxdepth {}", "Folders deep", "3"), C("-type {}", "Type", [["f", "files"], ["d", "folders"], ["l", "links"]]), F("-iname {}", "Name (* for anything)", "*.log"), F("-size {}", "Size", "+100M, -1k"), F("-mtime {}", "Changed, in days", "-1 = last day, +30 = older"), F("-mmin {}", "Changed, in minutes", "-60"), F("-user {}", "Owner", "nginx"), K("-ls", "With size and date")]],
    ["Search text in files", ["grep", K("-r", "Also in subfolders", { on: true }), K("-n", "Line numbers", { on: true }), K("-i", "Ignore upper and lower case"), K("-E", "Regular expression", { on: true }), K("-w", "Whole words"), K("-v", "Lines without the text"), K("-l", "Only names of files"), K("-c", "Only count"), F("-C {}", "Lines around it", "3"), F("--include={}", "Only files named", "*.yaml"), F("-e {}", "Text", "error|timeout", need), F("{}", "File or folder", "/var/log", { need: true, def: ".", kinds: ["path"] })]],
    ["Columns of a file", ["awk", F("-F {}", "Separator", "spaces", {}), F("'{print {}}'", "Columns", "1, 3", { need: true, def: "1", columns: true }), F("{}", "File", "/var/log/app.log", { need: true, kinds: ["path"] })]],
    ["Replace text in a file", ["sed", K("-i.bak", "Change the file, keep a copy as .bak"), F("{}", "Search", "old", { need: true, sed: true }), F("{}", "Replace with", "new", { need: true, sedTo: true }), F("{}", "File", "app.conf", { need: true, kinds: ["path"] })]],
    ["Space used", ["du -h", K("-x", "Stay on this disk", { on: true }), F("--max-depth={}", "Folders deep", "", { def: "1" }), F("{}", "Folder", "/var", { need: true, def: ".", kinds: ["path"] })]],
    ["Rights of a file", ["chmod", K("-R", "Also everything inside"), C("{}", "Rights", [["644", "644: owner writes, all read"], ["600", "600: only the owner"], ["755", "755: owner writes, all run"], ["750", "750: owner writes, group runs"], ["700", "700: only the owner, runs"], ["u+x", "u+x: owner may run it"], ["g+w", "g+w: group may write"]], need), F("{}", "File or folder", "deploy.sh", { need: true, kinds: ["path"] })]],
    ["Pack a folder", ["tar -czf", F("{}", "Archive", "backup.tar.gz", need), F("--exclude={}", "Leave out", "*.log"), F("-C {}", "Start in folder", "/srv"), F("{}", "Folder or file", "app", { need: true, kinds: ["path"] })]],
    ["Look into or unpack an archive", ["tar", C("{}", "Do", [["-tzf", "list"], ["-xzf", "unpack"]], need), F("{}", "Archive", "backup.tar.gz", need), F("-C {}", "Unpack into", "/tmp/restore")]],
    ["Copy to or from another host", ["rsync -avz", K("--dry-run", "Only test", { on: true }), K("--progress", "Show progress"), K("--delete", "Delete what is not at the source"), F("--exclude={}", "Leave out", "*.log"), F("{}", "From", "/srv/app/", { need: true, kinds: ["path"] }), F("{}", "To", "ops@web-02:/srv/app/", { need: true, kinds: ["path"] })]],
  ]],
  ["Services and logs", [
    ["Log of a service", ["journalctl", F("-u {}", "Service", "nginx.service", { kinds: ["unit"] }), F("--since {}", "Since", "1 hour ago, 2026-01-31 08:00"), F("--until {}", "Until", "10 min ago"), C("-p {}", "At least", [["err", "errors"], ["warning", "warnings"], "info"]), F("-n {}", "Last lines", "", { def: "200" }), F("-g {}", "With text", "timeout"), K("-b", "Only since the last start"), K("--no-pager", "Print at once", { on: true }), K("-f", "Follow")]],
    ["Control a service", [K("sudo", "As root", { on: true }), "systemctl", C("{}", "Do", ["status", "start", "restart", "reload", "stop", "enable", "disable", "is-active", "cat"], need), K("--now", "At once too (enable, disable)"), F("{}", "Service", "nginx.service", { need: true, kinds: ["unit"] })]],
    ["Processes", ["ps", C("{}", "Show", [["aux", "all, with load"], ["-ef", "all, with parent"]], need), C("--sort=-{}", "Highest first", [["%cpu", "CPU"], ["%mem", "memory"]])]],
    ["Ports and connections", [K("sudo", "As root, to see all programs"), "ss", K("-l", "Only listening", { on: true }), K("-t", "TCP", { on: true }), K("-u", "UDP"), K("-n", "Numbers, not names", { on: true }), K("-p", "With program", { on: true }), F("'sport = :{}'", "Port here", "443", { kinds: ["port"], number: true })]],
  ]],
  ["Network", [
    ["Web request", ["curl", K("-s", "No progress bar", { on: true }), K("-i", "Show headers"), K("-L", "Follow redirects"), K("-k", "Accept any certificate"), K("-v", "Show every step"), C("-X {}", "Method", ["GET", "POST", "PUT", "PATCH", "DELETE"]), F("-H {}", "Header", "Accept: application/json"), F("-d {}", "Data", '{"name":"web"}'), F("-m {}", "Wait at most (seconds)", "10"), F("--resolve {}", "Force an address", "web.example.net:443:192.0.2.10"), F("-o {}", "Save as", "page.html"), F("{}", "Address", "https://example.net", { need: true, kinds: ["url"] })]],
    ["Is a port open", ["nc -zv", F("-w {}", "Wait (seconds)", "", { def: "3" }), F("{}", "Host", "192.0.2.10", { need: true, kinds: ["ip", "host"] }), F("{}", "Port or range", "443", { need: true, kinds: ["port"] })]],
    ["Look up a name", ["dig", F("@{}", "Ask this server", "192.0.2.53"), F("{}", "Name", "example.net", { need: true, kinds: ["host"] }), C("{}", "Type", ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "PTR"]), K("+short", "Only the answer", { on: true }), K("+trace", "Every step")]],
    ["Capture traffic", [K("sudo", "As root", { on: true }), "tcpdump -nn", F("-i {}", "Interface", "", { def: "any" }), F("-c {}", "Stop after packets", "", { def: "100" }), F("-w {}", "Into a file", "capture.pcap"), F("host {}", "Host", "192.0.2.10", { kinds: ["ip"], and: true }), F("port {}", "Port", "443", { kinds: ["port"], and: true }), C("{}", "Only", ["tcp", "udp", "icmp"], { and: true })]],
    ["Certificate of a server", ["openssl s_client", F("-connect {}", "Host and port", "example.net:443", need), F("-servername {}", "Name (SNI)", "example.net", { kinds: ["host"] }), "</dev/null 2>/dev/null | openssl x509 -noout", K("-subject", "Subject", { on: true }), K("-issuer", "Issuer", { on: true }), K("-dates", "Valid from and to", { on: true }), K("-ext subjectAltName", "All names")]],
    ["SSH with a tunnel", ["ssh", F("-p {}", "Port", "22"), F("-i {}", "Key file", "~/.ssh/id_ed25519"), F("-J {}", "Through host", "ops@bastion.example.net"), F("-L {}", "Local forward", "8443:10.0.0.5:443"), F("-D {}", "SOCKS port", "1080"), K("-N", "No shell, only the tunnel"), F("{}", "User and host", "ops@web-01", need)]],
  ]],
  ["Git and data", [
    ["History", ["git log", K("--oneline", "One line each", { on: true }), K("--graph", "Graph"), F("-n {}", "How many", "", { def: "20" }), F("--author={}", "Author", "name"), F("--since={}", "Since", "2 weeks ago"), F("-S {}", "Text that was added or removed", "timeout"), K("--stat", "Files that changed"), F("-- {}", "Only this file", "deploy/web.yaml", { kinds: ["path"] })]],
    ["Differences", ["git diff", K("--staged", "What will be committed"), K("--stat", "Only names and numbers"), F("{}", "From", "main"), F("{}", "To", "HEAD"), F("-- {}", "Only this file", "deploy/web.yaml", { kinds: ["path"] })]],
    ["Read JSON", ["jq", K("-r", "Text without quotes", { on: true }), K("-c", "One line each"), F("{}", "Filter", ".items[].metadata.name", { need: true, def: "." }), F("{}", "File", "pods.json", { need: true, kinds: ["path"] })]],
  ]],
];
// after every command: | …
const BUILD_THEN = [F("| grep -iE {}", "Only lines with", "error|failed"), F("| grep -viE {}", "Leave out lines with", "debug"), C("| {}", "Sort", [["sort", "by text"], ["sort -h", "by size"], ["sort -rn", "highest number first"], ["sort | uniq -c | sort -rn", "count equal lines"]], { raw: true }), F("| head -n {}", "First lines", "20", { number: true }), F("| tail -n {}", "Last lines", "20", { number: true }), K("| wc -l", "Count the lines"), F("| tee {}", "Also into a file", "result.txt")];
/** A path keeps ~/ at its start and its wildcards; everything else in it is text for the shell. */
const pathQuote = v => { const home = /^~\//.test(v) ? "~/" : ""; return home + v.slice(home.length).split(/([*?]+)/).map((x, i) => i % 2 || !x ? x : shellQuote(x)).join(""); };
const buildParts = task => task[1].filter(p => typeof p === "object");

/** The command for the values. vals: one per option of the task and then of BUILD_THEN. */
function buildCommand(task, vals) {
  const parts = [...buildParts(task), ...BUILD_THEN], v = parts.map((p, i) => p.type === "check" ? !!vals[i] : String(vals[i] ?? "").replace(/[\x00-\x1f\x7f]+/g, " ").trim());
  const over = new Set(parts.filter((p, i) => p.over && v[i]).map(p => p.over)); let out = "", n = 0, glue = false, sed = null, and = 0;
  const add = s => { if (!s) return; out += (out && !glue ? " " : "") + s; glue = false; };
  for (const p of [...task[1], ...BUILD_THEN]) {
    if (typeof p === "string") { add(p); continue; }
    const x = v[n++]; if (over.has(p.id)) continue;
    if (p.type === "check") { if (x) add(p.tpl); continue; }
    if (!x && !p.need) continue;
    let q = !x ? `<${p.label.toLowerCase()}>` : p.raw || p.type === "choice" ? x : (p.kinds || []).includes("path") ? pathQuote(x) : shellQuote(x);
    if (x && p.number && !(q = x.replace(/[^\d]/g, ""))) continue;
    if (x && p.columns) q = x.split(/[^\d]+/).filter(Boolean).map(c => "$" + c).join(", ") || "$0";
    if (p.sed) { sed = x; continue; }
    if (p.sedTo) { const e = s => s.replace(/[\\/&]/g, "\\$&"); q = sed && x ? "'" + `s/${sed.replace(/\//g, "\\/")}/${e(x)}/g`.replace(/'/g, "'\\''") + "'" : `'s/${esc2(sed) || "<search>"}/${esc2(x) || "<replace with>"}/g'`; }
    add((p.and && and++ ? "and " : "") + p.tpl.replace("{}", () => q)); if (p.glue) glue = true;
  }
  return out;
}
const esc2 = s => (s || "").replace(/['\\/&]/g, "");

/** Draws the builder into a pane of the Help window. close() closes the window. */
function builderPane(pane, close) {
  const t = S.tabs.get(S.active), seen = t ? harvest(t) : {}, all = BUILD.flatMap(([g, tasks]) => tasks.map(x => ({ g, x })));
  pane.classList.add("bd");
  pane.innerHTML = `<div class="bd-list">${BUILD.map(([g, tasks]) => `<section><h3>${esc(g)}</h3><table class="grid">${tasks.map(x => `<tr data-b="${all.findIndex(y => y.x === x)}" tabindex="0" role="button"><td>${esc(x[0])}<span hidden>${esc(x[1].map(p => p.label || p).join(" "))}</span></td></tr>`).join("")}</table></section>`).join("")}</div>
    <div class="bd-form"><h2></h2><div class="bd-out"><pre class="out" aria-live="polite"></pre><div class="row wrap"><span class="bd-risk"></span><span class="grow"></span><button type="button" class="btn" data-do="reset">Reset</button><button type="button" class="btn" data-do="snip">Save as snippet</button><button type="button" class="btn" data-do="copy">Copy</button><button type="button" class="btn primary" data-do="type">Type at the prompt</button></div><ol class="bd-steps small muted"></ol></div><div class="bd-opts"></div></div>`;
  let cur = all[0], parts = [], run = 0;
  const q = s => $(s, pane), vals = () => { const v = []; $$("[data-o]", pane).forEach(i => { v[+i.dataset.o] = i.type === "checkbox" ? i.checked : i.value; }); return v; };      // drawn in groups, but numbered in the order of the command
  const field = (p, i) => {
    if (p.type === "check") return `<label class="chk"><input type="checkbox" data-o="${i}" ${p.on ? "checked" : ""}> ${esc(p.label)} <code>${esc(p.tpl)}</code></label>`;
    if (p.type === "choice") return `<label class="bd-f"><span>${esc(p.label)}</span><select data-o="${i}">${p.need ? "" : `<option value=""></option>`}${p.choices.map(c => `<option value="${esc(Array.isArray(c) ? c[0] : c)}" ${p.def && p.def === (Array.isArray(c) ? c[0] : c) ? "selected" : ""}>${esc(Array.isArray(c) ? c[1] : c)}</option>`).join("")}</select></label>`;
    const opts = [...new Set((p.kinds || []).flatMap(k => seen[k] || []))].slice(0, 40), v = p.def ?? (p.id === "ns" ? t?.kube?.ns || "" : p === KC && t?.kube?.flag ? t.kube.ctx : "");
    return `<label class="bd-f"><span>${esc(p.label)}${p.need ? " *" : ""}</span><input data-o="${i}" value="${esc(v)}" placeholder="${esc(p.eg)}" list="bd-l${i}" spellcheck="false" autocomplete="off"><datalist id="bd-l${i}">${opts.map(o => `<option value="${esc(o)}">`).join("")}</datalist></label>`;
  };
  async function preview() {
    const c = buildCommand(cur.x, vals()), me = ++run; q("pre").textContent = c;
    let r; try { r = await post("/api/classify", { command: c.replace(/<[a-z][a-z0-9 ,:()]*>/g, "x"), explain: true }); } catch (e) { return; }
    if (me !== run || !pane.isConnected) return;
    q(".bd-risk").innerHTML = riskTag(r.risk) + (t?.info.prod && riskOf(r.risk) === "danger" ? ' <b class="prod-tag">PROD</b>' : "");
    q(".bd-steps").innerHTML = (r.steps || []).map(s => `<li><code>${esc(s.cmd)}</code> ${esc(s.text)}</li>`).join("") + (/ (-f|-w)(?= |$)/.test(c.split(" | ")[0]) && /\| (sort|tail|wc)/.test(c) && !/^(curl|tar|kubectl.*(apply|diff)|helm|tcpdump|nc)/.test(c) ? `<li class="fail-t">This command keeps following, so sorting, counting and last lines never come to an end.</li>` : "");
  }
  function choose(x) {
    cur = x; parts = [...buildParts(x.x), ...BUILD_THEN]; const own = parts.length - BUILD_THEN.length;
    $$("[data-b]", pane).forEach(r => r.classList.toggle("sel", all[+r.dataset.b] === x)); q("h2").textContent = `${x.g}: ${x.x[0]}`;
    const group = (from, to) => { const list = parts.map((p, i) => [p, i]).slice(from, to), chk = list.filter(([p]) => p.type === "check"), oth = list.filter(([p]) => p.type !== "check"); return `<div class="bd-grid">${oth.map(a => field(...a)).join("")}</div><div class="bd-chk">${chk.map(a => field(...a)).join("")}</div>`; };
    q(".bd-opts").innerHTML = group(0, own) + `<details><summary>Then: filter, sort, count, save</summary>${group(own)}</details>`;
    $$("[data-o]", pane).forEach(i => { i.oninput = preview; i.onchange = preview; });
    preview();
  }
  const missing = () => { const v = vals(), i = parts.findIndex((p, n) => p.need && !String(v[n] ?? "").trim()); if (i < 0) return false; $(`[data-o="${i}"]`, pane).focus(); toast("Fill in: " + parts[i].label, "warn"); return true; };
  pane.onclick = e => {
    const row = e.target.closest("[data-b]"), b = e.target.closest("[data-do]"); if (row) return choose(all[+row.dataset.b]); if (!b) return;
    if (b.dataset.do === "reset") return choose(cur);
    if (missing()) return; const c = buildCommand(cur.x, vals());
    if (b.dataset.do === "copy") { clipWrite(c); toast("Copied", "ok", "", 1000); }
    else if (b.dataset.do === "snip") { S.state.snippets.push({ id: "u" + Date.now().toString(36), name: cur.x[0], command: c, folder: "Builder" }); saveSnippets(); toast("Saved in Snippets, folder Builder", "ok"); }
    else { close(); typeCommand(c); }
  };
  pane.onkeydown = e => { const r = e.target.closest("[data-b]"); if (r && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); choose(all[+r.dataset.b]); } else if (r && (e.key === "ArrowDown" || e.key === "ArrowUp")) { e.preventDefault(); const l = $$("[data-b]", pane).filter(x => x.offsetParent), n = l[l.indexOf(r) + (e.key === "ArrowDown" ? 1 : -1)]; if (n) { n.focus(); choose(all[+n.dataset.b]); } } else if (e.key === "Enter" && e.target.matches(".bd-opts input:not([type=checkbox])")) { e.preventDefault(); q("[data-do=type]").click(); } };
  choose(cur);
}
