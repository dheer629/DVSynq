// Colour code for commands: green = only reads, amber = changes something or is unknown, red = not safe.
// DVSynq's own rules decide (dvsynq/ai/policy.py), not the AI. The words are always shown with the colour.
const RISK = { safe: ["SAFE", "Only reads. Changes nothing."], check: ["CHECK FIRST", "Changes something, shows secrets, or DVSynq does not know it."],
  danger: ["NOT SAFE", "Can delete, stop or restart something. It can be hard to undo."] };
const riskOf = r => r === "safe" || r === "read" ? "safe" : r === "dangerous" ? "danger" : "check";
const riskTag = r => { const k = riskOf(r); return `<span class="rtag ${k}" title="${RISK[k][1]}">${RISK[k][0]}</span>`; };
const riskSeen = new Map();
async function risksOf(list) {
  const ask = [...new Set(list)].filter(c => !riskSeen.has(c));
  if (ask.length) {
    if (riskSeen.size > 5000) riskSeen.clear();
    for (let i = 0; i < ask.length; i += 400) {
      const part = ask.slice(i, i + 400), { risks } = await post("/api/classify", { commands: part });
      part.forEach((c, j) => riskSeen.set(c, risks[j]));
    }
  }
  return list.map(c => riskSeen.get(c) || "normal");
}
const SHELL = /^(bash|sh|shell|zsh|console|terminal|powershell|ps1|pwsh|cmd|bat|batch)$/i;
const PROGRAM = /^(\$ |# |> )?(sudo |[A-Z_]+=\S+ )*(kubectl|oc|helm|flux|docker|podman|crictl|systemctl|journalctl|ssh|scp|sftp|curl|wget|cat|ls|grep|tail|head|find|awk|sed|rm|mv|cp|chmod|chown|mkdir|echo|df|du|free|ps|top|kill|pkill|ss|netstat|ip|ping|dig|nslookup|nc|openssl|git|tar|rsync|dnf|yum|apt|apt-get|rpm|etcdctl|psql|mysql|ansible|ansible-playbook|terraform|python3?|reboot|shutdown|mount|umount|[A-Z][a-z]+-[A-Z]\w+)\b/;
const worst = rs => rs.some(r => r === "dangerous") ? "dangerous" : rs.every(r => r === "safe") ? "safe" : "normal";
/** Lines of a command block, grouped so that each group is one whole command. */
function commandGroups(text) {
  const lines = text.split("\n");
  if (/<<-?\s*['"\w]|@['"]\s*$/m.test(text)) return [text];                        // here-document: judge it as a whole
  const out = [];
  let buf = [];
  for (const l of lines) { buf.push(l); if (/[\\`]\s*$/.test(l) || /(\||&&|\|\|)\s*$/.test(l)) continue; out.push(buf.join("\n")); buf = []; }
  if (buf.length) out.push(buf.join("\n"));
  return /^\s*(for|while|until|if|case|function)\b/m.test(text) ? [text] : out;
}
const bare = c => c.split("\n").map(l => l.replace(/^\s*(\$|PS [^>]*>) /, "")).join("\n").trim();
async function colourBlock(pre) {
  const code = pre.querySelector("code"), text = code.textContent, lang = pre.dataset.lang || "";
  if (pre.dataset.rk === text) return;
  if (!(SHELL.test(lang) || (!lang && PROGRAM.test(text.trim())))) return;
  pre.dataset.rk = text;
  const groups = commandGroups(text), real = groups.map(g => { const b = bare(g); return !b || /^(#|REM\b|::)/i.test(b) && !b.includes("\n") ? "" : b; });
  if (!real.some(Boolean)) return;
  const whole = bare(text), rs = await risksOf([...real.map(c => c || "true"), whole]);
  if (!pre.isConnected || code.textContent !== text) return;
  const all = rs.at(-1) === "dangerous" ? "dangerous" : worst(rs.slice(0, -1).filter((_, i) => real[i]));
  code.innerHTML = groups.map((g, i) => real[i] ? `<span class="rk ${riskOf(rs[i])}" title="${RISK[riskOf(rs[i])].join(": ")}">${esc(g)}</span>` : `<span class="rk">${esc(g)}</span>`).join("");
  // display:block already breaks the line, but the text itself must stay the same for copy and run
  [...code.children].slice(0, -1).forEach(x => x.append("\n"));
  pre.querySelectorAll(":scope>.rtag").forEach(x => x.remove());
  pre.classList.remove("risk-safe", "risk-check", "risk-danger");
  pre.classList.add("risk-" + riskOf(all));
  code.insertAdjacentHTML("beforebegin", riskTag(all));
}
async function colourAll() {
  const blocks = [...document.querySelectorAll("#agent-log pre[data-lang], .modal pre[data-lang]")].filter(p => p.querySelector("code"));
  const single = [...document.querySelectorAll("[data-risk]")].filter(x => x.dataset.rk !== x.textContent);
  try {
    const rs = await risksOf(single.map(x => x.textContent));
    single.forEach((x, i) => { x.dataset.rk = x.textContent; x.classList.add("rk"); x.classList.remove("safe", "check", "danger"); x.classList.add(riskOf(rs[i])); x.title ||= RISK[riskOf(rs[i])].join(": "); });
    await Promise.all(blocks.map(colourBlock));
  } catch { /* the engine is restarting: the next change tries again */ }
}
let riskT = 0;
new MutationObserver(ms => { if (ms.some(m => m.addedNodes.length)) { clearTimeout(riskT); riskT = setTimeout(colourAll, 60); } }).observe(document.body, { childList: true, subtree: true });

// the command bar shows the colour of what is typed or suggested in it, before it is sent
const cmdRisk = (() => {
  let last = "", busy = false;
  return async () => {
    const inp = document.querySelector("#cmd-input"), v = inp.value.trim();
    if (v === last || busy) return;
    busy = true;
    try {
      const r = v && !v.startsWith("#") ? (await risksOf([v]))[0] : "";
      last = v;
      inp.classList.remove("risk-safe", "risk-check", "risk-danger");
      if (r) inp.classList.add("risk-" + riskOf(r));
      document.querySelector("#cmd-risk").innerHTML = r ? riskTag(r) : "";
    } catch { /* not connected */ } finally { busy = false; }
  };
})();
setInterval(cmdRisk, 250);          // also catches text put there by history, snippets and Brain; asks the engine only when it changed
