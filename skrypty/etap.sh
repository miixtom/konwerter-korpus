#!/bin/bash
T0=$(date +%s)
zostalo() { local z=$(( 330 * 60 - ($(date +%s) - T0) )); [ $z -lt 300 ] && z=300; echo $z; }
# Jeden shard bazy: pobranie dokumentów → przygotowanie → linie treningowe → archiwa zaszyfrowane.
# Użycie: etap.sh <kategoria> <shard> <liczba_shardów>
#   kategoria: stare-pl | stare-en  (Wikiźródła: skany książek + korekta)
#              nowe-pl  | nowe-en   (Biblioteka Nauki: PDF z warstwą tekstu → skan zniszczony + wzorzec)
# Zmienne: CZAS (min pobierania), RUNDA (numer rundy — rozdziela identyfikatory i losowanie), N (cel na shard),
#          MAXLINII (linii na stronę), KLUCZ (hasło szyfrowania; bez niego archiwa NIE są tworzone).
# Kategorie synt-pl|synt-en: tylko syntetyczne tabele (SYNT sztuk na shard). W nowe-* SYNT>0 dokłada je do tabel.
# Wynik: wyniki/linie_<kat>_r<RUNDA>_<shard>.tar.enc (linie trening+test), wyniki/test_<kat>_r<RUNDA>_<shard>.tar.enc
#        (dokumenty kontrolne do oceny całej aplikacji), wyniki/log_*.txt (jawny dziennik bez treści).
set -u
K=$1; SH=$2; NSH=$3
RUNDA=${RUNDA:-1}; CZAS=${CZAS:-300}; MAXL=${MAXLINII:-15}
ROOT=$(cd "$(dirname "$0")/.." && pwd); W=$ROOT/praca/$K-$SH; OUTD=$ROOT/wyniki
mkdir -p $W $OUTD
LOG=$OUTD/log_${K}_r${RUNDA}_${SH}.txt
TAG="r${RUNDA}s${SH}"
sleep $((SH * 15))          # rozłożenie startów shardów (API Wikimediów)
case $K in
  stare-pl|stare-en)
    L=${K#stare-}
    LANG_K4=$L SHARD=$SH NSHARD=$NSH TAG=$TAG OUT=$W/raw N=${N:-400} C=${C:-2} CIAG=20 CZAS=$CZAS WATKI=${WATKI:-4} \
      ZIARNO=$((2711 + 97 * RUNDA)) NA_AUTORA=${NA_AUTORA:-3} POMIN=$ROOT/dane/pominiete_k4.txt \
      timeout $(( (CZAS + 15) * 60 )) python3 $ROOT/skrypty/pobierz_k4.py > $W/pobierz.log 2>&1 || true
    tail -5 $W/pobierz.log | tee -a $LOG
    # limit zadania CI to 350 min: przygotowanie i linie dostają resztę budżetu (runda 2: 3 shardy przekroczyły limit i przepadły)
    K4DOCS=$W/docs PODZIAL=10 timeout $(( $(zostalo) / 3 )) python3 $ROOT/skrypty/prep_k4.py $W/raw/docs >> $LOG 2>&1 || true
    cp $W/raw/zrodla.jsonl $W/zrodla.jsonl 2>/dev/null; rm -rf $W/raw
    K4DOCS=$W/docs OUT=$W/linie TD=$ROOT/modele/int8 TRENING=100000 TEST=100000 MAXLINII=$MAXL \
      timeout $(zostalo) python3 $ROOT/skrypty/k4_linie.py > $W/linie.log 2>&1 || true
    tail -2 $W/linie.log | tee -a $LOG
    ;;
  nowe-pl|nowe-en)
    L=${K#nowe-}
    OUT=$W SHARD=$SH NSHARD=$NSH N=${N:-260} CZAS=$CZAS RUNDA=$RUNDA JEZYK=$L TEST_FRAC=0.1 OD=${OD:-2012-01-01} \
      POMIN=$ROOT/dane/pominiete_k5.txt python3 $ROOT/skrypty/k5_pobierz.py > $W/pobierz.log 2>&1 || true
    tail -5 $W/pobierz.log | tee -a $LOG
    ZRODLA=$W/docs OUT=$W/linie MAXLINII=$((MAXL * 2)) python3 $ROOT/skrypty/linie.py > $W/linie.log 2>&1 || true
    tail -2 $W/linie.log | tee -a $LOG
    # baza tabel: wycinki tabel ze skanu + struktura z warstwy tekstu (model struktury tabeli)
    python3 $ROOT/skrypty/tabele_wyciag.py $W/docs $W/tabele 2>&1 | tail -2 | tee -a $LOG || true
    [ "${SYNT:-0}" -gt 0 ] && python3 $ROOT/skrypty/tabele_synt.py $W/docs $W/tabele/synt $SYNT $((RUNDA * 1000 + SH)) 2>&1 | tail -2 | tee -a $LOG
    ;;
  synt-pl|synt-en)
    # tylko syntetyczne tabele: mała próbka publikacji jako źródło słownictwa, potem SYNT tabel (domyślnie 3000)
    L=${K#synt-}
    OUT=$W SHARD=$SH NSHARD=$NSH N=${N:-30} CZAS=${CZAS_SLOW:-25} RUNDA=$((RUNDA + 50)) JEZYK=$L TEST_FRAC=0 OD=${OD:-2012-01-01} \
      python3 $ROOT/skrypty/k5_pobierz.py > $W/pobierz.log 2>&1 || true
    tail -2 $W/pobierz.log | tee -a $LOG
    JEZYK=$L python3 $ROOT/skrypty/tabele_synt.py $W/docs $W/tabele/synt ${SYNT:-3000} $((RUNDA * 1000 + 500 + SH)) 2>&1 | tail -2 | tee -a $LOG
    rm -rf $W/docs; mkdir -p $W/docs
    ;;
  *) echo "nieznana kategoria $K"; exit 1 ;;
