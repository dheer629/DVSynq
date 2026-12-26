// Safe diagnosis uses an isolated endpoint. Never put model output into Brain or a terminal.
function safeDiagnosis() {
  const active = S.active && S.tabs.get(S.active);
  const previous = document.activeElement;
  const request = data => post("/api/insight/diagnosis", data);
  let review, result, source = "Pasted text";
  function discard() {
    if (review) request({action:"discard", review:review.review}).catch(() => {});
    review = result = null;
  }
  const modalView = modal("Insight · Safe diagnosis", `
    <div id="rca-entry">
      <strong>Investigate existing evidence</strong>
      <p>No shell commands, agent tools or automatic changes. ${aiOn() ? "Start locally and decide later whether to share with AI." : "The evidence is checked on this PC only."}</p>
      <label for="rca-question">Incident question (optional)</label>
      <input id="rca-question" maxlength="500" placeholder="Why did the worker restart after deployment?">
      <div class="rca-row"><label for="rca-input">Evidence in observed order</label>
        <button class="btn" id="rca-snapshot" ${active ? "" : "disabled"}>Use last 300 lines · ${esc(active?.info.title || "No active tab")}</button></div>
      <textarea id="rca-input" rows="11" spellcheck="false" placeholder="Paste logs, pod events or monitoring output. Remove confidential details."></textarea>
      <p id="rca-count"></p>
      <button class="btn primary" id="rca-preview">Review locally</button>
    </div>
    <div id="rca-review" hidden>
      <div class="rca-row"><strong id="rca-origin"></strong><button class="btn" id="rca-edit">Edit evidence</button></div>
      <div class="rca-columns">
        <section><h3>Masked input</h3><p id="rca-asked"></p><ol id="rca-lines" tabindex="0"></ol></section>
        <section><h3>Local signals</h3><div id="rca-signals"></div></section>
      </div>
      <section id="rca-share">
        <strong id="rca-provider"></strong>
        <p>Only the displayed question and numbered lines go to this provider. Masking can miss sensitive data. Review every line. Approval expires in 5 minutes.</p>
        <button id="rca-send" class="btn primary">Approve and send to AI</button>
      </section>
      <section id="rca-report" hidden></section>
      <div class="rca-row"><button class="btn" id="rca-copy">Copy report</button><button class="btn" id="rca-save">Save report (.txt)</button></div>
    </div>
    <p role="status" aria-live="polite" id="rca-status"></p>`, [], {
      cls:"rca", wide:true, onclose:() => { discard(); previous?.focus(); }
    });
  const el = modalView.el;
  const get = id => $("#rca-" + id, el);
  const input = get("input"), status = get("status");
  function count() {
    const lines = input.value.split(/\r?\n/).filter(x => x.trim()).length;
    get("count").textContent = source + " · " + lines + "/300 lines · " + input.value.length + "/24,000 characters";
    get("preview").disabled = !lines || lines > 300 || input.value.length > 24000;
  }
  input.oninput = () => { source = "Edited text"; count(); };
  count();
  function bind(id, fn) {
    const button = get(id);
    button.onclick = async () => {
      button.disabled = true;
      status.textContent = "";
      try { await fn(); } catch (e) { status.textContent = e.message; }
      finally { button.disabled = false; count(); }
    };
  }
  bind("snapshot", async () => {
    if (input.value && !confirm("Replace the current evidence with terminal output?")) return;
    const snap = await request({action:"snapshot", tab:active.id});
    source = "Snapshot · " + active.info.title;
    input.value = snap.text;
    input.focus();
  });
  const cite = refs => refs.map(n => `<button class="btn small" data-line="${n}" aria-label="Go to evidence line ${n}">L${n}</button>`).join(" ");
  el.addEventListener("click", e => {
    const n = e.target.dataset.line;
    if (!n) return;
    const line = get("lines").children[Number(n)-1];
    line.focus();
    line.scrollIntoView({block:"nearest"});
  });
  bind("preview", async () => {
    review = await request({action:"preview", question:get("question").value, text:input.value});
    if (!el.isConnected) { discard(); return; }
    get("entry").hidden = true;
    get("review").hidden = false;
    get("origin").textContent = source + " · " + review.captured;
    get("asked").textContent = review.payload.question;
    get("lines").innerHTML = Object.values(review.payload.evidence).map(s => `<li tabindex="-1">${esc(s)}</li>`).join("");
    get("signals").innerHTML = review.signals.map(s =>
      `<p><strong>${esc(s.label)}</strong> ${cite(s.evidence)}<br>${esc(s.verify)}</p>`).join("") ||
      "No known pattern matched. This does not establish service health.";
    get("provider").textContent = [review.provider, review.model, review.host].filter(Boolean).join(" · ");
    get("report").hidden = true;
    get("share").hidden = !aiOn();
    get("lines").focus();
  });
  bind("edit", () => {
    discard();
    get("entry").hidden = false;
    get("review").hidden = true;
    input.focus();
  });
  bind("send", async () => {
    get("edit").disabled = true;
    get("share").hidden = true;
    status.textContent = "Analyzing this snapshot. No commands can run.";
    try {
      result = await request({action:"analyze", review:review.review, approved:true});
      if (!el.isConnected) return;
      const r = result.report, area = get("report");
      area.hidden = false;
      area.innerHTML = `<h3>AI assessment · ${esc(review.provider)} / ${esc(result.model)}</h3>
        <p>Unverified hypotheses. Check the cited lines before drawing conclusions.</p><p>${esc(r.summary)}</p>
        ${r.hypotheses.map(h => `<p><strong>${esc(h.cause)}</strong> ${cite(h.evidence)}<br>
        <b>Alternative</b> · ${esc(h.alternative)}<br><b>Verify</b> · ${esc(h.verify)}</p>`).join("") || "<p>Insufficient evidence to propose a cause.</p>"}
        <p><b>Evidence gaps</b> · ${esc(r.gaps)}</p><p><b>Recovery review</b> · ${esc(r.recovery)}</p>`;
      status.textContent = "Analysis complete. No actions taken.";
      area.scrollIntoView({block:"nearest"});
    } finally { get("edit").disabled = false; }
  });
  function reportText() {
    const r = result?.report;
    return ["DVSynq Insight | Safe diagnosis", get("origin").textContent, review.payload.question,
      "LOCAL SIGNALS", get("signals").innerText,
      ...(r ? ["AI HYPOTHESES | Unverified | " + review.provider + " / " + result.model, r.summary,
        ...r.hypotheses.map(h => [h.cause + " [lines " + h.evidence.join(", ") + "]", "Alternative · " + h.alternative, "Verify · " + h.verify].join("\n")),
        "Gaps · " + r.gaps, "Recovery review · " + r.recovery] : []),
      "EVIDENCE | Observed order", ...Object.entries(review.payload.evidence).map(([n,s]) => n + ". " + s)].join("\r\n");
  }
  bind("copy", async () => { await clipWrite(reportText()); status.textContent = "Report copied."; });
  bind("save", () => download("DVSynq-Incident-" + Date.now() + ".txt", reportText()));
}
$("#agent-diagnosis").onclick = safeDiagnosis;
