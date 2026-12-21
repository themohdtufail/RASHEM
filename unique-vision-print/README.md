# Unique Vision Tutorial print set

- `print-cmyk/`: send these to the printer. Full size (1:1), vector, CMYK, text outlined.
- `editable-svg/`: same artwork, RGB, for CorelDRAW / Illustrator.
- `source/`: generator. Needs the Montserrat, Nunito Sans, Playfair Display and
  Noto Sans Devanagari files from @fontsource unpacked under `fonts/`, plus
  fontTools, uharfbuzz, svgelements, pypdf, Playwright, Ghostscript and poppler.
  Run `bash make.sh` from that folder.

No bleed: pieces are at exact trim size.
