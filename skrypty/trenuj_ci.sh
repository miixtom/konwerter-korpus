#!/bin/bash
# Trening modelu w CI: linie z wydania „dane” (zaszyfrowane) → .lstmf → lstmtraining od naszego modelu → ocena.
# Użycie: trenuj_ci.sh <język pol|eng> <minuty treningu> [maks. linii]
# Wynik: wyniki/model_<lg>_<znacznik>.tar.enc (float + int8 + dziennik), wyniki/ocena_<lg>_<znacznik>.txt (jawna, same liczby)
set -u
LG=$1; MIN=$2; MAXL=${3:-400000}
ROOT=$(cd "$(dirname "$0")/.." && pwd); W=$ROOT/praca/tr_$LG; OUTD=$ROOT/wyniki; mkdir -p $W/in $OUTD
SUF=$([ $LG = pol ] && echo _pl || echo _en)
STAMP=$(date -u +%Y%m%d%H%M)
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
echo "linie trening $(ls $W/tr | grep -c jpg), test $(ls $W/te | grep -c jpg)"
# 2. .lstmf (WordStr, cała linia)
TDF=$ROOT/modele/float
mk() {
  f=$1; b=${f%.jpg}; [ -s $b.lstmf ] && return
  read Wd Ht < <(python3 -c "from PIL import Image;i=Image.open('$f');print(i.width,i.height)")
  t=$(head -n1 $b.gt.txt)
  printf 'WordStr 0 0 %d %d 0 #%s\n\t %d 0 %d %d 0\n' $Wd $Ht "$t" $Wd $((Wd+1)) $Ht > $b.box
  OMP_THREAD_LIMIT=1 tesseract $f $b --psm 13 --tessdata-dir $TDF -l $LG /usr/share/tesseract-ocr/5/tessdata/configs/lstm.train >/dev/null 2>&1 || true
  rm -f $b.box
}
export -f mk; export TDF LG
ls $W/tr/*.jpg | xargs -P $(nproc) -I{} bash -c 'mk {}'
ls $W/te/*.jpg | head -600 | xargs -P $(nproc) -I{} bash -c 'mk {}'
ls $W/tr/*.lstmf > $W/tr.lst; ls $W/te/*.lstmf > $W/te.lst
echo ".lstmf trening $(wc -l < $W/tr.lst), ocena $(wc -l < $W/te.lst)"
# 3. trening od naszego modelu (alfabet rozszerzony — starter z tym samym unicharsetem)
combine_tessdata -e $TDF/$LG.traineddata $W/$LG.lstm >/dev/null
ST=$ROOT/modele/starter/$LG/$LG.traineddata
timeout $((MIN * 60)) lstmtraining --model_output $W/m --continue_from $W/$LG.lstm --traineddata $ST \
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
  echo "ocena $LG $STAMP: $(ls $W/te | grep -c jpg) linii testowych"
  python3 $ROOT/skrypty/ocena_linii.py $W/te $ROOT/modele/int8 $LG 3000 | head -2
  python3 $ROOT/skrypty/ocena_linii.py $W/te $W/out/int8 $LG 3000 | head -2
} > $OUTD/ocena_${LG}_$STAMP.txt 2>&1
cat $OUTD/ocena_${LG}_$STAMP.txt
(cd $W && tar cf - out) | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out $OUTD/model_${LG}_$STAMP.tar.enc
ls -la $OUTD
