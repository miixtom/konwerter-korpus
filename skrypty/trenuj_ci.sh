#!/bin/bash
# Trening modelu w CI: linie z wydania „dane” (zaszyfrowane) → .lstmf → lstmtraining od naszego modelu → ocena.
# Użycie: trenuj_ci.sh <język pol|eng> <minuty całości> [maks. linii] [wariant mix|stare|nowe]
# Wariant: mix — stare druki i współczesne po równo (stare powtórzone); stare / nowe — 85% swojej grupy, 15% drugiej.
# Grupy: stare = linie_stare-*, stare_linie_1 (dawne K4); nowe = linie_nowe-*, stare_linie_2 (K5).
# Co ~55 min zapis migawki modelu (int8) — wybór punktu po wyniku w aplikacji, nie tylko na liniach.
# Czas: .lstmf najwyżej 30% budżetu (ile zdąży), trening do końca budżetu minus 20 min na konwersję i ocenę.
# Wynik: wyniki/model_<lg>_<znacznik>.tar.enc (float + int8 + dziennik), wyniki/ocena_<lg>_<znacznik>.txt (jawna, same liczby)
set -u
LG=$1; MIN=$2; MAXL=${3:-400000}; WAR=${4:-mix}
ROOT=$(cd "$(dirname "$0")/.." && pwd); W=$ROOT/praca/tr_${LG}_$WAR; OUTD=$ROOT/wyniki; mkdir -p $W/in $OUTD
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
# WYKLUCZ: wzorce nazw archiwów pominiętych (np. "linie_stare-*_r[123]_*" — linie bez przeniesień, sprzed poprawki 1.40)
for f in $ROOT/pobrane/linie_*.tar.enc $ROOT/pobrane/stare_linie_*.tar.enc; do
  [ -s "$f" ] || continue
  skip=0; set -f; WZ=${WYKLUCZ:-}; for wz in ${WZ//,/ }; do case $(basename $f) in $wz) skip=1;; esac; done; set +f
  [ $skip = 1 ] && { echo "pominięte: $(basename $f)"; rm -f $f; continue; }
  d=$W/in/$(basename $f .tar.enc); mkdir -p $d
  # stare_linie_1: linie K5 (N*) zastąpione przez stare_linie_2 (wzorzec z oderwanymi ogonkami poprawiony)
  EX=""; case $(basename $f) in stare_linie_1*) EX="--exclude=linie/trening/N* --exclude=linie/test/N*";; esac
  dec $f | tar xf - -C $d --wildcards "*$SUF*" $EX || echo "nie rozpakowano $f"
  rm -f $f                                  # miejsce na dysku runnera
