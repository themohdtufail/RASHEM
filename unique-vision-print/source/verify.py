# Render each CMYK file and its RGB master; report how much they differ.
import glob, subprocess, os
from PIL import Image, ImageChops, ImageFilter
os.makedirs("out/verify", exist_ok=True)
for f in sorted(glob.glob("out/rgb/*.pdf")):
    n = os.path.basename(f)[:-4]; ims = []
    for tag, p in (("r", f), ("c", f"out/print-cmyk/UV_{n}_v3_CMYK.pdf")):
        subprocess.run(["pdftoppm", "-scale-to", "500", "-png", "-singlefile", p, f"out/verify/{n}_{tag}"], check=True)
        ims.append(Image.open(f"out/verify/{n}_{tag}.png").convert("L").filter(ImageFilter.GaussianBlur(2)))
    h = ImageChops.difference(*ims).histogram(); tot = sum(h)
    print(f"{n}: {100*sum(h[45:])/tot:.2f}% of pixels differ strongly")
