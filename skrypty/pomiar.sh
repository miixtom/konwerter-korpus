#!/bin/bash
# Pomiar skuteczności aplikacji (zestaw akceptacyjny, krok 2) — jeden shard: dokumenty planu → (cyfrowy, skan_b, prawdziwy
# skan) × wersje aplikacji (harness hout<wersja>, model ról role<wersja>) → miary (pomiar.py; same liczby, bez treści).
#   WERSJE="145 146" MIN=60 bash pomiar.sh plan.jsonl <shard> <wyjście>
# Każda wersja ma OSOBNĄ pamięć OCR (czas stron porównywalny). Zadanie bez wyniku nie ginie: wiersz z rc=brak (M1).
set -u; shopt -s nullglob
PLAN=$1; SH=$2; O=$(realpath -m $3); H=/home/claude; A=$H/apk/assets; S=$H/struktura; K=$(cd "$(dirname "$0")" && pwd)
mkdir -p $O; : > $O/braki.tsv
BRAK=""; for v in $WERSJE; do for f in $H/port/tools/hout$v/PortKt.class $H/role$v/model.txt; do [ -e $f ] || BRAK="$BRAK ${f#$H/}"; done; done
for f in $H/port/tools/dout/Dump2Kt.class $H/korpus/run_k.py $S/wzorzec.py $S/skan_b.py $A/tessdata $A/dict/pl_forms.txt; do [ -e $f ] || BRAK="$BRAK ${f#$H/}"; done
if [ -n "$BRAK" ]; then echo "BRAK NARZĘDZI:$BRAK"; echo "$BRAK" > $O/brak_narzedzi.txt; fi
python3 - "$PLAN" "$SH" > $O/moje.tsv <<'PY'
import sys, json, urllib.parse
for l in open(sys.argv[1]):
    p = json.loads(l)
    # p2: adresy IA ze spacjami („ao185_Czego chcemy.pdf”) — curl odrzuca (URL rejected), requests w pula.py koduje sam
    u = urllib.parse.quote(p["url"], safe=":/?=&%#~+,;@!$'()*")
    if p["shard"] == int(sys.argv[2]): print("\t".join([p["id"], u, p["sha1"], p["kategoria"], p["jezyk"], " ".join(p["tryby"]), str(p["stron_plan"])]))
PY
echo "shard $SH: $(wc -l < $O/moje.tsv) dokumentów"
while IFS=$'\t' read -r ID URL SHA KAT JZ TRYBY N; do
  [ -f $O/brak_narzedzi.txt ] && break
  d=$O/pdf/$ID; mkdir -p $d
  curl -sSL --retry 3 --max-time 900 -o $d/full.pdf "$URL" || { echo -e "$ID\tpobranie" >> $O/braki.tsv; continue; }
  [ "$(sha1sum < $d/full.pdf | cut -c1-40)" = "$SHA" ] || { echo -e "$ID\tsha1 (plik w źródle zmieniony)" >> $O/braki.tsv; continue; }
  python3 -c "
import sys; from pypdf import PdfReader, PdfWriter
r = PdfReader(sys.argv[1]); w = PdfWriter()
for p in r.pages[:int(sys.argv[3])]: w.add_page(p)
w.write(sys.argv[2])" $d/full.pdf $d/c.pdf $N 2>/dev/null || { echo -e "$ID\tprzycięcie do $N stron" >> $O/braki.tsv; continue; }
  rm -f $d/full.pdf
  for t in $TRYBY; do mkdir -p $O/d_$t/$ID; done
  if [[ " $TRYBY " == *" cyfrowy "* ]]; then
    cp $d/c.pdf $O/d_cyfrowy/$ID/$ID.pdf
    WZ_FIGURY=1 python3 $S/wzorzec.py $d/c.pdf $d/wz.json > /dev/null 2>&1 || echo -e "$ID\twzorzec" >> $O/braki.tsv
    timeout 600 python3 -c "
import sys, json, pdfplumber
n = 0; tabs = []   # 09.12: też zawartość tabel (wiersze komórek) — wzorzec miary TEDS (OmniDocBench)
with pdfplumber.open(sys.argv[1]) as pdf:
    for pg in pdf.pages:
        for t in pg.find_tables():
            if len(t.rows) >= 2 and len(t.rows[0].cells) >= 2:
                n += 1
                try: tabs.append(t.extract())
                except Exception: tabs.append(None)
