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
WYNIKI = "/sdcard/Documents/KonwerterWyniki"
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
    # Wyłącznie czysty emulator z syntetycznymi próbkami. Bez treści dokumentów.
    widok = sorted({(e.get("package"), e.get("resource-id"), e.get("content-desc"), e.get("text") if pole(e, "title") or pole(e, "root_title") else "")
                    for e in elementy() if e.get("resource-id") or e.get("content-desc")})
    print("Elementy ekranu przy przekroczeniu czasu:", widok[:45], flush=True)
    raise RuntimeError(f"Upłynął czas oczekiwania: {opis}.")


def szukaj(warunek):
    return next((element for element in elementy() if warunek(element)), None)


def dotknij(element):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", element["bounds"]))
    print("Dotknięcie", element.get("resource-id"), element.get("bounds"), flush=True)
    adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))


def dotknij_gdy(warunek, opis):
    dotknij(czekaj(lambda: szukaj(warunek), opis))


def otworz_aplikacje():
    adb("shell", "am", "force-stop", APP)
    wynik = adb("shell", "am", "start", "-W", "-n", f"{APP}/.MainActivity")
    if "Status: ok" not in wynik:
        raise RuntimeError(f"Nie udało się otworzyć aplikacji: {wynik}")


def wybierz_lokalizacje(nazwy, cel, folder=None, oczekiwany=None):
    """Start bywa w pamięci wewnętrznej, ostatnim katalogu lub na liście ostatnich."""
    def dysk(e):
        return pole(e, "root_title") and e.get("text") in nazwy

    def akcja():
        widok = elementy()
        for e in widok:
            if pole(e, "title") and e.get("text") == cel:
                return "cel", e
        for e in widok:
            if folder and pole(e, "title") and e.get("text") == folder:
                return "folder", e
            if dysk(e):
                return "dysk", e
        for e in widok:
            if e.get("content-desc") in {"Show roots", "Open navigation drawer", "Show navigation drawer"}:
                return "menu", e
            if pole(e, "drawer_edge"):
                return "krawędź", e
        return None

    rodzaj, e = czekaj(akcja, "lokalizacja lub plik w DocumentsUI")
    print("DocumentsUI:", rodzaj, cel, flush=True)
    if rodzaj == "krawędź":
        _, top, _, bottom = map(int, re.findall(r"\d+", e["bounds"]))
        y = str((top + bottom) // 2)
        adb("shell", "input", "swipe", "1", y, "800", y, "400")
    else:
        dotknij(e)
    if rodzaj in ("menu", "krawędź"):
        dotknij_gdy(dysk, "lokalny dysk urządzenia")
    if rodzaj != "cel":
        dotknij_gdy(lambda e: pole(e, "title") and e.get("text") == cel, f"otwarcie {cel}")
    if oczekiwany:
        # Podczas pierwszego odświeżenia lista może się przesunąć. Ponawiamy
        # wyłącznie dotknięcie tego samego katalogu, nigdy potwierdzenie uprawnień.
        def otwarty():
            widok = elementy()
            if any(pole(item, "title") and item.get("text") == oczekiwany for item in widok):
                return True
            for item in widok:
                if pole(item, "title") and item.get("text") == cel:
                    dotknij(item)
                    break
            return False
        czekaj(otwarty, f"zawartość katalogu {cel}")


def wybierz_folder_wyniku():
    otworz_aplikacje()
    dotknij_gdy(lambda e: pole(e, "btnPickOut"), "przycisk wyboru folderu")
    model = adb("shell", "getprop", "ro.product.model")
    wybierz_lokalizacje({model, "Internal storage"}, "Documents", oczekiwany="KonwerterWyniki")
    dotknij_gdy(lambda e: e.get("text") == "KonwerterWyniki", "folder wynikowy")
    dotknij_gdy(lambda e: e.get("text", "").upper() == "USE THIS FOLDER", "zatwierdzenie folderu")
    dotknij_gdy(lambda e: e.get("text", "").upper() == "ALLOW", "nadanie dostępu do folderu")
    czekaj(lambda: szukaj(lambda e: pole(e, "tvOut") and e.get("text") == "KonwerterWyniki"), "wybrany folder")


def uruchom_konwersje(nazwa):
    otworz_aplikacje()
    dotknij_gdy(lambda e: pole(e, "btnPickPdf"), "przycisk wyboru PDF")
    wybierz_lokalizacje({"Downloads"}, nazwa, "Download")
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


def sprawdz_konwersje(katalog, negatywna):
    for nazwa in ("cyfrowy", "skan", "kolumny"):
        uruchom_konwersje(f"{nazwa}.pdf")
        czekaj(lambda: sprawdz_wyniki(nazwa, katalog), f"{nazwa}: gotowe pliki EPUB i DOCX", limit=120)
        print(f"W2: {nazwa}.pdf → poprawne pakiety EPUB i DOCX.", flush=True)

    uruchom_konwersje("uszkodzony.pdf")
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
    adb("shell", "mkdir", "-p", WYNIKI, "/sdcard/Download")
    for plik in sorted(opcje.probki.glob("*.pdf")):
        adb("push", str(plik), f"/sdcard/Download/{plik.name}")
    wybierz_folder_wyniku()
    sprawdz_konwersje(opcje.wyniki, opcje.proba_negatywna)
    if not sprawdz_offline():
        raise RuntimeError("W1: na końcu próby emulator miał działającą sieć domyślną.")
    print("W1: konwersja zakończona przy wyłączonej sieci.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.SubprocessError, OSError, ET.ParseError, BadZipFile) as blad:
        print(f"BŁĄD testu emulatora: {blad}", file=sys.stderr)
        sys.exit(1)
