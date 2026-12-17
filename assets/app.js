"use strict";
{
const C = window.COURSE, main = document.getElementById("main"), KEY = "s2s.v1";
const PY = [new URL("vendor/pyodide/", location.href.split("#")[0]).href, "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/", "https://cdn.jsdelivr.net/npm/pyodide@0.29.0/"];
const ALL = C.modules.flatMap(m => m.lessons.map(l => ({ ...l, m }))), byId = Object.fromEntries(ALL.map(l => [l.id, l]));
const inClaude = !!(window.claude && window.claude.use);

/* ---- progress: kept in this browser, and in the account when the site has a server ---- */
const blank = { done: {}, quiz: {}, notes: {}, code: {}, log: [], last: "" };
let S = { ...blank }, canSave = true;
const take = o => { const r = { ...blank }; if (o && typeof o === "object") { for (const k of ["done", "quiz", "notes", "code"]) if (o[k] && typeof o[k] === "object" && !Array.isArray(o[k])) r[k] = { ...o[k] }; if (Array.isArray(o.log)) r.log = o.log.filter(x => x && typeof x === "object").map((x, i) => ({ ...x, id: x.id || `${x.t}-${i}` })); if (typeof o.last === "string") r.last = o.last; } return r; };
/* owner: the account this copy belongs to. base: what the server has, as far as we know.
   S and base are stored together, so a difference between them is always unsent work. */
let owner = "", base = {}, user = null, server = null;
try { const raw = JSON.parse(localStorage.getItem(KEY)); S = take(raw); if (raw && typeof raw.owner === "string") { owner = raw.owner; base = raw.base && typeof raw.base === "object" ? raw.base : {}; } } catch { }
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(owner ? { ...S, owner, base } : S)); canSave = true; } catch { canSave = false; } const b = document.getElementById("nosave"); if (b) b.hidden = canSave; };
const save = () => { keep(); if (user) later(); };
const count = m => m.lessons.filter(l => S.done[l.id]).length;

