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
  for v in base v84 candidate; do
    export HOUT=o5-$v OCRC=$PWD/cache-$id
    export LAYCACHE=$OCRC/lay TABCACHE=$OCRC/tab
    mkdir -p "$OCRC"
    python3 "$H/korpus/run_k.py" "$v" "$id" </dev/null
    d=run/$v/$id
    test -s "$d/wynik.epub"
    python3 skrypty/k5/metryki_dev.py "$id" "$v"
    rm -rf -- "$d/work"
  done
  rm -rf -- "$OCRC"
done <ids
