# Full build: 3D art, scenes, vector artwork, print PDFs.
set -e
mkdir -p r3d cut out
for j in "hero 3600" "careers 3500" "neet 2800" "jee 2800" "senior 3000" "found 2800" "cup 1900"; do python3 art3d.py $j 56; done
python3 tone.py hero careers neet jee senior found cup
python3 build.py scenes 01 02 03 04 05 06 07 08 09 10
bash vectors.sh
