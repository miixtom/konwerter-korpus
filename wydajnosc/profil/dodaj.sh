#!/bin/bash
# dodaj.sh <repozytorium tesseract> <katalog nad src> — przyspieszenia, które nie zmieniają wyniku:
# gotowe z Tesseracta 5.5.6 (iteratory wyniku, siatka układu, histogram pików, próg czerni w NEON) i własna łatka szybsze.patch
# (histogram wszystkich kanałów naraz, szarość liczona raz, bilans komórek na bitach, powrót na początek wiersza bez czytania całej strony).
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd)/szybsze.patch; G=$(cd "$1" && pwd); cd "$2"
for c in fb87a84b 2cd9955e 1c0381fa 1d9b7d4a; do git -C "$G" show $c -- src | patch -s -p1; done
git -C "$G" show 9e26afd2 -- src/ccmain/thresholder.cpp src/ccmain/thresholder.h | patch -s -p1
patch -s -p1 < "$P"; find . -name '*.orig' -delete
