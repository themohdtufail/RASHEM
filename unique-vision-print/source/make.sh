# Full build. Needs the cut-out photos in cut/ (see README).
set -e
python3 build.py scenes 01 & python3 build.py scenes 02 & python3 build.py scenes 03 & wait
python3 build.py scenes 04 05 06 07 08 09 10
bash vectors.sh