esac
ND=$(ls $W/docs 2>/dev/null | wc -l); NTR=$(ls $W/linie/trening 2>/dev/null | grep -c jpg); NTE=$(ls $W/linie/test 2>/dev/null | grep -c jpg)
echo "kategoria $K shard $SH: dokumentów $ND, linii trening $NTR, test $NTE" | tee -a $LOG
# Szyfrowanie: hasło KLUCZ (sekret repo), a bez niego — losowy klucz archiwum zaszyfrowany kluczem publicznym RSA
# (modele/publiczny.pem; klucz prywatny jest tylko poza repo). Plik <archiwum>.klucz = klucz archiwum (RSA-OAEP, base64).
if [ -z "${KLUCZ:-}" ]; then
  [ -s $ROOT/modele/publiczny.pem ] || { echo "brak KLUCZ i klucza publicznego — archiwa pominięte"; exit 0; }
  export KLUCZ=$(openssl rand -hex 32); PUB=1
fi
enc() {
  openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out "$1"
  if [ -n "${PUB:-}" ]; then printf '%s' "$KLUCZ" | openssl pkeyutl -encrypt -pubin -inkey $ROOT/modele/publiczny.pem \
      -pkeyopt rsa_padding_mode:oaep -pkeyopt rsa_oaep_md:sha256 | base64 -w0 > "$1.klucz"; fi
}
# rejestr pochodzenia (adres, licencja, autor, tytuł, suma) — jawny, bez treści; bez niego archiwum nie wchodzi do treningu
[ -s $W/zrodla.jsonl ] && cp $W/zrodla.jsonl $OUTD/zrodla_${K}_r${RUNDA}_${SH}.jsonl
# linie: trening + test
(cd $W && tar cf - linie) | enc $OUTD/linie_${K}_r${RUNDA}_${SH}.tar.enc
[ -d $W/tabele ] && [ "$(ls $W/tabele | head -1)" ] && (cd $W && tar cf - tabele) | enc $OUTD/tabele_${K}_r${RUNDA}_${SH}.tar.enc
# dokumenty kontrolne (podział „kontrola”) — do oceny całej aplikacji; skany dokumentów treningowych nie są przechowywane
python3 - "$W/docs" "$W/test_docs" <<'EOF'
import os, sys, json, shutil
src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True); n = 0
for ID in sorted(os.listdir(src)) if os.path.isdir(src) else []:
    m = f"{src}/{ID}/meta.json"
    if os.path.exists(m) and json.load(open(m, encoding="utf-8")).get("podzial") == "kontrola":
        shutil.copytree(f"{src}/{ID}", f"{dst}/{ID}"); n += 1
print("dokumentów kontrolnych:", n)
EOF
(cd $W && tar cf - test_docs) | enc $OUTD/test_${K}_r${RUNDA}_${SH}.tar.enc
ls -la $OUTD | tee -a $LOG
