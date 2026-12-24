#!/bin/bash
# Na emulatorze: stara i nowa droga na zmianę, sterta 640 MB (przy 768 app_process nie wstaje: brak ciągłego miejsca na dwie sterty), 180 MB zajęte (słownik aplikacji).
adb root; sleep 5; adb wait-for-device; adb shell "setprop dalvik.vm.heapgrowthlimit 640m; setprop dalvik.vm.heapsize 640m; getprop | grep vm.heap; free -m; ulimit -a | grep -i 'virt\\|mem'"
D=/data/local/tmp/pdf; adb shell mkdir -p $D; adb push w/b.jar w/duzy.pdf w/maly.pdf $D/ | tail -1
adb logcat -c
for r in 1 2; do for p in duzy; do for t in stary strona plik plik+strona; do
  adb shell "cd $D; CLASSPATH=$D/b.jar timeout 600 app_process $D PdfPamiec $D/$p.pdf $t 180 2>&1; echo kod \$?" | cut -c1-400 | tail -6 | sed "s/WYNIK/WYNIK $p/"
done; done; done
adb logcat -d | grep -iE "app_process|AndroidRuntime|DEBUG  |lowmemory|lmkd|art  " | tail -40 | cut -c1-240
