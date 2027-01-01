"""Local scan optimization, preview, crop and catalogue-based print workflow."""
from pathlib import Path
import csv, io, json, math, os, re, sys, tempfile, zipfile
from xml.etree import ElementTree as ET
from contextlib import closing
from PIL import Image, ImageOps, ImageFilter, ImageChops
import pypdfium2 as pdf
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
import scan_enhance as enhance
import ocr_engine as ocr

def notify(msg):
    print(msg, flush=True)

def guard(stop=None):
    if stop and Path(stop).exists():
        raise InterruptedError("İptal edildi")

def chunks(n):
    return [(i, min(i+84, n)) for i in range(0,n,84)]

def render(doc,i,dpi=300):
    with closing(doc[i]) as p:
        w,h=p.get_size()
        if w*h*(dpi/72)**2 > 60_000_000:
            raise ValueError(f"Sayfa {i+1}: çözünürlük çok yüksek")
        b=p.render(scale=dpi/72,draw_annots=True)
        try: return b.to_pil().convert("RGB"), (w,h)
        finally: b.close()

def correction(im):
    return enhance.deskew(im)

def neutral_mask(im, threshold, dark=True):
    r,g,b=im.split()
    lo=ImageChops.darker(r,ImageChops.darker(g,b))
    hi=ImageChops.lighter(r,ImageChops.lighter(g,b))
    saturation=ImageChops.subtract(hi,lo).point(lambda x:255 if x<35 else 0)
    level=(hi if dark else lo).point(lambda x:255 if (x<=threshold if dark else x>=threshold) else 0)
    return ImageChops.multiply(level,saturation)

def optimize(im,o):
    if o.get("invert"): im=ImageOps.invert(im)
    if o.get("deskew"): im=correction(im)
    if o.get("scan_clean"): im=enhance.clean_scan(im,int(o.get("clean_strength",1)))
    if o.get("smart"): im=enhance.smart_text(im,int(o.get("smart_strength",1)))
    bg=int(o.get("background",0)); fg=int(o.get("text",0)); weight=int(o.get("weight",0))
    if bg:
        im=Image.composite(Image.new("RGB",im.size,"white"),im,neutral_mask(im,[0,244,233,222,210,195,180][bg],False))
    if fg and not o.get("smart"):
        im=Image.composite(Image.new("RGB",im.size,"black"),im,neutral_mask(im,[0,70,95,120,145,170,195][fg]))
    if weight and not o.get("smart"):
        m=neutral_mask(im,135).filter(ImageFilter.MaxFilter(3 if weight==1 else 5))
        im=Image.composite(Image.new("RGB",im.size,"black"),im,m)
    if o.get("sharp"):
        im=im.filter(ImageFilter.UnsharpMask(radius=1.5,percent=115,threshold=3))
    return im

def jpeg(im,q=95):
    f=io.BytesIO(); im.save(f,"JPEG",quality=q,subsampling=0,optimize=True); f.seek(0)
    return ImageReader(f)

def draw_image(c,im,w,h,q=95):
    c.drawImage(jpeg(im,q),0,0,w,h)

def subtract_runs(a,b):
    j=0
    for l,r in a:
        while j<len(b) and b[j][1]<=l:j+=1
        x=l;k=j
        while k<len(b) and b[k][0]<r:
            if b[k][0]>x:yield x,min(r,b[k][0])
            x=max(x,b[k][1])
            if x>=r:break
            k+=1
        if x<r:yield x,r

