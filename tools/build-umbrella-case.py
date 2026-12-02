#!/usr/bin/env python3
"""Build the inline SVG scenes for the Umbrella Dental Clinic case study.

Every visual on /work/umbrella-dental-clinic is inline SVG, so glint.css and
glint-ui.js can move each part on its own: the canopy, each rainbow stripe,
each letter. Nothing is a flat screenshot.

Sources (all the client's own, approved material):
  - umbrella-lockup.svg   the lockup vector from the brand guidelines in Figma
  - umbrella-rainbow.svg  the rainbow from the brand graphics
  - umbrella-cloud-edge.svg  the cloud edge (one copy only, never tiled)
  - Subway Club and TG Haido Grotesk, turned into outlines here, so the
    licensed font files are never served
  - colours sampled from the guidelines' palette and colour-mismatch pages

The script rewrites the blocks between <!--svg:NAME--> and <!--/svg:NAME-->
in src/pages/work-umbrella-dental-clinic.html. Run it, then build-pages.py.

    python3 tools/build-umbrella-case.py
"""
import math
import os
import re
import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, '..', 'grid-and-glint-website')
PAGE = os.path.join(SITE, 'src', 'pages', 'work-umbrella-dental-clinic.html')
UMB = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'umbrella-dental-clinic', 'media'))
FONTS = os.path.join(UMB, 'fonts')
ART = os.path.join(UMB, 'brand-graphics')

BLUE, MINT, WHITE = '#0F7AB5', '#7DDF49', '#FFFFFF'
YEL, CYAN, CORAL = '#E7A41A', '#66CAE5', '#E56555'
SUN = '#F8C847'          # the yellow used for headlines in the templates
PANEL = '#DDE5E2'        # the light panel the guidelines show the lockup on
NO = '#C53D2C'           # the red cross on the mismatch page


def f(v):
    return ('%.1f' % v).rstrip('0').rstrip('.')


# ---------- fonts to outlines ----------
class Face:
    def __init__(self, file, key):
        t = TTFont(os.path.join(FONTS, file))
        self.gs = t.getGlyphSet()
        self.cmap = t.getBestCmap()
        self.upm = t['head'].unitsPerEm
        self.cap = getattr(t['OS/2'], 'sCapHeight', 0) or 700
        self.key = key
        self.used = {}

    def adv(self, ch):
        gn = self.cmap.get(ord(ch))
        if gn is None:
            raise SystemExit('missing glyph %r in %s' % (ch, self.key))
        return gn, self.gs[gn].width

    def em(self, text):
        return sum(self.adv(c)[1] for c in text) / self.upm

    def gid(self, gn):
        if gn not in self.used:
            self.used[gn] = '%s%d' % (self.key, len(self.used))
        return self.used[gn]

    def run(self, text, size, x=0.0, y=0.0, cls='', fill=None, style=''):
        """A line of text as <use> elements pointing at outlined glyphs."""
        k = size / self.upm
        out, cx = [], 0.0
        for ch in text:
            gn, w = self.adv(ch)
            if ch != ' ':
                out.append('<use href="#%s" x="%s"/>' % (self.gid(gn), f(cx / k)))
            cx += w * k
        a = ' class="%s"' % cls if cls else ''
        a += ' fill="%s"' % fill if fill else ''
        a += ' style="%s"' % style if style else ''
        return '<g%s transform="translate(%s %s) scale(%s)">%s</g>' % (a, f(x), f(y), ('%.4f' % k).rstrip('0'), ''.join(out)), cx

    def defs(self):
        out = []
        for gn, i in self.used.items():
            pen = SVGPathPen(self.gs, ntos=lambda v: '%d' % round(v))
            self.gs[gn].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
            d = pen.getCommands()
            if d:
                out.append('<path id="%s" d="%s"/>' % (i, d))
        return ''.join(out)


SC = Face('subway-club.otf', 'gs')
HB = Face('tg-haido-grotesk-bold.ttf', 'gb')
HR = Face('tg-haido-grotesk-regular.otf', 'gr')


def wrap(face, text, size, width):
    lines, cur = [], ''
    for w in text.split(' '):
        t = (cur + ' ' + w).strip()
        if cur and face.em(t) * size > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    lines.append(cur)
    return lines


# ---------- the client's vectors ----------
def paths(file):
    s = open(os.path.join(ART, file)).read()
    return re.findall(r'<path d="([^"]*)"[^>]*?fill="([^"]*)"', s)


