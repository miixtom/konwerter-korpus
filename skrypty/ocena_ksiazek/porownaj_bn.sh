#!/bin/bash
set -euo pipefail
H=/home/claude
A=$H/apk/assets
S=skrypty/ocena_ksiazek
export KDOCS=$PWD/bn/docs KRUN=$PWD/run OCRC=$PWD/ocrc TD=$A/tessdata DICT=$A/dict \
  LAYMODEL=$A/layout/layout_cdla.onnx LAYCACHE=$PWD/ocrc/lay TABMODEL=$A/tables/tabstrukt.onnx \
  TABCACHE=$PWD/ocrc/tab TABMODE=k INVGATE=on WORKERS=2 OMP_THREAD_LIMIT=1 \
  KSTD=$H/kc/kotlinc/lib/kotlin-stdlib.jar ROLEMODEL=$H/roles PTOOLS=$H/port/v1482
mkdir -p wz wynik ocrc
OUT=bn SHARD=$SH NSHARD=8 N=10 MAXSTR=200 CZAS=60 python3 "$S/ksiazki_bn.py" | tail -12
for d in bn/docs/*; do
  id=${d##*/}
  python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["oai"])' "$d/meta.json" > "wynik/$id.id"
  grep -Fxq -f "wynik/$id.id" dane/ocena_bn.txt
  python3 "$H/struktura/wzorzec.py" "$d/$id.pdf" "wz/$id.json" | tail -1
done
for v in before after; do
  case "$(cat wariant_bn.txt)" in
    standard) export HOUT=$v TABKEEP=90 ;;
    tabele)
      export HOUT=after TABKEEP=90
      if [ "$v" = after ]; then export TABKEEP=85; fi ;;
    *) echo "Nieznany wariant"; exit 1 ;;
  esac
  python3 "$H/korpus/run_k.py" "$v"
  for d in bn/docs/*; do
    id=${d##*/}
    python3 "$S/ocena_struktury.py" "run/$v/$id/wynik.epub" "wz/$id.json" > "wynik/$id.$v.json"
    # run_k.py usuwa work. Log zbiorczy zostaje w katalogu wyniku.
    python3 - "run/$v/$id/skan0.log" > "wynik/$id.$v.odrzuty" <<'PYLOG'
from pathlib import Path
import sys, re
log = Path(sys.argv[1])
if log.exists():
    for line in log.read_text().splitlines():
        for pair in re.findall(r"tabela odrzucona na rzecz tekstu: dobre tokeny (?:siatki )?(\d+)(?: < \d+% z |, tekstu )(\d+)", line):
            print(*pair)
PYLOG
    if [ "$v" = after ]; then
      python3 "$S/porownaj_tresc.py" "run/before/$id" "run/after/$id" > "wynik/$id.diff"
    fi
    cp "run/$v/$id/stat.tsv" "wynik/$id.$v.tsv"
  done
done
test "$(find wynik -name '*.after.json' | wc -l)" = 10
