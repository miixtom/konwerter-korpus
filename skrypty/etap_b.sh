#!/bin/bash
# Etap B planu struktury (jeden przebieg/shard): książki z b/docs → wzorzec ról z cyfrowego PDF → skan ze zniszczeniem →
# harness aplikacji (LINEDUMP=1: wiersze OCR) → cechy (Cechy.kt = kod aplikacji) → etykiety po geometrii.
#   bash etap_b.sh <katalog b> <wyjście> <minuty na harness>
# WORKERS=1: dwa harnessy naraz na 4 rdzeniach to 100–250 s/stronę zamiast 3–10 s (próba 03.12) — przyczyna (08.12):
# Tesseract/OpenMP bierze wszystkie rdzenie na każdy proces. OMP_THREAD_LIMIT=1 → 3 dokumenty równolegle.
# Wymaga narzędzi w /home/claude (port/tools/hout+dout, apk/assets, kc, lay, korpus/run_k.py, struktura/*.py).
set -u
shopt -s nullglob   # przebieg bez dokumentów (np. sama kolejka, pusta) — pętle puste, raport i tak powstaje (runda 6: Z0)
B=$1; O=$2; MIN=${3:-200}; S=/home/claude/struktura; A=/home/claude/apk/assets
mkdir -p $O/wz $O/sk/docs $O/et
# Z0 narzędzia (07.12, r17: martwe dowiązanie run_k.py w paczce → 20 przebiegów bez harnessu): komplet przed startem,
# inaczej przebieg nie zajmuje 1 h na wzorce/skany, tylko kończy się od razu z remedium w raporcie strażnika
BRAK=""; for f in /home/claude/port/tools/hout/PortKt.class /home/claude/korpus/run_k.py $S/etykiety.py $S/skan_b.py $S/wzorzec.py \
  /home/claude/lay/pp1.py /home/claude/kc/kotlinc/lib/kotlin-stdlib.jar $A/tessdata $A/dict; do [ -e $f ] || BRAK="$BRAK ${f#/home/claude/}"; done
