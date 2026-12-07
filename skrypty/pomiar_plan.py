#!/usr/bin/env python3
"""Plan przebiegu pomiaru: losowanie warstwowe z puli (dane/pula.jsonl) — NA_KAT dokumentów z każdej kategorii, kolejne
przebiegi biorą kolejne (stałe tasowanie per kategoria, przesunięcie = PRZEBIEG), więc bez powtórek, dopóki kategoria się
nie wyczerpie. Strony: pierwsze MAXSTRON (jawnie w planie — stron_plan; strażnik M1 pilnuje, że przetworzono wszystkie).
  NA_KAT=6 PRZEBIEG=1 NSHARD=16 MAXSTRON=30 python3 pomiar_plan.py dane/pula.jsonl plan.jsonl"""
import sys, os, json, hashlib
from collections import defaultdict
NA, PR, NS, MX = (int(os.environ[k]) for k in ("NA_KAT", "PRZEBIEG", "NSHARD", "MAXSTRON"))
pula = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
# rozłączność z treningiem B (M6): dokument, który po zbudowaniu puli trafił do treningu (r18: 1), nie jest mierzony
zf = os.environ.get("ZEBRANE"); TR = set(l.strip() for l in open(zf) if l.strip()) if zf and os.path.exists(zf) else None
wyk = [w["id"] for w in pula if TR is not None and w.get("oai") in TR]
pula = [w for w in pula if w["id"] not in wyk]
json.dump({"trening_znany": TR is not None, "wykluczone_z_treningu": wyk}, open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), "plan_info.json"), "w"))
kat = defaultdict(list)
for w in pula: kat[w["kategoria"]].append(w)
plan = []
for k, ws in sorted(kat.items()):
    ws.sort(key=lambda w: hashlib.sha1(("pomiar" + w["id"]).encode()).hexdigest())
    n = len(ws); st = ((PR - 1) * NA) % n
    for w in [ws[(st + i) % n] for i in range(min(NA, n))]:
        skan = w["cechy"].get("skan", 0) >= 0.5
        plan.append({"id": w["id"], "url": w["url"], "sha1": w["sha1"], "kategoria": k, "jezyk": w.get("jezyk", "pl"),
                     "tryby": ["skan_rz"] if skan else ["cyfrowy", "skan"], "stron_plan": min(MX, w["cechy"]["stron"]),
                     "mb": w.get("mb", 0)})
# shardy: równoważenie wg kosztu (strony × tryby; skan ~10× droższy od cyfrowego)
koszt = lambda p: p["stron_plan"] * sum(10 if t != "cyfrowy" else 1 for t in p["tryby"])
obc = [0] * NS
for p in sorted(plan, key=koszt, reverse=True):
    s = obc.index(min(obc)); p["shard"] = s; obc[s] += koszt(p)
with open(sys.argv[2], "w") as f:
    for p in plan: f.write(json.dumps(p, ensure_ascii=False) + "\n")
print(f"wykluczone (w treningu B): {len(wyk)}" + ("" if TR is not None else " — LISTA TRENINGU NIEZNANA (M6)"))
print(f"plan: {len(plan)} dokumentów z {len(kat)} kategorii, stron {sum(p['stron_plan'] for p in plan)}, obciążenie shardów {min(obc)}–{max(obc)}")
