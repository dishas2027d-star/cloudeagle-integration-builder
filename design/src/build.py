"""Builds one self-contained HTML file for Figma import. No scripts, no external files, no filters or blend modes."""
import base64, html as web, json, re, shlex, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
import flow
D = Path(__file__).resolve().parent.parent; A, S = D/'assets', D/'src'
OUT = D/'integration-builder.html'
NIGHT, BLUE, CORD, SUN = '#0B1457', '#2145FF', '#FF5A1F', '#FFB81C'

def path(name):
    for f in (A/f'{name}.png', A/f'{name}.jpg'):
        if f.exists(): return f
    print('MISSING IMAGE', name); return A/'paper-white.jpg'
def dim(name): return struct.unpack('>II', path(name).read_bytes()[16:24])      # width and height from the PNG header
def data(name):
    f = path(name)
    return f"data:image/{'png' if f.suffix=='.png' else 'jpeg'};base64,"+base64.b64encode(f.read_bytes()).decode()
IMG = re.compile(r'<img([^>]*?)src="\{\{img ([\w-]+)\}\}"([^>]*)>')
def count(html):
    n = {}
    for m in IMG.finditer(html): n[m[2]] = n.get(m[2], 0)+1
    return n
def place_images(html, n):
    """An image used once in the whole design stays an <img>. One used often becomes a shared background class, so it is embedded only once."""
    here = count(html)
    def go(m):
        if n[m[2]] == 1: return f'<img{m[1]}src="{data(m[2])}"{m[3]}>'
        at = dict(re.findall(r'(\w+)="([^"]*)"', m[1]+m[3]))
        size = ''.join(f'{k}:{at[k]}px;' for k in ('width', 'height') if k in at)
        return f'<div class="{(at.get("class", "")+" pic i-"+m[2]).strip()}" role="img" aria-label="{at.get("alt", "")}" style="{size}{at.get("style", "")}"></div>'
    css = ''.join(f'.i-{k}{{background-image:url({data(k)})}}\n' for k in here if n[k] > 1)
    return IMG.sub(go, html), css, here

def sheet(w, h, f=44, fill='#FFFFFF', flap1='#5C7BFF', flap2='#1C39E0'):
    """A sheet of paper: white side up, ultramarine on the back, top right corner folded over."""
    w, h, f = int(w), int(h), int(f); gid = f's{w}x{h}'
    cut = (f'<div class="m-strip" style="background:{fill}"></div><svg class="m-flap" width="30" height="30" viewBox="0 0 30 30" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="{gid}m" x1="0" y1="30" x2="30" y2="0" gradientUnits="userSpaceOnUse">'
           f'<stop stop-color="#A9BBFF"/><stop offset="1" stop-color="#4C69F2"/></linearGradient></defs><path d="M0 0L30 30H0Z" fill="url(#{gid}m)"/></svg>')
    return (f'<div class="sheet-shadow" style="top:{f+6}px"></div><div class="m-fill" style="background:{fill}"></div>{cut}'
            +(f'<svg class="sheet-bg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M0 0H{w-f}L{w} {f}V{h}H0Z" fill="{fill}"/></svg>'
              f'<img class="grain" src="{{{{img paper-white}}}}" alt="Paper grain" style="top:{f}px;width:{w}px;height:{h-f}px"><img class="grain" src="{{{{img paper-white}}}}" alt="Paper grain" style="top:0;width:{w-f}px;height:{f}px">' if fill == '#FFFFFF' else '')+
            f'<svg class="sheet-bg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><linearGradient id="{gid}" x1="{w-f}" y1="{f}" x2="{w}" y2="0" gradientUnits="userSpaceOnUse"><stop stop-color="{flap1}"/><stop offset="1" stop-color="{flap2}"/></linearGradient></defs>'
            +(f'<path d="M0 0H{w-f}L{w} {f}V{h}H0Z" fill="{fill}"/>' if fill != '#FFFFFF' else '')+f'<path d="M{w-f} {f}H{w}L{w-f} {f+7}Z" fill="#0B1457" fill-opacity="0.14"/>'
            f'<path d="M{w-f} 0L{w} {f}H{w-f}Z" fill="url(#{gid})"/></svg>')

