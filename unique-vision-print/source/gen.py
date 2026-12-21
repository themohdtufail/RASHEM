"""Unique Vision print artwork generator. All units are inches. Text is outlined to paths."""
import io, re, glob, os, sys
import uharfbuzz as hb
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
               "p": f"playfair-display-latin-{w}-italic.woff", "h": f"noto-sans-devanagari-devanagari-{w}-normal.woff"}[fam]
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
    if key.startswith("h"): capu = 0.62 * upem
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

def hindi(x, y, cap, fill, dot, anchor="start"):
    words = ["सीखें", "तैयारी करें", "सफल बनें"]; k = cap / (0.62 * font("h-700")[3]); gap = cap * 1.7
    ws = [shape(t, "h-700")[1] * k for t in words]; total = sum(ws) + 2 * gap
    x0 = x - (total / 2 if anchor == "middle" else 0); out = ""
    for i, (t, w) in enumerate(zip(words, ws)):
        out += text(t, x0, y, cap, fill, "h-700"); x0 += w
        if i < 2: out += f'<circle cx="{x0+gap/2}" cy="{y-cap*.45}" r="{cap*.17}" fill="{dot}"/>'; x0 += gap
    return out

def page(W, H, body, bg="navy"):
    grad = ""
    fill = NAVY if bg == "navy" else bg
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}in" height="{H}in" viewBox="0 0 {W} {H}">{grad}{rect(0,0,W,H,fill)}{body}</svg>'
AU = GOLD
ADDR = "Malik Market, Channi Rama, Near Wave Mall, Jammu"
PH = ["9797710709", "9419131667", "9697243423", "9018267786"]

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

# ---------------- 1. Front board 144 x 47 in ----------------
def board():
    W, H = 144, 47
    b = poly([(103, 0), (W, 0), (W, 31), (97, 31)], AU)
    b += poly([(101.2, 0), (102.2, 0), (96.2, 31), (95.2, 31)], GOLD)
    lw, lh = logo("full", "rev", 0, 0, w=85)[1:]
    b += logo("full", "rev", 5, (31 - lh)/2, w=85)[0]
    cx = 122
    b += text("SINCE", cx, 7.6, 2.6, DEEP, "m-800", "middle", track=.35)
    b += text("1994", cx, 18.6, 8.8, DEEP, "m-900", "middle")
    b += rect(104.5, 21.2, 35.5, 7.2, DEEP, 3.6) + disc("phone", 108.6, 24.8, 2.7, AU, DEEP)
    b += text(PH[0], 125.2, 26.3, 3.0, WHITE, "m-900", "middle", maxw=26)
    b += rect(0, 31, W, 16, WHITE) + rect(0, 30.6, W, .8, AU)
    x = 3.5
    for big, small, ic, col in PROG:
        b += card_row(x, 33, 33, 8.4, big, small, ic, col, bigcap=2.9); x += 34.7
    b += disc("pin", 5.1, 44.3, 1.5, NAVY, WHITE)
    b += text(ADDR, 8, 45.25, 1.95, NAVY, "n-800", maxw=78)
    b += disc("phone", 91, 44.3, 1.5, NAVY, WHITE)
    b += text("  |  ".join(PH[1:]), W - 3.5, 45.25, 1.95, NAVY, "m-800", "end", maxw=47)
    return page(W, H, b)

# ---------------- 2. Stairs banner 60 x 120 in ----------------
# The chairs in front of the wall hide the lowest part, so nothing to read sits below y = 100.
def stairs():
    W, H, c = 60, 120, 30
    b = rising(3, 118.5, 54, 15, 2.6)
    s, hh = stacked("rev", c, 3.5, 36); b += s
    y = 3.5 + hh + 5.2
    b += flanked("Since 1994", c, y, 3.0, GOLD, arm=7)
    y += 3
    for big, small, ic, col in PROG:
        b += card_row(5, y, 50, 7.0, big, small, ic, col, bigcap=3.0); y += 7.8
    y += .5
    b += poly([(0, y + 1.2), (W, y), (W, y + 8.6), (0, y + 9.8)], AU)
    b += text("SPECIAL BATCHES", c, y + 4.5, 2.5, DEEP, "m-900", "middle", maxw=52)
    b += text("FOR VALLEY STUDENTS", c, y + 8.0, 1.9, DEEP, "m-800", "middle", maxw=52)
    y += 11.6
    b += disc("phone", 9.2, y + 3.2, 2.9, AU, DEEP)
    b += text(PH[0], 35.2, y + 5.3, 4.2, WHITE, "m-900", "middle", maxw=42)
    y += 8.8
    b += text("  |  ".join(PH[1:]), c, y, 1.75, WHITE, "m-800", "middle", maxw=52)
    y += 4.3
    b += disc("pin", 13.0, y + .7, 1.7, GOLD, DEEP)
    b += text("Malik Market, Channi Rama,", 32, y, 1.65, WHITE, "n-800", "middle", maxw=44)
    b += text("Near Wave Mall, Jammu", 32, y + 2.8, 1.65, WHITE, "n-800", "middle", maxw=44)
    assert y + 2.8 < 99.5, y
    b += hindi(c, 101.8, 1.35, GOLD, WHITE, "middle")
    return page(W, H, b)

