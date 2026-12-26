"""Builds one self-contained HTML file for Figma import. No scripts, no external files, no filters or blend modes."""
import base64, re, shlex, sys
from pathlib import Path
D = Path(__file__).resolve().parent.parent; A, S = D/'assets', D/'src'
OUT = D/'integration-builder.html'
NIGHT, BLUE, CORD, SUN = '#0B1457', '#2145FF', '#FF5A1F', '#FFB81C'
used = {}

def img(name):
    f = next(p for p in (A/f'{name}.png', A/f'{name}.jpg') if p.exists()); used[name] = used.get(name, 0)+1
    return f"data:image/{'png' if f.suffix=='.png' else 'jpeg'};base64,"+base64.b64encode(f.read_bytes()).decode()

def sheet(w, h, f=44, fill='#FFFFFF', flap1='#5C7BFF', flap2='#1C39E0'):
    """A sheet of paper: white side up, ultramarine on the back, top right corner folded over."""
    w, h, f = int(w), int(h), int(f); gid = f's{w}x{h}'
    return (f'<div class="sheet-shadow" style="top:{f+6}px"></div>'
            f'<svg class="sheet-bg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><linearGradient id="{gid}" x1="{w-f}" y1="{f}" x2="{w}" y2="0" gradientUnits="userSpaceOnUse"><stop stop-color="{flap1}"/><stop offset="1" stop-color="{flap2}"/></linearGradient></defs>'
            f'<path d="M0 0H{w-f}L{w} {f}V{h}H0Z" fill="{fill}"/><path d="M{w-f} {f}H{w}L{w-f} {f+7}Z" fill="#0B1457" fill-opacity="0.14"/>'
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
    s += f'<div class="cord-you" style="left:{xs[cur]-28}px"><img src="{img("pip-head")}" alt="Pip marks the current step" width="46" height="48"></div>'
    for i, x in enumerate(xs): s += f'<div class="cord-label{" on" if i==cur else ""}" style="left:{x-80}px;color:{ink}">{STEPS[i]}</div>'
    return f'<div class="cord">{s}</div>'

LOGO = (S/'logo.svg').read_text()
def logo(color): return re.sub(r'fill="#[0-9A-Fa-f]{3,6}"', f'fill="{color}"', LOGO).replace('width="174" height="32"', 'width="157" height="29"', 1)
def nav(theme, page, who='Maya Torres', ini='MT'):
    ink = '#FFFFFF' if theme == 'dark' else NIGHT
    return (f'<div class="nav" style="color:{ink}"><div class="nav-l">{logo("#FFFFFF" if theme=="dark" else BLUE)}<div class="crumbs">Admin / Integrations / {page}</div></div>'
            f'<div class="nav-r"><span>{who}</span><div class="ava">{ini}</div></div></div>')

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

FN = dict(img=img, sheet=sheet, cord=cord, nav=nav, tick=tick, cross=cross, radio=radio, state=state, logo=logo, rope=rope)
def render(t):
    def go(m):
        a = shlex.split(m.group(1)); return str(FN[a[0]](*a[1:]))
    t = re.sub(r'(<pre>)(.*?)(</pre>)', lambda m: m[1]+re.sub(r'(?m)^ +', lambda s: '&nbsp;'*len(s[0]), m[2])+m[3], t, flags=re.S)   # keep code indentation
    return re.sub(r'\{\{(.+?)\}\}', go, t)

def main():
    css = (S/'styles.css').read_text()
    for n, fam in [('funneldisplay', 'Funnel Display'), ('funnelsans', 'Funnel Sans'), ('redhatmono', 'Red Hat Mono')]:
        css = f"@font-face{{font-family:'{fam}';font-weight:300 800;font-style:normal;src:url(data:font/woff2;base64,{base64.b64encode((S/'fonts'/f'{n}.woff2').read_bytes()).decode()}) format('woff2')}}\n"+css
    body = ''.join(render(p.read_text()) for p in sorted((S/'screens').glob('*.html')))
    OUT.write_text(f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>CloudEagle Integration Builder</title>\n<style>\n{css}\n</style>\n</head>\n<body>\n<main class="board">\n{body}\n</main>\n</body>\n</html>\n')
    print(OUT.name, round(OUT.stat().st_size/1e6, 2), 'MB', '| images used:', len(used), '| most repeated:', sorted(used.items(), key=lambda x: -x[1])[:4])
main()
