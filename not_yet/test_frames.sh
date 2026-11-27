#!/bin/bash
# Quick look: render the frames listed in test_frames.txt (numbers separated by spaces, commas or newlines)
# at 480x270 without anti-aliasing into preview/t/. contact.py then builds preview/sheet.png.
export PATH=/cygdrive/d/source/pov-ray/povray-cli/bin:$PATH
INC=/cygdrive/d/source/pov-ray/povray-cli/share/povray-3.8/include
cd /cygdrive/d/source/pov-ray/not_yet
rm -rf preview/t; mkdir -p preview/t
for f in $(tr ',\n' '  ' < test_frames.txt); do
  povray film.ini +W480 +H270 -A +SF$f +EF$f +Opreview/t/t +L$INC -V > preview/t/log_$f.txt 2>&1 \
    || { echo "frame $f FAILED"; grep -i -B2 -A3 "error\|parse" preview/t/log_$f.txt | head -12; exit 1; }
done
echo "rendered $(ls preview/t/t*.png | wc -l) test frames"
