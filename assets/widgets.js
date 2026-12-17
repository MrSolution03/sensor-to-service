/* Interactive simulators. Every one is an ILLUSTRATIVE model written in JavaScript:
   no circuit solver, no radio, no real network traffic. Each says what it leaves out. */
"use strict";
const W = {};
const esc = s => String(s).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
let uid = 0;

/* A small kit so every simulator has the same frame, reset button and readouts. */
function kit(host, title, limits) {
  const id = "w" + (++uid);
  host.innerHTML = `<header><h3>${title}</h3><button type="button" class="rs">Reset</button></header>
    <div class="stage" tabindex="0" role="group" aria-label="${esc(title)} drawing"></div><div class="ctl"></div><div class="ro"></div>
    <p class="say" role="status"></p><p class="lim"><b>Not modelled:</b> ${limits}</p>`;
  const $ = c => host.querySelector(c), k = { host, id, stage: $(".stage"), vals: {}, timers: [] };
  let n = 0;
  k.slider = (label, min, max, step, val, unit, fn) => {
    const i = `${id}-${n++}`, l = document.createElement("label"); l.htmlFor = i;
    l.innerHTML = `${label} <output></output><input id="${i}" type="range" min="${min}" max="${max}" step="${step}" value="${val}">`;
    $(".ctl").append(l); const r = l.querySelector("input"), o = l.querySelector("output");
    const up = () => { o.textContent = r.value + " " + unit; r.setAttribute("aria-valuetext", o.textContent); };
    up(); r.oninput = () => { up(); fn && fn(); }; return () => +r.value;
  };
  k.select = (label, opts, fn) => {
    const i = `${id}-${n++}`, l = document.createElement("label"); l.htmlFor = i;
    l.innerHTML = `${label}<select id="${i}">${opts.map(o => `<option value="${esc(o[0])}">${esc(o[1])}</option>`).join("")}</select>`;
    $(".ctl").append(l); const s = l.querySelector("select"); s.onchange = () => fn && fn(); return () => s.value;
  };
  k.check = (label, on, fn) => {
    const i = `${id}-${n++}`, l = document.createElement("label"); l.className = "c"; l.htmlFor = i;
    l.innerHTML = `<input id="${i}" type="checkbox" ${on ? "checked" : ""}> ${label}`;
    $(".ctl").append(l); const c = l.querySelector("input"); c.onchange = () => fn && fn(); return () => c.checked;
  };
  k.text = (label, val, fn) => {
    const i = `${id}-${n++}`, l = document.createElement("label"); l.htmlFor = i;
    l.innerHTML = `${label}<input id="${i}" type="text" autocomplete="off" spellcheck="false" class="mono">`;
    $(".ctl").append(l); const c = l.querySelector("input"); c.value = val; c.oninput = () => fn && fn(); return () => c.value;
  };
  k.btn = (label, fn, pri) => {
    const b = document.createElement("button"); b.type = "button"; b.textContent = label; if (pri) b.className = "pri";
    b.onclick = () => fn(b); $(".ctl").append(b); return b;
  };
  k.read = o => { $(".ro").innerHTML = Object.entries(o).map(([a, b]) => `<div><span>${esc(a)}</span><b>${esc(b)}</b></div>`).join(""); };
  k.say = (t, cls = "") => { const s = $(".say"); if (s.textContent !== t) s.textContent = t; s.className = "say " + cls; };
  k.log = () => { const p = document.createElement("pre"); p.className = "logw"; p.tabIndex = 0; p.setAttribute("aria-label", "Event log"); $(".say").after(p);
    const L = []; return t => { if (t === null) L.length = 0; else L.push(t); if (L.length > 80) L.shift(); p.textContent = L.join("\n"); p.scrollTop = 1e6; }; };
  k.every = (ms, fn) => { const t = setInterval(() => { if (!document.contains(host)) clearInterval(t); else if (!document.hidden) fn(); }, ms); k.timers.push(t); return t; };
  $(".rs").onclick = () => { k.timers.forEach(clearInterval); mount(host, host.dataset.w); host.querySelector(".rs").focus(); };
  return k;
}
function mount(host, name) { host.dataset.w = name; W[name](host); }
const svg = (w, h, label, body, cls = "") => `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}" class="${cls}">${body}</svg>`;
const box = (x, y, w, h, t, sub = "", fill = "var(--bg)", on = 0) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="5" fill="${fill}" stroke="var(--ink)" stroke-width="${on ? 4 : 1.5}"/><text x="${x + w / 2}" y="${y + h / 2 + (sub ? -3 : 5)}" text-anchor="middle" font-weight="600">${t}</text>${sub ? `<text class="sm" x="${x + w / 2}" y="${y + h / 2 + 15}" text-anchor="middle">${sub}</text>` : ""}`;
const res = (x, y, t) => `<path d="M${x} ${y}h8l5-9 10 18 10-18 10 18 10-18 5 9h8" fill="none" stroke="var(--ink)" stroke-width="3"/><text x="${x + 33}" y="${y - 17}" text-anchor="middle">${t}</text>`;

/* ---------- 1. The whole system, live ---------- */
W.bench = host => {
  const k = kit(host, "The whole system, live", "real radio, real packets, real time. One second here stands for one sampling period.");
  const s = { st: "BOOT", net: true, sen: true, bad: false, auth: true, q: 0, stored: 0, rej: 0, seq: 0, fails: 0, wait: 0, back: 1, sent: 0, temp: 22, dots: [] };
  const log = k.log(); let t = 0;
  const draw = () => {
    const c = { ONLINE: "var(--ok)", OFFLINE: "var(--amber)", CONNECTING: "var(--amber)", FAULT: "var(--red)" }[s.st] || "var(--soft)";
    let holes = ""; for (let y = 0; y < 9; y++) for (let x = 0; x < 25; x++) holes += `<rect x="${34 + x * 15}" y="${78 + y * 19 + (y > 4 ? 14 : 0)}" width="5" height="5" fill="var(--line)"/>`;
    k.stage.innerHTML = svg(1000, 330, `Sensor and microcontroller on a breadboard, then gateway, broker and service. Device state ${s.st}.`, `
      <rect x="18" y="40" width="396" height="250" rx="6" fill="var(--bg)" stroke="var(--line)" stroke-width="2"/>
      <path d="M30 54H402M30 276H402" stroke="var(--red)" stroke-width="2.5"/><path d="M30 64H402M30 266H402" stroke="var(--blue)" stroke-width="2.5"/>${holes}
      <path class="wire" stroke="var(--red)" style="stroke:var(--red)" d="M80 54V120M230 54V92"/><path class="wire" style="stroke:var(--blue)" d="M68 266V190M250 266V232"/>
      <path class="wire" style="stroke:var(--amber);stroke-dasharray:${s.sen ? "none" : "6 10"}" d="M128 150C160 120 170 130 208 140"/>
      <rect x="62" y="118" width="68" height="74" rx="4" fill="${s.sen ? "#f7f7f5" : "var(--panel)"}" stroke="var(--ink)" stroke-width="1.5"/>${[0, 1, 2, 3].map(i => `<path d="M72 ${132 + i * 13}h48" stroke="${s.sen ? "#8d949c" : "var(--line)"}" stroke-width="5"/>`).join("")}
      <text x="96" y="212" text-anchor="middle">${s.sen ? "sensor" : "unplugged"}</text>
      <rect x="206" y="90" width="170" height="144" rx="5" fill="var(--board)"/><rect x="246" y="112" width="92" height="64" rx="3" fill="#c9ced4"/><text x="292" y="141" text-anchor="middle" style="fill:#15181d">micro-</text><text x="292" y="158" text-anchor="middle" style="fill:#15181d">controller</text>
      ${Array.from({ length: 10 }, (_, i) => `<rect x="${214 + i * 16}" y="94" width="8" height="6" fill="#d9b45a"/><rect x="${214 + i * 16}" y="224" width="8" height="6" fill="#d9b45a"/>`).join("")}
      <circle cx="226" cy="203" r="7" fill="${c}"/><text x="242" y="208" style="fill:#fff" font-weight="600">${s.st}</text>
      <text x="216" y="313" text-anchor="middle" class="sm">queue on the device: ${s.q} reading${s.q === 1 ? "" : "s"}</text>
      <path d="M376 162H500" stroke="var(--ink)" stroke-width="3"/><path d="M610 162H690M800 162H870" stroke="var(--ink)" stroke-width="3" ${s.net ? "" : 'stroke-dasharray="4 9"'}/>
      <text x="456" y="150" text-anchor="middle" class="sm">serial</text><text x="650" y="150" text-anchor="middle" class="sm">${s.net ? "TLS" : "cut"}</text>
      ${s.net ? "" : '<path d="M640 168l20 20m0-20l-20 20" stroke="var(--red)" stroke-width="4"/>'}
      ${box(500, 124, 110, 76, "Gateway", "adds time")}${box(690, 124, 110, 76, "Broker", s.auth ? "knows device" : "refuses it")}
      <path d="M870 132v68c0 18 110 18 110 0v-68" fill="var(--bg)" stroke="var(--ink)" stroke-width="1.5"/><ellipse cx="925" cy="132" rx="55" ry="14" fill="var(--bg)" stroke="var(--ink)" stroke-width="1.5"/><text x="925" y="176" text-anchor="middle" font-weight="600">Service</text><text x="925" y="194" text-anchor="middle" class="sm">${s.stored} stored</text>
      ${s.dots.map(d => `<circle cx="${d.x}" cy="162" r="9" fill="${d.bad ? "var(--red)" : "var(--amber)"}" stroke="var(--ink)"/>`).join("")}`, "wide");
    k.read({ "Device state": s.st, "Last temperature": s.sen ? s.temp.toFixed(2) + " °C" : "no value", "Waiting in queue": s.q + " of 64", "Stored": s.stored, "Rejected": s.rej });
  };
  const go = (ev, to) => { log(`t=${t}s  ${s.st} --${ev}--> ${to}`); s.st = to; };
  const tick = () => {
    t++; s.temp = 22 + 1.5 * Math.sin(t / 18) + Math.random() * .1;
    if (s.st === "BOOT") go(s.sen ? "SELFTEST_OK" : "SELFTEST_FAIL", s.sen ? "CONNECTING" : "FAULT");
    else {
      if (s.sen) { if (s.st === "FAULT") { s.fails = 0; go("SENSOR_OK", "CONNECTING"); } s.seq++; s.q = Math.min(64, s.q + 1); s.fails = 0; }
      else if (s.st !== "FAULT" && ++s.fails >= 3) go("SENSOR_FAIL", "FAULT");
      const link = s.net && s.auth;
      if (s.st === "CONNECTING") { if (link) { s.back = 1; go("LINK_UP", "ONLINE"); } else { s.wait = s.back; s.back = Math.min(16, s.back * 2); go("LINK_DOWN", "OFFLINE"); log(`        wait ${s.wait}s before the next try`); } }
      else if (s.st === "OFFLINE" && --s.wait <= 0) go("RETRY", "CONNECTING");
      else if (s.st === "ONLINE") { if (!link) { s.wait = s.back; s.back *= 2; go("LINK_DOWN", "OFFLINE"); } else for (let i = 0; i < 4 && s.q; i++) { s.q--; if (s.bad) { s.rej++; if (i === 0) log(`        rejected: temp_c out of range`); } else s.stored++; s.dots.push({ x: 376 - i * 30, bad: s.bad }); } }
    }
    if (calm()) s.dots = []; draw();
  };
  const tg = (a, b, key) => k.btn(a, x => { s[key] = !s[key]; x.textContent = s[key] === (key !== "bad") ? a : b; k.say(`${s[key] === (key !== "bad") ? b : a}: done. Watch the state and the queue.`); draw(); });
  tg("Cut the network", "Restore the network", "net"); tg("Unplug the sensor", "Plug the sensor in", "sen");
  tg("Send impossible values", "Send normal values", "bad"); tg("Remove the device's access", "Give access back", "auth");
  k.say("Break something. Then look at what the device does, what the service sees, and whether any reading is lost.");
  draw(); k.every(1000, tick);
  if (!calm()) k.every(50, () => { if (!s.dots.length) return; s.dots.forEach(d => d.x += 22); s.dots = s.dots.filter(d => d.x < (d.bad ? 870 : 900)); draw(); });
};

/* ---------- 2. Architecture and trust boundaries ---------- */
W.arch = host => {
  const k = kit(host, "Who is on the other side of the line?", "your own system. Copy the questions, not the answers.");
  const P = {
    sensor: ["Sensor", 20, 110, "Measures temperature and humidity. It has no identity and no memory.", "Anybody who can touch it can warm it with a hand or cut a wire. Firmware must check that a value is possible."],
    device: ["Device", 180, 110, "Microcontroller and firmware. Samples, keeps readings while offline, talks to the gateway.", "It may stand in a public place. Assume that somebody can steal it and read its memory. So it holds only its OWN password."],
    gateway: ["Gateway", 340, 110, "Translates serial frames to MQTT over TLS and adds the correct time.", "It is a normal computer: it needs updates, and it must check the server's certificate."],
    broker: ["Broker", 540, 110, "Receives messages and passes them to subscribers. Checks who may write to which topic.", "It faces the network. No anonymous access, one account per device, limits on message size."],
    service: ["Service", 700, 110, "Validates every message, stores it, answers API requests.", "Input is untrusted even after login: a real device can be broken or copied."],
    operator: ["Operator", 700, 260, "The person who adds devices, reads alarms and removes old devices.", "Most failures are operational: a forgotten device, an expired certificate, a backup nobody tested."],
    user: ["User", 540, 260, "Looks at the dashboard and makes a decision.", "A user can be misled by old data. Always show the time of the last reading."] };
  let cur = "device";
  const draw = () => {
    k.stage.innerHTML = svg(840, 350, "System diagram with three trust zones: field, network edge, server side", `
      ${[["Field: anyone can touch it", 8, 310], ["Network", 466, 0], ["Server side", 528, 300]].map(([t, x, w]) => w ? `<rect x="${x}" y="60" width="${w + (x < 100 ? 130 : 0)}" height="${x < 100 ? 130 : 282}" fill="none" stroke="var(--red)" stroke-width="2" stroke-dasharray="8 6"/><text x="${x + 8}" y="50" style="fill:var(--red)" font-weight="600">${t}</text>` : "").join("")}
      <path class="wire" d="M120 145h60M280 145h60M440 145h100M640 145h60M750 180v80M700 295h-60"/><path class="flow" d="M120 145h60M280 145h60M440 145h100M640 145h60"/>
      ${Object.entries(P).map(([id, p]) => `<g data-p="${id}" style="cursor:pointer">${box(p[1], p[2], 100, 70, p[0], "", cur === id ? "var(--hi)" : "var(--bg)", cur === id)}</g>`).join("")}`, "wide");
    k.stage.querySelectorAll("[data-p]").forEach(g => g.onclick = () => { cur = g.dataset.p; draw(); sel.value = cur; });
    k.read({ "Job": P[cur][3] }); k.say("What can go wrong here: " + P[cur][4]);
  };
  const get = k.select("Part of the system", Object.entries(P).map(([a, b]) => [a, b[0]]), () => { cur = get(); draw(); });
  const sel = host.querySelector("select"); sel.value = cur; draw();
};

/* ---------- 3. LED and resistor ---------- */
W.ohm = host => {
  const k = kit(host, "LED and resistor", "heat over time, the exact LED curve (a fixed 2.0 V is used), the resistance of wires and of the power supply.");
  const up = () => {
    const v = V(), r = +R(), m = M(), vf = 2;
    let i = 0;
    if (m === "ok") i = Math.max(0, (v - vf) / r); if (m === "short") i = Math.max(0, (v - vf) / 5);
    const ma = i * 1000, on = ma > .3, burn = ma > 20;
    k.stage.innerHTML = svg(640, 250, `Series circuit. Current ${ma.toFixed(1)} milliamps.`, `
      <path class="wire" d="M90 100V50H${m === "open" ? 200 : 260}M${m === "open" ? 232 : 326} 50H500V95M500 155V210H90V130"/>
      ${on ? `<path class="flow" style="animation-duration:${Math.max(.25, 6 / Math.max(ma, 1))}s" d="M90 100V50H500V95M500 155V210H90V130"/>` : ""}
      <path d="M66 100h48M78 112h24M66 120h48M78 130h24" stroke="var(--ink)" stroke-width="3"/><text x="54" y="104" text-anchor="end" style="fill:var(--red)">+</text><text x="54" y="134" text-anchor="end" style="fill:var(--blue)">−</text><text x="122" y="122">${v.toFixed(1)} V</text>
      ${m === "short" ? '<path class="wire" d="M258 50h70"/><text x="293" y="34" text-anchor="middle" style="fill:var(--red)">no resistor</text>' : m === "open" ? '<path d="M206 40l20 20m0-20l-20 20" stroke="var(--red)" stroke-width="4"/><path class="wire" d="M232 50h28"/>' + res(260, 50, r + " Ω") : res(260, 50, r + " Ω")}
      <circle cx="500" cy="125" r="42" fill="${burn ? "var(--red)" : "#ff3344"}" opacity="${on ? Math.min(.75, ma / 12 + .12) : 0}"/>
      <g transform="${m === "rev" ? "rotate(180 500 125)" : ""}"><path d="M482 108h36l-18 30z" fill="var(--bg)" stroke="var(--ink)" stroke-width="3"/><path d="M482 139h36" stroke="var(--ink)" stroke-width="4"/></g>
      <text x="440" y="122" text-anchor="end">LED</text><text x="440" y="140" class="sm" text-anchor="end">2.0 V when on</text>`);
    k.read({ "Current": burn && m === "short" ? "over " + Math.min(100, ma).toFixed(0) + " mA" : ma.toFixed(2) + " mA", "Voltage on resistor": m === "ok" ? Math.max(0, v - vf).toFixed(2) + " V" : "n/a", "Power in resistor": m === "ok" ? (i * i * r * 1000).toFixed(1) + " mW" : "n/a", "LED": burn ? "overloaded" : on ? "lit" : "dark" });
    if (m === "short" && v > vf) k.say("Nothing limits the current. On a real bench this can destroy the LED or the pin within seconds.", "bad");
    else if (burn) k.say("More than 20 mA: above the limit of many small LEDs. Use a larger resistor.", "bad");
    else if (m === "rev") k.say("The LED is backwards. A diode conducts in one direction only, so no current flows.");
    else if (m === "open") k.say("The loop is broken. Voltage is present, but current needs a complete path.");
    else if (!on) k.say("Less than 2.0 V is available, so the LED does not conduct.");
    else k.say(`I = (${v.toFixed(1)} V − 2.0 V) ÷ ${r} Ω = ${ma.toFixed(2)} mA.`, "good");
  };
  const V = k.slider("Supply voltage", 0, 5, .1, 3.3, "V", up), R = k.select("Resistor", [100, 150, 220, 330, 470, 1000].map(x => [x, x + " Ω"]), up);
  host.querySelectorAll("select")[0].value = 330;
  const M = k.select("Wiring", [["ok", "Correct"], ["rev", "LED turned around"], ["open", "One wire is loose"], ["short", "Resistor forgotten"]], up); up();
};

/* ---------- 4. Button: floating input, pull-up, bounce ---------- */
W.pull = host => {
  const k = kit(host, "One press, many edges", "the physics of the contact. The bounce pattern and the floating noise are random numbers.");
  let down = false, total = { p: 0, raw: 0, deb: 0 }, tr = [];
  const N = 120; // 60 ms, 0.5 ms per step
  const press = () => {
    down = !down; const m = M(), idle = m === "down" ? 0 : 1, to = down ? 1 - idle : idle, from = 1 - to;
    tr = Array.from({ length: N }, (_, i) => {
      if (m === "float" && !down) return Math.random() > .5 ? 1 : 0;
      if (i < 20) return m === "float" ? (Math.random() > .5 ? 1 : 0) : from;
      return i < 20 + 18 && Math.random() < .35 && B() ? from : to; });
    let raw = 0, st = tr[0], cand = tr[0], run = 0, deb = 0; const need = D() * 2, dt = [];
    tr.forEach((v, i) => { if (i && v !== tr[i - 1]) raw++; if (v === cand) run++; else { cand = v; run = 1; } if (cand !== st && run > need) { st = cand; deb++; } dt.push(st); });
    total.p++; total.raw += raw; total.deb += deb; tr.deb = dt; draw(raw, deb);
  };
  const path = (a, y) => a.map((v, i) => `${i ? "H" : "M"}${60 + i * 4.6}${i ? "" : " " + (y - v * 46)}${i ? "V" + (y - v * 46) : ""}`).join("");
  const draw = (raw = 0, deb = 0) => {
    const m = M();
    k.stage.innerHTML = svg(640, 220, "Voltage on the pin over 60 milliseconds, raw and debounced", `
      <text x="8" y="50">raw</text><text x="8" y="66" class="sm">pin</text><text x="8" y="150">after</text><text x="8" y="166" class="sm">filter</text>
      ${[0, 10, 20, 30, 40, 50, 60].map(t => `<path d="M${60 + t * 9.2} 14V186" stroke="var(--line)"/><text class="sm" x="${60 + t * 9.2}" y="206" text-anchor="middle">${t} ms</text>`).join("")}
      ${tr.length ? `<path d="${path(tr, 72)}" fill="none" stroke="var(--red)" stroke-width="2.5"/><path d="${path(tr.deb, 172)}" fill="none" stroke="var(--blue)" stroke-width="2.5"/>` : `<text x="340" y="110" text-anchor="middle">Press the button to record 60 ms</text>`}`);
    k.read({ "Button": down ? "held down" : "released", "Changes seen, raw": raw, "Changes after filter": deb, "Your real actions so far": total.p, "Counted raw, total": total.raw });
    if (m === "float") k.say("Floating: while the button is open the pin is connected to nothing. The program reads noise.", "bad");
    else if (!tr.length) k.say(m === "up" ? "Pull-up: released reads 1, pressed reads 0." : "Pull-down: released reads 0, pressed reads 1.");
    else if (deb === 1) k.say(`The contact changed ${raw} time${raw === 1 ? "" : "s"}, the filter reports exactly 1.`, "good");
    else k.say(deb ? `The filter still reports ${deb} changes. Increase the stable time.` : "The filter missed the press. The stable time is too long for this recording.", "bad");
  };
  const b = k.btn("Press the button", () => { press(); b.textContent = down ? "Release the button" : "Press the button"; }, 1);
  const clear = () => { tr = []; draw(); };
  const M = k.select("Input wiring", [["float", "Nothing (floating)"], ["up", "Pull-up resistor"], ["down", "Pull-down resistor"]], clear);
  const D = k.slider("Must be stable for", 0, 25, 1, 0, "ms", clear), B = k.check("Contact bounces", true, clear); draw();
};

/* ---------- 5. Divider and ADC ---------- */
W.divider = host => {
  const k = kit(host, "Voltage divider into an ADC", "the current that flows into the ADC, its non-linear ends, temperature effects. A real ADC must be checked against a meter.");
  let seed = 0;
  const up = () => {
    const v = V(), a = +A() * 1000, b = +Bt() * 1000, bits = +BI(), max = 2 ** bits - 1, out = v * b / (a + b), step = 3300 / (max + 1);
    const noisy = () => out + (Math.random() - .5) * NZ() / 500, n = AV() ? 16 : 1;
    const codes = Array.from({ length: 40 }, () => { let s = 0; for (let i = 0; i < n; i++) s += Math.min(max, Math.max(0, Math.round(noisy() / 3.3 * max))); return s / n; });
    const lo = Math.min(...codes), hi = Math.max(...codes);
    k.stage.innerHTML = svg(640, 260, `Divider output ${out.toFixed(2)} volts`, `
      <text x="112" y="26" text-anchor="middle" style="fill:var(--red)">${v.toFixed(1)} V in</text><path class="wire" d="M112 34v16M112 108v36M112 200v18M112 126h110"/>
      <rect x="98" y="50" width="28" height="58" fill="var(--bg)" stroke="var(--ink)" stroke-width="3"/><text x="88" y="84" text-anchor="end">${A()} kΩ</text>
      <rect x="98" y="144" width="28" height="56" fill="var(--bg)" stroke="var(--ink)" stroke-width="3"/><text x="88" y="178" text-anchor="end">${Bt()} kΩ</text>
      <path d="M92 218h40M100 226h24M108 234h8" stroke="var(--blue)" stroke-width="3"/>${box(222, 92, 120, 68, "ADC pin", "0 to 3.3 V", out > 3.3 ? "var(--al)" : "var(--bg)")}
      <text x="166" y="118" text-anchor="middle">${out.toFixed(2)} V</text><text x="390" y="26">40 readings, zoomed</text><path d="M390 40V210H620" fill="none" stroke="var(--soft)"/>
      ${codes.map((c, i) => `<circle cx="${398 + i * 5.5}" cy="${hi === lo ? 125 : 200 - (c - lo) / (hi - lo) * 150}" r="3" fill="var(--blue)"/>`).join("")}<text class="sm" x="390" y="232">spread: ${(hi - lo).toFixed(1)} steps</text>`);
    k.read({ "Voltage at the pin": out.toFixed(3) + " V", "ADC number": Math.min(max, Math.round(out / 3.3 * max)) + " of " + max, "One step": step.toFixed(2) + " mV", "Divider current": (v / (a + b) * 1000).toFixed(3) + " mA" });
    k.say(out > 3.3 ? "More than 3.3 V on a 3.3 V pin. This can damage the chip. Change the resistors before you connect anything." : `${v.toFixed(1)} V × ${Bt()} ÷ (${A()} + ${Bt()}) = ${out.toFixed(2)} V. The pin is inside its range.`, out > 3.3 ? "bad" : "good");
  };
  const E = [1, 2.2, 4.7, 10, 22, 47, 100].map(x => [x, x + " kΩ"]);
  const V = k.slider("Voltage to measure", 0, 12, .1, 5, "V", up), A = k.select("Top resistor", E, up), Bt = k.select("Bottom resistor", E, up), BI = k.select("ADC size", [[8, "8 bits"], [10, "10 bits"], [12, "12 bits"]], up), NZ = k.slider("Noise", 0, 60, 5, 20, "mV", up), AV = k.check("Average 16 readings", false, up);
  const s = host.querySelectorAll("select"); s[0].value = 10; s[1].value = 47; s[2].value = 12; up();
};

/* ---------- 6. PWM and loads ---------- */
W.pwm = host => {
  const k = kit(host, "PWM and what a pin can drive", "motor mechanics and the exact size of the voltage spike. The load currents are examples, not data for your part.");
  const up = () => {
    const d = D() / 100, f = +F(), l = L(), per = 1000 / f, T = Math.max(3 * per, 1) , n = 3;
    let p = "M60 160"; for (let i = 0; i < n; i++) { const x = 60 + i * 180, w = 180 * d; p += `${d > 0 ? `V40H${x + w}` : ""}${d < 1 ? `V160H${x + 180}` : ""}`; }
    const spike = l === "nodiode" && d > 0 && d < 1 ? [0, 1, 2].map(i => `<path d="M${60 + i * 180 + 180 * d} 160V6" stroke="var(--red)" stroke-width="3"/>`).join("") : "";
    k.stage.innerHTML = svg(640, 200, `PWM wave, duty ${D()} percent`, `<text x="8" y="46">3.3 V</text><text x="8" y="165">0 V</text><path d="${p}" fill="none" stroke="var(--blue)" stroke-width="3"/><path d="M60 ${160 - 120 * d}H600" stroke="var(--amber)" stroke-width="3" stroke-dasharray="8 6"/><text x="600" y="${Math.max(16, 152 - 120 * d)}" text-anchor="end" style="fill:var(--amber)">average</text>${spike}<text class="sm" x="150" y="186" text-anchor="middle">one period = ${per >= 1 ? per.toFixed(1) + " ms" : (per * 1000).toFixed(0) + " µs"}</text>`);
    const need = { led: 5, pin: 250, mosfet: 250, nodiode: 250 }[l];
    k.read({ "Average voltage": (3.3 * d).toFixed(2) + " V", "On time per period": per * d >= 1 ? (per * d).toFixed(2) + " ms" : (per * d * 1000).toFixed(0) + " µs", "Load needs": need + " mA", "Pin delivers": l === "led" ? "5 mA" : l === "pin" ? "250 mA wanted" : "almost 0 mA" });
    k.say(l === "pin" ? "A motor on a pin: the pin is asked for far more than it can give, and the motor sends spikes back. Never do this." : l === "nodiode" ? "The red lines are voltage spikes. When the MOSFET switches off, the coil pushes its current on. Without a diode the spike can destroy the MOSFET." : f < 100 && l === "led" && d > 0 && d < 1 ? "At this frequency the eye sees flicker." : l === "led" ? "The LED is fully on or fully off. The eye sees the average." : "The pin only controls the MOSFET gate. The motor current comes from its own supply, and the diode gives the coil current a path.", l === "pin" || l === "nodiode" ? "bad" : "");
  };
  const D = k.slider("Duty cycle", 0, 100, 5, 30, "%", up), F = k.select("Frequency", [[20, "20 Hz"], [200, "200 Hz"], [1000, "1 kHz"], [20000, "20 kHz"]], up), L = k.select("Load", [["led", "LED with resistor"], ["mosfet", "Motor, MOSFET and diode"], ["nodiode", "Motor and MOSFET, no diode"], ["pin", "Motor directly on the pin"]], up);
  host.querySelector("select").value = 1000; up();
};

/* ---------- 7. Bits ---------- */
W.bits = host => {
  const k = kit(host, "An 8-bit register in your hands", "side effects. In a real chip, reading or writing a register can start an action.");
  let v = 0b10010001;
  const up = msg => {
    k.stage.innerHTML = `<div class="bits">${[7, 6, 5, 4, 3, 2, 1, 0].map(b => `<button type="button" class="mono" data-b="${b}" aria-pressed="${!!(v >> b & 1)}" aria-label="bit ${b}, value ${v >> b & 1}">${v >> b & 1}</button>`).join("")}${[7, 6, 5, 4, 3, 2, 1, 0].map(b => `<span class="mono" style="text-align:center;font-size:14px">${b}<br>${2 ** b}</span>`).join("")}</div>`;
    k.stage.querySelectorAll("button").forEach(b => b.onclick = () => { const n = +b.dataset.b; v ^= 1 << n; up(`You toggled bit ${n}, worth ${2 ** n}.`); k.stage.querySelector(`[data-b="${n}"]`).focus(); });
    k.read({ "Binary": "0b" + v.toString(2).padStart(8, "0"), "Hexadecimal": "0x" + v.toString(16).toUpperCase().padStart(2, "0"), "Unsigned": v, "Signed (two's complement)": v > 127 ? v - 256 : v });
    k.say(msg || "Click a bit. Four bits make one hex digit: the left half is the first digit.");
  };
  const N = k.slider("Bit number n", 0, 7, 1, 3, ""), op = (t, f, c) => k.btn(t, () => { const n = N(), o = v; v = f(v, 1 << n) & 255; up(`${c.replace(/n/g, n)}  →  0x${o.toString(16).padStart(2, "0").toUpperCase()} became 0x${v.toString(16).padStart(2, "0").toUpperCase()}`); });
  op("Set bit n", (r, m) => r | m, "reg = reg | (1 << n)"); op("Clear bit n", (r, m) => r & ~m, "reg = reg & ~(1 << n)"); op("Toggle bit n", (r, m) => r ^ m, "reg = reg ^ (1 << n)");
  k.btn("Shift left", () => { v = v << 1 & 255; up("Shift left by one: the value doubles, and bit 7 falls out."); }); up();
};

/* ---------- 8. Polling and interrupts ---------- */
W.poll = host => {
  const k = kit(host, "Will the program see the pulse?", "the time the interrupt itself needs (some microseconds) and other interrupts that may block it.");
  const pulses = [40, 130, 210, 330, 420, 505, 640, 730, 850, 940];
  const up = () => {
    const loop = LP(), w = PW(), irq = IR(); let seen = 0;
    const chk = []; for (let t = 5; t < 1000; t += loop) chk.push(t);
    const S = pulses.map(p => irq || chk.some(c => c >= p && c <= p + w)); seen = S.filter(Boolean).length;
    const x = t => 50 + t * .56;
    k.stage.innerHTML = svg(640, 190, `${seen} of 10 pulses detected`, `<text x="6" y="50">pin</text><text x="6" y="124">CPU</text><path d="M50 60${pulses.map(p => `H${x(p)}V26H${Math.max(x(p) + 2, x(p + w))}V60`).join("")}H612" fill="none" stroke="var(--ink)" stroke-width="2"/>
      ${pulses.map((p, i) => `<text x="${x(p) + 3}" y="80" text-anchor="middle" font-weight="700" style="fill:${S[i] ? "var(--ok)" : "var(--red)"}">${S[i] ? "✓" : "✗"}</text>`).join("")}
      ${chk.map(c => `<path d="M${x(c)} 100V134" stroke="var(--blue)" stroke-width="2"/>`).join("")}${irq ? pulses.map(p => `<path d="M${x(p)} 92V142" stroke="var(--red)" stroke-width="4"/>`).join("") : ""}
      <text class="sm" x="50" y="164">0 ms</text><text class="sm" x="612" y="164" text-anchor="end">1000 ms</text><text class="sm" x="330" y="164" text-anchor="middle">blue: the loop looks at the pin${irq ? ", red: interrupt" : ""}</text>`);
    k.read({ "Pulses seen": seen + " of 10", "Longest wait for a reaction": irq ? "microseconds" : loop + " ms", "Looks per second": Math.round(1000 / loop) });
    k.say(irq ? "The hardware remembers the edge and calls your function, even if the loop is busy." : w >= loop ? "Every pulse is longer than one loop, so polling cannot miss it." : "Pulses shorter than one loop can fall between two looks.", !irq && w < loop ? "bad" : "good");
  };
  const LP = k.slider("One loop takes", 2, 200, 2, 80, "ms", up), PW = k.slider("Pulse length", 1, 100, 1, 10, "ms", up), IR = k.check("Use an interrupt", false, up); up();
};

/* ---------- 9. UART and I2C ---------- */
W.bus = host => {
  const k = kit(host, "Bits on the wire", "rise times, noise and clock stretching. Real problems often come from slow edges and long cables.");
  const wave = (bits, lab, y = 80, w = 560 / bits.length) => `<path d="M50 ${y}${bits.map((b, i) => `V${b ? y - 44 : y}H${50 + (i + 1) * w}`).join("")}" fill="none" stroke="var(--blue)" stroke-width="3"/>${lab.map((t, i) => `<text x="${50 + (i + .5) * w}" y="${y + 24}" text-anchor="middle" class="m">${t}</text>`).join("")}`;
  const up = () => {
    if (P() === "uart") {
      const c = (CH() || "A").charCodeAt(0) & 255, bits = [0, ...Array.from({ length: 8 }, (_, i) => c >> i & 1), 1], tx = +TX(), rx = +RX();
      const line = t => { const i = Math.floor(t * tx); return i < 0 || i > 9 ? 1 : bits[i]; };
      let got = 0; for (let i = 0; i < 8; i++) got |= line((i + 1.5) / rx) << i; const stop = line(9.5 / rx);
      k.stage.innerHTML = svg(640, 150, "UART frame: start bit, eight data bits with the lowest first, stop bit", wave(bits, ["start", ..."01234567", "stop"]) + Array.from({ length: 9 }, (_, i) => (i + 1.5) / rx * tx * 56 + 50).filter(x => x < 620).map(x => `<path d="M${x} 20V86" stroke="var(--red)" stroke-width="2" stroke-dasharray="3 4"/>`).join("") + '<text class="sm" x="50" y="138">red: the moments when the receiver looks</text>');
      const ok = got === c && stop;
      k.read({ "Sent": `${String.fromCharCode(c)}  0x${c.toString(16).toUpperCase().padStart(2, "0")}`, "Received": ok || (got > 32 && got < 127) ? `${String.fromCharCode(got)}  0x${got.toString(16).toUpperCase().padStart(2, "0")}` : "0x" + got.toString(16).toUpperCase().padStart(2, "0"), "Stop bit": stop ? "ok" : "framing error", "One bit lasts": (1e6 / tx).toFixed(1) + " µs" });
      k.say(ok ? "Both sides agree on the speed. There is no clock wire, so this agreement is all they have." : "The speeds differ. The receiver looks at the wrong moments. On a serial monitor you see strange characters.", ok ? "good" : "bad");
    } else {
      const a = parseInt(AD(), 16), dev = 0x68, ok = a >= 8 && a <= 0x77, pu = PU(), ack = ok && a === dev && pu;
      const ab = Array.from({ length: 7 }, (_, i) => (a >> 6 - i) & 1), bits = pu ? [0, ...ab, 0, ack ? 0 : 1, 1] : Array(11).fill(0);
      k.stage.innerHTML = svg(640, 150, "I2C address byte with acknowledge bit", wave(bits, ["S", ...ab.map((_, i) => "a" + (6 - i)), "W", ack ? "ACK" : "NACK", "P"]) + '<text class="sm" x="50" y="138">SDA line. Bit 9 belongs to the other chip: it pulls the line low to say “here I am”.</text>');
      k.read({ "Address asked": ok ? "0x" + a.toString(16).toUpperCase() : "not valid", "Chip on the bus": "0x68", "Answer": ack ? "ACK" : "no answer" });
      k.say(!pu ? "No pull-up resistors: nothing can make the line high. The bus is dead." : !ok ? "Normal 7-bit addresses go from 0x08 to 0x77." : ack ? "The chip answered. Address, power and wiring are correct." : "Nobody has this address, so the line stays high: NACK.", ack ? "good" : "bad");
    }
    host.querySelectorAll(".ctl label").forEach(l => { const u = l.dataset.u; if (u) l.hidden = u !== P(); if (u) l.style.display = u !== P() ? "none" : ""; });
  };
  const bd = [4800, 9600, 19200, 115200].map(x => [x, x + " baud"]), mark = (f, u) => { host.querySelector(".ctl").lastElementChild.dataset.u = u; return f; };
  const P = k.select("Protocol", [["uart", "UART"], ["i2c", "I2C"]], up), CH = mark(k.text("Character to send", "K", up), "uart"), TX = mark(k.select("Sender speed", bd, up), "uart"), RX = mark(k.select("Receiver speed", bd, up), "uart"), AD = mark(k.text("I2C address (hex)", "68", up), "i2c"), PU = mark(k.check("Pull-up resistors fitted", true, up), "i2c");
  host.querySelectorAll("select")[1].value = host.querySelectorAll("select")[2].value = 9600; up();
};

/* ---------- 10. Frame calculator ---------- */
W.frame = host => {
  const k = kit(host, "Frame calculator", "nothing: this is the same calculation as link.c. But remember that a checksum finds accidents, not attackers.");
  const cs = s => [...new TextEncoder().encode(s)].reduce((a, b) => a ^ b, 0).toString(16).toUpperCase().padStart(2, "0");
  const up = () => {
    const b = B(), f = F().trim(), m = /^\$(.+)\*([0-9a-f]{2})$/i.exec(f), good = m && cs(m[1]) === m[2].toUpperCase();
    k.stage.innerHTML = `<p class="mono" style="font-size:22px;margin:4px 0;overflow-wrap:anywhere">$${esc(b)}*${cs(b)}</p>`;
    k.read({ "Frame to type": "above", "Frame you received": good ? "checksum ok" : m ? "damaged, expected " + cs(m[1]) : "not a frame" });
    k.say(good && m[1][0] === "T" ? (([, bo, sq, ag, t, h]) => `Boot ${bo}, reading ${sq}, taken ${ag} ms ago: ${t / 100} °C, ${h / 100} %RH. Answer with A,${sq}`)(m[1].split(",")) : "Useful bodies:  L,1 (link up)   L,0 (link down)   A,5 (reading 5 received)   U,begin (update)");
  };
  const B = k.text("Body you want to send", "L,1", up), F = k.text("Check a frame from the device", "$T,7,1,40,2231,5480*" + cs("T,7,1,40,2231,5480"), up); up();
};

/* ---------- 11. State machine ---------- */
W.fsm = host => {
  const k = kit(host, "The device state machine", "time. In the real firmware, timeouts create some of these events.");
  const M = window.COURSE.fsm, T = {}; M.transitions.forEach(([a, e, b]) => T[a + "|" + e] = b);
  const pos = { BOOT: [90, 190], CONNECTING: [320, 60], ONLINE: [550, 60], OFFLINE: [550, 190], FAULT: [320, 190], UPDATING: [730, 310], RECOVERY: [435, 310] };
  let st = M.initial, last = null; const used = new Set(), log = k.log();
  const draw = () => {
    k.stage.innerHTML = svg(820, 350, `State diagram. Current state ${st}.`, `<defs><marker id="${k.id}a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>` +
      M.transitions.map(([a, e, b]) => { const [x1, y1] = pos[a], [x2, y2] = pos[b], key = a + "|" + e, hot = key === last; const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy), c = 22; const mx = (x1 + x2) / 2 - dy / L * c, my = (y1 + y2) / 2 + dx / L * c;
        const cut = (px, py, qx, qy) => { const ex = qx - px, ey = qy - py, s = Math.min(58 / Math.abs(ex || 1e-9), 23 / Math.abs(ey || 1e-9)); return [px + ex * s, py + ey * s]; }; const A = cut(x1, y1, mx, my), B = cut(x2, y2, mx, my);
        return `<path d="M${A}Q${mx} ${my} ${B}" fill="none" stroke="${hot ? "var(--red)" : used.has(key) ? "var(--ok)" : "var(--soft)"}" stroke-width="${hot ? 5 : used.has(key) ? 3 : 1.5}" marker-end="url(#${k.id}a)"/>`; }).join("") +
      M.states.map(s => box(pos[s][0] - 56, pos[s][1] - 21, 112, 42, s, "", s === st ? "var(--hi)" : "var(--bg)", s === st)).join(""), "wide");
    k.read({ "State": st, "Arrows used": `${used.size} of ${M.transitions.length}`, "Allowed now": M.events.filter(e => T[st + "|" + e]).join(", ") });
  };
  M.events.forEach(e => k.btn(e, () => { const key = st + "|" + e, to = T[key]; if (to) { used.add(key); last = key; log(`${st} --${e}--> ${to}`); k.say(used.size === M.transitions.length ? "All arrows used. You just did a full transition-coverage test by hand." : `Accepted. Now in ${to}.`, "good"); st = to; } else { log(`REJECTED ${e} in ${st}`); last = null; k.say(`${e} is not allowed in ${st}. The state does not change, and the firmware counts it.`, "bad"); } draw(); }));
  host.querySelectorAll(".ctl button").forEach(b => { b.classList.add("mono"); b.style.fontSize = "14px"; }); k.say("Send events. Try to use every arrow. Also try events that make no sense."); draw();
};

