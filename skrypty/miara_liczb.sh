#!/bin/bash
# Miara liczb nowsza niż w paczce oceny: miara_liczb.sh <wersja> <plik wyjściowy>. Zaszyfrowana kopia tests/korpus/liczby_dok.py z repo aplikacji (dane/czyste/miara); treści nie wypisuje. Wymaga KLUCZ, GH_TOKEN, R.
set -euo pipefail
umask 077; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; M=dane/czyste/miara/liczby_dok_$1
gh release download dane -p ci_rsa.pem.enc -D "$T" -R "$R"; openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in "$T/ci_rsa.pem.enc" -out "$T/k.pem"
base64 -d < "$M.klucz" | openssl pkeyutl -decrypt -inkey "$T/k.pem" -pkeyopt rsa_padding_mode:oaep > "$T/p.txt"
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass "file:$T/p.txt" -in "$M.aes" -out "$T/liczby_dok.py"; (cd "$T" && sha256sum -c --quiet "$OLDPWD/$M.sha256")
python3 - "$T" <<'P'
import sys; sys.path.insert(0, sys.argv[1]); from liczby_dok import liczby
for a, b, w in (("Temp -12 st", "Temp 12 st", (0, 1, 0)), ("1-1-2020", "1-2-2021", (0, 2, 0)), ("lata 10–12", "lata 10 –12", (0, 0, 0)), ("a 1 b 2", "b 2 a 1", (0, 0, 0))):
    r = liczby(a, b); assert (r["lg"], r["lm"], r["ld"]) == w, (a, b, r)
P
cp "$T/liczby_dok.py" "$2"; echo "miara liczb $1: suma i próba zgodne"
