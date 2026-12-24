#!/bin/bash
# Na emulatorze: stara i nowa droga na zmianę, sterta 768 MB, 180 MB zajęte (słownik aplikacji).
adb root; sleep 5; adb wait-for-device; adb shell "setprop dalvik.vm.heapgrowthlimit 768m; setprop dalvik.vm.heapsize 768m"
D=/data/local/tmp/pdf; adb shell mkdir -p $D; adb push w/b.jar w/duzy.pdf w/maly.pdf $D/ | tail -1
for r in 1 2; do for p in duzy; do for t in stary strona plik plik+strona; do
  adb shell "cd $D; CLASSPATH=$D/b.jar timeout 600 app_process -Xmx768m $D PdfPamiec $D/$p.pdf $t 180 2>&1" | grep -E "WYNIK|rror|xception|limit" | sed "s/WYNIK/WYNIK $p/" | head -5
done; done; done