if [ -n "$BRAK" ]; then echo "BRAK NARZĘDZI:$BRAK"; echo "$BRAK" > $O/brak_narzedzi.txt; exit 0; fi
for d in $B/docs/*/; do ID=$(basename $d)
  # DocLayNet (dln_b.py, plan D): role z ręcznych ramek zamiast reguł wzorzec.py — ten sam format wzorca dla etykiety.py
  if [ -f $d/dln.json ]; then python3 $(dirname $0)/dln_b.py wzorzec $d $O/wz/$ID.json $S | tail -1 || continue
  else WZ_FIGURY=1 python3 $S/wzorzec.py $d/$ID.pdf $O/wz/$ID.json | tail -1 || continue
    # 15.12 E6 (b.conf E6_ETYKIETY=b1,b2,b3,b4): drugi wzorzec z regułami E6 — te same dokumenty i wiersze OCR, dwa zestawy
    # etykiet (porównanie O2 bez różnicy dokumentów); DocLayNet ma ręczne ramki — w obu zestawach te same
    if [ -n "${E6_ETYKIETY:-}" ]; then mkdir -p $O/wz6; WZ_FIGURY=1 WZ_E6=$E6_ETYKIETY python3 $S/wzorzec.py $d/$ID.pdf $O/wz6/$ID.json | tail -1 | sed 's/^/E6 /' || true; fi; fi
  mkdir -p $O/sk/docs/$ID && python3 $S/skan_b.py $d/$ID.pdf $O/sk/docs/$ID/$ID.pdf $(echo $ID | cksum | cut -d' ' -f1) | tail -1 || rm -rf $O/sk/docs/$ID
done
export KDOCS=$O/sk/docs KRUN=$O/run OCRC=$O/ocrc PREP=off TD=$A/tessdata DICT=$A/dict LAYMODEL=$A/layout/layout_cdla.onnx LAYCACHE=$O/ocrc/lay \
  TABMODEL=$A/tables/tabstrukt.onnx TABCACHE=$O/ocrc/tab TABMODE=k INVGATE=on OMP_THREAD_LIMIT=1 WORKERS=${HWORKERS:-3} KSTD=/home/claude/kc/kotlinc/lib/kotlin-stdlib.jar LINEDUMP=1 KEEPWORK=1
echo "harness start: $(date -u +%T), rdzeni $(nproc --all) (nproc liczy OMP_THREAD_LIMIT), pamięć $(free -g | awk '/Mem/{print $2}') GB"
# 09.12 (r20: zbiór z NADMIAR/DocLayNet do ~70 min): harness + ponowienie mieszczą się w limicie zadania (340 min) z zapasem
# 30 min na cechy, etykiety, strażnika i wysyłkę — inaczej zadanie ginie bez raportu (Z0)
if [ -n "${JOB_T0:-}" ]; then LIM=$(( (JOB_T0 + ${JOB_MIN:-340} * 60 - $(date +%s)) / 60 - 30 ))
  [ $LIM -lt $MIN ] && { echo "MIN $MIN → $LIM min (limit zadania)"; MIN=$LIM; }; fi
T0=$SECONDS
timeout ${MIN}m python3 /home/claude/korpus/run_k.py b | tail -40 || true
echo "harness koniec: $(date -u +%T)"
# 09.12 (r19: ~9% dokumentów niekompletnych mimo zapasu czasu — ScanHarness w trwałej JVM (BATCH) kończył po 1 stronie z rc=0,
# stderr wsadu idzie do /dev/null): niekompletne raz jeszcze osobnym procesem (BATCH=0, 1 wątek — błąd trafia do skan0.log)
stron() { python3 -c "import json,os;f='$O/sk/docs/$1/$1.json';print(len(json.load(open(f))) if os.path.exists(f) else json.load(open('$B/docs/$1/meta.json'))['stron'])"; }
RETRY=""
for d in $B/docs/*/; do ID=$(basename $d); [ -f $O/sk/docs/$ID/$ID.pdf ] || continue
  L=$(find $O/run/b/$ID/work/scan -maxdepth 1 -name "*.lines" 2>/dev/null | wc -l); [ "$L" -lt "$(stron $ID)" ] && RETRY="$RETRY $ID"; done
ZOST=$(( MIN - (SECONDS - T0) / 60 - 5 ))
if [ -n "$RETRY" ] && [ $ZOST -gt 10 ]; then
  echo "ponowienie niekompletnych (BATCH=0, 1 wątek, $ZOST min):$RETRY"
  BATCH=0 WORKERS=1 timeout ${ZOST}m python3 /home/claude/korpus/run_k.py b $RETRY | tail -20 || true
  for ID in $RETRY; do L=$(find $O/run/b/$ID/work/scan -maxdepth 1 -name "*.lines" 2>/dev/null | wc -l)
    echo "== ponowiony $ID: $L / $(stron $ID) stron; błędy skan0.log:"; grep -aiE "exception|error|memory|killed|caused by" $O/run/b/$ID/skan0.log 2>/dev/null | sort | uniq -c | head -6; done
  echo "ponowienie koniec: $(date -u +%T)"
