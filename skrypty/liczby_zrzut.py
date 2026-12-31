"""Podmienia liczby_dok w paczce oceny: ten sam wynik, a obok zapis porównywanych tekstów (ZRZUT=katalog, tylko do zaszyfrowanego podglądu)."""
import json, os, sys
import liczby_dok_org
pozycje_spisu = getattr(liczby_dok_org, "pozycje_spisu", None)      # nowsza miara (KonwerterPDF #390); starsza jej nie ma
def liczby(gt, out, spis=False):
    r = liczby_dok_org.liczby(gt, out, spis); k = os.environ.get("ZRZUT"); f = sys._getframe(1).f_locals
    if k: v, i = f.get("ver") or f.get("v"), f["ID"]; json.dump(dict(gt=gt, out=out, spis=spis, **r), open(f"{k}/{v}~{i}.json", "w"), ensure_ascii=False)
    return r
