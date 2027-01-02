#!/bin/bash
# Jedna część oceny na dokumentach „dobor”: diag_przebieg.sh <część> <części>. Tryby: pol+eng (jak ocena K8) i sam model języka książki (jak aplikacja po rozpoznaniu języka).
# KONF: plik ustawień (domyślnie diag.conf). TRYBY=app: tylko tryby aplikacji, angielskie samym eng, polskie stare pol+eng; współczesne polskie pominięte.
# j/: same liczby; z/: zrzuty zaszyfrowane certyfikatem podglądu (ZRZUTY=0 wyłącza).
set -euo pipefail
S=$1; NS=$2; . ./${KONF:-diag.conf}; H=$PWD; N=/home/claude/ocena; A=$N/assets; Q=/home/claude/korpus; mkdir -p j z x $Q/k8s/docs $Q/k8n/docs /tmp/zrzut
odsz() { openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in $1; }
[ "${TRYBY:-}" != app ] || rm -f p/*/dok_nowe-pl.tar.enc
for f in $(ls p/*/dok_*.tar.enc); do case $f in *stare*) D=k8s;; *) D=k8n;; esac; mkdir -p x/$D; odsz $f | tar xf - -C x
  for d in x/docs/*/; do i=$(basename $d); [ -e x/$D/$i ] || mv $d x/$D/$i; done; rm -rf x/docs; done
# WSPOLNA=1: jedna pamięć odczytów dla wszystkich wariantów, tylko gdy mają ten sam model OCR (klucz to obraz i języki)
# TYLKO: lista dzieł do podglądu (reszta dokumentów pominięta)
[ -z "${TYLKO:-}" ] || for d in x/k8?/*/; do i=$(basename $d); case " $TYLKO " in *" $(sed -E 's/p[0-9]+$//' <<<"$i") "*) ;; *) rm -rf $d;; esac; done
for D in k8s k8n; do [ -d x/$D ] || continue; ls x/$D | sort | awk -v s=$S -v n=$NS 'NR % n == s' | while read d; do mv x/$D/$d $Q/$D/docs/; done; done; rm -rf x
[ -z "${BEZ:-}" ] || while read i; do rm -rf $Q/k8?/docs/$i; done < $BEZ
# miary K5 wymagają pola „rodzaj”; połowa bez dokumentów danego rodzaju jest poprawna (nullglob)
python3 -c "
import glob, json
for f in glob.glob('$Q/k8?/docs/*/meta.json'): m = json.load(open(f)); m.setdefault('rodzaj', 'artykuł'); json.dump(m, open(f, 'w'), ensure_ascii=False)"; shopt -s nullglob
model() { [ -s /tmp/$1 ] || gh release download modele -R $R -p $1 -D /tmp; rm -rf /tmp/m; mkdir /tmp/m; odsz /tmp/$1 | tar xf - -C /tmp/m; }
model model_k8-obecny.tar.enc; mkdir -p /tmp/baza; cp /tmp/m/out/int8/*.traineddata /tmp/baza/; [ -s /tmp/baza/pol.traineddata ] && [ -s /tmp/baza/eng.traineddata ]
W=""; for mm in $MODELE; do n=${mm%%=*}; a=${mm#*=}; mkdir -p /home/claude/td/$n; cp /tmp/baza/* /home/claude/td/$n/; if [ "$a" != "-" ]; then pk=${a#*#}; [ "$pk" != "$a" ] || pk=; model ${a%%#*}; [ "$pk" != ost ] || pk=$(cut -d' ' -f1 /tmp/m/mig/punkty.txt)
  [ -z "$pk" ] || [ -d /tmp/m/mig/$pk ] || pk=$(cut -d' ' -f1 /tmp/m/mig/punkty.txt)
  cp /tmp/m/$([ -n "$pk" ] && echo mig/$pk || echo out/int8)/eng.traineddata /home/claude/td/$n/; fi; md5sum /home/claude/td/$n/*; done
mv $Q/liczby_dok.py $Q/liczby_dok_org.py; [ -z "${MIARA:-}" ] || bash skrypty/miara_liczb.sh "$MIARA" $Q/liczby_dok_org.py; cp skrypty/liczby_zrzut.py $Q/liczby_dok.py; cd $Q
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 WORKERS=4 HOUT=hout PTOOLS=$N/nowa KSTD=$N/stdlib.jar DICT=$A/dict LAYMODEL=$A/layout/layout_cdla.onnx TABMODEL=$A/tables/tabstrukt.onnx \
  ROLEMODEL=$A/roles TABMODE=k TABKEEP=90 INVGATE=on LAYCACHE=/tmp/laycache TABCACHE=/tmp/tabcache KEEPWORK=1 LINEDUMP=1 ZRZUT=/tmp/zrzut
przeb() { # wersja model języki [filtr dokumentów]
  local Z="ZM_${1%@eng}"; Z=${!Z:-}      # ZM_<wariant>: dodatkowe zmienne programu testowego (próba bez treningu)
  for K in k8s k8n; do L=$(ls $K/docs | grep -E "${4:-.}" || true); [ -n "$L" ] || { mkdir -p $K/run/$1; continue; }
    LANGS=$3 TD=/home/claude/td/$2 KDOCS=$Q/$K/docs KRUN=$Q/$K/run OCRC=/tmp/ocrc/$([ -n "${WSPOLNA:-}" ] && echo wspolna || echo $1)/$K timeout 100m env $Z python3 run_k.py $1 $L | grep -vc 'rc=0' || true; done; W="$W $1"; }
mkdir -p /tmp/ocrc
# ZNAK: znak śmieci skanu znika z odczytu, zanim zobaczy go aplikacja (tak będzie na telefonie); modele bez niego działają bez zmian
[ -z "${ZNAK:-}" ] || { mkdir -p /home/claude/bin; sed "s#@T@#$(command -v tesseract)#; s#@Z@#$ZNAK#g" $H/skrypty/tesseract_bez_znaku.sh > /home/claude/bin/tesseract; chmod +x /home/claude/bin/tesseract; export PATH=/home/claude/bin:$PATH; }
for mm in $MODELE; do n=${mm%%=*}; przeb $n $n pol+eng $([ "${TRYBY:-}" = app ] && echo '_pl(p[0-9]+)?$'); przeb $n@eng $n eng '_en(p[0-9]+)?$'; done
[ "${POLSAM:-1}" = 0 ] || przeb pol@pol obecny pol '_pl(p[0-9]+)?$'
[ "$(ls /tmp/laycache | wc -l)" -gt 0 ] || { echo "::error::model układu nie działał"; exit 1; }
python3 ocena8.py $Q/k8s $Q/k8n $W > /tmp/w.json
python3 - $Q <<'P' > $H/j/wynik_$S.json
import json, os, sys
R = json.load(open("/tmp/w.json"))
for r in R: r["polowa"] = json.load(open(f"{sys.argv[1]}/{'k8s' if r['typ'] == 'stare' else 'k8n'}/docs/{r['id']}/meta.json"))["polowa"]
b = [r for r in R if "brak" in r and not (r["wersja"].endswith("@eng") and r["jezyk"] == "pl" or r["wersja"] == "pol@pol" and r["jezyk"] == "en" or os.environ.get("TRYBY") == "app" and "@" not in r["wersja"] and r["jezyk"] == "en")]
print("bez wyniku:", len(b), "z", len(R), sorted({r["brak"] for r in b}), file=sys.stderr); json.dump(R, sys.stdout, ensure_ascii=False)
if len(b) > len(R) / 10: sys.exit("::error::za dużo dokumentów bez wyniku")
P
cd $H
[ "${ZRZUTY:-1}" = 1 ] || exit 0
# zrzut: teksty, wiersze z położeniem, dziennik obszarów, pewność słów, strona 150 dpi
mkdir -p /tmp/o/str /tmp/o/run; cp -r /tmp/zrzut /tmp/o/teksty; (cd $Q; for K in k8s k8n; do find $K/run -path '*/work/scan/*' \( -name '*.lines' -o -name '*.log' -o -name '*.figs' \) -o -path "$K/run/*" -name wynik.txt; done | tar cf - -T - | tar xf - -C /tmp/o/run)
(cd /tmp/ocrc; find . -name '*.tsv' | tar cf - -T - | tar xf - -C /tmp/o/run)
for K in k8s k8n; do for d in $Q/$K/docs/*/; do i=$(basename $d); pdftoppm -cropbox -r 150 -gray -jpeg -jpegopt quality=60 $d/$i.pdf /tmp/o/str/$i; done; done
cp j/wynik_$S.json /tmp/o/; tar cJf /tmp/o.tar.xz -C /tmp/o .; openssl cms -encrypt -binary -stream -aes256 -outform DER -in /tmp/o.tar.xz -out z/zrzut_${GITHUB_RUN_ID}_$S.cms ${CERT:-dane/czyste/diagnoza/podglad.pem}; ls -la z
gh release upload k8-wyniki z/*.cms -R $R --clobber
