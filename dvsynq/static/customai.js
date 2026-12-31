// Custom AI APIs and locally running AI: any OpenAI- or Anthropic-compatible endpoint (company gateway, another cloud,
// a model server on this PC or the LAN), saved by name and picked like a built-in provider ("custom:<id>").
"use strict";

const CUSTOM_AUTH_LABEL = { bearer: "Authorization: Bearer <key>", "api-key": "api-key: <key> (Azure, many gateways)",
  "x-api-key": "x-api-key: <key>", header: "Custom header name…", none: "No key (local server)" };

function providerLabel(id) {
  const p = S.settings?.ai?.profiles?.[id];
  const c = p?.custom;
  if (!c) return id;
  return `${c.local ? "🖥" : "★"} ${c.name}${c.local ? " (local)" : " (custom)"}`;
}

function customApiPayload(ov) {
  const headers = {};
  $("#ca-headers", ov).value.split("\n").map(x => x.trim()).filter(Boolean).forEach(l => {
    const i = l.indexOf(":"); if (i > 0) headers[l.slice(0, i).trim()] = l.slice(i + 1).trim();
  });
  return { name: $("#ca-name", ov).value.trim(), base_url: $("#ca-url", ov).value.trim(), protocol: $("#ca-proto", ov).value,
    auth: $("#ca-auth", ov).value, header_name: $("#ca-hname", ov).value.trim(), headers, model: $("#ca-model", ov).value.trim() || "auto",
    verify_tls: $("#ca-tls", ov).checked, ca_file: $("#ca-ca", ov).value.trim(), kind: $("#ca-kind", ov).value,
    key_source: $("#ca-src", ov).value,
    sso_issuer: $("#ca-iss", ov).value.trim(), sso_authorize_url: $("#ca-aurl", ov).value.trim(), sso_token_url: $("#ca-turl", ov).value.trim(),
    sso_client_id: $("#ca-cid", ov).value.trim(), sso_scopes: $("#ca-scopes", ov).value.trim(), sso_redirect_uri: $("#ca-redir", ov).value.trim(),
    sso_params: $("#ca-params", ov).value.trim(), sso_token_use: $("#ca-use", ov).value,
    token_command: $("#ca-cmd", ov).value.trim(), token_json_field: $("#ca-jf", ov).value.trim(), token_ttl: (+$("#ca-ttl", ov).value || 5) * 60 };
}

