#!/bin/bash
# Wydanie struktura-b: limit GitHub 1000 plików na wydanie (r18: 1001 → wysyłka HTTP 422, 14/20 przebiegów bez raportu).
#   bash wydanie_b.sh scal <repo> <runda>      — pliki przebiegów rund < runda → po rundzie dwa archiwa:
#        b_r<N>.rap.tar (raport.json + meta.jsonl) i b_r<N>.dane.tar (jsonl.gz); nazwy w środku bez zmian
#        (korekty dane/korekty_b i skrypty działają jak dotąd); pliki luzem usuwane DOPIERO po sprawdzeniu archiwum
#   bash wydanie_b.sh pobierz <repo> <katalog> [dane]   — raporty+meta (z dane: także jsonl.gz) luzem i z archiwów
#   bash wydanie_b.sh licz <repo>              — liczba plików wydania
set -e
CMD=$1; R=$2; TAG=struktura-b
lista() {  # nazwa<TAB>id wszystkich plików
  local id p=1 k; id=$(gh api repos/$R/releases/tags/$TAG --jq .id)
  while :; do k=$(gh api "repos/$R/releases/$id/assets?per_page=100&page=$p" --jq '.[]|[.name,(.id|tostring)]|@tsv' | tee -a /tmp/wyd_lista.tsv | wc -l); [ "$k" -lt 100 ] && break; p=$((p + 1)); done; }
licz() { : > /tmp/wyd_lista.tsv; lista; wc -l < /tmp/wyd_lista.tsv; }
case $CMD in
licz) licz ;;
pobierz)
  D=$3; mkdir -p $D
  P=(-p '*.raport.json' -p '*.meta.jsonl' -p 'b_r*.rap.tar'); [ "$4" = dane ] && P+=(-p 'b_r*_s*.jsonl.gz' -p 'b_r*.dane.tar')
  for i in 1 2 3; do gh release download $TAG -R $R "${P[@]}" -D $D --clobber && break; sleep $((30 * i)); done
  for t in $D/b_r*.tar; do [ -f "$t" ] || continue; tar xf "$t" -C $D && rm "$t"; done
  echo "wydanie_b pobierz: raportów $(ls $D/*.raport.json 2>/dev/null | wc -l), meta $(ls $D/*.meta.jsonl 2>/dev/null | wc -l), danych $(ls $D/*.jsonl.gz 2>/dev/null | wc -l)" ;;
scal)
  RUNDA=$3; : > /tmp/wyd_lista.tsv; lista
  echo "plików w wydaniu: $(wc -l < /tmp/wyd_lista.tsv)"
  for N in $(grep -oP '^b_r\K[0-9]+(?=_s[0-9]+\.)' /tmp/wyd_lista.tsv | sort -un); do
    [ "$N" -lt "$RUNDA" ] || continue
    T=$(mktemp -d); grep -P "^b_r${N}_s[0-9]+\." /tmp/wyd_lista.tsv > $T/luzem.tsv
    for i in 1 2 3; do gh release download $TAG -R $R -p "b_r${N}_s*" -p "b_r${N}.rap.tar" -p "b_r${N}.dane.tar" -D $T/f --clobber && break; sleep 30; done
    (cd $T/f; for t in b_r${N}.rap.tar b_r${N}.dane.tar; do [ -f $t ] && tar xf $t && rm $t; done
     ls b_r${N}_s*.raport.json b_r${N}_s*.meta.jsonl 2>/dev/null > ../rap.txt || true; ls b_r${N}_s*.jsonl.gz 2>/dev/null > ../dane.txt || true
     [ -s ../rap.txt ] && tar cf ../b_r${N}.rap.tar -T ../rap.txt; [ -s ../dane.txt ] && tar cf ../b_r${N}.dane.tar -T ../dane.txt; true)
    # kontrola: każdy plik luzem jest w archiwum (inaczej nic nie usuwamy)
    for f in $(cut -f1 $T/luzem.tsv); do
      grep -qx "$f" <(tar tf $T/b_r${N}.rap.tar 2>/dev/null; tar tf $T/b_r${N}.dane.tar 2>/dev/null) || { echo "BŁĄD r$N: $f poza archiwum — nic nie usuwam"; exit 1; }; done
    F=""; for t in $T/b_r${N}.rap.tar $T/b_r${N}.dane.tar; do [ -f $t ] && F="$F $t"; done
    for i in 1 2 3; do gh release upload $TAG $F --clobber -R $R && break; sleep $((30 * i)); done
    while IFS=$'\t' read -r nm aid; do gh api -X DELETE repos/$R/releases/assets/$aid >/dev/null; done < $T/luzem.tsv
    echo "r$N: $(wc -l < $T/luzem.tsv) plików luzem → $(echo $F | wc -w) archiwa"; rm -rf $T
  done
  echo "plików w wydaniu po scaleniu: $(licz)" ;;
esac
