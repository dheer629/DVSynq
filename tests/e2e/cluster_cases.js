// The Kubernetes commands of the command deck and of the command builder, filled in with real names. stdin: {names}. stdout: [{from, title, cmd}]
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "../../dvsynq/static");
const read = f => fs.readFileSync(path.join(dir, f), "utf8"), v = read("devops.js"), b = read("builder.js"), names = JSON.parse(fs.readFileSync(0, "utf8"));
const between = (s, a, z) => s.slice(s.indexOf(a), s.indexOf(z));
const src = read("deck.js").replace('"use strict";', "") + v.match(/const SAFE_VALUE = .*;/)[0] + v.match(/const shellQuote = .*;/)[0] + between(v, "function deckFill", "const deckFields") + between(b, "const F = ", "/** The tasks that fit") + `
const out = DECK.filter(d => /^kubectl/.test(d.cmd)).map(d => ({ from: "deck", title: d.title, cmd: deckFill(d.cmd, names) }));
for (const task of BUILD.find(g => g[0] === "Kubernetes")[1]) { const ps = [...buildParts(task), ...BUILD_THEN];
  const kind = (p, i) => names[{ Pod: "pod", Namespace: "ns", Label: "label", "File or folder": "path", Container: "container", Command: "command", Replicas: "count", "Pod or service": "target", "Port here : port there": "ports" }[p.label]];
  for (const what of (ps[1] && ps.find(p => p.label === "What")?.choices) || [null]) {
    const v = ps.map((p, i) => p.type === "check" ? !!p.on : p.label === "What" ? what : p.type === "choice" ? p.def ?? (p.need ? [].concat(p.choices[0])[0] : "") : p.label === "Name" ? (what === null || p.need ? names[{ pod: "pod", node: "node", service: "service", ingress: "none", pvc: "none", job: "none", statefulset: "none" }[what] || "deploy"] : "") : p.def ?? kind(p, i) ?? "");
    if (!v.includes(undefined)) out.push({ from: "builder", title: task[0] + (what ? " (" + what + ")" : ""), cmd: buildCommand(task, v) });
  } }
console.log(JSON.stringify(out));`;
eval(src);
