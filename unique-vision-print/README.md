# Unique Vision Tutorial print set

- `preview.jpg`: all ten pieces.
- `source/`: generator. The print PDFs are not stored here because they contain
  licensed Adobe Stock photos and are large; rebuild them or use the delivered files.

Rebuild:

1. Put the licensed Adobe Stock photos in `photo/<id>.jpg`: 420067884, 512373371,
   486212078, 484105068, 247769634, 802930086, 279614079.
2. `mkdir mask cut models`, add the rembg `birefnet-portrait.onnx` model, then run
   `cutout_1_mask.py birefnet-portrait.onnx photo/*.jpg` and `cutout_2_refine.py photo/*.jpg`.
3. Unpack Montserrat, Nunito Sans and Playfair Display from @fontsource under `fonts/`.
4. `bash make.sh`, then `python3 verify.py`.

Needs numpy, OpenCV, onnxruntime, pymatting, Pillow, fontTools, uharfbuzz, svgelements,
pypdf, img2pdf, Playwright, Ghostscript and poppler.

Output is full size (1:1), CMYK, text outlined, photo scenes at 120 to 150 ppi. No bleed.
