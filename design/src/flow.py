"""How the screens connect: one list that draws the flow map, writes "Goes to" on each screen and links the buttons.

A line reads: screen -> [(what happens, next screen, button that does it, is it the main path)].
An empty button means it happens by itself."""

GO = {
    '1.1': [('Paste a link', '2.1', 'Paste a link', 1)],
    '1.2': [('Connect an app', '2.1', 'Connect an app', 1), ('Open Calendly', '8.1', '', 0), ('An app paused itself', '9.1', 'See why', 0), ('Switch to the list', '1.3', '', 0)],
    '1.3': [('Connect an app', '2.1', 'Connect an app', 1), ('A request is waiting', '7.2', 'Review', 0), ('An app paused itself', '9.1', 'See why', 0)],
    '2.1': [('The link opens', '3.1', 'Read the docs', 1), ('CloudEagle already has it', '2.2', '', 0), ('The link needs a sign-in', '2.3', '', 0), ('The docs are a file', '2.4', 'Upload an OpenAPI file instead', 0)],
    '2.2': [('Use the ready-made one', '4.1', 'Connect Notion', 1), ('Build one anyway', '3.1', 'Build my own anyway', 0)],
    '2.3': [('Upload the file', '2.4', 'Upload the file', 1), ('Try another link', '2.1', 'Try another link', 0), ('Paste the text', '3.1', 'Paste the text', 0)],
    '2.4': [('Read the file', '3.1', 'Read this file', 1), ('Use a link instead', '2.1', 'Use a link instead', 0)],
    '3.1': [('The plan is ready', '3.2', '', 1), ('The docs leave something open', '3.4', '', 0), ('Stop reading', '2.1', 'Stop reading', 0)],
    '3.2': [('The plan is right', '4.1', 'Use this plan', 1), ('Change what comes in', '3.3', 'Edit the plan', 0)],
    '3.3': [('Save or cancel', '3.2', 'Save the plan|Cancel', 1)],
    '3.4': [('Answer', '3.2', 'Save my answers', 1)],
    '4.1': [('The token fits the plan', '5.1', 'Check access', 1), ('Needs help finding it', '4.2', 'Show me where to get it', 0), ('Not a Calendly admin', '4.3', 'Ask a Calendly admin to do this', 0), ('Allows too little or too much', '4.4', '', 0)],
    '4.2': [('Has the token', '4.1', 'I have the token', 1)],
    '4.3': [('Ravi adds the token', '5.1', 'Send to Ravi', 1), ('Cancel', '4.1', 'Cancel', 0)],
    '4.4': [('The new token fits', '5.1', 'Check again', 1), ('Which boxes to tick', '4.2', 'Show me which boxes to tick', 0)],
    '5.1': [('All 6 parts are written', '5.2', '', 1)],
    '5.2': [('Start the test', '6.1', 'Start the test', 1), ('Ask for a change', '5.1', 'Make the change', 0)],
    '6.1': [('All 8 checks pass', '6.2', '', 1), ('Still failing after 3 fixes', '6.3', '', 0), ('Stop the test', '5.2', 'Stop the test', 0)],
    '6.2': [('The 25 people look right', '7.1', 'These look right, send for approval', 1), ('A number looks wrong', '6.4', "Something's off", 0)],
    '6.3': [('Give a hint and try again', '6.1', 'Try once more', 1)],
    '6.4': [('Pip fixes it and tests again', '6.1', 'Count them for Carla', 1), ('Leave it', '6.2', 'Leave it', 0)],
    '7.1': [('Daniel opens the request', '7.2', '', 1), ('Take it back', '6.2', 'Take it back', 0)],
    '7.2': [('Daniel says yes', '7.5', 'Approve for 25 people', 1), ('Daniel asks for changes', '5.2', 'Ask for changes', 0)],
    '7.3': [('Daniel says yes', '7.5', 'Approve for 25 people', 1), ('Daniel asks for changes', '5.2', 'Ask for changes', 0), ('Open the full request', '7.2', 'See the full request', 0)],
    '7.4': [('Daniel says yes', '7.5', 'Approve for 25 people', 1), ('Daniel asks for changes', '5.2', 'Ask for changes', 0), ('Open the full request', '7.2', 'See the request', 0)],
    '7.5': [('The numbers match', '8.1', 'Add all 248 now', 1)],
    '8.1': [('Look at unused seats', '8.2', 'Review 61 seats', 1), ('Undo a change', '8.4', 'Go back a version', 0), ('The app changes its API', '9.1', '', 0), ('90 days are nearly up', '9.2', '', 0)],
    '8.2': [('Back to the overview', '8.1', '', 1)],
    '8.3': [('Back to the overview', '8.1', '', 1)],
    '8.4': [('Go back a version', '8.1', 'Go back to version 2', 1)],
    '8.5': [('Disconnect', '8.6', 'Disconnect Calendly', 1), ('Renew', '9.2', 'Renew for 90 days', 0)],
    '8.6': [('Disconnect', '1.2', 'Disconnect Calendly', 1), ('Keep it', '8.5', 'Keep it connected', 0)],
    '9.1': [('Send the fix to Daniel', '7.1', 'Send the fix for approval', 1), ('Keep it paused', '8.1', 'Keep it paused', 0)],
    '9.2': [('Ask Daniel to renew', '7.2', 'Ask Daniel for 90 more days', 1), ('Let it end', '1.2', 'Let it end', 0)],
}
# The tabs on a live integration and the menu at the top of every screen
TABS = {'Overview': '8.1', 'People': '8.2', 'Sync history': '8.3', 'Versions': '8.4', 'Settings': '8.5'}
MENU = {'Integrations': '1.2', 'Safety rules': '10.1', 'Activity': '10.2'}

