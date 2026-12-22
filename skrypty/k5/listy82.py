"""Ślad O6. Bez tekstów i bez ingerencji w miarę."""
from hashlib import sha256
from pathlib import Path
import json, sys, re, unicodedata
from collections import defaultdict
import ocena_struktury as o
from rapidfuzz import fuzz

def digest(s):
    return sha256(s.encode()).hexdigest()[:16]

def key(t):
    return ' '.join(o.norm(o.LEAD.sub('',t)).split()[:5])

def marker(t):
    s=t.strip()
    if not s: return '-'
    m=re.match(r'^(\(?\d{1,3}[.)]|\[\d+\]|\(?[a-zA-Z][.)]|[ivxlcdm]+[.)])\s*',s)
    if m: return ('num' if any(c.isdigit() for c in m[1]) else 'lit')+m[1][-1]+digest(m[1])[:5]
    if not s[0].isalnum(): return 'U%04X'%ord(s[0])
    if s[0].isdigit(): return 'cyfra'
    if len(s)>1 and s[1]==' ': return 'litera'
    return '-'

def closest(k,seq):
    # Znormalizowany początek, również wewnątrz sklejonego akapitu.
    best=(0,0,0,'-','-')
    for j,t in enumerate(seq,1):
        s=o.norm(t)
        if not s or not k: continue
        a=' '+s+' '
        pos=a.find(' '+k+' ')
        if pos>=0:
            off=len(a[:pos].split())
            sc=100
        else:
            v=key(t)
            sc=round(fuzz.ratio(k,v[:len(k)]))
            off=0
            if len(s)>len(k) and sc<92:
                z=fuzz.partial_ratio_alignment(k,s)
                if z and z.score>sc:
                    sc=round(z.score)
                    off=len(s[:z.dest_start].split())
        if sc>best[0] or sc==best[0] and off<best[2]:
            best=(sc,j,off,marker(t),digest(t))
    return best

def run(name):
    d=Path('run/candidate')/name
    w=Path('wz',name+'.json')
    pages=json.loads(w.read_text())['strony_wiersze']
    epub=str(d/'wynik.epub')
    b,_=o.epub_blocks(epub)
    metric=o.main(epub,str(w))
    blocks=defaultdict(list)
    p=0
    for t in (d/'wynik.txt').read_text().splitlines():
        m=re.match(r'^=== s\.(\d+)',t)
        if m: p=int(m[1])
        elif t.strip(): blocks[p].append(t)
    ref=[(p,j,l['t']) for p,pg in enumerate(pages,1) for j,l in enumerate(pg,1)
         if l['role']=='lista' and len(key(l['t']))>=4]
    out=[(v['p'],i,v['t']) for i,v in enumerate(b,1) if v['k']=='li']
    rows=[]
    for side,items in [('R',ref),('P',out)]:
        for p,j,t in items:
            k=key(t)
            if side=='R':
                hits=[(i,v['k']) for q in (p-1,p,p+1) for i,v in enumerate(b,1)
                      if v['p']==q and (s:=key(v['t'])) and (s.startswith(k) or k.startswith(s) and len(s)>=8)]
            else:
                hits=[(i,'li') for q,i,u in ref if abs(q-p)<=1 and (k.startswith(key(u)) or key(u).startswith(k) and len(k)>=8)]
            hit,kind=hits[0] if hits else (0,'-')
            path=d/'work/scan'/('p%03d'%p)
            def read(ext):
                f=path.with_suffix(ext)
                return f.read_text().splitlines() if f.exists() else []
            lines=[s.split('\t') for s in read('.lines') if not s.startswith('#') and len(s.split('\t'))>=9]
            line=closest(k,[s[8] for s in lines])
            raw=closest(k,read('.raw'))
            block=closest(k,blocks[p])
            src=pages[p-1] if 1<=p<=len(pages) else []
            pdf=closest(k,[v['t'] for v in src])
            a=lines[line[1]-1] if line[1] else []
            v=src[pdf[1]-1] if pdf[1] else {}
            rows.append(dict(side=side,p=p,j=j,h=digest(o.norm(t)),mark=marker(t),hit=hit,kind=kind,
                             line=line,raw=raw,block=block,pdf=pdf,role=v.get('role','-'),geo=a[:8],
                             li=bool(block[1] and blocks[p][block[1]-1].startswith('- ')),
                             length=len(k),nlines=len(lines),nraw=len(read('.raw'))))
    result=dict(rows=rows,ref=sha256(w.read_bytes()).hexdigest(),pdf=sha256(Path('bn/docs',name,name+'.pdf').read_bytes()).hexdigest(),
                metric={k:v for k,v in metric.items() if k.startswith('listy') or k=='typ6'})
    Path('wynik',name+'.json').write_text(json.dumps(result))
    for r in rows: print('O6ROW',name,json.dumps(r,separators=(',',':')))
    del result['rows']
    print('O6SUM',name,json.dumps(result),flush=True)

if __name__=='__main__': run(sys.argv[1])
