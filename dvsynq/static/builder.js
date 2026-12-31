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
  ["Kubernetes", [
    ["List pods or other resources", { words: "get show kubernetes running status all namespaces deployments services nodes wide" }, ["kubectl", KC, "get", C("{}", "What", ["pods", "deployments", "statefulsets", "daemonsets", "services", "ingresses", "nodes", "configmaps", "secrets", "pvc", "jobs", "cronjobs", "events", "all"], need), F("{}", "Name", "all of them", { kinds: ["pod", "deployment", "service", "node"] }), KN, KA,
      F("-l {}", "Label", "app=web"), F("--field-selector {}", "Field", "status.phase=Failed"), F("--sort-by={}", "Sort by", ".metadata.creationTimestamp"), C("-o {}", "Output", OUT), K("--show-labels", "Show labels"), K("-w", "Keep watching")]],
    ["See the details of a pod or resource", { words: "describe why pending events problem" }, ["kubectl", KC, "describe", C("{}", "What", ["pod", "deployment", "service", "node", "ingress", "pvc", "job", "statefulset"], need), F("{}", "Name", "web", { need: true, kinds: ["pod", "deployment", "service", "node"] }), KN]],
    ["Read the logs of a pod", { words: "crash restart error tail follow previous kubernetes" }, ["kubectl", KC, KN, "logs", KPOD, KCON, K("--all-containers", "All containers"), K("--previous", "Before the last restart"), F("--tail={}", "Last lines", "", { def: "200" }), F("--since={}", "Since", "15m, 2h"), K("--timestamps", "With time"), K("-f", "Follow")]],
    ["Read the logs of several pods", { words: "label deployment app all" }, ["kubectl", KC, KN, "logs", F("-l {}", "Label", "app=web", need), K("--all-containers", "All containers", { on: true }), K("--prefix", "Name of the pod in every line", { on: true }), F("--tail={}", "Last lines of each", "", { def: "50" }), F("--since={}", "Since", "15m, 2h"), K("-f", "Follow")]],
    ["Open a shell in a pod", { words: "exec enter login bash run command inside" }, ["kubectl", KC, KN, "exec", K("-it", "Interactive", { on: true }), KPOD, KCON, "--", F("{}", "Command", "ls -l /", { need: true, def: "sh", raw: true })]],
    ["Reach a pod or service from here", { words: "port-forward forward port local browser tunnel" }, ["kubectl", KC, KN, "port-forward", F("{}", "Pod or service", "svc/web", { need: true, kinds: ["pod"] }), F("{}", "Port here : port there", "8080:80", need), F("--address {}", "Listen on", "127.0.0.1")]],
    ["See recent events", { words: "warnings problems what happened" }, ["kubectl", KC, "get events", KN, KA, C("--field-selector type={}", "Type", ["Warning", "Normal"]), K("--sort-by=.lastTimestamp", "Newest last", { on: true })]],
    ["See CPU and memory use", { words: "top load usage pods nodes resources" }, ["kubectl", KC, "top", C("{}", "Of", ["pods", "nodes"], need), KN, KA, C("--sort-by={}", "Sort by", ["cpu", "memory"]), K("--containers", "Each container (pods)")]],
    ["Restart or roll back a deployment", { words: "rollout undo status history pause resume" }, ["kubectl", KC, KN, "rollout", C("{}", "Do", ["status", "history", "restart", "undo", "pause", "resume"], need), C("{}/", "Kind", ["deployment", "statefulset", "daemonset"], { need: true, glue: true }), F("{}", "Name", "web", { need: true, kinds: ["deployment"] })]],
    ["Change the number of pods", { words: "scale replicas up down stop zero" }, ["kubectl", KC, KN, "scale", C("{}/", "Kind", ["deployment", "statefulset"], { need: true, glue: true }), F("{}", "Name", "web", { need: true, kinds: ["deployment"] }), F("--replicas={}", "Replicas", "3", need)]],
    ["Compare a file with the cluster", { words: "diff what would change yaml" }, ["kubectl", KC, KN, "diff", F("-f {}", "File or folder", "web.yaml", { need: true, kinds: ["path"] })]],
    ["Apply a file to the cluster", { words: "deploy yaml create update" }, ["kubectl", KC, KN, "apply", F("-f {}", "File or folder", "web.yaml", { need: true, kinds: ["path"] }), C("--dry-run={}", "Only test", ["server", "client"], { def: "server" })]],
    ["Delete a pod or resource", { words: "remove kill" }, ["kubectl", KC, KN, "delete", C("{}", "What", ["pod", "job", "deployment", "service", "configmap", "secret", "pvc"], need), F("{}", "Name", "web-5b8d7f9c46-hx6rp", { need: true, kinds: ["pod", "deployment", "service"] }), C("--dry-run={}", "Only test", ["server", "client"], { def: "server" })]],
  ]],
  ["Helm", [
    ["List releases", { words: "installed charts failed pending" }, ["helm list", F("-n {}", "Namespace", "shop", { kinds: ["namespace"], id: "ns" }), KA, K("--failed", "Only failed"), K("--pending", "Only pending"), C("-o {}", "Output", ["json", "yaml"])]],
    ["See the details of a release", { words: "status history values manifest notes" }, ["helm", C("{}", "Show", [["status", "status"], ["history", "history"], ["get values", "values that were set"], ["get manifest", "manifest"], ["get notes", "notes"]], { need: true, raw: true }), F("{}", "Release", "web", { need: true, kinds: ["release"] }), KN]],
    ["Install or upgrade a release", { words: "deploy chart values version" }, ["helm upgrade", K("--install", "Install when it is missing", { on: true }), F("{}", "Release", "web", { need: true, kinds: ["release"] }), F("{}", "Chart", "./chart or repo/web", { need: true, kinds: ["path"] }), KN, F("-f {}", "Values file", "values.yaml"), F("--version {}", "Version of the chart", "1.2.3"), F("--set {}", "One value", "image.tag=1.2"), K("--dry-run", "Only test", { on: true }), K("--atomic", "Go back if it fails"), F("--timeout {}", "Wait at most", "10m")]],
    ["Roll back a release", { words: "undo previous version" }, ["helm rollback", F("{}", "Release", "web", { need: true, kinds: ["release"] }), F("{}", "Revision", "the one before"), KN, K("--dry-run", "Only test", { on: true })]],
  ]],
  ["Docker", [
    ["List containers", { words: "ps running stopped" }, ["docker ps", K("-a", "Also stopped ones"), F("--filter {}", "Filter", "status=exited"), K("-s", "Size"), K("--no-trunc", "Do not shorten")]],
    ["Read the logs of a container", { words: "tail follow error" }, ["docker logs", F("--tail {}", "Last lines", "", { def: "100" }), F("--since {}", "Since", "15m"), K("-t", "With time"), K("-f", "Follow"), F("{}", "Container", "web", { need: true, kinds: ["container"] })]],
    ["Open a shell in a container", { words: "exec enter bash inside" }, ["docker exec", K("-it", "Interactive", { on: true }), F("-u {}", "As user", "root"), F("{}", "Container", "web", { need: true, kinds: ["container"] }), F("{}", "Command", "ls -l /", { need: true, def: "sh", raw: true })]],
    ["Start a container", { words: "run image port volume" }, ["docker run", K("--rm", "Remove it when it ends", { on: true }), K("-it", "Interactive"), K("-d", "In the background"), F("--name {}", "Name", "web"), F("-p {}", "Port here : port there", "8080:80"), F("-v {}", "Folder here : folder there", "/srv/data:/data"), F("-e {}", "Variable", "LEVEL=debug"), F("{}", "Image", "registry.example.net/web:1.2", { need: true, kinds: ["image"] }), F("{}", "Command", "", { raw: true })]],
  ]],
  ["Files and disk", [
    ["Find files", { words: "big large old new recent name size locate search disk full" }, ["find", F("{}", "In folder", "/var/log", { need: true, def: ".", kinds: ["path"] }), K("-xdev", "Stay on this disk"), F("-maxdepth {}", "Folders deep", "3"), C("-type {}", "Type", [["f", "files"], ["d", "folders"], ["l", "links"]]), F("-iname {}", "Name, * for anything", "*.log"), F("-size {}", "Size", "+100M: bigger, -1k: smaller"), F("-mtime {}", "Changed, in days", "-1: last day, +30: older"), F("-mmin {}", "Changed, in minutes", "-60"), F("-user {}", "Owner", "nginx"), K("-ls", "With size and date")]],
    ["Search text in files", { words: "grep find word error content" }, ["grep", K("-r", "Also in subfolders", { on: true }), K("-n", "Line numbers", { on: true }), K("-i", "Ignore upper and lower case"), K("-E", "Regular expression", { on: true }), K("-w", "Whole words"), K("-v", "Lines without the text"), K("-l", "Only names of files"), K("-c", "Only count"), F("-C {}", "Lines around it", "3"), F("--include={}", "Only files named", "*.yaml"), F("-e {}", "Text", "error|timeout", need), F("{}", "File or folder", "/var/log", { need: true, def: ".", kinds: ["path"] })]],
    ["Show columns of a file", { words: "awk print field cut" }, ["awk", F("-F {}", "Separator", "spaces", {}), F("'{print {}}'", "Columns", "1, 3", { need: true, def: "1", columns: true }), F("{}", "File", "/var/log/app.log", { need: true, kinds: ["path"] })]],
    ["Replace text in a file", { words: "sed change edit substitute" }, ["sed", K("-i.bak", "Change the file, keep a copy as .bak"), F("{}", "Search", "old", { need: true, sed: true }), F("{}", "Replace with", "new", { need: true, sedTo: true }), F("{}", "File", "app.conf", { need: true, kinds: ["path"] })]],
    ["See what uses the disk space", { words: "du big folders size full" }, ["du -h", K("-x", "Stay on this disk", { on: true }), F("--max-depth={}", "Folders deep", "", { def: "1" }), F("{}", "Folder", "/var", { need: true, def: ".", kinds: ["path"] })]],
    ["Change the rights of a file", { words: "chmod permission denied executable" }, ["chmod", K("-R", "Also everything inside"), C("{}", "Rights", [["644", "644: owner writes, all read"], ["600", "600: only the owner"], ["755", "755: owner writes, all run"], ["750", "750: owner writes, group runs"], ["700", "700: only the owner, runs"], ["u+x", "u+x: owner may run it"], ["g+w", "g+w: group may write"]], need), F("{}", "File or folder", "deploy.sh", { need: true, kinds: ["path"] })]],
    ["Pack a folder", { words: "tar gz zip compress archive backup" }, ["tar -czf", F("{}", "Archive", "backup.tar.gz", need), F("--exclude={}", "Leave out", "*.log"), F("-C {}", "Start in folder", "/srv"), F("{}", "Folder or file", "app", { need: true, kinds: ["path"] })]],
    ["Unpack an archive", { words: "tar gz unzip extract list content" }, ["tar", C("{}", "Do", [["-tzf", "list"], ["-xzf", "unpack"]], need), F("{}", "Archive", "backup.tar.gz", need), F("-C {}", "Unpack into", "/tmp/restore")]],
    ["Copy files to another host", { words: "rsync scp transfer sync upload" }, ["rsync -avz", K("--dry-run", "Only test", { on: true }), K("--progress", "Show progress"), K("--delete", "Delete what is not at the source"), F("--exclude={}", "Leave out", "*.log"), F("{}", "From", "/srv/app/", { need: true, kinds: ["path"] }), F("{}", "To", "ops@web-02:/srv/app/", { need: true, kinds: ["path"] })]],
  ]],
  ["Services and logs", [
    ["Read the log of a service", { words: "journalctl systemd error journal" }, ["journalctl", F("-u {}", "Service", "nginx.service", { kinds: ["unit"] }), F("--since {}", "Since", "1 hour ago, 2026-01-31 08:00"), F("--until {}", "Until", "10 min ago"), C("-p {}", "At least", [["err", "errors"], ["warning", "warnings"], "info"]), F("-n {}", "Last lines", "", { def: "200" }), F("-g {}", "With text", "timeout"), K("-b", "Only since the last start"), K("--no-pager", "Print at once", { on: true }), K("-f", "Follow")]],
    ["Start, stop or restart a service", { words: "systemctl status enable disable reload" }, [K("sudo", "As root", { on: true }), "systemctl", C("{}", "Do", ["status", "start", "restart", "reload", "stop", "enable", "disable", "is-active", "cat"], need), K("--now", "At once too (enable, disable)"), F("{}", "Service", "nginx.service", { need: true, kinds: ["unit"] })]],
    ["See running processes", { words: "ps cpu memory top" }, ["ps", C("{}", "Show", [["aux", "all, with load"], ["-ef", "all, with parent"]], need), C("--sort=-{}", "Highest first", [["%cpu", "CPU"], ["%mem", "memory"]])]],
    ["See open ports", { words: "ss netstat listening who uses port process program using sockets" }, [K("sudo", "As root, to see all programs"), "ss", K("-l", "Only listening", { on: true }), K("-t", "TCP", { on: true }), K("-u", "UDP"), K("-n", "Numbers, not names", { on: true }), K("-p", "With program", { on: true }), F("'sport = :{}'", "Port here", "443", { kinds: ["port"], number: true })]],
  ]],
  ["Network", [
    ["Call a web address", { words: "curl http api get post header url" }, ["curl", K("-s", "No progress bar", { on: true }), K("-i", "Show headers"), K("-L", "Follow redirects"), K("-k", "Accept any certificate"), K("-v", "Show every step"), C("-X {}", "Method", ["GET", "POST", "PUT", "PATCH", "DELETE"]), F("-H {}", "Header", "Accept: application/json"), F("-d {}", "Data", '{"name":"web"}'), F("-m {}", "Wait at most (seconds)", "10"), F("--resolve {}", "Force an address", "web.example.net:443:192.0.2.10"), F("-o {}", "Save as", "page.html"), F("{}", "Address", "https://example.net", { need: true, kinds: ["url"] })]],
    ["Check if a port is open", { words: "nc telnet reach connect firewall" }, ["nc -zv", F("-w {}", "Wait (seconds)", "", { def: "3" }), F("{}", "Host", "192.0.2.10", { need: true, kinds: ["ip", "host"] }), F("{}", "Port or range", "443", { need: true, kinds: ["port"] })]],
    ["Look up a name (DNS)", { words: "dig nslookup ip address host" }, ["dig", F("@{}", "Ask this server", "192.0.2.53"), F("{}", "Name", "example.net", { need: true, kinds: ["host"] }), C("{}", "Type", ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "PTR"]), K("+short", "Only the answer", { on: true }), K("+trace", "Every step")]],
    ["Capture network traffic", { words: "tcpdump pcap wireshark packets" }, [K("sudo", "As root", { on: true }), "tcpdump -nn", F("-i {}", "Interface", "", { def: "any" }), F("-c {}", "Stop after packets", "", { def: "100" }), F("-w {}", "Into a file", "capture.pcap"), F("host {}", "Host", "192.0.2.10", { kinds: ["ip"], and: true }), F("port {}", "Port", "443", { kinds: ["port"], and: true }), C("{}", "Only", ["tcp", "udp", "icmp"], { and: true })]],
    ["Check a certificate", { words: "openssl expiry expire tls ssl valid" }, ["openssl s_client", F("-connect {}", "Host and port", "example.net:443", need), F("-servername {}", "Name (SNI)", "example.net", { kinds: ["host"] }), "</dev/null 2>/dev/null | openssl x509 -noout", K("-subject", "Subject", { on: true }), K("-issuer", "Issuer", { on: true }), K("-dates", "Valid from and to", { on: true }), K("-ext subjectAltName", "All names")]],
    ["Connect with SSH or a tunnel", { words: "jump forward socks key" }, ["ssh", F("-p {}", "Port", "22"), F("-i {}", "Key file", "~/.ssh/id_ed25519"), F("-J {}", "Through host", "ops@bastion.example.net"), F("-L {}", "Local forward", "8443:10.0.0.5:443"), F("-D {}", "SOCKS port", "1080"), K("-N", "No shell, only the tunnel"), F("{}", "User and host", "ops@web-01", need)]],
  ]],
  ["Git and data", [
    ["See the history", { words: "git log commits who" }, ["git log", K("--oneline", "One line each", { on: true }), K("--graph", "Graph"), F("-n {}", "How many", "", { def: "20" }), F("--author={}", "Author", "name"), F("--since={}", "Since", "2 weeks ago"), F("-S {}", "Text that was added or removed", "timeout"), K("--stat", "Files that changed"), F("-- {}", "Only this file", "deploy/web.yaml", { kinds: ["path"] })]],
    ["See what changed", { words: "git diff compare" }, ["git diff", K("--staged", "What will be committed"), K("--stat", "Only names and numbers"), F("{}", "From", "main"), F("{}", "To", "HEAD"), F("-- {}", "Only this file", "deploy/web.yaml", { kinds: ["path"] })]],
    ["Pick values from JSON", { words: "jq filter field" }, ["jq", K("-r", "Text without quotes", { on: true }), K("-c", "One line each"), F("{}", "Filter", ".items[].metadata.name", { need: true, def: "." }), F("{}", "File", "pods.json", { need: true, kinds: ["path"] })]],
  ]],
];
// after every command: | …
const BUILD_THEN = [F("| grep -iE {}", "Only lines with", "error|failed"), F("| grep -viE {}", "Leave out lines with", "debug"), C("| {}", "Sort", [["sort", "by text"], ["sort -h", "by size"], ["sort -rn", "highest number first"], ["sort | uniq -c | sort -rn", "count equal lines"]], { raw: true }), F("| head -n {}", "First lines", "20", { number: true }), F("| tail -n {}", "Last lines", "20", { number: true }), K("| wc -l", "Count the lines"), F("| tee {}", "Also into a file", "result.txt")];
/** A path keeps ~/ at its start and its wildcards; everything else in it is text for the shell. */
const pathQuote = v => { const home = /^~\//.test(v) ? "~/" : ""; return home + v.slice(home.length).split(/([*?]+)/).map((x, i) => i % 2 || !x ? x : shellQuote(x)).join(""); };
const buildParts = task => task[2].filter(p => typeof p === "object");

/** The command for the values. vals: one per option of the task and then of BUILD_THEN. */
function buildCommand(task, vals) {
  const parts = [...buildParts(task), ...BUILD_THEN], v = parts.map((p, i) => p.type === "check" ? !!vals[i] : String(vals[i] ?? "").replace(/[\x00-\x1f\x7f]+/g, " ").trim());
  const over = new Set(parts.filter((p, i) => p.over && v[i]).map(p => p.over)); let out = "", n = 0, glue = false, sed = null, and = 0;
  const add = s => { if (!s) return; out += (out && !glue ? " " : "") + s; glue = false; };
  for (const p of [...task[2], ...BUILD_THEN]) {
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

/** The tasks that fit a question in everyday words, best first. Rare words count more than common ones, words of the title count double. */
const buildFind = (() => {
  const STOP = new Set("a an the of to in on for my me how do does i is are be with and or want can all any each every this that these those it its from by at as if not no only which what where when who show display print using use given specific specified current into than then their them out up via per one two using".split(" "));
  const SAME = { directories: "folder", directory: "folder", dir: "folder", dirs: "folder", subdirectories: "folder", recursively: "folder", folders: "folder", larger: "big", bigger: "big", greater: "big", largest: "big", large: "big", modified: "changed", accessed: "changed", older: "old", newer: "new", permissions: "rights", permission: "rights", mode: "rights", executable: "rights", readable: "rights", writable: "rights", string: "text", pattern: "text", word: "text", matching: "text", match: "text", containing: "text", contain: "text", contains: "text", regex: "text", regular: "text", substitute: "replace", column: "columns", fields: "columns", field: "columns", archive: "archive", decompress: "unpack", extract: "unpack", untar: "unpack", unzip: "unpack", compress: "pack", zip: "pack", synchronize: "copy", transfer: "copy", upload: "copy", remote: "host", server: "host", machine: "host", url: "address", website: "address", webpage: "address", download: "address", request: "address", site: "address", domain: "name", hostname: "name", dns: "name", listening: "port", sockets: "port", socket: "port", connections: "port", process: "processes", journal: "log", logs: "log", systemd: "service", unit: "service", daemon: "service", units: "service", packets: "traffic", packet: "traffic", interface: "traffic", commit: "history", commits: "history", difference: "changed", differences: "changed", usage: "use", consumption: "use", object: "json", key: "json", keys: "json", restart: "restart", reboot: "restart", kill: "delete", remove: "delete", bash: "shell", terminal: "shell", login: "shell" };
  const cut = w => (w = w.replace(/ies$/, "y").replace(/(ss|x|ch|sh)es$/, "$1").replace(/([^s])s$/, "$1")).replace(/(ing|ed)$/, m => w.length - m.length > 2 ? "" : m), norm = w => cut(SAME[w] || w), split = s => s.toLowerCase().split(/[^a-z0-9-]+/).filter(Boolean);
  let docs = null, weight;
  const prepare = () => {
    docs = BUILD.flatMap(([g, tasks]) => tasks.map(x => ({ title: new Set(split(x[0]).map(norm)), all: new Set([...split(x[0] + " " + x[1].words + " " + g), ...split(x[2].map(p => typeof p === "string" ? p : "").join(" ")), ...split(x[2].map(p => p.label || "").join(" "))].map(norm)) })));
    weight = new Map(); for (const d of docs) for (const w of d.all) weight.set(w, (weight.get(w) || 0) + 1);
    for (const [w, n] of weight) weight.set(w, Math.log(1 + docs.length / n));
  };
  return q => {
    if (!docs) prepare();
    let words = split(q).filter(w => !STOP.has(w)); if (!words.length) words = split(q);
    words = [...new Set(words.map(norm))].map(w => weight.has(w) ? w : w.length > 2 && [...weight.keys()].find(k => k.startsWith(w)) || w);      // half a word while typing
    const total = words.reduce((a, w) => a + (weight.get(w) || .8), 0);
    const r = docs.map((d, i) => ({ i, s: words.reduce((a, w) => a + (d.all.has(w) ? weight.get(w) * (d.title.has(w) ? 2 : 1) : 0), 0), n: words.filter(w => d.all.has(w)).length })).filter(x => x.s > total * .3).sort((a, b) => b.s - a.s || b.n - a.n);
    return r.filter(x => x.s >= r[0].s * .55).slice(0, 8).map(x => x.i);
  };
})();

// options that most people need: always visible. The rest is under "More options"
const BUILD_MAIN = new Set(["Namespace", "All namespaces", "Only test", "Last lines", "Before the last restart", "Follow", "Since", "Type", "Name, * for anything", "Size", "Changed, in days", "Ignore upper and lower case", "At least", "Only failed", "Also stopped ones", "As root", "Highest first", "Method", "Show headers", "Only the answer", "Port", "Unpack into", "Local forward", "How many", "Change the file, keep a copy as .bak", "Stay on this disk", "Interactive", "Port here", "With program", "What will be committed", "Only this file"]);
const BUILD_TOP = ["Read the logs of a pod", "List pods or other resources", "Open a shell in a pod", "See recent events", "Find files", "Search text in files", "Read the log of a service", "Check if a port is open"];

/** Draws the builder into a pane of the Help window: 1 choose a task, 2 fill in, 3 use the command. close() closes the window. */
function builderPane(pane, close) {
  const t = S.tabs.get(S.active), seen = t ? harvest(t) : {}, all = BUILD.flatMap(([g, tasks]) => tasks.map(x => ({ g, x })));
  let recent = []; try { recent = JSON.parse(localStorage.getItem("dvsynq_builder") || "[]"); } catch (e) { /* private mode */ }
  const top = [...new Set([...recent, ...BUILD_TOP])].map(n => all.findIndex(y => y.x[0] === n)).filter(i => i >= 0).slice(0, 8);
  const tile = i => { const x = all[i].x; return `<button type="button" class="bd-t" data-b="${i}"><b>${esc(x[0])}</b><code>${esc(x[2].filter(p => typeof p === "string").join(" ").split(" |")[0].replace(/ --$| <.*$/, ""))}</code><span hidden>${esc(x[1].words)} ${esc(all[i].g)}</span></button>`; };
  pane.classList.add("bd");
  pane.innerHTML = `<div class="bd-pick"><p class="bd-n"><i>1</i> What do you want to do? <span class="muted small">Choose one, or type it in the box above</span></p>
      <section class="bd-top"><h3>Most used</h3><div class="bd-tiles">${top.map(tile).join("")}</div></section><section class="bd-hits" hidden><h3>Best matches</h3><div class="bd-tiles"></div></section>
      ${BUILD.map(([g, tasks]) => `<section><h3>${esc(g)}</h3><div class="bd-tiles">${tasks.map(x => tile(all.findIndex(y => y.x === x))).join("")}</div></section>`).join("")}</div>
    <div class="bd-form" hidden><div class="row"><button type="button" class="btn" data-do="back">← All tasks</button><h2></h2></div><p class="bd-n"><i>2</i> Fill in</p><div class="bd-opts"></div>
      <div class="bd-out"><p class="bd-n"><i>3</i> Your command <span class="bd-risk"></span><span class="bd-why muted small"></span></p><pre class="out" aria-live="polite"></pre>
        <div class="row wrap"><button type="button" class="btn primary" data-do="type">Type at the prompt</button><button type="button" class="btn" data-do="copy">Copy</button><button type="button" class="btn" data-do="snip">Save as snippet</button><span class="muted small bd-hint"></span></div>
        <details><summary>What does it do?</summary><ol class="bd-steps small"></ol></details></div></div>`;
  let cur = null, parts = [], run = 0;
  const q = s => $(s, pane), vals = () => { const v = []; $$("[data-o]", pane).forEach(i => { v[+i.dataset.o] = i.type === "checkbox" ? i.checked : i.value; }); return v; };      // drawn in groups, but numbered in the order of the command
  const chips = (i, list, on) => `<span class="bd-c">${list.map(([v, l]) => `<button type="button" data-set="${i}" data-v="${esc(v)}" aria-pressed="${v === on}">${esc(l)}</button>`).join("")}</span>`;
  const field = (p, i) => {
    if (p.type === "check") return `<label class="chk" title="${esc(p.tpl)}"><input type="checkbox" data-o="${i}" ${p.on ? "checked" : ""}> ${esc(p.label)}</label>`;
    if (p.type === "choice") {
      const list = p.choices.map(c => Array.isArray(c) ? c : [c, c]), on = p.def ?? (p.need ? list[0][0] : ""), full = p.need ? list : [["", p.label === "Only test" ? "no, do it" : "any"], ...list];
      return full.length <= 6 ? `<div class="bd-f"><span>${esc(p.label)}</span><input type="hidden" data-o="${i}" value="${esc(on)}">${chips(i, full, on)}</div>`
        : `<label class="bd-f"><span>${esc(p.label)}</span><select data-o="${i}">${full.map(([v, l]) => `<option value="${esc(v)}" ${v === on ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>`;
    }
    const opts = [...new Set((p.kinds || []).flatMap(k => seen[k] || []))].slice(0, 6), v = p.def ?? (p.id === "ns" ? t?.kube?.ns || "" : p === KC && t?.kube?.flag ? t.kube.ctx : "");
    return `<div class="bd-f ${p.need ? "need" : ""} ${opts.length > 2 ? "wide" : ""}"><label><span>${esc(p.label)}</span><input data-o="${i}" value="${esc(v)}" placeholder="${p.need ? "" : "optional, "}for example ${esc(p.eg)}" spellcheck="false" autocomplete="off"></label>${opts.length ? `<small class="muted">On your screen:</small>` + chips(i, opts.map(o => [o, o]), v) : ""}</div>`;
  };
  const missing = () => { const v = vals(); return parts.findIndex((p, n) => p.need && !String(v[n] ?? "").trim()); };
  async function preview() {
    const c = buildCommand(cur.x, vals()), me = ++run, gap = missing(), hint = q(".bd-hint");
    q("pre").innerHTML = esc(c).replace(/&lt;([a-z][a-z0-9 ,:()]*)&gt;/g, "<mark>$1</mark>");
    hint.textContent = gap < 0 ? "You press Enter in the terminal yourself." : "Still needed: " + parts[gap].label; hint.classList.toggle("warn-t", gap >= 0);
    $$("[data-set]", pane).forEach(b => b.setAttribute("aria-pressed", b.dataset.v === $(`[data-o="${b.dataset.set}"]`, pane).value));
    let r; try { r = await post("/api/classify", { command: c.replace(/<[a-z][a-z0-9 ,:()]*>/g, "x"), explain: true }); } catch (e) { return; }
    if (me !== run || !pane.isConnected) return;
    const k = riskOf(r.risk), endless = / (-f|-w)(?= |$)/.test(c.split(" | ")[0]) && /\| (sort|tail|wc)/.test(c) && !/^(curl|tar|kubectl.*(apply|diff)|helm|tcpdump|nc)/.test(c);
    q(".bd-risk").innerHTML = riskTag(r.risk) + (t?.info.prod && k === "danger" ? ' <b class="prod-tag">PROD</b>' : "");
    q(".bd-why").innerHTML = endless ? '<b class="fail-t">Follow never ends, so counting, sorting and last lines show nothing. Turn one of them off.</b>' : esc(RISK[k].at(-1));
    q(".bd-steps").innerHTML = (r.steps || []).map(s => `<li><code>${esc(s.cmd)}</code><br>${esc(s.text)}</li>`).join("");
  }
  function pick(on) { q(".bd-pick").hidden = !on; q(".bd-form").hidden = on; pane.closest(".mb").scrollTop = 0; }
  function choose(x) {
    cur = x; parts = [...buildParts(x.x), ...BUILD_THEN]; const own = parts.length - BUILD_THEN.length, main = [], more = [], then = [];
    q("h2").textContent = x.x[0];
    parts.forEach((p, i) => (i >= own ? then : p.need || BUILD_MAIN.has(p.label) ? main : more).push([p, i]));
    const draw = list => { const chk = list.filter(([p]) => p.type === "check"), oth = list.filter(([p]) => p.type !== "check").sort((a, b) => !!b[0].need - !!a[0].need); return `${oth.length ? `<div class="bd-grid">${oth.map(a => field(...a)).join("")}</div>` : ""}${chk.length ? `<div class="bd-chk">${chk.map(a => field(...a)).join("")}</div>` : ""}`; };
    q(".bd-opts").innerHTML = draw(main) + (more.length ? `<details><summary>More options (${more.length})</summary>${draw(more)}</details>` : "") + `<details><summary>Filter, sort or save the result</summary>${draw(then)}</details>`;
    $$("[data-o]", pane).forEach(i => { i.oninput = preview; i.onchange = preview; });
    pick(false); preview();
    const gap = missing(); $(`[data-o="${gap}"]`, pane)?.focus();
  }
  pane.onclick = e => {
    const row = e.target.closest("[data-b]"), set = e.target.closest("[data-set]"), b = e.target.closest("[data-do]");
    if (row) return choose(all[+row.dataset.b]);
    if (set) {                                               // a name from the screen brings its namespace with it
      const i = $(`[data-o="${set.dataset.set}"]`, pane); i.value = set.dataset.v;
      const ns = parts.findIndex(p => p.id === "ns"), from = seen.nsOf?.[set.dataset.v]; if (from && ns >= 0 && parts[+set.dataset.set].id !== "ns") $(`[data-o="${ns}"]`, pane).value = from;
      return preview();
    }
    if (!b) return;
    if (b.dataset.do === "back") { const s = $("#cb-q") || $("#hp-q"); if (s) { s.value = ""; s.dispatchEvent(new Event("input")); } pick(true); s?.focus(); return; }      // all tasks, not the last search
    const gap = missing(); if (gap >= 0) { $(`[data-o="${gap}"]`, pane).focus(); toast("Still needed: " + parts[gap].label, "warn"); return; }
    const c = buildCommand(cur.x, vals());
    try { localStorage.setItem("dvsynq_builder", JSON.stringify([cur.x[0], ...recent.filter(n => n !== cur.x[0])].slice(0, 4))); } catch (x) { /* private mode */ }
    if (b.dataset.do === "copy") { clipWrite(c); toast("Copied", "ok", "", 1000); }
    else if (b.dataset.do === "snip") { S.state.snippets.push({ id: "u" + Date.now().toString(36), name: cur.x[0], command: c, folder: "Builder" }); saveSnippets(); toast("Saved in Snippets, folder Builder", "ok"); }
    else { close(); typeCommand(c); }
  };
  pane.onkeydown = e => { if (e.key === "Enter" && e.target.matches(".bd-opts input:not([type=checkbox])")) { e.preventDefault(); q("[data-do=type]").click(); } };
/** Typing in the search box: the tasks that fit, best first. Returns how many. */
  pane.search = text => {
    const r = text ? buildFind(text) : []; if (text && !q(".bd-form").hidden) pick(true);
    q(".bd-hits .bd-tiles").innerHTML = r.map(tile).join(""); q(".bd-hits").hidden = !r.length; $$(".bd-pick>section:not(.bd-hits)", pane).forEach(x => { x.hidden = !!text; });
    return text ? r.length : all.length;
  };
}
