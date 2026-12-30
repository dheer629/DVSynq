"""Playwright's wait_for_function turns text into code inside the page. The page of DVSynq forbids that (Content-Security-Policy), so this asks from
outside, again and again. It also prints every time the page wanted something that its policy forbids: a button that does nothing would hide there."""
import asyncio
import time

from playwright import async_api as pw

_goto = pw.Page.goto


async def wait_for_function(self, expression, *, arg=None, timeout=30000, polling=None):
    end = time.time() + timeout / 1000
    while True:
        try:
            v = await self.evaluate(expression, arg)
        except pw.Error as e:                              # the page is just being loaded again
            if "context" not in str(e) and "navigat" not in str(e):
                raise
            v = None
        if v:
            return v
        if time.time() > end:
            raise pw.TimeoutError(f"wait_for_function: not true after {timeout} ms: {str(expression)[:200]}")
        await asyncio.sleep(0.05)


async def goto(self, url, **kw):
    if not getattr(self, "_dvs_csp", None):
        self._dvs_csp = True
        self.on("console", lambda m: "Content Security Policy" in m.text and print("CSP-VIOLATION", m.text[:300], flush=True))
    return await _goto(self, url, **kw)

pw.Page.wait_for_function, pw.Page.goto = wait_for_function, goto
