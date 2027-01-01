// Every screen, drawn from what the engine reports. Nothing here is made up in the browser.
import { esc, num, img, at, tick, cross, spin, todo, warn, lock, state, face, rope, cord, nav, leaf, cloud, btn, link, spark, paint, ago, clock } from "./parts.js";

const DOCS = "https://developer.calendly.com/api-docs/4b402d5ab3edd-calendly-developer";
const who = ui => ui.who === "daniel" ? "Daniel" : "Maya";
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : "";
const list = a => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a.at(-1);
const ICON = { badge: ["f-badge", 34, 34], mail: ["tool-mail", 38, 29], medal: ["f-medal", 28, 36], calendar: ["f-calendar", 35, 35], clock: ["f-clock", 34, 35], globe: ["f-globe", 28, 35], photo: ["f-photo", 36, 33], link: ["f-link", 32, 35] };
const PARTS = [["client.py", "API client", "Talks to Calendly and nowhere else", "part-client", 72, 66], ["auth.py", "Auth setup", "Borrows the token from the vault on each run", "part-key", 76, 45], ["users_and_usage.py", "Users and usage", "Lists people and the meetings they hosted", "part-people", 78, 54], ["errors.py", "Error handling", "Waits and retries when something fails", "part-umbrella", 72, 66], ["pages.py", "Pagination", "Keeps going until the last page", "part-pages", 72, 66], ["history.py", "Logging", "Notes every request it makes", "part-log", 76, 57]];
export const TITLES = Object.fromEntries(PARTS.map(p => [p[0], p[1]]));

const sky = (theme, ui, extra = "") => nav(theme, "flow", who(ui)) + extra;
export const menu = ui => `<div class="dim in" data-do="close"></div><section class="leaf up menu-sheet" style="left:0;top:0;width:360px"><div class="paper"><h2 class="h2">Menu</h2>${[["flow", "Integrations"], ["rules", "Safety rules"], ["activity", "Activity"]].map(([id, t]) => `<button data-page="${id}" class="${ui.page === id ? "on" : ""}">${t}</button>`).join("")}</div><i class="flap"></i></section>`;
const sheetUp = (x, y, w, body) => `<div class="dim in" data-do="close"></div>` + leaf(x, y, w, body, { cls: "up" });
const oops = s => s.error ? `<div class="row body strong in" style="margin-top:16px;gap:10px;align-items:flex-start">${warn(22)}<span>${esc(s.error)}</span></div>` : "";

// 1 ---------------------------------------------------------------- start
export function start(s, ui) {
  const bad = ui.linkError, busy = s.stage === "checking" && !bad;
  return { scene: bad ? "sc-startlost" : "sc-start", html: sky("dark", ui) + `
  <form class="abs col white" data-form="read" style="left:64px;top:${bad ? 176 : 190}px;width:680px">
    <h1 class="hero">${bad ? (bad.kind === "locked" ? "Pip can't open <br>that page" : "Pip couldn't <br>read that link") : "Connect any app <br>from its API docs"}</h1>
    <p class="lead" style="margin-top:28px;width:600px">${bad ? esc(bad.say) : "Paste the link. Pip reads the docs, writes the integration and tests it in a sandbox. Nothing touches your real data until you approve it."}</p>
    <label class="strong" for="url" style="margin-top:44px;font-size:16px">Link to the API docs</label>
    <input class="field" id="url" name="url" type="text" inputmode="url" autocomplete="off" spellcheck="false" style="margin-top:10px;width:628px;border:${bad ? "4px solid #FF5A1F" : "2px solid #FFFFFF"}" value="${esc(ui.url ?? s.asked ?? "") || DOCS}"${busy ? " disabled" : ""}>
    <div class="row" style="margin-top:20px;gap:28px"><button class="btn btn-go"${busy ? " disabled" : ""}>${busy ? spin(20) + "&nbsp;&nbsp;Opening the link" : bad ? "Try this link" : "Read the docs"}</button>${bad ? link("Use the Calendly example", "example", { cls: "white" }) : ""}</div>
  </form>
  ${bad ? "" : `<div class="abs row" style="left:64px;top:884px;gap:36px">${[["guard-lock", 51, 68, "Read-only", "access"], ["guard-dome", 50, 68, "Tested before", "it goes live"], ["guard-cord", 74, 63, "Undo it", "any time"]].map(([n, w, h, a, b]) => `<div class="row" style="gap:12px">${img(n, w, h)}<div class="body strong">${a} <br>${b}</div></div>`).join("")}</div>`}` };
}

// 2 ---------------------------------------------------------------- reading
export function reading(s, ui) {
  const picked = ui.picked || [], open = new Set(s.opened || []), done = picked.filter(p => open.has(p.title)).length, all = picked.length && done === picked.length;
  return { scene: "sc-reading", html: sky("dark", ui, cord(0, "dark")) + leaf(776, 200, 600, `
    <h1 class="h1" style="font-size:42px">Pip is reading <br>the docs</h1>
    <p class="body muted" style="margin-top:12px">${picked.length ? `Skimmed the list of ${num(s.index?.pages)} pages and opened the ${picked.length} that matter.` : `Skimming the list of ${num(s.index?.pages)} pages.`}</p>
    <div class="bar" style="margin-top:20px"><i style="width:${all ? 82 : picked.length ? 18 + 56 * done / picked.length : 9}%;transition:width .6s"></i></div>
    <div class="col" style="margin-top:14px">${(picked.length ? picked : [{ title: "Choosing which pages to open" }]).map(p => `<div class="line in" style="min-height:46px">${!picked.length || !open.has(p.title) ? spin(20) : tick(20)}<span class="${open.has(p.title) ? "strong" : ""}">${esc(p.title)}</span></div>`).join("")}</div>
    ${all ? `<div class="row strong in" style="margin-top:20px;gap:12px">${spin(22)}Working out the plan, and checking it against the docs</div>` : ""}`, { pad: "40px 44px" }) + cloud(1, 700, 872, 280, 116) + cloud(5, 1190, 826, 260, 182, "b") };
}