// api: an existing custom definition (from the profile) or a prefilled new one; done(providerId) after saving.
function customApiDlg(def = {}, done = () => {}, autoSignin = false) {
  const editing = !!def.id;
  const pid = editing ? "custom:" + def.id : "custom:draft";
  const keySaved = editing && S.settings.ai.profiles[pid]?.key_source === "saved";
  const hdrs = Object.keys(def.headers || {}).length ? Object.entries(def.headers).map(([k, v]) => `${k}: ${v}`).join("\n")
    : (def.header_keys || []).map(k => `${k}: ••••`).join("\n");
  modal(editing ? "Edit custom AI API" : "Add custom AI API", `<div class="form">
    <label>Name</label><input id="ca-name" value="${esc(def.name || "")}" placeholder="Company AI gateway">
    <label>Base URL</label><input id="ca-url" value="${esc(def.base_url || "")}" placeholder="https://ai.example.com/v1   or   http://127.0.0.1:11434/v1" spellcheck="false">
    <label>Protocol</label><select id="ca-proto"><option value="openai">OpenAI-compatible (/chat/completions)</option><option value="anthropic">Anthropic Messages (/messages)</option></select>
    <label>Send key as</label><select id="ca-auth">${Object.entries(CUSTOM_AUTH_LABEL).map(([k, l]) => `<option value="${k}">${esc(l)}</option>`).join("")}</select>
    <label>Header name</label><input id="ca-hname" value="${esc(def.header_name || "")}" placeholder="X-Gateway-Key" spellcheck="false">
    <label>Credentials</label><select id="ca-src"><option value="key">API key</option><option value="sso">Browser sign-in (company SSO, OAuth / OpenID Connect)</option><option value="command">Token printed by a command (company CLI)</option></select>
    <label class="src-key">API key</label><input class="src-key" id="ca-key" type="password" autocomplete="off" placeholder="${keySaved ? "saved in the vault · leave empty to keep" : "optional for local servers"}">
    <label class="src-sso">Issuer URL</label><input class="src-sso" id="ca-iss" value="${esc(def.sso_issuer || "")}" spellcheck="false" placeholder="https://login.example.com/TENANT/v2.0  (OpenID discovery)">
    <label class="src-sso">Client ID</label><input class="src-sso" id="ca-cid" value="${esc(def.sso_client_id || "")}" spellcheck="false" placeholder="client ID of your organisation's app registration">
    <label class="src-sso">Scopes</label><input class="src-sso" id="ca-scopes" value="${esc(def.sso_scopes || "openid profile offline_access")}" spellcheck="false" placeholder="openid profile offline_access api://APP-ID/.default">
    <label class="src-sso">Redirect URI</label><input class="src-sso" id="ca-redir" value="${esc(def.sso_redirect_uri || "http://localhost:8400/callback")}" spellcheck="false" title="Exactly as registered for the app; DVSynq listens on this port only while you sign in">
    <label class="src-sso">Send</label><select class="src-sso" id="ca-use"><option value="access">Access token</option><option value="id">ID token</option></select>
    <label class="src-sso">Sign-in</label><div class="src-sso" style="display:flex;gap:6px;align-items:center;flex-wrap:wrap"><button class="btn primary" type="button" id="ca-signin">Sign in</button><button class="btn" type="button" id="ca-signout">Sign out</button><span id="ca-ssost" class="small" role="status"></span></div>
    <label class="src-sso full"><details><summary>More sign-in options</summary><div class="form" style="margin-top:6px">
      <label>Authorize URL</label><input id="ca-aurl" value="${esc(def.sso_authorize_url || "")}" spellcheck="false" placeholder="only if there is no discovery document">
      <label>Token URL</label><input id="ca-turl" value="${esc(def.sso_token_url || "")}" spellcheck="false">
      <label>Client secret</label><input id="ca-csec" type="password" autocomplete="off" placeholder="only for confidential apps · kept in the vault">
      <label>Extra parameters</label><textarea id="ca-params" rows="2" spellcheck="false" placeholder="one per line, e.g. prompt=select_account&#10;domain_hint=example.com">${esc(def.sso_params || "")}</textarea></div></details></label>
    <label class="src-cmd">Command</label><input class="src-cmd" id="ca-cmd" value="${esc(def.token_command || "")}" spellcheck="false" placeholder="the command that prints a token, e.g. mycli auth token">
    <label class="src-cmd">JSON field</label><input class="src-cmd" id="ca-jf" value="${esc(def.token_json_field || "")}" spellcheck="false" placeholder="if it prints JSON, e.g. accessToken (blank = plain text)">
    <label class="src-cmd">Reuse for (min)</label><input class="src-cmd" id="ca-ttl" type="number" min="1" value="${Math.round((def.token_ttl || 300) / 60)}" title="Used when the token carries no expiry">
    <label>Extra headers</label><textarea id="ca-headers" rows="2" spellcheck="false" placeholder="one per line, e.g. X-Tenant: ops&#10;Values are stored with the settings; use the API key field for secrets">${esc(hdrs)}</textarea>
    <label>Model</label><div><div style="display:flex;gap:6px"><input id="ca-model" value="${esc(def.model || "auto")}" spellcheck="false"><button class="btn" type="button" id="ca-browse">Browse…</button></div>
      <select id="ca-mlist" class="hidden" size="6" style="width:100%;margin-top:4px"></select></div>
    <label>TLS</label><div><label class="chk" style="display:inline-flex;gap:6px"><input type="checkbox" id="ca-tls" ${def.verify_tls === false ? "" : "checked"}> verify the server certificate</label>
      <input id="ca-ca" value="${esc(def.ca_file || "")}" placeholder="Company CA file (.pem), optional" style="margin-top:4px"></div>
    <input type="hidden" id="ca-kind" value="${esc(def.kind || "")}">
    <span></span><div><button class="btn" type="button" id="ca-test">Test connection</button> <span id="ca-res" class="small" role="status"></span></div>
    <p class="small muted" style="grid-column:1/-1">Works with Ollama, LM Studio, llama.cpp, vLLM, Jan, LocalAI, LiteLLM, Azure-style and company gateways, and any other OpenAI- or Anthropic-compatible API. A server on this PC (127.0.0.1) is reached directly, never through a proxy, and nothing leaves the PC. Redaction and subscriber-ID masking still apply.</p></div>`,
  [["Delete", "danger" + (editing ? "" : " hidden"), async () => {
      if (!await holdAsk(`Delete custom API "${def.name}"?\nIts saved key is removed too.`)) return false;
      const r = await post("/api/ai/custom", { action: "delete", id: def.id });
      S.settings.ai = r.ai; done(null); return true; }],
   ["Save", "", async ov => save(ov, false)],
   ["Save and use", "primary", async ov => save(ov, true)]],
  { wide: true, onopen: ov => {
      $("#ca-proto", ov).value = def.protocol || "openai";
      $("#ca-src", ov).value = def.key_source || "key";
      $("#ca-use", ov).value = def.sso_token_use || "access";
      const syncSrc = () => { const v = $("#ca-src", ov).value;
        $$(".src-key", ov).forEach(x => x.classList.toggle("hidden", v !== "key"));
        $$(".src-sso", ov).forEach(x => x.classList.toggle("hidden", v !== "sso"));
        $$(".src-cmd", ov).forEach(x => x.classList.toggle("hidden", v !== "command"));
        if (v !== "key" && $("#ca-auth", ov).value === "none") $("#ca-auth", ov).value = "bearer"; };
      $("#ca-src", ov).onchange = syncSrc; syncSrc();
      const ssoStatus = async () => {
        const el = $("#ca-ssost", ov); if (!editing) { el.textContent = "Save first, then sign in."; return; }
        const r = await api("/api/ai/sso", { body: { id: def.id, action: "status" }, throws: false });
        el.className = "small " + (r.signed_in ? "ok-t" : r.signin === "error" ? "fail-t" : "");
        el.textContent = r.signin === "running" ? "Waiting for the browser…" : r.signin === "error" ? r.message
          : r.signed_in ? `Signed in${r.user ? " as " + r.user : ""} · ${r.refreshable ? "renews automatically" : "valid until " + new Date(r.expires * 1000).toLocaleTimeString()}` : "Not signed in";
        return r;
      };
      ssoStatus().then(r => { if (autoSignin && editing && !r?.signed_in) $("#ca-signin", ov).click(); });
      $("#ca-signin", ov).onclick = guard(async () => {
        if (!editing) { toast("Save the API first, then sign in.", "warn"); return; }
        const r = await api("/api/ai/sso", { body: { id: def.id, action: "start" }, throws: false });
        if (r.error) { toast(r.error, "error"); return; }
        if (r.url) $("#ca-ssost", ov).innerHTML = `Waiting for the browser… <a href="#" id="ca-open">open the sign-in page</a>`;
        $("#ca-open", ov) && ($("#ca-open", ov).onclick = e => { e.preventDefault(); window.open(r.url); });
        for (let i = 0; i < 200 && ov.isConnected; i++) {
          await new Promise(res => setTimeout(res, 1500));
          const s = await api("/api/ai/sso", { body: { id: def.id, action: "status" }, throws: false });
          if (s.signin !== "running") { await ssoStatus(); break; }
        }
      });
      $("#ca-signout", ov).onclick = guard(async () => { await post("/api/ai/sso", { id: def.id, action: "signout" }); ssoStatus(); });
      $("#ca-auth", ov).value = def.auth || (def.local ? "none" : "bearer");
      const syncAuth = () => { $("#ca-hname", ov).disabled = $("#ca-auth", ov).value !== "header"; };
      $("#ca-auth", ov).onchange = syncAuth; syncAuth();
      const draft = () => ({ provider: pid, custom: customApiPayload(ov), api_key: $("#ca-key", ov).value.trim(), model: $("#ca-model", ov).value.trim() || "auto" });
      $("#ca-test", ov).onclick = guard(async () => {
        const res = $("#ca-res", ov); res.className = "small"; res.textContent = "Testing…";
        const r = await api("/api/ai/test", { body: draft(), throws: false });
        if (r.ok && r.model) $("#ca-model", ov).value = r.model;
        res.className = "small " + (r.ok ? "ok-t" : "fail-t");
        res.textContent = r.ok ? `Connected · ${r.model || ""} · ${r.seconds}s` : r.error;
      });
      $("#ca-browse", ov).onclick = guard(async () => {
        const sel = $("#ca-mlist", ov); sel.classList.remove("hidden"); sel.innerHTML = "<option>Loading…</option>";
        const r = await api("/api/ai/models", { body: draft(), throws: false });
        if (r.error) { sel.innerHTML = `<option>${esc(r.error.slice(0, 160))}</option>`; return; }
        sel.innerHTML = (r.models || []).map(m => `<option value="${esc(m.id)}">${esc(m.id)}</option>`).join("") || "<option>no models listed - type the model name</option>";
        sel.onchange = () => { if (sel.value) $("#ca-model", ov).value = sel.value; };
      });
    } });
  async function save(ov, use) {
    const body = { action: "save", api: { ...customApiPayload(ov), ...(editing ? { id: def.id } : {}) }, use };
    const k = $("#ca-key", ov).value.trim(); if (k) body.api_key = k;
    const cs = $("#ca-csec", ov).value.trim(); if (cs) body.sso_client_secret = cs;
    const r = await api("/api/ai/custom", { body, throws: false });
    if (r.error) { toast(r.error, "error"); return false; }
    S.settings.ai = r.ai;
    toast(`${body.api.name} saved${use ? " and selected" : ""}`, "ok");
    done(r.id, use);
    const saved = S.settings.ai.profiles[r.id]?.custom;
    if (saved && saved.key_source === "sso") setTimeout(() => customApiDlg(saved, done, true), 50);   // straight on to sign-in
    return true;
  }
}

