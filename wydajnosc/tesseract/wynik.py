"""Różnice wariantów wobec base i błąd słów/znaków wobec wzorca. wynik.py <katalog wyników> <próbki>"""
import sys, re, collections, glob, os
from rapidfuzz.distance import Levenshtein as L
D, P = sys.argv[1:3]
def strony(f):
    r = collections.OrderedDict(); k = None
    for w in open(f, encoding='utf8'):
        m = re.match(r'## (\S+) (psm\d+) conf (\d+)', w)
        if m: k = (m[1], m[2]); r[k] = ([w], [])
        else: r[k][1 if w[0] == '@' else 0].append(w)
    return r
def norm(t):
    for a, b in (('ﬁ', 'fi'), ('ﬂ', 'fl'), ('’', "'"), ('‘', "'"), ('”', '"'), ('“', '"'), ('„', '"'), ('–', '-'), ('—', '-'), ('\u00ad', '')): t = t.replace(a, b)
    return re.sub(r'(\w)-\s*\n\s*(\w)', r'\1\2', t).split()
V = sorted({os.path.basename(f)[:-4].split('.')[0] for f in glob.glob(D + '/*.txt')})
for lang in ('pol', 'eng'):
    B = strony(f'{D}/base.{lang}.txt')
    for v in V:
        X = strony(f'{D}/{v}.{lang}.txt'); txt = sum(X[k][0] != B[k][0] for k in B); pel = sum(X[k] != B[k] for k in B)
        o = [f'{v:8}{lang} stron {len(B)}: inny tekst {txt}, inne ramki/pewnosc/tekst {pel}']
        for rodz in ('czyste', 'skan'):
            z = n = zc = nc = 0
            for (f, psm), (t, _) in X.items():
                if psm != 'psm3' or ('_skan' in f) != (rodz == 'skan'): continue
                g = collections.Counter(norm(open(f'{P}/{f[:-4]}.gt', encoding='utf8').read())); h = collections.Counter(norm(''.join(t[1:])))
                z += sum((g - h).values()); n += sum(g.values())
            o.append(f'{rodz} slowa zgubione/zle {z}/{n} = {100*z/max(1,n):.2f}%')
        print(' | '.join(o))
