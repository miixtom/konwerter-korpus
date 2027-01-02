#!/usr/bin/env python3
"""Magazyn stron książek: raz pobrana strona i raz sprawdzony kandydat zostają na stałe. Zasady: dane/czyste/MAGAZYN.md.

Pobieranie: z serwera idą tylko potrzebne strony (zakresy bajtów pliku DjVu albo PDF), w tempie, na które serwer pozwala.
Rejestr (wydanie „strony”): indeks_*.jsonl (co jest w którym archiwum) i werdykty_*.jsonl (kandydaci odrzuceni na podstawie publicznych danych).
  python3 magazyn.py indeks <archiwum> <rola> <wyjście> <zrodla.jsonl...>   lista dokumentów na wejściu, po jednym w wierszu
  python3 magazyn.py stan <katalog z indeks_*.jsonl>                        ile dzieł jest w magazynie"""
import collections, datetime, glob, io, json, os, re, struct, subprocess, sys, threading, time

CALY = 4_000_000                                             # mniejszy plik: od razu cały, jednym żądaniem
BLOK = 262_144


class Przerwa(Exception):
    """Serwer od dłuższego czasu odmawia: kończymy część, a kandydaci zostają na następny raz."""


class BladSerwera(Exception): pass


class Pobieracz:
    """Jedno żądanie naraz. Po 429 albo 503 czekamy tyle, ile każe serwer, i zwalniamy; po serii udanych powoli przyspieszamy."""
    def __init__(self, sesja, odstep=1.0, cierpliwosc=1500, spij=time.sleep, zegar=time.time):
        self.s = sesja; self.odstep = self.naj = odstep; self.cierpliwosc = cierpliwosc; self.spij = spij; self.zegar = zegar
        self.lock = threading.Lock(); self.zle_od = None; self.dobre = 0; self.stat = collections.Counter()

    def __call__(self, url, zakres=None):
        """→ (treść, czy to tylko zakres). Brak pliku albo inny trwały błąd: BladSerwera."""
        with self.lock:
            inne = 0
            while True:
                if self.zle_od is not None and self.zegar() - self.zle_od > self.cierpliwosc: raise Przerwa("serwer odmawia")
                try: r = self.s.get(url, headers={"Range": f"bytes={zakres[0]}-{zakres[1] - 1}"} if zakres else {}, timeout=300)
                except Exception as e: r = None; blad = type(e).__name__
                self.stat["żądań"] += 1
                if r is not None and r.status_code in (200, 206):
                    self.stat["bajtów"] += len(r.content); self.zle_od = None; self.dobre += 1
                    if self.dobre % 10 == 0: self.odstep = max(self.naj, self.odstep * 0.8)
                    self.spij(self.odstep); return r.content, r.status_code == 206
                if r is not None and r.status_code in (429, 503):
                    self.stat["429"] += 1; self.dobre = 0
                    if self.stat["429"] == 1: print("odmowa serwera:", r.status_code, {k: v for k, v in r.headers.items() if k.lower() in ("retry-after", "server", "content-type", "x-cache")}, re.sub(r"(?s)<style.*?</style>|<[^>]+>|\s+", " ", r.text)[-700:], flush=True)      # powód bywa w treści, np. wymagany podpis programu
                    self.zle_od = self.zegar() if self.zle_od is None else self.zle_od; self.odstep = min(60, self.odstep * 2)
                    w = r.headers.get("Retry-After", ""); self.spij(min(900, int(w) + 2 if w.isdigit() else 60) + self.odstep); continue
                inne += 1
                if inne >= 4 or r is not None and r.status_code in (403, 404, 410, 416): raise BladSerwera(f"HTTP {r.status_code}" if r is not None else blad)
                self.spij(5 * inne)


def scal(zakresy, luka=65_536):
    """Sąsiednie zakresy w jednym żądaniu: mała luka jest tańsza niż osobne żądanie."""
    W = []
    for a, b in sorted(zakresy):
        if W and a - W[-1][1] <= luka: W[-1][1] = max(W[-1][1], b)
        else: W.append([a, b])
    return [tuple(x) for x in W]


