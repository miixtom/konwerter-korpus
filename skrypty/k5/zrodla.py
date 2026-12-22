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
scans=[]
for name in ids:
    d=root/name
    w=Path('wz')/(name+'.json')
    import ref90
    ref90.main(str(d/(name+'.pdf')),str(w)+'.old')
    wzorzec.main(str(d/(name+'.pdf')),str(w),dev_id=name)
    a=json.loads(w.read_text())
    if (mode=='dev' and sh<3 and name==ids[0]) or (mode=='test' and sh>=8):
        scan='scan-'+name
        dst=root/scan
        dst.mkdir()
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['pdftoppm','-gray','-jpeg','-r','180',str(d/(name+'.pdf')),tmp+'/p'],check=True)
            pages=sorted(Path(tmp).glob('p*.jpg'))
            assert len(pages)==a['strony']
            with (dst/(scan+'.pdf')).open('wb') as f:
                img2pdf.convert(*map(str,pages),outputstream=f)
        for suffix in (['.json','.tsv'] if sh>=8 else ['.json']):
            shutil.copyfile('wz/'+name+suffix,'wz/'+scan+suffix)
        scans.append(scan)
ids=scans+ids
Path('ids').write_text('\n'.join(ids))
