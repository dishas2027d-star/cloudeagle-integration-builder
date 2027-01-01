// Small building blocks, the same ones as in the Figma file.
export const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const num = n => Number(n ?? 0).toLocaleString("en-US");
const JPG = /^(sc-|paper-|head-)/;
export const src = n => `/assets/${n}.${JPG.test(n) ? "jpg" : "png"}`;
export const img = (n, w, h, alt = "", style = "", cls = "") => `<img src="${src(n)}" alt="${esc(alt)}" width="${w}" height="${h}"${cls ? ` class="${cls}"` : ""}${style ? ` style="${style}"` : ""}>`;
export const at = (n, x, y, w, h, alt = "", cls = "") => img(n, w, h, alt, `left:${x}px;top:${y}px`, "abs deco " + cls);

const svg = (w, h, body, cls = "ico") => `<svg class="${cls}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" fill="none" aria-hidden="true">${body}</svg>`;
const mark = (s, body, extra = "") => `<svg class="ico ${extra}" width="${s}" height="${s}" viewBox="0 0 22 22" fill="none" aria-hidden="true">${body}</svg>`;
export const tick = (s = 22, bg = "#2145FF", fg = "#FFFFFF", c = "") => mark(s, `<circle cx="11" cy="11" r="11" fill="${bg}"/><path d="M6.4 11.4L9.7 14.6L15.8 8" stroke="${fg}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>`, c);
export const cross = (s = 22) => mark(s, `<circle cx="11" cy="11" r="11" fill="#0B1457"/><path d="M7.4 7.4L14.6 14.6M14.6 7.4L7.4 14.6" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>`);
export const spin = (s = 22) => mark(s, `<circle cx="11" cy="11" r="9" stroke="#D3DEFB" stroke-width="3.5"/><path d="M11 2A9 9 0 0 1 20 11" stroke="#FF5A1F" stroke-width="3.5" stroke-linecap="round"/>`, "spin");
export const todo = (s = 22) => mark(s, `<circle cx="11" cy="11" r="9.5" stroke="#A9B5DF" stroke-width="2.5"/>`);
export const warn = (s = 22) => mark(s, `<path d="M11 0L22 11L11 22L0 11Z" fill="#FF5A1F"/><path d="M11 6.2V12M11 15.4V15.6" stroke="#0B1457" stroke-width="2.6" stroke-linecap="round"/>`);
export const lock = (s = 20) => mark(s, `<path d="M6.5 10V7C6.5 4.5 8.5 2.5 11 2.5C13.5 2.5 15.5 4.5 15.5 7V10" stroke="#0B1457" stroke-width="2.6"/><rect x="3" y="9.5" width="16" height="11" rx="2" fill="#0B1457"/><circle cx="11" cy="15" r="1.9" fill="#FFB81C"/>`);
const STATE = {
  live: ["Live", `<circle cx="9" cy="9" r="9" fill="#2145FF"/><path d="M5.2 9.3L7.9 11.9L12.9 6.5" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`],
  approval: ["Waiting for approval", `<path d="M9 0L18 9L9 18L0 9Z" fill="#FF5A1F"/><path d="M9 5V10M9 12.6V12.8" stroke="#0B1457" stroke-width="2.2" stroke-linecap="round"/>`],
  testing: ["In progress", `<path d="M2 18V9C2 5.13 5.13 2 9 2C12.87 2 16 5.13 16 9V18H2Z" fill="#FFB81C"/><path d="M5.5 14V9.5" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>`],
  paused: ["Paused", `<rect width="18" height="18" rx="4" fill="#0B1457"/><path d="M6.5 5.5V12.5M11.5 5.5V12.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>`],
};
export const state = k => `<span class="state">${svg(18, 18, STATE[k][1])}${STATE[k][0]}</span>`;

