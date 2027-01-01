#!/bin/bash
# Punkt startu z rozszerzonym alfabetem, tylko z oficjalnego modelu i langdata_lstm (oba Apache 2.0).
# starter.sh <oficjalny.traineddata> <eng|pol> <plik ze znakami do dodania> <katalog wynikowy>
set -eu
T=$1; LG=$2; Z=$3; W=$4; mkdir -p $W/ld $W/m; B=https://raw.githubusercontent.com/tesseract-ocr
for f in langdata_lstm/07930fd9f246622c26eb5de794d9212ceac432d3/{radical-stroke.txt,Latin.unicharset} langdata/bc528bf11370d6e469190a96e846b71c741425ba/Common.unicharset; do
  curl -sSfL --retry 5 -o $W/ld/${f##*/} $B/$f; done
combine_tessdata -u $T $W/m/$LG. >/dev/null 2>&1
for d in word punc number; do dawg2wordlist $W/m/$LG.lstm-unicharset $W/m/$LG.lstm-$d-dawg $W/m/$d.txt >/dev/null 2>&1; done
unicharset_extractor --output_unicharset $W/m/nowe.unicharset --norm_mode 1 $Z >/dev/null 2>&1
merge_unicharsets $W/m/$LG.lstm-unicharset $W/m/nowe.unicharset $W/m/raz.unicharset >/dev/null 2>&1
set_unicharset_properties -U $W/m/raz.unicharset -O $W/m/wl.unicharset --script_dir $W/ld >/dev/null 2>&1
combine_lang_model --input_unicharset $W/m/wl.unicharset --script_dir $W/ld --words $W/m/word.txt --puncs $W/m/punc.txt --numbers $W/m/number.txt \
  --output_dir $W --lang $LG --version_str "czyste-1" > $W/m/log.txt 2>&1 || { tail $W/m/log.txt; exit 1; }
python3 - $W/m/$LG.lstm-unicharset $W/$LG/$LG.unicharset $Z <<'PY'
import sys, unicodedata
al = lambda f: {l.split(" ")[0] for l in open(f, encoding="utf-8").read().split("\n")[1:] if l}
a, b = al(sys.argv[1]), al(sys.argv[2]); z = {c for c in open(sys.argv[3], encoding="utf-8").read() if not c.isspace()}
print(f"alfabet: oficjalny {len(a)}, nowy {len(b)}; zgubione z oficjalnego: {sorted(a - b)}; niedodane: {sorted(z - b)}")
sys.exit(bool(a - b or z - b))
PY
