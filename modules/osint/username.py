import asyncio
import pathlib

import httpx

META = {
    "name": "username",
    "category": "osint",
    "description": "username enumeration across platforms",
    "fields": [
        {"key": "target", "label": "Username", "placeholder": "johndoe", "required": True},
    ],
}

SITES = pathlib.Path(__file__).parent.parent.parent / "data" / "sites.txt"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}


async def run(target, opts, emit):
    if not SITES.exists():
        return {"error": "data/sites.txt missing"}
    rows = [l.strip().split("|") for l in SITES.read_text().splitlines() if "|" in l]
    emit(f"[*] probing {len(rows)} sites for '{target}'")
    hits = []
    sem = asyncio.Semaphore(12)

    async with httpx.AsyncClient(timeout=11, follow_redirects=True, headers=UA) as c:
        async def one(name, tpl, marker):
            url = tpl.replace("{u}", target)
            async with sem:
                try:
                    r = await c.get(url)
                except Exception as e:
                    emit(f"  [!] {name}: {type(e).__name__}")
                    return
                body = r.text[:9000].lower()
                found = r.status_code == 200 and marker.lower() not in body
                if found:
                    hits.append({"site": name, "url": url})
                    emit(f"  [FOUND] {name} -> {url}")
                else:
                    emit(f"  [-] {name}")

        await asyncio.gather(*(one(*r) for r in rows))

    emit(f"[+] {len(hits)}/{len(rows)} hits")
    return {"target": target, "found": len(hits), "profiles": hits,
            "note": "heuristic - verify manually"}
