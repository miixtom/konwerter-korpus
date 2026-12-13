"""Z0 i AUTO: numery przebiegów bez raportu z planem wyboru, po jednym na linię."""
import json
import re
import sys
from pathlib import Path


def ma_plan(plik):
    try:
        raport = json.loads(plik.read_text(encoding="utf-8"))
        strony = raport["zalozenia"]["Z3_plan_wyboru"]["stron"]
        # Bez plan.json strażnik zapisuje „0/None” (r30 s8, awaria instalacji).
        # Poprawny plan może dać zero dokumentów, np. przy pustej kolejce.
        return isinstance(strony, str) and bool(re.fullmatch(r"[0-9]+/[0-9]+", strony))
    except (OSError, ValueError, KeyError, TypeError):
        return False


if __name__ == "__main__":
    katalog, runda, *przebiegi = sys.argv[1:]
    for numer in przebiegi:
        if not ma_plan(Path(katalog) / f"b_r{runda}_s{numer}.raport.json"):
            print(numer)