def contours(mask,limit=300000):
    """Trace pixel-run boundaries as closed vector outlines, preserving glyph holes."""
    w,h=mask.size;data=mask.tobytes();pat=re.compile(b"\\xff+")
    edges={};count=0
    def edge(a,b):
        nonlocal count
        if a!=b:edges.setdefault(a,[]).append(b);count+=1
    prev=[]
    for y in range(h+1):
        cur=[(m.start(),m.end()) for m in pat.finditer(data[y*w:(y+1)*w])] if y<h else []
        for l,r in cur:edge((l,y+1),(l,y));edge((r,y),(r,y+1))
        for l,r in subtract_runs(cur,prev):edge((l,y),(r,y))
        for l,r in subtract_runs(prev,cur):edge((r,y),(l,y))
        if count>limit:return None
        prev=cur
    result=[]
    while edges:
        start=next(iter(edges));points=[start];current=start;previous=None
        while True:
            opts=edges.get(current)
            if not opts:return None
            if previous is None or len(opts)==1:nxt=opts.pop()
            else:
                dx,dy=current[0]-previous[0],current[1]-previous[1]
                def turn(n):
                    ex,ey=n[0]-current[0],n[1]-current[1]
                    cross=dx*ey-dy*ex;dot=dx*ex+dy*ey
                    return 3 if cross>0 else 2 if dot>0 else 1 if cross<0 else 0
                nxt=max(opts,key=turn);opts.remove(nxt)
            if not opts:del edges[current]
            if nxt==start:break
            if len(points)>limit:return None
            if len(points)>=2:
                a,b=points[-2],points[-1]
                if (b[0]-a[0])*(nxt[1]-b[1])==(b[1]-a[1])*(nxt[0]-b[0]):
                    points[-1]=nxt
                else:points.append(nxt)
            else:points.append(nxt)
            previous,current=current,nxt
        if len(points)>=3:result.append(points)
    return result

def vector_page(c,im,w,h,words=None):
    """Trace dark glyph contours, guided by OCR boxes when supplied; never rewrite text."""
    mask=neutral_mask(im,115)
    if words is not None:mask=ImageChops.multiply(mask,ocr.word_mask(im.size,words))
    mw,mh=mask.size;black=mask.histogram()[255]
    if black>mw*mh*.38 or black==0:
        draw_image(c,im,w,h);return False
    shapes=contours(mask)
    if not shapes:
        draw_image(c,im,w,h);return False
    # Retain the raster background with color illustrations; only mask traced pixels.
    base=Image.composite(Image.new("RGB",im.size,"white"),im,mask)
    draw_image(c,base,w,h)
    c.setFillColorRGB(0,0,0);path=c.beginPath();sx,sy=w/mw,h/mh
    for shape in shapes:
        x,y=shape[0];path.moveTo(x*sx,h-y*sy)
        for x,y in shape[1:]:path.lineTo(x*sx,h-y*sy)
        path.close()
    c.drawPath(path,stroke=0,fill=1,fillMode=0)
    return True

