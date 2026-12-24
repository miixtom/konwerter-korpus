"""Sztuczny skan z ukrytą warstwą tekstu: probka.py <plik> <stron> <KB obrazu na stronę> <font: osadzony|systemowy>. Bez cudzych treści."""
import os, random, sys, zlib
wyj, stron, kb, font = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
random.seed(5); f = open(wyj, 'wb'); poz = {}
def ob(n, b): poz[n] = f.tell(); f.write(b'%d 0 obj\n' % n + b + b'\nendobj\n')
f.write(b'%PDF-1.5\n%\xe2\xe3\xcf\xd3\n')
slowa = [''.join(random.choice('aeiouybcdklmnprstwz') for _ in range(random.randint(2, 11))) for _ in range(4000)]
kids = []
FONT = b'<</Type/Font/Subtype/%s/BaseFont/%s/Encoding/WinAnsiEncoding>>'
for p in range(stron):
    b = 10 + p * 5; kids.append(b'%d 0 R' % b)
    ob(b, b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents %d 0 R/Resources<</Font<</F1 %d 0 R>>/XObject<</I %d 0 R>>>>>>' % (b + 1, b + 3 if font == 'systemowy' else 3, b + 2))
    t = ['q 595 0 0 842 0 0 cm /I Do Q BT 3 Tr']
    for w in range(48):
        x = 50
        for _ in range(9):
            s = random.choice(slowa); t.append(f'/F1 {random.randint(95, 110) / 10} Tf 1 0 0 1 {x} {800 - w * 15} Tm ({s}) Tj'); x += 6 * len(s) + 5
    c = zlib.compress(('\n'.join(t) + '\nET').encode()); ob(b + 1, b'<</Length %d/Filter/FlateDecode>>stream\n' % len(c) + c + b'\nendstream')
    im = os.urandom(kb * 1024); ob(b + 2, b'<</Type/XObject/Subtype/Image/Width 2480/Height 3508/ColorSpace/DeviceGray/BitsPerComponent 8/Filter/DCTDecode/Length %d>>stream\n' % len(im) + im + b'\nendstream')
    if font == 'systemowy': ob(b + 3, FONT % (b'TrueType', random.choice([b'Arial', b'TimesNewRoman', b'Verdana', b'Georgia'])))
ob(1, b'<</Type/Catalog/Pages 2 0 R>>'); ob(2, b'<</Type/Pages/Count %d/Kids[%s]>>' % (stron, b' '.join(kids))); ob(3, FONT % (b'Type1', b'Helvetica'))
x = f.tell(); m = max(poz) + 1; f.write(b'xref\n0 %d\n0000000000 65535 f \n' % m)
for n in range(1, m): f.write(b'%010d 00000 n \n' % poz[n] if n in poz else b'0000000000 00000 f \n')
f.write(b'trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n' % (m, x)); f.close(); print(wyj, os.path.getsize(wyj) >> 20, 'MB')