// Scan this PC (or one host the user names) for model servers and add the chosen one as a custom API.
function localAiDlg(done = () => {}) {
  modal("Find local AI", `<div class="form">
    <label>Host</label><div style="display:flex;gap:6px"><input id="la-host" value="127.0.0.1" spellcheck="false" title="This PC, or one GPU box on your network"><button class="btn primary" type="button" id="la-scan">Scan</button></div>
    <p class="small muted" style="grid-column:1/-1">Checks the usual ports of Ollama (11434), LM Studio (1234), llama.cpp / LocalAI (8080), vLLM (8000), Jan (1337), text-generation-webui (5000), KoboldCpp (5001), GPT4All (4891), Open WebUI (3000), LiteLLM (4000) and Xinference (9997) on that one host only. Start the server and load a model first.</p>
    <div id="la-res" style="grid-column:1/-1"></div></div>`, [], { wide: true, onopen: ov => {
      const scan = guard(async () => {
        const res = $("#la-res", ov), host = $("#la-host", ov).value.trim() || "127.0.0.1";
        res.innerHTML = "<p class='muted'>Scanning " + esc(host) + "…</p>";
        const r = await api("/api/ai/discover", { body: { host }, throws: false });
        const found = r.found || [];
        if (r.error || !found.length) { res.innerHTML = `<p class="muted">${esc(r.error || "No model server answered on " + host + ". Start Ollama, LM Studio or another server, or add it by hand with + Add custom API.")}</p>`; return; }
        res.innerHTML = found.map((f, i) => `<div class="card" style="margin-bottom:8px"><div class="title">${esc(f.kind)} <span class="muted small">${esc(f.base_url)}</span></div>
          <div class="small">${f.needs_key ? "Needs an API key." : f.models.length + " model(s)"}</div>
          <div style="display:flex;gap:6px;margin-top:6px">${f.models.length ? `<select data-m="${i}" style="flex:1">${f.models.map(m => `<option>${esc(m)}</option>`).join("")}</select>` : ""}
          <button class="btn primary" data-add="${i}">Use this</button><button class="btn" data-edit="${i}">Edit first…</button></div></div>`).join("");
        res.onclick = guard(async e => {
          const i = e.target.dataset.add ?? e.target.dataset.edit; if (i === undefined) return;
          const f = found[+i], model = $(`[data-m="${i}"]`, ov)?.value || "auto";
          const def = { name: `${f.kind} (${host === "127.0.0.1" ? "this PC" : host}:${f.port})`, base_url: f.base_url, protocol: "openai",
            auth: f.needs_key ? "bearer" : "none", model, kind: f.kind, local: ["127.0.0.1", "localhost", "::1"].includes(host) };
          if (e.target.dataset.edit !== undefined || f.needs_key) { $("[data-close]", ov).click(); customApiDlg(def, done); return; }
          const r2 = await post("/api/ai/custom", { action: "save", api: def, use: true });
          S.settings.ai = r2.ai; toast(`${def.name} · ${model} selected`, "ok"); $("[data-close]", ov).click(); done(r2.id, true);
        });
      });
      $("#la-scan", ov).onclick = scan;
      $("#la-host", ov).onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); scan(); } };
      scan();
    } });
}