/* ---- account: small pieces are sent, so two devices do not overwrite each other ---- */
const flat = () => { const f = {}; for (const k of ["done", "quiz", "notes", "code"]) for (const [i, v] of Object.entries(S[k])) if (v !== "" && v != null) f[k + " " + i] = JSON.stringify(v); S.log.forEach(x => f["log " + x.id] = JSON.stringify(x)); if (S.last) f["meta last"] = JSON.stringify(S.last); for (const k in f) if (!/^\w+ [\w.\/-]{1,80}$/.test(k)) delete f[k]; return f; };
const build = f => { const r = { ...blank, done: {}, quiz: {}, notes: {}, code: {}, log: [] }; for (const [k, v] of Object.entries(f)) { const i = k.indexOf(" "), kind = k.slice(0, i), key = k.slice(i + 1), val = JSON.parse(v); if (kind === "log") r.log.push(val); else if (kind === "meta") r.last = val; else if (r[kind]) r[kind][key] = val; } r.log.sort((a, b) => a.t - b.t); return r; };
const changes = () => { const f = flat(), out = []; for (const k in f) if (f[k] !== base[k]) out.push([k, f[k]]); for (const k in base) if (!(k in f)) out.push([k, null]); return out; };
class ApiError extends Error { constructor(m, s) { super(m); this.status = s; } }
async function api(method, path, body, quick) {
  let r; try { r = await fetch("api/" + path, { method, keepalive: !!quick, headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined }); } catch { throw new ApiError("The server cannot be reached.", 0); }
  if (r.status === 204) return null; const j = await r.json().catch(() => null);
  if (!r.ok) throw new ApiError(j && j.fields ? j.fields.map(f => `${f.field}: ${f.message}`).join(". ") : (j && j.detail) || `The server answered ${r.status}.`, r.status);
  return j;
}
const status = t => { const e = document.getElementById("sync"); if (e) { e.textContent = t; e.hidden = !server; } };
let timer = null, sending = null, wait = 2000;
const later = ms => { status("Saving…"); clearTimeout(timer); timer = setTimeout(push, ms || 1200); };
async function push() {
  if (!user) return; if (sending) { await sending; if (!changes().length) return; }
  sending = (async () => {
    let all = changes();
    while (all.length && user) { /* parts of at most 100 pieces or about 200 kB */
      const part = []; let size = 0; while (all.length && part.length < 100 && (size === 0 || size + (all[0][1] || "").length < 2e5)) { const c = all.shift(); size += (c[1] || "").length + 60; part.push(c); }
      await api("PATCH", "progress", { items: part.map(([k, v]) => ({ kind: k.slice(0, k.indexOf(" ")), key: k.slice(k.indexOf(" ") + 1), value: v === null ? null : JSON.parse(v) })) });
      part.forEach(([k, v]) => { if (v === null) delete base[k]; else base[k] = v; }); keep();
    }
  })();
  try { await sending; wait = 2000; status(changes().length ? "Saving…" : "Saved to your account"); if (changes().length) later(); }
  catch (e) { if (e.status === 401) { user = null; status("Signed out. Sign in to save."); } else if (e.status === 422 || e.status === 413) status("Not saved: " + e.message); else { status("No connection. Saved here, will be sent later."); wait = Math.min(60000, wait * 2); clearTimeout(timer); timer = setTimeout(push, wait * (.5 + Math.random() / 2)); } }
  finally { sending = null; }
}
/* Join: unsent local work wins; everything else comes from the server. */
async function pull() {
  const before = JSON.stringify(flat()), got = Object.fromEntries((await api("GET", "progress")).items.map(i => [i.kind + " " + i.key, JSON.stringify(i.value)]));
  if (owner && owner !== user.email) { S = take({}); base = {}; } /* another person used this browser */
  const same = owner === user.email, L = flat(), f = { ...got };
  if (same) changes().forEach(([k, v]) => { if (v === null) delete f[k]; else f[k] = v; }); else for (const k in L) if (!(k in got)) f[k] = L[k];
  S = build(f); owner = user.email; base = {}; const now = flat(); for (const k in got) base[k] = k in now && norm(now[k]) === norm(got[k]) ? now[k] : got[k];
  keep(); if (changes().length) later(50); else status("Saved to your account"); return JSON.stringify(now) !== before;
}
const norm = s => { const o = v => v && typeof v === "object" && !Array.isArray(v) ? Object.fromEntries(Object.keys(v).sort().map(k => [k, o(v[k])])) : v; return JSON.stringify(o(JSON.parse(s))); };
async function signedIn(u) { user = u; try { const changed = await pull(), a = document.activeElement; if (changed && !(a && /^(TEXTAREA|INPUT)$/.test(a.tagName))) route(true); } catch (e) { if (e.status === 401) user = null; else { status("No connection. Saved here, will be sent later."); timer = setTimeout(() => signedIn(u), 15000); } } nav(); }
const nav = () => { const a = document.getElementById("acc"); a.hidden = !server; a.textContent = user ? "Account" : "Sign in"; a.hash = user ? "account" : "signin"; if (server && !user) status(S.log.length || Object.keys(S.done).length || Object.keys(S.notes).length ? "Saved in this browser only" : ""); };
async function connect() {
  if (inClaude) return; try { const c = await api("GET", "config"); if (!c || !c.accounts) return; server = c; } catch { return; }
  if (server.has_session) try { user = await api("GET", "auth/me"); } catch { }
  nav(); if (user) await signedIn(user); if (/^#(account|signin|register)$/.test(location.hash)) route(true); else if (!location.hash || location.hash === "#map") saveText();
}
const saveText = () => { const e = document.getElementById("where"); if (e) e.innerHTML = user ? "<b>Saved to your account.</b> Sign in on another device and continue there." : server ? `<b>Saved in this browser only.</b> <a href="#signin">Sign in</a>${server.registration ? ' or <a href="#register">create an account</a>' : ""} to keep your progress on the server and continue on any device.` : '<b>Saved in this browser only.</b> Another browser or device starts empty, and clearing the browser data deletes your work. Make a copy on the <a href="#notebook">Notebook page</a>.'; };
addEventListener("online", () => user && push()); document.addEventListener("visibilitychange", () => { if (document.hidden) { if (user && changes().length) push(); } else if (user && !changes().length) pull().then(c => { const a = document.activeElement; if (c && !(a && /^(TEXTAREA|INPUT)$/.test(a.tagName))) route(true); }).catch(() => { }); });

/* ---- helpers ---- */
const H = (tag, html, cls) => { const e = document.createElement(tag); if (html) e.innerHTML = html; if (cls) e.className = cls; return e; };
async function give(name, text, btn) {
  const old = btn.textContent, tell = t => { btn.textContent = t; setTimeout(() => btn.textContent = old, 2500); };
  if (inClaude) {
    try { const d = await claude.use("downloads"); if (d) { await d.save({ filename: name, data: text }); return tell("Saved"); } } catch { return tell("Not saved"); }
    return copy(text, btn);
  }
  const a = H("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/plain" })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); tell("Downloaded");
}
async function copy(text, btn) { const old = btn.textContent; try { await navigator.clipboard.writeText(text); btn.textContent = "Copied"; } catch { btn.textContent = "Select and copy by hand"; } setTimeout(() => btn.textContent = old, 2500); }
const button = (t, fn, cls = "") => { const b = H("button", "", cls); b.type = "button"; b.textContent = t; b.onclick = () => fn(b); return b; };

