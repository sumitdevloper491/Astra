import base64
import io

import httpx
import phonenumbers

from app import config

META = {
    "name": "upi",
    "category": "osint",
    "description": "phone -> UPI VPA candidates, QR, optional API validation",
    "fields": [
        {"key": "target", "label": "Phone number", "placeholder": "+919876543210", "required": True},
        {"key": "region", "label": "Region", "default": "IN"},
    ],
}

HANDLES = [
    "ybl", "ibl", "axl", "paytm", "ptsbi", "pthdfc", "ptaxis", "ptyes",
    "okhdfcbank", "okicici", "okaxis", "oksbi", "apl", "yapl", "rapl",
    "airtel", "freecharge", "jupiteraxis", "naviaxis", "slice", "fam",
    "superyes", "timecosmos", "waaxis", "wahdfcbank", "waicici", "wasbi",
]

BANKS = {
    "ybl": "PhonePe/Yes", "ibl": "PhonePe/IDFC", "axl": "PhonePe/Axis",
    "paytm": "Paytm", "okaxis": "Axis", "oksbi": "SBI", "okhdfcbank": "HDFC",
    "okicici": "ICICI", "airtel": "Airtel", "apl": "Amazon Pay",
}


async def _validate(vpa, cred, emit):
    if not cred or ":" not in cred:
        return None
    cid, secret = cred.split(":", 1)
    try:
        async with httpx.AsyncClient(timeout=12) as c:
            r = await c.post("https://prod.setu.co/api/upi-verification/upi-vpa",
                             headers={"x-client-id": cid, "x-client-secret": secret,
                                      "Content-Type": "application/json"},
                             json={"vpa": vpa})
        if r.status_code == 200:
            d = r.json()
            return {"name": d.get("name"), "bank": d.get("bankName") or d.get("bank")}
        emit(f"  [http {r.status_code}] {vpa}")
    except Exception as e:
        emit(f"  [err] {vpa}: {type(e).__name__}")
    return None


def _qr(text):
    try:
        import qrcode
        buf = io.BytesIO()
        qrcode.make(text).save(buf, "PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


async def run(target, opts, emit):
    try:
        n = phonenumbers.parse(target, opts.get("region") or "IN")
    except Exception as e:
        return {"error": str(e)}
    if not phonenumbers.is_valid_number(n):
        return {"error": "invalid number"}

    local = str(n.national_number)
    emit(f"[*] local part: {local}")

    cands = [f"{local}@{h}" for h in HANDLES]
    emit(f"[*] {len(cands)} VPA candidates")

    cred = opts.get("key") or config.get("setu")
    hits = []

    if cred:
        emit("[*] validating via Setu...")
        for vpa in cands:
            d = await _validate(vpa, cred, emit)
            if d and d.get("name"):
                h = vpa.split("@")[-1]
                link = f"upi://pay?pa={vpa}&am=1&cu=INR"
                hits.append({"vpa": vpa, "masked_name": d["name"],
                             "bank": d.get("bank") or BANKS.get(h), "link": link,
                             "qr": _qr(link)})
                emit(f"  [HIT] {vpa} - {d['name']} ({BANKS.get(h, '?')})")
    else:
        emit("[!] no key - candidates + QR only")
        for vpa in cands:
            link = f"upi://pay?pa={vpa}&am=1&cu=INR"
            hits.append({"vpa": vpa, "bank_guess": BANKS.get(vpa.split("@")[-1]),
                         "link": link, "qr": _qr(link)})

    emit(f"[+] {len(hits)} results")
    return {"target": target, "validated": bool(cred), "results": hits}
