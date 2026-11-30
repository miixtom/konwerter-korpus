#!/bin/bash
# Dotrenowanie modelu Tesseract (LSTM) na parach linia+tekst z linie.py.
# Użycie: trenuj.sh <katalog_linii> <katalog_wyjścia> [iteracje] [język]
#   wynik: <wyj>/<język>_k.traineddata (+ ocena CER na liniach testowych: base vs dotrenowany)
set -e
L=${1:-/home/claude/korpus/trening/linie}; O=${2:-/home/claude/korpus/trening/model}; IT=${3:-3000}; LG=${4:-pol}
TD=${TD:-/home/claude/buss/apk/assets/tessdata}
mkdir -p $O
export OMP_THREAD_LIMIT=1
# 1. pliki .box (WordStr — cała linia jednym ciągiem) i .lstmf
mk() {
  f=$1; b=${f%.jpg}; [ -s $b.lstmf ] && return
  read W H < <(python3 -c "from PIL import Image;i=Image.open('$f');print(i.width,i.height)")
  t=$(head -n1 $b.gt.txt)
  printf 'WordStr 0 0 %d %d 0 #%s\n\t %d 0 %d %d 0\n' $W $H "$t" $W $((W+1)) $H > $b.box
  tesseract $f $b --psm 13 --tessdata-dir $TD -l $LG /usr/share/tesseract-ocr/5/tessdata/configs/lstm.train >/dev/null 2>&1 || true
}
export -f mk; export TD LG
for s in trening test; do
  ls $L/$s/*.jpg | xargs -P 2 -I{} bash -c 'mk {}'
  ls $L/$s/*.lstmf > $O/$s.lst 2>/dev/null || true
  echo "$s: $(wc -l < $O/$s.lst) linii .lstmf"
done
# 2. model bazowy → .lstm, trening od niego
combine_tessdata -e $TD/$LG.traineddata $O/$LG.lstm >/dev/null
lstmtraining --model_output $O/${LG}_k --continue_from $O/$LG.lstm --traineddata $TD/$LG.traineddata \
  --train_listfile $O/trening.lst --eval_listfile $O/test.lst --max_iterations $IT --target_error_rate 0.002 2>&1 | grep -E "At iteration|Finished|best" | tail -15
lstmtraining --stop_training --continue_from $O/${LG}_k_checkpoint --traineddata $TD/$LG.traineddata --model_output $O/${LG}_k.traineddata
ls -la $O/${LG}_k.traineddata
