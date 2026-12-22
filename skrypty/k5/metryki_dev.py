"""Dev: tylko liczniki, skróty i numery wierszy. Bez cytatów."""
import json, sys
from pathlib import Path
from hashlib import sha256
import hist90
import ocena_struktury as o

name,v=sys.argv[1:]
ref=Path('wz',name+'.json')
old=Path('wz',name.removeprefix('scan-')+'.json.old')
w=json.loads(ref.read_text())
epub=str(Path('run',v,name,'wynik.epub'))
before=hist90.main(epub,str(old))
after=o.main(epub,str(ref))
keys=['nag_F1','poziom','bow_F1','paginy2','listy_F1_v3','listy_wzorzec','listy_wyj']
out={k:after.get(k) for k in keys+['paginy3','listy2','listy2_wzorzec']}
out['changes']={k:before.get(k) for k in keys if before.get(k)!=after.get(k)}
out['ref']=sha256(old.read_bytes()).hexdigest()
if v=='base' and not name.startswith('scan-'):
    def h(l):return sha256(o.norm(l['t']).encode()).hexdigest()[:16]
    out['omit']=[[p,j,h(l),l['powod2']] for p,pg in enumerate(w['strony_wiersze'],1) for j,l in enumerate(pg,1) if 'powod2' in l]
    out['total']=sum(l['role']=='lista' for pg in w['strony_wiersze'] for l in pg)
    out['grid']=sum(bool(l.get('siatka')) for pg in w['strony_wiersze'] for l in pg)
    out['skip']=[[p,h(l),o.powod_pomijania(w,p,l)] for p,pg in enumerate(w['strony_wiersze'],1)
                 for l in pg if l['role'] in ('pagina','numer') and o.powod_pomijania(w,p,l)]
    out['margins']=[[p,h(l)] for p,pg in enumerate(w['strony_wiersze'],1)
                    for l in pg if l['role'] in ('pagina','numer') and not o.norm(l['t']).isdigit()]
row=json.dumps(out,ensure_ascii=False,separators=(',',':'))
Path('wynik',name+'.'+v+'.json').write_text(row)
for i in range(0,len(row),3000):print('MET90',name,v,i,row[i:i+3000],flush=True)
