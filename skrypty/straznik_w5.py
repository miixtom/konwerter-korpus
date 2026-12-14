#!/usr/bin/env python3
"""W5: w publicznym repo nie ma dokumentów (PDF/EPUB/DOCX) spoza listy dozwolonych.

14.12 (decyzja właściciela): zakaz z wyjątkami zamiast odcisków prywatnych książek — nie wymaga żadnych danych
użytkownika i łapie każdy dokument, nie tylko identyczną kopię. Dozwolone:
- w drzewie repo: ścieżki z skrypty/dozwolone_dokumenty.txt (jedna na wiersz, # komentarz);
- w wydaniu `probki`: pliki o nazwie = ostatni człon adresu z probki.txt, z hostów o wolnych licencjach.
Opcjonalnie (sekret PRYWATNE_SHA256): dodatkowe porównanie skrótów. Bez sekretu ta część jest pomijana po cichu."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path


ROZSZERZENIA = {".pdf", ".epub", ".docx"}
# 14.12: archiwa (wydania mają ~29 .dane.tar i .tar.gz) — sprawdzane po członkach. Pliki .enc są zaszyfrowane:
# bez klucza nie da się ich sprawdzić, liczone osobno w raporcie.
ARCHIWA = (".tar", ".tar.gz", ".tgz", ".tar.xz", ".tar.bz2")


def dokument(nazwa):
    return Path(nazwa).suffix.lower() in ROZSZERZENIA


def archiwum(nazwa):
    return nazwa.lower().endswith(ARCHIWA)


def policz_skrot(polecenie, rozmiar=None):
    skrot = hashlib.sha256()
    bajty = 0
    with subprocess.Popen(polecenie, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proces:
        for porcja in iter(lambda: proces.stdout.read(1024 * 1024), b""):
            bajty += len(porcja)
            skrot.update(porcja)
        if proces.wait() or (rozmiar is not None and bajty != rozmiar):
            raise RuntimeError("Nie udało się odczytać całej zawartości dokumentu.")
    return skrot.hexdigest()


def czlonkowie_archiwum(polecenie, rozmiar=None):
    """(nazwa członka, skrót SHA-256) dokumentów w archiwum tar czytanym strumieniowo z polecenia."""
    with subprocess.Popen(polecenie, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proces:
        wynik = []
        with tarfile.open(fileobj=proces.stdout, mode="r|*") as tar:
            for czlonek in tar:
                if czlonek.isfile() and dokument(czlonek.name):
                    skrot = hashlib.sha256()
                    f = tar.extractfile(czlonek)
                    for porcja in iter(lambda: f.read(1024 * 1024), b""):
                        skrot.update(porcja)
                    wynik.append((czlonek.name, skrot.hexdigest()))
        proces.stdout.read()
        if proces.wait():
            raise RuntimeError("Nie udało się odczytać archiwum.")
    return wynik


def pliki_repozytorium():
    drzewo = subprocess.check_output(
        ["git", "ls-tree", "-rz", "--full-tree", "HEAD"], stderr=subprocess.DEVNULL
    )
    for wpis in drzewo.split(b"\0"):
        if not wpis:
            continue
        metadane, sciezka = wpis.split(b"\t", 1)
        tryb, _, obiekt = metadane.decode("ascii").split()
        nazwa = os.fsdecode(sciezka)
        if tryb in {"100644", "100755"} and (dokument(nazwa) or archiwum(nazwa)):
            yield nazwa, ["git", "cat-file", "blob", obiekt], None


def strony_api(endpoint):
    odpowiedz = subprocess.check_output(
        ["gh", "api", "--paginate", "--slurp", endpoint], stderr=subprocess.DEVNULL
    )
    for strona in json.loads(odpowiedz):
        yield from strona


ZASZYFROWANE = [0]


def pliki_wydan(repo):
    api = f"repos/{repo}/releases"
    for wydanie in strony_api(f"{api}?per_page=100"):
        for plik in strony_api(f"{api}/{wydanie['id']}/assets?per_page=100"):
            if plik["name"].lower().endswith(".enc"):
                ZASZYFROWANE[0] += 1
            if dokument(plik["name"]) or archiwum(plik["name"]):
                polecenie = ["gh", "api", "-H", "Accept: application/octet-stream", f"{api}/assets/{plik['id']}"]
                yield f"{wydanie['tag_name']}/{plik['name']}", polecenie, plik["size"]


LISTA = Path(__file__).with_name("dozwolone_dokumenty.txt")
HOSTY_OTWARTE = {"wolnelektury.pl", "bibliotekanauki.pl", "archive.org"}


def wiersze(sciezka):
    if not sciezka.exists():
        return []
    return [w.strip() for w in sciezka.read_text(encoding="utf-8").splitlines() if w.strip() and not w.lstrip().startswith("#")]


def dozwolone():
    """Zbiór opisów dokumentów, które mogą być publiczne: ścieżki drzewa i 'probki/<nazwa>'."""
    wynik = set(wiersze(LISTA))
    for adres in wiersze(Path("probki.txt")):
        m = re.match(r"https://(?:www\.)?([^/]+)/.*/([^/?#]+)$", adres)
        if m and m[1].lower() in HOSTY_OTWARTE:
            wynik.add(f"probki/{m[2]}")
    return wynik


def bezpieczna_nazwa(nazwa, wzorce):
    nazwa = re.sub(
        r"[a-fA-F0-9]{64}",
        lambda m: "[ukryto skrót]" if m[0].lower() in wzorce else m[0],
        nazwa,
    )
    return json.dumps(nazwa, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wydania", metavar="OWNER/REPO", help="Sprawdź też pliki z GitHub Releases (wolne: ~650 MB).")
    opcje = parser.parse_args()
    wzorce = set(os.environ.pop("PRYWATNE_SHA256", "").lower().split())
    if any(not re.fullmatch(r"[0-9a-f]{64}", skrot) for skrot in wzorce):
        print("BŁĄD W5: PRYWATNE_SHA256 musi zawierać skróty SHA-256, po jednym w wierszu.", file=sys.stderr)
        return 2
    wolno = dozwolone()

    dokumenty_n = bledy = 0
    zrodla = [("repozytorium", pliki_repozytorium())]
    if opcje.wydania:
        zrodla.append(("wydania", pliki_wydan(opcje.wydania)))
    for zrodlo, pliki in zrodla:
        try:
            for nazwa, polecenie, rozmiar in pliki:
                if archiwum(nazwa):
                    # członek archiwum nigdy nie jest na liście dozwolonych: dokument w archiwum = błąd
                    pary = [(f"{nazwa}:{c}", h) for c, h in czlonkowie_archiwum(polecenie, rozmiar)]
                elif nazwa in wolno and not wzorce:
                    dokumenty_n += 1
                    continue
                else:
                    pary = [(nazwa, policz_skrot(polecenie, rozmiar) if wzorce else "")]
                for opis, skrot in pary:
                    dokumenty_n += 1
                    if opis not in wolno:
                        bledy += 1
                        print(f"BŁĄD W5: {zrodlo}, dokument spoza listy dozwolonych: {bezpieczna_nazwa(opis, wzorce)}",
                              file=sys.stderr)
                    elif skrot in wzorce:
                        bledy += 1
                        print(f"BŁĄD W5: {zrodlo}, skrót z listy prywatnej: {bezpieczna_nazwa(opis, wzorce)}", file=sys.stderr)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError, tarfile.TarError):
            print(f"BŁĄD W5: niepełna kontrola źródła: {zrodlo}.", file=sys.stderr)
            print(f"W5: dokumenty {dokumenty_n}, błędy {bledy}.")
            return 2
    print(f"W5: dokumenty {dokumenty_n}, błędy {bledy}, dozwolonych na liście {len(wolno)}"
          f"{', + porównanie skrótów prywatnych' if wzorce else ''}.")
    if ZASZYFROWANE[0]:
        print(f"W5: {ZASZYFROWANE[0]} zaszyfrowanych plików wydań (.enc) bez kontroli zawartości.")
    if not opcje.wydania:
        print("W5: wydania nie sprawdzane w tym przebiegu (push: tylko drzewo repo; wydania — codziennie i przy publikacji).")
    return int(bledy > 0)


if __name__ == "__main__":
    sys.exit(main())
