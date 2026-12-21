set -e
python3 build.py && node render.js
rm -f out/print-cmyk/*
for f in out/rgb/*.pdf; do n=$(basename $f .pdf)
 gs -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite -dCompatibilityLevel=1.6 -sColorConversionStrategy=CMYK -dProcessColorModel=/DeviceCMYK -dAutoRotatePages=/None -dMaxShadingBitmapSize=1000000000 -o out/print-cmyk/${n}_CMYK.pdf $f
 :
done
python3 brandcmyk.py
for f in out/print-cmyk/*.pdf; do n=$(basename $f _CMYK.pdf); pdftoppm -scale-to 1400 -png -singlefile $f out/preview/$n; done
