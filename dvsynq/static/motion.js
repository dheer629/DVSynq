/* Motion of the window: small, short, and never in the terminal text. One switch turns all of it off (Settings → General → Motion, or Windows itself).
   Holding a button to confirm works without motion too: it is there for safety. */
"use strict";

const Motion = {
  still: matchMedia("(prefers-reduced-motion: reduce)"),
  get on() { return document.documentElement.classList.contains("motion"); },
  /** set: "on", "off" or "auto" = as Windows says */
  apply(set) { document.documentElement.classList.toggle("motion", set === "on" || (set !== "off" && !this.still.matches)); },
};
Motion.apply("auto");
Motion.still.addEventListener("change", () => Motion.apply(typeof S === "undefined" ? "auto" : S.settings?.motion));
const EASE = "cubic-bezier(.2,.8,.2,1)", SPRING = "cubic-bezier(.3,1.5,.5,1)";

// ---- the mark of the chosen tab glides from the old one to the new one. Lists that are drawn again go on where they were.
const glides = new Map();                       // name of the list -> { el, box, key, from, t0 }
function glideFrom(name, el, key) {
  if (!el) return void glides.delete(name);
  const bar = el.parentElement, r = el.getBoundingClientRect(), b = bar.getBoundingClientRect();
  const box = { x: r.left - b.left + bar.scrollLeft, y: r.top - b.top + bar.scrollTop, w: r.width, h: r.height }, was = glides.get(name), now = performance.now(), D = 230;
  if (!r.width) return void glides.delete(name);
  let from = null, t0 = now;
  if (was && was.key !== key) from = was.box; else if (was?.from && now - was.t0 < D) { if (was.el === el) return; ({ from, t0 } = was); }
  glides.set(name, { el, box, key, from, t0 });
  if (!Motion.on || !from || Math.hypot(from.x - box.x, from.y - box.y) < 2) return;
  $$g(":scope > .glide", el).forEach(x => x.remove());
  const cs = getComputedStyle(el), i = document.createElement("i"); i.className = "glide"; i.setAttribute("aria-hidden", "true");
  Object.assign(i.style, { background: cs.background, borderRadius: cs.borderRadius, borderStyle: cs.borderStyle, borderWidth: cs.borderWidth, borderColor: cs.borderColor });
  el.classList.add("gliding"); el.append(i);
  const a = i.animate([{ transform: `translate(${from.x - box.x}px,${from.y - box.y}px)`, width: from.w + "px", height: from.h + "px" }, { transform: "none", width: box.w + "px", height: box.h + "px" }], { duration: D, easing: EASE });
  a.currentTime = now - t0;
  a.onfinish = a.oncancel = () => { i.remove(); el.classList.remove("gliding"); };
}
const $$g = (q, r) => [...r.querySelectorAll(q)];
/** Pages of a window and rows of choices keep their elements, so one listener is enough. */
document.addEventListener("click", e => {
  const b = e.target.closest?.(".mtabs button,.seg button"), bar = b?.parentElement; if (!bar) return;
  const name = bar.dataset.glide ||= "g" + (++glideNo), on = () => $$g(".active,.on,[aria-checked=true]", bar)[0], was = on(); if (was) glideFrom(name, was, $$g("button", bar).indexOf(was));
  requestAnimationFrame(() => { const n = bar.isConnected && on(); if (n) glideFrom(name, n, $$g("button", bar).indexOf(n)); });
}, true);
let glideNo = 0;

// ---- menus and windows open from the place that was clicked
let lastPoint = null;
document.addEventListener("pointerdown", e => { lastPoint = { x: e.clientX, y: e.clientY, t: performance.now() }; }, true);
function growFrom(el, x, y, small = .92, ms = 130) {
  if (!Motion.on) return;
  const r = el.getBoundingClientRect(), k = (v, a, n) => Math.max(0, Math.min(n, v - a));
  el.style.transformOrigin = `${k(x, r.left, r.width)}px ${k(y, r.top, r.height)}px`;
  el.animate([{ transform: `scale(${small})`, opacity: .3 }, { transform: "none", opacity: 1 }], { duration: ms, easing: EASE });
}
const growWindow = el => { const p = lastPoint && performance.now() - lastPoint.t < 700 ? lastPoint : { x: innerWidth / 2, y: innerHeight / 2 }; growFrom(el, p.x, p.y, .965, 150); };

