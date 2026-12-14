import asyncio
import json
import pathlib
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db, registry

BASE = pathlib.Path(__file__).parent
app = FastAPI(title="ASTRA")
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
tpl = Jinja2Templates(directory=str(BASE / "templates"))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return tpl.TemplateResponse("index.html", {"request": request})


@app.get("/api/modules")
async def modules():
    return [{k: v for k, v in m.items() if k != "run"}
            for m in registry.discover().values()]


@app.get("/api/history")
async def history():
    return db.recent()


@app.post("/api/run")
async def run(payload: dict):
    name = payload.get("module", "")
    mods = registry.discover()
    if name not in mods:
        return JSONResponse({"error": "unknown module"}, status_code=404)
    job = uuid.uuid4().hex[:12]
    db.create_job(job, name, payload.get("target", ""))
    asyncio.create_task(_exec(job, mods[name], payload))
    return {"job": job}


async def _exec(job, mod, payload):
    def emit(line):
        db.add_line(job, line if isinstance(line, str) else json.dumps(line, default=str))

    try:
        out = mod["run"](payload.get("target", ""), payload.get("opts", {}) or {}, emit)
        if asyncio.iscoroutine(out):
            out = await out
        db.finish(job, "done", json.dumps(out, indent=2, default=str))
    except Exception as e:
        db.finish(job, "error", f"{type(e).__name__}: {e}")


@app.get("/api/job/{job}")
async def job(job: str):
    return db.get_job(job)
