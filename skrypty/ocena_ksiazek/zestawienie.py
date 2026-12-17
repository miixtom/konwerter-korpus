#!/usr/bin/env python3
"""Zestawienie miar struktury: python3 zestawienie.py <katalog z */struktura.json (rekurencyjnie)> > tabela.tsv
Wiersz na książkę + średnie osobno: tor cyfrowy, „jako skan” (_skan) i całość."""
import os, sys, json
COLS = ["wzorzec", "nag_F1", "nag_P", "nag_R", "poziom", "poziom_wzgl", "nav_link", "druk_link", "nav_smieci", "paginy", "paginy_wyj",
        "listy_F1", "podpisy_F1", "kolejnosc", "bow_F1", "nag_wzorzec", "nag_wyj", "nav", "stron", "paginy2"]
fmt = lambda v: "—" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))


def table(rows):
    out = ["ksiazka\t" + "\t".join(COLS)]
    for ID, d in sorted(rows): out.append(ID + "\t" + "\t".join(fmt(d.get(c)) for c in COLS))
    for nm, sel in (("ŚREDNIA oryginały", lambda i: not i.endswith("_skan")), ("ŚREDNIA jako skan", lambda i: i.endswith("_skan")), ("ŚREDNIA", lambda i: True)):
        rs = [d for i, d in rows if sel(i)]
        if not rs: continue
        avg = []
        for c in COLS:
            v = [d.get(c) for d in rs if isinstance(d.get(c), (int, float)) and not isinstance(d.get(c), bool)]
            avg.append(fmt(sum(v) / len(v)) if v and c != "wzorzec" else (str(len(rs)) + " ks." if c == "wzorzec" else ""))
        out.append(nm + "\t" + "\t".join(avg))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    rows = []
    for root, dirs, files in os.walk(sys.argv[1]):
        if "struktura.json" in files: rows.append((os.path.basename(root), json.load(open(os.path.join(root, "struktura.json")))))
    sys.stdout.write(table(rows))
