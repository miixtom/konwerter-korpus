#!/bin/bash
# Trening OCR od OFICJALNEGO modelu na czystych liniach: trenuj_czyste.sh <eng|pol> <minuty treningu> <krok uczenia> <maly|duzy> <proba|pelny> <znacznik>
# maly: najwyżej 12 500 linii starych i tyle samo współczesnych; duzy: wszystkie. proba: wynik tylko z części „dobor”, bez testu i bez modelu.
# Wejście: x/ (rozpakowane linie po bramce), ofic/ (oficjalne.sh), obecny/ (model aplikacji, tylko porównanie).
# Zmienne próby (drugie podejście): SMIECI=udział linii z kopią ze śmieciami skanu (smieci_linii.py), CYFRY=największy udział linii z cyframi w grupach współczesnych i sztucznych,
# CYFRY_GRUPY=sz: ograniczenie CYFRY tylko w liniach sztucznych; BRZEGI=największy udział linii, których pierwszy albo ostatni wyraz jest samą liczbą (każda grupa osobno);
# SMIECI_GRUPY=stare: śmieci tylko przy starych liniach. MIGAWKI=1 zapisuje wszystkie punkty int8 (zaszyfrowane) i wyłącza wczesne zatrzymanie. Bez nich przepis jest taki jak w pierwszym podejściu.
# Krok uczenia: do 30.12.2026 nie działał, bo brakowało --reset_learning_rate i zostawał krok z oficjalnego modelu (0,001, część warstw 0,0005). STARY_KROK=1 odtwarza tamte przebiegi.
# SLABE=udział linii z kopią o słabym tekście (slaby_tekst.py); ZIARNO=numer losowania składu i kolejności; PRZYKLADY=ile linii ma zobaczyć trener (MIN jest wtedy tylko granicą czasu); PUNKT_CO=co ile linii punkt; WATKI=wątki trenera.
# ETAPY="0.001:8 0.0003:3 ...": krok:kawałków po KAWALEK przykładów; trening prowadzi etapy.sh (malejący krok, stan do wznowienia), bez wyboru punktu. SMIECI_ZNAK, SMIECI_SAME: smieci_linii.py. TRUDNE=liczba sztucznych linii trudnych (sztuczne_trudne.py).
# Punkt modelu wybiera część „dobor”; część „test” służy wyłącznie do końcowego pomiaru.
set -euo pipefail
LG=$1; MIN=$2; LR=$3; ZES=$4; TRYB=$5; ZN=$6; W=$PWD/tr; O=$PWD/wyniki; P=$(nproc); mkdir -p $W/tr $W/do $W/te $O $W/out/int8; T0=$(date +%s); min() { echo $(( ($(date +%s) - T0) / 60 )); }
SW=$([ $LG = eng ] && echo en || echo pl); OB=$([ $LG = eng ] && echo pl || echo en)
cp dane/czyste/znaki.txt $W/znaki.txt; [ -z "${SMIECI_ZNAK:-}" ] || echo "$SMIECI_ZNAK" >> $W/znaki.txt
bash skrypty/starter.sh $PWD/ofic/float/$LG.traineddata $LG $W/znaki.txt $W/st; ST=$W/st/$LG/$LG.traineddata
python3 - $W $SW $OB $ST $ZES $TRYB <<'PY'
# Skład treningu: cały własny język (stare i nowe), 12% linii drugiego języka (nazwiska, tytuły, cytaty), strony sztuczne.
import glob, os, random, shutil, sys, collections
from PIL import Image
W, sw, ob, st, zes, tryb = sys.argv[1:]; ZI = os.environ.get("ZIARNO") or ""; rr = random.Random("sklad" + ZI if ZI else 7); al = set("".join(l.split(" ")[0] for l in open(os.path.dirname(st) + "/" + os.path.basename(st)[:3] + ".unicharset", encoding="utf-8").read().split("\n")[1:] if l and not l.startswith("NULL")) + " ")
def grupa(f): b = os.path.basename(f); return "sz" if b.startswith("SZ-") else ("s" if b.startswith("WS-") else "n") + "-" + b.rsplit("_", 2)[0].rstrip("abc")[-2:]
poza = collections.Counter(); zp = collections.Counter(); znak = os.environ.get("SMIECI_ZNAK") or ""
def spacje(t):
    """Wikiźródła: kursywa i kapitaliki zostawiają odstęp przed znakiem („Rees . Wedded”) i samotny znak na początku wiersza („. Besides”). Wielokropek „. . .” zostaje."""
    import re
    t = re.sub(r"(?<=[\w”’)\]]) ([.,;:!?])(?=\s|$)(?!\s[.])", r"\1", t); return re.sub(r"^[.,;:)] (?=\S{2})", "", t) or t
