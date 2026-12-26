/* AI features on or off: the button next to the logo, View -> AI features, or Settings -> AI agent. aiOn() is in layout.js.
   Off hides every part with the class "ai-only", every menu entry, dialog button and palette line marked "ai", and closes the Brain panel.
   The engine refuses AI requests too (server.py, agent.client). Nothing is deleted: turned on again, all is as it was. */
"use strict";

function aiOffHint() { toast("AI features are off. Turn them on with the AI button at the top left.", "warn"); }

let aiShown = null;                                        // what the window shows now
function applyAi() {
  const on = aiOn();
  if (on === aiShown) return;
  aiShown = on;
  document.documentElement.classList.toggle("ai-off", !on);
  try { localStorage.setItem("dvsynq_ai", on ? "on" : "off"); } catch (e) { /* private mode */ }
  if (!on && findPanel("agent").where !== "closed") { L.aiPanel = panelVisible("agent"); hidePanel("agent"); }
  else if (on && L.aiPanel) { L.aiPanel = false; showPanel("agent"); }
  const b = $("#ai-toggle"); b.setAttribute("aria-checked", on); b.setAttribute("aria-label", "AI features"); delete b._title;
  b.title = on ? "AI is ON. Click to turn off all AI features in every tab" : "AI is OFF in every tab. Nothing is sent to an AI. Click to turn it on";
  renderTabbar();
  if (typeof renderHero === "function") renderHero();
  if (typeof renderMultibar === "function") renderMultibar();
}
// returns what is set afterwards
async function setAi(on) {
  if (!on && S.agentBusy && !confirm("DVSynq Brain is working on a task. Stop it and turn off AI features?")) return true;
  const b = $("#ai-toggle"); b.disabled = true;
  try { S.settings = await post("/api/settings", { ai: { enabled: on } }); } finally { b.disabled = false; }
  applySettings();
  toast(on ? "AI features are on" : "AI features are off. The AI button at the top left turns them on again.", "ok");
  return on;
}
$("#ai-toggle").onclick = guard(() => setAi(!aiOn()));