def make_optimized(src,dest,o,stop=None,full=False):
    dpi=int(o.get("dpi",300))
    if dpi not in (300,400,600): raise ValueError("Geçersiz DPI")
    for k,maxv in (("background",6),("text",6),("weight",2)):
        if not 0<=int(o.get(k,0))<=maxv: raise ValueError("Geçersiz ayar: "+k)
    searchable=bool(o.get("ocr")); guided=bool(o.get("vector") and o.get("ocr_guided"))
    auto_orient=bool(o.get("auto_orient"))
    lang=o.get("ocr_lang","tur+eng")
    langs=ocr.check(lang) if searchable or guided or auto_orient else set()
    if auto_orient and "osd" not in langs:
        notify("OCR yön modeli (osd) yok; elle yön düzeltme kullanılacak."); auto_orient=False
    with tempfile.TemporaryDirectory(dir=Path(dest).parent) as td:
        td=Path(td); parts=[]
        with pdf.PdfDocument(src) as doc:
            n=len(doc)
            if not n: raise ValueError("Boş PDF")
            ranges=chunks(n)
            for k,(a,b) in enumerate(ranges):
                guard(stop); part=td/f"part-{k:04}.pdf"; c=Canvas(str(part))
                notify(f"Parça {k+1}/{len(ranges)} · {a+1}–{b}")
                for i in range(a,b):
                    guard(stop); im,(w,h)=render(doc,i,dpi)
                    if auto_orient:
                        im,angle=ocr.orient(im,stop,dpi)
                        if angle:
                            if angle%180:w,h=h,w
                            notify(f"Sayfa {i+1}: OCR yön düzeltme {angle}°")
                    im=optimize(im,o)
                    # Keep source orientation unless explicitly enabled. This avoids
                    # the vector operator guessing orientation from tables.
                    if o.get("portrait") and w>h:
                        im=im.transpose(Image.Transpose.ROTATE_270); w,h=h,w
                    c.setPageSize((w,h))
                    words=ocr.recognize(im,lang,stop,dpi) if guided or (searchable and not full) else None
                    if o.get("vector"):
                        if not vector_page(c,im,w,h,words if guided else None): notify(f"Sayfa {i+1}: güvenli raster yedek")
                    else: draw_image(c,im,w,h)
                    if searchable and not full:
                        ocr.overlay(c,words,im.size,0,0,w,h)
                    c.showPage(); notify(f"@{i+1}/{n}")
                c.save(); parts.append(part)
        writer=PdfWriter()
        for p in parts:
            guard(stop); writer.append(str(p),import_outline=False)
        if full:
            stage=td/"optimized.pdf"
            with stage.open("wb") as f: writer.write(f)
            writer.close()
            # Q85 stage before user crop; stream page-by-page.
            with pdf.PdfDocument(stage) as doc:
                c=Canvas(str(dest))
                for i in range(len(doc)):
                    guard(stop); im,(w,h)=render(doc,i,300)
                    c.setPageSize((w,h)); draw_image(c,im,w,h,85); c.showPage()
                    notify(f"Q85 @{i+1}/{len(doc)}")
                c.save()
        else:
            with Path(dest).open("wb") as f: writer.write(f)
            writer.close()
    with pdf.PdfDocument(dest) as d:
        if len(d)!=n: raise ValueError("Sayfa sayısı değişti")

def preview(src,index,out):
    with pdf.PdfDocument(src) as doc:
        if index<0 or index>=len(doc): raise ValueError("Sayfa yok")
        with closing(doc[index]) as p:
            w,h=p.get_size(); b=p.render(scale=min(1200/max(w,h),2),draw_annots=True)
            try: b.to_pil().convert("RGB").save(out,"PNG")
            finally: b.close()
        notify(f"COUNT {len(doc)}")

def transformed(im,rot,box):
    rot=int(rot)%360
    if rot not in (0,90,180,270): raise ValueError("Geçersiz döndürme")
    if rot: im=im.rotate(-rot,expand=True)
    x,y,r,b=map(float,box)
    if not (0<=x<r<=1 and 0<=y<b<=1 and r-x>=.02 and b-y>=.02):
        raise ValueError("Geçersiz kırpma")
    return im.crop((round(x*im.width),round(y*im.height),round(r*im.width),round(b*im.height)))

def cover_image(path):
    with Image.open(path) as opened:
        im=ImageOps.exif_transpose(opened).convert("RGBA")
        base=Image.new("RGB",im.size,"white"); base.paste(im,mask=im.getchannel("A")); return base

def fit(c,im,w,h,q=85,ocr_lang=None,stop=None):
    scale=min(w/im.width,h/im.height); x,y=im.width*scale,im.height*scale
    # Output image has at most 300ppi relative to page placement.
    size=(max(1,round(x*300/72)),max(1,round(y*300/72)))
    if im.size!=size: im=im.resize(size,Image.Resampling.LANCZOS)
    ox,oy=(w-x)/2,(h-y)/2
    c.drawImage(jpeg(im,q),ox,oy,x,y)
    if ocr_lang:
        words=ocr.recognize(im,ocr_lang,stop,300)
        ocr.overlay(c,words,im.size,ox,oy,x,y)