def rope(d, w=5):
    """The orange cord: three strokes that read as twisted rope at small sizes."""
    w = float(w)
    return (f'<path d="{d}" stroke="#D8420B" stroke-width="{w+1.5}" stroke-linecap="round"/><path d="{d}" stroke="{CORD}" stroke-width="{w}" stroke-linecap="round"/>'
            f'<path d="{d}" stroke="#FFB394" stroke-width="{w-1}" stroke-dasharray="1.6 5.4" stroke-opacity="0.75"/>')

STEPS = ['Read docs', 'Give access', 'Build', 'Test', 'Approve', 'Live']
def cord(cur, theme='light'):
    cur = int(cur); xs = [120+240*i for i in range(6)]; y = 28
    seg = lambda a, b: f'Q{(a+b)/2:g} {y+24} {b} {y}'
    done = f'M-20 {y+6}Q50 {y+18} {xs[0]} {y}'+''.join(seg(xs[i], xs[i+1]) for i in range(cur))
    rest = f'M{xs[cur]} {y}'+''.join(seg(xs[i], xs[i+1]) for i in range(cur, 5))+f'Q1390 {y+18} 1460 {y+6}'
    ink = '#FFFFFF' if theme == 'dark' else NIGHT
    s = f'<svg class="cord-line" width="1440" height="64" viewBox="0 0 1440 64" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="{rest}" stroke="{ink}" stroke-opacity="0.45" stroke-width="2" stroke-dasharray="2 7" stroke-linecap="round"/>{rope(done)}'
    for i, x in enumerate(xs):
        if i < cur: s += f'<circle cx="{x}" cy="{y}" r="12" fill="{CORD}"/><path d="M{x-5} {y}L{x-1.5} {y+4}L{x+5} {y-4}" stroke="{NIGHT}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        elif i > cur: s += f'<circle cx="{x}" cy="{y}" r="7" fill="{"#2145FF" if theme=="dark" else "#DCE9FE"}" stroke="{ink}" stroke-opacity="0.7" stroke-width="2"/>'
    s += '</svg>'
    s += f'<div class="cord-you" style="left:{xs[cur]-28}px"><img src="{{{{img pip-head}}}}" alt="Pip marks the current step" width="46" height="48"></div>'
    for i, x in enumerate(xs): s += f'<div class="cord-label{" on" if i==cur else ""}" style="left:{x-80}px;color:{ink}">{STEPS[i]}</div>'
    s += f'<div class="cord-mini" style="color:{ink}"><span>Step {cur+1} of 6: <b>{STEPS[cur]}</b></span><div>'+''.join(f'<i class="{"done" if i <= cur else ""}"></i>' for i in range(6))+'</div></div>'
    return f'<div class="cord">{s}</div>'

LOGO = (S/'logo.svg').read_text()
def logo(color): return re.sub(r'fill="#[0-9A-Fa-f]{3,6}"', f'fill="{color}"', LOGO).replace('width="174" height="32"', 'width="157" height="29"', 1)
def nav(theme, page='', who='Maya Torres', ini='MT'):
    ink = '#FFFFFF' if theme == 'dark' else NIGHT
    here = {'rules': 'Safety rules', 'activity': 'Activity'}.get(page, 'Integrations')
    links = ''.join(f'<div class="nav-a{" on" if n==here else ""}">{n}</div>' for n in ('Integrations', 'Safety rules', 'Activity'))
    return (f'<div class="nav" style="color:{ink}"><div class="nav-l">{logo("#FFFFFF" if theme=="dark" else BLUE)}{links}</div>'
            f'<div class="nav-r"><div class="burger"><i></i><i></i><i></i></div>{bell(ink)}{face(dict(MT="maya", DO="daniel")[ini], 40, 2)}</div></div>')

TABS = ('Overview', 'People', 'Sync history', 'Versions', 'Settings')
def tabs(active): return '<div class="tabs">'+''.join(f'<div class="tab{" on" if n==active else ""}">{n}<i></i></div>' for n in TABS)+'</div>'
PEEK = {'People': 'peek-search', 'Sync history': 'peek-log', 'Versions': 'peek-compare', 'Settings': 'peek-wrench', 'rules': 'peek-shield', 'activity': 'peek-scope'}
def head(title, icon, w, h, st='', tab='', page='', sub='', cta=''):
    """Blue paper header with a cloud edge, used by every working page behind an integration."""
    return (f'<img class="hd" src="{{{{img head-sky}}}}" alt="Blue paper sky with a cloud edge">{nav("dark", page)}'
            f'<div class="hd-t"><img src="{{{{img {icon}}}}}" alt="" width="{w}" height="{h}"><h1 class="hero">{title}</h1>{"<div class=\'band\'>"+state(st)+"</div>" if st else ""}</div>'
            +(f'<img class="abs" src="{{{{img {PEEK[tab or page]}}}}}" alt="Pip helping on this page" style="left:948px;top:66px;width:{round(216*dim(PEEK[tab or page])[0]/dim(PEEK[tab or page])[1])}px;height:216px"><img class="abs peek-c" src="{{{{img cloud-4}}}}" alt="Loose paper cloud"><img class="abs peek-d" src="{{{{img cloud-3}}}}" alt="Loose paper cloud">' if (tab or page) in PEEK else '')
            +(f'<div class="hd-s">{sub}</div>' if sub else '')+(tabs(tab) if tab else '')+(f'<button class="btn btn-go hd-c">{cta}</button>' if cta else ''))

