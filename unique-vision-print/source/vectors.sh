set -e
python3 build.py vectors && node render.js
for f in out/vec/*in*.svg; do n=$(basename $f .svg)
 gs -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite -dCompatibilityLevel=1.6 -sColorConversionStrategy=CMYK -dProcessColorModel=/DeviceCMYK -dAutoRotatePages=/None -dMaxShadingBitmapSize=200000000 -o out/vec/${n}_CMYK.pdf out/vec/$n.pdf &
done; wait
python3 merge.py