def tekst(f):
    """Wzorzec linii; przy prawdziwym śmieciu z brzegu (trudne_brzegi.py: …tl, …tp, …tb) ten sam znak co przy sztucznym."""
    t = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip(); k = os.path.basename(f)[:-4].rsplit("_", 1)[-1][-2:]
    if os.path.basename(f).startswith("WS-"): t = spacje(t)
    # wzorzec zaczęty lub zakończony przestankowaniem: OCR widział najpewniej ten sam znak z odstępem, a nie śmieć
    return (znak + " ") * (k in ("tl", "tb") and t[0].isalnum()) + t + (" " + znak) * (k in ("tp", "tb") and t[-1].isalnum()) if znak else t
def bierz(cz):
    G = collections.defaultdict(list)
    for f in sorted(glob.glob(f"x/**/{cz}/*.jpg", recursive=True)):
        t = tekst(f)
        if set(t) <= al: G[grupa(f)].append(f)
        else: poza[cz] += 1; zp.update(set(t) - al)
    r = rr if cz == "trening" else random.Random("stale-" + cz)          # „dobor” i test takie same w każdym wariancie
    [r.shuffle(v) for v in G.values()]; return G
def kopiuj(L, d, box):
    for f in L:
        b = f"{W}/{d}/{os.path.basename(f)[:-4]}"; shutil.copy(f, b + ".jpg"); t = tekst(f); open(b + ".gt.txt", "w", encoding="utf-8").write(t + "\n")
        if box: w, h = Image.open(f).size; open(b + ".box", "w", encoding="utf-8").write(f"WordStr 0 0 {w} {h} 0 #{t}\n\t {w} 0 {w + 1} {h} 0\n")
G = bierz("trening"); wszystkie = {k: len(v) for k, v in G.items()}
cy = float(os.environ.get("CYFRY") or 1)
if cy < 1:                                                          # mniej linii z cyframi: tylko współczesne i sztuczne, w starych jest ich mało
    for k in [k for k in G if k == "sz" or k.startswith("n-") and os.environ.get("CYFRY_GRUPY") != "sz"]:
        C = [f for f in G[k] if any(c.isdigit() for c in open(f[:-4] + ".gt.txt", encoding="utf-8").read())]; B = sorted(set(G[k]) - set(C)); rr.shuffle(B); n = int(cy / (1 - cy) * len(B)); print(k, "z cyfrą", len(C), "→", min(n, len(C)), "bez", len(B)); G[k] = C[:n] + B; rr.shuffle(G[k])
br = float(os.environ.get("BRZEGI") or 1)
if br < 1:                                                          # wiersz zaczęty albo zakończony samą liczbą („1863.”, „[12]”): uczy, że na brzegu stoi cyfra
    import re
    lcz = lambda w: bool(re.fullmatch(r"[^\w\s]*\d+(?:[^\w\s]+\d+)*[^\w\s]*", w))
    def brzeg(f): w = open(f[:-4] + ".gt.txt", encoding="utf-8").read().split(); return lcz(w[0]) or lcz(w[-1])
    for k in list(G): C = [f for f in G[k] if brzeg(f)]; cs = set(C); B = [f for f in G[k] if f not in cs]; n = int(br / (1 - br) * len(B)); print(k, "liczba na brzegu", len(C), "→", min(n, len(C)), "reszta", len(B)); G[k] = C[:n] + B; rr.shuffle(G[k])
