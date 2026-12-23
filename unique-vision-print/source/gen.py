"""Unique Vision print artwork generator. All units are inches. Text is outlined to paths."""
import io, re, glob, os, sys
import uharfbuzz as hb
from scene import Scene
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from svgelements import SVG, Path, Shape

NAVY, DEEP, ROYAL, GOLD, AMBER = "#0B2A6B", "#061A47", "#0B52B0", "#F5B300", "#C98A06"
NEET, JEE, SENIOR, FOUND, SKY, INK, WHITE = "#1B7F43", "#B80B26", "#5B1A82", "#0A5CB5", "#E8EFFB", "#0A1633", "#FFFFFF"

def _find(pat):
    return glob.glob(f"fonts/*/package/files/{pat}")[0]
FONTS = {}
def font(key):
    if key not in FONTS:
        fam, w = key.rsplit("-", 1)
        pat = {"m": f"montserrat-latin-{w}-normal.woff", "n": f"nunito-sans-latin-{w}-normal.woff",
               "p": f"playfair-display-latin-{w}-italic.woff"}[fam]
        tt = TTFont(_find(pat)); tt.flavor = None
        buf = io.BytesIO(); tt.save(buf)
        hbf = hb.Font(hb.Face(buf.getvalue()))
        FONTS[key] = (tt, hbf, tt.getGlyphSet(), tt["head"].unitsPerEm, tt["OS/2"].sCapHeight)
    return FONTS[key]

def shape(s, key, track=0.0):
    tt, hbf, gs, upem, cap = font(key)
    b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(hbf, b)
    order, x, out = tt.getGlyphOrder(), 0, []
    for i, p in zip(b.glyph_infos, b.glyph_positions):
        out.append((order[i.codepoint], x + p.x_offset, p.y_offset))
        x += p.x_advance + track * upem
    return out, x - (track * upem if out else 0)

def text(s, x, y, cap, fill, key="m-800", anchor="start", track=0.0, maxw=None):
    """y = baseline, cap = capital height in inches."""
    tt, hbf, gs, upem, capu = font(key)
    glyphs, adv = shape(s, key, track)
    k = cap / capu
    if maxw and adv * k > maxw: k = maxw / adv
    w = adv * k
    x0 = x - (w / 2 if anchor == "middle" else w if anchor == "end" else 0)
    d = []
    for name, gx, gy in glyphs:
        pen = SVGPathPen(gs); gs[name].draw(pen)
        c = pen.getCommands()
        if c: d.append(f'<path transform="translate({x0+gx*k:.4f},{y-gy*k:.4f}) scale({k:.6f},{-k:.6f})" d="{c}"/>')
    return f'<g fill="{fill}">{"".join(d)}</g>'

def rect(x, y, w, h, fill, r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'

def pill(cx, y, w, h, label, fill, fg=WHITE, key="m-800", cap=None, r=None):
    cap = cap or h * 0.40
    return rect(cx - w/2, y, w, h, fill, h*0.18 if r is None else r) + text(label, cx, y + h/2 + cap/2, cap, fg, key, "middle", maxw=w*0.86)

# ---- logo artwork (approved vector files, cropped into monogram / wordmark) ----
def load_logo(path):
    src = open(path).read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', src).group(1).split()]
    inner = src[src.index(">", src.index("<svg")) + 1: src.rindex("</svg>")]
    inner = re.sub(r"<title>.*?</title>", "", inner)
    return inner, vb, path
LOGO = {n: load_logo(f"logos/{f}.svg") for n, f in (("color", "logo-h-color"), ("rev", "logo-h-rev"))}

def boxes(path):
    out = []
    for e in SVG.parse(path, reify=True).elements():
        if isinstance(e, Shape):
            bb = Path(e).bbox()
            if bb: out.append(bb)
    return out

def union(bs):
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))

PARTS = {}
for n, (inner, vb, path) in LOGO.items():
    bs = boxes(path)
    mono = union([b for b in bs if (b[0]+b[2])/2 < 900])
    word = union([b for b in bs if (b[0]+b[2])/2 >= 900])
    PARTS[n] = {"full": union(bs), "mono": mono, "word": word}

