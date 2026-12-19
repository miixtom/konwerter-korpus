#!/bin/bash
# Wczytywane przez pomiar.sh po ustawieniu środowiska. Jeden OCR na parę.
set -euo pipefail
export HOUT=before OCRC=$PWD/cache KEEPWORK=1
export LAYCACHE=$OCRC/lay TABCACHE=$OCRC/tab
mkdir -p "$OCRC"
for id in "${ids[@]}"; do
  awk -F '\t' -v id="$id" '$1==id && $3=="dev"{ok=1} END{exit !ok}' dane/k5/bn.tsv
  python3 "$H/korpus/run_k.py" prep "$id"
  for v in before after; do
    d="run/$v/$id"
    mkdir -p "$d"
    java -Xmx2g -cp "$PTOOLS/$v:$KSTD" PortKt book "run/prep/$id/work" "$KDOCS/$id/$id.pdf" "$d" "$DICT" > "$d/log"
    python3 "$S/ocena_struktury.py" "$d/wynik.epub" "wz/$id.json" > "wynik/$id.$v.json"
    if [ -f "$d/k5.tsv" ]; then cp "$d/k5.tsv" "wynik/$id.$v.trace"; fi
  done
  python3 "$S/porownaj_tresc.py" "run/before/$id" "run/after/$id" > "wynik/$id.diff"
done
touch wynik/stale-ocr
