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

def arrow(x, y, s, fill=GOLD, opacity=1):
    """The V-arrow graphic device (once per layout)."""
    pts = [(0,.52),(.14,.46),(.34,.72),(.78,.20),(.68,.12),(1,0),(.97,.34),(.88,.28),(.36,.96),(.28,.96)]
    return f'<polygon fill="{fill}" opacity="{opacity}" points="' + " ".join(f"{x+a*s:.3f},{y+b*s:.3f}" for a, b in pts) + '"/>'

def page(W, H, body, bg="navy"):
    grad = f'<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY}"/><stop offset="1" stop-color="{DEEP}"/></linearGradient></defs>'
    fill = NAVY if bg == "navy" else bg
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}in" height="{H}in" viewBox="0 0 {W} {H}">{grad}{rect(0,0,W,H,fill)}{body}</svg>'

ADDR = "Malik Market, Channi Rama, Near Wave Mall, Jammu"
PH = ["9797710709", "9419131667", "9697243423", "9018267786"]
TAGS = [("NEET", NEET), ("JEE", JEE), ("11th & 12th · ALL STREAMS", SENIOR), ("1st to 10th", FOUND)]

# ---------------- 1. Front board 144 x 47 in ----------------
def board():
    W, H = 144, 47
    b = rect(0, 31, W, 16, WHITE) + rect(0, 30.2, W, .8, GOLD)
    s, lw, lh = logo("full", "rev", 4.5, 0, w=98)
    b += logo("full", "rev", 4.5, (30.2 - lh)/2, w=98)[0]
    b += rect(107.5, 5, .3, 20, GOLD)
    cx = 125
    b += text("Since 1994", cx, 10, 4.3, GOLD, "p-600", "middle")
    b += text("ADMISSIONS OPEN", cx, 15.3, 2.3, WHITE, "m-800", "middle", maxw=30)
    b += pill(cx, 17.8, 31, 7.4, PH[0], GOLD, INK, "m-900", cap=3.3, r=3.7)
    # programme tags
    x, gap = 4.5, 2
    for (lab, col), w in zip(TAGS, (24, 24, 55, 26)):
        b += pill(x + w/2, 33, w, 7.2, lab, col, cap=3.0); x += w + gap
    b += text(ADDR, 4.5, 44.6, 2.35, NAVY, "n-800", maxw=90)
    b += text("  ·  ".join(PH[1:3]), W - 4.5, 44.6, 2.35, NAVY, "m-800", "end", maxw=42)
    return page(W, H, b)

# ---------------- 2. Stairs banner 60 x 120 in ----------------
def stairs():
    W, H, c = 60, 120, 30
    s, hh = stacked("rev", c, 4, 42)
    b = s
    y = 4 + hh + 5
    b += text("Since 1994", c, y, 3.6, GOLD, "p-600", "middle")
    y += 2.6
    b += rect(5, y, 50, .5, GOLD)
    y += 5.4
    b += text("ADMISSIONS OPEN", c, y, 3.8, WHITE, "m-900", "middle", maxw=50)
    y += 2.6
    for lab, col in (("NEET", NEET), ("JEE", JEE), ("11th & 12th · All Streams", SENIOR), ("1st to 10th", FOUND)):
        b += pill(c, y, 50, 6.6, lab, col, cap=2.9); y += 7.6
    y += .6
    b += rect(0, y, W, 9.6, GOLD)
    b += text("SPECIAL BATCHES", c, y + 4.1, 2.6, INK, "m-900", "middle", maxw=52)
    b += text("FOR VALLEY STUDENTS", c, y + 7.9, 2.3, INK, "m-800", "middle", maxw=52)
    y += 9.6 + 4.2
    b += text("CALL NOW", c, y, 2.0, GOLD, "m-800", "middle", track=.18)
    y += 5.6
    b += text(PH[0], c, y, 4.4, WHITE, "m-900", "middle")
    y += 4.6
    b += text("  ·  ".join(PH[1:3]), c, y, 2.3, WHITE, "m-800", "middle", maxw=52)
    y += 4.4
    b += text("Malik Market, Channi Rama", c, y, 1.9, WHITE, "n-800", "middle", maxw=52)
    y += 3.0
    b += text("Near Wave Mall, Jammu", c, y, 1.9, WHITE, "n-800", "middle")
    assert y < H - 6.5, y
    b += hindi(c, H - 3.8, 1.7, GOLD, WHITE, "middle")
    return page(W, H, b)

