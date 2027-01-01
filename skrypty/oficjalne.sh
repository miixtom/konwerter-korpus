#!/bin/bash
# Oficjalne modele tessdata_best (Apache 2.0) → <kat>/float i <kat>/int8. Sumy zapisane w dane/czyste/oficjalne.sha256; inna suma = błąd.
set -eu
D=$1; C=$(cd "$(dirname "$0")/.." && pwd)/dane/czyste/oficjalne.sha256; mkdir -p $D/float $D/int8
for l in eng pol; do curl -sSfL --retry 5 -o $D/float/$l.traineddata https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/e12c65a915945e4c28e237a9b52bc4a8f39a0cec/$l.traineddata; done
(cd $D/float; if [ -s $C ]; then sha256sum -c $C --quiet; else sha256sum *.traineddata; fi)
for l in eng pol; do cp $D/float/$l.traineddata $D/int8/; combine_tessdata -c $D/int8/$l.traineddata >/dev/null 2>&1; done
