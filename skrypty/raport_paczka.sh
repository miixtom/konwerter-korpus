#!/bin/bash
# Odszyfrowuje paczkę raportu z gałęzi raport-narzedzia do katalogu $1, zawsze z commita $2 (ustala go raz zadanie „plan”, żeby cały przebieg miał tę samą paczkę). Wymaga KLUCZ, GH_TOKEN, R (repozytorium). Niczego z paczki nie wypisuje.
set -euo pipefail
[[ "${2:-}" =~ ^[0-9a-f]{40}$ ]] || { echo "::error::brak commita paczki"; exit 1; }
umask 077; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p "$1"
id=$(gh api "repos/$R/releases/tags/dane" --jq '.assets[]|select(.name=="ci_rsa.pem.enc")|.id')
gh api -H "Accept: application/octet-stream" "repos/$R/releases/assets/$id" | openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ > "$T/k.pem"
git fetch -q --depth=1 origin "$2"
git show "$2":raport.klucz | base64 -d | openssl pkeyutl -decrypt -inkey "$T/k.pem" -pkeyopt rsa_padding_mode:oaep > "$T/p.txt"
git show "$2":raport.tar.xz.aes | openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass "file:$T/p.txt" | tar xJ -C "$1"
echo "::notice title=Paczka narzędzi::commit $2, $(cat "$1/wersje.json")"
