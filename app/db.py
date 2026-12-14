import sqlite3
import pathlib
import time

DB = pathlib.Path.home() / ".astra" / "jobs.db"


def _c():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10)
    c.execute("""CREATE TABLE IF NOT EXISTS jobs(
        id TEXT PRIMARY KEY, module TEXT, target TEXT, state TEXT,
        created REAL, lines TEXT, result TEXT)""")
    return c


def create_job(job, module, target):
    with _c() as c:
        c.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?)",
                  (job, module, target, "running", time.time(), "", ""))


def add_line(job, line):
    with _c() as c:
        c.execute("UPDATE jobs SET lines = lines || ? WHERE id = ?", (line + "\n", job))


def finish(job, state, result):
    with _c() as c:
        c.execute("UPDATE jobs SET state = ?, result = ? WHERE id = ?", (state, result, job))


def get_job(job):
    with _c() as c:
        r = c.execute("SELECT module,target,state,lines,result FROM jobs WHERE id = ?",
                      (job,)).fetchone()
    if not r:
        return {"error": "no such job"}
    return {"module": r[0], "target": r[1], "state": r[2], "lines": r[3], "result": r[4]}


def recent(n=30):
    with _c() as c:
        return c.execute(
            "SELECT id,module,target,state,created FROM jobs ORDER BY created DESC LIMIT ?",
            (n,)).fetchall()
