#!/bin/bash
# Wydanie struktura-b: limit GitHub 1000 plików na wydanie (r18: 1001 → wysyłka HTTP 422, 14/20 przebiegów bez raportu).
# Pliki przebiegów (b_r<N>_s<S>.{raport.json,meta.jsonl,jsonl.gz}) bieżących rund leżą luzem w struktura-b; rundy starsze
# — w archiwach w OSOBNYM wydaniu struktura-b-arch: b_r<N>.rap.tar (raport+meta) i b_r<N>.dane.tar (jsonl.gz); nazwy
# w środku bez zmian (korekty dane/korekty_b i skrypty działają jak dotąd).
#   bash wydanie_b.sh scal <repo> <runda>      — rundy < runda do archiwów; pliki luzem usuwane DOPIERO, gdy archiwa są
#        w struktura-b-arch z dokładnym rozmiarem i każdy plik luzem jest w archiwum (09.12: pierwsza wersja wysyłała do
#        pełnego wydania i usuwała mimo nieudanej wysyłki — utrata r1_s0 raport/meta, odtworzone z kopii → dane/odtworzone_b)
#   bash wydanie_b.sh pobierz <repo> <katalog> [dane]   — raporty+meta (z dane: także jsonl.gz) luzem i z archiwów
#   bash wydanie_b.sh licz <repo>              — liczba plików wydania struktura-b
set -e
CMD=$1; R=$2; TAG=struktura-b; ARCH=struktura-b-arch
HERE=$(cd "$(dirname "$0")" && pwd); ODT=$HERE/../dane/odtworzone_b
lista() {  # nazwa<TAB>id<TAB>rozmiar plików wydania $1 → $2; przejściowy błąd API (r19: HTTP 502) → 3 próby, potem błąd
  local id p=1 k i out; : > $2; id=$(gh api repos/$R/releases/tags/$1 --jq .id 2>/dev/null) || return 0   # brak wydania = pusta lista
  while :; do
    for i in 1 2 3 4; do out=$(gh api "repos/$R/releases/$id/assets?per_page=100&page=$p" --jq '.[]|[.name,(.id|tostring),(.size|tostring)]|@tsv') && break
      [ $i = 4 ] && { echo "BŁĄD: lista wydania $1 (strona $p) niedostępna — nic nie usuwam" >&2; return 1; }; sleep $((20 * i)); done
    [ -n "$out" ] && echo "$out" >> $2; k=$(printf '%s' "$out" | grep -c . || true); [ "$k" -lt 100 ] && break; p=$((p + 1)); done; }