_uid = [0]
def logo(kind, variant, x, y, w=None, h=None, anchor="start"):
    """Place approved logo art. Returns (svg, width, height)."""
    inner, vb, _ = LOGO[variant]
    bx0, by0, bx1, by1 = PARTS[variant][kind]
    bw, bh = bx1 - bx0, by1 - by0
    k = w / bw if w else h / bh
    if w and h: k = min(w / bw, h / bh)
    W, H = bw * k, bh * k
    if anchor == "middle": x -= W / 2
    _uid[0] += 1; u = f"l{_uid[0]}_"
    body = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{u}{m.group(1)}"', inner)
    body = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{u}{m.group(1)})', body)
    return (f'<svg x="{x:.4f}" y="{y:.4f}" width="{W:.4f}" height="{H:.4f}" viewBox="{bx0} {by0} {bw} {bh}" overflow="hidden">{body}</svg>', W, H)

def stacked(variant, cx, y, w):
    """Monogram above wordmark, as in the primary logo."""
    m, mw, mh = logo("mono", variant, cx, y, w=w*0.62, anchor="middle")
    t, tw, th = logo("word", variant, cx, y + mh + w*0.05, w=w, anchor="middle")
    return m + t, mh + w*0.05 + th

def page(W, H, body):
    """Transparent page: the photographic scene sits underneath (see scene.py)."""
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}in" height="{H}in" viewBox="0 0 {W} {H}"><!--SCENE-->{body}</svg>'
AU = GOLD
ADDR = "Malik Market, Channi Rama, Near Wave Mall, Jammu"
PH = ["9797710709", "9697243423", "9018267786"]

# ---- line icons on a 24 x 24 grid (brand: 2px stroke, round caps) ----
ICONS = {
 "steth": '<path d="M5 3H4v6a5 5 0 0 0 10 0V3h-1"/><path d="M9 14v2a5 5 0 0 0 10 0v-2"/><circle cx="19" cy="11.5" r="2.5"/>',
 "gear": '<circle cx="12" cy="12" r="3"/><path d="M10.3 2h3.4l.5 2.7 1.7.7 2.3-1.6 2.4 2.4-1.6 2.3.7 1.7 2.3.5v3.4l-2.3.5-.7 1.7 1.6 2.3-2.4 2.4-2.3-1.6-1.7.7-.5 2.3h-3.4l-.5-2.3-1.7-.7-2.3 1.6-2.4-2.4 1.6-2.3-.7-1.7-2.3-.5v-3.4l2.3-.5.7-1.7-1.6-2.3 2.4-2.4 2.3 1.6 1.7-.7z"/>',
 "cap": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11.5V17c3.5 2.6 8.500 2.6 12 0v-5.500"/><path d="M22 9v6"/>',
 "book": '<path d="M12 6C9.500 4 6 3.500 3 4.500v14c3-1 6.500-.5 9 1.500 2.500-2 6-2.500 9-1.500v-14c-3-1-6.500-.5-9 1.500z"/><path d="M12 6v14"/>',
 "phone": '<path d="M5 3h4l2 5-2.500 1.500a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2C10.700 21 3 13.300 3 5a2 2 0 0 1 2-2z"/>',
 "pin": '<path d="M12 22s7-6.200 7-12a7 7 0 0 0-14 0c0 5.800 7 12 7 12z"/><circle cx="12" cy="10" r="2.500"/>',
}
def icon(name, cx, cy, size, color, sw=2.0):
    k = size / 24
    return f'<g transform="translate({cx-size/2:.4f},{cy-size/2:.4f}) scale({k:.6f})" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>'

def disc(name, cx, cy, r, ring, ink):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{ring}"/>' + icon(name, cx, cy, r*1.25, ink)

def poly(pts, fill):
    return f'<polygon fill="{fill}" points="' + " ".join(f"{a:.3f},{b:.3f}" for a, b in pts) + '"/>'

def rule(x1, x2, y, t, col=GOLD):
    return rect(x1, y - t/2, x2 - x1, t, col, t/2)

def flanked(label, cx, y, cap, fill, key="p-600", arm=6, col=GOLD, track=0.0):
    """Label between two hairlines that end in a gold dot, as beside TUTORIAL in the logo."""
    tt, hbf, gs, upem, capu = font(key)
    w = shape(label, key, track)[1] * cap / capu
    out = text(label, cx, y, cap, fill, key, "middle", track)
    my, g, t = y - cap*.45, cap*.8, cap*.09
    for sgn in (-1, 1):
        a = cx + sgn*(w/2 + g); b = a + sgn*arm
        out += rule(min(a, b), max(a, b), my, t, col) + f'<circle cx="{b}" cy="{my}" r="{cap*.17}" fill="{col}"/>'
    return out