const FACES = { maya: "#FFD66B", daniel: "#A9DAFF", carla: "#FFC3A8", sam: "#C9D6FF", priya: "#A9DAFF", ben: "#C9D6FF", nadia: "#FFD66B", ravi: "#FFC3A8", elin: "#A9DAFF", tom: "#C9D6FF", amara: "#FFC3A8", yuki: "#FFD66B" };
const CAST = { "Maya Torres": "maya", "Daniel Okafor": "daniel", "Carla Mendes": "carla", "Sam Okoro": "sam", "Priya Nair": "priya", "Ben Whitaker": "ben", "Nadia Rahman": "nadia", "Ravi Menon": "ravi", "Elin Berg": "elin", "Tom Reyes": "tom", "Amara Osei": "amara", "Yuki Tanaka": "yuki", Maya: "maya", Daniel: "daniel" };
export const face = (name, s = 32, ring = 0) => {
  if (name === "Pip") return `<div class="face" style="width:${s}px;height:${s}px;border-radius:50%;background:#A9DAFF">${img("pip-head", s - 2, s)}</div>`;
  if (name === "CloudEagle") return img("bit-seal", s, s, "CloudEagle");
  const who = CAST[name], b = ring ? `border:${ring}px solid #FFFFFF;` : "";
  if (!who) return `<div class="face" style="width:${s}px;height:${s}px;border-radius:50%;background:#2145FF;color:#FFFFFF;font-size:${Math.round(s * .36)}px;align-items:center;${b}">${esc(name.split(/[ .]+/).filter(Boolean).slice(0, 2).map(x => x[0]).join(""))}</div>`;
  const i = s - 2 * ring;
  return `<div class="face" style="width:${s}px;height:${s}px;border-radius:50%;background:${FACES[who]};${b}"><img src="${src("p-" + who)}" alt="" style="width:${i}px;height:${i}px;object-fit:cover;object-position:50% 100%"></div>`;
};

export const rope = (d, w = 5) => `<path d="${d}" stroke="#D8420B" stroke-width="${w + 1.5}" stroke-linecap="round"/><path d="${d}" stroke="#FF5A1F" stroke-width="${w}" stroke-linecap="round"/><path class="twist" d="${d}" stroke="#FFB394" stroke-width="${w - 1}" stroke-dasharray="1.6 5.4" stroke-opacity=".75"/>`;

const STEPS = ["Read docs", "Give access", "Build", "Test", "Approve", "Live"], XS = STEPS.map((_, i) => 120 + 240 * i), Y = 28;
const seg = (a, b) => `Q${(a + b) / 2} ${Y + 24} ${b} ${Y}`;
export function cord(cur, theme = "light", from = cur) {
  const ink = theme === "dark" ? "#FFFFFF" : "#0B1457";
  const done = `M-1460 ${Y + 8}Q-1100 ${Y + 30} -740 ${Y + 8}T-20 ${Y + 6}Q50 ${Y + 18} ${XS[0]} ${Y}` + XS.slice(0, cur).map((x, i) => seg(x, XS[i + 1])).join("");
  const rest = `M${XS[cur]} ${Y}` + XS.slice(cur, 5).map((x, i) => seg(x, XS[cur + i + 1])).join("") + `Q1390 ${Y + 18} 1460 ${Y + 6}T2180 ${Y + 6}T2900 ${Y + 6}`;
  const dots = XS.map((x, i) => i < cur ? `<circle cx="${x}" cy="${Y}" r="12" fill="#FF5A1F"/><path d="M${x - 5} ${Y}L${x - 1.5} ${Y + 4}L${x + 5} ${Y - 4}" stroke="#0B1457" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>` : i > cur ? `<circle cx="${x}" cy="${Y}" r="7" fill="${theme === "dark" ? "#2145FF" : "#DCE9FE"}" stroke="${ink}" stroke-opacity=".7" stroke-width="2"/>` : "").join("");
  return `<nav class="cord" aria-label="Progress" data-from="${from}" data-to="${cur}"><svg class="cord-line" width="1440" height="64" viewBox="0 0 1440 64" fill="none" aria-hidden="true"><path d="${rest}" stroke="${ink}" stroke-opacity=".45" stroke-width="2" stroke-dasharray="2 7" stroke-linecap="round"/><g class="run">${rope(done)}</g>${dots}</svg><div class="cord-you" style="left:${XS[from] - 28}px">${img("pip-head", 46, 48)}</div>${XS.map((x, i) => `<div class="cord-label${i === cur ? " on" : ""}" style="left:${x - 80}px;color:${ink}"${i === cur ? ' aria-current="step"' : ""}>${STEPS[i]}</div>`).join("")}<div class="cord-mini" style="color:${ink}"><div>${STEPS.map((_, i) => `<i class="${i < cur ? "done" : i === cur ? "now" : ""}"></i>`).join("")}</div><span>Step ${cur + 1} of 6: <b>${STEPS[cur]}</b></span></div></nav>`;
}
export const cordX = i => XS[i] - 28;