/* ---------- 12. Petri net ---------- */
W.petri = host => {
  const k = kit(host, "Two tasks, two shared things", "time and priority. A Petri net says what CAN happen, not when.");
  let m, log = k.log();
  const init = () => m = { A0: 1, A1: 0, A2: 0, B0: 1, B1: 0, B2: 0, bus: 1, sd: 1 };
  const tr = () => { const f = FX(); return [["A takes the bus", { A0: 1, bus: 1 }, { A1: 1 }], ["A takes the storage", { A1: 1, sd: 1 }, { A2: 1 }], ["A gives both back", { A2: 1 }, { A0: 1, bus: 1, sd: 1 }],
    f ? ["B takes the bus", { B0: 1, bus: 1 }, { B1: 1 }] : ["B takes the storage", { B0: 1, sd: 1 }, { B1: 1 }], f ? ["B takes the storage", { B1: 1, sd: 1 }, { B2: 1 }] : ["B takes the bus", { B1: 1, bus: 1 }, { B2: 1 }], ["B gives both back", { B2: 1 }, { B0: 1, bus: 1, sd: 1 }]]; };
  const en = t => Object.entries(t[1]).every(([p, n]) => m[p] >= n);
  const bs = document.createElement("div"); bs.style.cssText = "display:flex;flex-wrap:wrap;gap:10px;flex:1 1 100%";
  const draw = () => {
    const P = { A0: [90, 60, "A idle"], A1: [90, 150, "A holds one"], A2: [90, 240, "A works"], B0: [510, 60, "B idle"], B1: [510, 150, "B holds one"], B2: [510, 240, "B works"], bus: [320, 95, "bus free"], sd: [320, 210, "storage free"] }, t = tr();
    k.stage.innerHTML = svg(640, 290, "Petri net with eight places", `<path d="M90 82v46M90 172v46M510 82v46M510 172v46" class="wire" style="stroke-width:2"/><path d="M112 105L298 95M112 195L298 210M488 105L342 ${FX() ? 95 : 210}M488 195L342 ${FX() ? 210 : 95}" stroke="var(--line)" stroke-width="3"/>` + Object.entries(P).map(([p, [x, y, n]]) => `<circle cx="${x}" cy="${y}" r="22" fill="var(--bg)" stroke="var(--ink)" stroke-width="2"/>${m[p] ? `<circle cx="${x}" cy="${y}" r="9" fill="var(--red)"/>` : ""}<text x="${x + (x > 400 ? 32 : x < 200 ? 32 : 0)}" y="${y + (x === 320 ? 40 : 5)}" ${x === 320 ? 'text-anchor="middle"' : ""}>${n}</text>`).join(""));
    bs.innerHTML = ""; t.forEach(x => { const b = document.createElement("button"); b.type = "button"; b.textContent = x[0]; b.disabled = !en(x); b.onclick = () => { Object.entries(x[1]).forEach(([p, n]) => m[p] -= n); Object.entries(x[2]).forEach(([p, n]) => m[p] += n); log(x[0]); draw(); (bs.querySelector("button:not(:disabled)") || host.querySelector(".rs")).focus(); }; bs.append(b); });
    const dead = !t.some(en), inv = m.bus + m.A1 + m.A2 + m.B2 + (FX() ? m.B1 : 0);
    k.read({ "Steps possible now": t.filter(en).length, "Bus tokens (must be 1)": inv, "Result": dead ? "DEADLOCK" : "can go on" });
    k.say(dead ? "Deadlock: A holds the bus and waits for the storage. B holds the storage and waits for the bus. Nobody can move." : "Each button is one step of one task. Find an order in which both tasks get stuck.", dead ? "bad" : "");
  };
  const FX = k.check("Both tasks take things in the same order (the repair)", false, () => { init(); log(null); draw(); }); host.querySelector(".ctl").append(bs); init(); draw();
};

