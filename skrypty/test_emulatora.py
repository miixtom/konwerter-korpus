#!/usr/bin/env python3
"""Sprawdza podpisany APK przez ekran aplikacji i publiczne API systemowe Androida."""

import argparse
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import BadZipFile, ZipFile


APP = "pl.arena.konwerterpdf"
WYNIKI = "/sdcard/KonwerterWyniki"
EKRAN = "/data/local/tmp/konwerter-ci.xml"


def adb(*args, limit=25):
    return subprocess.check_output(["adb", *args], text=True, timeout=limit).strip()


def elementy():
    odpowiedz = adb("shell", "uiautomator", "dump", EKRAN)
    if "dumped to" not in odpowiedz:
        return []
    xml = ET.fromstring(adb("shell", "cat", EKRAN))
    return [wezel.attrib for wezel in xml.iter("node")]


def pole(element, identyfikator):
    return element.get("resource-id", "").endswith(f":id/{identyfikator}")


def czekaj(warunek, opis, limit=45):
    do = time.monotonic() + limit
    while time.monotonic() < do:
        wynik = warunek()
        if wynik:
            return wynik
        time.sleep(1)
    kontrolki = sorted({e["resource-id"] for e in elementy() if e.get("resource-id")})
    print("Widoczne kontrolki:", kontrolki, flush=True)
    raise RuntimeError(f"Upłynął czas oczekiwania: {opis}.")


def szukaj(warunek):
    return next((element for element in elementy() if warunek(element)), None)


