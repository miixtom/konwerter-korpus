#!/bin/bash
# Paczka oceny (KonwerterPDF tests/korpus/pakuj_ocena.sh) z wydania „modele” → /home/claude. ocena_paczka.sh <wersja>. Wymaga KLUCZ, GH_TOKEN, R. Niczego z paczki nie wypisuje.
# Ze starej paczki „narzedzia” bierze tylko listę słów wzorca (eng.words) i skrypt uruchamiający model tabel (tab/*.py, nie ma go w repo aplikacji); kod aplikacji i miary są z paczki. Biblioteka lev powstaje na miejscu:
# gotowa z grudnia miała rozkazy AVX-512 i padała na procesorach bez nich (AMD EPYC 7763), przez co ginęły części oceny.
set -euo pipefail
[[ "${1:-}" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "::error::zła nazwa paczki"; exit 1; }
umask 077; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; N=/home/claude/ocena; sudo mkdir -p $N; sudo chown -R "$(id -u)" /home/claude
gh release download modele -p "ocena_$1.tar.xz.aes" -p "ocena_$1.klucz" -D "$T" -R "$R"; gh release download dane -p ci_rsa.pem.enc -D "$T" -R "$R"
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ -in "$T/ci_rsa.pem.enc" -out "$T/k.pem"
base64 -d < "$T/ocena_$1.klucz" | openssl pkeyutl -decrypt -inkey "$T/k.pem" -pkeyopt rsa_padding_mode:oaep > "$T/p.txt"
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass "file:$T/p.txt" -in "$T/ocena_$1.tar.xz.aes" | tar xJ -C $N
git fetch -q --depth=1 origin narzedzia; git show FETCH_HEAD:narzedzia.tar.xz.enc | openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KLUCZ > "$T/n.tar.xz"
mkdir "$T/n"; tar xJf "$T/n.tar.xz" -C "$T/n" --wildcards '*korpus/trening/uce/eng.words' '*claude/tab/*.py'; mkdir -p $N/korpus/trening/uce $N/tab; cp $(find "$T/n" -path '*/tab/*.py') $N/tab/; cp "$(find "$T/n" -name eng.words | head -1)" $N/korpus/trening/uce/
mkdir -p /home/claude/port /home/claude/buss/apk; ln -sfn $N/korpus /home/claude/korpus; ln -sfn $N/nowa /home/claude/port/tools; ln -sfn $N/lay /home/claude/lay; ln -sfn $N/tab /home/claude/tab; ln -sfn $N/assets /home/claude/buss/apk/assets
gcc -O3 -shared -fPIC $N/korpus/lib/lev.c -o $N/korpus/lib/liblev.so
(cd $N/korpus/lib && python3 -c "import fastlev; assert fastlev.lev('kot 12', 'kos 1') == 2")
echo "::notice title=Paczka oceny::$(cat $N/wersje.json)"
