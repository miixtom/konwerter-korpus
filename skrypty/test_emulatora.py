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
# Poza pamięcią współdzieloną: zapis zrzutu w /sdcard przeładowywał listę w DocumentsUI co sekundę
# i gubił dotknięcia (przebiegi 49483400904–49485305685).
EKRAN = "/data/local/tmp/konwerter-ci.xml"
ZRZUT_PNG = "/data/local/tmp/konwerter-ci.png"
# Przycisk szuflady lokalizacji w DocumentsUI (Android 11, angielski i polski interfejs).
SZUFLADA = {"Show roots", "Pokaż katalogi główne", "Open navigation drawer"}
DIAG = None  # katalog na zrzuty ekranu przy błędzie (ustawiany w main)
_zrzuty = 0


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


def zrzut(opis):
    """Zapisuje stan ekranu (PNG, XML, aktywne okno) i wypisuje widoczne elementy do logu."""
    global _zrzuty
    print(f"--- Stan ekranu przy błędzie: {opis}", flush=True)
    try:
        okno = adb("shell", "dumpsys", "window", "displays")
        fokus = [w.strip() for w in okno.splitlines() if "mCurrentFocus" in w or "mFocusedApp" in w]
        print("\n".join(fokus[:2]), flush=True)
        okna = adb("shell", "dumpsys", "window", "windows")
        widoczne = [w.strip() for w in okna.splitlines() if w.strip().startswith("Window #")]
        print("Okna:\n  " + "\n  ".join(widoczne[:15]), flush=True)
        wejscie = adb("shell", "dumpsys", "input")
        print("Input (obscured/untrusted/touchable):\n  " + "\n  ".join(
            w.strip()[:200] for w in wejscie.splitlines()
            if re.search(r"obscur|untrusted|touchOcclusion|documentsui", w, re.I))[:3000], flush=True)
        def logcat(*a):
            return subprocess.run(["adb", "logcat", "-d", *a], capture_output=True, text=True,
                                  errors="replace", timeout=25).stdout
        awarie = logcat("-b", "crash", "-t", "80")
        if awarie.strip():
            print("Logcat (bufor awarii):\n" + awarie[-6000:], flush=True)
        zdarzenia = logcat("-b", "main,system,events", "-t", "4000")
        istotne = [w for w in zdarzenia.splitlines()
                   if re.search(rf"{re.escape(APP)}|has died|lowmemorykiller|am_kill|am_crash|am_anr|"
                                r"OutOfMemory|FATAL", w)]
        print("Logcat (proces aplikacji):\n  " + "\n  ".join(w[:300] for w in istotne[-60:]), flush=True)
        for e in elementy():
            tekst, opis_e, ident = e.get("text", ""), e.get("content-desc", ""), e.get("resource-id", "")
            if tekst or opis_e or ident:
                print(f"  [{e.get('package', '')}] id={ident} text={tekst!r} desc={opis_e!r} bounds={e.get('bounds', '')}",
                      flush=True)
        if DIAG:
            _zrzuty += 1
            DIAG.mkdir(parents=True, exist_ok=True)
            adb("pull", EKRAN, str(DIAG / f"{_zrzuty:02d}-ekran.xml"))
            adb("shell", "screencap", "-p", ZRZUT_PNG)
            adb("pull", ZRZUT_PNG, str(DIAG / f"{_zrzuty:02d}-ekran.png"))
    except (subprocess.SubprocessError, OSError, ET.ParseError) as blad:
        print(f"  (zrzut nieudany: {blad})", flush=True)


def czekaj(warunek, opis, limit=45):
    do = time.monotonic() + limit
    while time.monotonic() < do:
        wynik = warunek()
        if wynik:
            return wynik
        time.sleep(1)
    zrzut(opis)
    raise RuntimeError(f"Upłynął czas oczekiwania: {opis}.")


def szukaj(warunek):
    return next((element for element in elementy() if warunek(element)), None)


def srodek(element):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", element["bounds"]))
    return (x1 + x2) // 2, (y1 + y2) // 2


def dotknij(element, czas_ms=0):
    """Dotknięcie środka elementu; czas_ms > 0 to przyciśnięcie o tej długości (gest „swipe” w miejscu)."""
    x, y = map(str, srodek(element))
    if czas_ms:
        adb("shell", "input", "swipe", x, y, x, y, str(czas_ms))
    else:
        adb("shell", "input", "tap", x, y)


def dotknij_gdy(warunek, opis):
    dotknij(czekaj(lambda: szukaj(warunek), opis))


def otworz_aplikacje():
    adb("shell", "am", "force-stop", APP)
    wynik = adb("shell", "am", "start", "-W", "-n", f"{APP}/.MainActivity")
    if "Status: ok" not in wynik:
        raise RuntimeError(f"Nie udało się otworzyć aplikacji: {wynik}")


def w_selektorze(ekran):
    return any("documentsui" in e.get("package", "") for e in ekran)


