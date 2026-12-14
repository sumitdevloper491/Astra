const $ = s => document.querySelector(s);
let mods = [], current = null, timer = null;

async function boot() {
  mods = await (await fetch("/api/modules")).json();
  const cats = {};
  mods.forEach(m => (cats[m.category] ||= []).push(m));
  const box = $("#cats");
  box.innerHTML = "";
  for (const [cat, list] of Object.entries(cats)) {
    const h = document.createElement("h3");
    h.textContent = cat;
    const g = document.createElement("div");
    g.className = "grid";
    list.forEach(m => {
      const c = document.createElement("div");
      c.className = "card";
      c.innerHTML = `<b>${m.name}</b><small>${m.description}</small>`;
      c.onclick = () => open(m);
      g.appendChild(c);
    });
    box.append(h, g);
  }
  loadHistory();
}

function open(m) {
  current = m;
  $("#panel").hidden = false;
  $("#p-title").textContent = m.name;
  $("#p-desc").textContent = m.description;
  const f = $("#p-form");
  f.innerHTML = "";
  m.fields.forEach(fl => {
    const l = document.createElement("label");
    l.textContent = fl.label + (fl.required ? " *" : "");
    const i = document.createElement("input");
    i.name = fl.key;
    i.placeholder = fl.placeholder || "";
    if (fl.default) i.value = fl.default;
    i.required = !!fl.required;
    f.append(l, i);
  });
  const b = document.createElement("button");
  b.type = "submit";
  b.textContent = "run";
  f.appendChild(b);
  f.onsubmit = submit;
  $("#p-out").textContent = "";
  $("#panel").scrollIntoView({ behavior: "smooth" });
}

async function submit(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const target = fd.get("target") || "";
  const opts = {};
  fd.forEach((v, k) => { if (k !== "target" && v) opts[k] = v; });
  e.target.querySelector("button").disabled = true;
  $("#p-out").textContent = "starting...\n";
  const r = await (await fetch("/api/run", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ module: current.name, target, opts })
  })).json();
  if (r.error) { $("#p-out").textContent = r.error; return; }
  clearInterval(timer);
  timer = setInterval(() => poll(r.job), 700);
}

async function poll(job) {
  const d = await (await fetch("/api/job/" + job)).json();
  $("#p-out").textContent = d.lines || "";
  if (d.state !== "running") {
    clearInterval(timer);
    $("#p-out").textContent += "\n--- " + d.state + " ---\n" + (d.result || "");
    $("#p-form").querySelector("button").disabled = false;
    loadHistory();
  }
}

async function loadHistory() {
  const h = await (await fetch("/api/history")).json();
  $("#hist").innerHTML = h.map(r =>
    `<li><b>${r[1]}</b> ${r[2]} <span class="${r[3] === "done" ? "ok" : "err"}">${r[3]}</span></li>`
  ).join("");
}

boot();
