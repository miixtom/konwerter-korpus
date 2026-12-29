#!/bin/bash
# Trening OCR od OFICJALNEGO modelu na czystych liniach: trenuj_czyste.sh <eng|pol> <minuty treningu> <krok uczenia> <znacznik>
# Wejście: x/ (rozpakowane linie po bramce), ofic/ (oficjalne.sh), obecny/ (model aplikacji, tylko porównanie).
# Punkt modelu wybiera część „dobor”; część „test” służy wyłącznie do końcowego pomiaru.
set -euo pipefail
LG=$1; MIN=$2; LR=$3; ZN=$4; W=$PWD/tr; O=$PWD/wyniki; P=$(nproc); mkdir -p $W/tr $W/do $W/te $O $W/out/int8; T0=$(date +%s); min() { echo $(( ($(date +%s) - T0) / 60 )); }
SW=$([ $LG = eng ] && echo en || echo pl); OB=$([ $LG = eng ] && echo pl || echo en)
bash skrypty/starter.sh $PWD/ofic/float/$LG.traineddata $LG dane/czyste/znaki.txt $W/st; ST=$W/st/$LG/$LG.traineddata
python3 - $W $SW $OB $ST <<'PY'
# Skład treningu: cały własny język (stare i nowe), 12% linii drugiego języka (nazwiska, tytuły, cytaty), strony sztuczne.
import glob, os, random, shutil, sys, collections
from PIL import Image
W, sw, ob, st = sys.argv[1:]; rr = random.Random(7); al = set("".join(l.split(" ")[0] for l in open(os.path.dirname(st) + "/" + os.path.basename(st)[:3] + ".unicharset", encoding="utf-8").read().split("\n")[1:] if l and not l.startswith("NULL")) + " ")
def grupa(f): b = os.path.basename(f); return "sz" if b.startswith("SZ-") else ("s" if b.startswith("WS-") else "n") + "-" + b.rsplit("_", 2)[0].rstrip("abc")[-2:]
poza = collections.Counter()
def bierz(cz):
    G = collections.defaultdict(list)
    for f in sorted(glob.glob(f"x/**/{cz}/*.jpg", recursive=True)):
        t = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip()
        if set(t) <= al: G[grupa(f)].append(f)
        else: poza[cz] += 1
    [rr.shuffle(v) for v in G.values()]; return G
def kopiuj(L, d, box):
    for f in L:
        b = f"{W}/{d}/{os.path.basename(f)[:-4]}"; shutil.copy(f, b + ".jpg"); t = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip(); open(b + ".gt.txt", "w", encoding="utf-8").write(t + "\n")
        if box: w, h = Image.open(f).size; open(b + ".box", "w", encoding="utf-8").write(f"WordStr 0 0 {w} {h} 0 #{t}\n\t {w} 0 {w + 1} {h} 0\n")