# ---------------- 3. Indoor 96 x 60 in ----------------
def indoor():
    W, H, c = 96, 60, 48
    s, lw, lh = logo("full", "color", c, 4.5, w=80, anchor="middle")
    b = s
    y = 4.5 + lh + 5.2
    b += text("Since 1994", c, y, 2.7, NAVY, "p-600", "middle")
    y += 2.6
    b += rect(8, y, 80, .35, NAVY) + f'<circle cx="88" cy="{y+.175}" r=".8" fill="{GOLD}"/>'
    y += 3
    x = 4
    for big, small, col in (("NEET","Medical entrance",NEET), ("JEE","Engineering entrance",JEE), ("11th · 12th","All streams",SENIOR), ("1st – 10th","All subjects",FOUND)):
        b += rect(x, y, 20.5, 13, col, 1.4) + text(big, x+10.25, y+7, 3.6, WHITE, "m-900", "middle", maxw=18)
        b += text(small, x+10.25, y+10.8, 1.25, WHITE, "n-800", "middle", maxw=18.5); x += 22.5
    b += rect(0, 49, W, 11, DEEP) + rect(0, 49, W, .6, GOLD)
    b += text(ADDR, 4, 54.2, 1.55, WHITE, "n-800", maxw=50)
    b += hindi(4, 58, 1.4, GOLD, WHITE)
    b += text("  ·  ".join(PH[:2]), 92, 54.2, 1.9, GOLD, "m-800", "end", maxw=36)
    b += text("  ·  ".join(PH[2:]), 92, 58, 1.9, WHITE, "m-800", "end", maxw=36)
    return page(W, H, b, bg=WHITE)

# ---------------- 4. One-way vision (bold, few elements) ----------------
def stream_panel(H, big, tag, sub, col, bigcap):
    W, c = 38, 19
    s, mw, mh = logo("mono", "rev", c, 1.8, h=H*0.23, anchor="middle")
    b = s
    y = 1.8 + mh + 1.8 + bigcap
    b += text(big, c, y, bigcap, WHITE, "m-900", "middle", maxw=34)
    y += 2.0
    b += pill(c, y, 34, 5.2, tag, col, cap=2.0)
    y += 5.2 + 3.2
    b += text(sub, c, y, 1.7, GOLD, "m-800", "middle", maxw=34)
    th = logo("word", "rev", c, 0, w=27, anchor="middle")[2]
    assert y + 1.5 < H - th - 1.5, (big, y, H - th)
    b += logo("word", "rev", c, H - th - 1.5, w=27, anchor="middle")[0]
    return page(W, H, b)

def v_neet():  return stream_panel(40, "NEET", "MEDICAL ENTRANCE", "ADMISSIONS OPEN", NEET, 7.0)
def v_jee():   return stream_panel(40, "JEE", "ENGINEERING ENTRANCE", "ADMISSIONS OPEN", JEE, 7.0)
def v_senior():return stream_panel(43, "11th & 12th", "ALL STREAMS", "BOARDS AND BEYOND", SENIOR, 4.8)
def v_found(): return stream_panel(43, "1st to 10th", "ALL SUBJECTS", "STRONG BASICS", FOUND, 4.8)

def v_logo():
    W, H, c = 50, 37, 25
    s, hh = stacked("rev", c, 2.2, 36)
    b = s + text("Since 1994", c, H - 3.0, 2.5, GOLD, "p-600", "middle")
    return page(W, H, b)

def v_admit():
    b = text("ADMISSIONS", 19, 9, 4.6, WHITE, "m-900", "middle", maxw=34)
    b += pill(19, 11.4, 34, 7.2, "OPEN", GOLD, INK, "m-900", cap=4.0)
    return page(38, 21, b)

def v_call():
    b = text("CALL NOW", 19, 4.9, 2.0, GOLD, "m-800", "middle", track=.14)
    b += text(PH[0], 19, 11.6, 4.3, WHITE, "m-900", "middle", maxw=34)
    b += text(PH[1], 19, 18.0, 4.3, WHITE, "m-900", "middle", maxw=34)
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
    ("09_Vision_38x21in_Admissions-Open", v_admit, 38, 21),
    ("10_Vision_38x21in_Call-Now", v_call, 38, 21),
]