// ---- switches are squeezed while the knob moves
document.addEventListener("click", e => {
  const s = e.target.closest?.("[role=switch]"); if (!s || !Motion.on) return;
  s.classList.remove("squash"); void s.offsetWidth; s.classList.add("squash"); setTimeout(() => s.classList.remove("squash"), 320);
}, true);

// ---- the main button leans a little towards the mouse
let pulled = null;
document.addEventListener("pointermove", e => {
  if (e.pointerType !== "mouse") return;
  const b = e.buttons || !Motion.on ? null : e.target.closest?.(".btn.primary:not(:disabled):not(.busy)");
  if (pulled && pulled !== b) { pulled.style.translate = ""; pulled = null; }
  if (!b) return;
  const r = b.getBoundingClientRect(), at = (b.style.translate || "0 0").split(" ").map(parseFloat), dx = e.clientX - (r.left - at[0] + r.width / 2), dy = e.clientY - (r.top - (at[1] || 0) + r.height / 2);
  b.style.translate = `${(dx / r.width * 7).toFixed(1)}px ${(dy / r.height * 4).toFixed(1)}px`; pulled = b;
}, { passive: true });
document.addEventListener("pointerleave", () => { if (pulled) pulled.style.translate = ""; pulled = null; });

// ---- a button shows that its work goes on, and how far it is
let asks = 0;                                    // questions asked so far: an answer "no" is not a finished job
function working(b) {
  if (b instanceof Event) b = b.type === "click" || b.type === "submit" ? (b.submitter || b.target.closest?.(".btn")) : null;
  if (!(b instanceof Element) || !b.matches(".btn") || b.classList.contains("busy")) return () => { };
  const asked = asks, timer = setTimeout(() => { if (asked !== asks) return; b.classList.add("busy"); b.setAttribute("aria-busy", "true"); }, 200);          // what is done at once needs no sign
  return ok => {
    clearTimeout(timer); if (!b.classList.contains("busy")) return;
    b.classList.remove("busy"); b.removeAttribute("aria-busy"); b.style.removeProperty("--p");
    if (ok && asked === asks) { b.classList.add("did"); setTimeout(() => b.classList.remove("did"), 900); }
  };
}
const workingAt = (b, part) => b?.classList.contains("busy") && b.style.setProperty("--p", Math.round(Math.max(0, Math.min(1, part)) * 100) + "%");

// ---- grey lines where the data will be. The real ones take over by themselves when they come
function skeleton(box, rows = 7, what = "Loading") {
  box.innerHTML = `<div class="sk" role="status" aria-label="${what}">${Array.from({ length: rows }, (_, i) => `<div><i></i><b style="width:${[62, 44, 71, 38, 55, 66, 48][i % 7]}%"></b><b style="width:${[12, 9, 14][i % 3]}%"></b></div>`).join("")}</div>`;
  const o = new MutationObserver(() => {
    if (box.querySelector(":scope > .sk")) return;
    o.disconnect(); if (Motion.on) for (const c of box.children) c.animate([{ opacity: 0, transform: "translateY(3px)" }, { opacity: 1, transform: "none" }], { duration: 170, easing: "ease-out" });
  });
  o.observe(box, { childList: true });
}
const skeletonIfEmpty = (box, rows, what) => { if (!box.childElementCount) skeleton(box, rows, what); };