case $CMD in
licz) lista $TAG /tmp/wyd_l.tsv; wc -l < /tmp/wyd_l.tsv ;;
pobierz)
  D=$3; mkdir -p $D
  P=(-p '*.raport.json' -p '*.meta.jsonl' -p 'b_r*.rap.tar'); [ "$4" = dane ] && P+=(-p 'b_r*_s*.jsonl.gz' -p 'b_r*.dane.tar')
  for i in 1 2 3; do gh release download $TAG -R $R "${P[@]}" -D $D --clobber && break; sleep $((30 * i)); done
  if gh release view $ARCH -R $R >/dev/null 2>&1; then
    for i in 1 2 3; do gh release download $ARCH -R $R "${P[@]}" -D $D --clobber && break; sleep $((30 * i)); done; fi
  # 17.12 G2b: pary PDF+EPUB (pary.yml) — osobne wydanie, rundy b_r2NN (bez kolizji nazw z struktura-b)
  if [ "${Z_PARAMI:-0}" = 1 ] && gh release view struktura-p -R $R >/dev/null 2>&1; then
    for i in 1 2 3; do gh release download struktura-p -R $R "${P[@]}" -D $D --clobber && break; sleep $((30 * i)); done; fi
  for t in $D/b_r*.tar; do [ -f "$t" ] || continue; tar xkf "$t" -C $D 2>/dev/null || true; rm -f "$t"; done   # k: luzem wygrywa
  for f in $ODT/*; do [ -f "$f" ] || continue; case $f in *.jsonl.gz) [ "$4" = dane ] || continue;; esac; [ -f $D/$(basename $f) ] || cp $f $D/; done
  echo "wydanie_b pobierz: raportów $(ls $D/*.raport.json 2>/dev/null | wc -l), meta $(ls $D/*.meta.jsonl 2>/dev/null | wc -l), danych $(ls $D/*.jsonl.gz 2>/dev/null | wc -l)" ;;
scal)
  RUNDA=$3
  gh release view $ARCH -R $R >/dev/null 2>&1 || gh release create $ARCH -R $R -t "Struktura B: archiwa rund" -n "Pliki przebiegów starszych rund (b_r<N>.rap.tar, b_r<N>.dane.tar) — skrypty/wydanie_b.sh"
  lista $TAG /tmp/wyd_l.tsv; lista $ARCH /tmp/wyd_a.tsv
  echo "plików w $TAG: $(wc -l < /tmp/wyd_l.tsv), w $ARCH: $(wc -l < /tmp/wyd_a.tsv)"
  for N in $(grep -oP '^b_r\K[0-9]+(?=(_s[0-9]+|)\.)' /tmp/wyd_l.tsv | sort -un); do
    [ "$N" -lt "$RUNDA" ] || continue
    T=$(mktemp -d); mkdir -p $T/f
    grep -P "^b_r${N}(_s[0-9]+\.|\.(rap|dane)\.tar\t)" /tmp/wyd_l.tsv > $T/luzem.tsv || true
    [ -s $T/luzem.tsv ] || { rm -rf $T; continue; }
    for i in 1 2 3; do gh release download $TAG -R $R -p "b_r${N}_s*" -p "b_r${N}.*.tar" -D $T/f --clobber && break; sleep 30; done
    for i in 1 2 3; do grep -qP "^b_r${N}\.(rap|dane)\.tar\t" /tmp/wyd_a.tsv || break; gh release download $ARCH -R $R -p "b_r${N}.*.tar" -D $T/a --clobber && break; sleep 30; done
    (cd $T/f; for t in b_r${N}.rap.tar b_r${N}.dane.tar ../a/b_r${N}.rap.tar ../a/b_r${N}.dane.tar; do [ -f $t ] && tar xkf $t && rm -f $t; done
     for f in $ODT/b_r${N}_s*; do [ -f "$f" ] && [ ! -f $(basename $f) ] && cp $f .; done; true)
    # komplet pobrany? (plik luzem bez kopii lokalnej = nic nie ruszamy)
    for f in $(cut -f1 $T/luzem.tsv); do case $f in *.tar) continue;; esac; [ -f $T/f/$f ] || { echo "BŁĄD r$N: $f nie pobrany — nic nie usuwam"; exit 1; }; done
    (cd $T/f; ls b_r${N}_s*.raport.json b_r${N}_s*.meta.jsonl 2>/dev/null > ../rap.txt || true; ls b_r${N}_s*.jsonl.gz 2>/dev/null > ../dane.txt || true
     [ -s ../rap.txt ] && tar cf ../b_r${N}.rap.tar -T ../rap.txt; [ -s ../dane.txt ] && tar cf ../b_r${N}.dane.tar -T ../dane.txt; true)
    F=""; for t in $T/b_r${N}.rap.tar $T/b_r${N}.dane.tar; do [ -f $t ] && F="$F $t"; done
    for i in 1 2 3; do gh release upload $ARCH $F --clobber -R $R && break; sleep $((30 * i)); done
    # kontrola po wysyłce: każde archiwum jest w ARCH z dokładnym rozmiarem, każdy plik luzem jest w archiwum
    lista $ARCH /tmp/wyd_a.tsv
    for t in $F; do b=$(basename $t); sz=$(stat -c %s $t)
      awk -F'\t' -v n=$b -v s=$sz '$1==n && $3==s {f=1} END {exit !f}' /tmp/wyd_a.tsv || { echo "BŁĄD r$N: $b nie dotarł do $ARCH (rozmiar $sz) — nic nie usuwam"; exit 1; }; done
    for t in $F; do tar tf $t; done > $T/zaw.txt
    for f in $(cut -f1 $T/luzem.tsv); do case $f in *.tar) continue;; esac
      grep -qx "$f" $T/zaw.txt || { echo "BŁĄD r$N: $f poza archiwum — nic nie usuwam"; exit 1; }; done
    # usuwanie dopiero po kontroli; przejściowy błąd API: 3 próby, potem plik zostaje luzem (następne scalanie dokończy)
    while IFS=$'\t' read -r nm aid sz; do for i in 1 2 3 4; do gh api -X DELETE repos/$R/releases/assets/$aid >/dev/null 2>&1 && break
      [ $i = 4 ] && echo "UWAGA r$N: $nm nie usunięty (zostaje luzem, ma kopię w $ARCH)"; sleep $((15 * i)); done; done < $T/luzem.tsv
    echo "r$N: $(wc -l < $T/luzem.tsv) plików z $TAG → $(echo $F | wc -w) archiwa w $ARCH"; rm -rf $T
  done
  lista $TAG /tmp/wyd_l.tsv; echo "plików w $TAG po scaleniu: $(wc -l < /tmp/wyd_l.tsv)" ;;
esac