def otworz_selektor(przycisk, opis, proby=3, limit=20):
    """Dotyka przycisku aplikacji i czeka na systemowy selektor plików; ponawia, gdy dotknięcie przepadło
    (np. ekran aplikacji jeszcze się układał) albo selektor uruchamia się wolno przy pierwszym starcie."""
    for proba in range(1, proby + 1):
        dotknij_gdy(lambda e: pole(e, przycisk), opis)
        do = time.monotonic() + limit
        while time.monotonic() < do:
            if w_selektorze(elementy()):
                return
            time.sleep(1)
        print(f"Selektor plików nie otworzył się po dotknięciu „{opis}” (próba {proba}/{proby}).", flush=True)
    zrzut(f"selektor plików po „{opis}”")
    raise RuntimeError(f"Nie otworzył się systemowy selektor plików po dotknięciu: {opis}.")


def sciezka(ekran):
    """Kolejne człony ścieżki z paska nawigacji DocumentsUI (np. ['sdk_gphone_x86_64', 'Documents'])."""
    return [e.get("text", "") for e in ekran if pole(e, "breadcrumb_text")]


def wybierz_lokalizacje(nazwy, limit=90, folder=None, urzadzenie=()):
    """Przechodzi w DocumentsUI do lokalizacji z `nazwy`. Selektor często otwiera się od razu w pamięci
    urządzenia (bez przycisku szuflady — przebieg 49482716415): wtedy wystarczy ścieżka z paska nawigacji.
    `folder` (np. 'Download') pozwala dojść do celu przez pamięć urządzenia, gdy selektor otworzył się tam.
    Inaczej lokalizacja jest wybierana z listy (widoczna lub po otwarciu szuflady)."""
    proba = 0
    do = time.monotonic() + limit
    while time.monotonic() < do:
        ekran = elementy()
        czlony = sciezka(ekran)
        if czlony and (czlony[-1] in nazwy or (folder and czlony[-1] == folder)):
            return
        # Tytuł paska narzędzi (bez id, u góry ekranu) — gdy w lokalizacji głównej nie ma paska ścieżki.
        if not czlony and any(e.get("text") in nazwy and not e.get("resource-id")
                              and int(re.findall(r"\d+", e.get("bounds", "[0,9999]"))[1]) < 300 for e in ekran):
            return
        if folder and czlony and czlony[-1] in urzadzenie:
            wejdz_do(folder)
            return
        # Pozycja w szufladzie ma id root_title albo android:id/title (przebieg 49487108429); wybór sprawdzany
        # po ścieżce, na zmianę dotknięcie i klawiatura (dotknięcia w DocumentsUI bywają ignorowane).
        cel = next((e for e in ekran if e.get("text") in nazwy
                    and (pole(e, "root_title") or e.get("resource-id") == "android:id/title")), None)
        if cel:
            if proba % 2 == 0:
                dotknij(cel)
            else:
                aktywuj_klawiatura(cel.get("text", ""))
            proba += 1
            time.sleep(2)
            continue
        szuflada = next((e for e in ekran if e.get("content-desc") in SZUFLADA), None)
        if szuflada:
            dotknij(szuflada)
            time.sleep(2)  # szuflada musi się rozsunąć, zanim kolejny zrzut; inaczej drugie dotknięcie trafi w nią
        time.sleep(1)
    zrzut(f"lokalizacja {sorted(nazwy)} w selektorze plików")
    raise RuntimeError(f"Upłynął czas oczekiwania: lokalizacja {sorted(nazwy)} w selektorze plików.")


def _zawiera(element, x, y):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", element["bounds"]))
    return x1 <= x <= x2 and y1 <= y <= y2


def _powierzchnia(element):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", element["bounds"]))
    return max(0, x2 - x1) * max(0, y2 - y1)


def aktywuj_klawiatura(tekst, klawisze=40):
    """Przesuwa fokus klawiszem TAB, aż trafi na element obejmujący napis `tekst` (kafelek, przycisk — nie całą
    listę: przebieg 49486152847, ENTER na liście nic nie robił), i naciska ENTER.
    Zwraca True, gdy ENTER został naciśnięty na właściwym elemencie."""
    for _ in range(klawisze):
        ekran = elementy()
        cel = next((e for e in ekran if e.get("text") == tekst), None)
        if not cel or not ekran:
            return False
        x, y = srodek(cel)
        limit_pola = 0.15 * max(_powierzchnia(e) for e in ekran)
        fokus = [e for e in ekran if e.get("focused") == "true" and _zawiera(e, x, y) and _powierzchnia(e) <= limit_pola]
        if fokus:
            adb("shell", "input", "keyevent", "KEYCODE_ENTER")
            print(f"Klawiatura: ENTER na „{tekst}”.", flush=True)
            return True
        adb("shell", "input", "keyevent", "KEYCODE_TAB")
    print(f"Klawiatura: fokus nie dotarł do „{tekst}” po {klawisze} TAB.", flush=True)
    return False


