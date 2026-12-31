# -*- coding: utf-8 -*-
import io,re,os
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.barcode.qrencoder import QRCode,QRErrorCorrectLevel
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from PIL import Image
from scan import MM
ROOT=Path(__file__).resolve().parent
for face,name in [('S','segoeui'),('B','segoeuib'),('H','seguisb')]:
 path=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/(name+'.ttf')
 if not path.is_file():
  path=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans.ttf' if face=='S' else 'DejaVuSans-Bold.ttf')
 pdfmetrics.registerFont(TTFont(face,str(path)))
INK='#122F4B';BLUE='#106887';GRAY='#4A6576';HAIR='#B5C7CF'
def address(wa,tg):
 wa=wa.strip();tg=tg.strip()
 if re.fullmatch(r'(?:https://)?wa\.me/message/[a-zA-Z0-9]+',wa):
  a='https://'+wa.removeprefix('https://')
 else:
  s=re.sub(r'[\s()+-]','',wa.removeprefix('https://').removeprefix('wa.me/'))
  if s.startswith('00'):s=s[2:]
  if re.fullmatch(r'0?5\d{9}',s):s='90'+s[-10:]
  if not re.fullmatch(r'[1-9]\d{8,14}',s):raise ValueError('WhatsApp numarasını ülke koduyla girin.')
  a='https://wa.me/'+s
 t=tg.removeprefix('https://').removeprefix('t.me/').removeprefix('@').rstrip('/')
 if not re.fullmatch(r'(?:[A-Za-z][A-Za-z0-9_]{3,31}|\+[A-Za-z0-9_-]{8,60}|joinchat/[a-zA-Z0-9_-]{8,60})',t):raise ValueError('Telegram kullanıcı adını veya t.me bağlantısını kontrol edin.')
 return a,'https://t.me/'+t
def design(w,h,kind,code,links=None,box=None,logo=None,total=None):
 buf=io.BytesIO();c=canvas.Canvas(buf,pagesize=(w*MM,h*MM),pageCompression=1)
 c.scale(MM,MM);c.setTitle('ALFA Copy Center')
 def text(x,y,t,sz=9,font='S',color=INK,limit=140,align='center'):
  k=min(sz/MM,limit/max(.1,pdfmetrics.stringWidth(t,font,1)))
  c.setFillColor(HexColor(color));c.setFont(font,k)
  (c.drawCentredString if align=='center' else c.drawString)(x,y,t)
 def line(x,y,X,Y,col=HAIR,th=.2):
  c.setLineWidth(th);c.setStrokeColor(HexColor(col));c.line(x,y,X,Y)
 def book(x,y,s):
  if logo:
   with Image.open(logo) as im:
    a,b=im.size;r=min(2.3*s/a,s/b);c.drawImage(ImageReader(im),x-a*r/2,y-b*r/2,a*r,b*r,mask='auto')
   return
  c.saveState();c.translate(x,y);c.scale(s/28,s/28)
  for side in (-1,1):
   c.saveState();c.scale(side,1);c.setFillColor(HexColor(BLUE if side>0 else INK))
   p=c.beginPath();p.moveTo(.55,-8);p.lineTo(.55,6);p.curveTo(4,9,8,10,12,10);p.lineTo(12,-4);p.curveTo(7,-4,4,-5,.55,-8);p.close();c.drawPath(p,fill=1,stroke=0)
   c.setLineWidth(1);c.setStrokeColor(HexColor(INK));p=c.beginPath();p.moveTo(14,6);p.lineTo(14,-6);p.curveTo(9,-6,5,-7,0,-10);c.drawPath(p);c.restoreState()
  c.restoreState()
 def qr(x,y,s,url):
  if not url:
   c.setStrokeColor(HexColor(GRAY));c.setLineWidth(.32)
   for i in (-1,1):
    for j in (-1,1):
     u=x+i*s*.37;v=y+j*s*.37
     c.line(u,v,u-i*3,v);c.line(u,v,u,v-j*3)
   text(x,y-.9,'QR',9,'H',GRAY);return
  q=QRCode(None,QRErrorCorrectLevel.M);q.addData(url);q.make();n=q.getModuleCount();step=s/(n+8)
  if step<.42:raise ValueError('Bağlantı QR alanı için uzun.')
  c.setFillColorRGB(1,1,1);c.rect(x-s/2,y-s/2,s,s,fill=1,stroke=0)
  c.setFillColorRGB(0,0,0);path=c.beginPath()
  for j in range(n):
   i=0
   while i<n:
    if not q.isDark(j,i):i+=1;continue
    k=i
    while i<n and q.isDark(j,i):i+=1
    path.rect(x+(k-n/2)*step,y+(n/2-j-1)*step,(i-k)*step+.008,step+.008)
  c.drawPath(path,fill=1,stroke=0)
 def pair(x,y,gap,size,full):
  for j,label in enumerate(['WhatsApp','Telegram']):
   xx=x+(-gap/2 if not j else gap/2)
   url=links[j] if links else None;qr(xx,y,size,url)
   text(xx,y-size/2-2.5,label,10 if full else 7.4,'H',INK,gap-2)
   if full and url:
    c.linkURL(url,(xx-size/2,y-size/2-9,xx+size/2,y+size/2),relative=1,thickness=0)
   if full:
    name=(url.replace('https://wa.me/','+').replace('https://t.me/','@') if url else 'Adres bekleniyor')
    if url and '/message/' in url or name.startswith('@+') or 'joinchat' in name:name=url.removeprefix('https://')
    text(xx,y-size/2-7.6,name,8.8,'S',GRAY,gap-3)
 def done(x,y,maxw):
  text(x,y,'BASKI SONU    /    '+code,8.5,'B',BLUE,maxw)
 x=w/2
 if kind=='note':
  text(19,h-23,'Notlar',15,'H',INK,100,'left')
  for i in range(33,int(h-15),8):line(19,h-i,w-19,h-i,'#C6D0D7',.14)
 elif kind=='space':
  a,b,W,H=box;c.translate(a,h-b-H)
  if W>80:
   if total is None:
    book(20,24,12);text(20,14,'ALFA Copy Center',10.3,'B',INK,37);done(20,7.5,36)
    line(41,6,41,30);pair(70,20,26,23,False)
   else:
    book(20,27,10);text(20,20,'ALFA Copy Center',9.5,'B',INK,37);done(20,13,36)
    text(20,4.4,str(total),15,'B',INK,36)
    line(41,4,41,32);pair(70,23,26,23,False)
  else:
   text(34,35,'ALFA Copy Center',9,'B',INK,54)
   pair(34,22.3,29,23,False)
   if total is None:done(34,2.6,60)
   else:done(16,2.6,32);text(51,2.2,str(total),13,'B',INK,30)
 else:
  y=h*.54
  book(x,y+38,23)
  text(x,y+19,'ALFA',24,'B',INK)
  text(x,y+12,'C O P Y   C E N T E R',9,'H',BLUE)
  line(x-9,y+5,x+9,y+5,BLUE,.4)
  pair(x,y-20,48,32,True)
  line(x-37,23,x-21,23);line(x+21,23,x+37,23)
  if total is not None:text(x,35,str(total),22,'B',INK,75)
  done(x,22,38)
  if not links:text(x,12,'ÖN İZLEME   /   QR KODLARI EKLENMEDİ',8,'H',GRAY)
 c.showPage();c.save();return buf.getvalue()
if __name__=='__main__':
 Path('ornek.pdf').write_bytes(design(210,297,'odd','059'))