G = bierz("trening"); wl = len(G["s-" + sw]) + len(G["n-" + sw]); k = int(0.06 * wl); wyb = G["s-" + sw] + G["n-" + sw] + G["s-" + ob][:k] + G["n-" + ob][:k] + G["sz"]
kopiuj(wyb, "tr", True); D = bierz("dobor"); kopiuj(D["s-" + sw][:600] + D["n-" + sw][:600], "do", True)
T = bierz("test"); kopiuj([f for v in T.values() for f in v], "te", False)
print("trening:", {k: len(v) for k, v in G.items()}, "wybrane", len(wyb), "| dobór", {k: len(v) for k, v in D.items()}, "| test", {k: len(v) for k, v in T.items()}, "| poza alfabetem", dict(poza))
PY
mk() { OMP_THREAD_LIMIT=1 tesseract $1 ${1%.jpg} --psm 13 --tessdata-dir $PWD/ofic/float -l $LG /usr/share/tesseract-ocr/5/tessdata/configs/lstm.train >/dev/null 2>&1 || true; }; export -f mk; export LG
find $W/tr $W/do -name '*.jpg' | xargs -P $P -I{} bash -c 'mk {}'
python3 - $W <<'PY'
# Równowaga: stare i współczesne po równo; przeniesienia („wszyst-”) co najmniej 12% listy (wniosek z 1.40).
import glob, os, random, sys
W = sys.argv[1]; L = [f for f in glob.glob(W + "/tr/*.lstmf") if os.path.getsize(f)]; b = os.path.basename; S = [f for f in L if b(f).startswith("WS-")]; N = [f for f in L if b(f).startswith("BN-")]; Z = [f for f in L if b(f).startswith("SZ-")]
rr = random.Random(7); m = max(len(S), len(N)); out = sum(([*G * (m // len(G)), *rr.sample(G, m % len(G))] for G in (S, N)), []) + Z
hy = lambda f: open(f[:-6] + ".gt.txt", encoding="utf-8").read().rstrip().endswith("-"); H = [f for f in out if hy(f)]; n0 = len(H) / len(out)
while H and sum(map(hy, out)) < 0.12 * len(out): out += rr.sample(H, min(len(H), max(1, int((0.12 * len(out) - sum(map(hy, out))) / 0.88) + 1)))
rr.shuffle(out); open(W + "/tr.lst", "w").write("\n".join(out) + "\n"); open(W + "/do.lst", "w").write("\n".join(f for f in glob.glob(W + "/do/*.lstmf") if os.path.getsize(f)) + "\n")
print(f"lista: {len(out)}, unikatowych {len(L)} (stare {len(S)}, nowe {len(N)}, sztuczne {len(Z)}); przeniesienia {100 * n0:.1f}% → {100 * sum(map(hy, out)) / len(out):.1f}%")
if min(len(S), len(N)) < int(os.environ.get("MIN_LINII", "2000")): sys.exit("za mało linii")
PY
combine_tessdata -e ofic/float/$LG.traineddata $W/$LG.lstm >/dev/null 2>&1; echo "przygotowanie: $(min) min; trening $MIN min, krok $LR"
timeout $((MIN * 60)) lstmtraining --model_output $W/m --continue_from $W/$LG.lstm --old_traineddata ofic/float/$LG.traineddata --traineddata $ST --learning_rate $LR \
  --train_listfile $W/tr.lst --eval_listfile $W/do.lst --max_iterations 10000000 --target_error_rate 0.0001 > $W/trening.log 2>&1 & TP=$!
k=0; KR=$((MIN * 60 / 7)); [ $KR -ge 20 ] || KR=20; while kill -0 $TP 2>/dev/null; do for _ in $(seq $((KR / 10))); do sleep 10; kill -0 $TP 2>/dev/null || break; done; [ -s $W/m_checkpoint ] && { k=$((k + 1)); cp $W/m_checkpoint $W/pkt_$k.ckpt; }; done; wait $TP || true
grep -oE "At iteration.*skip ratio=[0-9.]+%" $W/trening.log | awk 'NR % 40 == 0' | cut -c1-150 | tail -25; grep -c "Can't encode" $W/trening.log || true
[ $k -gt 0 ] || { tail -20 $W/trening.log; exit 1; }
B=$(ls $W/m_[0-9]*.checkpoint | sort -t_ -k2 -g | head -1); cp $B $W/pkt_naj.ckpt; A=()
for c in $W/pkt_*.ckpt; do n=$(basename $c .ckpt); mkdir -p $W/k/$n; lstmtraining --stop_training --continue_from $c --traineddata $ST --model_output $W/k/$n/$LG.float >/dev/null 2>&1; cp $W/k/$n/$LG.float $W/k/$n/$LG.traineddata; combine_tessdata -c $W/k/$n/$LG.traineddata >/dev/null 2>&1; A+=($n=$W/k/$n); done
python3 skrypty/pomiar_linii.py $W/do $LG 600 $W/dobor.json "${A[@]}" | grep -vE "różnica|rodzaje"
N=$(python3 -c "import json,sys; d=json.load(open('$W/dobor.json')); s={}; [s.setdefault(n,[]).append(r['cer']) for g in d.values() for n,r in g['modele'].items()]; print(min(s,key=lambda n:sum(s[n])))"); echo "wybrany punkt (część dobor): $N"
cp $W/k/$N/$LG.float $W/out/$LG.traineddata; cp $W/k/$N/$LG.traineddata $W/out/int8/; cp $W/trening.log $W/out/
python3 skrypty/pomiar_linii.py $W/te $LG 1500 $O/pomiar_${LG}_$ZN.json oficjalny=ofic/int8 obecny=obecny nowy=$W/out/int8 | tee $O/pomiar_${LG}_$ZN.txt
cp $W/dobor.json $O/dobor_${LG}_$ZN.json; sha256sum $W/out/int8/$LG.traineddata | cut -c1-64 > $O/model_${LG}_$ZN.sha256
tar cf - -C $W out | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out model_${LG}_$ZN.tar.enc; echo "koniec: $(min) min"
