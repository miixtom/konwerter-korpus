import copy, podsumuj_bez as p
def dane(**zm):
    D = {}
    for m in ("obecny", *p.WAR):
        for g in p.G: D[m, g] = {f"d{i}": dict(lg=10, lm=10, ld=30, lb=50, bow=90.0) for i in range(4)}
    for (m, g), d in D.items():
        for r in d.values():
            for k, v in zm.get(m, {}).get(g, zm.get(m, {}).get("*", {})).items(): r[k] += v
            r["lb"] = r["lg"] + r["lm"] + r["ld"]
    return D
G0 = next(iter(p.G)); f = lambda **z: p.ocen(dane(**z))
assert f()[1] == []
assert f(T1={G0: dict(bow=.3)}, T2={G0: dict(bow=.3, ld=-2)})[1] == ["T2"]
assert f(T1={G0: dict(bow=.3, ld=2)})[1] == []                      # szkoda w liczbach
assert f(W1={"*": dict(ld=-4, lg=1)}, W2={"*": dict(ld=-3)})[1] == ["W1"]  # równy stosunek: pierwszy
assert f(W1={"*": dict(ld=-5, lg=2)})[1] == []                      # 2,5 błędnej na zgubioną
assert f(W2={"*": dict(ld=-5, bow=-.06)})[1] == []
assert f(Z={G0: dict(lm=-1)})[1] == ["Z"]
D = dane(Z={G0: dict(lm=-3)}); D["Z", G0]["d0"].update(lm=11, lb=51); assert p.ocen(D)[1] == []   # jeden dokument gorszy
print("test_podsumuj_bez: OK")
