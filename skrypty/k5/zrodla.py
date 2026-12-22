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
if sh<2:
    ids=[k['id'] for k in rows if int(k['id'][1])==sh and
         (k['id'] in d3 if mode=='d3' else k['split']==mode)]
    if ids:
        subprocess.run(['python3','skrypty/ocena_ksiazek/ksiazki_bn.py'],check=True,
                       env=dict(os.environ,OUT='bn',SHARD=str(sh),NSHARD='8',N='10',MAXSTR='200',CZAS='60'))
        for name in ids:
            oai=json.loads((root/name/'meta.json').read_text())['oai']
            assert oai==next(x['oai'] for x in rows if x['id']==name)
if sh<2:
    import pdfplumber,cv2
    name=ids[0]
    src=root/name/(name+'.pdf')
    result={}
    with pdfplumber.open(src) as doc:
        for p in ([14,15,16,19,23,27,29,32,33,66,84] if sh else [95,96]):
            page=doc.pages[p-1]
            subprocess.run(['pdftoppm','-gray','-jpeg','-r','180','-f',str(p),'-l',str(p),'-singlefile',str(src),'test'],check=True)
            img=cv2.imread('test.jpg',0)
            h,w=img.shape
            sc=w/page.width
            rows=[]
            for c in page.chars:
                if c['x0']<.24*page.width and (c['text']=='•' or not sh and c['text'].isdigit()):
                    l,y=int(c['x0']*sc),int(c['top']*sc)
                    m=img[max(0,y-6):y+32,max(0,l-8):l+26]
                    if m.size:
                        st=cv2.connectedComponentsWithStats((m<155).astype('uint8'))[2]
                        rows.append([l,y,int(m.min()),st[1:4].tolist()])
            st=cv2.connectedComponentsWithStats((img[:,:int(w*.24)]<155).astype('uint8'))[2]
            result[p]=[w,h,rows,[[int(x),int(y),int(a),int(b),int(s)] for x,y,a,b,s in st[1:] if s>10 and x<w*.17][:90]]
    row=json.dumps(result,separators=(',',':'))
    for i in range(0,len(row),3000):print('MET94',name,i,row[i:i+3000])