ms = int(os.environ.get("MAKS_STARE") or 0)
if ms: G["s-" + sw] = [f for f in G["s-" + sw] if os.path.basename(f)[:-4].rsplit("_", 1)[-1][2:3] == "t"] + [f for f in G["s-" + sw] if os.path.basename(f)[:-4].rsplit("_", 1)[-1][2:3] != "t"][:ms]; print("stare po ograniczeniu", len(G["s-" + sw]))      # wiersze trudne zostają wszystkie
if zes == "maly": G = {k: v[:12500] if k in ("s-" + sw, "n-" + sw) else v for k, v in G.items()}; G = collections.defaultdict(list, G)
wl = len(G["s-" + sw]) + len(G["n-" + sw]); k = int(0.06 * wl); wyb = G["s-" + sw] + G["n-" + sw] + G["s-" + ob][:k] + G["n-" + ob][:k] + G["sz"]
kopiuj(wyb, "tr", True); D = bierz("dobor"); kopiuj(D["s-" + sw][:1600] + D["n-" + sw][:1600], "do", True)
T = bierz("test"); tryb == "pelny" and kopiuj([f for v in T.values() for f in v], "te", False)
print("trening:", wszystkie, "wybrane", len(wyb), "| dobór", {k: len(v) for k, v in D.items()}, "| test", {k: len(v) for k, v in T.items()}, "| poza alfabetem", dict(poza), "znaki (linii):", " ".join(f"{c}×{n}" for c, n in zp.most_common(30)))
PY
# SKANY=udział współczesnych linii z wadami prawdziwych skanów; 0 = samo usunięcie wzorców bez odstępów
[ -z "${SKANY:-}" ] || OFIC=$PWD/ofic/int8 python3 skrypty/skany_w_treningu.py $W/tr $SKANY
[ -z "${SLABE:-}" ] || python3 skrypty/slaby_tekst.py $W/tr $SLABE $O/podglad_slabe.png
[ -z "${SMIECI:-}" ] || python3 skrypty/smieci_linii.py $W/tr $SMIECI $O/podglad.png
mk() { OMP_THREAD_LIMIT=1 tesseract $1 ${1%.jpg} --psm 13 --tessdata-dir $PWD/ofic/float -l $LG /usr/share/tesseract-ocr/5/tessdata/configs/lstm.train >/dev/null 2>&1 || true; }; export -f mk; export LG
find $W/tr $W/do -name '*.jpg' | xargs -P $P -I{} bash -c 'mk {}'
for d in tr do; do a=$(find $W/$d -name '*.jpg' | wc -l); b=$(find $W/$d -name '*.lstmf' -size +0 | wc -l); echo "linie $d: obrazów $a, gotowych $b"; [ $((b * 100)) -ge $((a * 97)) ] || { echo "::error::ponad 3% linii $d bez pliku treningowego"; exit 1; }; done
python3 - $W <<'PY'
# Równowaga: stare i współczesne po równo; przeniesienia („wszyst-”) co najmniej 12% listy (wniosek z 1.40).
import glob, os, random, sys
W = sys.argv[1]; L = sorted(f for f in glob.glob(W + "/tr/*.lstmf") if os.path.getsize(f)); b = os.path.basename; S = [f for f in L if b(f).startswith("WS-")]; N = [f for f in L if b(f).startswith("BN-")]; Z = [f for f in L if b(f).startswith("SZ-")]
if len(S) + len(N) + len(Z) != len(L): sys.exit("linie z nieznanym przedrostkiem: " + str(len(L) - len(S) - len(N) - len(Z)))
ZI = os.environ.get("ZIARNO") or ""; rr = random.Random("lista" + ZI if ZI else 7); m = max(len(S), len(N)); out = sum(([*G * (m // len(G)), *rr.sample(G, m % len(G))] for G in (S, N)), []) + Z
hy = lambda f: open(f[:-6] + ".gt.txt", encoding="utf-8").read().rstrip().endswith("-"); H = [f for f in out if hy(f)]; n0 = len(H) / len(out)
while H and sum(map(hy, out)) < 0.12 * len(out): out += rr.sample(H, min(len(H), max(1, int((0.12 * len(out) - sum(map(hy, out))) / 0.88) + 1)))
rr.shuffle(out); open(W + "/tr.lst", "w").write("\n".join(out) + "\n"); open(W + "/do.lst", "w").write("\n".join(sorted(f for f in glob.glob(W + "/do/*.lstmf") if os.path.getsize(f))) + "\n")
import hashlib, collections
rodz = lambda f: "prawdziwe trudne" if b(f).startswith("WS-") and b(f)[:-6].rsplit("_", 1)[-1][2:3] == "t" else "śmieci" if b(f)[:-6].endswith("zs") else "słabe" if b(f)[:-6].endswith("zw") else "same śmieci" if b(f)[:-6].endswith("zj") else "trudne" if b(f).startswith("SZ-t") else "zwykłe"; ile = int(os.environ.get("PRZYKLADY") or 0) or len(out)
suma = hashlib.sha256("\n".join(map(b, out)).encode()).hexdigest()[:16]; cel = os.environ.get("SUMA_LISTY") or suma
if suma != cel: sys.exit(f"lista {suma} inna niż w porównywanym treningu {cel}")
print("suma listy:", hashlib.sha256("\n".join(map(b, out)).encode()).hexdigest()[:16], f"| pierwsze {min(ile, len(out))}:", dict(collections.Counter(b(f)[:2] + " " + rodz(f) for f in out[:ile]).most_common()))
print(f"lista: {len(out)}, unikatowych {len(L)} (stare {len(S)}, nowe {len(N)}, sztuczne {len(Z)}); przeniesienia {100 * n0:.1f}% → {100 * sum(map(hy, out)) / len(out):.1f}%")
if min(len(S), len(N)) < int(os.environ.get("MIN_LINII", "2000")): sys.exit("za mało linii")
PY
combine_tessdata -e ofic/float/$LG.traineddata $W/$LG.lstm >/dev/null 2>&1; echo "przygotowanie: $(min) min; trening $MIN min, krok $LR"
if [ -n "${ETAPY:-}" ]; then bash skrypty/etapy.sh $LG $MIN $ZN $ST $T0; exit; fi
RL="--reset_learning_rate"; [ -z "${STARY_KROK:-}" ] || RL=
OMP_THREAD_LIMIT=${WATKI:-$P} timeout $((MIN * 60)) lstmtraining --model_output $W/m --continue_from $W/$LG.lstm --old_traineddata ofic/float/$LG.traineddata --traineddata $ST --learning_rate $LR $RL \
  --train_listfile $W/tr.lst --eval_listfile $W/do.lst --max_iterations ${PRZYKLADY:-10000000} --target_error_rate 0.0001 > $W/trening.log 2>&1 & TP=$!
# postęp „z błędem/przykładów/pobranych”; wiersz oceny („At iteration 11457, stage 1”) nie ma ukośników i nie jest postępem
postep() { grep -aoE 'At iteration [0-9]+/[0-9]+/[0-9]+' $W/trening.log | tail -1 | cut -d' ' -f3; }
k=0; naj=999; NK=""; bez=0; KR=$((MIN * 6)); [ $KR -ge 20 ] || KR=20
# trener uczy się dalej w czasie pomiaru: przy wolnym pomiarze następny punkt wypadłby za późno i „sr4” znaczyłoby co innego
rowno() { # numer punktu, przykłady tuż po skopiowaniu
  [ ${PUNKT_CO:-0} -gt 0 ] || return 0; local plan=$(($1 * PUNKT_CO)); [ -z "${PRZYKLADY:-}" ] || [ $plan -le $PRZYKLADY ] || plan=$PRZYKLADY
  [ $2 -le $((plan + PUNKT_CO / 5)) ] || { echo "::error::punkt $1 po $2 przykładach zamiast $plan"; kill $TP 2>/dev/null || true; exit 1; }; }
punkt() { # punkt modelu → int8 → błąd na części „dobor” (średnia grup); zatrzymanie po 4 punktach z rzędu bez poprawy
  k=$((k + 1)); local d=$W/k/$k; mkdir -p $d; cp $W/m_checkpoint $d/c.ckpt
  rowno $k $(przykl)
  lstmtraining --stop_training --continue_from $d/c.ckpt --traineddata $ST --model_output $d/$LG.float >/dev/null 2>&1; cp $d/$LG.float $d/$LG.traineddata; combine_tessdata -c $d/$LG.traineddata >/dev/null 2>&1
  [ -z "${MIGAWKI:-}" ] || combine_tessdata -e $d/$LG.float $d/$LG.lstm >/dev/null 2>&1
  python3 skrypty/pomiar_linii.py $W/do $LG 1600 $d/dobor.json m=$d > /dev/null; local s=$(python3 -c "import json; d=json.load(open('$d/dobor.json')); w=[g['modele']['m']['cer'] for g in d.values()]; print(round(sum(w)/len(w),3), *w)")
  echo "punkt $k ($(min) min, z błędem/przykładów/pobranych $(postep)): dobór $s; liczby złe/dodane $(python3 -c "import json; print(*[f\"{g} {v['modele']['m']['liczby_zle']}/{v['modele']['m']['liczby_dodane']}\" for g,v in json.load(open('$d/dobor.json')).items()])")"
  if python3 -c "exit(not ${s%% *} < $naj)"; then naj=${s%% *}; NK=$k; bez=0; else bez=$((bez + 1)); fi; }
przykl() { local p; p=$(postep) || true; p=${p#*/}; echo ${p%%/*} | grep . || echo 0; }
NAST=${PUNKT_CO:-0}; ZATRZ=
while kill -0 $TP 2>/dev/null; do
  if [ $NAST -gt 0 ] && [ -n "${PRZYKLADY:-}" ] && [ $NAST -ge $PRZYKLADY ]; then break; fi      # ostatni punkt dopiero po zakończeniu trenera, nie dwa razy
  if [ $NAST -gt 0 ]; then while kill -0 $TP 2>/dev/null && [ $(przykl) -lt $NAST ]; do sleep 5; done; kill -0 $TP 2>/dev/null || break; NAST=$((NAST + PUNKT_CO))
  else for _ in $(seq $((KR / 10))); do sleep 10; kill -0 $TP 2>/dev/null || break; done; fi
  [ -s $W/m_checkpoint ] && punkt; [ -n "${MIGAWKI:-}" ] || [ $bez -lt 4 ] || { echo "zatrzymanie: 4 punkty bez poprawy"; ZATRZ=1; kill $TP; break; }; done; KT=0; wait $TP || KT=$?
# lstmtraining potrafi paść przy samym zamykaniu, już po ostatnim punkcie („Finished!”, wątek czytający linie); nauka jest wtedy pełna
if [ $KT != 0 ] && [ -n "${PRZYKLADY:-}" ] && grep -aq "^Finished!" $W/trening.log && [ $(przykl) -ge $PRZYKLADY ]; then echo "trener: awaria przy zamykaniu (kod $KT), wszystkie $PRZYKLADY przykładów zapisane"; KT=0; fi
# 0 = zadana liczba przykładów, 124 = koniec czasu; każdy inny kod to awaria trenera
[ $KT = 0 ] || [ $KT = 124 ] || [ -n "$ZATRZ" ] || { echo "::error::trener przerwany, kod $KT"; tail -20 $W/trening.log; exit 1; }
[ -z "${PRZYKLADY:-}" ] || [ $KT = 0 ] || { echo "::error::za mało czasu: $(przykl) z $PRZYKLADY przykładów"; exit 1; }
[ -n "${STARY_KROK:-}" ] || grep -aq "Set learning rate to" $W/trening.log || { echo "::error::krok uczenia nie został ustawiony"; exit 1; }
[ $NAST = 0 ] || punkt                                               # ostatni punkt z końca treningu
[ $NAST = 0 ] || [ -z "${PRZYKLADY:-}" ] || [ $k = $(((PRZYKLADY + PUNKT_CO - 1) / PUNKT_CO)) ] || { echo "::error::punktów $k zamiast $(((PRZYKLADY + PUNKT_CO - 1) / PUNKT_CO))"; exit 1; }
grep -aoE "At iteration.*skip ratio=[0-9.]+%" $W/trening.log | awk 'NR % 40 == 0' | cut -c1-150 | tail -25; grep -ac "Can't encode" $W/trening.log || true
[ $k -gt 0 ] || { tail -20 $W/trening.log; exit 1; }
if [ -n "${MIGAWKI:-}" ]; then for i in $(seq $k); do mkdir -p $W/mig/$i; cp $W/k/$i/$LG.traineddata $W/mig/$i/; done; echo "$k $NK" > $W/mig/punkty.txt
  # średnia wag ostatnich 2 i 4 punktów (srednia_wag.py): osobne migawki „sr2” i „sr4”, zawsze te same, bez wybierania po wyniku
  for q in 2 4; do [ $k -ge $q ] || continue; m=$W/mig/sr$q; mkdir -p $m; python3 skrypty/srednia_wag.py $m/s.lstm $(for i in $(seq $((k - q + 1)) $k); do echo $W/k/$i/$LG.lstm; done); cp $W/k/$k/$LG.float $m/$LG.traineddata
    combine_tessdata -o $m/$LG.traineddata $m/s.lstm >/dev/null 2>&1; combine_tessdata -c $m/$LG.traineddata >/dev/null 2>&1; mkdir -p $W/s$q; cp $m/$LG.traineddata $W/s$q/; rm $m/s.lstm; done
  tar cf - -C $W mig | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out model_${LG}_$ZN$([ $TRYB = pelny ] && echo -migawki || true).tar.enc; fi
N=$W/k/$NK; echo "wybrany punkt $NK, dobór $naj"; cp $N/$LG.float $W/out/$LG.traineddata; cp $N/$LG.traineddata $W/out/int8/; cp $W/trening.log $W/out/
mkdir -p $W/fl; cp $N/$LG.float $W/fl/$LG.traineddata; C=$([ $TRYB = pelny ] && echo te || echo do)
python3 skrypty/pomiar_linii.py $W/$C $LG 2400 $O/${C}_${LG}_$ZN.json oficjalny=ofic/int8 nowy-float=$W/fl obecny=obecny nowy=$W/out/int8 | tee $O/${C}_${LG}_$ZN.txt
[ $TRYB = pelny ] || exit 0
sha256sum $W/out/int8/$LG.traineddata | cut -c1-64 > $O/model_${LG}_$ZN.sha256
tar cf - -C $W out | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out model_${LG}_$ZN.tar.enc; echo "koniec: $(min) min"
