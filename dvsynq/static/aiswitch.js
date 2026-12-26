/* AI features on or off: View -> AI features, or Settings -> AI agent. aiOn() is in layout.js.
   Off hides every part with the class "ai-only", every menu entry, dialog button and palette line marked "ai", and closes the Brain panel.
   The engine refuses AI requests too (server.py, agent.client). Nothing is deleted: turned on again, all is as it was. */
"use strict";

function aiOffHint() { toast("AI features are off. Turn them on in View → AI features.", "warn"); }

let aiShown = null;                                        // what the window shows now
function applyAi() {
  const on = aiOn();
  if (on === aiShown) return;
  aiShown = on;
  document.documentElement.classList.toggle("ai-off", !on);
  try { localStorage.setItem("dvsynq_ai", on ? "on" : "off"); } catch (e) { /* private mode */ }
  if (!on && findPanel("agent").where !== "closed") { L.aiPanel = panelVisible("agent"); hidePanel("agent"); }
  else if (on && L.aiPanel) { L.aiPanel = false; showPanel("agent"); }
  if (typeof renderHero === "function") renderHero();
  if (typeof renderMultibar === "function") renderMultibar();
}
// returns what is set afterwards
async function setAi(on) {
  if (!on && S.agentBusy && !confirm("DVSynq Brain is working on a task. Stop it and turn off AI features?")) return true;
  S.settings = await post("/api/settings", { ai: { enabled: on } });
  applySettings();
  toast(on ? "AI features are on" : "AI features are off. View → AI features turns them on again.", "ok");
  return on;
}
