# Pomiar szybkości i skuteczności uczenia (10.12): warianty parametrów LightGBM przy równym budżecie czasu na macierzy
# z trenuj_c.py (ZRZUT). Użycie: bench_c.py macierz.npz sekundy wariant[@ułamek_dokumentów],...  → JSON na wiersz.
import sys, time, json, numpy as np, lightgbm as lgb
d = np.load(sys.argv[1]); X = d["X"]; Y = d["Y"]; G = d["G"]; te = d["te"]; wa = d["wa"]; ROLE = list(d["ROLE"]); RU = list(d["role_used"])
T = float(sys.argv[2]); warianty = sys.argv[3].split(",")
tr = ~te & ~wa; TP = 0.35
freq = np.bincount(Y[tr], minlength=len(ROLE)).astype(float); freq[0] /= TP
cw = np.where(freq > 0, (freq.max() / np.maximum(freq, 1)) ** 0.5, 0); SW = cw.copy(); SW[0] = cw[0] / TP
def makro(p, y):
    f = []
    for r in RU:
        c = ROLE.index(r); tp = ((p == c) & (y == c)).sum(); fp = ((p == c) & (y != c)).sum(); fn = ((p != c) & (y == c)).sum()
        f.append(2 * tp / max(1, 2 * tp + fp + fn))
    return float(np.mean(f))
def fm(preds, data): return "F1", makro(np.asarray(preds).reshape(len(data.get_label()), -1).argmax(1), data.get_label().astype(int)), True
P0 = dict(objective="multiclass", num_class=len(ROLE), learning_rate=0.08, num_leaves=63, min_data_in_leaf=50, feature_fraction=0.8,
          bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, verbose=-1, num_threads=4, metric="None")
V = {"baza": {}, "bin63": {"max_bin": 63}, "lr02": {"learning_rate": 0.2}, "goss": {"data_sample_strategy": "goss", "bagging_fraction": 1.0, "bagging_freq": 0},
     "tekst12": {"_q": 0.35}, "bag05": {"bagging_fraction": 0.5}, "razem": {"max_bin": 63, "learning_rate": 0.2, "_q": 0.35, "bagging_fraction": 0.5},
     "razem_lr12": {"max_bin": 63, "learning_rate": 0.12, "_q": 0.35, "bagging_fraction": 0.5}}
rs = np.random.RandomState(1)
trd = np.unique(G[tr]); np.random.RandomState(7).shuffle(trd)
for w in warianty:
    w, _, fr = w.partition("@"); fr = float(fr or 1)
    p = dict(P0); p.update(V[w]); q = p.pop("_q", 1.0)
    sel = np.isin(G, trd[:max(1, int(len(trd) * fr))])
    idx = np.where(tr & sel & ((Y != 0) | (rs.rand(len(Y)) < q)))[0]; sw = SW[Y[idx]].copy(); sw[Y[idx] == 0] /= q
    t0 = time.time(); ds = lgb.Dataset(X[idx], Y[idx], weight=sw, params={"max_bin": p.get("max_bin", 255)}); dv = lgb.Dataset(X[wa], Y[wa], reference=ds)
    ds.construct(); dv.construct(); tb = time.time() - t0
    hist = []
    def stop(env):
        hist.append((env.iteration + 1, round(time.time() - t1, 1), env.evaluation_result_list[0][2]))
        if time.time() - t1 > T: raise lgb.callback.EarlyStopException(env.iteration, env.evaluation_result_list)
    t1 = time.time()
    m = lgb.train(p, ds, 2000, valid_sets=[dv], feval=fm, callbacks=[stop, lgb.early_stopping(80, verbose=False)])
    tt = time.time() - t1; bi = max(hist, key=lambda h: h[2])
    ft = makro(m.predict(X[te], num_iteration=bi[0]).argmax(1), Y[te])
    out = {"wariant": w, "frac": fr, "wierszy": len(idx), "binowanie_s": round(tb, 1), "iteracji": len(hist), "s_na_iter": round(tt / len(hist), 2),
           "best_it": bi[0], "best_t": bi[1], "F1_wal": round(bi[2], 4), "F1_test": round(ft, 4),
           "krzywa": [h for h in hist if h[0] % 20 == 0]}
    print(json.dumps(out), flush=True)