class Calosc(Exception):
    """Serwer oddał cały plik mimo prośby o zakres."""


def djvu_strony(get, url, rozmiar, strony, plik):
    """Plik z dziurami: nagłówek, potrzebne strony i dołączone do nich słowniki. ddjvu czyta z niego te strony jak z całego."""
    def dociagnij(Z, f):
        for a, b in scal(Z):
            d, cz = get(url, (a, min(b, rozmiar)))
            if not cz: raise Calosc(d)
            if len(d) != min(b, rozmiar) - a: raise ValueError("niepełny zakres")
            f.seek(a); f.write(d)
    with open(plik, "w+b") as f:
        f.truncate(rozmiar); dociagnij([(0, BLOK)], f); f.seek(0); g = f.read(BLOK)
        if g[:8] != b"AT&TFORM" or g[12:20] != b"DJVMDIRM": raise ValueError("nie jest to zbiór stron DjVu")
        dl = struct.unpack(">I", g[20:24])[0]
        if 24 + dl > BLOK: dociagnij([(BLOK, 24 + dl)], f); f.seek(0); g = f.read(24 + dl)
        if not g[24] & 0x80: raise ValueError("DjVu w osobnych plikach")
        n = struct.unpack(">H", g[25:27])[0]; od = struct.unpack(f">{n}I", g[27:27 + 4 * n])
        s = subprocess.run(["bzz", "-d", "-", "-"], input=g[27 + 4 * n:24 + dl], capture_output=True, check=True).stdout
        roz = [int.from_bytes(s[3 * i:3 * i + 3], "big") for i in range(n)]; fl = s[3 * n:4 * n]; t = s[4 * n:].split(b"\0"); ID = {}; k = 0
        for i in range(n): ID[t[k]] = i; k += 1 + bool(fl[i] & 0x80) + bool(fl[i] & 0x40)
        st = [i for i in range(n) if fl[i] & 0x3f == 1]; mam = set(); chce = {st[x - 1] for x in strony}
        Z = [(0, min(od))] if min(od) > max(BLOK, 24 + dl) else []
        while chce:
            dociagnij(Z + [(od[i], od[i] + roz[i] + 8) for i in chce], f); Z = []; mam |= chce; nast = set()
            for i in chce:                                   # kawałki INCL wskazują wspólne słowniki
                f.seek(od[i]); b = f.read(roz[i])
                if b[:4] != b"FORM": raise ValueError("zły początek strony")
                p = 12
                while p + 8 <= len(b):
                    c, m = b[p:p + 4], struct.unpack(">I", b[p + 4:p + 8])[0]
                    if c == b"INCL": nast.add(ID[b[p + 8:p + 8 + m].strip(b"\0\n ")])
                    p += 8 + m + (m & 1)
            chce = nast - mam
    return {x: x for x in strony}


