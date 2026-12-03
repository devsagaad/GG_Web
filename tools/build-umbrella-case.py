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


LK_MONO = re.findall(r'<path d="([^"]*)"', open(os.path.join(ART, 'umbrella-lockup-mono.svg')).read())
LK_MONO_EO = ['fill-rule="evenodd"' in t for t in re.findall(r'<path [^>]*>', open(os.path.join(ART, 'umbrella-lockup-mono.svg')).read())]   # the band is an even-odd hole   # the official one-colour lockup: 0-6 mark, 7-11 name
assert len(LK_MONO) == 12, 'mono lockup changed: %d paths' % len(LK_MONO)
MONO_K = 582.818 / 538.0                       # mono file -> colour lockup size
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
    mp = lambda i: '<path d="%s"%s/>' % (LK_MONO[i], ' fill-rule="evenodd"' if LK_MONO_EO[i] else '')
    out.append('<g id="u-mk-mono">%s</g>' % ''.join(mp(i) for i in range(0, 7)))
    out.append('<g id="u-lk-mono">%s</g>' % ''.join(mp(i) for i in range(len(LK_MONO))))
    out.append('<g id="u-word">%s</g>' % ''.join('<path d="%s"/>' % d(i) for i in range(0, 8)))
    out.append('<g id="u-sub">%s</g>' % ''.join('<path d="%s"/>' % d(i) for i in range(8, 20)))
    return ''.join(out)


def mark(fill, gap=None, tr='', cls=''):
    """The official one-colour logomark (from the mono lockup in the
    guidelines), at the colour mark's size. The rainbow band is cut out,
    so the background shows through it."""
    a = ' class="%s"' % cls if cls else ''
    t = ' transform="%s"' % tr if tr else ''
    return '<g%s%s><g transform="scale(%.5f)"><use href="#u-mk-mono" fill="%s"/></g></g>' % (a, t, MONO_K, fill)


def lockup_mono(fill, gap, tr):
    return '<g transform="%s"><g transform="scale(%.5f)"><use href="#u-lk-mono" fill="%s"/></g></g>' % (tr, MONO_K, fill)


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



# ---------- blueprint: construction lines that run through every scene ----------
def _steps(a, b, step):
    v = a + step
    while v < b - 0.5:
        yield v
        v += step


def grid(x, y, w, h, ink='currentColor', step=40, major=200, o1=0.07, o2=0.14):
    mn = ''.join('M%s %sV%s' % (f(v), f(y), f(y + h)) for v in _steps(x, x + w, step)) + ''.join('M%s %sH%s' % (f(x), f(v), f(x + w)) for v in _steps(y, y + h, step))
    mj = ''.join('M%s %sV%s' % (f(v), f(y), f(y + h)) for v in _steps(x, x + w, major)) + ''.join('M%s %sH%s' % (f(x), f(v), f(x + w)) for v in _steps(y, y + h, major))
    return ('<g class="u-grid" fill="none" stroke="%s" stroke-width="1"><path stroke-opacity="%s" d="%s"/><path stroke-opacity="%s" d="%s"/></g>'
            % (ink, o1, mn, o2, mj))


def note(x, y, text, ink='currentColor', fs=14, anchor='start'):
    return ('<text class="u-bpt" x="%s" y="%s" font-size="%s" fill="%s" fill-opacity=".72"%s>%s</text>'
            % (f(x), f(y), fs, ink, '' if anchor == 'start' else ' text-anchor="%s"' % anchor, text))


def dim(x1, y1, x2, y2, label, ink='currentColor', fs=14, side=1):
    """A dimension line with end ticks and its measurement."""
    if abs(y1 - y2) < 0.01:
        d = 'M%s %sH%s M%s %sv14 M%s %sv14' % (f(x1), f(y1), f(x2), f(x1), f(y1 - 7), f(x2), f(y1 - 7))
        t = note((x1 + x2) / 2, y1 - 10 if side > 0 else y1 + fs + 8, label, ink, fs, 'middle')
    else:
        d = 'M%s %sV%s M%s %sh14 M%s %sh14' % (f(x1), f(y1), f(y2), f(x1 - 7), f(y1), f(x1 - 7), f(y2))
        t = note(x1 + 12 * side, (y1 + y2) / 2 + fs / 3, label, ink, fs, 'start' if side > 0 else 'end')
    return '<g class="u-bp-d"><path d="%s" fill="none" stroke="%s" stroke-opacity=".55" stroke-width="1.2"/>%s</g>' % (d, ink, t)


def cross(x, y, ink='currentColor'):
    return '<path class="u-bp-d" d="M%s %sh16M%s %sv16" stroke="%s" stroke-opacity=".6" stroke-width="1.2" fill="none"/>' % (f(x - 8), f(y), f(x), f(y - 8), ink)