json.dump(tabs, open(sys.argv[2], 'w'), ensure_ascii=False)
print(n)" $d/c.pdf $d/tabele.json > $d/tabele.txt 2>/dev/null || rm -f $d/tabele.txt $d/tabele.json
    # ilustracje wzorca: obrazy ≥ 3% strony (bez powtórzeń na stronie; grafika wektorowa poza miarą — p2: strony_grafika
    # wzorca liczy każdą kreskę, tysiące „ilustracji”)
    timeout 600 python3 -c "
import sys, pdfplumber
n = 0
with pdfplumber.open(sys.argv[1]) as pdf:
    for pg in pdf.pages:
        A = float(pg.width * pg.height); seen = set()
        for im in pg.images:
            b = (round(im['x0']), round(im['top']), round(im['x1']), round(im['bottom']))
            if b not in seen and (im['x1'] - im['x0']) * (im['bottom'] - im['top']) >= 0.03 * A: seen.add(b)
        n += len(seen)
print(n)" $d/c.pdf > $d/ilustracje.txt 2>/dev/null || rm -f $d/ilustracje.txt
    ROZKLADOWKI=0.3 MARGINESY=0.3 python3 $S/skan_b.py $d/c.pdf $O/d_skan/$ID/$ID.pdf $(echo $ID | cksum | cut -d' ' -f1) > /dev/null 2>&1 \
      || { echo -e "$ID\tskan_b" >> $O/braki.tsv; rm -rf $O/d_skan/$ID; }
  else cp $d/c.pdf $O/d_skan_rz/$ID/$ID.pdf; fi
done < $O/moje.tsv
export PREP=off TD=$A/tessdata DICT=$A/dict LAYMODEL=$A/layout/layout_cdla.onnx TABMODEL=$A/tables/tabstrukt.onnx TABMODE=k INVGATE=on \
  OMP_THREAD_LIMIT=1 WORKERS=1 KSTD=$H/kc/kotlinc/lib/kotlin-stdlib.jar
[ -f $O/brak_narzedzi.txt ] || for v in $WERSJE; do for t in cyfrowy skan skan_rz; do
  [ -n "$(ls $O/d_$t 2>/dev/null)" ] || continue
  echo "harness $v $t start $(date -u +%T)"
  KDOCS=$O/d_$t KRUN=$O/run_$t OCRC=$O/ocr_${v}_$t LAYCACHE=$O/ocr_${v}_$t/lay TABCACHE=$O/ocr_${v}_$t/tab HOUT=hout$v ROLEMODEL=$H/role$v env $( [ -d $H/port/v$v ] && echo PTOOLS=$H/port/v$v HOUT=hout ) \
    timeout ${MIN}m python3 $H/korpus/run_k.py v$v 2>&1 | tail -30
done; done
: > $O/zadania.tsv
while IFS=$'\t' read -r ID URL SHA KAT JZ TRYBY N; do for v in $WERSJE; do for t in $TRYBY; do
  WZ=-; [ "$t" != skan_rz ] && [ -f $O/pdf/$ID/wz.json ] && WZ=$O/pdf/$ID/wz.json
  # skan_b z rozkładówkami: 2 strony źródła na obrazie → strony skanu = strony PDF-u skanu (p1: M1 „8/16” to nie braki)
  NS=$N; [ "$t" = skan ] && [ -f $O/d_skan/$ID/$ID.pdf ] && NS=$(python3 -c "import sys;from pypdf import PdfReader;print(len(PdfReader(sys.argv[1]).pages))" $O/d_skan/$ID/$ID.pdf 2>/dev/null || echo $N)
  echo -e "$O/run_$t/v$v/$ID\t$WZ\t$ID\t$t\t$v\t$KAT\t$NS\t$JZ" >> $O/zadania.tsv
done; done; done < $O/moje.tsv
SLOWNIK=$A/dict/pl_forms.txt python3 $K/pomiar.py $O/zadania.tsv > $O/wyniki.jsonl
echo "wyników: $(wc -l < $O/wyniki.jsonl), braków: $(wc -l < $O/braki.tsv)"
