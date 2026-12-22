import sys,json,re,hashlib,zipfile
from pathlib import Path
from collections import Counter
from lxml import etree
import ocena_struktury as o
name,v=sys.argv[1:]
w=Path('wz',name+'.json')
ref=json.loads(w.read_text())
d=Path('run',v,name)
ep=d/'wynik.epub'
a=o.main(str(ep),str(w))
x={k:a.get(k) for k in 'nag_F1 poziom paginy2 listy_F1 listy_F1_v3 listy2 listy_wzorzec listy_wyj bow_F1'.split()}
b,_=o.epub_blocks(str(ep))
doc=etree.fromstring(zipfile.ZipFile(d/'wynik.docx').read('word/document.xml'))
texts=[''.join(t.itertext()) for t in doc.iter('{*}p')]
def sig(s):return hashlib.sha256(s.encode()).hexdigest()[:16]
for key,seq in [('e',[i['t'] for i in b]),('d',texts)]:
    x[key]=sig(' '.join(re.findall(r'\w+', ' '.join(seq))))
if name.startswith('scan-') or name.startswith('B504'):
    x['brackets']=dict(Counter(i['k'] for i in b if re.match(r'^\[\d+\]',i['t'])))
    x['li']=[[i['p'],sig(i['t']),len(i['t']),ord(i['t'][0]) if i['t'] else 0] for i in b if i['k']=='li']
    x['typ']=dict(Counter(i['k'] for i in b))
    x['hit']=[]
    for p,pg in enumerate(ref['strony_wiersze'],1):
        for l in pg:
            if l['role']!='lista':continue
            t=' '.join(o.norm(o.LEAD.sub('',l['t'])).split()[:5])
            if len(t)<4:continue
            for i in sorted((i for i in b if abs(p-i['p'])<=1),key=lambda i:i['p']):
                s=' '.join(o.norm(o.LEAD.sub('',i['t'])).split()[:5])
                if s and (s.startswith(t) or t.startswith(s) and len(s)>=8):
                    x['hit'].append([p,sig(o.norm(l['t'])),i['k'],ord(l['t'][0]),len(i['t'])]);break
if name.startswith('B210'):
    def arts(items):
        return [re.sub(r'\D','',t) for t in items if re.fullmatch(r'\s*(?:article|art\.?)\s*\d+[.]?\s*',t,re.I)]
    x['art']=[arts([l['t'] for pg in ref['strony_wiersze'] for l in pg]),arts([i['t'] for i in b]),arts(texts)]
    x['inline']=[re.findall(r'\b(?:article|art\.?)\s*(\d+)\b',' '.join(q),re.I) for q in [[i['t'] for i in b],texts]]
if name in ('scan-B104_pl','scan-B004_pl'):
    import cv2
    x['ink']=[]
    for p in ([14,15,16,17,18,22,23,24,25,26,27,28,29,30,75,76,77] if '104' in name else [96]):
        f=d/'work'/'scan'/('p%03d.lines'%p)
        im=cv2.imread(str(d/'work'/'scan_png'/('p%03d.png'%p)),0)
        if not f.exists() or im is None:continue
        for line in f.read_text().splitlines()[1:]:
            a=line.split('\t')
            l,t,r,bm=map(int,a[4:8])
            h=bm-t
            if l<240 or l>470 or h<19 or t<10:continue
            m=max(0,l-5*h)
            _,_,st,_=cv2.connectedComponentsWithStats((im[t-5:bm+5,m:l-3]<152).astype('uint8'))
            parts=[[int(l-m-x0),int(y-5),int(wi),int(he),int(sz)] for x0,y,wi,he,sz in st[1:] if sz>=14]
            if parts:x['ink'].append([p,l,t,h,parts[:6]])
row=json.dumps(x,separators=(',',':'))
Path('wynik',v+'-'+name+'.json').write_text(row)
for i in range(0,len(row),3000):print('MET94',v+'-'+name,i,row[i:i+3000],flush=True)