LK = paths('umbrella-lockup.svg')            # 0-7 UMBRELLA, 8-19 DENTAL CLINIC, 20-21 canopy, 22-24 stripes
assert len(LK) == 25, 'lockup changed: %d paths' % len(LK)
RAIN = paths('umbrella-rainbow.svg')          # yellow, cyan, coral
CLOUD = open(os.path.join(ART, 'umbrella-cloud-edge.svg')).read()
CLOUD_D = re.search(r'<path d="([^"]*)"', CLOUD).group(1)
LW, LH = 582.818, 522.905                     # lockup size
MW, MH = 582.818, 332.5                       # logomark size
C_BOX = (532.7, 465.6, 582.7, 522.9)          # the last C of CLINIC: the clear-space unit

STRIPES = [(22, YEL), (24, CORAL), (23, CYAN)]  # drawn order in the file: yellow, cyan, coral; reveal inner to outer


def mark_defs():
    d = lambda i: LK[i][0]
    out = ['<path id="u-cn" d="%s %s"/>' % (d(20), d(21)),
           '<path id="u-sy" d="%s"/>' % d(22), '<path id="u-sc" d="%s"/>' % d(23), '<path id="u-sr" d="%s"/>' % d(24),
           '<path id="u-C" d="%s"/>' % d(19)]
    out.append('<g id="u-word">%s</g>' % ''.join('<path d="%s"/>' % d(i) for i in range(0, 8)))
    out.append('<g id="u-sub">%s</g>' % ''.join('<path d="%s"/>' % d(i) for i in range(8, 20)))
    return ''.join(out)


def mark(fill, gap, tr='', cls=''):
    """The logomark in one colour. The inner stripe takes the background
    colour, which leaves the thin slit the guidelines show."""
    a = ' class="%s"' % cls if cls else ''
    t = ' transform="%s"' % tr if tr else ''
    return ('<g%s%s><use href="#u-cn" fill="%s"/><use href="#u-sy" fill="%s"/><use href="#u-sc" fill="%s"/><use href="#u-sr" fill="%s"/></g>'
            % (a, t, fill, fill, gap, fill))


def lockup_mono(fill, gap, tr):
    return ('<g transform="%s">%s<use href="#u-word" fill="%s"/><use href="#u-sub" fill="%s"/></g>'
            % (tr, mark(fill, gap), fill, fill))


def lockup_live(tr):
    """The colour lockup with every part separate, so it can open: the canopy
    spreads, the stripes run in, the letters rise one by one."""
    d = lambda i: LK[i][0]
    # stripes overlap; keep the file's paint order but stagger inner (cyan) first
    st = ('<path class="u-st" style="--i:2" d="%s" fill="%s"/><path class="u-st" style="--i:0" d="%s" fill="%s"/>'
          '<path class="u-st" style="--i:1" d="%s" fill="%s"/>' % (d(22), YEL, d(23), CYAN, d(24), CORAL))
    canopy = '<g class="u-open"><path d="%s" fill="%s"/><path d="%s" fill="%s"/>%s</g>' % (d(20), BLUE, d(21), BLUE, st)
    word = ''.join('<path class="u-l" style="--i:%d" d="%s" fill="%s"/>' % (n, d(i), BLUE) for n, i in enumerate(range(0, 8)))
    sub = ''.join('<path class="u-l u-l2" style="--i:%d" d="%s" fill="%s"/>' % (n, d(i), MINT) for n, i in enumerate(range(8, 20)))
    return '<g transform="%s">%s%s%s</g>' % (tr, canopy, word, sub)


def svg(name, vb, label, body, extra=''):
    return ('<svg class="cs-svg u-%s" viewBox="0 0 %s %s" role="img" aria-label="%s"%s>%s</svg>'
            % (name, f(vb[0]), f(vb[1]), label, extra, body))


