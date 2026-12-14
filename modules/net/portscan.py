import asyncio
import re
import shutil

META = {
    "name": "portscan",
    "category": "network",
    "description": "TCP port scan with banner grab",
    "fields": [
        {"key": "target", "label": "Host / IP", "placeholder": "192.168.1.1", "required": True},
        {"key": "ports", "label": "Ports", "placeholder": "1-1024,3306", "default": "1-1024"},
        {"key": "conc", "label": "Concurrency", "default": "300"},
    ],
}


def _expand(spec):
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        elif part:
            out.add(int(part))
    return sorted(p for p in out if 0 < p < 65536)


async def _probe(host, port, sem, timeout):
    async with sem:
        try:
            r, w = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
        except Exception:
            return None
        banner = ""
        try:
            banner = (await asyncio.wait_for(r.read(80), 1.2)).decode("utf-8", "ignore").strip()
        except Exception:
            pass
        w.close()
        return port, banner


async def run(target, opts, emit):
    if shutil.which("nmap"):
        return await _nmap(target, opts, emit)

    ports = _expand(opts.get("ports") or "1-1024")
    conc = int(opts.get("conc") or 300)
    emit(f"[*] builtin scanner, {len(ports)} ports, conc={conc}")
    sem = asyncio.Semaphore(conc)
    found = []
    tasks = [asyncio.create_task(_probe(target, p, sem, 3.0)) for p in ports]

    for i, fut in enumerate(asyncio.as_completed(tasks), 1):
        r = await fut
        if r:
            found.append({"port": r[0], "banner": r[1]})
            emit(f"  [OPEN] {r[0]} {r[1][:60]}")
        if i % 200 == 0:
            emit(f"[*] {i}/{len(ports)}")

    found.sort(key=lambda x: x["port"])
    emit(f"[+] {len(found)} open")
    return {"target": target, "open": found}


async def _nmap(target, opts, emit):
    ports = opts.get("ports") or "1-1024"
    cmd = ["nmap", "-sT", "-p", ports, "--open", "-T4", target]
    emit(f"[*] {' '.join(cmd)}")
    p = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    found = []
    async for raw in p.stdout:
        line = raw.decode("utf-8", "ignore").rstrip()
        emit("  " + line)
        m = re.match(r"(\d+)/tcp\s+open\s+(\S*)", line)
        if m:
            found.append({"port": int(m.group(1)), "service": m.group(2)})
    await p.wait()
    emit(f"[+] {len(found)} open")
    return {"target": target, "open": found}