W = 1440                                                         # the map
L, R, IW, PAD = 56, 748, 636, 32                                 # two columns of paper
ROW = [480, 1218, 1956, 2694]; TALL = 666                        # where each row of paper starts, and how tall it is
LIVE = 884; HALF = 404; H = ROW[3]+LIVE+190
BIG, SMALL = (264, 188), (176, 125)
INK, SOFT, CORD, HAZE = '#0B1457', '#47528F', '#FF5A1F', '#8C9AD0'

# island: number, title, who acts, faces, icon, column, top, height
ISLES = [
    ('2', 'Start', 'Maya pastes a link', ('maya',), 'f-link', L, ROW[0], TALL),
    ('3', 'Read the docs', 'Pip reads, Maya checks', ('pip', 'maya'), 'part-pages', R, ROW[0], TALL),
    ('4', 'Give access', 'Maya, or a Calendly admin', ('maya', 'ravi'), 'part-key', R, ROW[1], TALL),
    ('5', 'Build', 'Pip writes, Maya asks for changes', ('pip', 'maya'), 'fold-3', L, ROW[1], TALL),
    ('6', 'Test', 'Pip tests, Maya checks', ('pip', 'maya'), 'guard-dome', L, ROW[2], TALL),
    ('7', 'Approve', 'Daniel decides, never Maya', ('daniel',), 'guard-seal', R, ROW[2], TALL),
    ('8', 'Live', 'Runs by itself every night', ('pip',), 'bird-azure', R, ROW[3], LIVE),
    ('9', 'When something goes wrong', 'It stops itself, then Daniel decides', ('pip', 'daniel'), 'guard-storm', L, ROW[3], HALF),
    ('10', 'Admin', 'In the menu on every screen', (), 'tool-shield', L, ROW[3]+LIVE-HALF, HALF),
]
A, B = PAD, PAD+BIG[0]+44                                        # where the two large pictures start inside an island
S1, S2, S3 = PAD, PAD+198, PAD+396                               # and the three small ones
TOP, LOW = 106, 450                                              # picture tops: main row, detour row
# screen: island, x, y, size, line under the title, does everything wait there
SPOT = {
    '1.1': ('2', A, TOP, BIG, 'The first visit', 0), '2.1': ('2', B, TOP, BIG, 'Any app with API docs', 0),
    '2.2': ('2', S1, LOW, SMALL, 'Then 4.1, nothing to build', 0), '2.3': ('2', S2, LOW, SMALL, 'Then 2.4, or a new link', 0), '2.4': ('2', S3, LOW, SMALL, 'Then 3.1', 0),
    '3.1': ('3', A, TOP, BIG, 'Pip finds the parts it needs', 0), '3.2': ('3', B, TOP, BIG, 'Until Maya accepts the plan', 1),
    '3.4': ('3', A+44, LOW, SMALL, 'Then 3.2', 0), '3.3': ('3', B+44, LOW, SMALL, 'Then back to 3.2', 0),
    '4.1': ('4', B, TOP, BIG, 'Until the token can only read', 1),
    '4.2': ('4', S3, LOW, SMALL, 'Then back to 4.1', 0), '4.3': ('4', S2, LOW, SMALL, 'Then 5.1', 0), '4.4': ('4', S1, LOW, SMALL, 'New token, then 5.1', 0),
    '5.1': ('5', B, TOP, BIG, 'Six parts, each explained', 0), '5.2': ('5', A, TOP, BIG, 'Every change is tested again', 0),
    '6.1': ('6', A, TOP, BIG, 'Until all 8 checks pass', 1), '6.2': ('6', B, TOP, BIG, 'Until 25 real people look right', 1),
    '6.3': ('6', A+44, LOW, SMALL, 'A hint, then 6.1', 0), '6.4': ('6', B+44, LOW, SMALL, 'A fix, then 6.1', 0),
    '7.1': ('7', A, TOP, BIG, 'What Maya sees', 0), '7.2': ('7', B, TOP, BIG, 'Until a second person says yes', 1),
    '7.3': ('7', S1, LOW, SMALL, 'The same choice', 0), '7.4': ('7', S2, LOW, SMALL, 'The same choice', 0), '7.5': ('7', S3, LOW, SMALL, 'Until numbers match', 1),
    '8.1': ('8', B, TOP, BIG, 'Which seats nobody uses', 0), '1.2': ('8', A, TOP, BIG, 'Calendly joins the map at home', 0),
    '8.2': ('8', S1, 422, SMALL, 'Seats to free up', 0), '8.3': ('8', S2, 422, SMALL, 'What ran, and when', 0), '8.4': ('8', S3, 422, SMALL, 'Undo a change', 0),
    '8.5': ('8', S1, 646, SMALL, 'When it runs and stops', 0), '8.6': ('8', S2, 646, SMALL, 'What goes, what stays', 0), '1.3': ('8', S3, 646, SMALL, 'Home, as a list', 0),
    '9.1': ('9', A, TOP, BIG, 'Pip brings a tested fix', 0), '9.2': ('9', B, TOP, BIG, 'Daniel renews it, or it stops', 0),
    '10.1': ('10', A, TOP, BIG, 'Some can never be switched off', 0), '10.2': ('10', B, TOP, BIG, 'Who did what, and when', 0),
}
# short words on the dashed lines: detour -> (screen it leaves, words)
WHEN = {
    '2.2': ('2.1', 'Already<br>ready-made'), '2.3': ('2.1', 'The link needs<br>a sign-in'), '2.4': ('2.1', 'The docs<br>are a file'),
    '3.4': ('3.1', 'The docs leave<br>something open'), '3.3': ('3.2', 'Maya wants<br>other fields'),
    '4.2': ('4.1', "Can't find<br>the token"), '4.3': ('4.1', 'Not a<br>Calendly admin'), '4.4': ('4.1', 'Allows too little<br>or too much'),
    '6.3': ('6.1', 'Still failing<br>after 3 fixes'), '6.4': ('6.2', 'A number<br>looks wrong'),
    '7.3': ('7.2', 'Or in<br>Slack'), '7.4': ('7.2', 'Or on<br>a phone'),
}
MAIN = ['1.1', '2.1', '3.1', '3.2', '4.1', '5.1', '5.2', '6.1', '6.2', '7.1', '7.2', '7.5', '8.1']       # the main path, in order
PARTS = [('part-client', 'API client'), ('part-key', 'Auth setup'), ('part-people', 'Users and usage'), ('part-umbrella', 'Error handling'), ('part-pages', 'Pagination'), ('part-log', 'Logging')]


