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
mkdir -p /home/claude/port /home/claude/buss/apk; ln -sfn $N/korpus /home/claude/korpus; ln -sfn $N/nowa /home/claude/port/tools; ln -sfn $N/lay /home/claude/lay; ln -sfn $N/tab /home/claude/tab; ln -sfn "$PWD" /home/claude/korpus-repo; ln -sfn $N/assets /home/claude/buss/apk/assets
gcc -O3 -shared -fPIC $N/korpus/lib/lev.c -o $N/korpus/lib/liblev.so
(cd $N/korpus/lib && python3 -c "import fastlev; assert fastlev.lev('kot 12', 'kos 1') == 2")
# harness przemilcza awarię skryptów układu i tabel, więc próba na sztucznej tabeli: oba muszą oddać wynik
python3 - "$T/t.png" <<'P'
import sys; from PIL import Image, ImageDraw
a = Image.new("RGB", (900, 600), "white"); d = ImageDraw.Draw(a)
for i in range(7): d.line((50, 50 + 80 * i, 850, 50 + 80 * i), fill=0, width=2)
for i in range(5): d.line((50 + 200 * i, 50, 50 + 200 * i, 530), fill=0, width=2)
for i in range(24): d.text((90 + 200 * (i % 4), 80 + 80 * (i // 4)), f"kom {i}", fill=0)
a.save(sys.argv[1])
P
for x in "lay/pp1.py layout/layout_cdla.onnx [" "tab/tabpred.py tables/tabstrukt.onnx {"; do set -- $x
  python3 /home/claude/$1 $N/assets/$2 "$T/t.png" > "$T/o" 2> "$T/e" || true; [ "$(head -c 1 "$T/o")" = "$3" ] || { echo "::error::$1 nie działa: $(tail -1 "$T/e" | grep -oE "^[A-Za-z.]+(: No module named .*)?" | cut -c1-90)"; exit 1; }; echo "$1 działa"; done
echo "::notice title=Paczka oceny::$(cat $N/wersje.json)"
