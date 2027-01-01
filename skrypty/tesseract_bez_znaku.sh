#!/bin/bash
# Nakładka na tesseract do oceny: usuwa z odczytu znak śmieci skanu (trening z SMIECI_ZNAK). Sam znak = brak słowa; w środku słowa zostaje odstęp, żeby „12¤34” nie stało się liczbą 1234.
T=@T@; W="${2:-}"
if [ "$W" = - ] || [ "$W" = stdout ]; then "$T" "$@" | awk '{gsub(/(@Z@)+/," "); gsub(/ +/," "); sub(/^ /,""); sub(/ $/,""); print}'; exit ${PIPESTATUS[0]}; fi
"$T" "$@"; k=$?
[ ! -s "$W.tsv" ] || ! grep -q "@Z@" "$W.tsv" || { awk -F'\t' -v OFS='\t' 'index($12,"@Z@") && $1==5 {gsub(/^(@Z@)+|(@Z@)+$/,"",$12); gsub(/(@Z@)+/," ",$12); if ($12=="") next} {print}' "$W.tsv" > "$W.tsv.n" && mv "$W.tsv.n" "$W.tsv"; }
exit $k