# ---------- 1. cover ----------
def cover():
    """A rainbow arch over the clouds, on a blueprint.

    Like the brand rainbow, each band is an arc with straight vertical legs.
    The one cloud edge is scaled 1.39 and centred, so its two middle bumps
    (216-800 and 800-1384) sit under the legs (400-616 and 984-1200): every
    band drops straight into a cloud, never into a dip. Three equal bands, cyan
    inside, then coral, then yellow, as in the brand rainbow. The blueprint
    shows the construction: grid, the inner and outer circles, the radii and
    the band width."""
    W, H = 1600, 638
    cx, cy, w, rm = 800, 470, 72, 292
    r_in, r_out = rm - 1.5 * w, rm + 1.5 * w            # 184 and 400
    ink = 'rgba(255,255,255,%s)'
    # blueprint
    grid = ''.join('<path d="M%d 0V%d"/>' % (x, H) for x in range(40, W, 40)) + ''.join('<path d="M0 %dH%d"/>' % (y, W) for y in range(38, H, 40))
    major = ''.join('<path d="M%d 0V%d"/>' % (x, H) for x in range(200, W, 200)) + ''.join('<path d="M0 %dH%d"/>' % (y, W) for y in range(198, H, 200))
    bp = ['<g class="u-grid" stroke="%s" stroke-width="1">%s</g>' % (ink % '.06', grid),
          '<g class="u-grid" stroke="%s" stroke-width="1">%s</g>' % (ink % '.12', major)]
    lines = []
    for r in (r_in, r_out):
        lines.append('<circle class="u-bp" pathLength="1" cx="%d" cy="%d" r="%s" fill="none"/>' % (cx, cy, f(r)))
    lines.append('<path class="u-bp" pathLength="1" d="M%d 0V%d"/>' % (cx, H))                      # centre line
    lines.append('<path class="u-bp" pathLength="1" d="M60 %dH%d"/>' % (H - 26, W - 60))              # baseline
    for deg, r, lab in ((-38, r_out, 'R %d' % r_out), (-142, r_in, 'R %d' % r_in)):
        t = math.radians(deg)
        x2, y2 = cx + r * math.cos(t), cy + r * math.sin(t)
        lines.append('<path class="u-bp" pathLength="1" d="M%d %dL%s %s"/>' % (cx, cy, f(x2), f(y2)))
        lines.append('<text class="u-bpt" x="%s" y="%s" text-anchor="%s">%s</text>' % (f(x2 + (14 if deg > -90 else -14)), f(y2 + 4), 'start' if deg > -90 else 'end', lab))
    # band width, measured at the crown
    tx = cx + 26
    ticks = ''.join('<path d="M%d %sh14"/>' % (tx - 7, f(cy - r)) for r in (r_out, r_out - w, r_out - 2 * w, r_in))
    lines.append('<g class="u-bp-d"><path d="M%d %sV%s"/>%s</g>' % (tx, f(cy - r_out), f(cy - r_in), ticks))
    for k in range(3):
        lines.append('<text class="u-bpt" x="%d" y="%s">%d</text>' % (tx + 14, f(cy - r_out + w * k + w / 2 + 5), w))
    lines.append('<text class="u-bpt" x="60" y="34">UMBRELLA / COVER ART</text>')
    lines.append('<text class="u-bpt" x="%d" y="34" text-anchor="end">%d \u00d7 %d</text>' % (W - 60, W, H))
    marks = ''.join('<path d="M%d %dh16M%d %dv16"/>' % (x - 8, y, x, y - 8) for x, y in ((200, 198), (1400, 198), (cx, cy)))
    lines.append('<g class="u-bp-d">%s</g>' % marks)
    bp.append('<g class="u-lines" stroke="%s" stroke-width="1" fill="none">%s</g>' % (ink % '.4', ''.join(l for l in lines if l.startswith('<circle') or (l.startswith('<path') and 'u-bp' in l))))
    bp.append('<g class="u-lines" stroke="%s" stroke-width="1.2" fill="%s">%s</g>' % (ink % '.6', ink % '.62', ''.join(l for l in lines if not (l.startswith('<circle') or (l.startswith('<path') and 'u-bp' in l)))))
    # the arch: three bands drawn as strokes, so they can be drawn on
    bands = ''
    for i, (r, c) in enumerate(((rm - w, CYAN), (rm, CORAL), (rm + w, YEL))):
        bands += ('<path class="u-arc" style="--i:%d" pathLength="1" d="M%s %dV%dA%s %s 0 0 1 %s %dV%d" stroke="%s" stroke-width="%d" fill="none"/>'
                  % (i, f(cx - r), H + 40, cy, f(r), f(r), f(cx + r), cy, H + 40, c, w + 1))
    body = ('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BLUE) + ''.join(bp) + bands +
            '<g class="u-cloud"><g transform="translate(-535 394) scale(1.39)"><path d="%s" fill="#fff"/><rect y="495" width="1920" height="72" fill="#fff"/></g></g>' % CLOUD_D)
    return svg('cover', (W, H), 'Umbrella Dental Clinic brand artwork: a rainbow arching over a row of white clouds on Umbrella Blue, over faint blueprint construction lines.', body)


