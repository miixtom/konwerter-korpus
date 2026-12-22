"""Źródła i materiał do adnotacji bez wyników aplikacji."""
from pathlib import Path
import os, json, csv, subprocess, sys, shutil, tempfile, time
import img2pdf

import wzorzec

sh=int(os.environ['SH'])
root=Path('bn/docs')
d3=Path('dane/k5/d3.txt').read_text().split()
pairs=list(map(json.loads,open('dane/k5/pary.jsonl')))
rows=list(csv.DictReader(open('dane/k5/bn.tsv'),delimiter='\t'))

mode=sys.argv[1]
assert mode=='dev' and 0 <= sh < 8
if sh<8:
    ids=[k['id'] for k in rows if int(k['id'][1])==sh and
         (k['id'] in d3 if mode=='d3' else k['split']==mode)]
    if ids:
        subprocess.run(['python3','skrypty/ocena_ksiazek/ksiazki_bn.py'],check=True,
                       env=dict(os.environ,OUT='bn',SHARD=str(sh),NSHARD='8',N='10',MAXSTR='200',CZAS='60'))
        for name in ids:
            oai=json.loads((root/name/'meta.json').read_text())['oai']
            assert oai==next(x['oai'] for x in rows if x['id']==name)
from skany_tabel import skany

candidates = []
for name in ids:
    pdf = root/name/(name+'.pdf')
    w = Path('wz')/(name+'.json')
    wzorzec.main(str(pdf), str(w), dev_id=name, tabele=True)
    data = json.loads(w.read_text())
    pages = {}
    for tab in data['tabele']:
        p = tab['p']
        pages[p] = pages.get(p, 0) + sum(any(c.isdigit() for c in t) for *_, t in tab['komorki'])
    for rank, p in enumerate(sorted(pages, key=lambda p: -pages[p])):
        candidates.append((rank, -pages[p], name, p))

scans = []
chosen = sorted(candidates)[:4 if sh<6 else 3]
expected = sorted((r['id'],int(r['strona_pdf'])) for r in csv.DictReader(
    open('skrypty/tabele-dev.tsv'),delimiter='\t') if r['wariant']=='scan' and r['id'] in ids)
assert expected == sorted((n,p) for _,_,n,p in chosen)
for name in ids:
    pages = sorted(p for _, _, n, p in chosen if n == name)
    if not pages:
        continue
    data = json.loads((Path('wz')/(name+'.json')).read_text())
    for key in ('strony_wiersze','strony_wym','strony_grafika'):
        data[key] = [data[key][p-1] for p in pages]
    data.update(strony=len(pages), spis=[], zakladki=[], mapa=pages)
    for key in ('tabele','bez_siatki'):
        data[key] = [dict(t,p=pages.index(t['p'])+1) for t in data[key] if t['p'] in pages]
    for prefix in ('scan-', 'pale-'):
        scan = prefix+name
        dst = root/scan
        dst.mkdir()
        skany(str(root/name/(name+'.pdf')),name,pages,str(dst/(scan+'.pdf')),prefix=='pale-')
        (Path('wz')/(scan+'.json')).write_text(json.dumps(data))
        scans.append(scan)
Path('ids').write_text('\n'.join(ids+scans))
