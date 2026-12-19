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
for id in "$@"; do
  mkdir -p "run/off/$id"
  BOOK_HEADINGS=0 java -Xmx2g -cp "$PTOOLS/after:$KSTD" PortKt book "run/prep/$id/work" "$KDOCS/$id/$id.pdf" "run/off/$id" "$DICT" > "run/off/$id/log"
  python3 "$S/porownaj_tresc.py" "run/before/$id" "run/off/$id" > "wynik/$id.off"
  PYTHONPATH=$S python3 - "$id" >"wynik/$id.kontekst" <<'PY'
from ocena_struktury import epub_blocks
from collections import Counter
import sys
a,b=[epub_blocks('run/'+v+'/'+sys.argv[1]+'/wynik.epub')[0] for v in ['before','after']]
for left,right in [(a,b),(b,a)]:
    miss=Counter((x['p'],x['t']) for x in left)-Counter((x['p'],x['t']) for x in right)
    for i,x in enumerate(left):
        key=x['p'],x['t']
        if miss[key]:
            print(x['p'],[(z['k'],z['t'][:55]) for z in left[max(0,i-1):i+2]])
            miss[key]-=1
PY
done
