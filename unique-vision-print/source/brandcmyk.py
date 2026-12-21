# Snap the converted navy / deep navy / gold to the brand kit's CMYK starting values.
import pypdf, glob
MAP = {b"1 0.933 0.294 0.184 ": b"1 0.88 0.30 0.30 ", b"0.945 0.867 0.478 0.612 ": b"1 0.95 0.50 0.55 ", b"0.027 0.318 1 0 ": b"0 0.30 1 0 "}
for f in glob.glob("out/print-cmyk/*.pdf"):
    w = pypdf.PdfWriter(clone_from=f); p = w.pages[0]
    c = p.get_contents(); d = c.get_data()
    for a, b in MAP.items():
        for op in (b"k", b"K", b"sc", b"SC", b"scn", b"SCN"):
            d = d.replace(a + op, b + op)
    c.set_data(d); p.replace_contents(c); w.write(f)