/* ---------- 13. Race ---------- */
W.race = host => {
  const k = kit(host, "Lose an update by hand", "caches and compiler tricks, which make real races even stranger.");
  let v, t, own, log = k.log(), S = ["read", "add 1", "write"];
  const init = () => { v = 0; own = null; t = { A: { i: 0, r: "-", n: 0 }, B: { i: 0, r: "-", n: 0 } }; };
  const draw = () => {
    k.stage.innerHTML = svg(640, 190, `Shared counter is ${v}`, box(250, 60, 140, 70, "counter = " + v, "shared memory", "var(--hi)") + ["A", "B"].map((n, j) => { const x = j ? 450 : 20, c = t[n]; return `<rect x="${x}" y="20" width="170" height="150" rx="5" fill="var(--bg)" stroke="var(--ink)" stroke-width="${own === n ? 4 : 1.5}"/><text x="${x + 14}" y="46" font-weight="700">Task ${n}${own === n ? " (has lock)" : ""}</text><text x="${x + 14}" y="70">own copy: ${c.r}</text>${S.map((s, i) => `<text x="${x + 14}" y="${98 + i * 22}" ${i === c.i ? 'font-weight="700" style="fill:var(--red)"' : ""}>${i === c.i ? "▶ " : "   "}${s}</text>`).join("")}`; }).join(""));
    const want = t.A.n + t.B.n; k.read({ "Counter": v, "Finished additions": want, "Lost": want - v });
    k.say(want > v && !t.A.i && !t.B.i ? `${want} additions finished, but the counter says ${v}. One update was overwritten.` : "Try this order: A reads, B reads, A adds, B adds, A writes, B writes.", want > v ? "bad" : "");
  };
  const step = n => { const c = t[n]; if (MX() && c.i === 0) { if (own && own !== n) { log(`${n}: waits for the lock`); k.say(`Task ${n} must wait: the other task has the lock.`); return; } own = n; }
    if (c.i === 0) { c.r = v; log(`${n}: read ${v}`); } if (c.i === 1) { c.r++; log(`${n}: add, own copy is ${c.r}`); } if (c.i === 2) { v = c.r; c.n++; log(`${n}: write ${v}`); if (own === n) own = null; } c.i = (c.i + 1) % 3; draw(); };
  k.btn("Step task A", () => step("A"), 1); k.btn("Step task B", () => step("B"), 1); const MX = k.check("Protect with a lock (mutex)", false, () => { init(); log(null); draw(); }); init(); draw();
};