// ---- what is dragged tilts with its speed
function tilt(el, most = 11) {
  let x = null, v = 0, last = 0, raf = 0;
  const step = () => { v *= .86; el.style.rotate = Math.abs(v) < .15 ? "" : `${v.toFixed(2)}deg`; raf = Math.abs(v) < .15 || !el.isConnected ? 0 : requestAnimationFrame(step); };
  return { move(nx, t = performance.now()) {
    if (!Motion.on) return;
    if (x !== null) { const speed = (nx - x) / Math.max(4, t - last); v = Math.max(-most, Math.min(most, v * .7 + speed * most * .45)); raf ||= requestAnimationFrame(step); }
    x = nx; last = t;
  }, end() { cancelAnimationFrame(raf); el.style.rotate = ""; } };
}
/** The browser draws a dragged row as a fixed picture. This card follows the mouse instead, so it can tilt. */
function dragCard(e, html) {
  if (!Motion.on) return;
  const blank = document.createElement("canvas"); blank.width = blank.height = 1; e.dataTransfer.setDragImage(blank, 0, 0);
  const g = document.createElement("div"); g.className = "dghost drag-card"; g.innerHTML = html; g.style.left = "-999px"; document.body.append(g);
  const t = tilt(g), move = ev => { g.style.left = ev.clientX + 12 + "px"; g.style.top = ev.clientY + 8 + "px"; t.move(ev.clientX); };
  const end = () => { document.removeEventListener("dragover", move, true); document.removeEventListener("dragend", end, true); document.removeEventListener("drop", end, true); t.end(); g.remove(); };
  document.addEventListener("dragover", move, true); document.addEventListener("dragend", end, true); document.addEventListener("drop", end, true);
}

// ---- press and hold: for what cannot be undone. A click, or Enter pressed once too often, does nothing
const HOLD_MS = 799;
function holdButton(b, what = "do it") {
  b.classList.add("hold"); b.title = `Press and hold to ${what}. With the keyboard: hold Enter`; b.style.setProperty("--hold", HOLD_MS + "ms");
  let timer = 0, held = false;
  const stop = () => { clearTimeout(timer); timer = 0; b.classList.remove("holding"); };
  const start = () => { if (timer || b.disabled) return; b.classList.remove("nudge"); b.classList.add("holding"); timer = setTimeout(() => { stop(); if (!b.isConnected || b.disabled) return; held = true; b.click(); held = false; }, HOLD_MS); };
  b.addEventListener("pointerdown", e => { if (e.button === 0) start(); });
  for (const ev of ["pointerup", "pointerleave", "pointercancel", "blur"]) b.addEventListener(ev, stop);
  b.addEventListener("keydown", e => { if (e.key !== "Enter" && e.key !== " ") return; e.preventDefault(); e.stopPropagation(); if (!e.repeat) start(); });
  b.addEventListener("keyup", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); stop(); } });
  b.addEventListener("click", e => { if (held) return; e.preventDefault(); e.stopImmediatePropagation(); if (timer) return; b.classList.remove("nudge"); void b.offsetWidth; b.classList.add("nudge"); }, true);
  return b;
}
/** Asks before something is deleted. true only after the button was held. */
function holdAsk(text, verb = "Delete") {
  asks++; $$(".btn.busy").forEach(b => b.classList.remove("busy"));
  return new Promise(done => {
    let yes = false; const [head, ...rest] = text.split("\n");
    const m = modal(esc(head), rest.join("\n").trim() ? `<pre class="hold-what">${esc(rest.join("\n").trim())}</pre>` : `<p class="muted hold-what">Press and hold the button, or hold Enter.</p>`,
      [["Cancel", "", () => true], [verb, "danger", () => yes = true]], { cls: "hold-win", onclose: () => done(yes) });
    const [no, ok] = $$(".mf .btn", m.el); no.title = "Nothing is changed"; holdButton(ok, verb.toLowerCase()); setTimeout(() => ok.focus(), 0);
  });
}

// ---- the pin fills up like a glass
let pinNo = 0, pouring = "";
/** id: whose pin it is. The one that was just pinned is filled in front of your eyes. */
function pinMark(on, id = "") {
  const n = "pin" + (++pinNo), P = "M9 3.7h6l-.8 5.9 3.1 3.2H6.700l3.1-3.2z", fresh = on && id && pouring === id && Motion.on; if (fresh) setTimeout(() => { if (pouring === id) pouring = ""; }, 900);
  return `<svg class="ic pinm${on ? " full" : ""}${fresh ? " pour" : ""}" viewBox="0 0 24 24" aria-hidden="true"><clipPath id="${n}"><path d="${P}"/></clipPath><g clip-path="url(#${n})"><path class="liq" d="M-12 3q3-2 6 0t6 0 6 0 6 0 6 0 6 0 6 0 6 0V16h-48z"/></g><path d="${P}M12 12.800v7.7"/></svg>`;
}