// 3 ---------------------------------------------------------------- the plan
const FIND = { people: ["r-people", 52, 50], usage: ["f-calendar", 46, 46], limit: ["f-clock", 45, 47], gap: ["f-door-shut", 34, 48] };
export function plan(s, ui) {
  const p = s.plan, f = p.findings, ys = [348, 414, 480, 546], qy = [430, 552, 674, 796];
  return { scene: "sc-library", html: sky("light", ui, cord(0, "light")) + `
  <div class="abs col" style="left:64px;top:190px;width:840px"><h1 class="h1" style="font-size:44px">What Pip found in ${esc(p.app)}'s docs</h1><p class="lead muted" style="margin-top:8px;font-size:18px">It has ${num(s.index.endpoints)} endpoints. Your integration needs ${p.endpoints.length} of them, all read-only.</p></div>
  <svg class="abs threads" style="left:0;top:0" width="1440" height="1024" viewBox="0 0 1440 1024" fill="none" aria-hidden="true">${f.map((_, i) => rope(`M706 ${ys[i]}C800 ${ys[i]} 810 ${qy[i]} 936 ${qy[i]}`, 4)).join("")}</svg>
  <div class="abs col" style="left:64px;top:306px;width:652px">${f.map((x, i) => `<div class="find in" style="height:66px;animation-delay:${.15 * i}s"><div class="find-i">${img(...FIND[x.kind])}</div><div style="flex:1"><h3 class="h3">${esc(x.title)}</h3><p class="small muted">${esc(x.say)}</p><p class="proof"><q>${esc(x.quote)}</q> ${esc(x.from)}</p></div><i></i></div>`).join("")}</div>`
  + leaf(906, 330, 470, `<div class="small muted" style="padding-left:46px">${esc(s.index.site)}</div><div class="doc">${f.map((x, i) => `<h4 style="margin-top:${i ? 26 : 18}px">${esc(x.from)}</h4><p style="line-height:24px"><span class="sweep" style="animation-delay:${.7 + .25 * i}s">${esc(x.quote)}</span></p>`).join("")}</div>
     <div class="row small strong" style="margin-top:24px;gap:10px;color:#2145FF">${tick(20)}All ${s.proof.quotes} quotes checked word for word</div>`, { pad: "24px 32px 28px", cls: "d1 docs" })
  + at("bit-clip", 936, 294, 31, 92) + at("pip-read", 1130, 150, 180, 189, "Pip leaning over the page, reading", "rise")
  + leaf(64, 604, 760, `<form data-form="decide">${p.questions.map((q, i) => `<fieldset style="border:0;${i ? "margin-top:20px" : ""}"><legend class="h3" style="font-family:'Funnel Display';font-weight:700">${esc(q.ask)}</legend><div class="row top" style="margin-top:10px;gap:24px">${q.options.map((o, k) => `<label class="pick" style="width:326px"><input type="radio" name="q${i}" value="${k}"${(s.answers[i] ?? q.suggested) === k ? " checked" : ""}><span class="dot"></span><span class="col"><span class="strong">${esc(o.label)}</span><span class="answer">${esc(o.note)}</span></span></label>`).join("")}</div></fieldset>`).join("")}
     <div class="row" style="margin-top:22px;gap:24px"><button class="btn btn-go">Use this plan</button>${link("Choose what to bring in", "fields")}</div></form>`, { pad: "26px 36px 28px", cls: "d2" }) + at("bit-pin", 716, 566, 46, 70)
  + (ui.open === "fields" ? fields(s, ui) : "") };
}
function fields(s, ui) {
  const p = s.plan, off = new Set(ui.off ?? s.off);
  return sheetUp(300, 150, 840, `<h1 class="h1" style="font-size:38px">Choose what to bring in</h1><p class="body muted" style="margin-top:6px">The first five make the report work. Anything switched off is never kept.</p>
    <div class="t fl" style="margin-top:16px">${p.fields.map((f, i) => `<div><span><label class="tog"><input type="checkbox" data-field="${esc(f.name)}"${off.has(f.name) ? "" : " checked"}${i < 5 ? " disabled" : ""} aria-label="${esc(f.name)}"><i></i></label></span><span class="${off.has(f.name) ? "muted" : "strong"}"><span class="fi">${img(...ICON[f.icon])}</span>${esc(f.name)}</span><span class="small muted" style="white-space:normal">${esc(f.note)}</span></div>`).join("")}
    ${p.private.slice(0, 2).map(x => `<div><span style="padding-left:13px">${lock(22)}</span><span class="strong"><span class="fi">${img("f-door-shut", 25, 36)}</span><span style="white-space:normal;width:206px;line-height:19px">${esc(x.what)}</span></span><span class="small muted">Always blocked by CloudEagle</span></div>`).join("")}</div>
    <div class="row" style="margin-top:22px">${btn("Done", "close")}</div>`);
}