/* ---------- 14. Network conversation ---------- */
W.net = host => {
  const k = kit(host, "From a name to a stored message", "real packets and exact TLS 1.3 details. Several real packets are drawn as one arrow.");
  const X = { Device: 80, DNS: 270, Broker: 560 }, log = k.log(); let msgs = [], n = 0, run = null;
  const make = f => {
    const m = [], A = (a, b, t, l, bad) => m.push({ a, b, t, l, bad });
    A("Device", "DNS", "UDP 53: where is broker.lab?", "DNS"); if (f === "dns") { A("Device", "DNS", "UDP 53: ask again", "DNS"); m.end = ["DNS", "No answer from the name server. The broker may be fine: the device just does not know its address.", "dig broker.lab"]; m.forEach(x => x.bad = 1); return m; }
    A("DNS", "Device", "10.0.20.5", "DNS"); A("Device", "Broker", "TCP SYN to port 8883", "TCP");
    if (f === "port") { A("Broker", "Device", "RST (refused)", "TCP", 1); m.end = ["TCP", "The computer answered, but nothing listens on this port. If a firewall drops the packet, you see silence and a timeout instead.", "nc -vz broker.lab 8883"]; return m; }
    if (f === "loss") { m[m.length - 1].bad = 1; A("Device", "Broker", "SYN again, after about 1 s", "TCP"); }
    A("Broker", "Device", "SYN-ACK", "TCP"); A("Device", "Broker", "ACK: connected", "TCP"); A("Device", "Broker", "TLS ClientHello", "TLS"); A("Broker", "Device", "Certificate + proof of key", "TLS", f === "cert" || f === "clock");
    if (f === "cert") { A("Device", "Broker", "Alert: certificate expired", "TLS", 1); m.end = ["TLS", "The certificate is out of date. The device is right to stop. Renew the certificate, do not switch the check off.", "openssl s_client -connect broker.lab:8883 -CAfile ca.crt"]; return m; }
    if (f === "clock") { A("Device", "Broker", "Alert: certificate not yet valid", "TLS", 1); m.end = ["TLS", "The certificate is fine, but the device thinks it is 1970. Get the time (NTP) before TLS.", "print the device time in the log"]; return m; }
    A("Device", "Broker", "MQTT CONNECT, user sim-01", "MQTT");
    if (f === "pass") { A("Broker", "Device", "CONNACK: not authorised", "MQTT", 1); m.end = ["MQTT login", "The network and TLS work. The broker does not accept this name and password.", "read the broker log"]; return m; }
    A("Broker", "Device", "CONNACK: ok", "MQTT"); A("Device", "Broker", "PUBLISH v1/devices/sim-01/telemetry", "MQTT"); A("Broker", "Device", "PUBACK", "MQTT"); m.end = ["none", "Everything worked. The reading is safe at the broker.", "mosquitto_sub"]; return m;
  };
  const draw = () => {
    const h = 70 + 15 * 25; k.stage.innerHTML = svg(700, h, "Sequence of messages between device, name server and broker", `<defs><marker id="${k.id}b" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>` + Object.entries(X).map(([t, x]) => `<path d="M${x} 44V${h - 6}" stroke="var(--line)" stroke-width="2"/>` + box(x - 50, 10, 100, 32, t)).join("") +
      msgs.slice(0, n).map((q, i) => { const y = 74 + i * 25, a = X[q.a], b = X[q.b], c = q.bad ? "var(--red)" : "var(--blue)", lost = q.bad && q.a === "Device" && /SYN to|UDP/.test(q.t), e = lost ? (a + b) / 2 : b; return `<path d="M${a} ${y}H${e}" stroke="${c}" stroke-width="2.5" marker-end="url(#${k.id}b)"/>${lost ? `<text x="${e + 4}" y="${y + 5}" style="fill:var(--red)">✗</text>` : ""}<text x="${q.b === "DNS" || q.a === "DNS" ? 330 : (a + b) / 2}" y="${y - 5}" text-anchor="${q.b === "DNS" || q.a === "DNS" ? "start" : "middle"}" style="font-size:13px">${q.t}</text>`; }).join(""), "wide");
  };
  const step = () => { if (n >= msgs.length) { clearInterval(run); run = null; k.read({ "Layer that failed": msgs.end[0], "First command to try": msgs.end[2] }); k.say(msgs.end[1], msgs.end[0] === "none" ? "good" : "bad"); return false; } const q = msgs[n++]; log(`${q.l.padEnd(5)} ${q.a} → ${q.b}: ${q.t}${q.bad ? "   <-- problem" : ""}`); draw(); return true; };
  const begin = () => { clearInterval(run); run = null; msgs = make(F()); n = 0; log(null); k.read({ "Layer that failed": "?", "First command to try": "?" }); k.say("Which layer will fail? Say it first, then play."); draw(); };
  const F = k.select("What is broken?", [["none", "Nothing"], ["dns", "The DNS server is down"], ["port", "The broker program is stopped"], ["loss", "One packet is lost"], ["cert", "The certificate has expired"], ["clock", "The device clock is wrong"], ["pass", "The password is wrong"]], begin);
  k.btn("Play", () => { if (n >= msgs.length) begin(); clearInterval(run); run = k.every(calm() ? 1200 : 650, step); }, 1); k.btn("One step", () => { clearInterval(run); if (n > msgs.length - 1 && msgs.done) begin(); step(); }); begin();
};

