#!/bin/bash
# Średnia wag dwóch losowań tego samego przepisu: zupa.sh <nowa paczka bez .tar.enc> <paczka A> <paczka B>. Paczki z etapy.sh (fl/sr4 = float). Wynik jak po treningu: mig/sr4 (int8) i fl/sr4.
set -euo pipefail
N=$1; shift; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; M=$T/w; mkdir -p $M/mig/sr4 $M/fl; L=()
for a in "$@"; do gh release download modele -R $R -p $a.tar.enc -D $T; mkdir $T/$a; openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in $T/$a.tar.enc | tar xf - -C $T/$a; combine_tessdata -e $T/$a/fl/sr4.traineddata $T/$a/eng.lstm >/dev/null 2>&1; L+=($T/$a/eng.lstm); done
python3 skrypty/srednia_wag.py $T/s.lstm "${L[@]}"; cp $T/$1/fl/sr4.traineddata $M/fl/; combine_tessdata -o $M/fl/sr4.traineddata $T/s.lstm >/dev/null 2>&1; cp $M/fl/sr4.traineddata $M/mig/sr4/eng.traineddata; combine_tessdata -c $M/mig/sr4/eng.traineddata >/dev/null 2>&1; echo "sr4 sr4" > $M/mig/punkty.txt
tar cf - -C $M mig fl | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out $T/$N.tar.enc; gh release upload modele $T/$N.tar.enc -R $R --clobber; echo "$N gotowa"