def toggle(on='1'):
    c = {'1': ('#2145FF', 33, '#FFFFFF'), '0': ('#A9B5DF', 15, '#FFFFFF')}[on]
    return f'<svg class="ico" width="48" height="28" viewBox="0 0 48 28" fill="none" xmlns="http://www.w3.org/2000/svg"><rect width="48" height="28" rx="14" fill="{c[0]}"/><circle cx="{c[1]}" cy="14" r="10" fill="{c[2]}"/></svg>'
def box(on='1'):
    return ('<svg class="ico" width="22" height="22" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg">'+(f'<rect width="22" height="22" rx="5" fill="{BLUE}"/><path d="M6 11.4L9.5 14.8L16 7.8" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>' if on == '1' else '<rect x="1" y="1" width="20" height="20" rx="4" fill="#FFFFFF" stroke="#8C9AD0" stroke-width="2"/>')+'</svg>')
def spin(size=22): return f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="11" cy="11" r="9" stroke="#D3DEFB" stroke-width="3.5"/><path d="M11 2A9 9 0 0 1 20 11" stroke="{CORD}" stroke-width="3.5" stroke-linecap="round"/></svg>'
def todo(size=22): return f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="11" cy="11" r="9.5" stroke="#A9B5DF" stroke-width="2.5"/></svg>'
def warn(size=22): return f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M11 0L22 11L11 22L0 11Z" fill="{CORD}"/><path d="M11 6.2V12M11 15.4V15.6" stroke="{NIGHT}" stroke-width="2.6" stroke-linecap="round"/></svg>'
def lock(size=22): return f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M6.5 10V7C6.5 4.5 8.5 2.5 11 2.5C13.5 2.5 15.5 4.5 15.5 7V10" stroke="{NIGHT}" stroke-width="2.6"/><rect x="3" y="9.5" width="16" height="11" rx="2" fill="{NIGHT}"/><circle cx="11" cy="15" r="1.9" fill="{SUN}"/></svg>'
def select(text, w='260'): return f'<div class="sel" style="width:{w}px"><span>{text}</span><svg class="ico" width="14" height="9" viewBox="0 0 14 9" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M1.5 1.5L7 7L12.5 1.5" stroke="{NIGHT}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
def chip(text, on='0'): return f'<div class="chip{" on" if on=="1" else ""}">{text}</div>'
def down(): return f'<svg class="ico" width="12" height="8" viewBox="0 0 12 8" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M1.5 1.5L6 6L10.5 1.5" stroke="#47528F" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
def include(name): return render((S/'parts'/f'{name}.html').read_text())

FACE = dict(maya='#FFD66B', daniel='#A9DAFF', carla='#FFC3A8', sam='#C9D6FF', priya='#A9DAFF', ben='#C9D6FF', nadia='#FFD66B', ravi='#FFC3A8', elin='#A9DAFF', tom='#C9D6FF', amara='#FFC3A8', yuki='#FFD66B')
def face(who, size='36', ring=''):
    s = int(size); b = f'border:{ring}px solid #FFFFFF;' if ring else ''
    if who not in FACE:                                            # no portrait: initials
        return f'<div class="face" style="width:{s}px;height:{s}px;border-radius:{s/2:g}px;background:#2145FF;color:#FFFFFF;font-size:{round(s*.36)}px;align-items:center;{b}">{who}</div>'
    i = s-2*int(ring or 0)
    return f'<div class="face" style="width:{s}px;height:{s}px;border-radius:{s/2:g}px;background:{FACE[who]};{b}"><img src="{{{{img p-{who}}}}}" alt="{who.title()}" width="{i}" height="{i}"></div>'
