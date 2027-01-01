"""Is there a newer version? Asked only when the user clicks on it. Nothing is downloaded or installed here."""
from __future__ import annotations

import re

API = "https://api.github.com/repos/dheer629/DVSynq/releases/latest"
PAGE = "https://github.com/dheer629/DVSynq/releases/latest"


def number(v: str) -> tuple[int, ...]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(v or "").strip())
    if not m:
        raise ValueError("no version number in the answer")
    return tuple(int(x) for x in m.groups())


def read(d: dict, mine: str) -> dict:
    tag = str(d.get("tag_name") or "")
    new = number(tag)
    names = [str(a.get("name") or "") for a in d.get("assets") or [] if isinstance(a, dict)]
    return {"mine": mine, "latest": ".".join(map(str, new)), "newer": new > number(mine), "date": str(d.get("published_at") or "")[:10],
            "notes": str(d.get("body") or "")[:4000], "ready": any(n.startswith("DVSynq-Setup-") for n in names), "page": PAGE}


async def latest(mine: str, **net) -> dict:
    import aiohttp
    async with aiohttp.ClientSession(trust_env=True, timeout=aiohttp.ClientTimeout(total=20), headers={"User-Agent": "DVSynq", "Accept": "application/vnd.github+json"}) as s:
        async with s.get(API, **net) as r:
            if r.status != 200:
                raise ValueError(f"GitHub answered {r.status}")
            return read(await r.json(content_type=None), mine)
