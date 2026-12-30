#!/bin/bash
# Archiwa dla ocena8.yml: oficjalny i obecny eng, oba z TYM SAMYM obecnym pol (mierzymy tylko zmianę eng). Nowe nazwy w wydaniu „modele”.
set -eu
R=$1; bash skrypty/oficjalne.sh of >/dev/null; mkdir -p ob cz; O="openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ"
gh release view modele -R $R --json assets --jq '.assets[].name' > maja.txt; grep -qx model_k8-obecny.tar.enc maja.txt && { echo "już są"; exit 0; }
gh release download modele -p 'model_eng_*_202612011559.tar.enc' -p 'model_pol_mix_202612012127.tar.enc' -D ob -R $R
for f in ob/*.enc; do mkdir t; $O -d -in $f | tar xf - -C t; for m in t/out/int8/*.traineddata; do l=$(basename $m .traineddata)
  [ "$(md5sum < $m | cut -c1-32)" = "$(awk -v l=$l '$2 == l {print $1}' dane/czyste/obecne.md5)" ] && cp $m cz/; done; rm -rf t; done; ls cz/eng.traineddata cz/pol.traineddata
for w in obecny oficjalny; do mkdir -p $w/out/int8; cp cz/pol.traineddata $w/out/int8/; done; cp cz/eng.traineddata obecny/out/int8/; cp of/int8/eng.traineddata oficjalny/out/int8/
for w in obecny oficjalny; do tar cf - -C $w out | $O -salt -out model_k8-$w.tar.enc; gh release upload modele model_k8-$w.tar.enc -R $R; done
