# Usage: python3 build.py scenes 01 02 ...  |  python3 build.py vectors
import sys, os, json, gen
from PIL import Image, ImageCms
Image.MAX_IMAGE_PIXELS = None
for d in ("svg", "rgb", "scene", "print-cmyk", "preview", "vec"): os.makedirs(f"out/{d}", exist_ok=True)
if sys.argv[1] == "scenes":
    ICC = "/usr/share/ghostscript/%s/iccprofiles/" % os.listdir("/usr/share/ghostscript")[0]
    tf = ImageCms.buildTransform(ICC+"srgb.icc", ICC+"default_cmyk.icc", "RGB", "CMYK", 1, 0x2000)
    for n, bg, fg, W, H, p in gen.PIECES:
        if n[:2] not in sys.argv[2:]: continue
        im = Image.fromarray(bg(p).save(f"out/scene/{n}.jpg"))
        ImageCms.applyTransform(im, tf).save(f"out/scene/{n}_CMYK.jpg", quality=89, subsampling=0, dpi=(p, p))
        print(n, im.size, p, "ppi", flush=True)
else:
    for n, bg, fg, W, H, p in gen.PIECES:
        s = fg(); open(f"out/vec/{n}.svg", "w").write(s)
        open(f"out/svg/UV_{n}_v4.svg", "w").write(s.replace("<!--SCENE-->", f'<image href="photos/{n}.jpg" width="{W}" height="{H}" preserveAspectRatio="none"/>'))
    json.dump([[n, W, H] for n, _, _, W, H, _ in gen.PIECES], open("out/jobs.json", "w"))
