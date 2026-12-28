from work import *
from pypdf import PdfReader
with tempfile.TemporaryDirectory() as folder:
 root=Path(folder)
 src=root/'Çalışma'; src.mkdir()
 Image.new('RGB',(400,600),'blue').save(src/'örnek.png')
 for n in (1,2,3,4):
  c=Canvas(str(src/f'{n}.pdf'),pagesize=A4)
  for i in range(n):
   if n==4:c.rect(0,0,*A4,fill=1)
   elif n!=2:c.drawString(100,300,'Test')
   c.showPage()
  c.save()
 stop=root/'stop'
 for mode in ('PDF','JPEG','Q85','QR'):
  assert run(mode,[src],root/mode,stop)==0
 assert len(list((root/'JPEG').rglob('*.jpg')))==10
 assert (root/'PDF/örnek.pdf').exists()
 for n in (1,2,3,4):
  assert len(PdfReader(root/'Q85'/f'{n}.pdf').pages)==n
  assert len(PdfReader(root/'QR'/f'{n}.pdf').pages)=={1:2,2:2,3:4,4:6}[n]
 assert run('QR',[root/'QR/1.pdf'],root/'again',stop)==1
 print('PASS')
