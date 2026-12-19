"""Kwalifikacja na podstawie wejścia, bez konwertera i wyników."""
import hashlib
import json
import os
from pathlib import Path
import re
import time

import requests
from pypdf import PdfReader
from renderuj import renderuj
from wzorzec_epub import epub_blocks

def pobierz(url):
    time.sleep(1)
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.content

def para(k, root):
    name = k['id']
    d = root / name
    d.mkdir(exist_ok=True, parents=True)
    ep, pdf = d / (name+'.epub'), d / (name+'.pdf')
    ep.write_bytes(pobierz(k['epub']))
    b = epub_blocks(str(ep))
    n = sum(len(x['t']) for x in b)
    h = [x['t'] for x in b if x['typ']=='nag']
    if not (8000 <= n <= 280000 and 3 <= len(h) <= 300):
        raise ValueError('rozmiar')
    if k['zrodlo']=='gutenberg':
        renderuj(ep.read_bytes(), str(pdf), int(name[3:]), k['tytul'])
    else:
        pdf.write_bytes(pobierz(k['pdf']))
    p = PdfReader(str(pdf))
    if not 6 <= len(p.pages) <= 200:
        raise ValueError('strony')
    return dict(id=name, t=k['tytul'], pages=len(p.pages), headings=len(h),
                epub=hashlib.sha256(ep.read_bytes()).hexdigest(),
                questions=sum('?' in x['t'] for x in b), sample=h[:3])

if __name__ == '__main__':
    data = list(map(json.loads, open('kandydaci.jsonl')))
    train = {k[f] for k in data if k['rola']=='trening' for f in ('id','epub','tytul')}
    sh = int(os.environ['SH'])
    src = 'gutenberg' if sh < 8 else 'pressbooks' if sh < 10 else 'wl'
    pool = [k for k in data if k['rola']=='ocena' and k['zrodlo']==src
            and (k['rodzaj']=='dramat' if src=='wl' else k['jezyk']=='en')
            and all(k[f] not in train for f in ('id','epub','tytul'))]
    pool.sort(key=lambda k:hashlib.sha256(k['id'].encode()).digest())
    if sh<8: pool=pool[sh::8]
    elif sh<10: pool=pool[sh-8::2]
    count=0
    with open('lista.jsonl','w') as f:
        for k in pool[:60]:
            try:
                meta=para(k,Path('pary'))
                print(json.dumps(meta,ensure_ascii=False),file=f,flush=True)
                count+=1
                print(k['id'],count,flush=True)
                if count==6: break
            except Exception as e:
                print(k['id'],type(e).__name__,str(e)[:70],flush=True)
