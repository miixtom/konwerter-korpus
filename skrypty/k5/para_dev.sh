#!/bin/bash
set -euo pipefail
H=/home/claude
A=$H/apk/assets
export KDOCS=$PWD/bn/docs KRUN=$PWD/run TD=$A/tessdata DICT=$A/dict \
  LAYMODEL=$A/layout/layout_cdla.onnx TABMODEL=$A/tables/tabstrukt.onnx \
  TABMODE=k INVGATE=on WORKERS=1 OMP_THREAD_LIMIT=1 TABKEEP=90 \
  KSTD=$H/kc/kotlinc/lib/kotlin-stdlib.jar ROLEMODEL=$H/roles PTOOLS=$H/port/v1494
export PREP=off BATCH=0 TIMING=1 LINEDUMP=1 KEEPWORK=1
test -s ids
while read -r id || [[ -n "$id" ]]; do
  versions=b58; if [[ $id == B504_pl ]]; then versions="b58 p26 base"; fi
  for v in $versions; do
    export HOUT=$v OCRC=$PWD/cache-$id-$v
    export LAYCACHE=$OCRC/lay TABCACHE=$OCRC/tab
    mkdir -p "$OCRC"
    runner=$H/korpus/run_k.py
    if [[ $v == b58 ]]; then runner=$PTOOLS/run95.py; fi
    python3 "$runner" "$v" "$id" </dev/null
    d=run/$v/$id
    test -s "$d/wynik.epub"
    python3 skrypty/k5/metryki_dev.py "$id" "$v"
    rm -rf -- "$d/work"
  done
  rm -rf -- "$OCRC"
done <ids
