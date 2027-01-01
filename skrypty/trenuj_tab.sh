#!/bin/bash
# Trening modelu struktury tabeli w CI: tabele_* z wydania „dane” (zaszyfrowane) → tabstrukt.py → ONNX.
# Użycie: trenuj_tab.sh <minuty>   Wynik: wyniki/tabstrukt_<znacznik>.tar.enc (+ ocena_tabstrukt_<znacznik>.txt, jawna)
set -u
MIN=$1
ROOT=$(cd "$(dirname "$0")/.." && pwd); W=$ROOT/praca/tab; OUTD=$ROOT/wyniki; mkdir -p $W/in $OUTD
STAMP=$(date -u +%Y%m%d%H%M)
declare -A AK
if [ -s $ROOT/pobrane/klucze.txt.enc ]; then
  while read n k; do AK[$n]=$k; done < <(openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in $ROOT/pobrane/klucze.txt.enc)
fi
dec() { local n=$(basename "$1"); if [ -n "${AK[$n]:-}" ]; then P="${AK[$n]}" openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:P -in "$1"
  else openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in "$1"; fi; }
for f in $ROOT/pobrane/tabele_*.tar.enc; do
  [ -s "$f" ] || continue
  d=$W/in/$(basename $f .tar.enc); mkdir -p $d
  dec $f | tar xf - -C $d || echo "nie rozpakowano $f"
  rm -f $f
done
# START=<tabstrukt_*.tar.enc z pobrane/>: dalszy trening od tamtego modelu (najlepszy.pt albo ostatni.pt)
if [ -n "${START:-}" ] && [ -s "$ROOT/pobrane/$START" ]; then
  mkdir -p $W/start && dec $ROOT/pobrane/$START | tar xf - -C $W/start && rm -f $ROOT/pobrane/$START
  for c in $W/start/out/najlepszy.pt $W/start/out/ostatni.pt; do [ -s $c ] && { export START=$c; break; }; done
  export LR=${LR:-7e-4}
fi
echo "tabel prawdziwych: $(find $W/in -name '*.json' -not -path '*/synt/*' | wc -l), syntetycznych: $(find $W/in -path '*/synt/*' -name '*.json' | wc -l)"
python3 $ROOT/skrypty/tabstrukt.py trening $W/in $W/out $MIN
python3 $ROOT/skrypty/tabstrukt.py ocena $W/out/tabstrukt.onnx $W/in 2>&1 | tail -1 | tee -a $W/out/ocena.txt
cp $W/out/ocena.txt $OUTD/ocena_tabstrukt_$STAMP.txt
(cd $W && tar cf - out) | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out $OUTD/tabstrukt_$STAMP.tar.enc
ls -la $OUTD