def crop_pdf(src,tmp,edits,stop=None):
    # PDF-native crop preserves original text, fonts and vectors. It is not redaction.
    reader=PdfReader(src); writer=PdfWriter()
    if len(reader.pages)!=len(edits): raise ValueError("Kırpma sayfa sayısı uyuşmuyor")
    for i,(page,e) in enumerate(zip(reader.pages,edits)):
        guard(stop)
        rot=int(e.get("rotation",0))%360
        if rot not in (0,90,180,270): raise ValueError("Geçersiz döndürme")
        if rot: page.rotate(rot)
        if page.rotation: page.transfer_rotation_to_content()
        x,y,r,b=map(float,e.get("crop",[0,0,1,1]))
        if not(0<=x<r<=1 and 0<=y<b<=1 and r-x>=.02 and b-y>=.02): raise ValueError("Geçersiz kırpma")
        box=page.cropbox; l,bot,rr,top=map(float,(box.left,box.bottom,box.right,box.top))
        w,h=rr-l,top-bot
        new=[l+x*w,top-b*h,l+r*w,top-y*h]
        for attr in ("mediabox","cropbox","trimbox","bleedbox","artbox"):
            setattr(page,attr,RectangleObject(new))
        writer.add_page(page); notify(f"@{i+1}/{len(edits)}")
    with Path(tmp).open("wb") as f: writer.write(f)
    writer.close()
    return len(edits)

def finish(src,dest,edits,full=False,cover=None,stop=None,options=None):
    lang=(options or {}).get("ocr_lang","tur+eng") if full and (options or {}).get("ocr") else None
    if lang:ocr.check(lang)
    dest=Path(dest); dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists(): raise FileExistsError("Hedef zaten mevcut: "+str(dest))
    # Atomic publication, no partial file or overwritten originals.
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        tmp=Path(td)/"final.pdf"
        if not full:
            n=crop_pdf(src,tmp,edits,stop)
        else:
            with pdf.PdfDocument(src) as doc:
                n=len(doc)
                if len(edits)!=n: raise ValueError("Kırpma sayfa sayısı uyuşmuyor")
                if not cover: raise ValueError("Kapak gerekli")
                c=Canvas(str(tmp));c.setPageSize(A4);fit(c,cover_image(cover),*A4,95);c.showPage()
                for i,e in enumerate(edits):
                    guard(stop); im,_=render(doc,i,300)
                    im=transformed(im,int(e.get("rotation",0)),e.get("crop",[0,0,1,1]))
                    c.setPageSize(A4);fit(c,im,*A4,85,lang,stop);c.showPage();notify(f"@{i+1}/{n}")
                c.save()
        with pdf.PdfDocument(tmp) as check:
            if len(check)!=n+int(full): raise ValueError("Çıktı sayfa sayısı hatalı")
        guard(stop)
        if dest.exists(): raise FileExistsError("Hedef zaten mevcut")
        # Exclusive destination reservation (avoid overwrite even if another process races).
        with dest.open("xb"): pass
        try: os.replace(tmp,dest)
        except BaseException: dest.unlink(missing_ok=True); raise

def normalized(s):
    return re.sub(r"[^a-z0-9]","",str(s).lower().translate(str.maketrans("ıöüçğş","ioucgs")).replace("i̇","i"))

