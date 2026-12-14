import httpx
import phonenumbers
from phonenumbers import carrier, geocoder, timezone, number_type, PhoneNumberType

META = {
    "name": "phone",
    "category": "osint",
    "description": "carrier, region, line type, google dorks, messenger presence",
    "fields": [
        {"key": "target", "label": "Phone number", "placeholder": "+919876543210", "required": True},
        {"key": "region", "label": "Fallback region", "placeholder": "IN"},
    ],
}

TYPES = {v: k for k, v in vars(PhoneNumberType).items() if not k.startswith("_")}


def _dorks(e164, nat):
    q = f'"{nat}" OR "{e164}"'
    return [f"https://www.google.com/search?q={q}+{s}" for s in
            ["", "+site:facebook.com", "+site:linkedin.com", "+site:instagram.com",
             "+filetype:pdf", "+(resume+OR+cv)", "+(address+OR+email)"]]


async def _presence(digits):
    out = {}
    async with httpx.AsyncClient(timeout=9, follow_redirects=True,
                                 headers={"User-Agent": "Mozilla/5.0"}) as c:
        for name, url in [("whatsapp", f"https://wa.me/{digits}"),
                          ("telegram", f"https://t.me/+{digits}")]:
            try:
                r = await c.get(url)
                out[name] = "likely" if r.status_code == 200 else f"http {r.status_code}"
            except Exception as e:
                out[name] = f"err {type(e).__name__}"
    return out


async def run(target, opts, emit):
    try:
        n = phonenumbers.parse(target, opts.get("region") or None)
    except Exception as e:
        emit(f"[!] parse failed: {e}")
        return {"error": str(e)}

    e164 = phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.E164)
    nat = phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.NATIONAL)
    emit(f"[+] parsed {e164}")

    res = {
        "target": target,
        "e164": e164,
        "national": nat,
        "valid": phonenumbers.is_valid_number(n),
        "possible": phonenumbers.is_possible_number(n),
        "country": geocoder.description_for_number(n, "en") or None,
        "carrier": carrier.name_for_number(n, "en") or None,
        "timezones": list(timezone.time_zones_for_number(n)),
        "line_type": TYPES.get(number_type(n)),
    }
    emit(f"[+] carrier={res['carrier']} region={res['country']} type={res['line_type']}")
    emit("[*] checking messenger presence...")
    res["presence"] = await _presence(e164.lstrip("+"))
    emit(f"[+] presence: {res['presence']}")
    res["dorks"] = _dorks(e164, nat)
    emit(f"[+] {len(res['dorks'])} dorks ready")
    return res
