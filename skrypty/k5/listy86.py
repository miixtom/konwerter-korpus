"""Statystyki bez tekstów. Macierz trafień pozwala powtórzyć rachunek bez ponownej konwersji."""
import sys,json,re,zlib,base64
from hashlib import sha256
from pathlib import Path
from collections import defaultdict
import ocena_struktury as o
import wzorzec as w

def key(t):
    return ' '.join(o.norm(o.LEAD.sub('',t)).split()[:5])

def traits(pg,i):
    l=pg[i]
    t=l['t'].strip()
    x=l['x0']
    sz=max(1,l['sz'])
    prev=pg[i-1] if i else None
    nex=pg[i+1] if i+1<len(pg) else None
    def delta(k):
        return round((k['x0']-x)/sz,1) if k else None
    def end(k):
        return bool(re.search(r'[.!?…:;][”»")\]]*$',k['t'].strip())) if k else None
    repeats=[j-i for j,k in enumerate(pg) if 0<abs(j-i)<=10 and k['t'].strip()[:1]==t[:1]
             and abs(k['x0']-x)<=1.2*sz and k['role']=='lista']
    s=t[1:].lstrip()
    return dict(x=round(x,1),sz=round(sz,1),m=ord(t[0]),rep=repeats,
                before=delta(prev),after=delta(nex),end=end(prev),stop=end(l),
                colon=bool(prev and prev['t'].rstrip().endswith(':')),
                low=s[:1].islower(),upper=s[:1].isupper(),space=t[1:2]==' ',
                aside=bool(re.search(r'\s[–—-]\s',s)),speech=bool(re.search(
                r'\s[–—-]\s*(?:powiedzia|rzek|odpar|spyta|mówi|zapyta|krzykn|odpowiedzia|doda|szepn|zawoła|stwierdzi|mrukn|przerwa|said|asked|replied)',s,re.I)),
                prior=prev['role'] if prev else '-',following=nex['role'] if nex else '-',
                nextlow=bool(nex and nex['t'][:1].islower()),
                gap=round((l['top']-prev['bot'])/sz,1) if prev else None,
                firstword=bool(re.match(r'^(?:I|II|III|IV|V|VI|VII|VIII|IX|X)[.)] ',t)),words=len(t.split()),numbered=bool(w.NUMLIST.match(t)))
def main(name):
    ref=Path('wz',name+'.json')
    pages=json.loads(ref.read_text())['strony_wiersze']
    epub=str(Path('run/candidate',name,'wynik.epub'))
    B,_=o.epub_blocks(epub)
    metric=o.main(epub,str(ref))
    by=defaultdict(list)
    for n,b in enumerate(B):
        by[b['p']].append((n,b['k'],key(b['t'])))
    rows=[]
    for p,pg in enumerate(pages,1):
        for i,l in enumerate(pg):
            t=l['t'].strip()
            num=re.match(r'^(\(?)(\d{1,3})([.)])\s+\S',t)
            if l['role']!='lista' and not (l['role']=='tekst' and (num or w.NUMLIST.match(t))): continue
            k=key(t)
            hits=[(n,kind) for q in (p-1,p,p+1) for n,kind,s in by[q] if len(k)>=4 and s
                  and (s.startswith(k) or k.startswith(s) and len(s)>=8)]
            rows.append(dict(p=p,i=i+1,h=sha256(o.norm(t).encode()).hexdigest()[:16],
                             orig=l['role']=='lista',size=len(k),tp=bool(hits and hits[0][1]=='li'),
                             ids=[n for n,kind in hits if kind=='li'],
                             num=int(num[2]) if num else None,pattern=num[1]+'n'+num[3] if num else None,
                             **traits(pg,i)))
    data=dict(rows=rows,ref=sha256(ref.read_bytes()).hexdigest(),metric={k:v for k,v in metric.items() if k.startswith('listy')})
    raw=json.dumps(data,separators=(',',':')).encode()
    Path('wynik',name+'.json').write_bytes(raw)
    s=base64.b64encode(zlib.compress(raw,9)).decode()
    for i in range(0,len(s),2500):print('O6META',name,i,s[i:i+2500],flush=True)
    print('O6END',name,len(rows),sha256(raw).hexdigest(),flush=True)
if __name__=='__main__':main(sys.argv[1])
