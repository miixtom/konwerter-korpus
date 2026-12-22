"""Tylko liczniki i pozycje, bez zawartości komórek."""
import json, sys
from pathlib import Path
import hist94
import ocena_struktury as o

name,v=sys.argv[1:]
ref=Path('wz',name+'.json')
w=json.loads(ref.read_text())
epub=str(Path('run',v,name,'wynik.epub'))
before=hist94.main(epub,str(ref))
after=o.main(epub,str(ref))
out={k:val for k,val in after.items() if k.startswith('tab_') or k=='tabele'}
out['changes']=[k for k in before if before[k]!=after.get(k)]
out['mapa']=w.get('mapa',[])
tables=[]
o.epub_blocks(epub,tables)
out['n_out']=sum(bool(s.strip()) for t in tables for *_,s in t['komorki'])
name=v+'-'+name
row=json.dumps(out,ensure_ascii=False,separators=(',',':'))
Path('wynik',name+'.json').write_text(row)
for i in range(0,len(row),3000):print('MET94',name,i,row[i:i+3000],flush=True)