def rising(x, y, w, h, t, fill=AU):
    """The brand's V-arrow device: a tick that sweeps up and to the right. (x, y) = lower-left of its box."""
    p0, p1, p2 = (x, y - h*.34), (x + w*.24, y), (x + w, y - h)
    import math
    def off(a, b, d):
        dx, dy = b[0]-a[0], b[1]-a[1]; n = math.hypot(dx, dy)
        return (-dy/n*d, dx/n*d)
    ux, uy = p2[0]-p1[0], p2[1]-p1[1]; n = math.hypot(ux, uy); ux, uy = ux/n, uy/n
    nx, ny = -uy, ux
    base = (p2[0]-ux*t*2.6, p2[1]-uy*t*2.6)
    pts = [(p0[0], p0[1]-t*.15), (p1[0], p1[1]-t*1.15), (base[0]-nx*t*.5, base[1]-ny*t*.5),
           (base[0]-nx*t*1.35, base[1]-ny*t*1.35), p2, (base[0]+nx*t*1.35, base[1]+ny*t*1.35),
           (base[0]+nx*t*.5, base[1]+ny*t*.5), (p1[0]+t*.12, p1[1]+t*.1), (p1[0]-t*.55, p1[1])]
    return poly(pts, fill)

PROG = [("NEET", "Medical entrance", "steth", NEET), ("JEE", "Engineering entrance", "gear", JEE),
        ("11th & 12th", "All streams", "cap", SENIOR), ("1st to 10th", "All subjects", "book", FOUND)]

def card_row(x, y, w, h, big, small, ic, col, bigcap=None):
    """Horizontal programme card: white icon disc, two lines."""
    r = h*.36
    out = rect(x, y, w, h, col, h*.18) + disc(ic, x + h*.56, y + h/2, r, WHITE, col)
    tx = x + h*1.12; mw = w - h*1.3
    out += text(big, tx, y + h*.54, bigcap or h*.39, WHITE, "m-900", maxw=mw)
    out += text(small, tx, y + h*.84, h*.2, WHITE, "n-800", maxw=mw)
    return out


def arrow_pts(x, y, w, h, t):
    import re as _r
    return [tuple(map(float, p.split(","))) for p in _r.search('points="([^"]+)"', rising(x, y, w, h, t)).group(1).split()]

def shaft(x0, y0, x1, y1, t):
    """Clean rising arrow (the V-arrow's long stroke) from (x0, y0) to its tip."""
    import math
    dx, dy = x1-x0, y1-y0; n = math.hypot(dx, dy); u, v = dx/n, dy/n; p, q = -v, u
    bx, by = x1-u*t*2.5, y1-v*t*2.5
    return [(x0, y0), (bx-p*t*.5, by-q*t*.5), (bx-p*t*1.4, by-q*t*1.4), (x1, y1), (bx+p*t*1.4, by+q*t*1.4), (bx+p*t*.5, by+q*t*.5), (x0+p*t*.5, y0+q*t*.5)]

def slab(x, y, w, h, col, lean=.19):
    d = h*lean
    return poly([(x+d, y), (x+w+d, y), (x+w, y+h), (x, y+h)], col)

def course(x, y, w, h, big, small, ic, col, cap):
    """Programme tile: slanted colour plane, white icon disc, two lines, gold base line."""
    out = slab(x, y, w, h, col) + slab(x, y+h-.32, w, .32, GOLD)
    r = h*.33; out += disc(ic, x+h*.68, y+h*.48, r, WHITE, col)
    tx = x+h*1.16; mw = w-h*1.2
    return out + text(big, tx, y+h*.52, cap, WHITE, "m-900", maxw=mw) + text(small, tx, y+h*.8, cap*.5, WHITE, "n-800", maxw=mw)

def phones(x0, x1, y, cap, fill, bar):
    """The three numbers in a row, evenly spaced between x0 and x1, with slim dividers."""
    w = (x1-x0)/3; out = ""
    for i, n in enumerate(PH):
        out += text(n, x0+w*(i+.5), y, cap, fill, "m-900", "middle", maxw=w*.88)
        if i: out += slab(x0+w*i-.1-cap*.1, y-cap*1.12, .2, cap*1.24, bar)
    return out

