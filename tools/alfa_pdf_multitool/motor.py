# -*- coding: utf-8 -*-
from pathlib import Path
import sys, os, json, re, time, shutil, tempfile, hashlib, io, zlib, math, traceback, msvcrt, datetime
from concurrent.futures import ProcessPoolExecutor
import pypdfium2 as pdf
from PIL import Image
ROOT=Path(__file__).resolve().parent
STOP=ROOT/"DUR.txt"
def sign(p):
 st=p.stat();return [st.st_size,st.st_mtime_ns]
def docinfo(f):
 d=pdf.PdfDocument(f)
 try:
  n=len(d)
  if not n:raise ValueError('Boş PDF')
  if d.get_formtype():raise ValueError('Etkileşimli form içeriyor, elle kontrol edin')
  simple=True
  for i in range(n):
   p=d[i]
   try:
    if pdf.raw.FPDFPage_CountObjects(p)!=1: simple=False;break
    x=next(p.get_objects(max_depth=1),None)
    if not isinstance(x,pdf.PdfImage) or 'DCTDecode' not in x.get_filters():simple=False;break
   finally:p.close()
  return n,simple
 finally:d.close()
def render(task):
 f,start,end,cache=task
 d=pdf.PdfDocument(f)
 try:
  for i in range(start,end):
   if STOP.exists():return
   path=cache/('%05d.bin'%i)
   if path.exists():continue
   p=d[i]
   try:
    w,h=p.get_size()
    if min(w,h)<=0 or w*h*(300/72)**2>52000000: raise ValueError('Sayfa ölçüsü desteklenmiyor '+str(i+1))
    b=p.render(scale=300/72)
    try:
     im=b.to_pil().convert('RGB');buf=io.BytesIO()
     im.save(buf,'JPEG',quality=85,subsampling=0,optimize=True)
     data=zlib.compress(buf.getvalue(),5)
     meta=[w,h,im.width,im.height,len(data),zlib.crc32(data)]
     tmp=path.with_suffix('.tmp')
     with tmp.open('wb') as t:t.write(json.dumps(meta).encode()+b'\n');t.write(data)
     os.replace(tmp,path)
    finally:b.close()
   finally:p.close()
 finally:d.close()
def assemble(cache,n,part):
 with part.open('wb') as f:
  offsets=[]
  def put(s):f.write(s.encode('ascii'))
  def obj(s):
   offsets.append(f.tell());put(f'{len(offsets)} 0 obj\n'+s+'\nendobj\n')
  f.write(b'%PDF-1.7\n%\xe2\xe3\xcf\xd3\n')
  obj('<< /Type /Catalog /Pages 2 0 R >>')
  obj('<< /Type /Pages /Count %d /Kids ['%n+' '.join('%d 0 R'%(3+3*i) for i in range(n))+'] >>')
  for i in range(n):
   path=cache/('%05d.bin'%i)
   try:
    with path.open('rb') as t:
     w,h,x,y,size,crc=json.loads(t.readline());data=t.read()
    if len(data)!=size or zlib.crc32(data)!=crc:raise ValueError('Geçici sayfa bozuk')
   except Exception:
    path.unlink(missing_ok=True);raise
   w,h='%.6f'%w,'%.6f'%h
   obj(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] /Resources << /XObject << /Im {5+3*i} 0 R >> >> /Contents {4+3*i} 0 R >>')
   stream=f'q {w} 0 0 {h} 0 0 cm /Im Do Q\n'
   obj(f'<< /Length {len(stream)} >>\nstream\n'+stream+'endstream')
   offsets.append(f.tell())
   put(f'{len(offsets)} 0 obj\n<< /Type /XObject /Subtype /Image /Width {x} /Height {y} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter [/FlateDecode /DCTDecode] /Length {size} >>\nstream\n')
   f.write(data);put('\nendstream\nendobj\n')
  addr=f.tell();put('xref\n0 %d\n0000000000 65535 f \n'%(len(offsets)+1))
  for pos in offsets:put('%010d 00000 n \n'%pos)
  put('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%(len(offsets)+1,addr))
def verify(f,part,n):
 a=pdf.PdfDocument(f);b=pdf.PdfDocument(part)
 try:
  if len(a)!=len(b) or len(b)!=n:raise ValueError('Sayfa sayısı')
  for i in range(n):
   p=a[i];q=b[i]
   try:
    if max(abs(u-v) for u,v in zip(p.get_size(),q.get_size()))>.01:raise ValueError('Ölçü '+str(i+1))
    if i in (0,n//2,n-1):
     bmp=q.render(scale=.5);bmp.close()
   finally:p.close();q.close()
 finally:a.close();b.close()