def n(v):
    return f'{v:g}'


def build(T, IDS, ROPE, SHEET, FACE, DIM, foot, back='', front=''):
    """T: screen number -> title. IDS: screen number -> id. foot: where the cord leaves Pip. The rest are drawing helpers and art from build.py."""
    top = {i[0]: (i[5], i[6]) for i in ISLES}

    def at(s):                                                   # picture box on the map
        isle, x, y, (w, h), _, _ = SPOT[s]
        return top[isle][0]+x, top[isle][1]+y, w, h

    def knob(x, y, way):                                         # an orange bead with an arrow, threaded on the cord
        d = dict(right=[(-3, -6), (3.5, 0), (-3, 6)], left=[(3.5, -6), (-3, 0), (3.5, 6)], down=[(-6, -3), (0, 3.5), (6, -3)])[way]
        return (f'<circle cx="{n(round(x, 1))}" cy="{n(round(y, 1))}" r="13" fill="{CORD}" stroke="#FFFFFF" stroke-width="2.5"/><path d="M'+'L'.join(f'{n(round(x+a, 1))} {n(round(y+b, 1))}' for a, b in d)
                + f'" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')

    def face(who):
        return ('<div class="face fl-pip"><img src="{{img pip-head}}" alt="Pip" width="27" height="28"></div>' if who == 'pip' else FACE(who, '34', '2'))

    def node(s):
        isle, x, y, (w, h), line, stop = SPOT[s]
        big = w == BIG[0]
        dia = f'<svg class="ico" width="15" height="15" viewBox="0 0 15 15" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M7.5 0L15 7.5L7.5 15L0 7.5Z" fill="{CORD}"/></svg>' if stop else ''
        why = 'Daniel says yes' if s == '7.5' else WHEN[s][1].replace('<br>', ' ') if s in WHEN else ''
        first = s in MAIN and (s == '1.1' or SPOT[MAIN[MAIN.index(s)-1]][0] != isle)
        link = f'<svg class="fl-d" width="40" height="54" viewBox="0 0 40 54" fill="none" xmlns="http://www.w3.org/2000/svg">{ROPE("M20 0V54", 7)}{knob(20, 27, "down")}</svg>' if s in MAIN and not first else ''
        return (link+f'<a class="fl-n{"" if big else " s"}{" on" if s in MAIN else ""}" href="#{IDS[s]}" style="left:{x}px;top:{y}px;width:{w}px"><img src="{{{{img screen-{s.replace(".", "-")}}}}}" alt="Screen {s}, {T[s]}" width="{w}" height="{h}">'
                f'{f"<em class=fl-c>{why}</em>" if why else ""}<b>{s} {T[s]}</b><span>{dia}{line}</span></a>')

    out = []
    for num, title, who, faces, icon, x, y, h in ISLES:
        iw, ih = DIM(icon); k = min(66/iw, 62/ih)
        inside = ''.join(node(s) for s, v in SPOT.items() if v[0] == num)
        if num == '5':
            fit = lambda p: min(70/DIM(p)[0], 60/DIM(p)[1])
            inside += ('<div class="fl-six" style="left:32px;top:432px"><h3 class="h3">What it writes</h3><div>'
                       + ''.join(f'<div style="width:{(204, 180, 188)[i % 3]}px"><div><img src="{{{{img {p}}}}}" alt="" width="{round(fit(p)*DIM(p)[0])}" height="{round(fit(p)*DIM(p)[1])}"></div>{t}</div>' for i, (p, t) in enumerate(PARTS))+'</div></div>')
        if num == '8': inside += '<h3 class="h3 abs" style="left:32px;top:382px">What you can open from here</h3>'
        if num in '345678': out.append(f'<svg class="fl-j" width="40" height="60" viewBox="0 0 40 60" fill="none" xmlns="http://www.w3.org/2000/svg">{ROPE("M20 0V60", 7)}{knob(20, 30, "down")}</svg>')
        out.append(f'<div class="sheet" style="left:{x}px;top:{y}px;width:{IW}px;height:{h}px">{SHEET(IW, h)}'
                   f'<div class="fl-h"><div class="fl-i"><img src="{{{{img {icon}}}}}" alt="" width="{round(iw*k)}" height="{round(ih*k)}"></div><div><h2>{num} {title}</h2><div class="fl-w">{"".join(face(f) for f in faces)}<span>{who}</span></div></div></div>{inside}</div>')

    # ---- lines. Navy dashes on paper, white dashes on the sky
    svg, words, cord, beads = [], [], [], []

    def dash(d, tip, turn='down', ink=INK):
        x, y = tip
        head = dict(down=f'M{n(x-7)} {n(y-9)}L{n(x)} {n(y)}L{n(x+7)} {n(y-9)}', up=f'M{n(x-7)} {n(y+9)}L{n(x)} {n(y)}L{n(x+7)} {n(y+9)}', left=f'M{n(x+9)} {n(y-7)}L{n(x)} {n(y)}L{n(x+9)} {n(y+7)}')[turn]
        svg.append(f'<path d="{d}" stroke="{ink}" stroke-width="3" stroke-dasharray="0.5 8" stroke-linecap="round"/><path d="{head}" stroke="{ink}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')

    def word(x, y, text, w=150):
        words.append(f'<div class="fl-l" style="left:{n(x-w/2)}px;top:{n(y)}px;width:{w}px"><span>{text}</span></div>')

    for kid, (mum, text) in WHEN.items():
        kx, ky, kw, _ = at(kid); mx, my, mw, mh = at(mum); cx, mcx, y0, bus = kx+kw/2, mx+mw/2, my+mh+58, my+mh+76
        if abs(cx-mcx) < 1: dash(f'M{n(cx)} {n(y0)}V{n(ky-8)}', (cx, ky-5))
        else:
            r = 12 if cx > mcx else -12
            dash(f'M{n(mcx)} {n(y0)}V{n(bus-12)}Q{n(mcx)} {n(bus)} {n(mcx+r)} {n(bus)}H{n(cx-r)}Q{n(cx)} {n(bus)} {n(cx)} {n(bus+12)}V{n(ky-8)}', (cx, ky-5))
        word(cx, ky-62, text)

    def across(a, b, sag=8, bead=None):                          # along one row, picture to picture
        (ax, ay, aw, ah), (bx, _, bw, _) = at(a), at(b); y = ay+ah/2
        x0, x1 = (ax+aw, bx) if bx > ax else (ax, bx+bw)
        cord.append(f'M{n(x0)} {n(y)}Q{n((x0+x1)/2)} {n(y+2*sag)} {n(x1)} {n(y)}')
        for f in bead or (.5,): beads.append((x0+(x1-x0)*f, y+4*sag*f*(1-f), 'right' if x1 > x0 else 'left'))

    def margin(a, b, side, out=54, da=0, db=0):                  # down the outside edge, from one row to the next
        (ax, ay, aw, ah), (bx, by, bw, bh) = at(a), at(b); y0, y1 = ay+ah/2+da, by+bh/2+db
        x0, x1 = (ax+aw, bx+bw) if side > 0 else (ax, bx); X = max(x0, x1)+out if side > 0 else min(x0, x1)-out; k = min(90, (y1-y0)/2.6)
        cord.append(f'M{n(x0)} {n(y0)}C{n(X-side*4)} {n(y0+4)} {n(X)} {n(y0+k*.5)} {n(X)} {n(y0+k)}V{n(y1-k)}C{n(X)} {n(y1-k*.5)} {n(X-side*4)} {n(y1-4)} {n(x1)} {n(y1)}')
        beads.append((X, (y0+y1)/2, 'down'))

    x, y, _, h = at('1.1'); fx, fy = foot
    cord.append(f'M{n(round(fx, 1))} {n(round(fy, 1))}C{n(fx-90)} {n(round(fy+18, 1))} {n(fx-190)} {n(round(fy-20, 1))} {n(fx-320)} {n(round(fy-8, 1))}S{n(fx-520)} {n(round(fy+12, 1))} {n(fx-640)} {n(round(fy-4, 1))}S28 {n(round(fy-22, 1))} 28 {n(round(fy+60, 1))}V{n(y+h/2-60)}C28 {n(y+h/2-16)} 42 {n(y+h/2)} {n(x)} {n(y+h/2)}')
    beads.append((28, (fy+60+y+h/2-60)/2, 'down'))
    across('1.1', '2.1'); across('2.1', '3.1', 12); across('3.1', '3.2'); margin('3.2', '4.1', 1)
    across('4.1', '5.1', 14, (.2, .86)); across('5.1', '5.2'); margin('5.2', '6.1', -1, 58)
    across('6.1', '6.2'); across('6.2', '7.1', 12); across('7.1', '7.2'); margin('7.2', '7.5', 1, 50, 0, -26); margin('7.5', '8.1', 1, 50, 26, 0)

    # the loops: a change goes back to Build, a problem goes back to Daniel
    ax, ay, aw, ah = at('5.2'); bx = at('5.1')[0]; y = ay+ah+58
    dash(f'M{n(ax+aw/2)} {n(y)}V{n(y+18)}Q{n(ax+aw/2)} {n(y+30)} {n(ax+aw/2+12)} {n(y+30)}H{n(bx+aw/2-12)}Q{n(bx+aw/2)} {n(y+30)} {n(bx+aw/2)} {n(y+18)}V{n(y+6)}', (bx+aw/2, y+2), 'up')
    word((ax+bx+aw)/2, y+20, 'Maya asks for a change', 190)
    hx, hy, hw, hh = at('8.1'); dash(f'M{n(hx)} {n(hy+hh/2)}H{n(at("1.2")[0]+hw+8)}', (at('1.2')[0]+hw+5, hy+hh/2), 'left')
    yy = ROW[3]+HALF/2-20; dash(f'M{R-6} {n(yy)}H{L+IW+10}', (L+IW+7, yy), 'left', '#FFFFFF')
    low, up = ROW[3], ROW[2]+TALL; m = (low+up)/2
    dash(f'M{L+IW-70} {low-6}V{n(m+12)}Q{L+IW-70} {n(m)} {L+IW-58} {n(m)}H{R+58}Q{R+70} {n(m)} {R+70} {n(m-12)}V{up+10}', (R+70, up+7), 'up', '#FFFFFF')

    rope = ''.join(ROPE(d, 7 if i else 5.5) for i, d in enumerate(cord))      # the first piece is as thin as the cord in the picture
    knobs = ''.join(knob(x, y, way) for x, y, way in beads)
    line = lambda w, inner: f'<svg class="ico" width="{w}" height="26" viewBox="0 0 {w} 26" fill="none" xmlns="http://www.w3.org/2000/svg">{inner}</svg>'
    key = (f'<div class="fl-k"><div>{line(76, ROPE("M4 13Q38 21 72 13", 7))}<span>The main path</span></div>'
           f'<div>{line(60, """<path d="M4 13H46" stroke="#FFFFFF" stroke-width="3" stroke-dasharray="0.5 8" stroke-linecap="round"/><path d="M46 6L55 13L46 20" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>""")}<span>Only when it\'s needed</span></div>'
           f'<div>{line(22, f"""<path d="M11 2L22 13L11 24L0 13Z" fill="{CORD}"/>""")}<span>Waits here until it\'s right</span></div></div>')
    vx, vy, vw, vh = at('4.1'); sx = R+PAD+BIG[0]/2
    safe = (f'<img class="abs" src="{{{{img r-safe}}}}" alt="The vault" style="left:{n(sx-56)}px;top:{n(vy+vh/2-58)}px;width:112px;height:125px">'
            f'<div class="fl-v" style="left:{n(sx-132)}px;top:{n(vy+vh+10)}px"><b>The vault</b><span>Keeps the token. Pip never sees it.</span></div>')
    note = f'<div class="fl-b" style="left:{L}px;top:{n(m-13)}px;width:{IW-100}px">Fixes and renewals go back to Daniel</div>'
    return (f'<section class="frame" id="flow" aria-label="The whole flow" style="height:{H}px">'
            f'<img class="abs" src="{{{{img flow-sky}}}}" alt="Blue paper sky" style="left:0;top:0;width:{W}px;height:{H}px">{back}'
            f'<h1 class="hero white abs" style="left:64px;top:76px;font-size:104px">The whole flow</h1>'
            f'<p class="abs white" style="left:64px;top:204px;width:660px;font-size:22px;line-height:32px">Maya wants to see who really uses Calendly. Pip builds the integration, and Daniel says yes before anything goes live.</p>{key}'
            f'{"".join(out)}<svg class="abs" style="left:0;top:0" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">{"".join(svg)}{rope}{knobs}</svg>'
            f'{"".join(words)}{safe}{note}{front}</section>')