# ---------- 2. the lockup, allowed ----------
def lockups():
    k = 380 / LW
    tx, ty = 295 - LW * k / 2, 365 - LH * k / 2
    body = ('<rect width="590" height="731" rx="24" fill="%s"/>' % PANEL +
            '<rect class="u-pan" x="610" width="590" height="731" rx="24" fill="%s"/>' % BLUE +
            lockup_live('translate(%s %s) scale(%s)' % (f(tx), f(ty), '%.4f' % k)) +
            '<g class="u-rev">%s</g>' % lockup_mono(WHITE, BLUE, 'translate(%s %s) scale(%s)' % (f(tx + 610), f(ty), '%.4f' % k)))
    return svg('lockups', (1200, 731), 'Two approved lockups from the guidelines: the colour lockup with the rainbow canopy on a light background, and the all-white lockup on Umbrella Blue.', body)


# ---------- 3. pairings that are not allowed ----------
PAIRS = [
    [(BLUE, '#7DAF49'), ('#C53D2C', '#7DAF49'), ('#C0C8D0', SUN), (CORAL, '#7DAF49'), (YEL, '#7DAF49'), ('#B895FE', '#7DAF49')],
    [('#7DAF49', BLUE), ('#7DAF49', '#C53D2C'), (SUN, '#C0C8D0'), ('#7DAF49', CORAL), ('#7DAF49', YEL), ('#7DAF49', '#B895FE')],
    [('#865031', '#715B9A'), ('#B895FE', MINT), (CORAL, '#FF4A4A'), ('#005A7D', '#545B62'), ('#005A7D', '#715B9A'), (WHITE, '#EBEBEB')],
    [('#715B9A', '#865031'), (MINT, '#B895FE'), ('#FF4A4A', CORAL), ('#545B62', '#005A7D'), ('#715B9A', '#005A7D'), ('#EBEBEB', WHITE)],
]


def pairings():
    sx, sy, w, h = 203.5, 183.6, 180.6, 168
    k = 97 / MW
    out = []
    for r, row in enumerate(PAIRS):
        for c, (bg, fg) in enumerate(row):
            x, y = c * sx, r * sy
            edge = ' stroke="#D3D9D6"' if bg in (WHITE, '#EBEBEB') else ''
            m = mark(fg, bg, 'translate(%s %s) scale(%.4f)' % (f(x + 91 - MW * k / 2), f(y + 78 - MH * k / 2), k))
            cross = ('<g class="u-x"><circle cx="%s" cy="%s" r="12" fill="%s"/><path d="M%s %sl10 10m0-10l-10 10" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/></g>'
                     % (f(x + 34), f(y + 34), NO, f(x + 29), f(y + 29)))
            out.append('<g class="u-tile" style="--d:%d"><rect x="%s" y="%s" width="%s" height="%s" rx="14" fill="%s"%s/>%s%s</g>'
                       % (r + c, f(x), f(y), f(w), f(h), bg, edge, m, cross))
    return svg('pairs', (1200, 731), 'A grid of 24 umbrella symbols in clashing colour pairings, each marked with a red cross, from the guidelines’ colour mismatch page.', ''.join(out))


# ---------- 4. clear space ----------
def clearspace():
    W, H, cw = 1000, 880, 50.0
    bx, by = (W - LW - 2 * cw) / 2, (H - LH - 2 * cw) / 2
    lx, ly = bx + cw, by + cw
    ch = C_BOX[3] - C_BOX[1]
    spots = [('top', W / 2 - cw / 2, by + (cw - ch) / 2, 0, 1), ('bottom', W / 2 - cw / 2, ly + LH + (cw - ch) / 2, 0, -1),
             ('left', bx, H / 2 - ch / 2, 1, 0), ('right', lx + LW, H / 2 - ch / 2, -1, 0)]
    cs = ''.join('<g class="u-c" style="--x:%d;--y:%d"><use href="#u-C" fill="%s" fill-opacity=".38" transform="translate(%s %s)"/></g>'
                 % (dx, dy, BLUE, f(x - C_BOX[0]), f(y - C_BOX[1])) for _, x, y, dx, dy in spots)
    body = ('<rect width="%d" height="%d" rx="24" fill="%s"/>' % (W, H, PANEL) +
            '<rect class="u-box" x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="8 7"/>' % (f(bx), f(by), f(LW + 2 * cw), f(LH + 2 * cw), BLUE) +
            '<rect class="u-in" x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-opacity=".35"/>' % (f(lx), f(ly), f(LW), f(LH), BLUE) +
            '<g transform="translate(%s %s)">%s<use href="#u-word" fill="%s"/><use href="#u-sub" fill="%s"/></g>' % (f(lx), f(ly), mark_color(), BLUE, MINT) + cs)
    return svg('clear', (W, H), 'The Umbrella Dental Clinic lockup with its clear space: the letter C from the logotype marks the gap on every side.', body)