# ---------------- 1. Front board 144 x 47 in ----------------
def board_bg(p):
    s = Scene(144, 47, p, "#0A2A70", "#061A47").glow(119, 17, 42, 30, "#2C7BE8", .98).glow(40, 6, 60, 26, "#124199", .7).vignette(.55).start()
    s.hexes(119, 17, 46, 3.1, "#BFD9FF", .34)
    s.slant(86, 16, "#4E95F5", .0, .17, 0, 34).slant(131, 14, "#4E95F5", .24, .0, 0, 34).slant(70, 7, "#4E95F5", .10, .0, 0, 34)
    s.ring(119, 19, 16.6, .45, GOLD, 1).ring(119, 19, 18, .14, "#9CC4FF", .55)
    return s.art("hero", 119, 17.2, 37)
def board():
    W, H = 144, 47
    b, lw, lh = logo("full", "rev", 4.5, 2.4, w=88)
    b += flanked("Since 1994", 62, 2.4+lh+5.4, 3.0, GOLD, arm=16)
    b += rect(0, 34, W, 13, DEEP) + rect(0, 33.7, W, .5, GOLD) + rect(0, 34.2, 6, 7.08, NEET) + rect(0, 41.28, 6, .32, GOLD)
    x = -.6
    for big, small, ic, col in PROG:
        b += course(x, 34.2, 36.4 if x < 100 else 44, 7.4, big, small, ic, col, 2.55); x += 36.4
    b += disc("pin", 4.9, 44.3, 1.4, GOLD, DEEP) + text(ADDR, 7.3, 45.05, 1.6, WHITE, "n-800", maxw=54)
    b += slab(63.5, 41.6, 90, 5.4, GOLD) + disc("phone", 68.6, 44.3, 1.75, DEEP, GOLD) + phones(71.5, 143, 45.4, 2.3, DEEP, NAVY)
    return page(W, H, b)

# ---------------- 2. Stairs banner 60 x 120 in (chairs hide everything below about y = 100) ----------------
def stairs_bg(p):
    s = Scene(60, 120, p, "#0A2A70", "#04133A").glow(30, 43, 36, 28, "#2C7BE8", .98).glow(30, 0, 50, 18, "#124199", .6).vignette(.45).start()
    s.hexes(30, 43, 40, 3.0, "#BFD9FF", .32)
    s.slant(-6, 8, "#4E95F5", .20, .0, 24, 60).slant(50, 9, "#4E95F5", .0, .22, 24, 60)
    s.ring(30, 45, 15.6, .5, GOLD, 1).ring(30, 45, 17, .16, "#9CC4FF", .55)
    s.art("hero", 30, 43.1, 33.5)
    return s.poly(arrow_pts(6, 118.5, 48, 15, 2.6), "#2C6FD6", .42)
