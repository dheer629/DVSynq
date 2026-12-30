"""Records what the end-to-end suites really touch: API routes, WebSocket messages, AI tools, and interface functions.
Used through PYTHONPATH=tests/e2e/trace with DVSYNQ_TRACE=<folder>. The product has no code for this."""
import atexit
import json
import os
import sys

OUT = os.environ.get("DVSYNQ_TRACE")
if OUT:
    os.makedirs(OUT, exist_ok=True)
    seen = {"routes": set(), "tools": set(), "ws": set(), "js": {}}

    cov, lit = None, {}                                 # DVSYNQ_COV=1: also which lines of Python and which characters of the window's code ran
    if os.environ.get("DVSYNQ_COV"):
        import coverage
        cov = coverage.Coverage(data_file=os.path.join(OUT, "py"), data_suffix=True, include=["*/dvsynq/*"])
        cov.start()

    def dump():
        if cov:
            cov.save()
            for f, b in lit.items():
                with open(os.path.join(OUT, f"{f}.{os.getpid()}.lit"), "wb") as fh:
                    fh.write(b)
        name = os.path.basename(sys.argv[0] or "py").replace(".py", "") + f"-{os.getpid()}.json"
        if seen["routes"] or seen["tools"] or seen["js"]:
            with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
                json.dump({k: sorted(v) if isinstance(v, set) else v for k, v in seen.items()}, fh)
    atexit.register(dump)

    class Hook:
        """Patches a module right after its normal import."""
        def find_spec(self, name, path, target=None):
            if name not in PATCH:
                return None
            fn = PATCH.pop(name)
            import importlib.util
            spec = importlib.util.find_spec(name)
            if not spec or not spec.loader:
                return None
            real = spec.loader.exec_module

            def run(mod):
                real(mod)
                fn(mod)
            spec.loader.exec_module = run
            return spec

    def aiohttp_urls(mod):
        old = mod.UrlDispatcher.resolve

        async def resolve(self, request):
            m = await old(self, request)
            res = getattr(getattr(m, "route", None), "resource", None)
            if res is not None:
                seen["routes"].add(f"{request.method.lower()} {res.canonical}")
            return m
        mod.UrlDispatcher.resolve = resolve

    def agent(mod):
        cls = next(c for c in vars(mod).values() if isinstance(c, type) and hasattr(c, "_call_tool"))
        old = cls._call_tool

        async def call(self, tc, *a, **k):
            r = await old(self, tc, *a, **k)
            ok = not (isinstance(r, dict) and (r.get("error") or r.get("rejected")))
            seen["tools"].add(tc["name"] + ("" if ok else " (refused or error)"))
            return r
        cls._call_tool = call

    def playwright(mod):
        new, close = mod.BrowserContext.new_page, mod.Browser.close
        live, poll = [], []

        async def often():                              # V8 forgets the counts of functions it has cleaned up: collect them often
            import asyncio
            while live:
                await asyncio.sleep(10)
                await take(last=False)

        async def new_page(self, *a, **k):
            pg = await new(self, *a, **k)
            try:
                cdp = await self.new_cdp_session(pg)
                await cdp.send("Profiler.enable")
                await cdp.send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})
                live.append((self, cdp))
                if len(live) == 1:
                    import asyncio
                    poll.append(asyncio.ensure_future(often()))
            except Exception as e:
                print("trace:", e, file=sys.stderr)
            return pg

        async def take(ctx=None, last=True):
            for c, cdp in list(live):
                if ctx is not None and c is not ctx:
                    continue
                if last:
                    live.remove((c, cdp))
                try:
                    r = await cdp.send("Profiler.takePreciseCoverage")
                except Exception:
                    continue
                for s in r["result"]:
                    if "/static/" not in s["url"] or "/vendor/" in s["url"]:
                        continue
                    if cov:
                        size = max(x["endOffset"] for fn in s["functions"] for x in fn["ranges"])
                        now = bytearray(size)
                        for fn in sorted(s["functions"], key=lambda x: (x["ranges"][0]["startOffset"], -x["ranges"][0]["endOffset"])):
                            for x in fn["ranges"]:
                                a, e = x["startOffset"], x["endOffset"]
                                now[a:e] = (b"\1" if x["count"] else b"\0") * (e - a)
                        n = s["url"].split("/static/")[1].split("?")[0]
                        size = max(size, len(lit.get(n, b"")))
                        was, fresh = (int.from_bytes(bytes(b).ljust(size, b"\0"), "big") for b in (lit.get(n, b""), now))
                        lit[n] = bytearray((was | fresh).to_bytes(size, "big"))
                    f = seen["js"].setdefault(s["url"].split("/static/")[1].split("?")[0], {})
                    for fn in s["functions"]:
                        rg = fn["ranges"][0]
                        key = f"{rg['startOffset']}-{rg['endOffset']} {fn['functionName']}"
                        f[key] = f.get(key, 0) + rg["count"]
        cclose = mod.BrowserContext.close

        def before(name):                               # a page load throws the counts of the page away: read them first
            fn = getattr(mod.Page, name)

            async def wrapped(self, *a, **k):
                await take(self.context, last=False)
                return await fn(self, *a, **k)
            setattr(mod.Page, name, wrapped)
        before("reload")
        before("goto")

        async def close_all(self, *a, **k):
            await take()
            for p in poll:
                p.cancel()
            dump()                                      # some suites end with os._exit
            return await close(self, *a, **k)

        async def close_ctx(self, *a, **k):
            await take(self)
            return await cclose(self, *a, **k)
        mod.BrowserContext.new_page, mod.Browser.close, mod.BrowserContext.close = new_page, close_all, close_ctx

    PATCH = {"aiohttp.web_urldispatcher": aiohttp_urls, "dvsynq.ai.agent": agent, "playwright.async_api._generated": playwright}
    sys.meta_path.insert(0, Hook())