/* ---- Python in a worker, so an endless loop can be stopped ---- */
let worker = null, pyReady = false, pyWait = null;
const SRC = `let py;onmessage=async e=>{const{cmd,urls,code,check}=e.data;try{
 if(cmd==="load"){let err;for(const u of urls){try{importScripts(u+"pyodide.js");py=await loadPyodide({indexURL:u});break}catch(x){err=x}}if(!py)throw err;postMessage({t:"ready"});return}
 py.setStdout({batched:s=>postMessage({t:"out",s:s+"\\n"})});py.setStderr({batched:s=>postMessage({t:"out",s:s+"\\n"})});
 const ns=py.toPy({__name__:"lab"});await py.runPythonAsync(code,{globals:ns});
 if(check){try{await py.runPythonAsync(check,{globals:ns});postMessage({t:"pass"})}catch(x){const m=String(x.message).trim().split("\\n").pop();postMessage({t:"fail",s:m.replace(/^AssertionError:? ?/,"")||"A check failed. Compare your result with the task."})}}
 postMessage({t:"end"})}catch(x){postMessage({t:"err",s:String(x.message||x).split("\\n").filter(l=>!/_pyodide|pyodide\\//.test(l)).join("\\n")})}}`;
function python(code, check, on) {
  const run = () => { worker.onmessage = e => on(e.data); worker.postMessage({ cmd: "run", code, check }); };
  if (pyReady) return run();
  on({ t: "info", s: "Loading Python for the first time (about 10 MB, then your browser keeps it)…" });
  try { worker = new Worker(URL.createObjectURL(new Blob([SRC], { type: "text/javascript" }))); } catch (e) { return on({ t: "noload" }); }
  pyWait = setTimeout(() => { stopPy(); on({ t: "noload" }); }, 120000);
  worker.onerror = () => { clearTimeout(pyWait); stopPy(); on({ t: "noload" }); };
  worker.onmessage = e => { clearTimeout(pyWait); if (e.data.t === "ready") { pyReady = true; on({ t: "info", s: "" }); run(); } else { stopPy(); on({ t: "noload" }); } };
  worker.postMessage({ cmd: "load", urls: PY });
}
const stopPy = () => { clearTimeout(pyWait); if (worker) worker.terminate(); worker = null; pyReady = false; };