def stairs():
    W, H, c = 60, 120, 30
    b, hh = stacked("rev", c, 2.6, 30)
    b += flanked("Since 1994", c, 26.6, 1.9, GOLD, arm=6)
    for k, (big, small, ic, col) in enumerate(PROG):
        b += course(1.6 + 28.4*(k % 2), 58.4 + 8.7*(k//2), 27.0, 8.0, big, small, ic, col, 2.45)
    y = 76.3
    b += poly([(0, y+1), (W, y), (W, y+6.8), (0, y+7.8)], GOLD)
    b += text("SPECIAL BATCHES", c, y+3.8, 2.1, DEEP, "m-900", "middle", maxw=50) + text("FOR VALLEY STUDENTS", c, y+6.65, 1.6, DEEP, "m-800", "middle", maxw=50)
    b += disc("phone", 10.2, 91.0, 3.3, GOLD, DEEP) + slab(16.2, 85.9, .45, 10.3, GOLD)
    for i, n in enumerate(PH): b += text(n, 36.4, 88.6 + 3.85*i, 3.0, GOLD if i == 0 else WHITE, "m-900", "middle", maxw=34)
    b += disc("pin", 5.6, 98.9, 1.15, GOLD, DEEP) + text(ADDR, 7.6, 99.55, 1.35, WHITE, "n-800", maxw=48)
    return page(W, H, b)

# ---------------- 3. Indoor 96 x 60 in ----------------
def indoor_bg(p):
    s = Scene(96, 60, p, "#FFFFFF", "#DCE8FB").glow(20, 8, 40, 24, "#FFFFFF", .9).start()
    s.hexes(4, 48, 34, 2.6, "#0B52B0", .16)
    s.poly([(55, 0), (56.2, 0), (46.2, 52), (45, 52)], GOLD, 1)
    l = Scene(96, 60, p, "#0A2A70", "#061A47").glow(74, 23, 26, 26, "#2C7BE8", .98).start()
    lit = l.hexes(74, 23, 34, 2.6, "#BFD9FF", .32).im
    m, (x0, y0, x1, y1) = s._mask([(57, 0), (96, 0), (96, 60), (45.5, 60)]); m = m[..., None]
    s.im[y0:y1, x0:x1] = s.im[y0:y1, x0:x1]*(1-m) + lit[y0:y1, x0:x1]*m
    s.slant(80, 9, "#4E95F5", .22, .0, 0, 50).ring(74, 26, 19.6, .5, GOLD, 1).ring(74, 26, 21.4, .15, "#9CC4FF", .5)
    return s.art("careers", 73.6, 25.6, 40)
def indoor():
    W, H = 96, 60
    b, lw, lh = logo("full", "color", 3.5, 4.5, w=47)
    b += flanked("Since 1994", 26.5, 4.5+lh+4.6, 2.0, NAVY, arm=9)
    for k, (big, small, ic, col) in enumerate(PROG):
        b += course(6.4 - 1.18*k, 23.6 + 6.5*k, 38.5, 5.8, big, small, ic, col, 2.05)
    b += rect(0, 50.6, W, 9.4, DEEP) + rect(0, 50.4, W, .45, GOLD)
    b += disc("pin", 4.8, 55.4, 1.6, GOLD, DEEP) + text("Malik Market, Channi Rama,", 7.6, 54.9, 1.3, WHITE, "n-800", maxw=23) + text("Near Wave Mall, Jammu", 7.6, 57.5, 1.3, WHITE, "n-800", maxw=23)
    b += slab(33.5, 52.3, 70, 6.2, GOLD) + disc("phone", 38.2, 55.4, 1.9, DEEP, GOLD) + phones(41.2, 95, 56.4, 2.0, DEEP, NAVY)
    return page(W, H, b)

# ---------------- 4. One-way vision ----------------
def panel(H, big, tag, sub, col, dark, light, art, aw, cap, dy=0):
    W = 38; base = H-6.9-cap; mid = (7.6+base)/2
    def bg(p):
        s = Scene(W, H, p, col, dark).glow(19, mid, 22, 15, light, .9).vignette(.4, dark).start()
        s.hexes(19, mid, 25, 2.5, "#FFFFFF", .30)
        s.slant(-3, 5, "#FFFFFF", .0, .13, 7, H).slant(30, 6, "#FFFFFF", .13, .0, 7, H)
        s.floor(base-5, base+1.5, dark, .92)
        s.ring(19, mid, 9.0, .32, GOLD, 1).ring(19, mid, 9.9, .10, "#FFFFFF", .55)
        return s.art(art, 19, mid+dy, aw)
    def fg():
        b = rect(0, 0, W, 7.4, DEEP) + rect(0, 7.2, W, .4, GOLD)
        lh = logo("full", "rev", 0, 0, w=24.5)[2]
        b += logo("full", "rev", 19, (7.2-lh)/2, w=24.5, anchor="middle")[0] if lh < 6.6 else logo("full", "rev", 19, .5, h=6.2, anchor="middle")[0]
        b += text(big, 19, H-6.9, cap, WHITE, "m-900", "middle", maxw=35)
        b += text(tag, 19, H-3.9, 1.75, GOLD, "m-800", "middle", maxw=34) + text(sub, 19, H-1.5, 1.2, WHITE, "n-800", "middle", maxw=33)
        return page(W, H, b)
    return bg, fg
v_neet = panel(40, "NEET", "MEDICAL ENTRANCE", "Physics  |  Chemistry  |  Biology", NEET, "#07361B", "#4CC97F", "neet", 23, 6.4, .3)
v_jee = panel(40, "JEE", "ENGINEERING ENTRANCE", "Physics  |  Chemistry  |  Maths", JEE, "#4C0510", "#F2596E", "jee", 22.5, 6.4, -.2)
v_senior = panel(43, "11th & 12th", "ALL STREAMS", "Boards and beyond", SENIOR, "#260638", "#A95BDA", "senior", 28.5, 4.9, -.3)
v_found = panel(43, "1st to 10th", "ALL SUBJECTS", "Strong basics", FOUND, "#04264F", "#56A6F5", "found", 27, 4.9, -.2)

def v_logo_bg(p):
    s = Scene(50, 37, p, "#0A2A70", "#04133A").glow(25, 14, 26, 18, "#2C7BE8", .9).vignette(.5).start()
    s.hexes(25, 14, 32, 2.8, "#BFD9FF", .26)
    s.slant(-4, 6, "#4E95F5", .18, .0).slant(43, 7, "#4E95F5", .0, .2)
    return s.poly([(0, 36.4), (50, 36.4), (50, 37), (0, 37)], GOLD).poly([(0, 0), (50, 0), (50, .6), (0, .6)], GOLD)
def v_logo():
    s, hh = stacked("rev", 25, 2.2, 34.5)
    return page(50, 37, s + flanked("Since 1994", 25, 34.0, 2.2, GOLD, arm=6))

def v_motto_bg(p):
    s = Scene(38, 21, p, "#0A2A70", "#04133A").glow(28, 10, 16, 13, "#2C7BE8", .98).vignette(.4).start()
    s.hexes(28, 10, 20, 1.9, "#BFD9FF", .32).slant(19, 3.5, "#4E95F5", .0, .2)
    s.ring(28.6, 10.3, 8.2, .28, GOLD, 1)
    return s.art("cup", 28.6, 10.3, 16.4).poly([(0, 20.6), (38, 20.6), (38, 21), (0, 21)], GOLD)
def v_motto():
    b = ""
    for i, (word, y) in enumerate((("LEARN", 6.3), ("PREPARE", 11.9), ("ACHIEVE", 17.5))):
        b += slab(1.6, y-3.4, .6, 3.4, GOLD) + text(word, 3.4, y, 3.2, GOLD if i == 2 else WHITE, "m-900", maxw=16)
    return page(38, 21, b)

def v_call_bg(p):
    s = Scene(38, 21, p, "#0A2A70", "#04133A").glow(19, 6, 22, 12, "#2C7BE8", .85).vignette(.4).start()
    s.hexes(19, 8, 24, 1.9, "#BFD9FF", .26).slant(-2, 4, "#4E95F5", .2, .0).slant(33, 5, "#4E95F5", .0, .2)
    return s.poly([(0, 20.6), (38, 20.6), (38, 21), (0, 21)], GOLD)
def v_call():
    b = slab(9.4, 1.1, 18.4, 4.2, GOLD) + disc("phone", 12.6, 3.2, 1.45, DEEP, GOLD) + text("CALL US", 21, 3.98, 1.55, DEEP, "m-900", "middle", track=.12)
    for i, n in enumerate(PH): b += text(n, 19, 9.9 + 4.6*i, 3.35, GOLD if i == 0 else WHITE, "m-900", "middle", maxw=34)
    return page(38, 21, b)

PIECES = [  # file, scene, vector artwork, W, H, scene resolution (ppi)
    ("01_Front-Board_144x47in", board_bg, board, 144, 47, 120),
    ("02_Stairs-Banner_60x120in", stairs_bg, stairs, 60, 120, 120),
    ("03_Indoor-Board_96x60in", indoor_bg, indoor, 96, 60, 120),
    ("04_Vision_38x40in_NEET", *v_neet, 38, 40, 150),
    ("05_Vision_38x40in_JEE", *v_jee, 38, 40, 150),
    ("06_Vision_38x43in_11th-12th", *v_senior, 38, 43, 150),
    ("07_Vision_38x43in_1st-10th", *v_found, 38, 43, 150),
    ("08_Vision_50x37in_Logo", v_logo_bg, v_logo, 50, 37, 150),
    ("09_Vision_38x21in_Learn-Prepare-Achieve", v_motto_bg, v_motto, 38, 21, 150),
    ("10_Vision_38x21in_Call-Us", v_call_bg, v_call, 38, 21, 150),
]