def mark_color():
    return ('<use href="#u-cn" fill="%s"/><use href="#u-sy" fill="%s"/><use href="#u-sc" fill="%s"/><use href="#u-sr" fill="%s"/>'
            % (BLUE, YEL, CYAN, CORAL))


# ---------- 5. the layout rule, live ----------
FORMATS = {'banner': (1500, 500, [['SMILE', 'MORE'], ['CONFIDENTLY']]),
           'post': (1080, 1080, [['SMILE'], ['MORE'], ['CONFIDENTLY']]),
           'story': (1080, 1920, [['SMILE'], ['MORE'], ['CONFIDENTLY']])}
LEAD = 0.92


def lay(fmt):
    """Same maths as glint-ui.js: margin is the longest side / 25, the
    headline steps in multiples of 8 and fills the width between margins."""
    W, H, lines = FORMATS[fmt]
    m = max(W, H) / 25
    sp = SC.em(' ')
    width = max(sum(SC.em(w) for w in ln) + sp * (len(ln) - 1) for ln in lines)
    cap = SC.cap / SC.upm
    fs = min((W - 2 * m) / width, (H - 2 * m) / (cap + LEAD * (len(lines) - 1)))
    fs = max(8, math.floor(fs / 8) * 8)
    pos, y = {}, m + cap * fs
    for ln in lines:
        x = m
        for w in ln:
            pos[w] = (x, y)
            x += (SC.em(w) + sp) * fs
        y += LEAD * fs
    return W, H, m, fs, pos


