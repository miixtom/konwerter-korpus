"""Źródła i materiał do adnotacji bez wyników aplikacji."""
from pathlib import Path
import os, json, csv, subprocess, sys
from kwalifikacja import para
from wzorzec_epub import epub_blocks, etykiety_z_epub
import wzorzec

sh=int(os.environ['SH'])
root=Path('bn/docs')
d3=Path('dane/k5/d3.txt').read_text().split()
pairs=list(map(json.loads,open('dane/k5/pary.jsonl')))
rows=list(csv.DictReader(open('dane/k5/bn.tsv'),delimiter='\t'))
source={k['id']:k for k in map(json.loads,open('kandydaci.jsonl'))}
mode=sys.argv[1]
if sh<8:
    ids=[k['id'] for k in rows if int(k['id'][1])==sh and
         (k['id'] in d3 if mode=='d3' else k['split']==mode)]
    if ids:
        subprocess.run(['python3','skrypty/ocena_ksiazek/ksiazki_bn.py'],check=True,
                       env=dict(os.environ,OUT='bn',SHARD=str(sh),NSHARD='8',N='10',MAXSTR='200',CZAS='60'))
        for name in ids:
            oai=json.loads((root/name/'meta.json').read_text())['oai']
            assert oai==next(x['oai'] for x in rows if x['id']==name)
else:
    selected=[k for k in pairs if k['id'] in d3] if mode=='d3' else pairs
    ids=[]
    for k in selected[sh-8::(2 if mode=='d3' else 8)]:
        name=k['id']
        assert source[name]['rola']=='ocena'
        r=para(source[name],root)
        assert r['epub']==k['sha'] and r['pages']==k['pages'], (name,r['pages'])
        ids.append(name)
for name in ids:
    d=root/name
    w=Path('wz')/(name+'.json')
    wzorzec.main(str(d/(name+'.pdf')),str(w))
    a=json.loads(w.read_text())
    if sh>=8:
        blocks=epub_blocks(str(d/(name+'.epub')))
        diag=etykiety_z_epub(a,blocks)
        print(name,diag['pokrycie'])
        assert diag['pokrycie']>=.8
        seen=set()
        ref=[]
        for i,pg in enumerate(a['strony_wiersze'],1):
            for l in pg:
                if l['role']=='nag' and l['eb'] not in seen:
                    seen.add(l['eb'])
                    ref.append((l['lvl'],i,blocks[l['eb']]['t']))
        assert ref
        with open('wz/'+name+'.tsv','w') as f:
            for lvl,p,t in ref: print(lvl,p,' '.join(t.split()),sep='\t',file=f)
    if mode=='d3':
        with open('wynik/'+name+'.txt','w') as f:
            if sh>=8:
                for j,b in enumerate(blocks):
                    if b['typ']=='nag': print(j,b['lvl'],b['t'][:160],file=f)
                print(Path('wz/'+name+'.tsv').read_text(),file=f)
            else:
                for x in a['zakladki']: print('Z',x.get('p_txt'),x['lvl'],x['t'],file=f)
                for x in a['spis']: print('S',x.get('p'),x['t'],file=f)
            for i,pg in enumerate(a['strony_wiersze'],1):
                for l in pg:
                    if l['role']=='nag' or l['b'] or l['sz']>a['body']+.5:
                        print(i,l['sz'],l['role'],l['t'][:130],file=f)
Path('ids').write_text('\n'.join(ids))