def dotknij(element):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", element["bounds"]))
    x, y = str((x1 + x2) // 2), str((y1 + y2) // 2)
    adb("shell", "input", "touchscreen", "swipe", x, y, x, y, "100")


def dotknij_gdy(warunek, opis):
    dotknij(czekaj(lambda: szukaj(warunek), opis))


def otworz_aplikacje():
    adb("shell", "am", "force-stop", APP)
    wynik = adb("shell", "am", "start", "-W", "-n", f"{APP}/.MainActivity")
    if "Status: ok" not in wynik:
        raise RuntimeError(f"Nie udało się otworzyć aplikacji: {wynik}")


def wybierz_folder_wyniku():
    otworz_aplikacje()
    dotknij_gdy(lambda e: pole(e, "btnPickOut"), "przycisk wyboru folderu")
    # Na Androidzie 11 katalog główny jest widoczny, ale nie można go zatwierdzić.
    # Tworzymy nowy katalog z menu systemowego, które od razu otwiera go do wyboru.
    dotknij_gdy(lambda e: pole(e, "option_menu_create_dir") or
                e.get("text", "").upper() == "CREATE NEW FOLDER", "tworzenie folderu")
    czekaj(lambda: szukaj(lambda e: e.get("class") == "android.widget.EditText" and
                          e.get("focused") == "true"), "pole nazwy katalogu")
    adb("shell", "input", "text", Path(WYNIKI).name)
    dotknij_gdy(lambda e: e.get("text", "").upper() in {"OK", "CREATE"} and
                e.get("enabled") == "true", "utworzenie katalogu")
    dotknij_gdy(lambda e: e.get("text", "").upper() == "USE THIS FOLDER" and
                e.get("enabled") == "true", "zatwierdzenie folderu")
    dotknij_gdy(lambda e: e.get("text", "").upper() == "ALLOW", "nadanie dostępu do folderu")
    czekaj(lambda: szukaj(lambda e: pole(e, "tvOut") and e.get("text") == Path(WYNIKI).name), "wybrany folder")


def uruchom_konwersje(plik):
    nazwa = plik.name
    # DocumentsUI zapamiętuje katalog utworzony przez użytkownika. Na czystym
    # emulatorze umieszczamy w nim tylko bieżącą próbkę i jej pliki wynikowe.
    adb("push", str(plik), f"{WYNIKI}/{nazwa}")
    otworz_aplikacje()
    dotknij_gdy(lambda e: pole(e, "btnPickPdf"), "przycisk wyboru PDF")
    # W siatce tytuł należy do podpisu pod miniaturą. Kierujemy fokus
    # klawiatury na cały element RecyclerView i sprawdzamy etykietę przed Enter.
    # Kolejne pliki mogą być poza widocznym obszarem. Tab przewija listę.
    czekaj(lambda: szukaj(lambda e: pole(e, "item_root")), "lista dokumentów")
    for _ in range(24):
        adb("shell", "input", "keyevent", "KEYCODE_TAB")
        if "dumped to" not in adb("shell", "uiautomator", "dump", EKRAN):
            continue
        xml = ET.fromstring(adb("shell", "cat", EKRAN))
        fokus = xml.find(".//node[@focused='true']")
        if fokus is None or not pole(fokus.attrib, "item_root"):
            continue
        if any(pole(el.attrib, "title") and el.get("text") == nazwa for el in fokus.iter("node")):
            adb("shell", "input", "keyevent", "KEYCODE_ENTER")
            break
    else:
        raise RuntimeError(f"Brak fokusu na {nazwa}")
    czekaj(lambda: szukaj(lambda e: pole(e, "tvFile") and nazwa in e.get("text", "")), f"wybrany {nazwa}")
    dotknij_gdy(lambda e: pole(e, "btnConvert") and e.get("enabled") == "true", "przycisk Konwertuj")


def powod_bledu():
    ekran = elementy()
    for element in ekran:
        tekst = element.get("text", "").strip()
        if pole(element, "tvHint") and tekst.startswith("Nie udało się:"):
            return tekst.removeprefix("Nie udało się:").strip()
    if any(pole(e, "tvResTitle") and e.get("text") == "Nie powiodła się" for e in ekran):
        for element in ekran:
            if pole(element, "tvResInfo"):
                return element.get("text", "").partition("\n")[2].strip()
    return ""


def pakiet_poprawny(plik):
    try:
        with ZipFile(plik) as zip_file:
            if zip_file.testzip() is not None:
                return False
            if plik.suffix == ".epub":
                return (zip_file.read("mimetype") == b"application/epub+zip"
                        and bool(zip_file.read("META-INF/container.xml")))
            return bool(zip_file.read("word/document.xml"))
    except (OSError, BadZipFile, KeyError, ValueError, RuntimeError):
        return False


def sprawdz_wyniki(nazwa, katalog):
    pliki = set(adb("shell", "ls", "-1", WYNIKI).splitlines())
    oczekiwane = [f"{nazwa}.epub", f"{nazwa}.docx"]
    if not pliki.issuperset(oczekiwane):
        return False
    for plik in oczekiwane:
        lokalny = katalog / plik
        adb("pull", f"{WYNIKI}/{plik}", str(lokalny))
        if not pakiet_poprawny(lokalny):
            return False
    return True


def sprawdz_offline():
    if adb("shell", "settings", "get", "global", "airplane_mode_on") != "1":
        return False
    lacznosc = adb("shell", "dumpsys", "connectivity")
    return bool(re.search(r"^\s*Active default network: (?:none|null)\s*$", lacznosc, re.M | re.I))


def sprawdz_konwersje(probki, katalog, negatywna):
    archiwum = "/sdcard/Documents/SprawdzoneProbki"
    adb("shell", "mkdir", "-p", archiwum)
    for nazwa in ("rozklad", "prawa", "zmiana"):
        uruchom_konwersje(probki / f"{nazwa}.pdf")
        start = time.monotonic()
        czekaj(lambda: sprawdz_wyniki(nazwa, katalog), f"{nazwa}: gotowe pliki EPUB i DOCX", limit=120)
        print(f"W2: {nazwa}.pdf → poprawne pakiety EPUB i DOCX.", flush=True)
        print(f"Od kliknięcia do odczytu obu pakietów {time.monotonic()-start:.2f} s")
        if nazwa in ("rozklad","prawa","zmiana"):
            for ext in ("epub", "docx"):
                with ZipFile(katalog / f"{nazwa}.{ext}") as z:
                    files = [x for x in z.namelist() if x.endswith(".xhtml") and "nav" not in x.lower()] if ext=="epub" else ["word/document.xml"]
                    tags = ("p","h1","h2","h3","li") if ext=="epub" else ("p",)
                    blocks = ["".join(el.itertext()) for x in files for el in ET.fromstring(z.read(x)).iter()
                              if el.tag.split("}")[-1] in tags]
                    txt = " ".join(blocks).lower()
                    full = " ".join(" ".join(ET.fromstring(z.read(x)).itertext()) for x in files).lower()
                    print(nazwa,ext,"cały XML",full.count("?"),full.count("komin"),"obrazy bajty",[i.file_size for i in z.infolist() if i.filename.lower().endswith((".png",".jpg",".jpeg"))])
                    print(ext, "liczby", re.findall(r"\b\d+\b",txt), "fotel", txt.count("fotel"),
                          "komin", txt.count("komin"), "pytajniki", txt.count("?"))
        # Zostaw w selektorze miejsce dla kolejnego wejścia. Oba wyniki po
        # weryfikacji są też na runnerze w katalogu wskazanym przez test.
        for ext in ("pdf", "docx", "epub"):
            adb("shell", "mv", f"{WYNIKI}/{nazwa}.{ext}", f"{archiwum}/")

    uruchom_konwersje(probki / "uszkodzony.pdf")
    komunikat = czekaj(powod_bledu, "czytelny powód odrzucenia uszkodzonego PDF")
    if negatywna:
        komunikat = ""
    if not komunikat or komunikat.casefold() == "nieznany błąd":
        raise RuntimeError("W2: uszkodzony.pdf nie ma czytelnego komunikatu o przyczynie.")
    print(f"W2: uszkodzony.pdf → {komunikat}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("probki", type=Path)
    parser.add_argument("wyniki", type=Path)
    parser.add_argument("--proba-negatywna", action="store_true", help="Symuluje brak komunikatu dla uszkodzonej próbki.")
    opcje = parser.parse_args()
    opcje.wyniki.mkdir(parents=True, exist_ok=True)

    with ZipFile(opcje.apk) as apk:
        abi_apk = {nazwa.split("/")[1] for nazwa in apk.namelist() if nazwa.startswith("lib/") and nazwa.endswith(".so")}
    abi_emulatora = set(adb("shell", "getprop", "ro.product.cpu.abilist").split(","))
    if abi_apk and abi_apk.isdisjoint(abi_emulatora):
        raise RuntimeError(f"ABI APK {sorted(abi_apk)} nieobsługiwane przez obraz Androida {sorted(abi_emulatora)}.")
    adb("shell", "cmd", "connectivity", "airplane-mode", "enable")
    adb("shell", "svc", "wifi", "disable")
    adb("shell", "svc", "data", "disable")
    czekaj(sprawdz_offline, "tryb samolotowy bez aktywnej sieci domyślnej")
    adb("install", "-g", str(opcje.apk), limit=120)
    uprawnienia = adb("shell", "dumpsys", "package", APP)
    if "android.permission.INTERNET" in uprawnienia:
        raise RuntimeError("W1: w zainstalowanym APK jest uprawnienie INTERNET.")
    adb("shell", "dumpsys", "deviceidle", "whitelist", f"+{APP}")
    wybierz_folder_wyniku()
    sprawdz_konwersje(opcje.probki, opcje.wyniki, opcje.proba_negatywna)
    if not sprawdz_offline():
        raise RuntimeError("W1: na końcu próby emulator miał działającą sieć domyślną.")
    print("W1: konwersja zakończona przy wyłączonej sieci.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.SubprocessError, OSError, ET.ParseError, BadZipFile) as blad:
        print(f"BŁĄD testu emulatora: {blad}", file=sys.stderr)
        sys.exit(1)
