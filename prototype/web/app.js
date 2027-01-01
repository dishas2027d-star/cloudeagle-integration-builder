import { esc, num, tick, spin, todo, warn, rope, cordX, logoReady, src } from "./parts.js";
import * as S from "./screens.js";

const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
const calm = matchMedia("(prefers-reduced-motion: reduce)"), phone = matchMedia("(max-width: 900px)");
const pause = ms => new Promise(r => setTimeout(r, calm.matches ? Math.min(ms, 60) : ms));
let sid = "", s = { stage: "start", activity: [], versions: [] }, info = {}, stream = null, queue = [], running = false, drawn = "";
const fresh = () => ({ who: "maya", page: "flow", tab: "overview", open: "", from: 0, lines: { files: {}, now: "", done: new Set() }, picked: null, exam: null, repairing: null, why: "", filter: "idle", search: "", sel: new Set(), run: 0, ver: 0, linkError: null, off: null, account: "practice", stamped: false, url: null });
let ui = fresh();

// ---------------------------------------------------------------- talking to the engine
const post = async (path, data) => {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json", "X-Pip": "1" }, body: JSON.stringify(data) });
  const d = await r.json().catch(() => ({ say: "The prototype's server stopped answering." }));
  if (!r.ok) throw Object.assign(new Error(d.say), { status: r.status });
  return d;
};
if (location.search) history.replaceState(null, "", location.pathname);
const doIt = async (what, more = {}) => {
  try { await post("/api/do", { sid, what, ...more }); }
  catch (e) { if (e.status === 404) return begin(); toast(e.message || "The prototype's server isn't running."); draw(true); }
};
async function begin() {
  stream?.close(); ui = fresh(); queue = []; drawn = "";
  ({ sid } = await post("/api/new", {}));
  sessionStorage.setItem("sid", sid);
  s = (await (await fetch(`/api/state?sid=${sid}`)).json()).state;
  listen(0); draw(true);
}
function listen(after) {
  stream = new EventSource(`/api/events?sid=${sid}&after=${after}`);
  stream.onmessage = m => { const e = JSON.parse(m.data); after = e.seq; queue.push(e); work(); };
  stream.onerror = () => { stream.close(); setTimeout(() => listen(after), 1500); };
}
// Events are handled one after another, so an animation always finishes before the next page appears.
async function work() {
  if (running) return;
  running = true;
  while (queue.length) { try { await handle(queue.shift()); } catch (e) { console.error(e); } }
  running = false;
}

async function handle(e) {
  switch (e.type) {
    case "stage": {
      const was = s.stage; s = e.state;
      if (e.stage === "building" || e.stage === "changing") ui.lines = { files: {}, now: "", done: new Set() };
      if (e.stage === "testing") Object.assign(ui, { exam: null, repairing: null, why: "", shown: {} });
      if (["mending", "changing"].includes(e.stage)) ui.why = "";
      if (e.stage === "checking") ui.linkError = null;
      if (e.stage === "live") Object.assign(ui, { who: "maya", stamped: false, sel: new Set(), run: 0 });
      if (["first", "syncing"].includes(e.stage)) { ui.stamped = false; ui.who = "maya"; }
      if (e.stage === "syncing" && ["live", "first", "waiting", "paused"].includes(was)) { s.shown = was; }
      ui.open = "";
      draw(); return;
    }
    case "picked": ui.picked = e.pages; return draw(true);
    case "page": s.opened.push(e.title); await pause(140); return draw(true);
    case "part": ui.lines.now = e.file; ui.lines.files[e.file] = []; return patchCode();
    case "line": ui.lines.files[e.file]?.push(e.text); return patchLine();
    case "part-done": ui.lines.done.add(e.file); return patchCode();
    case "why": ui.why = e.say; $$("#why").forEach(x => x.textContent = e.say); return pause(ui.repairing ? 2600 : 900);
    case "repairing": Object.assign(ui, { repairing: e, exam: null, why: "" }); drawn = ""; draw(); return pause(2200);
    case "exam": ui.exam = e; ui.shown = {}; if (ui.repairing) { ui.repairing = null; drawn = ""; draw(); } else draw(true); return playExam(e);
    case "wish": s = e.state; return draw(true);
    case "problem": s = e.state; if (e.step === "read") { ui.linkError = e; s.stage = "checking"; } toast(e.step === "read" ? "" : e.say); return draw(true);
    case "idle": s = { ...e.state, shown: s.shown }; return draw(true);
  }
}

