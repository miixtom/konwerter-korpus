#!/bin/bash
set -euo pipefail
H=/home/claude
A=$H/apk/assets
S=skrypty/ocena_ksiazek
export KDOCS=$PWD/bn/docs KRUN=$PWD/run TD=$A/tessdata DICT=$A/dict \
  LAYMODEL=$A/layout/layout_cdla.onnx TABMODEL=$A/tables/tabstrukt.onnx \
  TABMODE=k INVGATE=on WORKERS=2 OMP_THREAD_LIMIT=1 TABKEEP=90 \
  KSTD=$H/kc/kotlinc/lib/kotlin-stdlib.jar ROLEMODEL=$H/roles PTOOLS=$H/port/v1482
mapfile -t ids <ids
test "${#ids[@]}" -gt 0
export LINEDUMP=1 BOOK_HEADINGS=1 K5_TRACE=1 PREP=off

if [ "$(cat k5.txt)" = dev ] && [ "${STALE_OCR:-0}" = 1 ]; then
  source skrypty/k5/stale_dev.sh
  exit
fi
if [ "$(cat k5.txt)" = izolacja-dev ]; then
  case "$SH" in
    3) source skrypty/k5/kontrola.sh B309_pl ;;
    5) source skrypty/k5/kontrola.sh B510_pl ;;
  esac
  exit
fi
order='before after'
if ((SH % 2)); then order='after before'; fi
if [ "$(cat k5.txt)" = dev ]; then order="$order late"; fi
for v in $order; do
  export HOUT=$v OCRC=$PWD/cache-$v
  if [ "$v" = late ]; then export HOUT=after K5_LATE=1; fi
  export LAYCACHE=$OCRC/lay TABCACHE=$OCRC/tab
  mkdir -p "$OCRC"
  python3 skrypty/k5/czas.py "wynik/$v.time" python3 "$H/korpus/run_k.py" "$v" "${ids[@]}"
  for id in "${ids[@]}"; do
    d=run/$v/$id
    if [ ! -s "$d/wynik.epub" ] || [ ! -s "$d/wynik.docx" ]; then
      grep -EA 8 'Exception|Error' "$d/przebieg.log" | head -25 >"wynik/$id.$v.error" || true
      continue
    fi
    ref=()
    if [ -f wz/$id.tsv ]; then ref=(wz/$id.tsv); fi
    python3 "$S/ocena_struktury.py" "$d/wynik.epub" "wz/$id.json" "${ref[@]}" > "wynik/$id.$v.json"
    if [ -f "dane/wzorzec_reczny/$id.tsv" ]; then
      python3 "$S/ocena_struktury.py" "$d/wynik.epub" - "dane/wzorzec_reczny/$id.tsv" > "wynik/$id.$v.manual"
    fi
    cp "$d/stat.tsv" "wynik/$id.$v.tsv"
    if [ -f "$d/k5.tsv" ]; then cp "$d/k5.tsv" "wynik/$id.$v.trace"; fi
  done
done
for id in "${ids[@]}"; do
  if [ -f "wynik/$id.before.error" ] || [ -f "wynik/$id.after.error" ]; then continue; fi
  python3 "$S/porownaj_tresc.py" "run/before/$id" "run/after/$id" > "wynik/$id.diff"
done