def layout():
    W, H, m, fs, pos = lay('post')
    S = 860 / max(W, H)
    ox, oy = (1000 - W * S) / 2, (1000 - H * S) / 2
    words = ''
    for w, col in (('SMILE', WHITE), ('MORE', WHITE), ('CONFIDENTLY', SUN)):
        g, _ = SC.run(w, 1000, 0, 0)
        inner = re.sub(r'^<g transform="[^"]*">', '', g)[:-4]
        x, y = pos[w]
        words += ('<g class="u-w" data-w="%s" data-em="%.4f" fill="%s" transform="translate(%s %s) scale(%.4f)">%s</g>'
                  % (w, SC.em(w), col, f(x), f(y), fs / 1000, inner))
    cols = ''.join('<line class="u-col" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (f(m + (W - 2 * m) * i / 3), f(m), f(m + (W - 2 * m) * i / 3), f(H - m)) for i in (1, 2))
    body = ('<g class="u-bd" transform="translate(%s %s) scale(%.5f)">' % (f(ox), f(oy), S) +
            '<rect class="u-board" width="%d" height="%d" fill="%s"/>' % (W, H, BLUE) +
            '<rect class="u-mg" x="%s" y="%s" width="%s" height="%s"/>' % (f(m), f(m), f(W - 2 * m), f(H - 2 * m)) + cols + words + '</g>')
    data = ' data-cs-layout data-space="%.4f" data-cap="%.4f" data-lead="%s"' % (SC.em(' '), SC.cap / SC.upm, LEAD)
    return svg('layout', (1000, 1000), 'A Smile More Confidently template on Umbrella Blue, with its margins and three columns marked.', body, data), (W, H, m, fs)


# ---------- 6. type ----------
def typescale():
    x0, out = 430, []
    h = 'Top-rated. High-quality. Affordable.'
    hs, ss, bs = 76, 38, 19
    h1 = wrap(SC, h, hs, 1600 - x0 - 70)
    y = 70 + SC.cap / SC.upm * hs
    rows = []
    for i, ln in enumerate(h1):
        g, _ = SC.run(ln, hs, x0, y, cls='u-ln', fill=BLUE, style='--i:%d' % i)
        out.append(g); rows.append(y); y += hs * 0.98
    hy = rows[0]
    y += 22
    g, _ = HB.run('Umbrella Dental Clinic in Quezon City.', ss, x0, y, cls='u-ln', fill='#1E2226', style='--i:%d' % len(h1))
    out.append(g); sy = y; y += 96
    body = 'At Umbrella Dental Clinic, quality dental care meets affordability and genuine patient care. With a calm, welcoming environment and a patient-first approach, every visit feels simple and reassuring.'
    by = y
    for j, ln in enumerate(wrap(HR, body, bs, 1600 - x0 - 70)):
        g, _ = HR.run(ln, bs, x0, y, cls='u-ln', fill='#4A5258', style='--i:%d' % (len(h1) + 1 + j))
        out.append(g); y += bs * 1.55
    H = y + 50
    bars = ''
    for i, (yy, mult, label, face) in enumerate([(hy, 4, 'Headline', 'Subway Club'), (sy, 2, 'Subhead', 'TG Haido Grotesk Bold'), (by, 1, 'Body', 'TG Haido Grotesk Regular')]):
        bars += ('<g class="u-bar" style="--i:%d"><rect x="70" y="%s" width="%d" height="10" rx="2" fill="%s"/>'
                 '<text x="70" y="%s" class="u-t">×%d %s</text><text x="70" y="%s" class="u-t u-t2">%s</text></g>'
                 % (i, f(yy - 26), 40 * mult, BLUE if i == 0 else ('#1E2226' if i == 1 else '#8A9399'), f(yy - 40), mult, label, f(yy + 8), face))
    body_svg = '<rect width="1600" height="%s" rx="24" fill="#fff"/>' % f(H) + bars + ''.join(out)
    return svg('type', (1600, H), 'The type system: a Subway Club headline, a TG Haido Grotesk Bold subhead and TG Haido Grotesk Regular body copy, with bars showing the headline at four times the body size and the subhead at twice.', body_svg)


# ---------- 7. palette ----------
EXT = [YEL, CYAN, CORAL, SUN, '#C53D2C', '#FF4A4A', '#7DAF49', '#B895FE', '#715B9A', '#865031', '#005A7D', '#545B62', '#C0C8D0', '#EBEBEB']


def palette():
    core = [(BLUE, 'Umbrella Blue', '#fff'), (MINT, 'Mint Green', '#14301a'), (WHITE, 'Pure White', '#1E2226')]
    w, gap, h = 520, 20, 430
    out = []
    for i, (c, name, ink) in enumerate(core):
        x = i * (w + gap)
        edge = ' stroke="#D3D9D6"' if c == WHITE else ''
        out.append('<g class="u-sw" style="--i:%d"><rect x="%d" y="0" width="%d" height="%d" rx="20" fill="%s"%s/>'
                   '<text x="%d" y="%d" class="u-t u-big" fill="%s">%s</text><text x="%d" y="%d" class="u-t" fill="%s">%s</text></g>'
                   % (i, x, w, h, c, edge, x + 28, h - 58, ink, name, x + 28, h - 30, ink, c))
    cw = (1600 - gap / 2 * (len(EXT) - 1)) / len(EXT)
    for j, c in enumerate(EXT):
        x = j * (cw + gap / 2)
        edge = ' stroke="#D3D9D6"' if c == '#EBEBEB' else ''
        out.append('<g class="u-chip" style="--i:%d"><title>%s</title><rect x="%s" y="%d" width="%s" height="110" rx="12" fill="%s"%s/>'
                   '<text x="%s" y="%d" class="u-t u-t2">%s</text></g>' % (j, c, f(x), h + 70, f(cw), c, edge, f(x), h + 210, c))
    out.append('<text x="0" y="%d" class="u-t u-t2">Main and extended: for accents and campaigns, in approved pairings only</text>' % (h + 48))
    return svg('palette', (1600, h + 220), 'The palette: Umbrella Blue #0F7AB5, Mint Green #7DDF49 and Pure White as the core, with fourteen main and extended colours below.', ''.join(out))


# ---------- 8. the website, redrawn ----------
def rainbow(tr, cls='u-st'):
    return '<g transform="%s">%s</g>' % (tr, ''.join('<path class="%s" style="--i:%d" d="%s" fill="%s"/>' % (cls, {YEL: 2, CYAN: 0, CORAL: 1}[c.upper()], d, c) for d, c in RAIN))


def site():
    out = []
    # browser
    bw, bh, bar = 1180, 760, 52
    vx, vy, vw, vh = 0, bar, bw, bh - bar
    fav = mark(BLUE, '#fff', 'translate(38 18) scale(.034)')
    t1, _ = HB.run('Umbrella Dental Clinic', 14, 64, 31, fill='#E8ECEA')
    url = '<rect x="330" y="12" width="520" height="28" rx="14" fill="#2A2E31"/>'
    u1, _ = HR.run('umbrelladentalclinic.com', 14, 352, 31, fill='#C9D0CC')
    chrome = ('<rect width="%d" height="%d" rx="18" fill="#1A1C1E" stroke="#2F3336"/>' % (bw, bh) +
              '<rect x="16" y="10" width="290" height="32" rx="10" fill="#2A2E31"/>' + fav + t1 + url + u1)
    vp = ['<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (vx, vy, vw, vh, BLUE)]
    vp.append(rainbow('translate(752 %d) scale(.7)' % (bh - 762)))
    # nav pill
    nav = ['Dr. Mark', 'Services', 'Facility', 'FAQs', 'Partners', 'Products & Merch']
    items, tw = [], 0
    for n in nav:
        g, w = HB.run(n, 14, 0, 0, fill='#fff')
        items.append((g, w)); tw += w
    pw = tw + 36 * (len(nav) - 1) + 56
    px = (bw - pw) / 2
    pill = '<rect x="%s" y="%d" width="%s" height="36" rx="18" fill="%s"/>' % (f(px), vy + 46, f(pw), MINT)
    xx = px + 28
    for g, w in items:
        pill += re.sub(r'translate\(0 0\)', 'translate(%s %d)' % (f(xx), vy + 69), g, count=1)
        xx += w + 36
    vp.append('<g class="u-nav">%s</g>' % pill)
    # text block
    x0 = 120
    tags = ''
    tx = x0
    for i, word in enumerate(['esthetic', 'prostho', 'ortho']):
        g, w = HB.run(word, 28, tx, vy + 170, fill='#fff')
        tags += g; tx += w
        if i < 2:
            tags += '<circle cx="%s" cy="%d" r="11" fill="#fff"/>' % (f(tx + 18), vy + 161); tx += 36
    vp.append('<g class="u-ln" style="--i:0">%s</g>' % tags)
    for i, ln in enumerate(['Welcome 2026', 'With a Smile']):
        g, _ = SC.run(ln, 74, x0, vy + 252 + i * 74, cls='u-ln', fill=SUN, style='--i:%d' % (i + 1))
        vp.append(g)
    g, _ = HB.run('Affordable Dental Clinic in Quezon City', 22, x0, vy + 372, cls='u-ln', fill=SUN, style='--i:3')
    vp.append(g)
    copy = ('At Umbrella Dental Clinic, quality dental care meets affordability and genuine patient care. With a calm, welcoming '
            'environment and a patient-first approach, every visit feels simple and reassuring—like visiting a friend who just happens to know teeth.')
    for j, ln in enumerate(wrap(HR, copy, 14, 520)):
        g, _ = HR.run(ln, 14, x0, vy + 402 + j * 20, cls='u-ln', fill='#fff', style='--i:%d' % (4 + j))
        vp.append(g)
    cta, cw = SC.run('Contact Us', 20, 0, 0, fill='#fff')
    btn_y = vy + 402 + len(wrap(HR, copy, 14, 520)) * 20 + 22
    vp.append('<g class="u-cta"><rect x="%d" y="%d" width="%s" height="42" rx="21" fill="%s"/>%s</g>'
              % (x0, btn_y, f(cw + 44), CORAL, cta.replace('translate(0 0)', 'translate(%d %d)' % (x0 + 22, btn_y + 28), 1)))
    browser = ('<g class="u-win">%s<g clip-path="url(#u-vp)">%s</g></g>' % (chrome, ''.join(vp)))
    # phone
    PX, PY, PW, PH = 1240, 70, 340, 700
    ph = ['<rect x="%d" y="%d" width="%d" height="%d" rx="46" fill="#1A1C1E" stroke="#2F3336"/>' % (PX, PY, PW, PH)]
    sx, sy, sw, shh = PX + 12, PY + 12, PW - 24, PH - 24
    pv = ['<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (sx, sy, sw, shh, BLUE)]
    pv.append(rainbow('translate(%d %d) scale(.42)' % (sx + sw - 150, sy - 70)))
    pv.append('<g class="u-nav"><circle cx="%d" cy="%d" r="22" fill="#fff"/><path d="M%d %dh20M%d %dh20M%d %dh20" stroke="%s" stroke-width="4" stroke-linecap="round"/></g>'
              % (sx + sw - 38, sy + 38, sx + sw - 48, sy + 31, sx + sw - 48, sy + 38, sx + sw - 48, sy + 45, CYAN))
    px0 = sx + 18
    tags, tx = '', px0
    for i, word in enumerate(['esthetic', 'prostho', 'ortho']):
        g, w = HB.run(word, 17, tx, sy + 140, fill='#fff')
        tags += g; tx += w
        if i < 2:
            tags += '<circle cx="%s" cy="%d" r="7" fill="#fff"/>' % (f(tx + 11), sy + 134); tx += 22
    pv.append('<g class="u-ln" style="--i:0">%s</g>' % tags)
    for i, ln in enumerate(['Welcome 2026', 'With a Smile']):
        g, _ = SC.run(ln, 40, px0, sy + 192 + i * 42, cls='u-ln', fill=SUN, style='--i:%d' % (i + 1))
        pv.append(g)
    for j, ln in enumerate(['Affordable Dental Clinic in Quezon', 'City']):
        g, _ = HB.run(ln, 17, px0, sy + 262 + j * 19, cls='u-ln', fill=SUN, style='--i:3')
        pv.append(g)
    plines = wrap(HR, copy, 11.5, sw - 36)
    for j, ln in enumerate(plines):
        g, _ = HR.run(ln, 11.5, px0, sy + 312 + j * 17, cls='u-ln', fill='#fff', style='--i:%d' % (4 + j))
        pv.append(g)
    cta2, cw2 = SC.run('Contact Us', 17, 0, 0, fill='#fff')
    by2 = sy + 312 + len(plines) * 17 + 16
    pv.append('<g class="u-cta"><rect x="%d" y="%d" width="%s" height="38" rx="19" fill="%s"/>%s</g>'
              % (px0, by2, f(cw2 + 36), CORAL, cta2.replace('translate(0 0)', 'translate(%d %d)' % (px0 + 18, by2 + 25), 1)))
    phone = '<g class="u-win u-win2">%s<g clip-path="url(#u-pv)">%s</g></g>' % (''.join(ph), ''.join(pv))
    clips = ('<defs><clipPath id="u-vp"><rect x="%d" y="%d" width="%d" height="%d" rx="0"/></clipPath>'
             '<clipPath id="u-pv"><rect x="%d" y="%d" width="%d" height="%d" rx="36"/></clipPath></defs>' % (vx + 1, vy, vw - 2, vh - 1, sx, sy, sw, shh))
    return svg('site', (1580, 790), 'The umbrelladentalclinic.com homepage hero redrawn in vector on a desktop browser and a phone: Welcome 2026 With a Smile in yellow on Umbrella Blue, the rainbow arcing down the right, the green menu and a Contact Us button.',
               clips + browser + phone)


# ---------- write ----------
def main():
    blocks = {'cover': cover(), 'lockups': lockups(), 'pairs': pairings(), 'clear': clearspace()}
    lay_svg, (W, H, m, fs) = layout()
    blocks['layout'] = lay_svg
    blocks['readout'] = ('<span class="u-fname">Post</span> <span class="data u-dim">%d × %d</span> · margin <span class="data u-m">%s</span> · headline <span class="data u-fs">%d</span>'
                         % (W, H, f(m), fs))
    blocks['type'] = typescale()
    blocks['palette'] = palette()
    blocks['site'] = site()
    defs = mark_defs() + SC.defs() + HB.defs() + HR.defs()
    blocks['defs'] = '<svg class="u-defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>%s</defs></svg>' % defs
    page = open(PAGE).read()
    for k, v in blocks.items():
        pat = re.compile(r'<!--svg:%s-->.*?<!--/svg:%s-->' % (k, k), re.S)
        if not pat.search(page):
            raise SystemExit('marker <!--svg:%s--> not found in the page' % k)
        page = pat.sub(lambda _: '<!--svg:%s-->%s<!--/svg:%s-->' % (k, v, k), page)
    open(PAGE, 'w').write(page)
    total = sum(len(v) for v in blocks.values())
    print('wrote %d SVG blocks, %d KB inline' % (len(blocks), total // 1024))


if __name__ == '__main__':
    main()