class Zdalny(io.RawIOBase):
    """Plik na serwerze czytany blokami; każdy blok pobierany raz."""
    def __init__(self, get, url, rozmiar): self.get, self.url, self.n, self.p, self.B, self.ile = get, url, rozmiar, 0, {}, 0
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.p
    def seek(self, o, w=0): self.p = o + (0, self.p, self.n)[w]; return self.p
    def readinto(self, b):
        ile = min(len(b), self.n - self.p)
        if ile <= 0: return 0
        A, Z = self.p // BLOK, (self.p + ile - 1) // BLOK; brak = [i for i in range(A, Z + 1) if i not in self.B]
        for a, k in scal([(i * BLOK, (i + 1) * BLOK) for i in brak], 0):
            self.ile += 1
            if self.ile > 60: raise ValueError("za dużo żądań")              # plik rozsypany: taniej wziąć całość
            d, cz = self.get(self.url, (a, min(k, self.n)))
            if not cz: raise Calosc(d)
            if len(d) != min(k, self.n) - a: raise ValueError("niepełny zakres")
            for j in range(0, len(d), BLOK): self.B[(a + j) // BLOK] = d[j:j + BLOK]
        d = b"".join(self.B[i] for i in range(A, Z + 1)); x = self.p - A * BLOK; b[:ile] = d[x:x + ile]; self.p += ile; return ile


def pdf_strona(r, nr):
    """Strona bez czytania całego drzewa stron: w dużej książce każda strona leży gdzie indziej, więc samo przejście drzewa kosztowałoby setki żądań."""
    from pypdf import PageObject
    w = r.trailer["/Root"]["/Pages"].get_object(); nr -= 1; odz = {}
    while True:
        odz.update({k: w[k] for k in ("/Resources", "/MediaBox", "/CropBox", "/Rotate") if k in w}); K = w["/Kids"]; lisc = None
        if int(w["/Count"]) == len(K): lisc = K[nr]
        else:
            for x in K:
                o = x.get_object(); n = int(o.get("/Count", 1)) if o.get("/Type") != "/Page" else 1
                if nr < n: break
                nr -= n
            else: raise ValueError("brak strony")
            if o.get("/Type") != "/Page": w = o; continue
            lisc = x
        o = lisc.get_object()
        if o.get("/Type") != "/Page": raise ValueError("nietypowe drzewo stron")
        p = PageObject(r, lisc if hasattr(lisc, "idnum") else None); p.update(odz); p.update(o); return p


def pdf_strony(get, url, rozmiar, strony, plik):
    """Mały PDF z samymi potrzebnymi stronami, skopiowanymi bez zmiany obrazu."""
    import pypdf
    from pypdf.generic import NameObject
    z = Zdalny(get, url, rozmiar); w = pypdf.PdfWriter()
    try: r = pypdf.PdfReader(io.BufferedReader(z, 65_536), strict=True); r.strict = False      # tryb swobodny przy otwarciu sprawdza każdy obiekt, czyli cały plik
    except pypdf.errors.PdfReadError: r = pypdf.PdfReader(io.BufferedReader(z, 65_536), strict=False)
    for x in strony:
        p = pdf_strona(r, x)
        for k in ("/Annots", "/B", "/AA", "/StructParents"):                 # odsyłacze ciągnęłyby za sobą inne strony
            if k in p: del p[NameObject(k)]
        w.add_page(p)
    with open(plik, "wb") as f: w.write(f)
    return {x: i for i, x in enumerate(strony, 1)}


def pobierz_strony(get, url, rozmiar, strony, plik):
    """Zapisuje w „plik” potrzebne strony → {numer w książce: numer w pliku}. Gdy pliku nie da się czytać częściami, pobiera całość."""
    caly = None
    if rozmiar > CALY:
        try: return (djvu_strony if plik.endswith(".djvu") else pdf_strony)(get, url, rozmiar, list(strony), plik)
        except Calosc as e: caly = e.args[0]
        except (Przerwa, BladSerwera): raise
        except Exception as e: getattr(get, "stat", collections.Counter())["całość: " + type(e).__name__] += 1
    if caly is None: caly = get(url)[0]
    with open(plik, "wb") as f: f.write(caly)
    return {x: x for x in strony}


# ---- rejestr
TRWALE = ("za mało stron po korekcie", "licencja: ", "wąski skan", "suma skanu", "linie niezgodne")      # nigdy „zestaw oceny”: zbieżność z listą prywatną nie może być jawna
WAZNE_DNI = 180                                              # korekta w Wikiźródłach postępuje, więc po pół roku pytamy znowu


class Rejestr:
    """Katalog z plikami indeks_*.jsonl i werdykty_*.jsonl; brak katalogu znaczy pusty rejestr."""
    def __init__(self, kat="", kryterium="", dzis=None):
        self.kryt = kryterium; self.dzis = dzis or datetime.date.today(); self.odrz = {}; self.dok = {}
        czytaj = lambda w: (json.loads(l) for f in sorted(glob.glob(os.path.join(kat or "/brak", w))) for l in open(f, encoding="utf-8") if l.strip())
        for d in czytaj("werdykty_*.jsonl"):
            if (self.dzis - datetime.date.fromisoformat(d["data"])).days <= WAZNE_DNI and (d["kryterium"] == kryterium or not d["powod"].startswith(("za mało", "linie"))): self.odrz[d["id"]] = d["powod"]
        for d in czytaj("indeks_*.jsonl"): self.dok[d["dok"]] = d if d["rola"] == "rozstrz" else self.dok.get(d["dok"], d)     # ta sama książka w dwóch archiwach: ważniejsza rola próby

    def werdykt(self, plik, ident, powod):
        if powod and powod.startswith(TRWALE):
            with open(plik, "a", encoding="utf-8") as f: f.write(json.dumps(dict(id=ident, powod=powod, kryterium=self.kryt, data=self.dzis.isoformat()), ensure_ascii=False) + "\n")


def main():
    if sys.argv[1] == "indeks":
        arch, rola, wyj = sys.argv[2:5]; Z = {}
        for f in sys.argv[5:]:
            for l in open(f, encoding="utf-8"):
                if l.strip(): d = json.loads(l); Z[d["dok"]] = d
        I = sorted({l.strip() for l in sys.stdin if l.strip()}); brak = [i for i in I if i not in Z and i.rsplit("p", 1)[0] not in Z]
        if rola != "rozstrz" and len(brak) <= 0.1 * len(I):                  # książki bez żadnej dobrej linii nie mają wpisu: wiemy, że są, ale nic z nich nie bierzemy
            for i in brak: Z[i] = dict(podzial="bez wpisu", id=i.rsplit("_", 1)[0], jezyk=i.rsplit("_", 1)[-1][:2], tytul="", zrodlo="Wikiźródła")
            brak = []
        if brak or not I: sys.exit(f"::error::{arch}: {len(brak)} z {len(I)} dokumentów bez wpisu w rejestrze źródeł")
        with open(wyj, "w", encoding="utf-8") as h:
            for i in I:
                d = Z.get(i) or Z[i.rsplit("p", 1)[0]]; h.write(json.dumps({"dok": i, "archiwum": arch, "rola": rola or d["podzial"], **{k: d.get(k) for k in ("id", "jezyk", "zrodlo", "autor", "tytul", "adres", "licencja", "indeks", "strony", "sha256")}}, ensure_ascii=False) + "\n")
        print(f"{arch}: {len(I)} dokumentów")
    else:
        R = Rejestr(sys.argv[2]); print("w magazynie:", dict(collections.Counter((d["rola"], d["jezyk"]) for d in R.dok.values())), "| odrzuceni kandydaci:", len(R.odrz))
        import czyste_linie as C
        tr = {C.grupa(json.loads(l)) for f in glob.glob(f"{C.CZ}/linie*/zrodla.jsonl") for l in open(f, encoding="utf-8") if json.loads(l)["podzial"] == "trening"}
        w = sorted({d["dok"] for d in R.dok.values() if d["rola"] == "rozstrz" and C.grupa(d) in tr}); dz = collections.Counter(j for j, _ in {(d["jezyk"], C.grupa(d)) for d in R.dok.values() if d["rola"] == "rozstrz"})
        print("próba rozstrzygająca, różnych dzieł:", dict(dz))
        b = {C.grupa(d) for d in R.dok.values() if d["rola"] == "rozstrz"} - C.rozstrz()
        if b: print(f"::warning::{len(b)} odłożonych dzieł brakuje w rozstrz_stare.jsonl; dopisz je przed następnym zbieraniem linii")
        if w: sys.exit(f"::error::dzieła z treningu w zestawie rozstrzygającym: {len(w)}")


if __name__ == "__main__": main()