function runner(host) {
  const id = host.dataset.run, x = C.runs[id], cmd = `python3 labs/${id}.py`;
  host.className = "w"; host.innerHTML = `<header><h3>Python exercise</h3></header><div class="ctl" style="display:block"><label for="ed-${id}" class="vh">Python code</label><textarea id="ed-${id}" class="ed" spellcheck="false" autocapitalize="off"></textarea><pre class="out" tabindex="0" aria-label="Program output" role="status">Output appears here.</pre><div class="acts"></div><p class="fb" role="status"></p></div><p class="lim"><b>Where it runs:</b> real Python (Pyodide) inside this page. It has no access to your files, your network or any hardware. Without a connection, run <code>${cmd}</code> from the repository.</p>`;
  const ed = host.querySelector("textarea"), out = host.querySelector(".out"), fb = host.querySelector(".fb"), acts = host.querySelector(".acts");
  ed.value = S.code[id] ?? x.start; ed.style.height = Math.min(560, 40 + ed.value.split("\n").length * 21) + "px";
  ed.oninput = () => { S.code[id] = ed.value; save(); };
  ed.onkeydown = e => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) { e.preventDefault(); go.click(); } };
  const go = button("Run and check", () => {
    out.textContent = ""; fb.textContent = ""; go.disabled = true; stop.hidden = false; let len = 0;
    const end = () => { go.disabled = false; stop.hidden = true; };
    python(ed.value, x.check, m => {
      if (m.t === "info") out.textContent = m.s;
      if (m.t === "out" && len < 20000) { out.textContent += m.s; len += m.s.length; if (len >= 20000) out.textContent += "\n… output cut"; }
      if (m.t === "pass") { fb.className = "fb good"; fb.textContent = "All checks passed."; }
      if (m.t === "fail") { fb.className = "fb bad"; fb.textContent = "Not yet: " + m.s; }
      if (m.t === "err") { out.textContent += m.s; fb.className = "fb bad"; fb.textContent = "The program stopped with an error. The last line usually says why."; }
      if (m.t === "noload") { fb.className = "fb bad"; fb.textContent = `Python could not load in this browser. Save the file and run it on your computer: ${cmd}`; }
      if (["end", "err", "noload"].includes(m.t)) end();
    });
  }, "pri");
  const stop = button("Stop", () => { stopPy(); go.disabled = false; stop.hidden = true; fb.className = "fb"; fb.textContent = "Stopped. Python will load again on the next run."; }); stop.hidden = true;
  acts.append(go, stop, button("Start code again", () => { ed.value = x.start; delete S.code[id]; save(); out.textContent = "Output appears here."; fb.textContent = ""; }), button("Show the solution", b => { const p = host.querySelector(".sol"); if (p) { p.remove(); b.textContent = "Show the solution"; return; } const s = H("pre", "", "sol"); s.textContent = x.sol; acts.after(s); b.textContent = "Hide the solution"; }), button("Save file", b => give(id.split("/").pop() + ".py", ed.value, b)));
}
function file(host) {
  const p = host.dataset.file, src = C.files[p], d = H("details", "", "file"); if (host.dataset.open) d.open = true;
  d.append(H("summary", `Show <code>${p}</code>`)); const bar = H("div", "<span></span>", "filebar");
  const g = H("div", "", "acts"); g.append(button("Copy", b => copy(src, b)), button("Save file", b => give(p.split("/").pop(), src, b))); bar.append(g);
  const pre = H("pre"); pre.tabIndex = 0; pre.textContent = src; d.append(bar, pre); host.replaceWith(d);
}
function dress(root) {
  root.querySelectorAll("[data-w]").forEach(h => { h.className = "w"; mount(h, h.dataset.w); });
  root.querySelectorAll("[data-run]").forEach(runner); root.querySelectorAll("[data-file]").forEach(file);
  root.querySelectorAll("pre.sh").forEach(p => { const b = H("div", "<span></span>", "filebar"); b.append(button("Copy", x => copy(p.textContent, x))); p.before(b); });
  root.querySelectorAll("table").forEach(t => { t.classList.add("stack"); const h = [...t.rows[0].cells].map(c => c.textContent); [...t.rows].slice(1).forEach(r => [...r.cells].forEach((c, i) => c.dataset.l = h[i])); });
}

