// CloudEagle flow links
// Run once after the design is imported. It finds every screen by the words on it, names it, lays the
// screens out by chapter and makes the buttons, tabs, menu and flow map clickable in the prototype.
// Large screens (1440 wide) and phone screens (390 wide) are kept apart, each with its own set of links.
// It only touches the current page and never uses the network.
const DATA = __DATA__;

const tidy = s => s.replace(/\s+/g, ' ').trim();
const words = s => new Set((tidy(s).toLowerCase().match(/[a-z0-9$@]+/g) || []).filter(w => w.length > 2));
const texts = n => n.type === 'TEXT' ? [n] : n.findAllWithCriteria ? n.findAllWithCriteria({ types: ['TEXT'] }) : [];
const said = n => tidy(texts(n).map(t => t.characters).join(' '));
const box = n => n.absoluteBoundingBox || { x: 0, y: 0, width: 0, height: 0 };
const size = t => typeof t.fontSize === 'number' ? t.fontSize : 0;

async function connect() {
  const page = figma.currentPage;
  if (page.loadAsync) await page.loadAsync();
  const total = { screens: 0, links: 0, missing: [] }, start = [], show = [];
  let y = 0;
  for (const [width, tail] of [[1440, ''], [390, ', on a phone']]) {
    const r = await one(page, width, tail, y);
    if (!r.screens) continue;
    y = r.y; start.push(...r.start); show.push(...r.show);
    total.screens += r.screens; total.links += r.links; total.missing.push(...r.missing.map(m => m + tail));
  }
  if (!total.screens) return total;
  page.flowStartingPoints = start;                                       // where Play starts
  if (figma.viewport) figma.viewport.scrollAndZoomIntoView(show);
  return total;
}

