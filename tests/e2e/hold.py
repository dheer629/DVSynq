"""Buttons that must be held (static/motion.js), for suites about something else: a click on one is held long enough, and the window that asks before
something is deleted gets the answer of the suite's own dialog handler. How holding really works is tested in motion_sweep.py, without this."""
JS = """(() => {
  const later = window.setTimeout; window.setTimeout = (f, ms, ...a) => later(f, ms === 799 ? 0 : ms, ...a);           // HOLD_MS: no waiting here
  addEventListener("click", e => { const b = e.target.closest?.(".hold"); if (!b) return;
    if (!e.isTrusted && b.classList.contains("holding") === false && b.__due) { b.__due = 0; return; }
    e.stopImmediatePropagation(); e.preventDefault(); b.__due = 1; b.dispatchEvent(new PointerEvent("pointerdown", { button: 0 })); }, true);
  const seen = new WeakSet();
  new MutationObserver(() => { for (const w of document.querySelectorAll(".hold-win")) { const b = w.querySelector(".hold"); if (!b || seen.has(w) || window.__leaveHold) continue; seen.add(w);
    setTimeout(() => { if (confirm(w.querySelector(".mh").innerText.replace(/✕/, "").trim() + "\\n" + w.querySelector(".hold-what").innerText)) b.click(); else w.querySelector(".mf .btn").click(); }); } })
    .observe(document, { childList: true, subtree: true });
})();"""


async def held(ctx):
    await ctx.add_init_script(JS)
    return ctx
