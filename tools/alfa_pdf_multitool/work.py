from pathlib import Path
import sys, os, json, tempfile, re, time, traceback
import motor, stamp
from PIL import Image, ImageOps
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
import pypdfium2 as pdf
from pypdf import PdfReader, PdfWriter
ROOT=Path(__file__).resolve().parent
IMAGE={'.png','.webp','.jpg','.jpeg','.bmp','.tif','.tiff'}
def tell(msg):
 print(msg,flush=True)
def guard():
 if motor.STOP.exists(): raise InterruptedError()
def convert(src,tmp,mode):
 if mode=='PDF':
  with Image.open(src) as im:
   img=ImageOps.exif_transpose(im).convert('RGBA')
   bg=Image.new('RGB',img.size,'white')
   bg.paste(img,mask=img.getchannel('A'))
   w,h=A4
   s=min(w/img.width,h/img.height)
   x,y=img.width*s,img.height*s
   c=Canvas(str(tmp),pagesize=A4)
   c.drawImage(ImageReader(bg),(w-x)/2,(h-y)/2,x,y)
   c.showPage();c.save()
  return 'A4'
 if mode=='QR':
  settings=json.loads((ROOT/'ayarlar.json').read_text(encoding='utf-8-sig'))
  links=stamp.address(**settings)
  r=stamp.check(src)
  logo=ROOT/'logo.png'
  kind=stamp.embed(src,tmp,r,links,'note',logo if logo.exists() else None)
  stamp.validate(src,tmp,r,kind)
  return stamp.K[kind]
 if mode=='JPEG':
  tmp.mkdir()
  with pdf.PdfDocument(src) as doc:
   if not len(doc):raise ValueError('Boş PDF')
   for i in range(len(doc)):
    guard()
    page=doc[i]
    try:
     w,h=page.get_size()
     if w*h*(300/72)**2>52000000:raise ValueError('Çok büyük sayfa')
     bm=page.render(scale=300/72,draw_annots=True)
     try:bm.to_pil().convert('RGB').save(tmp/f'{i+1:04}.jpg',quality=95,subsampling=0,dpi=(300,300))
     finally:bm.close()
    finally:page.close()
    tell(f'@{i+1}/{len(doc)}')
  return '300 ppi'
 if mode!='Q85':raise ValueError(mode)
 n,_=motor.docinfo(src)
 cache=tmp.parent
 for i in range(0,n,3):
  guard()
  motor.render((src,i,min(i+3,n),cache))
  tell(f'@{min(i+3,n)}/{n}')
 guard()
 motor.assemble(cache,n,tmp)
 if '/ALFASon' in PdfReader(src).root_object:
  from pypdf.generic import NameObject,TextStringObject
  with tmp.open('rb') as f:
   writer=PdfWriter(PdfReader(f),incremental=True)
   writer.root_object[NameObject('/ALFASon')]=TextStringObject('ALFA-1')
   with (cache/'marked').open('wb') as fp:writer.write(fp)
  os.replace(cache/'marked',tmp)
 motor.verify(src,tmp,n)
 return '300 ppi · Q85'
def run(mode,items,output,stop):
 motor.STOP=stop
 if mode in ("READY","SPLIT") or mode.startswith("COVER"):
  import course_tools
  return course_tools.run(mode,items,output,stop,tell)
 files=[]
 for p in items:
  if p.is_dir():
   files.extend((f,f.relative_to(p)) for f in p.rglob('*') if f.is_file() and not any(x.casefold().startswith(('alfa_cikti','alfa_yedek')) for x in f.relative_to(p).parts))
  else:files.append((p,Path(p.name)))
 files=[(f,r) for f,r in files if f.suffix.lower() in (IMAGE if mode=='PDF' else {'.pdf'})]
 files.sort(key=lambda v:re.sub(r'\d+',lambda m:m[0].zfill(12),str(v[1])))
 output.mkdir(parents=True,exist_ok=True)
 ok=bad=skip=0
 if not files:tell('Uygun dosya bulunamadı.');return 1
 with (output/'islem.log').open('a',encoding='utf8') as log:
  def report(msg):
   print(time.strftime('%Y-%m-%d %H:%M:%S'),msg,file=log,flush=True)
   tell(msg)
  for k,(src,r) in enumerate(files,1):
   if stop.exists():break
   dest=output/(r.with_suffix('') if mode=='JPEG' else r.with_suffix('.pdf'))
   try:
    tell(f'#{k-1}/{len(files)}  {r}')
    if dest.exists():
     skip+=1;report('Atlandı • Hedef mevcut • '+str(r));continue
    dest.parent.mkdir(parents=True,exist_ok=True)
    sig=motor.sign(src)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
     tmp=Path(td)/('pages' if mode=='JPEG' else 'out.pdf')
     info=convert(src,tmp,mode)
     guard()
     if sig!=motor.sign(src):raise ValueError('Kaynak değişti')
     tmp.rename(dest)
    ok+=1;report(f'Tamam • {r} • {info}')
   except InterruptedError:break
   except Exception as e:
    bad+=1;report(f'Hata • {r} • {e}');traceback.print_exc(file=log)
  report(('Durduruldu' if stop.exists() else 'Bitti')+f'   |   {ok} başarılı   {skip} atlandı   {bad} hata')
 return 1 if bad else 0
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8')
 sys.stderr.reconfigure(encoding='utf8')
 mode,out,stop,*items=Path(sys.argv[1]).read_text(encoding='utf-8-sig').splitlines()
 sys.exit(run(mode,list(map(Path,items)),Path(out),Path(stop)))