/* ---------- 15. MQTT ---------- */
const topicMatch = (f, t) => { f = f.split("/"); t = t.split("/"); for (let i = 0; i < f.length; i++) { if (f[i] === "#") return true; if (i >= t.length || (f[i] !== "+" && f[i] !== t[i])) return false; } return f.length === t.length; };
W.mqtt = host => {
  const k = kit(host, "A broker you can see inside", "QoS timing, sessions and logins. It runs in this page: no message leaves your browser.");
  const ret = {}, log = k.log(); let late = false, alive = true;
  const subs = () => [["Dashboard", S1()], ...(late ? [["Late visitor", S2()]] : [])];
  const deliver = (t, p, r) => { if (r) { if (p) ret[t] = p; else delete ret[t]; } let c = 0; subs().forEach(([n, f]) => { if (topicMatch(f, t)) { c++; log(`   → ${n} receives  ${t}  ${p || "(empty)"}`); } }); if (!c) log("   → nobody is subscribed. Without “retained” the message is gone."); draw(); };
  const draw = () => {
    const r = Object.entries(ret); k.stage.innerHTML = svg(700, 230, "Device, broker with retained messages, and subscribers", `<path class="wire" d="M150 110h110M480 80h90M480 160h90" style="stroke-width:2"/>${box(20, 75, 130, 70, "Device", alive ? "connected" : "power lost", alive ? "var(--bg)" : "var(--al)")}<rect x="260" y="20" width="220" height="190" rx="5" fill="var(--bg)" stroke="var(--ink)" stroke-width="1.5"/><text x="370" y="44" text-anchor="middle" font-weight="700">Broker</text><text x="274" y="68" class="sm">retained messages:</text>${r.length ? r.slice(0, 4).map(([t, p], i) => `<text x="274" y="${92 + i * 34}" class="m" style="font-size:12px">${esc(t.slice(-26))}</text><text x="274" y="${107 + i * 34}" class="m" style="font-size:12px;fill:var(--blue)">${esc(p.slice(0, 24))}</text>`).join("") : '<text x="274" y="92" class="sm">none</text>'}${box(570, 50, 115, 60, "Dashboard")}${box(570, 130, 115, 60, "Late visitor", late ? "joined" : "not yet here")}`, "wide");
    k.read({ "Retained messages": r.length, "Subscribers": subs().length, "Device": alive ? "connected" : "lost" });
  };
  const T = k.text("Topic", "v1/devices/sim-01/telemetry"), P = k.text("Message", "23.45"), R = k.check("Retained", false);
  k.btn("Publish", () => { if (/[+#]/.test(T())) return k.say("A message needs one exact topic. + and # are for subscribers only.", "bad"); log(`PUBLISH ${T()}  ${P()}${R() ? "  [retained]" : ""}`); deliver(T(), P(), R()); k.say("Look in the log: who received it?"); }, 1);
  const S1 = k.text("Dashboard subscribes to", "v1/devices/+/telemetry"), S2 = k.text("Late visitor subscribes to", "v1/devices/sim-01/#");
  k.btn("Late visitor joins", () => { late = true; log(`SUBSCRIBE ${S2()}`); const h = Object.entries(ret).filter(([t]) => topicMatch(S2(), t)); h.forEach(([t, p]) => log(`   → Late visitor receives the retained  ${t}  ${p}`)); if (!h.length) log("   → nothing retained, so the visitor sees nothing until the next message"); draw(); });
  k.btn("Cut the device's power", () => { if (!alive) return; alive = false; log("device disappears without DISCONNECT"); log("…broker waits 1.5 × keepalive, then sends the LAST WILL:"); ret["v1/devices/sim-01/status"] = '{"online": false}'; deliver("v1/devices/sim-01/status", '{"online": false}', 1); k.say("The broker spoke for the dead device. A subscriber to the status topic now knows."); });
  k.say("Publish once. Then let the late visitor join. Then do it again with “Retained”."); draw();
};

/* ---------- 16. Subnets ---------- */
W.subnet = host => {
  const k = kit(host, "Same street or other street?", "IPv6 and special routing rules.");
  const I = s => { const p = s.trim().split("."); return p.length === 4 && p.every(x => /^\d{1,3}$/.test(x) && +x < 256) ? p.reduce((a, b) => a * 256 + +b, 0) : null; }, S = n => [24, 16, 8, 0].map(s => Math.floor(n / 2 ** s) % 256).join(".");
  const up = () => {
    const a = I(A()), b = I(B()), p = PX(); if (a === null || b === null) { k.say("An address is four numbers from 0 to 255, separated by dots.", "bad"); return; }
    const sz = 2 ** (32 - p), net = Math.floor(a / sz) * sz, same = Math.floor(b / sz) === Math.floor(a / sz);
    const row = (n, l, y) => `<text x="8" y="${y}">${l}</text>` + n.toString(2).padStart(32, "0").split("").map((c, i) => `<rect x="${86 + i * 18 + (i >> 3) * 8}" y="${y - 17}" width="17" height="24" fill="${i < p ? "var(--blue)" : "var(--bg)"}" opacity="${i < p ? .22 : 1}"/><text class="m" x="${94 + i * 18 + (i >> 3) * 8}" y="${y}" text-anchor="middle">${c}</text>`).join("");
    k.stage.innerHTML = svg(700, 120, "Both addresses in binary, network part shaded", row(a, "device", 36) + row(b, "target", 76) + `<text class="sm" x="86" y="108">shaded = network part (${p} bits)</text>`, "wide");
    k.read({ "Network": S(net) + "/" + p, "Last address": S(net + sz - 1), "Places for devices": p > 30 ? sz : sz - 2, "The packet goes": same ? "directly" : "to the router" });
    k.say(same ? "The shaded parts are equal: same subnet. The device talks to the target directly." : "The shaded parts differ: the device must send the packet to its router (default gateway).", same ? "good" : "");
  };
  const A = k.text("Device address", "192.168.1.10", up), B = k.text("Target address", "192.168.1.200", up), PX = k.slider("Prefix length /", 8, 32, 1, 24, "bits", up); up();
};

/* ---------- 17. Firmware update ---------- */
W.ota = host => {
  const k = kit(host, "Update without bricking the device", "real flash memory and secure boot hardware, which must check the image again at every start.");
  const ST = ["Signature", "Version", "Hash", "Write to slot B", "Start slot B", "Self-test", "Keep slot B"], stop = { sig: 0, old: 1, hash: 2, power: 3, crash: 5 }, log = k.log(); let i = -1, res = "";
  const draw = () => {
    const f = F(), done = i >= ST.length, act = done && res === "ok" ? "B" : "A";
    k.stage.innerHTML = svg(700, 210, "Update steps and the two firmware slots", ST.map((s, n) => `<rect x="${8 + n * 98}" y="20" width="90" height="54" rx="4" fill="${n < i || (done && res === "ok") ? "var(--ok)" : n === i && res ? "var(--red)" : "var(--bg)"}" stroke="var(--ink)"/><text x="${53 + n * 98}" y="52" text-anchor="middle" style="font-size:13px;${n < i || (done && res === "ok") || (n === i && res) ? "fill:var(--bg)" : ""}">${s}</text>`).join("") + box(120, 110, 200, 70, "Slot A: version 1", act === "A" ? "running" : "kept as reserve", act === "A" ? "var(--hi)" : "var(--bg)", act === "A") + box(380, 110, 200, 70, "Slot B: " + (i > 3 || (i === 3 && res) ? (f === "power" ? "half written" : "version 2") : "empty"), act === "B" ? "running" : "not in use", act === "B" ? "var(--hi)" : "var(--bg)", act === "B"), "wide");
    k.read({ "Device runs": act === "B" ? "version 2" : "version 1", "Result": res === "ok" ? "updated" : res ? "stopped safely" : i < 0 ? "ready" : "working" });
  };
  const why = { sig: "The signature does not match the public key in the device. The image was not made by us. Nothing is written.", old: "The version is older than the one that runs. An old version with a known hole must not come back.", hash: "The manifest is genuine, but the image has changed on the way.", power: "Power was lost in the middle of writing. Slot A was never touched, so the device starts version 1.", crash: "Version 2 starts but fails its self-test. The boot program goes back to slot A." };
  const step = () => { if (res) return; i++; const f = F(); if (stop[f] === i) { res = "stop"; log(`${ST[i]}: FAILED`); k.say(why[f], "bad"); } else if (i === ST.length) { res = "ok"; k.say("Version 2 runs. Slot A still holds version 1.", "good"); } else log(`${ST[i]}: ok`); draw(); };
  const rst = () => { i = -1; res = ""; log(null); k.say("Choose a problem, predict where it stops, then step."); draw(); };
  const F = k.select("What goes wrong?", [["none", "Nothing"], ["sig", "Signed by a stranger"], ["old", "An older version is offered"], ["hash", "The image is damaged"], ["power", "Power cut while writing"], ["crash", "New version crashes"]], rst); k.btn("Next step", step, 1); k.btn("Start again", rst); rst();
};
