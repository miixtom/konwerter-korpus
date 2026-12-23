#!/bin/bash
# Źródła wariantów: base = 5.5.1 (jak Tesseract4Android 4.9.0), A = base + src/arch, src/lstm, potrzebne pliki ccutil i odczyt wiersza z 5.5.6 bez zmian wyniku,
# Aq = A + jasność pikseli bez obcinania (4076ec73), B = pełne 5.5.6.
#   przygotuj.sh <katalog roboczy>
set -euo pipefail
W=$1; mkdir -p "$W/src"; cd "$W"
git clone -q --depth 1 -b 4.9.0 https://github.com/adaptech-cz/Tesseract4Android t4a
git clone -q --filter=blob:none https://github.com/tesseract-ocr/tesseract up
G="git -C up"
for v in base A Aq B; do mkdir -p src/$v; done
$G archive 5.5.1 src include VERSION | tar x -C src/base
$G archive 5.5.6 src include VERSION | tar x -C src/B
for v in A Aq; do cp -r src/base/. src/$v/; for d in arch lstm; do rm -rf src/$v/src/$d; cp -r src/B/src/$d src/$v/src/; done
  for f in ccstruct/{imagedata,image}.{cpp,h} ccutil/{serialis,unicharcompress}.{cpp,h} ccutil/helpers.h; do cp src/B/src/$f src/$v/src/$f; done
  $G show bee69e35 -- src/lstm | (cd src/$v && patch -s -R -p1); done
$G show 4076ec73 -- src/lstm | (cd src/A && patch -s -R -p1)
for v in base A Aq B; do sed -e "s/@GENERIC_M[A-Z]*_VERSION@/5/;s/@PACKAGE_VERSION@/x/" src/$v/include/tesseract/version.h.in > src/$v/include/tesseract/version.h
  echo '#define PACKAGE_VERSION "x"' > src/$v/src/api/config_auto.h; done
