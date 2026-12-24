#!/bin/bash
# Na emulatorze: stara i nowa droga na zmianę, sterta 768 MB, 180 MB zajęte (słownik aplikacji).
D=/data/local/tmp/pdf; adb shell mkdir -p $D; adb push w/b.jar w/duzy.pdf w/maly.pdf $D/ | tail -1
for r in 1 2; do for p in duzy maly; do for t in stary strona plik plik+strona; do
  adb shell "cd $D; CLASSPATH=$D/b.jar timeout 600 app_process -Xmx768m $D PdfPamiec $D/$p.pdf $t 180 2>&1" | grep -E "WYNIK|rror|xception" | sed "s/WYNIK/WYNIK $p/" | head -5
done; done; done
