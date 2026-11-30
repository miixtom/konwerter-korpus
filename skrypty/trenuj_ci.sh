#!/bin/bash
# Trening modelu w CI: linie z wydania „dane” (zaszyfrowane) → .lstmf → lstmtraining od naszego modelu → ocena.
# Użycie: trenuj_ci.sh <język pol|eng> <minuty całości> [maks. linii]
# Czas: .lstmf najwyżej 30% budżetu (ile zdąży), trening do końca budżetu minus 20 min na konwersję i ocenę.
# Wynik: wyniki/model_<lg>_<znacznik>.tar.enc (float + int8 + dziennik), wyniki/ocena_<lg>_<znacznik>.txt (jawna, same liczby)
set -u
LG=$1; MIN=$2; MAXL=${3:-400000}
ROOT=$(cd "$(dirname "$0")/.." && pwd); W=$ROOT/praca/tr_$LG; OUTD=$ROOT/wyniki; mkdir -p $W/in $OUTD
SUF=$([ $LG = pol ] && echo _pl || echo _en)
STAMP=$(date -u +%Y%m%d%H%M)
T0=$(date +%s)
# klucze archiwów zaszyfrowanych kluczem publicznym: wydanie „dane” ma klucze.txt.enc (nazwa → klucz, zaszyfrowane
# hasłem KLUCZ; przygotowywane poza CI kluczem prywatnym)
declare -A AK
if [ -s $ROOT/pobrane/klucze.txt.enc ]; then
  while read n k; do AK[$n]=$k; done < <(openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in $ROOT/pobrane/klucze.txt.enc)
fi
dec() { local n=$(basename "$1"); if [ -n "${AK[$n]:-}" ]; then P="${AK[$n]}" openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:P -in "$1"
  else openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in "$1"; fi; }
# 1. linie: wszystkie archiwa linii (stare i nowe), tylko linie tego języka (po identyfikatorze dokumentu)
for f in $ROOT/pobrane/linie_*.tar.enc $ROOT/pobrane/stare_linie_*.tar.enc; do
  [ -s "$f" ] || continue
  d=$W/in/$(basename $f .tar.enc); mkdir -p $d
  # stare_linie_1: linie K5 (N*) zastąpione przez stare_linie_2 (wzorzec z oderwanymi ogonkami poprawiony)
  EX=""; case $(basename $f) in stare_linie_1*) EX="--exclude=linie/trening/N* --exclude=linie/test/N*";; esac
  dec $f | tar xf - -C $d --wildcards "*$SUF*" $EX || echo "nie rozpakowano $f"
  rm -f $f                                  # miejsce na dysku runnera
done
mkdir -p $W/tr $W/te
find $W/in -path "*/trening/*$SUF*.jpg" | shuf --random-source=<(yes) | head -n $MAXL | while read f; do
  b=${f%.jpg}; n=$(echo "$b" | md5sum | cut -c1-12); cp $f $W/tr/$n.jpg; cp $b.gt.txt $W/tr/$n.gt.txt; done
find $W/in -path "*/test/*$SUF*.jpg" | shuf --random-source=<(yes) | head -n 3000 | while read f; do
  b=${f%.jpg}; n=$(basename $b); cp $f $W/te/$n.jpg; cp $b.gt.txt $W/te/$n.gt.txt; done
rm -rf $W/in
echo "linie trening $(find $W/tr -name '*.jpg' | wc -l), test $(find $W/te -name '*.jpg' | wc -l)"
# 2. .lstmf (WordStr, cała linia): pliki .box jednym skryptem, tesseract równolegle — najwyżej 30% budżetu
TDF=$ROOT/modele/float
python3 - $W/tr $W/te <<'PY'
import os, sys
from PIL import Image
for d in sys.argv[1:]:
    for n in os.listdir(d):
        if not n.endswith(".jpg"): continue
        b = os.path.join(d, n[:-4])
        try:
            w, h = Image.open(b + ".jpg").size
            t = open(b + ".gt.txt", encoding="utf-8").readline().strip()
        except Exception:
            continue
        if not t: continue
        open(b + ".box", "w", encoding="utf-8").write(f"WordStr 0 0 {w} {h} 0 #{t}\n\t {w} 0 {w + 1} {h} 0\n")
PY
mk() { OMP_THREAD_LIMIT=1 tesseract $1 ${1%.jpg} --psm 13 --tessdata-dir $TDF -l $LG /usr/share/tesseract-ocr/5/tessdata/configs/lstm.train >/dev/null 2>&1 || true; }
export -f mk; export TDF LG
find $W/te -name '*.jpg' | sort | head -600 | xargs -P $(nproc) -I{} bash -c 'mk {}'
LSTT=$(( MIN * 60 * 30 / 100 - ($(date +%s) - T0) )); [ $LSTT -lt 600 ] && LSTT=600
timeout $LSTT bash -c "find $W/tr -name '*.jpg' | xargs -P $(nproc) -I{} bash -c 'mk {}'" || true
find $W/tr -name '*.lstmf' -size +0 > $W/tr.lst; find $W/te -name '*.lstmf' -size +0 > $W/te.lst
echo ".lstmf trening $(wc -l < $W/tr.lst), ocena $(wc -l < $W/te.lst) (po $(( ($(date +%s) - T0) / 60 )) min)"
[ $(wc -l < $W/tr.lst) -lt 1000 ] && { echo "za mało .lstmf — przerwane"; exit 1; }
# 3. trening od naszego modelu (alfabet rozszerzony — starter z tym samym unicharsetem)
combine_tessdata -e $TDF/$LG.traineddata $W/$LG.lstm >/dev/null
ST=$ROOT/modele/starter/$LG/$LG.traineddata
TRT=$(( MIN * 60 - ($(date +%s) - T0) - 1200 )); echo "trening: $((TRT / 60)) min"
timeout $TRT lstmtraining --model_output $W/m --continue_from $W/$LG.lstm --traineddata $ST \
  --train_listfile $W/tr.lst --eval_listfile $W/te.lst --max_iterations 10000000 --target_error_rate 0.001 \
  > $W/trening.log 2>&1 || true
grep -E "At iteration|best|New best" $W/trening.log | tail -5
BEST=$(ls $W/m_[0-9]*.checkpoint 2>/dev/null | sort -t_ -k2 -g | head -1); [ -z "$BEST" ] && BEST=$W/m_checkpoint
echo "najlepszy punkt: $BEST"
mkdir -p $W/out
lstmtraining --stop_training --continue_from $BEST --traineddata $ST --model_output $W/out/$LG.traineddata
mkdir -p $W/out/int8; cp $W/out/$LG.traineddata $W/out/int8/; combine_tessdata -c $W/out/int8/$LG.traineddata >/dev/null
cp $W/trening.log $W/out/
# 4. ocena na liniach testowych: obecny model int8 vs nowy int8
{
  echo "ocena $LG $STAMP: $(find $W/te -name '*.jpg' | wc -l) linii testowych"
  python3 $ROOT/skrypty/ocena_linii.py $W/te $ROOT/modele/int8 $LG 3000 | head -2
  python3 $ROOT/skrypty/ocena_linii.py $W/te $W/out/int8 $LG 3000 | head -2
} > $OUTD/ocena_${LG}_$STAMP.txt 2>&1
cat $OUTD/ocena_${LG}_$STAMP.txt
(cd $W && tar cf - out) | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out $OUTD/model_${LG}_$STAMP.tar.enc
ls -la $OUTD
