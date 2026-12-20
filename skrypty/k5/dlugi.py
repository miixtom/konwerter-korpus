from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
import os,subprocess,img2pdf
scan=os.environ['SH']=='9'
name='stress-'+('scan' if scan else 'text')
d=Path('bn/docs')/name
d.mkdir(parents=True)
pdf=d/(name+'.pdf')
c=Canvas(str(pdf),pagesize=(320,440))
for i in range(int(os.getenv('STRONY', '301'))):
    c.setFont('Helvetica-Bold',14)
    c.drawString(20,405,'Chapter %d'%(i+1))
    c.setFont('Helvetica',10)
    for j in range(20):
        c.drawString(20,380-17*j,'Sample %d. The river does not rise by 45 cm in June.'%(20*i+j))
    c.showPage()
c.save()
if scan:
    subprocess.run(['pdftoppm','-gray','-jpeg','-r','180',str(pdf),'pg'],check=True)
    pdf.write_bytes(img2pdf.convert(*map(str,sorted(Path().glob('pg*.jpg')))))
Path('ids').write_text(name+'\n')
