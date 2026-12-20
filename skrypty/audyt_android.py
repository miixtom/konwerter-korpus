"""Publiczne PDF-y z ustalonego podziału, ocena na wydanym APK emulatora."""
import json
import re
import shutil
import time
from pathlib import Path
import test_emulatora as ui
from ocena_ksiazek import ocena_struktury as ocena


def czasy():
    def znajdz(id):
        for _ in range(7):
            el=ui.szukaj(lambda e:ui.pole(e,id))
            if el:
                return el
            ui.adb("shell","input","swipe","500","1450","500","380","400")
        raise RuntimeError(id)
    time.sleep(2)
    time.sleep(1)
    ui.dotknij(znajdz("techToggle"))
    txt=znajdz("tvReport").get("text","")
    return re.findall(r"Rozbicie czasu: [\w •/]+|model struktury tabel: \d+ tabel \(średnio \d+ ms\)",txt)


def pomiar(probki, katalog, negatywna):
    out = Path("metryki")
    out.mkdir(exist_ok=True)
    for name in Path("ids").read_text().split():
        pdf = Path("bn/docs") / name / (name + ".pdf")
        shutil.copyfile(pdf, probki / "tom.pdf")
        ui.uruchom_konwersje(probki / "tom.pdf")
        start = time.monotonic()
        peak = 0

        def gotowe():
            nonlocal peak
            mem = ui.adb("shell", "dumpsys", "meminfo", ui.APP)
            m = re.search(r"TOTAL PSS:\s*(\d+)|^\s*TOTAL\s+(\d+)", mem, re.M)
            if m:
                peak = max(peak, int(m[1] or m[2]))
            return ui.sprawdz_wyniki("tom", katalog)

        ui.czekaj(gotowe, name, limit=3600)
        dt = time.monotonic() - start
        try:
            print("ETAPY", name, czasy(), flush=True)
        except Exception as exc:
            print("Brak czasów",type(exc).__name__,str(exc) if isinstance(exc,RuntimeError) else "")
        r = {}
        ref = Path("wz", name + ".json")
        if ref.exists():
            tsv = ref.with_suffix(".tsv")
            r = ocena.main(str(katalog / "tom.epub"), str(ref), str(tsv) if tsv.exists() else None)
            r["strony_pdf"] = json.loads(ref.read_text())["strony"]
        r.update(seconds=dt, pss_kib=peak)
        from collections import Counter
        g = r.get("g1",{})
        r["typ2"] = Counter(x.get("wz_rola") or "brak" for x in g.get("fp",[]))
        r["typ3"] = g.get("poziom_macierz",{})
        r = {k:v for k,v in r.items() if isinstance(v,(int,float)) or k in ("typ2","typ3","typ4n","typ4d","typ5","typ6")}
        # G1 bez cytatów
        (out / (name+".json")).write_text(json.dumps(r))
        print("METRYKI", name, json.dumps(r), flush=True)
        for ext in ("pdf","docx","epub"):
            ui.adb("shell","mv",f"{ui.WYNIKI}/tom.{ext}",f"/sdcard/Documents/{name}.{ext}")


ui.sprawdz_konwersje = pomiar
ui.main()
