# Photo scene (JPEG) + vector artwork = one print page, in CMYK for the printer and RGB for checking.
import io, json, sys, img2pdf, pypdf
MAP = {b"1 0.933 0.294 0.184 ": b"1 0.88 0.30 0.30 ", b"0.945 0.867 0.478 0.612 ": b"1 0.95 0.50 0.55 ", b"0.027 0.318 1 0 ": b"0 0.30 1 0 "}
for n, W, H in json.load(open("out/jobs.json")):
    for tag, vec, img, dst in (("c", f"out/vec/{n}_CMYK.pdf", f"out/scene/{n}_CMYK.jpg", f"out/print-cmyk/UV_{n}_v3_CMYK.pdf"), ("r", f"out/vec/{n}.pdf", f"out/scene/{n}.jpg", f"out/rgb/{n}.pdf")):
        lay = img2pdf.get_layout_fun((img2pdf.in_to_pt(W), img2pdf.in_to_pt(H)))
        w = pypdf.PdfWriter(clone_from=io.BytesIO(img2pdf.convert(img, layout_fun=lay)))
        v = pypdf.PdfWriter(clone_from=vec); q = v.pages[0]
        if tag == "c":
            c = q.get_contents(); d = c.get_data()
            for a, b in MAP.items():
                for op in (b"k", b"K", b"sc", b"SC", b"scn", b"SCN"): d = d.replace(a+op, b+op)
            c.set_data(d); q.replace_contents(c)
        w.pages[0].merge_page(q); w.write(dst)
