#!/bin/bash
# Linie „dobor” zwykłe, celowo osłabione i zaśmiecone: linie_diag.sh <katalog linii dobor> <wynik.txt> nazwa=tessdata ... Wypisuje same liczby.
# ⚠ Osłabia i zaśmieca ten sam generator co w treningu, więc to diagnostyka, a nie dowód jakości; rozstrzygają dokumenty w całej aplikacji.
# SMIECI_GRUPY to ustawienie treningu: tu śmieci dostają wszystkie grupy, inaczej współczesne linie wypadały z pomiaru (uwaga Codexa w #28).
set -euo pipefail
D=$1; O=$2; shift 2; : > $O; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
for r in zwykle slabe smieci; do mkdir $T/$r; for f in $D/*.jpg; do cp $f ${f%.jpg}.gt.txt $T/$r/; done; done
python3 skrypty/slaby_tekst.py $T/slabe 1 > /dev/null; env -u SMIECI_GRUPY python3 skrypty/smieci_linii.py $T/smieci 1 > /dev/null
find $T/slabe -name '*.jpg' ! -name '*zw.jpg' -delete; find $T/smieci -name '*.jpg' ! -name '*zs.jpg' -delete
for r in zwykle slabe smieci; do echo "=== $r" | tee -a $O; python3 skrypty/pomiar_linii.py $T/$r eng 1200 $T/$r.json "$@" | grep -E '^##|CER' | tee -a $O; done