def spark(points, w='84', h='26', color='#2145FF'):
    v = [float(x) for x in points.split()]; w, h = int(w), int(h); lo, hi = min(v), max(v); r = (hi-lo) or 1
    xy = [(3+i*(w-8)/(len(v)-1), h-4-(x-lo)/r*(h-9)) for i, x in enumerate(v)]
    return f'<svg class="ico" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M'+'L'.join(f'{x:.1f} {y:.1f}' for x, y in xy)+f'" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="{xy[-1][0]:.1f}" cy="{xy[-1][1]:.1f}" r="3.5" fill="{color}"/></svg>'
def art(name, label, h='110', w='0'):
    W, H = dim(name); h = int(h); return f'<div class="ka"><img src="{{{{img {name}}}}}" alt="{label}" width="{round(h*W/H)}" height="{h}"><span>{label}</span></div>'
def cloud(n, w, h, x, y): return f'<img class="abs" src="{{{{img cloud-{n}}}}}" alt="Loose paper cloud" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
def bell(ink, n='2'):
    return (f'<div class="bell"><svg class="ico" width="22" height="24" viewBox="0 0 22 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M11 2.5C7.4 2.5 4.8 5.2 4.8 8.8V13.5L2.5 17.5H19.5L17.2 13.5V8.8C17.2 5.2 14.6 2.5 11 2.5Z" stroke="{ink}" stroke-width="2.2" stroke-linejoin="round"/><path d="M8.6 20.6C9.1 21.6 10 22.1 11 22.1C12 22.1 12.9 21.6 13.4 20.6" stroke="{ink}" stroke-width="2.2" stroke-linecap="round"/></svg><b>{n}</b></div>')
def tick(size=22, bg=BLUE, fg='#FFFFFF'):
    return f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="11" cy="11" r="11" fill="{bg}"/><path d="M6.4 11.4L9.7 14.6L15.8 8" stroke="{fg}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
def cross(size=22, bg=NIGHT):
    return f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="11" cy="11" r="11" fill="{bg}"/><path d="M7.4 7.4L14.6 14.6M14.6 7.4L7.4 14.6" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/></svg>'
def radio(on='0'):
    return ('<svg class="ico" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'+(f'<circle cx="12" cy="12" r="10.5" fill="#FFFFFF" stroke="{BLUE}" stroke-width="3"/><circle cx="12" cy="12" r="5" fill="{BLUE}"/>' if on == '1' else '<circle cx="12" cy="12" r="11" fill="#FFFFFF" stroke="#8C9AD0" stroke-width="2"/>')+'</svg>')
def state(kind, on='light'):
    """State marks differ by shape, colour and word, never by colour alone."""
    m = {'live': ('Live', f'<circle cx="9" cy="9" r="9" fill="{BLUE}"/><path d="M5.2 9.3L7.9 11.9L12.9 6.5" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'),
         'approval': ('Waiting for approval', f'<path d="M9 0L18 9L9 18L0 9Z" fill="{CORD}"/><path d="M9 5V10M9 12.6V12.8" stroke="{NIGHT}" stroke-width="2.2" stroke-linecap="round"/>'),
         'testing': ('Testing', f'<path d="M2 18V9C2 5.13 5.13 2 9 2C12.87 2 16 5.13 16 9V18H2Z" fill="{SUN}"/><path d="M5.5 14V9.5" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'),
         'paused': ('Paused', f'<rect width="18" height="18" rx="4" fill="{NIGHT}"/><path d="M6.5 5.5V12.5M11.5 5.5V12.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>')}[kind]
    return f'<span class="state"><svg class="ico" width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg">{m[1]}</svg>{m[0]}</span>'

FN = dict(art=art, down=down, face=face, spark=spark, cloud=cloud, sheet=sheet, tabs=tabs, head=head, toggle=toggle, box=box, spin=spin, todo=todo, warn=warn, lock=lock, select=select, chip=chip, include=include, cord=cord, nav=nav, tick=tick, cross=cross, radio=radio, state=state, logo=logo, rope=rope)
def render(t):
    def go(m):
        a = shlex.split(m.group(1)); return str(FN[a[0]](*a[1:]))
    t = re.sub(r'(<pre>)(.*?)(</pre>)', lambda m: m[1]+re.sub(r'(?m)^ +', lambda s: '&nbsp;'*len(s[0]), m[2])+m[3], t, flags=re.S)   # keep code indentation
    return re.sub(r'\{\{(?!img )(.+?)\}\}', go, t)

