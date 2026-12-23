"""Strony z publicznych PDF (wydanie pary-probki): czysta i pogorszona wersja + tekst wzorcowy. probki.py <pdf> <wyj>"""
import subprocess, sys, os
from PIL import Image, ImageFilter
import numpy as np
P, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True); rng = np.random.default_rng(7)
J = [('WL-mniszkowna-tredowata-tom-i', range(12, 180, 14), 'pol'), ('WL-zapolska-korale-maciejowej', range(3, 9), 'pol'), ('WL-foks-wiersze-o-fryzjerach', (6, 8, 12), 'pol'),
     ('LOC-2020394805', range(10, 98, 11), 'eng'), ('LOC-2020405289', range(12, 140, 16), 'eng')]
for f, ps, l in J:
    for p in ps:
        b = f'{O}/{l}_{f}_{p}'; q = f'{P}/{f}.pdf'
        subprocess.run(['pdftoppm', '-r', '300', '-gray', '-f', str(p), '-l', str(p), '-singlefile', '-png', q, b], check=True)
        t = subprocess.run(['pdftotext', '-f', str(p), '-l', str(p), q, '-'], capture_output=True, text=True).stdout
        a = np.asarray(Image.open(b + '.png').convert('L').rotate(rng.uniform(-.6, .6), fillcolor=255, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.3)), float)
        Image.fromarray((60 + a * (170 / 255) + rng.normal(0, 14, a.shape)).clip(0, 255).astype('uint8')).save(b + '_skan.png')
        for s in ('', '_skan'): open(b + s + '.gt', 'w').write(t)
