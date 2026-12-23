# Unique Vision Tutorial print set

- `preview.jpg`: all ten pieces.
- `source/`: generator. The print PDFs are too large to keep here; rebuild them.

All artwork is original: the 3D objects are modelled and rendered by `art3d.py`.

Rebuild:

1. Unpack Montserrat, Nunito Sans and Playfair Display from @fontsource under `fonts/`,
   and save Montserrat 900 as `r3d/m900.ttf`.
2. `bash make.sh`, then `python3 verify.py`.

Needs Python 3.13 with bpy, OpenEXR, numpy, OpenCV, Pillow, fontTools, uharfbuzz,
svgelements, pypdf and img2pdf, plus Playwright, Ghostscript and poppler.

Output is full size (1:1), CMYK, text outlined, scenes at 120 to 150 ppi. No bleed.
