#!/bin/bash
# Dane do treningu z dwóch rund: razem2.sh <przebieg z artefaktem „razem”> <przebieg czyste_linie.yml>. Wynik: razem.tar.enc (katalog x/).
# Nowa runda przechodzi tę samą bramkę co pierwsza (trening_czysty.yml): sumy, lista dozwolona (W5), W6, licencje, podział, kapitaliki, cudzysłowy. Rejestr źródeł i lista trafiają do repo.
set -euo pipefail
A=$1; B=$2; odsz() { openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in $1; }
sudo apt-get update -q >/dev/null; sudo apt-get install -y -q tesseract-ocr >/dev/null; pip install -q pillow numpy rapidfuzz; bash skrypty/oficjalne.sh ofic; export OFIC=$PWD/ofic/int8
gh run download $B -R $R -n lista -D l; cp l/*.kand.jsonl dane/czyste/; gh run download $B -R $R -p 'enc-*' -p 'jawne-*' -D d; mkdir -p p x2; find d -type f -exec mv {} p/ \;; rm -rf d
N=dane/czyste/linie2; mkdir -p $N; cat p/*.zrodla.jsonl > $N/zrodla.jsonl; cat p/*.sha256 > $N/archiwa.sha256; (cd p; sha256sum -c --quiet ../$N/archiwa.sha256)
for f in p/*.tar.enc; do t=x2/$(basename $f .tar.enc); mkdir $t; odsz $f | tar xf - -C $t; done
python3 skrypty/kontrola_linii.py x2 $N/zrodla.jsonl $N/linie.stat.json | tee $N/kontrola.txt; [ ${PIPESTATUS[0]} = 0 ]
python3 -c "import json,glob; json.dump({f[2:-15]: json.load(open(f)) for f in sorted(glob.glob('p/*.odrzucone.json'))}, open('$N/odrzucone.json','w'), ensure_ascii=False, indent=0)"
ID=$(gh api repos/$R/releases/tags/dane -q .id); for s in 1 2 3 4 5 6; do gh api "repos/$R/releases/$ID/assets?per_page=100&page=$s" -q '.[].name'; done > jest.txt; for f in p/*.tar.enc; do grep -qx $(basename $f) jest.txt || gh release upload dane $f -R $R; done; rm -rf p
# same śmieci nie mają tekstu, więc bramki tekstowe ich nie dotyczą
mkdir bok; find x2 -name '*tj.*' | while read f; do mkdir -p bok/$(dirname $f); mv $f bok/$f; done; python3 skrypty/kapitaliki.py x2; python3 skrypty/cudzyslowy.py x2; cp -r bok/x2/. x2/
python3 skrypty/podglad_trudne.py x2 pod.png; openssl cms -encrypt -binary -aes256 -outform DER -in pod.png -out pod.cms dane/czyste/diagnoza/podglad2.pem
git config user.name "github-actions[bot]"; git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git checkout -q --orphan podglad-tmp; git reset -q; git add -f pod.cms; git commit -qm "Podgląd linii (zaszyfrowany) [skip ci]"; git push -q -f origin HEAD:refs/heads/podglad-tmp || echo "::warning::podgląd niewysłany"; git checkout -q -f "$GITHUB_SHA"
git add dane/czyste/*.kand.jsonl $N; git commit -qm "Runda 2: lista i rejestr źródeł [skip ci]"; git fetch -q --depth 20 origin claude/eng-dane2; git rebase -q FETCH_HEAD 2>/dev/null || { git rebase --abort || true; echo "::warning::rejestr niewysłany"; }; git push -q origin HEAD:refs/heads/claude/eng-dane2 || echo "::warning::rejestr niewysłany"
gh run download $A -R $R -n razem -D d; odsz d/razem.tar.enc | tar xf -; rm -rf d; for t in x2/*; do [ ! -e x/$(basename $t) ] || { echo "::error::powtórzona nazwa $(basename $t)"; exit 1; }; mv $t x/; done
echo "linie razem:"; for c in trening dobor test; do echo "$c $(find x -path "*/$c/*.jpg" | wc -l), trudne $(find x -path "*/$c/WS-*t[tlpbj].jpg" | wc -l)"; done
tar cf - x | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:KLUCZ -out razem.tar.enc; rm -rf x x2; ls -la razem.tar.enc
