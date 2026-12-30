"""Web search (DuckDuckGo HTML endpoint, no key needed) and page reading for the AI agent."""
from __future__ import annotations

import html
import re
import urllib.parse
from html.parser import HTMLParser

import aiohttp
import aiohttp.abc

from . import guard

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36 DVSynq/1.0"


class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "head", "nav", "footer", "form"}
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "pre", "section", "article", "table", "dt", "dd"}

    def __init__(self):
        super().__init__()
        self.out, self.skip, self.title, self._in_title = [], 0, "", False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        if tag == "title":
            self._in_title = True
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag == "li":
            self.out.append("- ")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag == "title":
            self._in_title = False
        if tag in ("td", "th"):
            self.out.append(" | ")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self.skip:
            self.out.append(data)


def html_to_text(src: str) -> tuple[str, str]:
    p = _Text()
    try:
        p.feed(src)
    except Exception:
        pass
    txt = re.sub(r"[ \t\r\f\v]+", " ", "".join(p.out))
    txt = re.sub(r"\n\s*\n+", "\n\n", txt).strip()
    return p.title.strip(), txt


class _Outside(aiohttp.abc.AbstractResolver):
    """Resolves names, but not to this PC or the company network: a public page must not lead the AI there."""

    def __init__(self):
        self.real = aiohttp.ThreadedResolver()

    async def resolve(self, host, port=0, family=0):
        rows = await self.real.resolve(host, port, family)
        if any(guard.inner_ip(r["host"]) for r in rows):
            raise ValueError(f"{host} is an address of this PC or the company network")
        return rows

    async def close(self):
        await self.real.close()


async def fetch(url: str, max_chars: int = 20000, proxy: str | None = None, inner: bool = False) -> dict:
    """inner: the user has allowed this very address, which may be an internal one."""
    if not re.match(r"^https?://", url):
        url = "https://" + url
    first = guard.url_host(url)
    con = aiohttp.TCPConnector() if inner else aiohttp.TCPConnector(resolver=_Outside())
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40), trust_env=True, connector=con,
                                     headers={"User-Agent": UA}) as s:
        for _ in range(8):
            host = guard.url_host(url)
            if guard.inner_host(host) and not (inner and host == first):
                raise ValueError(f"The page leads to {host}, an address of this PC or the company network. It was not opened")
            async with s.get(url, proxy=proxy, allow_redirects=False) as r:
                to = r.headers.get("Location") if r.status in (301, 302, 303, 307, 308) else None
                if to:
                    url = urllib.parse.urljoin(url, to)
                    if not re.match(r"^https?://", url, re.I):
                        raise ValueError("The page leads to something that is not a web page")
                    continue
                ctype = r.headers.get("Content-Type", "")
                raw = await r.content.read(5_000_000)
                body = raw.decode(r.charset or "utf-8", "replace")
                status, final = r.status, str(r.url)
                break
        else:
            raise ValueError("Too many redirections")
    if "html" in ctype or body.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
        title, text = html_to_text(body)
    else:
        title, text = "", body
    return {"url": final, "status": status, "title": title, "content_type": ctype, "chars": len(text),
            "text": text[:max_chars], "truncated": len(text) > max_chars}


async def search(query: str, max_results: int = 8, proxy: str | None = None) -> dict:
    url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query})
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30), trust_env=True,
                                     headers={"User-Agent": UA}) as s:
        async with s.get(url, proxy=proxy) as r:
            page, status = await r.text(), r.status
    return {"query": query, "results": results_of(page, status, max_results), "engine": "duckduckgo"}


def results_of(page: str, status: int = 200, max_results: int = 8) -> list[dict]:
    """The hits of a result page. A page that asks for a human, or anything else without hits, is not "nothing found"."""
    results = []
    for m in re.finditer(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>(.*?)(?=<a[^>]+class="result__a"|$)', page, re.S):
        href, title, rest = m.groups()
        if "uddg=" in href:
            href = urllib.parse.unquote(urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("uddg", [href])[0])
        sn = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', rest, re.S)
        results.append({"title": html.unescape(re.sub(r"<[^>]+>", "", title)).strip(), "url": href,
                        "snippet": html.unescape(re.sub(r"<[^>]+>", "", sn.group(1))).strip() if sn else ""})
        if len(results) >= max_results:
            break
    if not results and not re.search(r"no results found|result--no-result|no-results", page, re.I):
        why = f"HTTP {status}" if status != 200 else "it asks to prove that you are human" if re.search(r"anomaly|challenge|captcha|bots", page, re.I) else "its page could not be read"
        raise RuntimeError(f"The search engine (DuckDuckGo) gave no answer: {why}. Searching again will not help now. Open a page whose address you know with fetch_url, or ask the user.")
    return results