# ---------- 1. cover ----------
def cover():
    """The logo's rainbow over the teeth, placed where the logo has it.

    The white arches are teeth, and they are the logo's canopy edge: the
    canopy's scallop points (ribs) sit at 13, 29, 50, 70 and 87 percent of
    its width, the teeth dips at 12, 28, 50, 72 and 88 percent. In the logo
    the rainbow starts at the top of the canopy and fills the section
    between the 4th and 5th rib. So the cover uses the logo's own stripe
    paths, scaled so those ribs land on the 4th and 5th dips (1150 and 1410)
    and the stripes start at the top, as in the logo. The teeth are shown
    whole and stay in front.

    The blueprint marks the ribs on the dips and measures the stripes in
    logo units."""
    W, H = 1600, 900
    ink = '#fff'
    k = (1410 - 1150) / (504 - 408)                 # logo units -> cover, rib to rib
    tx = 1150 - 408 * k
    cty = H - 567 * 0.8333                          # the cloud edge, whole, on the bottom edge
    dip_y = cty + 495 * 0.8333
    ty = dip_y - 300 * k                            # the logo's rib points sit at y = 300
    X = lambda x: tx + x * k
    Y = lambda y: ty + y * k
    dips = [190, 450, 800, 1150, 1410]
    bp = [grid(0, 0, W, H, ink, o1=0.06, o2=0.12)]
    x0, x1, y0, y1 = X(291.3), X(503.8), Y(0), Y(299.7)
    bp.append('<g class="u-lines" stroke="%s" stroke-opacity=".4" stroke-width="1" fill="none">'
              '<rect class="u-bp" pathLength="1" x="%s" y="%s" width="%s" height="%s"/>'
              '<path class="u-bp" pathLength="1" d="M%s 0V%d"/><path class="u-bp" pathLength="1" d="M0 %sH%d"/></g>'
              % (ink, f(x0), f(y0), f(x1 - x0), f(y1 - y0), f(x0), H, f(dip_y), W))
    bp.append(dim(x0, y0 + 30, x1, y0 + 30, 'STRIPES 213', ink, 16, -1))
    bp.append(dim(x1 + 26, y0, x1 + 26, y1, '300', ink, 16))
    bp.append(note(x0 - 14, y0 + 22, 'APEX', ink, 16, 'end'))
    for i, x in enumerate(dips):
        bp.append(cross(x, dip_y, ink))
        bp.append(note(x, dip_y + 34, 'RIB %d' % (i + 1), '#0F7AB5', 16, 'middle'))
    bp.append(dim(190, cty - 18, 450, cty - 18, 'CROWN 260', ink, 16))
    bp += [cross(x, y) for x, y in ((200, 198), (1400, 198), (200, 398))]
    bp.append(note(60, 36, 'UMBRELLA / COVER ART', ink, 16))
    bp.append(note(W - 60, 36, '%d \u00d7 %d' % (W, H), ink, 16, 'end'))
    stripes = ''.join('<path class="u-st" style="--i:%d" d="%s" fill="%s"/>' % (n, LK[i][0], c)
                      for i, c, n in ((22, YEL, 2), (23, CYAN, 0), (24, CORAL, 1)))
    body = ('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BLUE) + ''.join(bp[:2]) +
            '<g transform="translate(%s %s) scale(%.4f)">%s</g>' % (f(tx), f(ty), k, stripes) + ''.join(bp[2:]) +
            '<g class="u-cloud"><g transform="translate(0 %s) scale(.8333)"><path d="%s" fill="#fff"/><rect y="495" width="1920" height="72" fill="#fff"/></g></g>' % (f(cty), CLOUD_D))
    return svg('cover', (W, H), 'Umbrella Dental Clinic brand artwork: the rainbow from the logo, starting at the top and sweeping down to the right, ending in a row of white arches shaped like teeth, on Umbrella Blue over faint blueprint lines.', body)