/* ---- lesson page ---- */
const sec = (id, t, html, cls = "") => html ? `<section class="sec" id="${id}" aria-label="${t}"><h2>${t}</h2>${cls ? `<div class="${cls}">${html}</div>` : html}</section>` : "";
function lesson(l) {
  const m = l.m, s = l.sec, i = ALL.findIndex(x => x.id === l.id), cap = m.id === "cap";
  S.last = l.id; save();
  main.innerHTML = `<div class="wrap two"><nav class="side" data-c aria-label="Lessons in this module"><p><b>${m.n ? "Module " + m.n + ": " : ""}${m.title}</b></p>${m.lessons.map(x => `<a href="#${x.id}" ${x.id === l.id ? 'aria-current="page"' : ""}><i class="tick ${S.done[x.id] ? "on" : ""}"></i>${x.title}</a>`).join("")}</nav>
  <article><h1>${l.title}</h1><p class="meta">${l.min} · ${l.kind}</p><div class="make">${s.make}</div>
  ${sec("idea", "The idea you need", s.idea)}${s.predict ? sec("predict", "Predict first", s.predict.map(([q, a], n) => `<div class="box"><p><b>${q}</b></p><label for="pr-${l.id}-${n}" class="vh">Your prediction</label><textarea id="pr-${l.id}-${n}" rows="2" data-note="${l.id}.p${n}" placeholder="Write your guess before you run anything"></textarea><details><summary>Compare after the lab</summary><p>${a}</p></details></div>`).join("")) : ""}
  ${sec("lab", cap ? "Tasks" : "Lab", s.lab)}${sec("expect", cap ? "Acceptance criteria" : "What you should see", s.expect)}${s.reset ? `<p><b>Reset:</b> ${s.reset.replace(/^<p>|<\/p>$/g, "")}</p>` : ""}
  ${s.fault ? sec("fault", cap ? "When it does not work" : "Find the fault", s.fault.html + s.fault.hints.map((h, n) => `<details><summary>Hint ${n + 1}${n === s.fault.hints.length - 1 ? " (the answer)" : ""}</summary><p>${h}</p></details>`).join(""), "box fault") : ""}
  ${sec("shows", "What this shows, and what it does not", s.shows)}${sec("checkpoint", cap ? "Review rubric" : "Checkpoint", s.checkpoint)}
  <section class="sec" aria-labelledby="nbh"><h2 id="nbh">Lab notebook</h2><p>Write down one value and how you know it. This is the difference between an experiment and a feeling.</p><form class="nb" id="nbf"><label for="nw">What you observed<input id="nw" required maxlength="200"></label><label for="nv">Value and unit<input id="nv" maxlength="60" placeholder="3.94 mA"></label><label for="ne">How you know<select id="ne"><option value="s">Simulated</option><option value="m">Measured on hardware</option><option value="u">Not verified yet</option></select></label><button class="pri">Add to notebook</button></form><div id="nbl"></div>
  <label for="notes"><b>Your notes</b></label><textarea id="notes" rows="4" data-note="${l.id}"></textarea></section>
  ${s.quiz ? sec("quiz", "Knowledge check", s.quiz.map((q, n) => `<fieldset class="q" data-q="${n}"><legend>${q.q}</legend>${q.a.map((a, j) => `<label><input type="radio" name="q${n}" value="${j}"><span>${a[1]}</span></label>`).join("")}<p class="fb" role="status"></p></fieldset>`).join("")) : ""}
  ${s.deep ? `<details class="deep sec" style="padding-top:0"><summary>Optional: go deeper</summary>${s.deep}</details>` : ""}
  ${sec("src", "Sources and further reading", s.src)}
  <div class="pn">${i ? `<a class="btn" href="#${ALL[i - 1].id}">Back: ${ALL[i - 1].title}</a>` : "<span></span>"}<button type="button" id="done" aria-pressed="${!!S.done[l.id]}"></button>${ALL[i + 1] ? `<a class="btn pri" href="#${ALL[i + 1].id}">Next: ${ALL[i + 1].title}</a>` : '<a class="btn pri" href="#map">Back to the course map</a>'}</div></article></div>`;
  dress(main);
  main.querySelectorAll("[data-note]").forEach(t => { t.value = S.notes[t.dataset.note] || ""; t.oninput = () => { S.notes[t.dataset.note] = t.value; save(); }; });
  main.querySelectorAll(".q").forEach(f => { const n = +f.dataset.q, q = s.quiz[n], fb = f.querySelector(".fb"); const show = j => { const a = q.a[j]; if (!a) return; fb.className = "fb " + (a[0] ? "good" : "bad"); fb.innerHTML = (a[0] ? "Correct. " : "Not this one. ") + a[2]; }; const old = (S.quiz[l.id] || {})[n]; if (old !== undefined && f.querySelectorAll("input")[old]) { f.querySelectorAll("input")[old].checked = true; show(old); }
    f.onchange = e => { const j = +e.target.value; (S.quiz[l.id] = { ...S.quiz[l.id] })[n] = j; save(); show(j); }; });
  const d = document.getElementById("done"), lab = () => { d.textContent = S.done[l.id] ? "Done. Mark as not done" : cap ? "Milestone accepted" : "I did this lab"; d.setAttribute("aria-pressed", !!S.done[l.id]); };
  d.onclick = () => { if (S.done[l.id]) delete S.done[l.id]; else S.done[l.id] = Date.now(); save(); lab(); main.querySelector(`.side a[href="#${l.id}"] .tick`).classList.toggle("on", !!S.done[l.id]); }; lab();
  document.getElementById("nbf").onsubmit = e => { e.preventDefault(); const g = x => document.getElementById(x); S.log.push({ id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`, l: l.id, w: g("nw").value.trim(), v: g("nv").value.trim(), e: g("ne").value, t: Date.now() }); save(); g("nw").value = g("nv").value = ""; entries(); g("nw").focus(); };
  const entries = () => { const b = document.getElementById("nbl"); b.replaceChildren(); const L = S.log.filter(x => x.l === l.id); if (L.length) b.append(logTable(L, entries)); }; entries();
}
const EV = { s: "Simulated", m: "Measured", u: "Not verified" };
function logTable(L, redo) {
  const t = H("table", "<thead><tr><th>Observation</th><th>Value</th><th>Evidence</th><th>When</th><th>Remove</th></tr></thead>", "stack"), b = t.createTBody();
  L.forEach(x => { const r = b.insertRow(), put = (l, v) => { const c = r.insertCell(); c.dataset.l = l; if (v instanceof Node) c.append(v); else c.textContent = v; }; put("Observation", x.w); put("Value", x.v || "–"); const e = H("span", "", "ev " + (EV[x.e] ? x.e : "u")); e.textContent = EV[x.e] || EV.u; put("Evidence", e); put("When", new Date(x.t).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })); const del = button("Remove", () => { S.log = S.log.filter(y => y !== x); save(); redo(); }); del.setAttribute("aria-label", "Remove: " + x.w); put("Remove", del); });
  return t;
}

/* ---- other pages ---- */
function home() {
  const n = ALL.filter(l => S.done[l.id]).length, next = byId[S.last] && !S.done[S.last] ? byId[S.last] : ALL.find(l => !S.done[l.id]) || ALL[0];
  main.innerHTML = `<div class="wrap hero"><h1>From a sensor to a service you can trust</h1><p class="lead">You know Python. Here you learn the rest by building it: circuits, C firmware, networks, security, and the system that joins them. Everything works without buying hardware.</p><div data-w="bench"></div>
  <div class="acts"><a class="btn pri" href="#${next.id}">${n ? "Continue" : "Start"}: ${next.title}</a><a class="btn" href="#tools">Set up the tools</a></div></div>
  <div class="wrap"><section id="map"><h2 style="margin-top:34px">Course map</h2><p>${n} of ${ALL.length} labs and milestones done.</p><div class="bar" role="img" aria-label="${n} of ${ALL.length} done"><i style="width:${100 * n / ALL.length}%"></i></div>
  <p style="margin-top:14px" id="where"></p>
  <div class="mods">${C.modules.map(m => `<div class="mod"><div><h3>${m.n ? m.n + ". " : ""}${m.title}</h3><p>${m.about}</p><p><b>Before:</b> ${m.pre}<br><b>You can show:</b> ${m.assess}</p><details><summary>What you will be able to do</summary><ul>${m.out.map(o => `<li>${o}</li>`).join("")}</ul></details></div><ol>${m.lessons.map(l => `<li><a href="#${l.id}"><i class="tick ${S.done[l.id] ? "on" : ""}" role="img" aria-label="${S.done[l.id] ? "done" : "not done"}"></i><b>${l.title}</b><span>${l.min}</span></a></li>`).join("")}</ol>${m.hw ? `<div class="hw"><b>Optional hardware from here:</b> ${m.hw} <a href="#hardware">See the buying guide</a></div>` : ""}</div>`).join("")}</div></section></div>`;
  dress(main); saveText();
}
function page(id) { main.innerHTML = `<div class="wrap pg" style="padding-top:34px;max-width:980px">${C.pages[id]}</div>`; dress(main); const z = main.querySelector('a[href="labs.zip"]'); if (z && inClaude) z.replaceWith("labs.zip (in the repository copy of this site)"); }
function notebook() {
  main.innerHTML = `<div class="wrap" style="padding-top:34px"><h1>Notebook</h1><p class="lead">Every observation from every lab, with its evidence. Use it for your final presentation.</p><p><span class="ev s">Simulated</span> a model gave this value. <span class="ev m">Measured</span> an instrument gave it on real hardware. <span class="ev u">Not verified</span> you believe it, but have not tested it.</p><div id="all"></div><h2 style="margin:28px 0 10px">Notes</h2><div id="nn"></div>
  <h2 style="margin:28px 0 10px">Keep a copy</h2><p>The backup file contains progress, notes, code and notebook. Import replaces what is here.</p><div class="acts" id="ex"></div><p><label for="imp"><b>Import a backup</b> (paste it, or choose the file)</label></p><input type="file" id="impf" accept=".json,application/json" aria-label="Backup file"><textarea id="imp" rows="3" class="mono" style="margin:10px 0"></textarea><div class="acts" id="im"></div><p id="imm" role="status"></p></div>`;
  const a = document.getElementById("all"), dr = () => { a.replaceChildren(); let any; C.modules.forEach(m => m.lessons.forEach(l => { const L = S.log.filter(x => x.l === l.id); if (L.length) { any = 1; const h = H("h3"); h.textContent = l.title; a.append(h, logTable(L, dr)); } })); if (!any) a.append(H("p", "Nothing yet. Each lab has a small form for your first value.")); }; dr();
  const nn = document.getElementById("nn"), N = ALL.filter(l => S.notes[l.id]); N.forEach(l => { const h = H("h3"), p = H("p"); h.textContent = l.title; p.textContent = S.notes[l.id]; p.style.whiteSpace = "pre-wrap"; nn.append(h, p); }); if (!N.length) nn.append(H("p", "No notes yet."));
  const md = () => "# Lab notebook\n\n" + ALL.filter(l => S.notes[l.id] || S.log.some(x => x.l === l.id)).map(l => `## ${l.title}\n\n` + S.log.filter(x => x.l === l.id).map(x => `- [${EV[x.e] || EV.u}] ${x.w}: ${x.v || "-"} (${new Date(x.t).toLocaleString()})`).join("\n") + (S.notes[l.id] ? "\n\n" + S.notes[l.id] : "")).join("\n\n") + "\n";
  document.getElementById("ex").append(button("Save backup", b => give("course-backup.json", JSON.stringify(S), b), "pri"), button("Copy backup", b => copy(JSON.stringify(S), b)), button("Save notebook as Markdown", b => give("notebook.md", md(), b)));
  const msg = document.getElementById("imm"), box = document.getElementById("imp"); document.getElementById("impf").onchange = async e => { if (e.target.files[0]) box.value = await e.target.files[0].text(); };
  let sure = 0; document.getElementById("im").append(button("Import", () => { let o; try { o = JSON.parse(box.value); if (!o || !o.done) throw 0; } catch { msg.textContent = "This is not a course backup."; return; } S = take(o); save(); notebook(); document.getElementById("imm").textContent = "Imported."; }), button("Delete all my work here", b => { if (!sure) { sure = 1; b.textContent = "Press again to delete everything"; setTimeout(() => { sure = 0; b.textContent = "Delete all my work here"; }, 4000); return; } S = take({}); save(); notebook(); }));
}
/* ---- sign in, create account, account: three separate pages ---- */
function account(want) {
  const view = user ? "account" : want === "register" ? "register" : "signin";
  const F = (id, title, fields, act) => `<form class="box form" id="${id}">${title ? `<h2>${title}</h2>` : ""}${fields.map(([n, l, t, ac, min]) => `<label for="${id}-${n}">${l}</label><input id="${id}-${n}" name="${n}" type="${t}" autocomplete="${ac}" required ${min ? `minlength="${min}"` : ""} maxlength="${t === "password" ? 128 : 80}">`).join("")}<div class="acts"><button class="pri">${act}</button></div><p role="status"></p></form>`;
  const E = ["email", "Email", "email", "username"];
  main.innerHTML = `<div class="wrap pg" style="padding-top:34px;max-width:${user ? 980 : 520}px"><h1>${{ account: "Your account", signin: "Sign in", register: "Create account" }[view]}</h1>${!server ? "<p>This copy of the site has no server, so there are no accounts. Your progress is saved in this browser.</p>" : user ? `<p>Signed in as <b id="who"></b>. Your progress, notes, code and notebook are saved on the server.</p><div class="acts" id="ab"></div><p id="am" role="status"></p>
    ${F("pw", "Change password", [["current_password", "Current password", "password", "current-password"], ["new_password", "New password (12 characters or more)", "password", "new-password", 12]], "Change password")}${F("del", "Delete account", [["password", "Password", "password", "current-password"]], "Delete my account and all saved progress")}`
    : view === "signin" ? `<p>Continue where you stopped, on any device.</p>${F("in", "", [E, ["password", "Password", "password", "current-password"]], "Sign in")}<p class="swap">${server.registration ? 'New here? <a href="#register">Create an account</a>' : "New accounts are closed on this site."}</p><p>Forgot your password? The site sends no email, so the owner of the site must set a new one.</p>`
    : server.registration ? `<p>Your progress is saved on the server, so you can continue on any device. What you already did in this browser is added to your account.</p>${F("up", "", [E, ["display_name", "Name", "text", "name"], ["password", "Password (12 characters or more)", "password", "new-password", 12]], "Create account")}<p class="swap">Already have an account? <a href="#signin">Sign in</a></p>`
    : '<p>New accounts are closed on this site. The owner can open them again.</p><p class="swap">Already have an account? <a href="#signin">Sign in</a></p>'}</div>`;
  const on = (id, fn) => { const f = document.getElementById(id); if (!f) return; f.onsubmit = async e => { e.preventDefault(); const b = f.querySelector("button"), m = f.querySelector("[role=status]"); b.disabled = true; m.className = ""; m.textContent = "One moment…"; try { m.textContent = await fn(Object.fromEntries(new FormData(f))) || ""; } catch (x) { m.className = "bad"; m.textContent = x.message; } b.disabled = false; }; };
  const enter = path => async d => { const u = await api("POST", path, d); await signedIn(u); location.hash = "map"; };
  on("in", enter("auth/login")); on("up", enter("auth/register"));
  on("pw", async d => { await api("POST", "auth/password", d); document.getElementById("pw").reset(); return "Password changed. Other devices are signed out."; });
  let sure = 0; on("del", async d => { if (!sure) { sure = 1; return "This cannot be undone. Press the button again to delete everything."; } await api("POST", "auth/delete", d); leave(); });
  const leave = () => { clearTimeout(timer); user = null; owner = ""; base = {}; S = take({}); keep(); nav(); status(""); location.hash = "map"; };
  if (user) {
    document.getElementById("who").textContent = user.email; let force = 0;
    document.getElementById("ab").append(button("Sign out", async b => { b.disabled = true; const m = document.getElementById("am"); if (!force && changes().length) { await push(); if (changes().length) { force = 1; b.disabled = false; m.textContent = "Some work is not on the server yet. Press Sign out again to lose it, or wait for a connection."; return; } } try { await api("POST", "auth/logout"); } catch (e) { b.disabled = false; m.textContent = e.message; return; } leave(); }, "pri"),
      button("Download everything the server has about me", async b => { try { give("my-data.json", JSON.stringify(await api("GET", "auth/export"), null, 1), b); } catch (e) { document.getElementById("am").textContent = e.message; } }));
  }
}
function route(first) {
  const h = location.hash.slice(1), l = byId[h];
  if (!l && h && !["map", "notebook", "account", "signin", "register", ...Object.keys(C.pages)].includes(h) && document.getElementById(h)) return;
  if (l) lesson(l); else if (h === "notebook") notebook(); else if (/^(account|signin|register)$/.test(h)) account(h); else if (C.pages[h]) page(h); else home();
  const sect = l ? (l.m.id === "cap" ? "cap-1" : "map") : h === "register" ? "signin" : h || "map"; document.querySelectorAll(".top nav a").forEach(a => a.toggleAttribute("aria-current", a.hash.slice(1) === sect));
  document.title = (l ? l.title + " · " : "") + "Sensor to service";
  if (h === "map" && !l) document.getElementById("map").scrollIntoView(); else if (first !== true || l) scrollTo(0, 0);
  if (first !== true) { const t = main.querySelector("h1"); t.tabIndex = -1; t.focus({ preventScroll: true }); t.style.outline = "none"; }
}
document.querySelector(".skip").onclick = e => { e.preventDefault(); main.focus(); };
addEventListener("hashchange", route); route(true); connect();
}
