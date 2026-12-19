#!/bin/bash
# Tylko dev. Obie wersje korzystają z identycznych plików wejściowych i OCR.
set -euo pipefail
export HOUT=before OCRC=$PWD/cache KEEPWORK=1
export LAYCACHE=$OCRC/lay TABCACHE=$OCRC/tab
mkdir -p "$OCRC"
for id in "$@"; do
  grep -Pq "^$id\t[^\t]+\tdev\t" dane/k5/bn.tsv
  python3 "$H/korpus/run_k.py" prep "$id"
  for v in before after; do
    mkdir -p "run/$v/$id"
    java -Xmx2g -cp "$PTOOLS/$v:$KSTD" PortKt book "run/prep/$id/work" "$KDOCS/$id/$id.pdf" "run/$v/$id" "$DICT" > "run/$v/$id/log"
  done
  python3 "$S/porownaj_tresc.py" "run/before/$id" "run/after/$id" > "wynik/$id.diff"
  cp "run/after/$id/k5.tsv" "wynik/$id.trace"
done