GROUPS = {'01': '1. Home', '02': '2. Start', '03': '3. Read the docs', '04': '4. Give access', '05': '5. Build', '06': '6. Test', '07': '7. Approve', '08': '8. Live', '09': '9. When something goes wrong', '10': '10. Admin', '11': '11. Components and assets'}
RAW = [(p.name[:2], p.read_text().strip()) for p in sorted((S/'screens').glob('*.html'))]      # file names look like 03-2-check-the-plan.html
TITLE, IDS = {}, {}                                                  # screen number -> its title and its id
for _, t in RAW:
    m = re.search(r'<h2>([\d.]+) (.*?)</h2>', t[:900])
    if m: TITLE[m[1]] = m[2]; IDS[m[1]] = re.search(r'<section class="frame[^>]*id="([^"]+)"', t)[1]
ARROW = '<svg class="ico" width="17" height="12" viewBox="0 0 17 12" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M1.5 6H15M10.5 1.5L15 6L10.5 10.5" stroke="#0B1457" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
def phone(t):
    t = re.sub(r'(<img class="bg"[^>]*>)', r'\1<div class="m-sky"></div><div class="m-low"></div>', t, count=1)
    return re.sub(r'(?<!\s)(?<!<br>)<br>', ' <br>', t)
def connect(t):
    """Write where a screen leads under its title, and make its buttons, tabs and menu real links."""
    m = re.search(r'<div class="note"><h2>([\d.]+) ', t); num = m and m[1]
    for _, to, buttons, _ in flow.GO.get(num, []):
        for b in filter(None, buttons.split('|')):
            t, k = re.subn(r'<(button|a) class="(btn[^"]*)"([^>]*)>'+re.escape(b)+r'</\1>', lambda x: f'<a class="{x[2]}"{x[3]} href="#{IDS[to]}">{b}</a>', t)
            if not k: print('NO BUTTON', num, b)
    for word, to in flow.TABS.items(): t = re.sub(r'<div class="(tab(?: on)?)">'+word+r'<i></i></div>', lambda x: f'<a class="{x[1]}" href="#{IDS[to]}">{word}<i></i></a>', t)
    for word, to in flow.MENU.items(): t = re.sub(r'<div class="(nav-a(?: on)?)">'+word+'</div>', lambda x: f'<a class="{x[1]}" href="#{IDS[to]}">{word}</a>', t)
    if num not in flow.GO: return t
    chips = ''.join(f'<a class="go{" main" if main else ""}" href="#{IDS[to]}"><span>{what}</span>{ARROW}<b>{to}</b></a>' for what, to, _, main in flow.GO[num])
    return re.sub(r'(<div class="note"><h2>.*?</h2><p>.*?</p>)(</div>)', lambda x: f'{x[1]}<div class="goes">{chips}</div>{x[2]}', t, count=1, flags=re.S)
def flow_map():
    x, y, w = 852, 22, 540; h = w*dim('pip-map')[1]/dim('pip-map')[0]
    pic = lambda name, w, x, y, alt='Loose paper cloud': f'<img class="abs" src="{{{{img {name}}}}}" alt="{alt}" style="left:{x}px;top:{y}px;width:{w}px;height:{round(w*dim(name)[1]/dim(name)[0])}px">'
    end = flow.H
    back = pic('cloud-4', 330, 596, 366)+pic('cloud-1', 300, -120, 1146)+pic('cloud-4', 300, 1220, 1128)+pic('cloud-1', 320, 560, 1876)+pic('cloud-5', 260, -96, 2560)+pic('cloud-2', 250, 1290, 2580)
    front = pic('pip-map', w, x, y, 'Pip unfolds a map of the route')+pic('cloud-5', 420, -110, end-196)+pic('cloud-1', 520, 210, end-130)+pic('cloud-2', 400, 1140, end-190)+pic('cloud-3', 330, 860, end-120)+pic('pip-fly', 330, 610, end-236, 'Pip flying')
    return flow.build(TITLE, IDS, rope, sheet, face, dim, (x+w*.0732, y+h*.9627), back, front)