fi
# 09.12: błędy stron ScanHarness (harness łapie wyjątek strony jak aplikacja; r19–r20 urywały ~15% dokumentów) — zbiorczo
B_ST=$(cat $O/run/b/*/skan0.log 2>/dev/null | grep -ac "^BŁĄD STRONY" || true)
: > $O/bledy_stron.tsv   # Z10 strażnika: dokument, błędów stron, pierwszy wyjątek
for d in $O/run/b/*/; do n=$(grep -ac "^BŁĄD STRONY" $d/skan0.log 2>/dev/null || true)
  if [ "${n:-0}" -gt 0 ]; then printf "%s\t%s\t%s\n" "$(basename $d)" "$n" "$(grep -a -m1 "^BŁĄD STRONY" $d/skan0.log | sed -E 's/^BŁĄD STRONY [^:]*: //; s/[0-9]+/N/g' | cut -c1-120)" >> $O/bledy_stron.tsv; fi; done
if [ "${B_ST:-0}" -gt 0 ]; then echo "BŁĘDY STRON: $B_ST (wyjątki):"; cut -f3 $O/bledy_stron.tsv | sort | uniq -c | sort -rn | head -6
  echo "pierwszy stos (kolejność ramek):"; cat $O/run/b/*/skan0.log | grep -a -m1 -A12 "^BŁĄD STRONY" | head -13 | sed -E 's/p[0-9]{3}\.png/pNNN.png/'; fi
# diagnostyka czasu (bez treści dokumentów): kroki przebiegu z czasem i czasy OCR stron
for d in $O/run/b/*/; do echo "== $(basename $d)"; grep -E "^\$|^\[|[0-9]+ s\b" $d/przebieg.log 2>/dev/null | grep -v "^\$ pdftoppm" | cut -c1-140 | sed -E 's|/home/[^ ]*/||g' | tail -25
  grep -h "^\[czas\]" $d/skan*.log 2>/dev/null; grep -hoE "^p[0-9]+: [0-9]+ obszarów, conf [0-9]+, [0-9]+ ms" $d/skan*.log 2>/dev/null | head -8; done
CP=/home/claude/port/tools/hout:$KSTD
# Założenie planu: CAŁE książki (cechy kontekstu książki: powtórzenia, spis, rangi stopni). Dokument bez kompletu stron
# nie wchodzi do danych — strażnik (straznik_b.py) zapisuje go do kolejki następnej rundy i oznacza przebieg na czerwono.
: > $O/kompletnosc.tsv
for d in $B/docs/*/; do ID=$(basename $d); w=$O/run/b/$ID/work/scan
  # stron skanu (rozkładówka = 2 strony źródła na jednym obrazie — skan_b.py ROZKLADOWKI); bez skanu: strony źródła
  N=$(python3 -c "import json,os;f='$O/sk/docs/$ID/$ID.json';print(len(json.load(open(f))) if os.path.exists(f) else json.load(open('$d/meta.json'))['stron'])")
  L=$(find $w -maxdepth 1 -name "*.lines" 2>/dev/null | wc -l)   # nie „ls $w/*.lines”: przy nullglob puste → ls bieżącego katalogu (r17: L=10)
  echo -e "$ID\t$N\t$L" >> $O/kompletnosc.tsv
  if [ "$L" -lt "$N" ]; then echo "NIEKOMPLETNY $ID: $L / $N stron — poza danymi, do kolejki"; rm -rf $O/run/b/$ID/work; continue; fi
  java -Xmx3g -cp $CP CechyKt $w $O/et/$ID.lines.jsonl | tail -1 && \
  python3 $S/etykiety.py $O/wz/$ID.json $O/et/$ID.lines.jsonl $O/sk/docs/$ID/$ID.json $ID $O/et/$ID.jsonl | tail -1 | tee -a $O/etykiety.log
  if [ -n "${E6_ETYKIETY:-}" ] && [ -f $O/et/$ID.jsonl ]; then mkdir -p $O/et6; W6=$O/wz6/$ID.json; [ -f $W6 ] || W6=$O/wz/$ID.json
    python3 $S/etykiety.py $W6 $O/et/$ID.lines.jsonl $O/sk/docs/$ID/$ID.json $ID $O/et6/$ID.jsonl | tail -1 | sed 's/^/E6 /' >> $O/etykiety.log; fi
  rm -f $O/et/$ID.lines.jsonl; rm -rf $(dirname $w)
done
cat $O/et/*.jsonl 2>/dev/null | gzip -9 > $O/dane.jsonl.gz
[ -n "${E6_ETYKIETY:-}" ] && { cat $O/et6/*.jsonl 2>/dev/null | gzip -9 > $O/dane.e6.jsonl.gz; echo "E6: wierszy $(zcat $O/dane.e6.jsonl.gz | wc -l), dokumentów $(find $O/et6 -maxdepth 1 -name "*.jsonl" 2>/dev/null | wc -l)"; }
echo "wierszy: $(zcat $O/dane.jsonl.gz | wc -l), dokumentów kompletnych: $(find $O/et -maxdepth 1 -name "*.jsonl" 2>/dev/null | wc -l)"
