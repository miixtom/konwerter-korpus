"""Źródła i materiał do adnotacji bez wyników aplikacji."""
from pathlib import Path
import os, json, csv, subprocess, sys, shutil, tempfile, time
import wzorzec

sh=int(os.environ['SH'])
root=Path('bn/docs')
rows=list(csv.DictReader(open('dane/k5/bn.tsv'),delimiter='\t'))
mode=sys.argv[1]
assert mode == "dev" and 0 <= sh < 8
ids=[]
selected=['B002_pl', 'B005_pl', 'B010_pl', 'B107_pl', 'B206_pl', 'B208_pl', 'B301_pl', 'B306_pl', 'B308_pl', 'B309_pl', 'B502_pl', 'B504_pl', 'B507_en', 'B508_pl', 'B510_pl', 'B605_pl', 'B606_pl', 'B607_pl', 'B610_en', 'B709_pl']
expected=[k for k in rows if int(k['id'][1])==sh and k['split']=='dev' and k['id'] in selected]
subprocess.run(['python3','skrypty/ocena_ksiazek/ksiazki_bn.py'],check=True,
               env=dict(os.environ,OUT='bn',SHARD=str(sh),NSHARD='8',N='10',MAXSTR='200',CZAS='60'))
for row in expected:
    name=row['id']
    meta=root/name/'meta.json'
    if not meta.exists() or json.loads(meta.read_text())['oai']!=row['oai']:
        print('Pominięto: brak lub inne OAI',name)
        continue
    ids.append(name)
    wzorzec.main(str(root/name/(name+'.pdf')),str(Path('wz')/(name+'.json')))
Path('ids').write_text('\n'.join(ids))