async function one(page, width, tail, y) {
  const missing = [], big = width === 1440;

  // 1. Which imported frame is which screen? Compare the words on each frame with the words on each screen.
  const frames = page.findAllWithCriteria({ types: ['FRAME', 'GROUP', 'COMPONENT'] }).filter(f => Math.abs(f.width - width) < 4 && f.height > (big ? 1000 : 480) && f.height < (big ? 6000 : 16000));
  const seen = frames.map(f => ({ f, w: words(said(f)) }));
  const pairs = [];
  for (const s of DATA.screens) {
    const want = new Set(s.w.split(' '));
    for (const { f, w } of seen) {
      if (big && s.h && Math.abs(f.height - s.h) > 6) continue;
      let both = 0; for (const x of want) if (w.has(x)) both++;
      const score = both / (want.size + w.size - both || 1);
      if (score > 0.4) pairs.push({ s, f, score, deep: depth(f) });
    }
  }
  pairs.sort((a, b) => b.score - a.score || a.deep - b.deep);          // best match first, outermost frame first
  const at = {}, used = new Set();
  for (const { s, f } of pairs) {
    if (at[s.n] || used.has(f.id) || [...used].some(id => inside(f, id))) continue;
    at[s.n] = f; used.add(f.id);
  }
  if (!Object.keys(at).length) return { screens: 0 };
  for (const s of DATA.screens) if (!at[s.n]) missing.push('screen ' + s.n);

  // 2. Take the screens, their notes and the chapter titles out of the imported page, and lay them out in rows.
  const home = {}; for (const n in at) home[n] = at[n].parent;
  const loose = texts(page).filter(t => size(t) > 22 && !Object.values(at).some(f => inside(t, f.id)));
  const block = (label, parent) => {                                      // the title and everything that came with it
    let t = parent && parent.type !== 'PAGE' ? loose.find(x => tidy(x.characters) === label && inside(x, parent.id)) : null; if (!t) return null;
    while (t.parent && t.parent.id !== (parent && parent.id) && t.parent.type !== 'PAGE' && t.parent.width < 1500 && t.parent.height < 400) t = t.parent;
    return t;
  };
  const place = (n, x, y, name) => { page.appendChild(n); n.x = x; n.y = y; n.name = name + tail; };
  const gap = big ? 160 : 80, step = width + gap, wrappers = new Set(Object.values(home).filter(p => p && p.type !== 'PAGE'));
  // On a phone the map is a long column, so it goes to the left of the rows instead of above them.
  const left = big || !at.flow ? 0 : step, top = y, rest = !big && at.flow ? at.flow.height : 0;
  if (at.cover) place(at.cover, left, y, 'Cover');
  if (at.flow) place(at.flow, big ? step : 0, y, 'The whole flow');
  y += Math.max(at.cover ? at.cover.height : 0, big && at.flow ? at.flow.height : 0) + (big ? 400 : 160);
  for (const [key, title] of DATA.chapters) {
    const row = DATA.screens.filter(s => s.n.split('.')[0] === key && at[s.n]); if (!row.length) continue;
    const parent = home[row[0].n], head = block(title, parent), notes = row.map(s => block(s.n + ' ' + s.t, home[s.n]));
    if (head) { place(head, left, y, title); y += head.height + (big ? 80 : 40); }
    const noteH = Math.max(0, ...notes.map(n => n ? n.height : 0));
    row.forEach((s, i) => {
      const x = left + i * step;
      if (notes[i]) place(notes[i], x, y + noteH - notes[i].height, 'Note ' + s.n);
      place(at[s.n], x, y + (noteH ? noteH + 28 : 0), s.n + ' ' + s.t);
    });
    y += (noteH ? noteH + 28 : 0) + Math.max(...row.map(s => at[s.n].height)) + (big ? 320 : 200);
  }
  y = Math.max(y, top + rest) + 400;
  for (const w of wrappers) { let p = w; while (p && p.type !== 'PAGE' && 'children' in p && !p.children.length) { const up = p.parent; p.remove(); p = up; } }

  // 3. Links.
  let links = 0;
  const link = async (node, to) => {
    if (!at[to]) return;
    await node.setReactionsAsync([{ trigger: { type: 'ON_CLICK' }, actions: [{ type: 'NODE', destinationId: at[to].id, navigation: 'NAVIGATE', preserveScrollPosition: false, transition: { type: 'DISSOLVE', easing: { type: 'EASE_OUT' }, duration: 0.2 } }] }]);
    links++;
  };
  const whole = (t, stop) => {                                            // the button around the words, when there is one
    let n = t; const label = tidy(t.characters);
    while (n.parent && n.parent.id !== stop.id && n.parent.width < 700 && n.parent.height < 120 && said(n.parent) === label) n = n.parent;
    return n;
  };
  for (const s of DATA.screens) {
    const f = at[s.n]; if (!f) continue;
    const top = box(f).y, all = texts(f).map(t => ({ t, label: tidy(t.characters), y: box(t).y - top, small: size(t) <= 21 }));
    if (s.auto) await link(f, s.auto);                                    // steps that move on by themselves: click anywhere
    for (const [label, to] of s.go) {
      const hit = all.filter(a => a.small && a.label === label);
      if (!hit.length) missing.push(s.n + ' "' + label + '"');
      for (const a of hit) await link(whole(a.t, f), to);
    }
    for (const a of all) if (a.small && a.y < 70 && DATA.menu[a.label] && DATA.menu[a.label] !== s.n) await link(whole(a.t, f), DATA.menu[a.label]);
    const row = all.find(a => a.small && a.label === 'Versions');
    if (row) for (const a of all) if (a.small && Math.abs(a.y - row.y) < 4 && DATA.tabs[a.label] && DATA.tabs[a.label] !== s.n) await link(whole(a.t, f), DATA.tabs[a.label]);
  }
  if (at.flow) for (const s of DATA.screens) {
    if (!s.t || !at[s.n] || s.n === 'flow' || s.n === 'cover') continue;
    const t = texts(at.flow).find(x => tidy(x.characters) === s.n + ' ' + s.t); if (!t) { if (s.map) missing.push('map ' + s.n); continue; }
    let n = t; while (n.parent && n.parent.id !== at.flow.id && n.parent.width < (big ? 300 : 330) && n.parent.height < 330) n = n.parent;
    await link(n, s.n);
  }

  const start = [];
  if (at['1.1']) start.push({ nodeId: at['1.1'].id, name: 'Connect Calendly' + tail });
  if (at.flow) start.push({ nodeId: at.flow.id, name: 'The whole flow' + tail });
  return { screens: Object.keys(at).length, links, missing, start, show: [at.cover, at.flow].filter(Boolean), y };
}
function depth(n) { let d = 0; while (n.parent) { n = n.parent; d++; } return d; }
function inside(n, id) { while (n) { if (n.id === id) return true; n = n.parent; } return false; }
