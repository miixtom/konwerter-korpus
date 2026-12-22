#!/bin/bash
# Pary stara/nowa wersja na emulatorze, bez instalowania APK. W logu tylko czasy, nazwy publicznych próbek i skróty wyników.
set -euo pipefail
D=$1; T=/data/local/tmp/kpdf; W=$2; mkdir -p "$W"
adb shell "rm -rf $T; mkdir -p $T"; adb push "$D/dane/." $T/ >/dev/null
adb shell getprop ro.build.version.release; adb shell cat /proc/meminfo | head -1; adb shell nproc
adb shell chmod 444 $T/stary.jar $T/nowy.jar $T/zasoby.zip   # Android 14 nie ładuje kodu z pliku do zapisu
run() { # wersja tryb nr pliki
  local v=$1 t=$2 n=$3; shift 3
  adb logcat -c || true
  adb shell "cd $T && CLASSPATH=$T/$v.jar app_process -Xmx512m -Djava.library.path=$T/lib $T AndroidBenchKt $t $T $T/w-$v-$t.txt $* 2>&1" > "$W/surowe.txt" || true
  sed 's/\r$//' "$W/surowe.txt" | { grep -a "^CZAS\|^STR" || true; } | sed "s/^/$v $t $n /" | tee -a "$W/czasy.txt"
  if ! grep -qa "^CZAS szczyt" "$W/surowe.txt"; then
    echo "::error::$v $t $n bez wyniku"; grep -av "^CZAS\|^STR" "$W/surowe.txt" | tail -25; adb logcat -d '*:E' | grep -a "AndroidRuntime\|DEBUG\|linker\|art " | tail -40; exit 1; fi; }
J=$(cd "$D/dane/probki"; ls *.jpg | sed "s#^#$T/probki/#" | tr '\n' ' '); P=$(cd "$D/dane/probki"; ls *.pdf | sed "s#^#$T/probki/#" | tr '\n' ' ')
for n in 1 2 3 4 5; do
  if (( n % 2 )); then K="stary nowy"; else K="nowy stary"; fi
  for v in $K; do run $v cyfrowe $n $P; done; for v in $K; do run $v skan $n $J; done
  for t in cyfrowe skan; do adb shell "cmp $T/w-stary-$t.txt $T/w-nowy-$t.txt && echo IDENTYCZNE $t" | tee -a "$W/czasy.txt"; done
done
grep -c IDENTYCZNE "$W/czasy.txt" | grep -qx 10