# ---------------- 3. Indoor 96 x 60 in ----------------
def indoor():
    W, H, c = 96, 60, 48
    b = poly([(0, 0), (20, 0), (0, 14)], NAVY) + poly([(20, 0), (23, 0), (0, 16.1), (0, 14)], AU)
    b += poly([(W, 0), (W-20, 0), (W, 14)], NAVY) + poly([(W-20, 0), (W-23, 0), (W, 16.1), (W, 14)], AU)
    s, lw, lh = logo("full", "color", c, 5, w=72, anchor="middle"); b += s
    y = 5 + lh + 5.2
    b += flanked("Since 1994", c, y, 2.4, NAVY, arm=12)
    x = 4
    for big, small, ic, col in PROG:
        b += rect(x, 29, 20.5, 18, col, 1.6) + disc(ic, x+10.25, 34.2, 3.4, WHITE, col)
        b += text(big, x+10.25, 42.3, 2.7, WHITE, "m-900", "middle", maxw=18)
        b += text(small, x+10.25, 45.1, 1.1, WHITE, "n-800", "middle", maxw=18.5); x += 22.5
    b += rect(0, 49.5, W, 10.5, DEEP) + rect(0, 49.5, W, .6, AU)
    b += disc("pin", 5.2, 53.5, 1.6, GOLD, DEEP) + text(ADDR, 8.2, 54.25, 1.45, WHITE, "n-800", maxw=45)
    b += hindi(8.2, 58, 1.3, GOLD, WHITE)
    b += disc("phone", 57.3, 54.8, 2.4, AU, DEEP)
    b += text(PH[0], 62, 54.4, 1.55, GOLD, "m-900", maxw=14.3) + text(PH[1], 92, 54.4, 1.55, GOLD, "m-900", "end", maxw=14.3)
    b += text(PH[2], 62, 57.9, 1.55, WHITE, "m-800", maxw=14.3) + text(PH[3], 92, 57.9, 1.55, WHITE, "m-800", "end", maxw=14.3)
    return page(W, H, b, bg=WHITE)

# ---------------- 4. One-way vision: large shapes only ----------------
def stream_panel(H, big, tag, sub, ic, col, bigcap):
    W, c = 38, 19
    s, mw, mh = logo("mono", "rev", c, 1.6, h=H*0.16, anchor="middle")
    b = s
    top = 1.6 + mh + 1.0
    th = logo("word", "rev", c, 0, w=26, anchor="middle")[2]
    foot = H - th - 1.6
    band = foot - 0.9 - top
    b += rect(0, top, W, band, col) + rect(0, top, W, .55, AU) + rect(0, top + band - .55, W, .55, AU)
    r = 2.5
    block = 2*r + 1.6 + bigcap + 2.2 + 2.0 + 2.0 + 1.35
    assert block < band - 2.0, (big, block, band)
    y = top + (band - block)/2
    b += disc(ic, c, y + r, r, WHITE, col); y += 2*r + 1.6 + bigcap
    b += text(big, c, y, bigcap, WHITE, "m-900", "middle", maxw=34)
    y += 2.2 + 2.0
    b += text(tag, c, y, 2.0, WHITE, "m-800", "middle", maxw=33)
    y += 2.0 + 1.35
    b += text(sub, c, y, 1.35, WHITE, "n-800", "middle", maxw=33)
    b += logo("word", "rev", c, foot, w=26, anchor="middle")[0]
    return page(W, H, b)

def v_neet():  return stream_panel(40, "NEET", "MEDICAL ENTRANCE", "Physics  |  Chemistry  |  Biology", "steth", NEET, 6.0)
def v_jee():   return stream_panel(40, "JEE", "ENGINEERING ENTRANCE", "Physics  |  Chemistry  |  Maths", "gear", JEE, 6.0)
def v_senior():return stream_panel(43, "11th & 12th", "ALL STREAMS", "Boards and beyond", "cap", SENIOR, 4.6)
def v_found(): return stream_panel(43, "1st to 10th", "ALL SUBJECTS", "Strong basics", "book", FOUND, 4.6)

def v_logo():
    W, H, c = 50, 37, 25
    s, hh = stacked("rev", c, 2.0, 36)
    b = s + flanked("Since 1994", c, H - 2.6, 2.3, GOLD, arm=6)
    return page(W, H, b)

def v_motto():
    b = rising(29.5, 12.6, 6.5, 8.5, .8)
    for i, (word, y) in enumerate((("LEARN", 6.4), ("PREPARE", 12.4), ("ACHIEVE", 18.4))):
        b += f'<circle cx="3.6" cy="{y-1.9}" r=".75" fill="{GOLD}"/>'
        b += text(word, 6, y, 3.8, GOLD if i == 2 else WHITE, "m-900", maxw=22)
    return page(38, 21, b)

def v_call():
    b = disc("phone", 7.2, 4.2, 2.3, AU, DEEP)
    b += text("CALL US", 11, 5.3, 2.2, GOLD, "m-800", track=.22)
    b += rule(2.5, 35.5, 7.7, .3)
    b += text(PH[0], 19, 13.0, 3.9, WHITE, "m-900", "middle", maxw=34)
    b += text(PH[1], 19, 18.6, 3.9, WHITE, "m-900", "middle", maxw=34)
    return page(38, 21, b)

PIECES = [  # file, function, W, H
    ("01_Front-Board_144x47in", board, 144, 47),
    ("02_Stairs-Banner_60x120in", stairs, 60, 120),
    ("03_Indoor-Board_96x60in", indoor, 96, 60),
    ("04_Vision_38x40in_NEET", v_neet, 38, 40),
    ("05_Vision_38x40in_JEE", v_jee, 38, 40),
    ("06_Vision_38x43in_11th-12th", v_senior, 38, 43),
    ("07_Vision_38x43in_1st-10th", v_found, 38, 43),
    ("08_Vision_50x37in_Logo", v_logo, 50, 37),
    ("09_Vision_38x21in_Learn-Prepare-Achieve", v_motto, 38, 21),
    ("10_Vision_38x21in_Call-Us", v_call, 38, 21),
]
