#!/bin/bash
# Trening etapami z malejącym krokiem: etapy.sh <eng|pol> <minuta, po której nie zaczyna kawałka> <znacznik> <starter.traineddata> <czas startu>
# ETAPY="krok:kawałków ..."; KAWALEK=przykładów w kawałku. Każdy kawałek to osobny lstmtraining od punktu poprzedniego, na kolejnych liniach listy tr/tr.lst.
# Stan (stan/): k = ile kawałków za nami, punkt.ckpt, float/ = modele z końca każdego z ostatnich 4 kawałków. Następne zadanie wznawia z tego miejsca; lista musi być ta sama (suma).
# Po ostatnim kawałku: stan/gotowe i model_<język>_<znacznik>.tar.enc: mig/sr4 (średnia wag 4 ostatnich), mig/ost (ostatni), oba int8, oraz fl/ (float obu, do średniej z innym losowaniem).
set -euo pipefail
LG=$1; MIN=$2; ZN=$3; ST=$4; T0=$5; W=$PWD/tr; S=$PWD/stan; O=$PWD/wyniki; mkdir -p $S/float $O; min() { echo $(( ($(date +%s) - T0) / 60 )); }
KR=(); for e in $ETAPY; do for _ in $(seq ${e#*:}); do KR+=(${e%:*}); done; done; N=${#KR[@]}; K=$(cat $S/k 2>/dev/null || echo 0); SU=$(sha256sum < <(sed 's|.*/||' $W/tr.lst) | cut -c1-16)
[ $K = 0 ] || [ "$(cat $S/suma)" = "$SU" ] || { echo "::error::inna lista niż w poprzednim zadaniu"; exit 1; }; echo $SU > $S/suma
echo "etapy: $N kawałków po $KAWALEK, zaczynam od $((K + 1)); lista $(wc -l < $W/tr.lst), suma $SU"; NAJ=0
while [ $K -lt $N ]; do
  t=$(date +%s); [ $(min) -lt $((MIN - NAJ)) ] || { echo "koniec czasu po $K z $N kawałków ($(min) min)"; break; }
  python3 - $W/tr.lst $((K * KAWALEK)) $KAWALEK $W/k.lst <<'P'
import sys; L = open(sys.argv[1]).read().split("\n")[:-1]; a, n = map(int, sys.argv[2:4]); open(sys.argv[4], "w").write("".join(L[(a + i) % len(L)] + "\n" for i in range(n)))
P
  if [ $K = 0 ]; then OD="--continue_from $W/$LG.lstm --old_traineddata $PWD/ofic/float/$LG.traineddata"; else OD="--continue_from $S/punkt.ckpt"; fi
  rm -f $W/e_*; kod=0; OMP_THREAD_LIMIT=${WATKI:-$(nproc)} lstmtraining --model_output $W/e $OD --traineddata $ST --learning_rate ${KR[$K]} --reset_learning_rate --train_listfile $W/k.lst --max_iterations $KAWALEK --target_error_rate 0.0001 > $W/e.log 2>&1 || kod=$?
  # trener potrafi paść przy samym zamykaniu, już po „Finished!”; nauka kawałka jest wtedy pełna
  grep -aq "^Finished!" $W/e.log && grep -aq "Set learning rate to" $W/e.log && [ -s $W/e_checkpoint ] || { echo "::error::kawałek $((K + 1)) przerwany, kod $kod"; tail -20 $W/e.log; exit 1; }
  B=$(grep -aoE 'BCER train=[0-9.]+%' $W/e.log | tail -1); mv $W/e_checkpoint $S/punkt.ckpt; rm -f $W/e_*; K=$((K + 1)); echo $K > $S/k
  if [ $K -gt $((N - 4)) ]; then lstmtraining --stop_training --continue_from $S/punkt.ckpt --traineddata $ST --model_output $S/float/$K.traineddata >/dev/null 2>&1; fi
  d=$(( ($(date +%s) - t + 59) / 60 )); [ $d -le $NAJ ] || NAJ=$d; echo "kawałek $K/$N, krok ${KR[$((K - 1))]}: $B, $d min (razem $(min))"
done
[ $K -ge $N ] || exit 0
M=$W/gotowe; mkdir -p $M/mig/sr4 $M/mig/ost $M/fl; F=$(ls $S/float/*.traineddata | sort -V | tail -4); for f in $F; do combine_tessdata -e $f ${f%.traineddata}.lstm >/dev/null 2>&1; done; OST=$(tail -1 <<<"$F")
python3 skrypty/srednia_wag.py $M/s.lstm $(sed 's/traineddata$/lstm/' <<<"$F"); cp $OST $M/fl/sr4.traineddata; combine_tessdata -o $M/fl/sr4.traineddata $M/s.lstm >/dev/null 2>&1; cp $OST $M/fl/ost.traineddata; rm $M/s.lstm
for x in sr4 ost; do cp $M/fl/$x.traineddata $M/mig/$x/$LG.traineddata; combine_tessdata -c $M/mig/$x/$LG.traineddata >/dev/null 2>&1; done; echo "ost ost" > $M/mig/punkty.txt
tar cf - -C $M mig fl | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out model_${LG}_$ZN.tar.enc; touch $S/gotowe
python3 skrypty/pomiar_linii.py $W/do $LG 1600 $O/do_$ZN.json oficjalny=ofic/int8 obecny=obecny ostatni=$M/mig/ost sr4=$M/mig/sr4 | tee $O/do_$ZN.txt
[ -z "${SMIECI_ZNAK:-}" ] || python3 skrypty/znak_na_tekscie.py $W/do $M/mig/sr4 "$SMIECI_ZNAK" | tee -a $O/do_$ZN.txt
echo "koniec: $(min) min"
