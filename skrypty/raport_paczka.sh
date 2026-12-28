#!/bin/bash
# Odszyfrowuje paczkę raportu z gałęzi raport-narzedzia do katalogu $1. Wymaga KLUCZ, GH_TOKEN, R (repozytorium). Niczego z paczki nie wypisuje.
set -euo pipefail
umask 077; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p "$1"
id=$(gh api "repos/$R/releases/tags/dane" --jq '.assets[]|select(.name=="ci_rsa.pem.enc")|.id')
gh api -H "Accept: application/octet-stream" "repos/$R/releases/assets/$id" | openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ > "$T/k.pem"
git fetch -q --depth=1 origin raport-narzedzia
git show FETCH_HEAD:raport.klucz | base64 -d | openssl pkeyutl -decrypt -inkey "$T/k.pem" -pkeyopt rsa_padding_mode:oaep > "$T/p.txt"
git show FETCH_HEAD:raport.tar.xz.aes | openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass "file:$T/p.txt" | tar xJ -C "$1"
echo "paczka: $(cat "$1/wersje.json")"
