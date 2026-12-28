/* MOP validator window: choose procedures from Memory (RAG), Documents, files or pasted text and see what is missing, risky or wrong.
   The rules are in dvsynq/mopcheck.py. They need no AI and run no command. Brain can add a review of the content. */
"use strict";
const MC_LEVEL = { error: ["✕", "Must be fixed"], warn: ["!", "Check"], info: ["i", "Suggestion"] };
const MC_VERDICT = { error: "Not ready", warn: "Read the remarks before you use it", ok: "No problem found" };

async function mopCheck(src = "", opt = {}) {
  const have = await api("/api/mop/check"), st = { files: [], results: [], open: 0, level: "", seq: 0 };
  const mops = have.memory.filter(d => d.mop && !d.error), other = have.memory.filter(d => !d.mop && !d.error);
  const opts = (list, val, label) => list.map(d => `<option value="${esc(val(d))}">${esc(label(d))}</option>`).join("");
  const group = (t, inner) => inner && `<optgroup label="${t}">${inner}</optgroup>`;
  const all = group("Procedures in Memory", opts(mops, d => d.id, d => `${d.title}  (${d.name})`)) + group("Documents", opts(have.documents, d => "document:" + d.name, d => d.name)) + group("Other files in Memory", opts(other, d => d.id, d => `${d.title}  (${d.name})`));
  const m = family("mop", "check", modal("✔ Check a MOP", `<div class="mc-src">
      <div class="row"><select id="mc-doc" title="A procedure from Memory or Documents"><option value="">From Memory or Documents…</option>${mops.length > 1 ? `<option value="*">All ${mops.length} procedures in Memory</option>` : ""}${all}</select>
        <button class="btn" id="mc-attach">📎 Attach files</button><input type="file" id="mc-file" multiple hidden><button class="btn" id="mc-paste">Paste text</button><span class="grow"></span>
        <label class="mc-ref">Compare with <select id="mc-ref" title="A template or an approved procedure"><option value="">nothing</option>${all}</select></label></div>
      <div id="mc-pasted" hidden><textarea id="mc-text" rows="8" spellcheck="false" placeholder="Paste the procedure here"></textarea><button class="btn primary" id="mc-go">Check</button></div></div>
    <div id="mc-out"><p class="mc-hint">Choose a procedure, attach a Word, PDF, Markdown, text or HTML file, or drop it here.<br><span class="muted">DVSynq reads the document and looks for missing sections, values to fill in, unsafe or misspelled commands and passwords. It runs nothing.</span></p></div>`,
    [["✦ Review with Brain", "", () => brain(), "ai"], ["Copy report", "", () => report(false)], ["Save report", "", () => report(true)], ["Check again", "primary", () => run()]], { wide: true, cls: "mopcheck" }));
  const q = s => $(s, m.el), out = q("#mc-out"), foot = [...m.el.querySelectorAll(".mf button")];
  const cur = () => st.results[st.open];
  const buttons = () => foot.forEach(b => { b.disabled = !st.results.some(r => !r.error) || (/Brain/.test(b.textContent) && (!cur() || !!cur().error)); });
  st.what = null; buttons();

  // what: {sources} | {files} | {text}
  async function run(what = st.what) {
    if (!what) return;
    st.what = what; const seq = ++st.seq, ref = q("#mc-ref").value;
    out.innerHTML = `<p class="mc-hint"><span class="spinner"></span> Reading…</p>`;
    try {
      let r;
      if (what.files) { const fd = new FormData(); fd.append("reference", ref); what.files.forEach(f => fd.append("file", f, encodeURIComponent(f.name))); r = await api("/api/mop/check", { body: fd }); }
      else r = await post("/api/mop/check", { ...what, reference: ref });
      if (seq !== st.seq || !m.el.isConnected) return;
      st.results = r.results; st.limit = r.limit; st.open = r.results.length > 1 ? -1 : 0; st.level = ""; draw();
    } catch (e) {
      if (seq !== st.seq) return;
      st.results = []; out.innerHTML = `<p class="mc-hint fail-t">${esc(what.files && /fetch|network/i.test(e.message) ? "The file has changed or was moved. Attach it again." : e.message)}</p>`;
    }
    buttons();
  }
  const tally = r => ["error", "warn", "info"].filter(l => r.count[l]).map(l => `<span class="mc-n ${l}" title="${MC_LEVEL[l][1]}">${MC_LEVEL[l][0]} ${r.count[l]}</span>`).join("") || `<span class="mc-n ok">✓</span>`;
  function draw() {
    const r = cur();
    if (!r) {
      out.innerHTML = `<table class="mc-list"><tr><th>Procedure</th><th>Result</th><th>Commands</th></tr>${st.results.map((x, i) => `<tr data-i="${i}" tabindex="0"><td><b>${esc(x.title || x.name)}</b><div class="muted small">${esc(x.name)}</div></td>
        <td>${x.error ? `<span class="fail-t">${esc(x.error)}</span>` : `${tally(x)} ${MC_VERDICT[x.verdict]}`}</td><td>${x.error ? "" : x.commands.length}</td></tr>`).join("")}</table>`;
      buttons(); return;
    }
    const back = st.results.length > 1 ? `<button class="btn small" data-back>← All ${st.results.length}</button> ` : "";
    if (r.error) { out.innerHTML = `${back}<p class="mc-hint fail-t">${esc(r.name)}: ${esc(r.error)}</p>`; buttons(); return; }
    const shown = r.findings.filter(f => !st.level || f.level === st.level), risky = r.commands.filter(c => c.changes).length;
    const place = p => {
      const where = [p.page ? `page ${p.page}` : "", p.line ? `line ${p.line}` : ""].filter(Boolean).join(", ");
      return where || p.quote || p.note ? `<li>${p.line ? `<button class="mc-line" data-line="${p.line}" title="Show it in the document">${where}</button> ` : ""}${p.quote ? `<code>${esc(p.quote)}</code>` : ""}${p.note ? ` <span class="mc-note">${esc(p.note)}</span>` : ""}
        ${p.fix ? `<div class="mc-fix">better: <code>${esc(p.fix)}</code> <button class="btn cb" data-copy="${esc(p.fix)}">copy</button></div>` : ""}</li>` : "";
    };
    out.innerHTML = `${back}<div class="mc-verdict ${r.verdict}"><b>${MC_VERDICT[r.verdict]}</b><span class="mc-title" title="${esc(r.name)}">${esc(r.title)}</span><span class="grow"></span>
        ${["error", "warn", "info"].filter(l => r.count[l]).map(l => `<button class="mc-n ${l}${st.level === l ? " on" : ""}" data-level="${l}" title="Show only these">${MC_LEVEL[l][0]} ${r.count[l]} ${l === "error" ? "to fix" : l === "warn" ? "to check" : r.count[l] === 1 ? "suggestion" : "suggestions"}</button>`).join("")}</div>
      ${r.sections.length ? `<div class="mc-secs">${r.sections.map(s => `<span class="${s.line || s.commands ? "has" : "no"}"${s.line ? ` data-line="${s.line}"` : ""}>${s.line || s.commands ? "✓" : "–"} ${esc(s.name)}${s.commands ? ` <small>${s.commands} command${s.commands === 1 ? "" : "s"}</small>` : ""}</span>`).join("")}</div>` : ""}
      ${r.notes.map(n => `<p class="muted small">${esc(n)}</p>`).join("")}
      ${r.reference ? `<p class="small">Compared with <b>${esc(r.reference.title)}</b>: ${r.reference.same} of ${r.reference.commands} commands the same, ${r.reference.differs} differ, ${r.reference.missing} missing.</p>` : ""}
      ${shown.map(f => { const ps = f.places.map(place).filter(Boolean); return `<div class="mc-f ${f.level}"><span class="mc-n ${f.level}" title="${MC_LEVEL[f.level][1]}">${MC_LEVEL[f.level][0]}</span><div><b>${esc(f.title)}</b>${ps.length > 1 ? ` <span class="muted small">${ps.length} places</span>` : ""}
        <div class="mc-why">${esc(f.why)} ${esc(f.fix)}</div>${ps.length ? `<ul>${ps.slice(0, 5).join("")}</ul>${ps.length > 5 ? `<details><summary>${ps.length - 5} more</summary><ul>${ps.slice(5).join("")}</ul></details>` : ""}` : ""}</div></div>`; }).join("")}
      ${r.commands.length ? `<details class="mc-cmds"><summary>All ${r.commands.length} commands in order, ${risky} change something</summary><table>${r.commands.map(c => `<tr><td><button class="mc-line" data-line="${c.line}">${c.line}</button></td><td class="small">${esc(c.section)}${c.step ? " " + esc(c.step) : ""}</td><td>${riskTag(c.risk)}</td><td><code>${esc(c.text)}</code><div class="muted small">${esc(c.does)}</div></td></tr>`).join("")}</table></details>` : ""}
      ${r.related.length ? `<p class="small">Similar in Memory: ${r.related.map(x => `<button class="mc-line" data-kb="${esc(x.doc)}">${esc(x.title)}</button>`).join(" · ")}</p>` : ""}
      <details class="mc-doc"><summary>The document as DVSynq read it</summary><pre class="kbdoc"></pre></details>
      <p class="muted small">${esc(st.limit)}</p>`;
    buttons();
  }
  function showLine(n) {
    const d = q(".mc-doc"), pre = $("pre", d), r = cur(), bad = new Map();
    if (!pre.childElementCount) {
      r.findings.forEach(f => f.places.forEach(p => { if (p.line && bad.get(p.line) !== "error") bad.set(p.line, f.level); }));
      pre.innerHTML = r.text.split("\n").slice(0, 20000).map((l, i) => `<span data-n="${i + 1}" class="${bad.has(i + 1) ? "mc-" + bad.get(i + 1) : ""}"><i>${i + 1}</i>${esc(l) || " "}</span>`).join("");
    }
    if (!n) return;
    d.open = true;
    $$(".hl", pre).forEach(x => x.classList.remove("hl"));
    const el = $(`[data-n="${n}"]`, pre); if (el) { el.classList.add("hl"); el.scrollIntoView({ block: "center" }); }
  }
  async function report(save) {
    const r = await post("/api/mop/report", { results: (st.open < 0 ? st.results : [cur()]).map(x => ({ ...x, text: "" })), save });
    if (save) toast("Saved " + r.files.join(", "), "ok"); else { clipWrite(r.text); toast("Report copied", "ok", "", 1500); }
  }
  /** Brain reads the document itself, with the result of the rules and what Memory says. Only then does the text leave this PC. */
  async function brain() {
    const r = cur(), ref = q("#mc-ref").value, from = (r.source || "").split(":")[0];
    let arg = from === "user" ? `doc "${r.source}"` : from === "document" ? `file "${r.source.slice(9)}"` : "";
    if (!arg) { addFiles([st.what.files ? st.what.files.find(f => f.name === r.name) : new File([st.what.text], "pasted_mop.txt", { type: "text/plain" })]); arg = "the attached file"; }
    const ok = await askAgent(`Review this MOP: ${arg}${ref ? `, with reference "${ref}"` : ""}. Call validate_mop, then read the whole document. Look for what rules cannot find: wrong order, commands that do not do what the step says, a rollback that does not undo every change, checks that would not notice a failure, risks that are not mentioned. Compare it with related documents in my knowledge base (kb_search) and cite them. Do not run any command of the MOP. Give a verdict, a table (line, problem, correction) and the corrected literal commands.`);
    return ok;
  }
  q("#mc-doc").onchange = e => { const v = e.target.value; if (v) { q("#mc-pasted").hidden = true; run({ sources: v === "*" ? mops.map(d => d.id) : [v] }); } };
  q("#mc-ref").onchange = () => run();
  q("#mc-attach").onclick = () => q("#mc-file").click();
  const files = list => { if (list.length) { q("#mc-doc").value = ""; q("#mc-pasted").hidden = true; run({ files: [...list] }); } };
  q("#mc-file").onchange = e => { files([...e.target.files]); e.target.value = ""; };
  q("#mc-paste").onclick = () => { const p = q("#mc-pasted"); p.hidden = !p.hidden; if (!p.hidden) q("#mc-text").focus(); };
  q("#mc-go").onclick = () => { const text = q("#mc-text").value; if (!text.trim()) return toast("Paste the text first", "warn"); q("#mc-doc").value = ""; run({ text }); };
  const box = $(".modal", m.el);
  box.addEventListener("dragover", e => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); e.stopPropagation(); box.classList.add("mc-drag"); } });
  box.addEventListener("dragleave", e => { if (!box.contains(e.relatedTarget)) box.classList.remove("mc-drag"); });
  box.addEventListener("drop", e => { box.classList.remove("mc-drag"); if (e.dataTransfer.files.length) { e.preventDefault(); e.stopPropagation(); files([...e.dataTransfer.files]); } });
  out.addEventListener("click", e => {
    const t = e.target.closest("[data-line],[data-level],[data-back],[data-copy],[data-kb],[data-i]"); if (!t) return;
    const d = t.dataset;
    if (d.line) showLine(+d.line);
    else if (d.level) { st.level = st.level === d.level ? "" : d.level; draw(); }
    else if (d.back !== undefined) { st.open = -1; st.level = ""; draw(); }
    else if (d.copy) { clipWrite(d.copy); toast("Copied", "ok", "", 1000); }
    else if (d.kb) mopCheck(d.kb);
    else { st.open = +d.i; draw(); box.querySelector(".mb").scrollTop = 0; }
  });
  out.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.dataset.i) { st.open = +e.target.dataset.i; draw(); } });
  out.addEventListener("toggle", e => { if (e.target.classList.contains("mc-doc") && e.target.open) showLine(0); }, true);
  if (src) { q("#mc-doc").value = src; await run({ sources: [src] }); }
  if (opt.files) files(opt.files);
  return m;
}