def nacisnij(warunek, opis, limit=90):
    """Naciska element selektora (przycisk, plik), aż zniknie z ekranu: na zmianę dotknięcie i klawiatura.
    W DocumentsUI na emulatorze API 30 wstrzyknięte dotknięcia bywają ignorowane (przebiegi 49483972398, 49484675894)."""
    proba = 0
    do = time.monotonic() + limit
    while time.monotonic() < do:
        cel = szukaj(warunek)
        if not cel:
            if proba:
                return
            time.sleep(1)
            continue
        if proba % 2 == 0:
            dotknij(cel)
        else:
            aktywuj_klawiatura(cel.get("text", ""))
        proba += 1
        time.sleep(2)
    zrzut(opis)
    raise RuntimeError(f"Upłynął czas oczekiwania: {opis}.")


def wejdz_do(folder, limit=90):
    """Wchodzi do folderu w DocumentsUI i sprawdza to po ścieżce; ponawia dotknięcie, bo lista potrafi się
    przesunąć tuż po wczytaniu (komunikat „Can't use this folder” — przebieg 49483400904)."""
    # Sposoby wejścia, po kolei: dotknięcie napisu, przyciśnięcie 150 ms napisu, przyciśnięcie 150 ms środka kafelka.
    # Przebieg 49483972398: krótkie `input tap` w kafelek folderu DocumentsUI (Android 11) bywa ignorowane.
    # Przebieg 49484675894: żaden rodzaj dotyku nie zadziałał — wtedy klawiatura (TAB do folderu, ENTER).
    sposoby = ("tap", "klawiatura")
    proba = 0
    do = time.monotonic() + limit
    while time.monotonic() < do:
        ekran = elementy()
        czlony = sciezka(ekran)
        if czlony and czlony[-1] == folder:
            if proba:
                print(f"Folder {folder}: wejście sposobem „{sposoby[(proba - 1) % len(sposoby)]}”.", flush=True)
            return
        wejscie = next((e for e in ekran if e.get("text") == folder and e.get("resource-id") == "android:id/title"),
                       None)
        if not wejscie:
            time.sleep(1)
            continue
        sposob = sposoby[proba % len(sposoby)]
        proba += 1
        if sposob == "tap":
            dotknij(wejscie)
        elif sposob == "press":
            dotknij(wejscie, czas_ms=150)
        else:
            aktywuj_klawiatura(folder)
        time.sleep(2)
    zrzut(f"folder {folder}")
    raise RuntimeError(f"Upłynął czas oczekiwania: folder {folder}.")


def wybierz_folder_wyniku():
    otworz_aplikacje()
    otworz_selektor("btnPickOut", "przycisk wyboru folderu")
    model = adb("shell", "getprop", "ro.product.model")
    wybierz_lokalizacje({model, "Internal storage"})
    wejdz_do("Documents")
    wejdz_do("KonwerterWyniki")
    nacisnij(lambda e: e.get("text", "").upper() == "USE THIS FOLDER", "zatwierdzenie folderu")
    nacisnij(lambda e: e.get("text", "").upper() == "ALLOW", "nadanie dostępu do folderu")
    czekaj(lambda: szukaj(lambda e: pole(e, "tvOut") and e.get("text") == "KonwerterWyniki"), "wybrany folder")


def uruchom_konwersje(nazwa):
    otworz_aplikacje()
    otworz_selektor("btnPickPdf", "przycisk wyboru PDF")
    model = adb("shell", "getprop", "ro.product.model")
    wybierz_lokalizacje({"Downloads"}, folder="Download", urzadzenie={model, "Internal storage"})
    nacisnij(lambda e: e.get("text") == nazwa, f"otwarcie {nazwa}")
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
    global DIAG
    DIAG = opcje.wyniki / "diag"

    with ZipFile(opcje.apk) as apk:
        abi_apk = {nazwa.split("/")[1] for nazwa in apk.namelist() if nazwa.startswith("lib/") and nazwa.endswith(".so")}
    abi_emulatora = set(adb("shell", "getprop", "ro.product.cpu.abilist").split(","))
    if abi_apk and abi_apk.isdisjoint(abi_emulatora):
        raise RuntimeError(f"ABI APK {sorted(abi_apk)} nieobsługiwane przez obraz Androida {sorted(abi_emulatora)}.")
    abi_glowne = adb("shell", "getprop", "ro.product.cpu.abi")
    print(f"ABI APK: {sorted(abi_apk)}; ABI emulatora: {abi_glowne}.", flush=True)
    if abi_apk and abi_glowne not in abi_apk:
        # Przebieg 49501007756: OCR (tesseract) w wersji ARM przez libndk_translation → SIGILL w wątku ocr-w0.
        # Skanu nie da się wtedy sprawdzić; potrzebny APK emulatorowy z bibliotekami tego ABI (build.yml KonwerterPDF).
        raise RuntimeError(f"APK bez bibliotek {abi_glowne}: OCR na emulatorze kończy się awarią tłumaczenia ARM "
                           f"(SIGILL). Potrzebny APK emulatorowy z {abi_glowne}.")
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