const LOGO = fetch("/design/logo.svg").then(r => r.text());
let logoText = "";
export const logoReady = LOGO.then(t => { logoText = t; });
const logo = c => logoText.replace(/fill="#[0-9A-Fa-f]{3,6}"/g, `fill="${c}"`).replace('width="174" height="32"', 'width="157" height="29"');
export function nav(theme, here, who) {
  const ink = theme === "dark" ? "#FFFFFF" : "#0B1457";
  const link = (id, label) => `<button data-page="${id}" class="nav-a${here === id ? " on" : ""}"${here === id ? ' aria-current="page"' : ""}>${label}</button>`;
  return `<header class="nav" style="color:${ink}" data-here="${here}"><div class="nav-l">${logo(theme === "dark" ? "#FFFFFF" : "#2145FF")}${link("flow", "Integrations")}${link("rules", "Safety rules")}${link("activity", "Activity")}</div><div class="nav-r"><button class="menu" data-do="menu" aria-label="Menu"><i></i><i></i><i></i></button>${face(who, 40, 2)}</div></header>`;
}

// a sheet of paper that grows with what's on it
export const leaf = (x, y, w, body, o = {}) => `<section class="leaf ${o.cls || ""}" style="left:${x}px;top:${y}px;width:${w}px"><div class="paper" style="padding:${o.pad || "40px 48px"};${o.style || ""}">${body}</div><i class="flap"></i></section>`;
export const cloud = (n, x, y, w, h, b = "") => at("cloud-" + n, x, y, w, h, "", "float " + b);
export const btn = (label, act, o = {}) => `<button class="btn ${o.alt ? "btn-alt" : "btn-go"}" data-do="${act}"${o.arg != null ? ` data-arg="${esc(o.arg)}"` : ""}${o.off ? " disabled" : ""}${o.style ? ` style="${o.style}"` : ""}>${o.wait ? spin(20) + "&nbsp;&nbsp;" : ""}${label}</button>`;
export const link = (label, act, o = {}) => `<button class="btn-link ${o.cls || ""}" data-do="${act}"${o.arg != null ? ` data-arg="${esc(o.arg)}"` : ""}${o.style ? ` style="${o.style}"` : ""}>${label}</button>`;
export const spark = (v, w = 190, h = 44, c = "#2145FF") => { const lo = Math.min(...v), r = Math.max(...v) - lo || 1, p = v.map((x, i) => [3 + i * (w - 8) / (v.length - 1), h - 4 - (x - lo) / r * (h - 9)]); return svg(w, h, `<path d="M${p.map(q => q.map(n => n.toFixed(1)).join(" ")).join("L")}" stroke="${c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="${p.at(-1)[0]}" cy="${p.at(-1)[1]}" r="3.5" fill="${c}"/>`); };

// very small colouring for Python
export function paint(code) {
  const out = [], re = /("""[\s\S]*?"""|f?"(?:[^"\\\n]|\\.)*"|f?'(?:[^'\\\n]|\\.)*')|(#.*$)|\b(def|class|return|for|in|if|else|elif|not|while|yield|from|import|raise|try|except|continue|and|or|with|as|pass|break|is)\b|\b(True|False|None|\d+)\b/gm;
  let last = 0, m;
  while ((m = re.exec(code))) {
    out.push(esc(code.slice(last, m.index)), m[1] ? `<s>${esc(m[1])}</s>` : m[2] ? `<span style="color:#A9B9FF">${esc(m[2])}</span>` : m[3] ? `<i>${m[3]}</i>` : `<u>${m[4]}</u>`);
    last = m.index + m[0].length;
  }
  return out.join("") + esc(code.slice(last));
}
export function ago(days) {
  if (days == null) return "Not in 90 days";
  if (days < 1) return "Today";
  if (days < 2) return "Yesterday";
  return days < 60 ? `${Math.floor(days)} days ago` : `${Math.round(days / 30.4)} months ago`;
}
export const clock = iso => new Date(iso).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }).toLowerCase();