// ---------------------------------------------------------------- drawing
const DRAW = { start: S.start, checking: S.start, reading: S.reading, plan: S.plan, access: S.access, refused: S.access, ready: S.access, building: S.building, review: S.review, testing: S.testing, stuck: S.stuck, passed: S.passed, changing: S.changing, changed: S.changed, waiting: S.waiting, first: S.first, live: S.live, paused: S.paused, mending: S.paused, mended: S.paused, gone: S.gone };
const STEP = { reading: 0, plan: 0, access: 1, refused: 1, ready: 1, building: 2, review: 2, testing: 3, stuck: 3, passed: 3, changed: 3, waiting: 4 };
const DARK = new Set(["sc-library", "sc-workshop"]);
ui.blocksOf = null;
const blocksOf = lines => { const out = []; for (const l of lines) { const m = l.match(/^\s*#:\s*(.+)$/); if (m) out.push({ note: m[1], code: [] }); else if (out.length) out.at(-1).code.push(l); else if (l.trim()) out.push({ note: "", code: [l] }); } return out.map(b => ({ note: b.note, code: b.code.join("\n").replace(/^\n+|\n+$/g, "") })); };
const checkRows = () => (ui.exam?.result.checks || []).map(c => { const d = ui.shown?.[c.id]; return `<div class="check-line" data-check="${c.id}">${d ? (c.ok ? tick(20, "#2145FF", "#FFFFFF", d === "new" ? "pop" : "") : warn(20)) : todo(20)}<span class="${d ? "" : "muted"}">${esc(c.title)}</span></div>`; }).join("") || `<div class="check-line">${spin(20)}<span>Starting the sandbox</span></div>`;

function draw(same = false) {
  Object.assign(ui, { blocksOf, checkRows });
  const stage = s.stage === "syncing" ? (s.shown === "waiting" ? "waiting" : s.shown || "live") : s.stage;
  const make = ui.page === "rules" ? () => S.rules(s, ui, info) : ui.page === "activity" ? () => S.activity(s, ui) : () => (DRAW[stage] || S.start)(s, ui);
  let page;
  try { page = make(); } catch (e) { console.error(e); return; }
  const key = `${ui.page}/${stage}/${ui.tab}/${ui.who}`, moved = key !== drawn, box = $("#ui"), old = $(".screen:not(.leaving)", box);
  const keep = !moved && old ? $$("[class*=scroll],.codebox", old).map(x => x.scrollTop) : [];
  const el = document.createElement("div");
  el.className = "screen" + (page.page ? " plain" : ""); el.innerHTML = page.html + (ui.open === "menu" ? S.menu(ui) : "");
  if (!moved && old) { $$(".leaf,.rise,.in,.stamp,.find,.sweep,.bars i", el).forEach(x => { if (!(ui.open && x.closest(".up") && !$(".up", old))) x.style.animation = "none"; if (x.classList.contains("sweep")) x.style.backgroundSize = "100% 100%"; }); }
  const active = !moved && document.activeElement, id = active?.name || active?.id || (active?.dataset?.search !== undefined ? "search" : ""), caret = active?.selectionStart;
  if (old && moved) { old.classList.add("leaving"); setTimeout(() => old.remove(), 300); } else old?.remove();
  box.append(el);
  if (keep.length) $$("[class*=scroll],.codebox", el).forEach((x, i) => { x.scrollTop = keep[i] || 0; });
  if (id) { const f = id === "search" ? $("[data-search]", el) : $(`[name="${CSS.escape(id)}"],#${CSS.escape(id)}`, el); if (f) { f.focus({ preventScroll: true }); try { f.setSelectionRange(caret, caret); } catch { } } }
  scene(page.scene, page.page);
  if (moved) { runCord(el); countUp(el); $("#view").scrollTop = 0; $("#say").textContent = $("h1", el)?.textContent.replace(/\s+/g, " ") || ""; if (stage in STEP) ui.from = STEP[stage]; const auto = $("[autofocus]", el); if (auto && !phone.matches) auto.focus(); }
  aim(el); if (moved && $(".threads", el)) threads(el); edges(el);
  drawn = key; bar();
}
function scene(name, plain) {
  document.body.classList.toggle("light", DARK.has(name)); document.body.classList.toggle("plain", !!plain); document.body.dataset.scene = name || "none";
  for (const [id, n] of [["#scene", name], ["#sky", name || "head-sky"]]) {
    const box = $(id), on = $(".on", box); if ((on?.dataset.n || "") === (n || "")) continue;
    on?.classList.remove("on"); setTimeout(() => on?.remove(), 950);
    if (n) { const d = document.createElement("div"); d.dataset.n = n; if (id === "#scene") d.innerHTML = `<i></i><i>${/test/.test(n) ? "<b class=\"plate\">Sandbox</b>" : ""}</i><i></i>`; d.style.setProperty("--pic", `url(${src(n)})`); box.append(d); requestAnimationFrame(() => requestAnimationFrame(() => d.classList.add("on"))); }
  }
}
// the cord ties itself to the next step, and Pip travels along it
function runCord(el) {
  const c = $(".cord", el); if (!c) return;
  const from = +c.dataset.from, to = +c.dataset.to, you = $(".cord-you", c); if (phone.matches) return; if (from >= to || calm.matches) { you.style.left = cordX(to) + "px"; return; }
  $$(".run path", c).forEach(p => { const L = p.getTotalLength(), a = 1 - (to - from) * 243 / L; if (p.classList.contains("twist")) { p.animate([{ opacity: 0 }, { opacity: 0, offset: .8 }, { opacity: .75 }], 1000); return; } p.animate([{ strokeDasharray: `${L * a} ${L}` }, { strokeDasharray: `${L} ${L}` }], { duration: 900, easing: "cubic-bezier(.4,0,.2,1)" }); });
  requestAnimationFrame(() => requestAnimationFrame(() => you.style.left = cordX(to) + "px"));
}
function threads(el) { if (calm.matches) return; $$(".threads path", el).forEach((p, i) => { const L = p.getTotalLength(), k = Math.floor(i / 3); if (p.classList.contains("twist")) p.animate([{ opacity: 0 }, { opacity: .75 }], { duration: 300, delay: 900 + 250 * k, fill: "backwards" }); else p.animate([{ strokeDasharray: `0 ${L}` }, { strokeDasharray: `${L} ${L}` }], { duration: 650, delay: 350 + 250 * k, fill: "backwards", easing: "ease-in-out" }); }); }
function countUp(el) { if (calm.matches) return; $$("[data-count]", el).forEach(x => { const n = +x.dataset.count, t0 = performance.now(); const f = t => { const k = Math.min(1, (t - t0) / 900); x.textContent = num(Math.round(n * (1 - (1 - k) ** 3))); if (k < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); }); }

// each thread runs from a finding to the exact line that proves it, wherever the text wraps
function aim(el) {
  const g = $(".threads", el); if (!g || phone.matches) return;
  const st = $("#stage").getBoundingClientRect(), k = st.width / 1440, y = r => (r.top + r.height / 2 - st.top) / k, dots = $$(".find>i", el), ends = $$(".docs .sweep", el);
  g.innerHTML = dots.map((d, i) => { const a = d.getBoundingClientRect(), b = ends[i].getClientRects()[0], x0 = (a.left + a.width / 2 - st.left) / k, x1 = (b.left - st.left) / k - 8; return rope(`M${x0} ${y(a)}C${x0 + 110} ${y(a)} ${x1 - 130} ${y(b)} ${x1} ${y(b)}`, 4); }).join("");
}
// phones: the scene starts under the menu, and page headers are as tall as what is in them
function edges(el) {
  if (!phone.matches) return;
  const last = $(".cord", el) || $(".nav", el), v = $("#ui").getBoundingClientRect().top; if (last) document.body.style.setProperty("--top", `${Math.round(last.getBoundingClientRect().bottom - v + 4)}px`);
  const pg = $(".page", el), wp = $(".white-page", el); if (pg && wp) wp.style.height = `${Math.round(pg.getBoundingClientRect().top - v + 6)}px`;
}

// code arriving line by line, without redrawing the page
function patchCode() {
  const parts = $("#parts"); if (parts) parts.innerHTML = S.partRows(ui.lines);
  if ($("#code-title") && ui.lines.now) { $("#code-title").textContent = S.TITLES[ui.lines.now]; $("#code-file").textContent = ui.lines.now; }
  const say = $("#build-say"); if (say && ui.lines.now) say.textContent = `${ui.lines.done.size} of 6 parts are done. You don't need to read the code, but it's all here.`;
  const strip = $$(".folds img"); if (strip[2] && ui.lines.now) strip[2].style.opacity = 1;
  const line = $("#climb"); if (line) line.innerHTML = rope("M20 10C10 110 30 210 20 310C10 410 28 450 20 " + Math.max(20, 20 + ui.lines.done.size * 94), 5);
  patchLine();
}
function patchLine() { const c = $("#code"); if (!c || !ui.lines.now) return; c.innerHTML = S.codeHtml(blocksOf(ui.lines.files[ui.lines.now]), true); c.scrollTop = c.scrollHeight; }

// the sandbox run, replayed from its own record so waiting is visible
async function playExam(e) {
  const line = e.line, T = Math.max(...line.map(p => p.t), 1), R = Math.max(...line.map(p => p.records), 1), g = $("#line"), W = 664;
  if (!g || !line.length) { ui.shown = Object.fromEntries(e.result.checks.map(c => [c.id, "new"])); const box = $("#checks"); if (box) box.innerHTML = checkRows(); return pause(1200); }
  const X = t => 4 + t / T * (W - 14), YY = r => 132 - r / R * 112;
  const note = $("#chart-note"), nums = $("#chart-num"), foot = $("#test-foot"), pts = line.map(p => [X(p.t), YY(p.records)]);
  const flag = (t, id) => { const c = e.result.checks.find(c => c.id === id); if (!c || ui.shown[id]) return; ui.shown[id] = "new"; const box = $("#checks"); if (box) box.innerHTML = checkRows(); ui.shown[id] = "old"; };
  const waits = line.filter(p => p.kind === "sleep"), big = waits.reduce((a, b) => b.seconds > (a?.seconds || 0) ? b : a, null);
  const say = t => { if (note) { note.textContent = t; note.style.opacity = t ? 1 : 0; } };
  const total = calm.matches ? 300 : 8200, t0 = performance.now(); let told = "";
  await new Promise(done => {
    const step = now => {
      const k = Math.min(1, (now - t0) / total), t = k * T, seen = line.filter(p => p.t <= t), at = seen.length ? pts[seen.length - 1] : [4, 132], head = [X(t), at[1]];
      const d = "M4 132" + pts.slice(0, seen.length).map(p => `L${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join("") + `L${head[0].toFixed(1)} ${head[1].toFixed(1)}`;
      const box = $("#line"); if (box) box.innerHTML = rope(d, 4) + `<circle cx="${head[0]}" cy="${head[1]}" r="8" fill="#FFFFFF" stroke="#FF5A1F" stroke-width="4"/>`;
      if (nums) nums.textContent = `${num(seen.at(-1)?.records || 0)} records`;
      const last = seen.at(-1);
      if (big && t >= big.t && t < big.t + big.seconds) { told = `At Calendly's speed limit. Waiting ${Math.ceil(big.t + big.seconds - t)} seconds.`; }
      else if (last?.status === 401 || (seen.some(p => p.status === 401) && t < (line.find(p => p.status === 401)?.t || 0) + 5)) told = "The login expired on purpose. Signing in again.";
      else if (seen.some(p => p.note === "dropped") && t < (line.find(p => p.note === "dropped")?.t || 0) + 4) told = "We cut the connection on purpose. Trying again.";
      else told = "";
      say(told);
      if (seen.some((p, i) => p.kind === "renew" && seen[i + 1])) flag(t, "signin");
      if (seen.some(p => p.status === 503) && t > (line.find(p => p.status === 503)?.t || 0) + 3) flag(t, "recover");
      if (big && t > big.t + big.seconds) flag(t, "wait");
      k < 1 ? requestAnimationFrame(step) : done();
    };
    requestAnimationFrame(step);
  });
  say("");
  for (const c of e.result.checks) { if (!ui.shown[c.id]) { flag(0, c.id); await pause(230); } }
  if (foot) foot.innerHTML = e.result.passed === e.result.total ? `<b>All ${e.result.total} checks passed.</b> Now Pip tries it on 25 people.` : `<b>${e.result.passed} of ${e.result.total} checks passed.</b>`;
  await pause(1500);
}

// ---------------------------------------------------------------- the bar under the stage
function bar() {
  const b = $("#bar"), way = { api: `${info.writer}, live`, code: `${info.writer}, live`, replay: `${info.writer}, saved answers`, none: "No model connected" }[info.way] || "", live = ["live", "syncing"].includes(s.stage) && s.live, prac = s.account?.kind !== "real";
  b.innerHTML = `<div class="row"><span class="dim-text wide">Viewing as</span><button data-do="be" data-arg="maya" class="${ui.who === "maya" ? "on" : ""}">Maya</button><button data-do="be" data-arg="daniel" class="${ui.who === "daniel" ? "on" : ""}">Daniel<span class="wide">, who approves</span></button></div>
  <div class="row">${s.stage === "access" || s.stage === "refused" ? `<button data-do="bad-token"><span class="wide">Try a token with wrong permissions</span><span class="thin">Try a wrong token</span></button>` : ""}${s.stage === "review" && prac ? `<button data-do="plant"><span class="wide">What if Pip made a mistake?</span><span class="thin">Plant a mistake</span></button>` : ""}${live && prac ? `<button data-do="rehearse" class="hot"${s.busy ? " disabled" : ""}><span class="wide">What if Calendly changes its API?</span><span class="thin">Change the API</span></button>` : ""}<span class="dim-text wide">${esc(way)}</span><button data-do="again">Start over</button></div>`;
}
function toast(t) { if (!t) return; $$(".toast").forEach(x => x.remove()); const d = document.createElement("div"); d.className = "toast"; d.setAttribute("role", "status"); d.textContent = t; $("#stage").append(d); setTimeout(() => d.remove(), 5200); }

// ---------------------------------------------------------------- what people do
const ACT = {
  example: () => { ui.url = ""; ui.linkError = null; s.asked = ""; s.stage = "start"; draw(true); $("#url")?.focus(); },
  fields: () => { ui.off = [...s.off]; ui.open = "fields"; draw(true); },
  plant: () => doIt("plant"), ask: () => { ui.open = "ask"; draw(true); }, close: () => { ui.open = ""; draw(true); },
  forget: () => { s.wish = null; draw(true); },
  build: () => doIt("build"), test: () => doIt("test"), mend: () => doIt("mend"), sync: () => doIt("sync"), grant: () => doIt("grant"), rehearse: () => { ui.tab = "overview"; ui.page = "flow"; doIt("rehearse"); }, disconnect: () => doIt("disconnect"),
  part: a => { ui.part = a; draw(true); },
  send: a => doIt("send", { kind: a || "new" }), "take-back": () => { ui.who = "maya"; doIt("take-back"); },
  undo: () => doIt("goto", { stage: "live" }), "go-back": a => doIt("go-back", { n: +a }),
  be: a => { ui.who = a; ui.page = "flow"; draw(); if (a === "daniel" && s.stage !== "waiting") toast("Daniel has nothing to approve right now."); },
  approve: async () => { ui.stamped = true; draw(true); await pause(900); doIt("approve"); },
  "bad-token": () => doIt("connect", { kind: "missing" }), again: () => begin(), menu: () => { ui.open = ui.open === "menu" ? "" : "menu"; draw(true); },
  download: () => { location.href = `/api/code?sid=${sid}`; },
  copy: async () => { const t = s.live.idle_people.filter(p => ui.sel.has(p.email)).map(p => `${p.name}, ${p.email}, last active: ${p.ago == null ? "not in 90 days" : Math.floor(p.ago) + " days ago"}`).join("\n"); try { await navigator.clipboard.writeText(t); toast("Copied. Paste it into a message to your Calendly admin."); } catch { toast("Your browser didn't allow copying."); } },
};
document.addEventListener("click", e => {
  const b = e.target.closest("[data-do],[data-page],[data-tab],[data-filter],[data-run],[data-ver]"); if (!b) return;
  const d = b.dataset;
  if (d.do) return ACT[d.do]?.(d.arg);
  if (d.page) { ui.page = d.page; ui.open = ""; return draw(); }
  if (d.tab) { ui.tab = d.tab; return draw(); }
  if (d.filter) { ui.filter = d.filter; ui.sel.clear(); return draw(true); }
  if (d.run) { ui.run = +d.run; return draw(true); }
  if (d.ver) { ui.ver = +d.ver; return draw(true); }
});
document.addEventListener("keydown", e => { if (e.key === "Escape" && ui.open) ACT.close(); if ((e.key === "Enter" || e.key === " ") && e.target.matches("[role=button][tabindex]")) { e.preventDefault(); e.target.click(); } });
document.addEventListener("input", e => { if (e.target.matches("[data-search]")) { ui.search = e.target.value; draw(true); } if (e.target.id === "url") ui.url = e.target.value; });
document.addEventListener("change", e => {
  const t = e.target;
  if (t.dataset.sel) { t.checked ? ui.sel.add(t.dataset.sel) : ui.sel.delete(t.dataset.sel); draw(true); }
  if (t.dataset.field) { ui.off = t.checked ? ui.off.filter(x => x !== t.dataset.field) : [...ui.off, t.dataset.field]; s.off = ui.off; }
  if (t.name === "account") { ui.account = t.value; draw(true); $("[name=token]")?.focus(); }
  if (/^q\d$/.test(t.name)) s.answers[t.name[1]] = +t.value;
});
document.addEventListener("submit", e => {
  e.preventDefault(); const f = e.target, d = Object.fromEntries(new FormData(f));
  if (f.dataset.form === "read") { ui.url = d.url; doIt("read", { url: d.url }); }
  if (f.dataset.form === "decide") doIt("decide", { answers: Object.fromEntries(s.plan.questions.map((_, i) => [i, +d[`q${i}`]])), off: ui.off ?? s.off });
  if (f.dataset.form === "connect") { const real = d.account === "real"; if (real && !d.token?.trim()) return toast("Paste your token first."); doIt("connect", { kind: d.account, token: real ? d.token : "" }); }
  if (f.dataset.form === "wish") { if (d.text.trim()) doIt("wish", { text: d.text.trim() }); }
  if (f.dataset.form === "hint") doIt("hint", { text: d.text.trim() || "Try again" });
});

// ---------------------------------------------------------------- fitting the window
function fit() {
  document.body.classList.toggle("small", phone.matches);
  const st = $("#stage"), v = $("#view"), box = $("#hold");
  if (phone.matches) { st.style.cssText = ""; box.style.cssText = ""; return; }
  const w = v.clientWidth, h = v.clientHeight, k = Math.max(Math.min(w / 1440, h / 1024), Math.min(.8, w / 1440));
  box.style.cssText = `width:${w}px;height:${Math.max(h, 1024 * k)}px`;
  st.style.cssText = `transform:scale(${k});left:${(w - 1440 * k) / 2}px;top:${Math.max(0, (h - 1024 * k) / 2)}px`;
  document.body.style.setProperty("--z", Math.min(1.34, Math.max(1, w / k / 1440)).toFixed(3));
}
addEventListener("resize", fit); phone.addEventListener("change", () => { fit(); draw(true); });

fit();
info = await (await fetch("/api/info")).json();
await logoReady;
const saved = sessionStorage.getItem("sid"), again = saved && await fetch(`/api/state?sid=${saved}`).then(r => r.ok ? r.json() : null).catch(() => null);
if (again && !again.state.busy) { sid = saved; s = again.state; if (s.stage === "checking") s.stage = "start"; listen(again.seq); draw(true); } else await begin();
