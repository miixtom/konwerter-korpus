"""python3 skrypty/k5/sprawdz.py <kandydaci.jsonl z fecbfb7> <*.meta.jsonl z wydania struktura-p>"""
from pathlib import Path
import csv
import hashlib
import json
import re
import sys

data=Path('dane/k5')
pairs=list(map(json.loads, (data/'pary.jsonl').open()))
pool={x['id']:x for x in map(json.loads,open(sys.argv[1]))}
train=[x for f in Path(sys.argv[2]).glob('*.meta.jsonl') for x in map(json.loads,f.open())]
assert len(train)>=507
def keys(k):
    return {k['id'],k['epub'],re.sub(r'\W','',k['tytul'].casefold())}
excluded=set().union(*(keys(k) for k in train))
assert len(set(x['sha'] for x in pairs))==len(pairs)
assert sum(k['D1'] for k in pairs)>=30
for row in pairs:
    x=pool[row['id']]
    assert x['rola']=='ocena' and (not row['D1'] or x['jezyk']=='en')
    assert not (keys(x)&excluded),x['id']
bn=list(csv.DictReader((data/'bn.tsv').open(),delimiter='\t'))
assert len(set(x['oai'] for x in bn))==len(bn)==80
for i,k in enumerate(sorted(bn,key=lambda x: hashlib.sha256(x['id'].encode()).digest())):
    assert k['split']==('dev' if i<40 else 'test')
test={k['id'] for k in bn if k['split']=='test'} | {k['id'] for k in pairs}
d3=set((data/'d3.txt').read_text().split())
assert d3<=test and len(d3)==10
assert set((data/'skany.txt').read_text().split())<=test
for k in d3:
    rows=(Path('dane/wzorzec_reczny')/(k+'.tsv')).read_text().splitlines()
    assert rows and len(set(rows))==len(rows)
    for line in rows:
        lvl,p,t=line.split('\t')
        assert 1<=int(lvl)<=3 and int(p)>0 and t.strip()
print('OK, trening',len(train),'w tym unikalnych ID',len({x['id'] for x in train}),'pary',len(pairs),'D3',len(d3))
