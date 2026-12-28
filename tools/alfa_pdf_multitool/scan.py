from pathlib import Path
import pypdfium2 as pdf
from PIL import Image, ImageChops
import json, os, time, re
MM=72/25.4
SOURCE=Path.home()/'Desktop'/'ALFA_Print'/'Baski'
def files(src):
 def key(p):
  m=re.match(r'\d+',p.name);return (int(m[0]) if m else 99999,p.name)
 return sorted(src.rglob('*.pdf'),key=key)
def white(im):
 r,g,b=im.convert('RGB').split()
 return ImageChops.darker(r,ImageChops.darker(g,b)).point([255]*246+[0]*10)
def rect(im,w,h,box,margin=0):
 x,y,a,b=box
 return (max(0,int((x-margin)*im.width/w)),max(0,int((y-margin)*im.height/h)),min(im.width,int((x+a+margin)*im.width/w)+1),min(im.height,int((y+b+margin)*im.height/h)+1))
def candidates(w,h):
 for a,b in [(98,36),(68,39)]:
  for y in [h-b-12,h-b-20,12,20]+list(range(int(h-b-12),11,-6)):
   for x in [(w-a)/2,12,w-16-a]+list(range(12,int(w-a-15),8)):
    if 11<x and x+a<=w-11 and 11<y and y+b<h-11:yield x,y,a,b
def check(f):
 d=pdf.PdfDocument(f)
 try:
  n=len(d);p=d[n-1];w,h=[v/MM for v in p.get_size()]
  out=dict(name=f.name,n=n,w=round(w,2),h=round(h,2),rotation=p.get_rotation(),size=f.stat().st_size,mtime=f.stat().st_mtime_ns)
  if n%2:return dict(out,kind='odd')
  if p.get_rotation()!=0:return dict(out,kind='full')
  def mask(scale):
   b=p.render(scale=scale/72,draw_annots=True)
   try:return white(b.to_pil())
   finally:b.close()
  m=mask(144);m2=None
  if not m.getbbox():
   m2=mask(300)
   if not m2.getbbox():return dict(out,kind='blank')
  for box in candidates(w,h):
   if m.crop(rect(m,w,h,box,3)).getbbox():continue
   if m2 is None:m2=mask(300)
   if not m2.crop(rect(m2,w,h,box,3)).getbbox():return dict(out,kind='space',box=box)
  return dict(out,kind='full')
 finally:d.close()
