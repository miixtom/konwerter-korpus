"""Źródła i materiał do adnotacji bez wyników aplikacji."""
from pathlib import Path
import os, json, csv, subprocess, sys, shutil, tempfile, time
import img2pdf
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
assert mode in ('dev','test','d3','kontrola')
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
    if mode=='test' and Path('braki.txt').exists():
        missing=Path('braki.txt').read_text().split()
        assert set(missing)<={r['id'] for r in pairs}
        selected=[x for x in selected if x['id'] in missing]
    ids=[]
    for k in selected[sh-8::(2 if mode=='d3' else 1 if Path('braki.txt').exists() else 8)]:
        name=k['id']
        assert source[name]['rola']=='ocena'
        for attempt in range(3):
            try:
                r=para(source[name],root)
                break
            except Exception:
                if attempt==2: raise
                time.sleep(8)

        assert r['epub']==k['sha'] and r['pages']==k['pages'], (name,r['pages'])
        ids.append(name)
scans=[]
for name in ids:
    d=root/name
    w=Path('wz')/(name+'.json')
    wzorzec.main(str(d/(name+'.pdf')),str(w))
    a=json.loads(w.read_text())
    if sh>=8:
        blocks=epub_blocks(str(d/(name+'.epub')))
        diag=etykiety_z_epub(a,blocks)
        print(name,diag['pokrycie'],flush=True)
        # Zapisać również słabe dopasowania. Oddzielny raport dla progu G2b.
        Path('wynik/'+name+'.coverage').write_text(str(diag['pokrycie']))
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
    if mode=='test' and name in Path('dane/k5/skany.txt').read_text().split():
        scan='scan-'+name
        dst=root/scan
        dst.mkdir()
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['pdftoppm','-gray','-jpeg','-r','180',str(d/(name+'.pdf')),tmp+'/p'],check=True)
            pages=sorted(Path(tmp).glob('p*.jpg'))
            assert len(pages)==a['strony']
            with (dst/(scan+'.pdf')).open('wb') as f:
                img2pdf.convert(*map(str,pages),outputstream=f)
        for suffix in ['.json','.tsv']:
            shutil.copyfile('wz/'+name+suffix,'wz/'+scan+suffix)
        scans.append(scan)
ids+=scans
Path('ids').write_text('\n'.join(ids))