done
mkdir -p $W/tr $W/te
grupa() { case "$1" in */linie_stare-*|*/stare_linie_1/*) echo s;; *) echo n;; esac; }
find $W/in -path "*/trening/*$SUF*.jpg" > $W/all.txt
grep -E "/linie_stare-|/stare_linie_1/" $W/all.txt | shuf --random-source=<(yes) > $W/s.txt
grep -vE "/linie_stare-|/stare_linie_1/" $W/all.txt | shuf --random-source=<(yes) > $W/n.txt
NS=$(wc -l < $W/s.txt); NN=$(wc -l < $W/n.txt)
case $WAR in
  stare) US=$(( MAXL * 85 / 100 )); UN=$(( MAXL * 15 / 100 ));;
  nowe)  US=$(( MAXL * 15 / 100 )); UN=$(( MAXL * 85 / 100 ));;
  *)     US=$(( MAXL / 2 )); UN=$(( MAXL / 2 ));;
esac
[ $US -gt $NS ] && US=$NS; [ $UN -gt $NN ] && UN=$NN
echo "linie dostępne: stare $NS, nowe $NN; wybrane: stare $US, nowe $UN (wariant $WAR)"
{ head -n $US $W/s.txt | sed 's/^/s /'; head -n $UN $W/n.txt | sed 's/^/n /'; } | shuf --random-source=<(yes) | while read g f; do
  b=${f%.jpg}; n=$g$(echo "$b" | md5sum | cut -c1-12); cp $f $W/tr/$n.jpg; cp $b.gt.txt $W/tr/$n.gt.txt; done
find $W/in -path "*/test/*$SUF*.jpg" | shuf --random-source=<(yes) | head -n 3000 | while read f; do
  b=${f%.jpg}; n=$(grupa "$f")_$(basename $b); cp $f $W/te/$n.jpg; cp $b.gt.txt $W/te/$n.gt.txt; done
rm -rf $W/in
# 1.41: kopie linii z fragmentem sąsiedniego wiersza (SASIAD — udział, domyślnie 0); test: grupa „a” z kopii linii „n”
if [ "${SASIAD:-0}" != "0" ]; then python3 $ROOT/skrypty/sasiad.py $W/tr $SASIAD; python3 $ROOT/skrypty/sasiad.py $W/te 0.25 n_; fi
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
find $W/tr -name '*.lstmf' -size +0 | shuf --random-source=<(yes) > $W/tr0.lst; find $W/te -name '*.lstmf' -size +0 > $W/te.lst
# wagi grup: docelowy udział stare/nowe wg wariantu; mniejsza grupa powtórzona (kopie na liście, bez kopii plików)
python3 - $W/tr0.lst $W/tr.lst $WAR <<'PY'
import sys, os, random
src, dst, war = sys.argv[1:]
L = [l.strip() for l in open(src) if l.strip()]
S = [l for l in L if os.path.basename(l).startswith("s")]; N = [l for l in L if not os.path.basename(l).startswith("s")]
want = {"stare": 0.85, "nowe": 0.15}.get(war, 0.5)          # docelowy udział starych druków
out = list(L)
if S and N:
    cs = len(S) / len(L)
    if cs < want: out += S * min(5, max(0, round(want * len(N) / (1 - want) / len(S)) - 1))
    elif cs > want: out += N * min(5, max(0, round((1 - want) * len(S) / want / len(N)) - 1))
# 1.40: przeniesienia — linie z dywizem na końcu (wzorzec „…-”) co najmniej PRZEN (domyślnie 12%) listy; bez nich
# model gubi dywiz i aplikacja nie skleja wyrazu („wszyst kich”)
def hy(l):
    try: return open(l[:-6] + ".gt.txt", encoding="utf-8").readline().rstrip().endswith("-")
    except OSError: return False
H = [l for l in set(out) if hy(l)]; want_h = float(os.environ.get("PRZEN", "0.12"))
nh = sum(1 for l in out if hy(l)) if H else 0
if H and nh < want_h * len(out):
    k = min(4, round((want_h * len(out) - nh) / (len(H) * (1 - want_h))))
    out += H * max(0, k)
print(f"przeniesienia: {nh} → {sum(1 for l in out if hy(l))} z {len(out)}")
random.Random(7).shuffle(out)
open(dst, "w").write("\n".join(out) + "\n")
s2 = sum(os.path.basename(l).startswith("s") for l in out)
print(f"lista treningowa: {len(out)} (stare {s2}, nowe {len(out) - s2}; unikatowych {len(L)})")
PY
echo ".lstmf trening $(wc -l < $W/tr.lst), ocena $(wc -l < $W/te.lst) (po $(( ($(date +%s) - T0) / 60 )) min)"
[ $(wc -l < $W/tr.lst) -lt 1000 ] && { echo "za mało .lstmf — przerwane"; exit 1; }
# 3. trening od naszego modelu (alfabet rozszerzony — starter z tym samym unicharsetem)
combine_tessdata -e $TDF/$LG.traineddata $W/$LG.lstm >/dev/null
ST=$ROOT/modele/starter/$LG/$LG.traineddata
TRT=$(( MIN * 60 - ($(date +%s) - T0) - 2100 )); echo "trening: $((TRT / 60)) min"
timeout $TRT lstmtraining --model_output $W/m --continue_from $W/$LG.lstm --traineddata $ST \
  --train_listfile $W/tr.lst --eval_listfile $W/te.lst --max_iterations 10000000 --target_error_rate 0.001 \
  > $W/trening.log 2>&1 &
TP=$!; mkdir -p $W/out/migawki; k=0
while kill -0 $TP 2>/dev/null; do
  for _ in $(seq 1 66); do sleep 50; kill -0 $TP 2>/dev/null || break; done
  kill -0 $TP 2>/dev/null || break
  [ -s $W/m_checkpoint ] || continue
  k=$((k + 1)); cp $W/m_checkpoint $W/snap.ckpt
  it=$(grep -oE "At iteration [0-9]+" $W/trening.log | tail -1 | grep -oE "[0-9]+$")
  lstmtraining --stop_training --continue_from $W/snap.ckpt --traineddata $ST --model_output $W/out/migawki/${LG}_$k.traineddata >/dev/null 2>&1 \
    && combine_tessdata -c $W/out/migawki/${LG}_$k.traineddata >/dev/null 2>&1 && echo "migawka $k: iteracja $it ($(( ($(date +%s) - T0) / 60 )) min)"
done
wait $TP || true
grep -E "At iteration|best|New best" $W/trening.log | tail -5
BEST=$(ls $W/m_[0-9]*.checkpoint 2>/dev/null | sort -t_ -k2 -g | head -1); [ -z "$BEST" ] && BEST=$W/m_checkpoint
echo "najlepszy punkt: $BEST"
mkdir -p $W/out
lstmtraining --stop_training --continue_from $BEST --traineddata $ST --model_output $W/out/$LG.traineddata
mkdir -p $W/out/int8; cp $W/out/$LG.traineddata $W/out/int8/; combine_tessdata -c $W/out/int8/$LG.traineddata >/dev/null
cp $W/trening.log $W/out/
# 4. ocena na liniach testowych: obecny model int8 vs nowy int8
{
  echo "ocena $LG $WAR $STAMP: $(find $W/te -name '*.jpg' | wc -l) linii testowych"
  python3 $ROOT/skrypty/ocena_linii.py $W/te $ROOT/modele/int8 $LG 3000 | head -2
  python3 $ROOT/skrypty/ocena_linii.py $W/te $W/out/int8 $LG 3000 | head -2
  for g in s n a; do ls $W/te/${g}_*.jpg >/dev/null 2>&1 || continue; mkdir -p $W/te_$g; for f in $W/te/${g}_*.jpg; do ln -sf $f $W/te_$g/; ln -sf ${f%.jpg}.gt.txt $W/te_$g/; done
    echo "--- grupa $(case $g in s) echo 'stare druki';; n) echo 'współczesne';; *) echo 'sąsiedni wiersz (kopie współczesnych)';; esac): obecny / nowy / migawki"
    python3 $ROOT/skrypty/ocena_linii.py $W/te_$g $ROOT/modele/int8 $LG 1500 | head -1
    python3 $ROOT/skrypty/ocena_linii.py $W/te_$g $W/out/int8 $LG 1500 | head -1
    for m in $W/out/migawki/${LG}_*.traineddata; do [ -s $m ] || continue; d=$W/mg_$(basename $m .traineddata); mkdir -p $d; cp $m $d/$LG.traineddata
      echo -n "$(basename $m): "; python3 $ROOT/skrypty/ocena_linii.py $W/te_$g $d $LG 600 | head -1; done
  done
} > $OUTD/ocena_${LG}_${WAR}_$STAMP.txt 2>&1
cat $OUTD/ocena_${LG}_${WAR}_$STAMP.txt
(cd $W && tar cf - out) | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out $OUTD/model_${LG}_${WAR}_$STAMP.tar.enc
ls -la $OUTD
