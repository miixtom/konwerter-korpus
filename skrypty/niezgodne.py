"""Niezgodności O2 na zbiorze testowym, przed przesunięciami decyzji wieloklasowych."""
import json
import numpy as np


def zapisz(path, pt, th, nag, role, y, groups, pages, docs, meta, x, indices, names, test_pairs):
    if len(pages) != len(y):
        raise ValueError("Inna liczba stron i etykiet")
    scores = pt[:, nag].sum(1)
    mismatch = np.flatnonzero((scores >= th) != np.isin(y, nag))
    non_heads = [i for i in range(len(role)) if i not in nag]
    with open(path, "w", encoding="utf-8") as out:
        for i in mismatch:
            doc = docs[groups[i]]
            src = meta[doc]
            if (src.get("profil") == "pary") != test_pairs:
                raise ValueError("Nieoczekiwane źródło testu")
            labels = nag if scores[i] >= th else non_heads
            pred = labels[pt[i, labels].argmax()]
            row = dict(id=doc, p=int(pages[i]), oai=src["oai"], pdf=src.get("pdf") or src.get("zrodlo"),
                       y=role[y[i]], pred=role[pred], typ="FP" if scores[i] >= th else "FN",
                       prog=float(th), wynik=float(scores[i]),
                       f={k: round(float(v), 6) for k, v in zip(names, x[indices[i]]) if np.isfinite(v)})
            print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=out)