def xlsx_rows(path):
    ns={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        shared=[]
        if "xl/sharedStrings.xml" in z.namelist():
            root=ET.fromstring(z.read("xl/sharedStrings.xml"))
            shared=["".join(t.text or "" for t in si.findall(".//m:t",ns)) for si in root.findall("m:si",ns)]
        for name in sorted(x for x in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml",x)):
            rows=[]
            for row in ET.fromstring(z.read(name)).findall(".//m:row",ns):
                values={}
                for cell in row.findall("m:c",ns):
                    col=re.match(r"[A-Z]+",cell.get("r",""))
                    if not col: continue
                    val=cell.findtext("m:v",default="",namespaces=ns)
                    if cell.get("t")=="s" and val: val=shared[int(val)]
                    elif cell.get("t")=="inlineStr": val="".join(t.text or "" for t in cell.findall(".//m:t",ns))
                    values[col[0]]=val
                rows.append(values)
            yield rows

def catalogue(path):
    result={}
    if Path(path).suffix.lower()==".csv":
        with open(path,encoding="utf-8-sig",newline="") as f:
            sample=f.read(4096); f.seek(0)
            dialect=csv.Sniffer().sniff(sample,delimiters=",;\t")
            sheets=[[dict(enumerate(r)) for r in csv.reader(f,dialect)]]
    else: sheets=xlsx_rows(path)
    for rows in sheets:
        code=name=None
        for row in rows:
            if code is None:
                code=next((k for k,v in row.items() if normalized(v) in ("sirano","kod","no","kitapno","kitapkodu")),None)
                name=next((k for k,v in row.items() if normalized(v) in ("kitapadi","adi","kitapismi","isim","kitap")),None)
                if name is None: code=None
                continue
            raw=str(row.get(code,"")).strip(); title=str(row.get(name,"")).strip()
            if title and re.fullmatch(r"\d+(?:\.0+)?",raw):
                ident=str(int(float(raw)))
                if ident in result and result[ident]!=title: raise ValueError("Excel'de yinelenen kod: "+ident)
                result[ident]=title
    if not result: raise ValueError("Excel'de Sıra No ve Kitap Adı sütunları bulunamadı")
    return result

def leading_code(name):
    m=re.match(r"^\s*(\d+)(?!\d)(?:\D|$)",Path(name).stem)
    return str(int(m[1])) if m else None

def match_indexed(src,titles,index,override=""):
    from course_tools import find_cover
    book=leading_code(override) if override.strip() else leading_code(src)
    if book is None: raise ValueError("PDF adının başında kitap kodu yok: "+str(src))
    if book not in titles: raise ValueError("Excel'de kitap kodu yok: "+book)
    found=find_cover(index,book)
    title=re.sub(r'[<>:"/\\|?*\x00-\x1f]'," ",titles[book]).strip(" .")
    if not title: raise ValueError("Boş kitap adı")
    return {"name":book+" "+title+".pdf","cover":str(found)}

def match(src,xlsx,covers,override=""):
    from course_tools import cover_index
    return match_indexed(src,catalogue(xlsx),cover_index(covers),override)

def match_batch(sources,xlsx,covers,override=""):
    from course_tools import cover_index
    titles=catalogue(xlsx);index=cover_index(covers);result=[]
    for src in sources:
        try:result.append(match_indexed(src,titles,index,override))
        except Exception as e:result.append({"error":str(e)})
    return result

def cli(args):
    cmd=args[0]
    if cmd=="preview": preview(args[1],int(args[2]),args[3]); return
    if cmd=="ocr-check": notify("OCR hazır: "+", ".join(sorted(ocr.check(args[1])))); return
    config=json.loads(Path(args[1]).read_text(encoding="utf-8-sig"))
    if cmd=="match-batch": notify(json.dumps(match_batch(config["sources"],config["excel"],config["covers"],config.get("code","")),ensure_ascii=False));return
    if cmd=="match": notify(json.dumps(match(config["src"],config["excel"],config["covers"],config.get("code","")),ensure_ascii=False)); return
    if cmd=="prepare": make_optimized(config["src"],config["dest"],config["options"],config.get("stop"),config["full"]); return
    if cmd=="finish-course":
        from course_tools import finish_course
        finish_course(config["src"],config["dest"],config["edits"],config["cover"],config.get("stop"),config["options"]); return
    if cmd=="finish": finish(config["src"],config["dest"],config["edits"],config["full"],config.get("cover"),config.get("stop"),config.get("options")); return
    raise ValueError("Bilinmeyen komut")

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf8"); sys.stderr.reconfigure(encoding="utf8")
    try: cli(sys.argv[1:])
    except Exception as e:
        print(str(e),file=sys.stderr); sys.exit(1)
