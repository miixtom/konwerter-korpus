"""Statystyki sparowane na dokument, bez zastępowania brakujących pomiarów."""
import csv
from pathlib import Path
import json
from statistics import mean
import sys

root=Path(sys.argv[1])
mode=sys.argv[2]
assert mode in ('dev','test')
groups={mode:[]}
cats={}
for r in csv.DictReader(open('dane/k5/bn.tsv'),delimiter='\t'):
    if r['split']==mode:
        groups[mode].append(r['id'])
        cats[r['id']]=r['D2'].split(',')
if mode=='test':
    groups['D1']=[]
    for r in map(json.loads,open('dane/k5/pary.jsonl')):
        if r['D1']: groups['D1'].append(r['id'])
        cats[r['id']]=r['D2']
    coverage={f.stem:float(f.read_text()) for f in root.glob('k5-*/*.coverage')}
    groups['D1 ≥80%']=[i for i in groups['D1'] if coverage[i]>=.80]
    assert len(groups['D1 ≥80%'])>=30
    for name in Path('dane/k5/skany.txt').read_text().split():
        cats['scan-'+name]=['skany','EN']
    for name,labels in cats.items():
        for label in labels:
            groups.setdefault('D2 '+label,[]).append(name)
    d3=Path('dane/k5/d3.txt').read_text().split()
    groups['D3 auto']=d3
    groups['D3 ręczny']=d3

def load(suffix):
    return {f.name.split('.')[0]:json.loads(f.read_text()) for f in root.glob('k5-*/*.'+suffix)}
a,b=load('before.json'),load('after.json')
assert a.keys()==b.keys()==cats.keys(), (cats.keys()-b.keys(),b.keys()-a.keys())
print('| Grupa | Miara | n | Przed | Po | Różnica |')
print('|---|---|---:|---:|---:|---:|')
def report(group,key,x,y):
    print(f'| {group} | {key} | {len(x)} | {mean(x):.6f} | {mean(y):.6f} | {mean(y)-mean(x):+.6f} |')
for group,ids in groups.items():
    if group=='D3 ręczny':
        a,b=load('before.manual'),load('after.manual')
        assert set(d3)==a.keys()==b.keys()
    for key in ('nag_F1 nag_P nag_R bow_F1 kolejnosc nav_link poziom poziom_wzgl'.split() if group==mode else ['nag_F1']):
        ok=[i for i in ids if a[i].get(key)!=None and b[i].get(key)!=None]
        if ok: report(group,key,[a[i][key] for i in ok],[b[i][key] for i in ok])
        if key=='nag_F1' and len(ok)!=len(ids):
            print('<!-- brak F1',sorted(set(ids)-set(ok)),'-->')
if mode=='test':
    for v in ['before','after']:
        manual=load(v+'.manual')
        auto=load(v+'.json')
        for i in d3:
            print(i,v,auto[i].get('nag_F1'),manual[i].get('nag_F1'))
diff=load('diff')
assert diff.keys()==cats.keys()
print('Różnice tekstu', [i for i,d in diff.items() if not all(v['identical'] for v in d.values())])
if mode=="dev" and all((root/f"k5-{i}"/"stale-ocr").is_file() for i in range(8)):
    print("Wspólny OCR, bez pomiaru czasu i pamięci całej konwersji.")
    sys.exit(0)
for group,rg in [('BN',range(8)),('pary i skany',range(8,16))]:
    if group!='BN' and mode=='dev':continue
    for v in ['before','after']:
        m=[(root/f'k5-{i}'/(v+'.time')).read_text().split() for i in rg]
        print(group,v,'suma s',round(sum(float(s) for s,r in m),2),'maks. KiB',max(int(r) for s,r in m))