// 4 ---------------------------------------------------------------- access
export function access(s, ui) {
  const p = s.plan, a = s.account, refused = s.stage === "refused", ready = s.stage === "ready", busy = s.busy === "connect", mine = ui.account === "real";
  const perm = x => `<div class="perm" style="min-height:50px">${x.ok === undefined ? tick() : x.ok ? tick(22, "#2145FF", "#FFFFFF", "pop") : warn()}<div><div class="strong">${x.ok === false && /^(Missing|Too much):/.test(x.say) ? x.say.split(":")[0] + ": " : ""}${esc(x.title)}</div><div class="small muted">${esc(x.ok === false ? x.say.replace(/^(Missing|Too much): (.)/, (_, a, b) => b.toUpperCase()) : x.why || "")}</div></div><div class="mono muted">${esc(x.scope)}</div></div>`;
  const perms = refused || ready ? a.found.map(x => ({ ...x, why: p.permissions.find(y => y.scope === x.scope)?.why })) : p.permissions;
  return { scene: "sc-access", html: sky("dark", ui, cord(1, "dark", ui.from)) + leaf(616, 180, 760, `
    <h1 class="h1" style="font-size:40px">${refused ? "This token doesn't fit" : ready ? "Access checked" : "Give read-only access"}</h1>
    ${refused ? `<p class="body muted" style="margin-top:8px">Its permissions don't match your plan, so CloudEagle turned it away.</p>` : ready ? `<p class="body muted" style="margin-top:8px">The token can read what the plan needs and nothing more.</p>` : `<p class="body muted" style="margin-top:8px">${esc(p.who_can_connect)}</p>`}
    <div class="row" style="margin-top:20px;gap:14px">${img("f-door-open", 30, 44)}<h3 class="h3">${refused || ready ? "What the token can do" : "The integration can read"}</h3></div>
    <div class="col">${perms.map(perm).join("")}</div>
    <div class="row" style="margin-top:16px;gap:14px">${img("f-door-shut", 31, 44)}<h3 class="h3">CloudEagle always blocks</h3></div>
    <div class="col">${p.private.slice(0, ready || refused ? 1 : 2).map(x => `<div class="perm" style="min-height:50px">${cross()}<div><div class="strong">${esc(x.what)}</div><div class="small muted">${esc(x.why)}</div></div></div>`).join("")}<div class="perm" style="min-height:44px">${cross()}<div class="strong">Creating, changing or deleting anything</div></div><div class="perm" style="min-height:44px">${cross()}<div class="strong">Any address except ${esc(p.api_host)}</div></div></div>
    ${ready ? `<div class="row strong in" style="margin-top:20px;gap:10px;color:#2145FF">${img("r-safe", 27, 30)}The token is locked in the vault. Pip can't see it.</div><div class="row" style="margin-top:18px">${btn("Write the integration", "build")}</div>` : `
    <form data-form="connect" style="margin-top:18px"><div class="row top" style="gap:24px"><label class="pick" style="width:300px"><input type="radio" name="account" value="practice"${mine ? "" : " checked"}><span class="dot"></span><span class="col"><span class="strong">Practice account</span><span class="answer">248 made-up people</span></span></label><label class="pick" style="width:320px"><input type="radio" name="account" value="real"${mine ? " checked" : ""}><span class="dot"></span><span class="col"><span class="strong">My own ${esc(p.app)} token</span><span class="answer">Stays on this computer, in memory only</span></span></label></div>
    ${mine ? `<input class="field in" name="token" type="password" autocomplete="off" placeholder="${esc(p.app)} access token" aria-label="${esc(p.app)} access token" style="margin-top:14px;height:52px">` : ""}
    <div class="row" style="margin-top:18px;gap:24px"><button class="btn btn-go"${busy ? " disabled" : ""}>${busy ? spin(20) + "&nbsp;&nbsp;Checking" : refused ? "Check again" : "Check access"}</button></div></form>`}${oops(s)}`, { pad: "34px 48px 34px" }) + cloud(1, 1140, 902, 300, 124) };
}

// 5 ---------------------------------------------------------------- building and reading the code
const foldStrip = n => `<div class="abs row folds" style="left:1010px;top:184px;width:366px;height:104px;align-items:flex-end;justify-content:space-between">${[71, 65, 74, 70].map((w, i) => img("fold-" + (i + 1), w, 98, "", `opacity:${i < n ? 1 : .3};transition:opacity .6s`)).join("")}</div>`;
const codeRows = (blocks, live) => blocks.map((b, i) => `<div class="cb"><p>${esc(b.note)}</p><pre class="${live && i === blocks.length - 1 ? "typing" : ""}">${paint(b.code)}</pre></div>`).join("");
export function building(s, ui) {
  const L = ui.lines, names = Object.keys(L.files), now = L.now || PARTS[0][0], done = L.done.size;
  return { scene: "sc-workshop", html: sky("light", ui, cord(2, "light", ui.from)) + `
  <div class="abs col" style="left:64px;top:190px;width:900px"><h1 class="h1">Pip is writing your integration</h1><p class="lead muted" id="build-say" style="margin-top:8px">${names.length ? `${done} of 6 parts are done. You don't need to read the code, but it's all here.` : "Starting with a blank page."}</p></div>${foldStrip(names.length ? 3 : 2)}
  <svg class="abs" id="climb" style="left:80px;top:320px;overflow:visible" width="40" height="560" viewBox="0 0 40 560" fill="none" aria-hidden="true"></svg>
  <div class="abs col" id="parts" style="left:64px;top:308px;width:476px">${partRows(L)}</div>`
  + leaf(580, 316, 796, `<div class="row" style="gap:20px;height:32px;color:#FFFFFF"><h3 class="h3" id="code-title">${esc(TITLES[now])}</h3><span class="mono" id="code-file" style="color:#A9B9FF">${esc(now)}</span></div><div class="codebox" id="code" style="color:#FFFFFF">${codeRows(ui.blocksOf(L.files[now] || []), true)}</div>`, { cls: "dark", pad: "24px 36px 26px" }) + at("pip-build", 1150, 797, 226, 216, "Pip folding paper", "rise") };
}
export const partRows = L => PARTS.map(([f, t, d, i, w, h]) => `<div class="part${L.now === f && !L.done.has(f) ? " on" : ""}${L.files[f] ? "" : " later"}"><div class="part-i">${img(i, w, h)}</div><div class="part-t"><h3 class="h3">${t}</h3><p>${d}</p></div><span class="state-of">${L.done.has(f) ? tick(24, "#2145FF", "#FFFFFF", "pop") : L.now === f ? spin(24) : ""}</span></div>`).join("");
export const codeHtml = codeRows;

export function review(s, ui) {
  const now = ui.part && s.parts[ui.part] ? ui.part : "users_and_usage.py", w = s.wish;
  return { scene: "sc-workshop", html: sky("light", ui, cord(2, "light")) + `
  <div class="abs row between" style="left:64px;top:190px;width:1312px"><div class="col"><h1 class="h1">All 6 parts are written</h1><p class="lead muted" style="margin-top:6px">Look around, or go straight to the test. Nothing has run yet.</p></div>${btn("Start the test", "test")}</div>
  <div class="abs col mini" style="left:64px;top:316px;width:268px">${PARTS.map(([f, t, , i, a, b]) => `<button data-do="part" data-arg="${f}" class="${f === now ? "on" : ""}">${img(i, 46, Math.round(46 * b / a))}<span>${t}</span>${tick(20)}</button>`).join("")}</div>`
  + leaf(360, 316, 1016, `<div class="row between" style="height:32px;color:#FFFFFF;padding-right:40px"><div class="row" style="gap:18px"><h3 class="h3">${TITLES[now]}</h3><span class="mono" style="color:#A9B9FF">${now}</span></div>${link("Download the code", "download", { cls: "white", style: "font-size:14px" })}</div><div class="codebox" style="color:#FFFFFF;height:470px">${codeRows(s.parts[now].blocks)}</div>`, { cls: "dark", pad: "24px 34px 26px" })
  + at("pip-master", 1186, 772, 168, 243, "Pip presenting", "rise") };
}

// 6 ---------------------------------------------------------------- the sandbox
export function testing(s, ui) {
  const x = ui.exam, fix = ui.repairing;
  return { scene: fix && !x ? "sc-testfail" : "sc-test", html: sky("dark", ui, cord(3, "dark", ui.from)) + leaf(616, 190, 760, fix && !x ? `
    <h1 class="h1" style="font-size:42px">Pip found a problem <br>and is fixing it</h1><p class="body muted" style="margin-top:10px">Try ${fix.try} of ${fix.of}. After that, a person decides.</p>
    <div class="row top" style="margin-top:26px;gap:14px">${warn(24)}<div class="col"><h3 class="h3">${esc(fix.problem)}</h3><p class="body muted">${esc(fix.say)}</p></div></div>
    <div class="row strong" style="margin-top:28px;gap:12px">${spin(24)}<span id="why">${esc(ui.why || "Working out what went wrong")}</span></div>` : `
    <h1 class="h1" style="font-size:42px" id="test-title">Testing with 1,000 <br>made-up people</h1><p class="body muted" style="margin-top:10px" id="test-say">Nothing here touches your real ${esc(s.plan.app)}. Trouble is added on purpose.</p>
    <div class="chart" style="margin-top:18px"><svg width="664" height="164" viewBox="0 0 664 164" fill="none" aria-hidden="true"><path d="M0 134H664" stroke="#B9C8F5" stroke-width="2"/><g id="line"></g></svg><p class="small abs strong" id="chart-note" style="left:0;top:0;width:420px;opacity:0;transition:opacity .3s"></p><p class="small abs" id="chart-num" style="right:0;top:142px;text-align:right"></p><p class="small abs muted" style="left:0;top:142px">Records read, over time</p></div>
    <div id="checks" class="two" style="margin-top:20px">${ui.checkRows()}</div>
    <p class="body" id="test-foot" style="margin-top:20px;min-height:24px"></p>`, { pad: "36px 48px" }) };
}

export function stuck(s, ui) {
  const bad = (s.exam?.checks || []).filter(c => !c.ok);
  return { scene: "sc-testfail", html: sky("dark", ui, cord(3, "dark")) + leaf(616, 190, 760, `
    <h1 class="h1" style="font-size:42px">${bad.length === 1 ? "1 check didn't pass" : `${bad.length} checks didn't pass`}</h1><p class="body muted" style="margin-top:8px">Nothing has gone live, and your data is untouched.</p>
    ${bad.slice(0, 2).map(c => `<div class="row top" style="margin-top:20px;gap:14px">${warn(24)}<div class="col"><h3 class="h3">${esc(c.title)}</h3><p class="body muted">${esc(c.say)}</p></div></div>`).join("")}
    ${s.tries.length ? `<h3 class="h3" style="margin-top:24px">What Pip tried</h3><div class="col">${s.tries.slice(0, 3).map((t, i) => `<div class="line" style="min-height:44px"><b>${i + 1}</b><span style="flex:1">${esc(t.why || t.problem)}</span></div>`).join("")}</div>` : ""}
    <form data-form="hint"><label class="strong" for="hint" style="display:block;margin-top:22px">Give Pip a hint</label><textarea class="area" id="hint" name="text" rows="2" style="margin-top:8px" placeholder="Anything you know about how this app works"></textarea><div class="row" style="margin-top:18px;gap:24px"><button class="btn btn-go">Try once more</button></div></form>${oops(s)}`) };
}

export function passed(s, ui) {
  const x = s.exam, rows = s.sample.people, w = s.words;
  return { scene: "sc-test", html: sky("dark", ui, cord(3, "dark")) + leaf(616, 172, 760, `
    <h1 class="h1" style="font-size:40px">All ${x.total} checks passed</h1>
    <p class="body muted" style="margin-top:6px">${num(x.requests)} requests on ${num(x.people)} made-up people. ${num(x.hidden)} private details were removed before the code saw them.</p>
    ${s.tries.length ? `<div class="bub pip row" style="margin-top:12px;gap:12px">${face("Pip", 36)}<span style="flex:1"><b>Fixed ${s.tries.length === 1 ? "1 problem" : s.tries.length + " problems"} on the way.</b> ${esc(s.tries.at(-1).why)}</span></div>` : ""}
    <div class="two" style="margin-top:14px">${x.checks.map(c => `<div class="check-line" title="${esc(c.say)}" style="font-size:14px;line-height:18px">${tick(18)}<span>${esc(c.title)}</span></div>`).join("")}</div>
    <h3 class="h3" style="margin-top:18px">Then, ${s.sample.count} of ${s.account.kind === "real" ? "your real" : "the practice"} people</h3>
    <div class="tbl scroll" style="margin-top:4px;height:${s.tries.length ? 210 : 290}px"><div class="tr th" style="position:sticky;top:0;background:#FDFDFF"><span>Person</span><span>Role</span><span>${esc(cap(w.many))}, 30 days</span><span>${esc(w.last)}</span></div>
    ${rows.map(p => `<div class="tr" style="height:40px"><span class="strong row" style="gap:10px">${face(p.name, 28)}${esc(p.name)}</span><span>${esc(cap(p.role))}</span><span>${num(p.usage)}</span><span>${p.last_used ? ago((Date.now() - new Date(p.last_used)) / 864e5) : "Not in 30 days"}</span></div>`).join("")}</div>
    <div class="row" style="margin-top:20px;gap:24px">${btn("These look right, send for approval", "send")}${link("Ask for a change", "ask")}</div>${oops(s)}`, { pad: "32px 44px 32px" }) + (ui.open === "ask" ? ask(s, ui) : "") };
}

// asking for a change in your own words
function ask(s, ui) {
  const w = s.wish, busy = s.busy === "wish";
  return sheetUp(390, 236, 660, `<div class="row" style="gap:16px">${img("pip-ask", 74, 82)}<div class="col"><h1 class="h1" style="font-size:36px">What should change?</h1><p class="body muted">Say it the way you'd tell a colleague.</p></div></div>
    ${w ? `<div class="col" style="margin-top:22px;gap:12px"><div class="bub me">${esc(w.text)}</div>${w.reply ? `<div class="row top in" style="gap:12px">${face("Pip", 44)}<div class="bub pip" style="flex:1">${esc(w.reply)}${w.possible && w.parts?.length ? ` <br> <br><b>${w.parts.length === 1 ? "1 part changes" : w.parts.length + " parts change"}:</b> ${esc(list(w.parts.map(p => TITLES[p])))}. The safety checks run again.` : ""}</div></div>` : `<div class="row" style="gap:12px">${spin(24)}<span class="muted">Pip is thinking about it</span></div>`}</div>
      ${w.reply ? `<div class="row" style="margin-top:22px;gap:24px">${w.possible ? btn("Make the change", "grant") : ""}${link(w.possible ? "Never mind" : "Ask for something else", "forget")}</div>` : ""}`
    : `<form data-form="wish" style="margin-top:20px"><textarea class="area" name="text" rows="3" aria-label="What should change" autofocus>${esc(ui.wishText ?? "Leave out shared accounts like sales@, support@ and demo@.")}</textarea><div class="row" style="margin-top:18px;gap:24px"><button class="btn btn-go"${busy ? " disabled" : ""}>Ask Pip</button>${link("Cancel", "close")}</div></form>`}${oops(s)}`);
}

export function changing(s, ui) {
  return { scene: "sc-workshop", html: sky("light", ui, cord(2, "light")) + leaf(300, 270, 840, `<div class="row" style="gap:16px">${spin(34)}<h1 class="h1" style="font-size:40px">Pip is making the change</h1></div><p class="lead muted" id="why" style="margin-top:14px">${esc(ui.why || s.wish?.text || "")}</p><div class="codebox" id="code" style="background:#0B1457;color:#FFFFFF;border-radius:6px;padding:14px 20px;height:330px;margin-top:22px"></div>`) + at("pip-build", 1090, 780, 236, 226, "", "rise") };
}
const diffs = d => d.map(f => `<p class="small muted" style="margin-top:14px">${esc(f.title)}</p><div class="diff" style="margin-top:6px">${f.lines.slice(0, 7).map(l => `<div class="${l.kind}" style="height:auto;min-height:34px;padding:6px 14px"><span>${l.kind === "add" ? "After" : "Before"}</span><pre style="font-size:12.5px;white-space:pre-wrap">${esc(l.text.trim().replace(/^#: /, "# "))}</pre></div>`).join("")}</div>`).join("");
export function changed(s, ui) {
  const c = s.compare;
  return { scene: "sc-workshop", html: sky("light", ui, cord(3, "light")) + leaf(200, 190, 1040, `<h1 class="h1" style="font-size:40px">Here's what changes</h1><p class="lead muted" style="margin-top:6px;font-size:18px">${esc(s.wish.why || s.wish.text)}</p>
    <div class="row top" style="gap:44px;margin-top:20px"><div class="col" style="width:380px"><div class="row strong" style="gap:10px">${tick()}${c.safe} of ${c.of} safety checks passed</div>
    <h3 class="h3" style="margin-top:22px">${c.was === c.now ? `Still ${num(c.now)} people` : `${num(c.was)} people become ${num(c.now)}`}</h3>
    ${c.gone_count ? `<p class="body muted" style="margin-top:4px">No longer counted:</p><div class="col" style="margin-top:6px">${c.gone.map(n => `<div class="row" style="gap:12px;height:42px">${face(n, 30)}<b>${esc(n)}</b></div>`).join("")}</div>` : ""}
    ${c.moved_count ? `<p class="body muted" style="margin-top:12px">Numbers change for ${num(c.moved_count)} people:</p>${c.moved.slice(0, 4).map(m => `<div class="row between" style="height:34px"><b>${esc(m.name)}</b><span>${num(m.was)} to ${num(m.now)}</span></div>`).join("")}` : `<p class="body muted" style="margin-top:12px">Everyone else's numbers stay the same.</p>`}</div>
    <div class="col scroll tall" style="width:520px;max-height:430px"><h3 class="h3">In the code</h3>${diffs(c.diff)}</div></div>
    <div class="row" style="margin-top:26px;gap:24px">${btn("Send for approval", "send", { arg: "change" })}${s.versions.length ? link("Leave it as it was", "undo") : ""}</div>`) };
}

// 7 ---------------------------------------------------------------- approval
export function waiting(s, ui) {
  const what = s.request.what, a = s.activity, x = s.exam, t = clock(s.request.at);
  if (ui.who !== "daniel") return { scene: "sc-waiting", html: sky("dark", ui, cord(4, "dark", ui.from)) + leaf(64, 208, 720, `
    <div class="row" style="gap:20px">${face("Daniel", 76)}<div class="col"><h1 class="h1" style="font-size:42px">Daniel has your request</h1><p class="lead muted" style="margin-top:4px">Nothing runs until Daniel approves it.</p></div></div>
    <div class="col time" style="margin-top:26px">${a.filter(e => e.tone !== "stop").slice(0, 4).reverse().map(e => `<div style="height:56px">${tick()}<b style="width:78px">${clock(e.at)}</b><p>${esc(e.who === "Maya" ? "You " + e.what[0].toLowerCase() + e.what.slice(1) : e.what)}</p></div>`).join("")}<div style="height:56px">${spin()}<b style="width:78px">${t}</b><p><strong>Waiting for Daniel</strong></p></div></div>
    <div class="row" style="margin-top:24px;gap:24px">${btn("See it as Daniel", "be", { arg: "daniel" })}${link("Take it back", "take-back")}</div>`) };
  const p = s.plan, title = what === "new" ? `Maya wants to <br>connect ${esc(p.app)}` : what === "fix" ? "Pip has a fix <br>for " + esc(p.app) : `Maya wants to <br>change ${esc(p.app)}`;
  const rows = what === "new" ? [["Reads", "People, their roles and the " + s.words.many], ["Can't do", `Change anything in ${esc(p.app)}, or see guest details`], ["Tested", `${x.passed} of ${x.total} checks passed, and Maya looked at ${s.sample.count} people`], ["Starts with", "25 people. Everyone else follows if the numbers match"], ["If it breaks", "It stops itself and keeps the last good numbers"]]
    : what === "fix" ? [["What broke", esc(s.paused?.why || "")], ["The fix", esc(s.why)], ["Tested", `${x.passed} of ${x.total} checks passed`], ["Until then", "The sync stays paused and the old numbers stay"]]
      : [["Asked for", esc(s.wish?.text || "")], ["The change", esc(s.wish?.why || "")], ["Effect", s.compare.was === s.compare.now ? "The number of people stays the same" : `${num(s.compare.was)} people become ${num(s.compare.now)}`], ["Tested", `${s.compare.safe} of ${s.compare.of} safety checks passed`]];
  return { scene: "sc-approve", html: `<div class="abs" style="left:-1440px;top:0;width:4320px;height:190px;background:linear-gradient(180deg,#0A34D8,rgba(10,52,216,.88) 55%,rgba(10,52,216,0))"></div>` + sky("dark", ui, cord(4, "dark")) + leaf(64, 204, 700, `
    <div class="row" style="gap:22px">${face(what === "fix" ? "Pip" : "Maya", 92)}<h1 class="h1" style="font-size:42px">${title}</h1></div>
    <p class="body muted" style="margin-top:14px">You run IT, so this comes to you. Nobody can approve their own integration.</p>
    <div class="facts" style="margin-top:18px">${rows.map(([a, b]) => `<div style="padding:10px 0"><span style="width:112px">${a}</span><p style="flex:1">${b}</p></div>`).join("")}</div>
    <div class="row" style="margin-top:26px;gap:16px">${btn(what === "new" ? "Approve for 25 people" : what === "fix" ? "Approve the fix" : "Approve the change", "approve", { off: !!s.busy })}${btn("Send it back", "take-back", { alt: 1, off: !!s.busy })}</div>
    <div class="row small muted" style="margin-top:16px;gap:10px">${face("Daniel", 30)}Approving as Daniel Okafor. This goes on record.</div>`) + (ui.stamped ? at("bit-seal", 610, 700, 150, 150, "Approved", "stamp") : "") };
}

export function first(s, ui) {
  const f = s.first;
  return { scene: "sc-first-flight", html: sky("dark", ui) + `<div class="abs col white" style="left:64px;top:128px;width:700px"><h1 class="hero">${f.count} people <br>are live</h1><p class="lead" style="margin-top:20px;font-size:22px">${s.account.kind === "real" ? "Compare them with what you see in Calendly." : "CloudEagle's numbers match Calendly's."}</p><div class="row" style="margin-top:24px;gap:22px"><div class="stack">${f.people.slice(0, 6).map(n => face(n, 48, 3)).join("")}</div><span class="body strong" style="margin-left:8px">and ${f.count - Math.min(6, f.people.length)} more</span></div></div>`
  + leaf(64, 520, 1312, `<div class="row top" style="gap:72px"><div class="col" style="width:760px"><h3 class="h3">The first sync</h3><div class="t cmp" style="margin-top:8px"><div class="h"><span></span><span>${esc(s.plan.app)}</span><span>CloudEagle</span><span></span></div>${f.rows.map(r => `<div><b>${esc(r.what)}</b><span>${r.app == null ? "Check there" : num(r.app)}</span><span>${num(r.ours)}</span><span>${r.ok ? tick() + "Match" : warn() + "Different"}</span></div>`).join("")}<div><b>Private details</b><span class="muted">${num(f.hidden)}</span><span>0</span><span>${tick()}Removed</span></div></div></div>
    <div class="col" style="width:384px"><h2 class="h2">Ready for everyone else</h2><p class="body muted" style="margin-top:12px">In the product, this waits a day. If the numbers don't match, it stays at 25 people and tells you both.</p>${btn(s.busy ? "Syncing" : "Add everyone now", "sync", { off: !!s.busy, wait: !!s.busy, style: "margin-top:24px;width:260px" })}</div></div>`) };
}

// 8 ---------------------------------------------------------------- live
const TABS = [["overview", "Overview"], ["people", "People"], ["history", `<span class="wide">Sync history</span><span class="thin">History</span>`], ["versions", "Versions"], ["settings", "Settings"]];
const tabs = on => `<div class="tabs" role="tablist">${TABS.map(([id, t]) => `<button role="tab" aria-selected="${on === id}" class="tab${on === id ? " on" : ""}" data-tab="${id}">${t}<i></i></button>`).join("")}</div>`;
const PEEK = { people: ["peek-search", 197], history: ["peek-log", 209], versions: ["peek-compare", 221], settings: ["peek-wrench", 206], rules: ["peek-shield", 203], activity: ["peek-scope", 224] };
const head = (ui, title, icon, w, h, o = {}) => `<div class="white-page"></div>${img("head-sky", 1440, 330, "", "", "hd")}${nav("dark", o.page || "flow", who(ui))}<div class="hd-t">${img(icon, w, h)}<h1 class="hero">${title}</h1>${o.state ? `<div class="band">${state(o.state)}</div>` : ""}</div>${PEEK[o.peek] ? at(PEEK[o.peek][0], 948, 66, PEEK[o.peek][1], 216, "", "rise") + cloud(4, 884, 220, 264, 112) + cloud(3, 1080, 232, 140, 97, "b") : ""}${o.sub ? `<div class="hd-s">${o.sub}</div>` : ""}${o.tabs ? tabs(o.tabs) : ""}`;

export function live(s, ui) {
  const L = s.live, w = s.words, t = ui.tab, syncing = s.busy === "sync" || s.stage === "syncing";
  if (t === "overview") {
    const top = Math.max(...L.buckets), names = ["Past 7 days", "8 to 30 days ago", "31 to 90 days ago", "Not in 90 days"];
    return { scene: "sc-live", html: sky("dark", ui) + `<div class="abs col white" style="left:64px;top:150px;width:640px"><h1 class="hero">${esc(s.plan.app)} <br>is live</h1><p class="lead" style="margin-top:20px;width:540px;font-size:22px"><b data-count="${L.idle}">${num(L.idle)}</b> of your ${num(L.people)} people haven't ${esc(verb(w.many))} in the last 30 days.</p></div><div class="abs" style="left:64px;top:428px">${tabs(t)}</div>`
    + leaf(64, 584, 1312, `<div class="row top" style="gap:56px"><div class="col" style="width:500px"><h3 class="h3">When people were last active</h3><div class="bars">${L.buckets.map((n, i) => `<div><span>${names[i]}</span><i style="--n:${(n / top).toFixed(4)};background:${i < 2 ? "#2145FF" : "#FF5A1F"};animation-delay:${.1 * i}s"></i><b>${num(n)}</b></div>`).join("")}</div><p class="small muted" style="margin-top:16px">Orange: ${num(L.idle)} people with nothing in the last 30 days</p></div>
      <div class="col" style="width:352px"><h3 class="h3">${num(L.idle)} seats to look at</h3><p class="body muted" style="margin-top:8px">At an example price of $${L.price} a seat each month, they cost $${num(L.idle * L.price * 12)} a year.</p><div class="col" style="margin-top:14px;gap:8px">${L.idle_people.slice(0, 3).map(p => `<div class="row between body"><span class="strong row" style="gap:10px">${face(p.name, 30)}${esc(p.name)}</span><span class="muted">${ago(p.ago)}</span></div>`).join("")}</div><button class="btn btn-go" data-tab="people" style="margin-top:20px;width:220px">Review ${num(L.idle)} seats</button></div>
      <div class="col" style="width:210px"><h3 class="h3">Sync</h3><p class="body muted" style="margin-top:8px">Version ${L.version} ran at ${clock(L.at)} with no errors.</p><div class="col" style="margin-top:18px;gap:14px;align-items:flex-start">${syncing ? `<span class="row strong" style="gap:10px">${spin()}Syncing</span>` : link("Sync now", "sync")}${link("Ask for a change", "ask")}</div></div></div>`, { pad: "32px 44px 30px" }) + (ui.open === "ask" ? ask(s, ui) : "") };
  }
  const h = head(ui, esc(s.plan.app), "bird-azure", 106, 88, { state: "live", tabs: t, peek: t });
  if (t === "people") {
    const idle = ui.filter !== "busy", q = (ui.search || "").toLowerCase(), rows = (idle ? L.idle_people : L.busy_people).filter(p => !q || (p.name + p.email).toLowerCase().includes(q)), sel = ui.sel;
    return { page: 1, html: h + `<div class="page"><div class="row between"><div class="row" style="gap:10px"><button class="chip${idle ? " on" : ""}" data-filter="idle">Not using it ${num(L.idle)}</button><button class="chip${idle ? "" : " on"}" data-filter="busy">Using it ${num(L.people - L.idle)}</button></div><input class="field" data-search style="height:46px;width:300px;border-color:#B9C6EE" placeholder="Search people" aria-label="Search people" value="${esc(ui.search || "")}"></div>
      <div class="t pp" style="margin-top:14px"><div class="h"><span>Person</span><span>Email</span><span>Role</span><span>${esc(cap(w.many))}, 30 days</span><span>${esc(w.last)}</span><span>Seat a year</span></div></div><div class="t pp scroll" style="height:${sel.size ? 380 : 470}px">${rows.map(p => `<div class="${sel.has(p.email) ? "pick" : ""}"><label class="row" style="gap:12px;cursor:pointer">${idle ? `<input type="checkbox" data-sel="${esc(p.email)}"${sel.has(p.email) ? " checked" : ""} style="width:20px;height:20px;accent-color:#2145FF">` : ""}${face(p.name, 32)}<b>${esc(p.name)}</b></label><span class="muted">${esc(p.email)}</span><span>${esc(cap(p.role))}</span><span>${num(p.usage)}</span><span>${ago(p.ago)}</span><span>$${L.price * 12}</span></div>`).join("") || `<p class="empty">Nobody matches that.</p>`}</div></div>
      ${sel.size ? `<div class="abs row between white in" style="left:64px;top:884px;width:1312px;height:88px;background:#0B1457;border-radius:8px;padding:0 28px"><div class="col"><h3 class="h3">${sel.size} ${sel.size === 1 ? "person" : "people"} selected, $${num(sel.size * L.price * 12)} a year</h3><span class="small" style="color:#C3CEFF">This integration can only read, so a person removes the seats</span></div>${btn("Copy the list for your admin", "copy")}</div>` : ""}` };
  }
  if (t === "history") {
    const r = s.history[ui.run || 0] || s.history[0];
    return { page: 1, html: h + `<div class="page"><div class="row top" style="gap:44px"><div class="col" style="width:640px"><div class="t hs"><div class="h"><span>When</span><span>Result</span><span>People</span><span>Uses</span><span></span></div></div><div class="t hs scroll" style="max-height:500px">${s.history.map((x, i) => `<div class="${r === x ? "pick" : ""}" data-run="${i}" style="cursor:pointer" tabindex="0" role="button"><b>Today, ${clock(x.at)}</b><span>${x.ok ? tick() : warn()}${esc(x.say)}</span><span>${x.people == null ? "–" : num(x.people)}</span><span>${x.uses == null ? "–" : num(x.uses)}</span><span>v${x.version}</span></div>`).join("")}</div></div>
      <div class="col white" style="width:628px;height:560px;background:#0B1457;border-radius:4px;padding:26px 30px"><div class="row between"><h3 class="h3">Today, ${clock(r.at)}</h3><span class="small" style="color:#C3CEFF">${num(r.requests)} requests, ${num(r.hidden)} private details removed</span></div><div class="col lg scroll" style="margin-top:14px">${r.log.map(l => `<div style="min-height:42px;height:auto;padding:8px 0"><span>${l.t.toFixed(1)} s</span><p${l.path === "note" ? ' style="color:#FFD98A"' : ""}>${esc(l.message)}</p>${l.path && l.path !== "note" ? `<pre>GET ${esc(l.path)}</pre>` : ""}</div>`).join("")}</div></div></div></div>` };
  }
  if (t === "versions") {
    const vs = [...s.versions].reverse(), v = vs.find(x => x.n === ui.ver) || vs[0], now = s.versions.find(x => x.live);
    return { page: 1, html: h + `<div class="page"><div class="row top" style="gap:52px"><div class="col ver" style="width:560px">${vs.map(x => `<div class="${x === v ? "on" : ""}" data-ver="${x.n}" style="cursor:pointer" tabindex="0" role="button">${x.live ? tick(32) : `<div class="vn">${x.n}</div>`}<div class="col"><h3 class="h3">Version ${x.n}${x.live ? ", live now" : ""}</h3><p class="body">${esc(x.why)}</p><div class="row small muted" style="margin-top:8px;gap:16px"><div class="stack">${face(x.asked, 32, 2)}${face("Daniel", 32, 2)}</div>${x.asked} asked, Daniel approved at ${clock(x.at)}</div></div></div>`).join("")}</div>
      <div class="col" style="width:700px"><h2 class="h2">Version ${v.n}</h2><p class="body" style="margin-top:10px">${esc(v.why)}</p><div class="row strong" style="margin-top:16px;gap:10px">${tick()}Tested in the sandbox before anyone approved it</div><div class="rule" style="margin-top:26px"></div><div class="row" style="margin-top:24px;gap:24px">${img("guard-cord", 96, 82)}<div class="col" style="flex:1"><h3 class="h3">Something not right?</h3><p class="body muted">Going back takes effect at once, and the numbers refresh straight away.</p></div></div><div class="row" style="margin-top:20px;gap:24px">${v.live ? `<span class="muted">${s.versions.length > 1 ? "Pick an older version to go back to it." : "This is the only version so far."}</span>` : btn(syncing ? "Going back" : `Go back to version ${v.n}`, "go-back", { arg: v.n, alt: 1, off: syncing })}</div></div></div></div>` };
  }
  return { page: 1, html: h + `<div class="page" style="width:760px"><div class="col set">
    <div><span class="si">${img("f-clock", 42, 44)}</span><div class="col" style="flex:1"><h3 class="h3">Runs</h3><p class="small muted">In the product, once a day. Here, when you press Sync now.</p></div>${syncing ? spin() : link("Sync now", "sync")}</div>
    <div><span class="si">${face("Maya", 44)}</span><div class="col" style="flex:1"><h3 class="h3">Owner</h3><p class="small muted">Maya Torres gets every alert</p></div></div>
    <div><span class="si">${img("guard-storm", 44, 43)}</span><div class="col" style="flex:1"><h3 class="h3">Pauses itself</h3><p class="small muted">If the answers change shape, everyone drops to zero, or people fall by more than 20 percent</p></div></div>
    <div><span class="si">${img("r-unplug", 56, 36)}</span><div class="col" style="flex:1"><h3 class="h3">Disconnect</h3><p class="small muted">Stops the sync and deletes the token. Nothing changes in ${esc(s.plan.app)}.</p></div>${link("Disconnect " + esc(s.plan.app), "disconnect")}</div></div></div>` };
}
const verb = many => { const m = many.match(/^(\w+?)(s?) (\w+)$/); return m ? `${m[3]} a ${m[1]}` : "used it"; };

// 9 ---------------------------------------------------------------- when the app changes
const rain = `<div class="abs rain" style="left:0;top:180px;width:600px;height:760px;overflow:hidden">${Array.from({ length: 16 }, (_, i) => `<i style="left:${(i * 41) % 600}px;top:${(i * 67) % 300}px;animation-delay:${(i * .13) % 1.1}s"></i>`).join("")}</div>`;
export function paused(s, ui) {
  const p = s.paused, busy = s.stage === "mending", x = p.fix, last = s.live;
  return { scene: "sc-paused", html: rain + sky("dark", ui) + leaf(616, 130, 760, `${state("paused")}
    <h1 class="h1" style="font-size:42px;margin-top:14px">${esc(s.plan.app)} changed, <br>so the sync paused itself</h1>
    <p class="lead muted" style="margin-top:12px">Your last good numbers are still here. Nothing was overwritten.</p>
    <div class="row body strong" style="margin-top:12px;gap:10px">${tick()}Last good sync at ${clock(last.at)}, ${num(last.people)} people</div><div class="rule" style="margin-top:22px"></div>
    <h3 class="h3" style="margin-top:20px">What happened</h3><p class="body" style="margin-top:6px">${esc(p.why)} The sync stopped before saving anything.</p>
    ${x ? `<h3 class="h3" style="margin-top:20px">What Pip found</h3><p class="body in" style="margin-top:6px">${esc(x.why)}</p>${diffs(x.diff)}<div class="row strong in" style="margin-top:18px;gap:10px">${tick()}${x.passed} of ${x.total} checks passed in the sandbox</div>
      <div class="row" style="margin-top:22px;gap:16px">${btn("Send the fix for approval", "send", { arg: "fix" })}</div><p class="small muted" style="margin-top:14px">A fix needs the same approval as a new integration. Pip can't turn the sync back on.</p>`
    : busy ? `<div class="row strong" style="margin-top:24px;gap:12px">${spin(24)}<span id="why">${esc(ui.why || "Pip is comparing the old and new answers")}</span></div><p class="small muted" style="margin-top:12px">Pip sees field names only, never your data.</p>`
      : `<div class="row" style="margin-top:24px;gap:24px">${btn("Let Pip find a fix", "mend")}${s.versions.length > 1 ? "" : ""}</div>`}${oops(s)}`) };
}

export function gone(s, ui) {
  return { scene: "sc-nest", html: sky("dark", ui) + `<div class="abs col white" style="left:64px;top:260px;width:680px"><h1 class="hero">${esc(s.plan.app)} is <br>disconnected</h1><p class="lead" style="margin-top:26px;width:560px">The sync has stopped and the token is deleted. Nothing changed in ${esc(s.plan.app)}.</p><div class="row" style="margin-top:32px">${btn("Connect another app", "again")}</div></div>` };
}

// other pages ------------------------------------------------------ rules and activity
export function rules(s, ui, info) {
  const wall = { seatbelt: "macOS seals the process: no network, no files, no other programs", bubblewrap: "Linux seals the process: no network, no files, no other programs", process: "This computer has no sandbox tool, so only the code inspector and the gateway protect it" }[info.seal];
  const row = (n, w, h, t, d) => `<div class="line rl"><span class="si">${img(n, w, h)}</span><div class="col" style="flex:1"><span class="strong">${t}</span><span class="small muted">${d}</span></div>${lock(20)}</div>`;
  return { page: 1, html: head(ui, "Safety rules", "tool-shield", 74, 86, { page: "rules", peek: "rules", sub: "These are switched on in this prototype. The generated code can't turn them off." }) + `<div class="page" style="top:330px"><div class="row top" style="gap:80px"><div class="col" style="width:616px">
    ${row("guard-dome", 38, 51, "Sandbox first", wall)}${row("guard-lock", 38, 50, "Read-only", "The gateway refuses anything that could create, change or delete")}${row("r-sign", 43, 50, "One address", `It can only contact ${esc(s.plan?.api_host || "the app it was built for")}`)}${row("r-safe", 44, 49, "Tokens stay in the vault", "The code gets a stand-in. The real token is swapped in on the way out")}${row("f-door-shut", 33, 46, "Private details are removed", "Guests, notes and meeting links never reach the code")}</div>
    <div class="col" style="width:616px">${row("tool-search", 45, 48, "No claim without proof", "Every quote in the plan is checked word for word against the docs")}${row("part-log", 50, 37, "Code is read before it runs", "Only simple building blocks are allowed. Anything else is refused")}${row("tool-history", 42, 45, "Three tries, then a person", "Pip can't keep guessing. After three repairs, someone decides")}${row("r-stamp", 44, 49, "A second person approves", "New integrations, changes and fixes all need it")}${row("r-hand", 36, 50, "Stops when numbers look wrong", "The last good numbers stay in place")}</div></div></div>` };
}
export function activity(s, ui) {
  return { page: 1, html: head(ui, "Activity", "tool-history", 80, 86, { page: "activity", peek: "activity", sub: "Everything that happened in this session, Pip's own steps included." }) + `<div class="page" style="top:336px"><div class="t ac"><div class="h"><span>When</span><span>Who</span><span>What happened</span></div></div><div class="t ac scroll" style="max-height:590px">${s.activity.map(a => `<div class="${a.tone === "stop" ? "pick" : ""}"><span>Today, ${clock(a.at)}</span><span>${face(a.who, 34)}${a.who === "Maya" ? "Maya Torres" : a.who === "Daniel" ? "Daniel Okafor" : a.who}</span><span style="width:760px;white-space:normal">${a.tone === "stop" ? `<b>${esc(a.what)}</b>` : esc(a.what)}</span></div>`).join("") || `<p class="empty">Nothing yet. Paste a link to get started.</p>`}</div></div>` };
}
