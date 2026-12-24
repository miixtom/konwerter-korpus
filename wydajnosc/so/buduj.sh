#!/bin/bash
# libtesseract.so (arm64-v8a) dla aplikacji: Tesseract4Android 4.9.0 (Tesseract 5.5.1) z szybszymi obliczeniami sieci z 5.5.6
# (NEON, SDOT, i8mm). Wynik OCR ma być identyczny z oryginałem. Licencja obu projektów: Apache-2.0.
# Świadomie pominięte z 5.5.6, bo zmieniają wynik: analiza układu strony, jasność pikseli bez obcinania (4076ec73), ramki słów (bee69e35).
#   buduj.sh <katalog NDK 27.2.12479018> <katalog roboczy> [wyjście .so]
set -euo pipefail
TU=$(cd "$(dirname "$0")" && pwd)
NDK=$1; W=$2; OUT=${3:-$(cd "$(dirname "$0")/../.." && pwd)/app/src/main/jniLibs/arm64-v8a/libtesseract.so}
T4A=15c534717b1cb58261b58d4e4c1200c7f81f668c; STARY=3b7c70e34dea179549ed3e995872e2e019eb8477; NOWY=fd17c671c51d6f752f5497345b8cd789297042a6
grep -q 'Pkg.Revision = 27.2.12479018' "$NDK/source.properties" || { echo "Potrzebny NDK 27.2.12479018 (r27c)"; exit 1; }
mkdir -p "$W"; W=$(cd "$W" && pwd); rm -rf "$W/t4a" "$W/up" "$W/o" "$W/n"
git clone -q https://github.com/adaptech-cz/Tesseract4Android "$W/t4a" && git -C "$W/t4a" checkout -q $T4A
git clone -q --filter=blob:none https://github.com/tesseract-ocr/tesseract "$W/up"
C="$W/t4a/tesseract4android/src/main/cpp"; T="$C/tesseract/src/src"; mkdir "$W/n"
git -C "$W/up" archive $NOWY src | tar x -C "$W/n"
# reszta silnika musi być dokładnie z 5.5.1
mkdir "$W/o"; git -C "$W/up" archive $STARY src | tar x -C "$W/o"; diff -rq "$W/o/src/textord" "$T/textord"; diff -rq "$W/o/src/ccmain" "$T/ccmain"; rm -rf "$W/o"
for d in arch lstm; do rm -rf "$T/$d"; cp -r "$W/n/src/$d" "$T/"; done
for f in ccstruct/{imagedata,image}.{cpp,h} ccutil/{serialis,unicharcompress}.{cpp,h} ccutil/helpers.h; do cp "$W/n/src/$f" "$T/$f"; done
for c in bee69e35 4076ec73; do git -C "$W/up" show $c -- src/lstm | (cd "$T/.." && patch -s -R -p1); done
# Przyspieszenia poza siecią, też bez zmiany wyniku. Gotowe z 5.5.6: iteratory wyniku, siatka układu strony, histogram pików, próg czerni w NEON.
for c in fb87a84b 2cd9955e 1c0381fa 1d9b7d4a; do git -C "$W/up" show $c -- src | (cd "$T/.." && patch -s -p1); done
git -C "$W/up" show 9e26afd2 -- src/ccmain/thresholder.cpp src/ccmain/thresholder.h | (cd "$T/.." && patch -s -p1)
# Własne (szybsze.patch): histogram wszystkich kanałów naraz, szarość liczona raz, bilans odstępów liter i liczenie pikseli na bitach,
# początek wiersza bez czytania całej strony od nowa, tablice tanh/logistic czytane parami,
# wybór SDOT albo i8mm według pomiaru na danym telefonie (oba dają ten sam wynik).
patch -s -p1 -d "$T/.." < "$TU/szybsze.patch"; find "$T" -name '*.orig' -delete
python3 - "$C/tesseract/CMakeLists.txt" <<'P'
import sys
p = sys.argv[1]; s = open(p).read(); a = "        ${TESS_PATH}arch/dotproductneon.cpp\n        )"
assert s.count(a) == 1
open(p, 'w').write(s.replace(a, a[:-10] + """
        ${TESS_PATH}arch/functionsneon.cpp
        ${TESS_PATH}arch/intsimdmatrixi8mm.cpp
        )
# SDOT i i8mm wykrywane w czasie działania
add_definitions(-DHAVE_GETAUXVAL)"""))
P
cmake -G Ninja -S "$C" -B "$W/o" -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=21 \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_BUILD_TYPE=RelWithDebInfo -DANDROID_SUPPORT_FLEXIBLE_PAGE_SIZES=ON "-DCMAKE_C_FLAGS=-ffile-prefix-map=$W=." "-DCMAKE_CXX_FLAGS=-ffile-prefix-map=$W=." >/dev/null
ninja -C "$W/o" tesseract | tail -1
mkdir -p "$(dirname "$OUT")"; "$NDK"/toolchains/llvm/prebuilt/*/bin/llvm-strip --strip-unneeded -o "$OUT" "$W/o/tesseract/libtesseract.so"
sha256sum "$OUT"
