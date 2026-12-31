# -*- coding: utf-8 -*-
from scan import *
from design import design,address,ROOT
import csv,io,shutil,hashlib,sys,traceback
from pypdf import PdfReader,PdfWriter,Transformation
from pypdf.generic import NameObject,TextStringObject
from PIL import Image,ImageChops
K={'odd':'Arka yüz eklendi','blank':'Boş arka yüz','space':'Boş alana damga','note':'Not yaprağı','scale':'Orantılı küçültme','skip':'Elle kontrol'}
def idof(name):return re.match(r'\d+',name)[0].zfill(3) if re.match(r'\d+',name) else 'ALFA'
def sourcekey(f):return [f.stat().st_size,f.stat().st_mtime_ns]
def overlay(pg,layer,dx,dy):
 pg.merge_transformed_page(layer,Transformation().translate(dx,dy),over=True,expand=False)
def embed(src,dest,r,links,choice,logo=None,sample=False):
 mode=r['kind'] if r['kind']!='full' else choice
 if mode=='skip':return mode
 if not links and not sample:raise ValueError('Adresler eksik')
 if sourcekey(src)!=[r['size'],r['mtime']]:raise ValueError('Kaynak değişti, yeniden tarayın')
 if r['rotation'] and mode not in ('note','odd'):raise ValueError('Döndürülmüş sayfa, kontrol gerekli')
 code=idof(src.name)
 with src.open('rb') as fp:
  reader=PdfReader(fp)
  if reader.is_encrypted or '/ALFASon' in reader.root_object:raise ValueError('Korumalı veya damgalı PDF')
  if sample:
   writer=PdfWriter();writer.add_page(reader.pages[-1])
  else:writer=PdfWriter(reader,incremental=True)
  last=writer.pages[-1];crop=last.cropbox
  l,b=float(crop.left),float(crop.bottom);W,H=float(crop.width),float(crop.height)
  if r['rotation'] in (90,270):W,H=H,W
  w,h=W/MM,H/MM
  if min(w,h)<125 or abs(w-r['w'])>.03 or abs(h-r['h'])>.03:raise ValueError('Boyut kontrolü gerekli')
  total=(1 if sample else r['n'])+{'odd':1,'note':2}.get(mode,0)
  def layout(k,box=None):
   return PdfReader(io.BytesIO(design(w,h,k,code,links,box,logo,total=total))).pages[0]
  if mode in ('odd','note'):
   if mode=='note':writer.add_page(layout('note'))
   writer.add_page(layout('end'))
  else:
   box=r.get('box')
   if mode=='scale':
    if '/Annots' in last:raise ValueError('Açıklamalı sayfa küçültülmedi')
    s=(h-50)/h
    last.add_transformation(Transformation().scale(s).translate((1-s)*(l+W/2),(1-s)*(b+H)))
    box=[(w-98)/2,h-47,98,36]
   overlay(last,layout('space' if box else 'end',box),l,b)
  writer.root_object[NameObject('/ALFASon')]=TextStringObject('ALFA-2')
  with dest.open('wb') as out:writer.write(out)
 return mode
def validate(f,out,r,mode,sample=False):
 d=pdf.PdfDocument(out);a=pdf.PdfDocument(f)
 try:
  total=(1 if sample else r['n'])+{'odd':1,'note':2}.get(mode,0)
  if len(d)!=total or (not sample and total%2):raise ValueError('Sayfa sayısı değişti')
  p=d[total-1];src=a[len(a)-1]
  if max(abs(x-y) for x,y in zip(p.get_size(),src.get_size()))>.04:raise ValueError('Sayfa ölçüsü değişti')
  def pic(pg):
   bm=pg.render(scale=300/72)
   try:return bm.to_pil().convert('RGB')
   finally:bm.close()
  after=pic(p)
  if mode=='space':
   before=pic(src);diff=ImageChops.difference(after,before)
   bounds=rect(diff,r['w'],r['h'],r['box'],1)
   diff.paste((0,0,0),bounds)
   if diff.getbbox():raise ValueError('Damga sınırı dışında fark var')
   area=after.crop(bounds)
  elif mode=='scale':area=after.crop((0,int(after.height*(1-48/r['h'])),after.width,after.height))
  else:area=after
  if not white(area).getbbox():raise ValueError('Damga görünmüyor')
  p.close();src.close()
 finally:d.close();a.close()
