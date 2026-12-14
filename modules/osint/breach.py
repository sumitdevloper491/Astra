import httpx

from app import config

META = {
    "name": "breach",
    "category": "osint",
    "description": "breach check for email via HIBP",
    "fields": [
        {"key": "target", "label": "Email", "placeholder": "a@b.com", "required": True},
    ],
}


async def run(target, opts, emit):
    key = opts.get("key") or config.get("hibp")
    if not key:
        return {"error": "HIBP key missing - config.json mein 'hibp' daalo"}

    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(f"https://haveibeenpwned.com/api/v3/breachedaccount/{target}",
                        headers={"hibp-api-key": key, "User-Agent": "astra"})

    if r.status_code == 404:
        emit("[+] clean - koi breach nahi")
        return {"target": target, "breaches": []}
    if r.status_code == 200:
        d = r.json()
        emit(f"[!] {len(d)} breaches")
        for b in d:
            emit(f"  {b['Name']} ({b.get('BreachDate')}) - {b.get('DataClasses')}")
        return {"target": target,
                "breaches": [{"name": b["Name"], "date": b.get("BreachDate"),
                              "classes": b.get("DataClasses")} for b in d]}
    return {"error": f"http {r.status_code}"}