# ---------- 2. the lockup, allowed ----------
def lockups():
    k = 380 / LW
    tx, ty = 295 - LW * k / 2, 365 - LH * k / 2
    lw, lh = LW * k, LH * k
    left = (grid(24, 24, 542, 683, BLUE, o1=0.07, o2=0.13) + dim(tx, ty + lh + 30, tx + lw, ty + lh + 30, '583', BLUE, 22, -1) +
            dim(tx - 30, ty, tx - 30, ty + lh, '523', BLUE, 22, -1) + note(44, 62, 'COLOUR / LIGHT', BLUE, 22))
    right = (grid(634, 24, 542, 683, WHITE, o1=0.07, o2=0.13) + cross(610 + 295, 365, WHITE) +
             '<path class="u-bp-d" d="M905 40V691M634 365H1176" stroke="#fff" stroke-opacity=".25" stroke-dasharray="4 6" fill="none"/>' +
             note(654, 62, 'WHITE / BLUE', WHITE, 22))
    body = ('<rect width="590" height="731" rx="24" fill="%s"/>' % PANEL + left +
            '<rect class="u-pan" x="610" width="590" height="731" rx="24" fill="%s"/>' % BLUE +
            lockup_live('translate(%s %s) scale(%s)' % (f(tx), f(ty), '%.4f' % k)) +
            '<g class="u-rev">%s%s</g>' % (right, lockup_mono(WHITE, BLUE, 'translate(%s %s) scale(%s)' % (f(tx + 610), f(ty), '%.4f' % k))))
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
            x, y = c * sx, r * sy + 44
            edge = ' stroke="#D3D9D6"' if bg in (WHITE, '#EBEBEB') else ''
            m = mark(fg, bg, 'translate(%s %s) scale(%.4f)' % (f(x + 91 - MW * k / 2), f(y + 78 - MH * k / 2), k))
            cross = ('<g class="u-x"><circle cx="%s" cy="%s" r="12" fill="%s"/><path d="M%s %sl10 10m0-10l-10 10" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/></g>'
                     % (f(x + 34), f(y + 34), NO, f(x + 29), f(y + 29)))
            out.append('<g class="u-tile" style="--d:%d"><rect x="%s" y="%s" width="%s" height="%s" rx="14" fill="%s"%s/>%s%s</g>'
                       % (r + c, f(x), f(y), f(w), f(h), bg, edge, m, cross))
    head = grid(0, 44, 1200, 731, o1=0.06, o2=0.12) + ''.join(note(c * sx + w / 2, 30, '%02d' % (c + 1), fs=22, anchor='middle') for c in range(6))
    head += dim(0, 820 - 34, w, 820 - 34, '181 \u00d7 168', fs=20, side=-1) + note(1200, 812, '24 PAIRINGS', fs=20, anchor='end')
    out.insert(0, head)
    return svg('pairs', (1200, 830), 'A grid of 24 umbrella symbols in clashing colour pairings, each marked with a red cross, from the guidelines’ colour mismatch page.', ''.join(out))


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
    bpl = (grid(24, 24, W - 48, H - 48, BLUE, o1=0.07, o2=0.13) + dim(bx, by - 18, lx, by - 18, '1C', BLUE, 22) +
           dim(lx, ly + LH + cw + 34, lx + LW, ly + LH + cw + 34, '583 + 2C', BLUE, 22, -1) + note(44, 62, 'CLEAR SPACE', BLUE, 22) +
           cross(W / 2, H / 2, BLUE))
    body = ('<rect width="%d" height="%d" rx="24" fill="%s"/>' % (W, H, PANEL) + bpl +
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
    stage = (grid(0, 0, 1000, 1000, o1=0.06, o2=0.12) + note(28, 40, 'MARGIN = LONGEST SIDE / 25', fs=22) +
             note(28, 978, 'HEADLINE IN STEPS OF 8', fs=22) + ''.join(cross(x, y) for x, y in ((70, 70), (930, 70), (70, 930), (930, 930))))
    body = (stage + '<g class="u-bd" transform="translate(%s %s) scale(%.5f)">' % (f(ox), f(oy), S) +
            '<rect class="u-board" width="%d" height="%d" fill="%s"/>' % (W, H, BLUE) +
            '<rect class="u-mg" x="%s" y="%s" width="%s" height="%s"/>' % (f(m), f(m), f(W - 2 * m), f(H - 2 * m)) + cols + words + '</g>')
    data = ' data-cs-layout data-space="%.4f" data-cap="%.4f" data-lead="%s"' % (SC.em(' '), SC.cap / SC.upm, LEAD)
    return svg('layout', (1000, 1000), 'A Smile More Confidently template on Umbrella Blue, with its margins and three columns marked.', body, data), (W, H, m, fs)


# ---------- 6. type ----------
def typescale():
    x0, out, baselines = 430, [], []
    h = 'Top-rated. High-quality. Affordable.'
    hs, ss, bs = 76, 38, 19
    h1 = wrap(SC, h, hs, 1600 - x0 - 70)
    y = 70 + SC.cap / SC.upm * hs
    rows = []
    for i, ln in enumerate(h1):
        g, _ = SC.run(ln, hs, x0, y, cls='u-ln', fill=BLUE, style='--i:%d' % i)
        out.append(g); rows.append(y); baselines.append(y); y += hs * 0.98
    hy = rows[0]
    y += 22
    g, _ = HB.run('Umbrella Dental Clinic in Quezon City.', ss, x0, y, cls='u-ln', fill='#1E2226', style='--i:%d' % len(h1))
    out.append(g); sy = y; baselines.append(y); y += 96
    body = 'At Umbrella Dental Clinic, quality dental care meets affordability and genuine patient care. With a calm, welcoming environment and a patient-first approach, every visit feels simple and reassuring.'
    by = y
    for j, ln in enumerate(wrap(HR, body, bs, 1600 - x0 - 70)):
        g, _ = HR.run(ln, bs, x0, y, cls='u-ln', fill='#4A5258', style='--i:%d' % (len(h1) + 1 + j))
        out.append(g); baselines.append(y); y += bs * 1.55
    H = y + 50
    bars = ''
    for i, (yy, mult, label, face) in enumerate([(hy, 4, 'Headline', 'Subway Club'), (sy, 2, 'Subhead', 'TG Haido Grotesk Bold'), (by, 1, 'Body', 'TG Haido Grotesk Regular')]):
        bars += ('<g class="u-bar" style="--i:%d"><rect x="70" y="%s" width="%d" height="10" rx="2" fill="%s"/>'
                 '<text x="70" y="%s" class="u-t">×%d %s</text><text x="70" y="%s" class="u-t u-t2">%s</text></g>'
                 % (i, f(yy - 26), 40 * mult, BLUE if i == 0 else ('#1E2226' if i == 1 else '#8A9399'), f(yy - 40), mult, label, f(yy + 8), face))
    guides = grid(24, 24, 1552, H - 48, BLUE, o1=0.05, o2=0.1)
    base = ''.join('M%d %sH1560' % (x0 - 20, f(b)) for b in baselines)
    guides += '<path class="u-bp-d" d="%s" stroke="%s" stroke-opacity=".28" fill="none"/>' % (base, BLUE)
    guides += '<path class="u-bp-d" d="M%d %sH1560" stroke="%s" stroke-opacity=".35" stroke-dasharray="5 6" fill="none"/>' % (x0 - 20, f(hy - SC.cap / SC.upm * hs), BLUE)
    guides += note(1560, hy - SC.cap / SC.upm * hs - 8, 'CAP', BLUE, 16, 'end') + note(1560, hy - 8, 'BASELINE', BLUE, 16, 'end')
    guides += dim(x0 - 20, hy - SC.cap / SC.upm * hs, x0 - 20, hy, '\u00d74', BLUE, 16, -1)
    body_svg = '<rect width="1600" height="%s" rx="24" fill="#fff"/>' % f(H) + guides + bars + ''.join(out)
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
    out = ['<g transform="translate(0 48)">'] + out + ['</g>']
    out.insert(0, dim(0, 22, 1600 - 0, 22, 'CORE: 3 COLOURS, EQUAL WIDTH', fs=16) + cross(0, 22) + cross(1600, 22))
    return svg('palette', (1600, h + 268), 'The palette: Umbrella Blue #0F7AB5, Mint Green #7DDF49 and Pure White as the core, with fourteen main and extended colours below.', ''.join(out))


# ---------- 8. the website, redrawn ----------
def rainbow(tr, cls='u-st'):
    return '<g transform="%s">%s</g>' % (tr, ''.join('<path class="%s" style="--i:%d" d="%s" fill="%s"/>' % (cls, {YEL: 2, CYAN: 0, CORAL: 1}[c.upper()], d, c) for d, c in RAIN))


INK = '#0F3F33'          # the redesign's dark green: borders, offset shadows, ribbon
TEXT = '#1A1F25'
SPARK = 'M12 0c1 7 5 11 12 12-7 1-11 5-12 12-1-7-5-11-12-12 7-1 11-5 12-12z'
BURST = '50,3 57,17 71,8 72,24 88,21 82,36 97,41 85,51 95,64 79,66 83,82 67,79 63,95 50,85 37,95 33,79 17,82 21,66 5,64 15,51 3,41 18,36 12,21 28,24 29,8 43,17'
EXPAND = 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5'
PIN = 'M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z'
PHONE = 'M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z'


def centred(face, text, size, cx, baseline, fill, cls='', style=''):
    w = face.em(text) * size
    g, _ = face.run(text, size, cx - w / 2, baseline, cls=cls, fill=fill, style=style)
    return g, w


def spaced(face, text, size, x, y, fill, track):
    """Letter-spaced caps, as the redesign sets its small labels."""
    out, cx = [], x
    for ch in text:
        if ch != ' ':
            g, _ = face.run(ch, size, cx, y, fill=fill)
            out.append(g)
        cx += face.adv(ch)[1] / face.upm * size + track
    return ''.join(out), cx - x


def sparkle(x, y, size, colour, i=0):
    return ('<g class="u-tw" style="--i:%d"><path transform="translate(%s %s) scale(%.4f)" d="%s" fill="%s"/></g>'
            % (i, f(x), f(y), size / 24, SPARK, colour))


def ring_text(face, text, size, cx, cy, r, fill, length):
    """Glyphs set around a circle, the way the redesign's seal sets its
    textPath: the run is stretched to `length` along the ring."""
    natural = face.em(text) * size
    extra = (length - natural) / max(1, len(text) - 1)
    out, s = [], 0.0
    k = size / face.upm
    for ch in text:
        gn, w = face.adv(ch)
        adv = w * k
        if ch != ' ':
            mid = s + adv / 2
            a = mid / r - math.pi / 2 - math.pi / 2      # start at the left, run clockwise like the path
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            deg = math.degrees(a) + 90
            out.append('<use href="#%s" transform="translate(%s %s) rotate(%s) translate(%s %s) scale(%.4f)" fill="%s"/>'
                       % (face.gid(gn), f(x), f(y), f(deg), f(-adv / 2), f(size * 0.35), k, fill))
        s += adv + extra
    return ''.join(out)


def seal(cx, cy, d, i=0):
    """The round seal: TOP-RATED, HIGH-QUALITY, AFFORDABLE around the mark."""
    sc = d / 128
    ring = ring_text(HB, 'TOP-RATED • HIGH-QUALITY • AFFORDABLE •', 10.5, 64, 64, 48, BLUE, 298)
    mk = 58 / MW
    inner = ('<circle cx="64" cy="64" r="64" fill="#fff"/>' + ring +
             '<g transform="translate(%s %s) scale(%.4f)">%s</g>' % (f(64 - MW * mk / 2), f(64 - MH * mk / 2), mk, mark_color()))
    return ('<g transform="translate(%s %s) scale(%.4f)"><g class="u-seal" style="--i:%d">%s</g></g>'
            % (f(cx - d / 2), f(cy - d / 2), sc, i, inner))


def burst(cx, cy, d, rot=10, lines=('Cocolife', 'accepted!'), fs=14):
    sc = d / 100
    txt = ''
    for j, ln in enumerate(lines):
        g, _ = centred(SC, ln, fs / sc, 50, 50 - (len(lines) - 1) * fs / sc * 0.55 + j * fs / sc * 1.05 + fs / sc * 0.35, '#fff')
        txt += g
    return ('<g transform="translate(%s %s) rotate(%s) scale(%.4f) translate(-50 -50)"><g class="u-pop">'
            '<polygon points="%s" stroke-linejoin="round" stroke-width="3" stroke="%s" fill="%s"/>%s</g></g>'
            % (f(cx), f(cy), rot, sc, BURST, INK, CORAL, txt))


def pill(x, y, w, h, label, bg, fg, border=None, shadow=None, icon=None, cls='u-btn', i=0, fs=18):
    """A redesign button: a full pill, Subway Club label, optional icon,
    border and the hard offset shadow the redesign uses."""
    out = ['<g class="%s" style="--i:%d">' % (cls, i)]
    if shadow:
        out.append('<rect class="u-shadow" x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (f(x + shadow), f(y + shadow), f(w), f(h), f(h / 2), INK))
    out.append('<g class="u-face"><rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"%s/>'
               % (f(x), f(y), f(w), f(h), f(h / 2), bg, ' stroke="%s" stroke-width="3"' % border if border else ''))
    tw = SC.em(label) * fs
    iw = 22 if icon else 0
    lx = x + (w - tw - iw) / 2 + iw
    if icon:
        out.append('<path transform="translate(%s %s) scale(.75)" d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>'
                   % (f(lx - 24), f(y + h / 2 - 9), icon, fg))
    g, _ = SC.run(label, fs, lx, y + h / 2 + fs * 0.34, fill=fg)
    out.append(g + '</g></g>')
    return ''.join(out)


def hero_desktop():
    """The staging redesign's home hero at 1440 wide, in its own coordinates."""
    o = ['<rect width="1440" height="940" fill="%s"/>' % BLUE]
    o.append('<rect width="1440" height="470" fill="url(#u-dots)" opacity=".5"/>')
    o.append('<g class="u-fade" transform="translate(192 %s) scale(%.4f)"><use href="#u-word" fill="#fff"/><use href="#u-sub" fill="#fff"/></g>'
             % (f(15 - 355.5 * 0.2024), 0.2024))
    for x, label in ((686, 'Services'), (780, 'Dr. Mark'), (873, 'Facility'), (953, 'Partners'), (1045, 'Blogs'), (1113, 'Products & merch')):
        g, _ = SC.run(label, 18, x, 38, fill='#fff')
        o.append('<g class="u-fade">%s</g>' % g)
    o.append(rainbow('translate(1009 35) scale(.38)'))
    o.append(sparkle(882, 135, 28, CYAN, 0) + sparkle(1206, 121, 18, SUN, 2))
    # the photo slider, drawn as its frame: photos are left out of the case study
    card = ('<g class="u-card"><g transform="rotate(-2 990 328)">'
            '<rect x="726" y="176" width="528" height="305" rx="22" fill="#fff"/>'
            '<rect x="732" y="182" width="516" height="293" rx="18" fill="#0B5F8E"/>'
            + grid(732, 182, 516, 293, '#fff', step=24, major=120, o1=0.08, o2=0.16) +
            '<path d="M732 182L1248 475M1248 182L732 475" stroke="#fff" stroke-opacity=".18"/>'
            + note(990, 334, 'PHOTO SLIDER · 5 PHOTOS', '#fff', 15, 'middle') +
            '<circle cx="1205" cy="216" r="23" fill="%s" fill-opacity=".6"/>' % TEXT +
            '<path transform="translate(1194.5 205.5) scale(.875)" d="%s" stroke="#fff" stroke-width="2.2" fill="none"/>' % EXPAND +
            ''.join('<circle cx="%d" cy="458" r="4" fill="#fff" fill-opacity="%s"/>' % (966 + 12 * j, '1' if j == 0 else '.45') for j in range(5)) +
            '</g></g>')
    o.append(card)
    o.append(seal(795.5, 195.5, 169, 0))
    o.append(burst(1199.5, 438.5, 125))
    lab, w = spaced(HB, 'ESTHETIC', 13, 192, 100, '#fff', 1.82)
    o.append('<g class="u-ln" style="--i:0">' + lab)
    x = 192 + w + 10
    o.append('<circle cx="%s" cy="95.5" r="3.5" fill="%s"/>' % (f(x), MINT))
    lab, w = spaced(HB, 'PROSTHO', 13, x + 12, 100, '#fff', 1.82)
    o.append(lab)
    x2 = x + 12 + w + 10
    o.append('<circle cx="%s" cy="95.5" r="3.5" fill="%s"/>' % (f(x2), MINT))
    lab, w = spaced(HB, 'ORTHO', 13, x2 + 12, 100, '#fff', 1.82)
    o.append(lab + '</g>')
    for i, ln in enumerate(('Affordable', 'dental clinic in', 'Quezon City')):
        y = 175 + 80 * i
        sh, _ = SC.run(ln, 80, 195, y + 3, fill=INK)
        g, _ = SC.run(ln, 80, 192, y, fill='#fff')
        o.append('<g class="u-ln" style="--i:%d"><g opacity=".55">%s</g>%s</g>' % (i + 1, sh, g))
    g, _ = HR.run('Like visiting a friend who just happens to know teeth.', 18, 192, 384, fill='#fff')
    o.append('<g class="u-ln" style="--i:4">%s</g>' % g)
    lab, w = spaced(HB, 'SMILE AMIDST THE RAIN', 13, 214, 417, '#fff', 1.82)
    o.append('<g class="u-ln" style="--i:5">%s%s%s</g>' % (sparkle(192, 405, 14, '#fff', 3), lab, sparkle(214 + w + 6, 405, 14, '#fff', 4)))
    o.append(pill(192, 439, 144, 50, 'Book a visit', MINT, TEXT, cls='u-btn', i=0))
    o.append(pill(348, 439, 155, 50, 'Our services', '#fff', BLUE, cls='u-btn', i=1))
    o.append('<g class="u-teeth"><g transform="translate(0 513) scale(.75)"><path d="%s" fill="#fff"/><rect y="495" width="1920" height="72" fill="#fff"/></g></g>' % CLOUD_D)
    return ''.join(o)


def hero_phone():
    """The same hero at 375 wide, mobile-first, as staging lays it out."""
    o = ['<rect width="375" height="812" fill="%s"/>' % BLUE, '<rect width="375" height="420" fill="url(#u-dots)" opacity=".5"/>']
    o.append('<g class="u-fade" transform="translate(25 %s) scale(%.4f)"><use href="#u-word" fill="#fff"/><use href="#u-sub" fill="#fff"/></g>' % (f(14 - 355.5 * 0.2), 0.2))
    o.append('<g class="u-fade"><circle cx="325" cy="31" r="24" fill="%s" stroke="%s" stroke-width="3"/>'
             '<path d="M314 23h22M314 31h16M314 39h22" stroke="%s" stroke-width="3" stroke-linecap="round"/></g>' % (CYAN, INK, INK))
    o.append(rainbow('translate(262 62) scale(.21)'))
    o.append(sparkle(176, 84, 24, CYAN, 0) + sparkle(310, 72, 15, SUN, 2))
    card = ('<g class="u-card"><g transform="rotate(-3 188 254)">'
            '<rect x="22" y="167" width="333" height="173" rx="18" fill="#fff"/>'
            '<rect x="27" y="172" width="323" height="163" rx="14" fill="#0B5F8E"/>'
            + grid(27, 172, 323, 163, '#fff', step=20, major=100, o1=0.08, o2=0.16) +
            note(188, 258, 'PHOTO SLIDER', '#fff', 11, 'middle') +
            '<circle cx="318" cy="204" r="18" fill="%s" fill-opacity=".6"/>' % TEXT +
            '<path transform="translate(309.6 195.6) scale(.7)" d="%s" stroke="#fff" stroke-width="2.4" fill="none"/>' % EXPAND +
            '</g></g>')
    o.append(card)
    o.append(seal(75, 151, 106, 1))
    o.append(burst(306, 296, 92, rot=10, fs=12))
    lab, w = spaced(HB, 'ESTHETIC', 13.5, 25, 375, '#fff', 1.9)
    x = 25 + w + 9
    lab2, w2 = spaced(HB, 'PROSTHO', 13.5, x + 11, 375, '#fff', 1.9)
    x2 = x + 11 + w2 + 9
    lab3, _ = spaced(HB, 'ORTHO', 13.5, x2 + 11, 375, '#fff', 1.9)
    o.append('<g class="u-ln" style="--i:0">%s<circle cx="%s" cy="370" r="3.5" fill="%s"/>%s<circle cx="%s" cy="370" r="3.5" fill="%s"/>%s</g>'
             % (lab, f(x), MINT, lab2, f(x2), MINT, lab3))
    for i, ln in enumerate(('Affordable', 'dental clinic in', 'Quezon City')):
        y = 428 + 50 * i
        sh, _ = SC.run(ln, 44, 27, y + 3, fill=INK)
        g, _ = SC.run(ln, 44, 25, y, fill='#fff')
        o.append('<g class="u-ln" style="--i:%d"><g opacity=".7">%s</g>%s</g>' % (i + 1, sh, g))
    for j, ln in enumerate(('Like visiting a friend who just happens to', 'know teeth.')):
        g, _ = HR.run(ln, 17, 25, 562 + 22 * j, fill='#fff')
        o.append('<g class="u-ln" style="--i:4">%s</g>' % g)
    lab, w = spaced(HB, 'SMILE AMIDST THE RAIN', 13.5, 46, 620, '#fff', 1.9)
    o.append('<g class="u-ln" style="--i:5">%s%s%s</g>' % (sparkle(25, 608, 14, '#fff', 3), lab, sparkle(46 + w + 6, 608, 14, '#fff', 4)))
    o.append(pill(25, 644, 157, 48, 'Book a visit', MINT, TEXT, cls='u-btn', i=0))
    o.append(pill(193, 644, 157, 48, 'Our services', '#fff', BLUE, cls='u-btn', i=1))
    o.append('<g class="u-teeth"><g transform="translate(0 700) scale(%.4f)"><path d="%s" fill="#fff"/><rect y="495" width="1920" height="72" fill="#fff"/></g></g>' % (375 / 1920, CLOUD_D))
    return ''.join(o)


def site():
    """The mobile-first redesign on staging, on a desktop browser and a phone."""
    out = ['<defs><pattern id="u-dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.4" fill="#fff" fill-opacity=".22"/></pattern>']
    bw, bar = 1120, 46
    k = bw / 1440
    vh = 940 * k
    out.append('<clipPath id="u-vp"><rect x="0" y="0" width="1440" height="940"/></clipPath>')
    pw, sw = 356, 332
    pk = sw / 375
    sh = 812 * pk
    out.append('<clipPath id="u-pv"><rect width="375" height="812" rx="%s"/></clipPath></defs>' % f(34 / pk))
    H = bar + vh + 120
    out.append(grid(0, 0, 1580, H, o1=0.05, o2=0.1))
    # browser
    tab, _ = HB.run('Affordable Dental Clinic in Quezon City', 13, 62, 29, fill='#E8ECEA')
    url, _ = HR.run('umbrella-dental-clinic.webflow.io/redesign', 13, 352, 29, fill='#C9D0CC')
    out.append('<g class="u-win"><rect width="%d" height="%s" rx="16" fill="#1A1C1E" stroke="#2F3336"/>' % (bw, f(bar + vh)) +
               '<rect x="14" y="9" width="300" height="28" rx="9" fill="#2A2E31"/>' + mark(BLUE, '#2A2E31', 'translate(36 17) scale(.03)') + tab +
               '<rect x="330" y="9" width="520" height="28" rx="14" fill="#2A2E31"/>' + url +
               '<g transform="translate(0 %d) scale(%.5f)"><g clip-path="url(#u-vp)">%s</g></g></g>' % (bar, k, hero_desktop()))
    # phone
    px, py = 1580 - pw, 20
    out.append('<g class="u-win u-win2"><rect x="%d" y="%d" width="%d" height="%s" rx="44" fill="#1A1C1E" stroke="#2F3336"/>' % (px, py, pw, f(sh + 24)) +
               '<g transform="translate(%d %d) scale(%.5f)"><g clip-path="url(#u-pv)">%s</g></g></g>' % (px + 12, py + 12, pk, hero_phone()))
    y = bar + vh + 40
    out.append(dim(0, y, bw, y, 'DESKTOP 1440 × 900, SHOWN AT 1120', fs=16, side=-1))
    out.append(dim(px, y, px + pw, y, 'PHONE 375', fs=16, side=-1))
    out.append(note(0, H - 12, 'STAGING / umbrella-dental-clinic.webflow.io/redesign', fs=16))
    return svg('site', (1580, H), 'The Umbrella Dental Clinic redesign, now in review on staging, redrawn in vector on a desktop browser and a phone: Affordable dental clinic in Quezon City in white on Umbrella Blue, Book a visit and Our services buttons, the round Top-rated, High-quality, Affordable seal, a Cocolife accepted burst, sparkles, the rainbow and the row of white teeth.', ''.join(out))


# ---------- 9. the redesign's UI kit ----------
def kit():
    """Pieces of the redesign, each drawn from its own styles on staging."""
    W, H = 1600, 900
    o = [grid(0, 0, W, H, o1=0.05, o2=0.1)]
    # blue board: the hero's controls
    o.append('<rect x="0" y="0" width="760" height="470" rx="24" fill="%s"/>' % BLUE)
    o.append('<rect x="0" y="0" width="760" height="470" rx="24" fill="url(#u-dots2)" opacity=".5"/>')
    o.append('<defs><pattern id="u-dots2" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.4" fill="#fff" fill-opacity=".22"/></pattern></defs>')
    o.append(note(32, 46, 'HERO CONTROLS', '#fff', 16))
    o.append(pill(32, 90, 190, 64, 'Book a visit', MINT, TEXT, i=0, fs=24))
    o.append(pill(240, 90, 206, 64, 'Our services', '#fff', BLUE, i=1, fs=24))
    o.append('<g class="u-btn" style="--i:2"><circle cx="500" cy="122" r="32" fill="%s" stroke="%s" stroke-width="3"/>'
             '<path d="M485 112h30M485 122h22M485 132h30" stroke="%s" stroke-width="3.5" stroke-linecap="round"/></g>' % (CYAN, INK, INK))
    o.append(seal(140, 320, 190, 0))
    o.append(burst(390, 320, 160, rot=10, fs=20))
    o.append(sparkle(560, 250, 40, CYAN, 0) + sparkle(640, 330, 26, SUN, 1) + sparkle(590, 380, 18, '#fff', 2))
    o.append(dim(32, 178, 222, 178, 'PILL, FULL RADIUS', '#fff', 14, -1))
    # white board: section controls
    o.append('<rect x="790" y="0" width="810" height="470" rx="24" fill="#fff"/>')
    o.append(note(822, 46, 'SECTION CONTROLS', BLUE, 16))
    o.append(pill(822, 90, 190, 60, 'All services', BLUE, '#fff', i=3, fs=22))
    o.append(pill(1030, 90, 240, 60, 'Directions', INK, '#fff', icon=PIN, i=4, fs=22))
    o.append(pill(1288, 90, 240, 60, 'Call', '#fff', BLUE, border=INK, icon=PHONE, i=5, fs=22))
    o.append(pill(822, 190, 200, 64, 'Message us', CORAL, TEXT, border=INK, shadow=5, cls='u-btn u-press', i=6, fs=24))
    o.append(pill(1046, 194, 130, 56, 'About it', INK, '#fff', i=7, fs=22))
    # pager: 1 / 8, then the arrow is pressed and it reads 2 / 8
    one, _ = centred(SC, '1 / 8', 26, 1330, 232, TEXT, cls='u-p1')
    two, _ = centred(SC, '2 / 8', 26, 1330, 232, TEXT, cls='u-p2')
    o.append('<g class="u-btn u-pager" style="--i:8"><circle cx="1240" cy="222" r="26" fill="#fff" stroke="#C9D0CC" stroke-width="3"/>'
             '<path d="M1244 212l-10 10 10 10" stroke="#C9D0CC" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
             '%s%s<g class="u-next"><circle cx="1420" cy="222" r="26" fill="#fff" stroke="%s" stroke-width="3"/>'
             '<path d="M1416 212l10 10-10 10" stroke="%s" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g></g>'
             % (one, two, INK, INK))
    # service card shell
    o.append('<g class="u-btn" style="--i:9"><rect x="827" y="305" width="420" height="140" rx="24" fill="%s"/>'
             '<rect x="822" y="300" width="420" height="140" rx="24" fill="#fff" stroke="%s" stroke-width="3"/>'
             '<rect x="840" y="318" width="120" height="104" rx="14" fill="#EAF4FA" stroke="%s" stroke-opacity=".4" stroke-dasharray="5 5"/>'
             % (INK, INK, BLUE) + note(900, 375, 'PHOTO', BLUE, 13, 'middle'))
    g, _ = SC.run('Braces', 28, 980, 352, fill=TEXT)
    o.append(g)
    for j, ln in enumerate(('Metal and ceramic braces to', 'straighten teeth and correct', 'your bite.')):
        g, _ = HR.run(ln, 15, 980, 380 + 19 * j, fill='#4A5258')
        o.append(g)
    o.append('</g>')
    o.append(dim(1262, 300, 1262, 440, 'BORDER 3, SHADOW 5', BLUE, 14))
    # rainbow divider bar
    o.append('<g class="u-bar2">' + ''.join('<rect class="u-band" style="--i:%d" x="0" y="%d" width="%d" height="14" fill="%s"/>' % (j, 520 + 14 * j, W, c)
                                       for j, c in enumerate((CYAN, CORAL, YEL))) + '</g>')
    o.append(note(0, 506, 'RAINBOW DIVIDER', fs=16))
    # the tagline ribbon, tilted, moving the way it does on staging
    words = ['SMILE AMIDST THE RAIN', 'TOP-RATED', 'HIGH-QUALITY', 'AFFORDABLE']
    run, x = [], 0.0
    for rep in range(3):
        for wd in words:
            g, w = SC.run(wd, 26, x, 0, fill='#fff')
            run.append(g)
            x += w + 18
            run.append(sparkle(x, -20, 22, SUN if wd == 'AFFORDABLE' else '#fff', 0).replace('class="u-tw"', 'class="u-st-k"'))
            x += 22 + 18
    span = x / 3
    o.append('<g transform="translate(0 680) rotate(-2.2 800 0)"><rect x="-60" y="-34" width="%d" height="68" fill="%s"/>'
             '<clipPath id="u-rib"><rect x="-60" y="-34" width="%d" height="68"/></clipPath><g clip-path="url(#u-rib)">'
             '<g transform="translate(0 10)"><g class="u-ribbon" style="--span:%spx">%s</g></g></g></g>' % (W + 120, INK, W + 120, f(span), ''.join(run)))
    o.append(note(0, 790, 'TAGLINE RIBBON: THE CLINIC’S OWN LINES, MOVING AS ON STAGING', fs=16))
    o.append(dim(0, 840, 760, 840, 'BLUE: HERO', fs=14, side=-1) + dim(790, 840, W, 840, 'WHITE: SECTIONS', fs=14, side=-1))
    return svg('kit', (W, H), 'Interface pieces from the Umbrella Dental Clinic redesign: Book a visit, Our services, All services, Directions, Call, Message us with its hard offset shadow, About it and a 1 of 8 pager; the round seal, the Cocolife accepted burst and sparkles; a service card for Braces; the rainbow divider; and the dark green tagline ribbon.', ''.join(o))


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
    blocks['kit'] = kit()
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