PARTS = {'1 Home, Start, Read the docs': '00 01 02 03', '2 Give access, Build, Test': '04 05 06', '3 Approve, Live': '07 08', '4 Problems, Admin, Components': '09 10 11'}
def page(out, groups=None):
    small = ''.join(f'@media (min-width:761px) and (max-width:{w}px){{body{{zoom:{(w-40)/1440:.3f}}}}}\n' for w in range(1439, 760, -40))
    css = (S/'styles.css').read_text()+'\n/* small laptops and tablets: the same screens, a little smaller */\n'+small+'/* phones */\n@media (max-width:760px){\n'+(S/'phone.css').read_text()+'}\n'
    for n, fam in [('funneldisplay', 'Funnel Display'), ('funnelsans', 'Funnel Sans'), ('redhatmono', 'Red Hat Mono')]:
        css = f"@font-face{{font-family:'{fam}';font-weight:300 800;font-style:normal;src:url(data:font/woff2;base64,{base64.b64encode((S/'fonts'/f'{n}.woff2').read_bytes()).decode()}) format('woff2')}}\n"+css
    body, whole, last = '', '', None
    for g, t in RAW:
        assert t.startswith('<div class="item">') and t.endswith('</section></div>'), t[:80]
        t = connect(phone(render(t[len('<div class="item">'):-len('</div>')])))+'\n'        # no wrapper, so each screen is a direct child of the page
        if g == '00': t += flow_map()+'\n'                          # the map comes right after the cover
        whole += t
        if groups and g not in groups: continue
        if g != last and g in GROUPS: body += f'<div class="group"><h2>{GROUPS[g]}</h2></div>\n'
        last = g; body += t
    body, shared, n = place_images(body, count(whole)); css += shared
    title = 'CloudEagle Integration Builder' if not groups else 'CloudEagle '+out.stem
    out.write_text(f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{title}</title>\n<style>\n{css}\n</style>\n</head>\n<body class="board">\n{body}</body>\n</html>\n')
    print(out.name, round(out.stat().st_size/1e6, 2), 'MB |', body.count('class="frame'), 'frames |', len(n), 'images')
def plugin():
    """The small Figma helper that makes the imported screens clickable. Its list of links is the same one the map uses."""
    def said(h):
        h = re.sub(r'<svg.*?</svg>', ' ', h, flags=re.S); h = web.unescape(re.sub(r'<[^>]+>', ' ', h[h.index('<section'):]))
        return ' '.join(sorted({w for w in re.findall(r'[a-z0-9$@]+', h.lower()) if len(w) > 2}))
    out = []
    for g, t in RAW:
        t = render(t); m = re.search(r'<h2>([\d.]+) ', t[:900]); n = m[1] if m else 'cover'; go = flow.GO.get(n, [])
        tall = re.search(r'<section class="frame( kit)?"[^>]*?(?:height:(\d+)px)?[^>]*>', t); tall = 0 if tall[1] else int((re.search(r'height:(\d+)px', tall[0]) or [0, 1024])[1])
        out.append(dict(n=n, t=web.unescape(TITLE.get(n, '')), h=tall, w=said(t), go=[[b, to] for _, to, bs, _ in go for b in bs.split('|') if b], map=n in flow.SPOT,
                        auto=next((to for _, to, b, main in go if main and not b and n[0] != '8'), '')))
    m = flow_map(); out.append(dict(n='flow', t='', h=flow.H, w=said(m), go=[], map=False, auto=''))
    data = json.dumps(dict(screens=out, chapters=[[str(int(k)), v] for k, v in GROUPS.items()], tabs=flow.TABS, menu=flow.MENU), ensure_ascii=False, separators=(',', ':'))
    to = D/'figma-plugin'; to.mkdir(exist_ok=True)
    (to/'code.js').write_text((S/'figma'/'links.js').read_text().replace('__DATA__', data)+(S/'figma'/'run.js').read_text())
    (to/'manifest.json').write_text(json.dumps(dict(name='CloudEagle flow links', id='cloudeagle-flow-links', api='1.0.0', main='code.js', editorType=['figma'], documentAccess='dynamic-page', networkAccess=dict(allowedDomains=['none'])), indent=2)+'\n')
    print('figma-plugin', round((to/'code.js').stat().st_size/1e3), 'KB')
def main():
    """No argument: every screen in one file. With a folder: the same screens as four smaller files."""
    if len(sys.argv) < 2: page(OUT); return plugin()
    to = Path(sys.argv[1]); to.mkdir(parents=True, exist_ok=True)
    for name, groups in PARTS.items(): page(to/f'{name}.html', groups.split())
main()
