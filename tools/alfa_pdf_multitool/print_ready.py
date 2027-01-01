"""Idempotent folder audit: only change books with missing/mismatched Q85 or ALFA QR."""
from pathlib import Path
from contextlib import closing
import functools, hashlib, io, json, os, shutil, tempfile, time
from PIL import Image, ImageChops, ImageFilter, JpegImagePlugin
import pypdfium2 as pdf
from pypdf import PdfReader, PdfWriter, PageObject, Transformation
from pypdf.generic import NameObject, TextStringObject
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from reportlab.graphics.barcode.qrencoder import QRCode,QRErrorCorrectLevel
import motor, scan, stamp
from design import design

ROOT=Path(__file__).resolve().parent
MARK="/ALFAPrintReady"
class ReviewRequired(ValueError):pass

def guard(stop):
    if stop and Path(stop).exists(): raise InterruptedError()

def print_image(page,dpi=300):
    w,h=page.get_size()
    if w*h*(dpi/72)**2>60_000_000:raise ValueError("Sayfa çok büyük")
    bitmap=page.render(scale=dpi/72,draw_annots=True)
    try:return bitmap.to_pil().convert("RGB")
    finally:bitmap.close()

def is_a4(page, raw):
    """Physical media and displayed crop must both be portrait A4 (rounding tolerance)."""
    sizes=(page.get_size(),(float(raw.mediabox.width),float(raw.mediabox.height)),
           (float(raw.cropbox.width),float(raw.cropbox.height)))
    return all(all(abs(v-t)<=1.0 for v,t in zip(wh,A4)) for wh in sizes)

def fit_geometry(w,h,tw,th):
    scale=min(tw/w,th/h)
    return scale,(tw-w*scale)/2,(th-h*scale)/2

def fit_box(box,w,h,tw,th):
    scale,x,y=fit_geometry(w,h,tw,th)
    a,b,c,d=box
    return (x+a*scale,y+b*scale,c*scale,d*scale)

def compact_fit(box):
    """Use an unscaled, readable QR template wholly inside the available region."""
    x,y,w,h=box
    for a,b in ((98,36),(68,39)):
        if w+1e-6>=a and h+1e-6>=b:
            return (x+(w-a)/2,y+(h-b)/2,a,b)
    return None

def a4_image(page,erase=None):
    """Render once at final physical 300ppi, preserve aspect and center on white A4."""
    w,h=page.get_size();scale,_,_=fit_geometry(w,h,*A4)
    dims=tuple(round(x*300/72) for x in A4)
    bitmap=page.render(scale=scale*300/72,draw_annots=True)
    try:im=bitmap.to_pil().convert("RGB")
    finally:bitmap.close()
    if erase:
        # Erase only the previously verified ALFA compact stamp, before fitting.
        im.paste("white",bounds(im,w/scan.MM,h/scan.MM,erase))
    target=(max(1,round(w*scale*300/72)),max(1,round(h*scale*300/72)))
    if im.size!=target:im=im.resize(target,Image.Resampling.LANCZOS)
    out=Image.new("RGB",dims,"white");out.paste(im,((dims[0]-im.width)//2,(dims[1]-im.height)//2))
    return out

@functools.lru_cache(maxsize=1)
def expected_quant():
    b=io.BytesIO();Image.new("RGB",(8,8),"white").save(b,"JPEG",quality=85,subsampling=0)
    b.seek(0)
    with Image.open(b) as im:return im.quantization

def q85_page(page):
    """Inspect JPEG quantization / subsampling / physical DPI, not file name or size."""
    try:
        objs=list(page.get_objects(max_depth=1))
        imgs=[x for x in objs if isinstance(x,pdf.PdfImage)]
        if len(imgs)!=1:return None
        for obj in objs:
            if obj is imgs[0]:continue
            # Invisible OCR text does not add printed marks.
            if obj.type!=pdf.raw.FPDF_PAGEOBJ_TEXT or pdf.raw.FPDFTextObj_GetTextRenderMode(obj)!=3:return None
        x=imgs[0]
        if "DCTDecode" not in x.get_filters():return None
        l,b,r,t=x.get_bounds()
        px,py=x.get_px_size()
        if min(r-l,t-b)<=0:return None
        ppi=(px*72/(r-l),py*72/(t-b))
        if any(abs(v-300)>3.5 for v in ppi):return None
        data=bytes(x.get_data(decode_simple=True))
        with Image.open(io.BytesIO(data)) as im:
            if im.format!="JPEG" or im.quantization!=expected_quant() or JpegImagePlugin.get_sampling(im)!=0:return None
        return hashlib.sha256(data).hexdigest()
    except Exception:return None

def jpeg_page(page):
    """Already fast raster JPEG page; accept any existing JPEG quality without re-encoding."""
    try:
        objs=list(page.get_objects(max_depth=15))
        if not objs:return True  # blank page is already fast
        leaves=[x for x in objs if x.type!=pdf.raw.FPDF_PAGEOBJ_FORM]
        return bool(leaves) and all(isinstance(x,pdf.PdfImage) and "DCTDecode" in x.get_filters() for x in leaves)
    except Exception:return False

def manual_jpeg_book(path,stop=None):
    """Recognize a precompressed raster body rather than a JPEG cover alone."""
    with pdf.PdfDocument(path) as doc:
        n=len(doc)
        indices=range(1,n-1) if n>2 else range(0,max(1,n-1))
        manual=False
        for i in indices:
            guard(stop)
            with closing(doc[i]) as pg:
                sig=q85_page(pg)
                if sig:continue
                if not jpeg_page(pg):return False
                if any(isinstance(x,pdf.PdfImage) for x in pg.get_objects(max_depth=15)):manual=True
        return manual

def native_fit(raw):
    """Change A4 page geometry, retaining JPEG streams byte-for-byte."""
    raw.transfer_rotation_to_content()
    box=raw.cropbox;w,h=float(box.width),float(box.height)
    if min(w,h)<=0:raise ValueError("Geçersiz PDF ölçüsü")
    scale,x,y=fit_geometry(w,h,*A4)
    target=PageObject.create_blank_page(width=A4[0],height=A4[1])
    transform=Transformation().translate(-float(box.left),-float(box.bottom)).scale(scale).translate(x,y)
    target.merge_transformed_page(raw,transform)
    return target

def native_stamp(raw,w,h,code,links,box=None,total=None,logo=None,erase=None):
    pg=native_fit(raw)
    if erase:
        buf=io.BytesIO();c=Canvas(buf,pagesize=A4);x,y,a,b=erase
        c.setFillColorRGB(1,1,1);c.rect(x*scan.MM,(h-y-b)*scan.MM,a*scan.MM,b*scan.MM,fill=1,stroke=0)
        c.showPage();c.save();pg.merge_page(PdfReader(io.BytesIO(buf.getvalue())).pages[0])
    if box:
        layer=PdfReader(io.BytesIO(design(w,h,"space",code,links,box,logo,total=total))).pages[0]
        pg.merge_page(layer)
    return pg

def visual_sig(page):
    im=print_image(page,144)
    return hashlib.sha256(im.tobytes()).hexdigest()

def native_page_sig(page):
    buf=io.BytesIO();writer=PdfWriter();writer.add_page(page);writer.write(buf);writer.close()
    with pdf.PdfDocument(buf.getvalue()) as doc:
        with closing(doc[0]) as p:return visual_sig(p)

def native_marker(reader):
    try:return json.loads(str(reader.root_object.get(MARK,""))).get("v")==3
    except Exception:return False

def marker_for(reader,last,sig,links):
    return checked_marker(reader,visual_sig(last) if native_marker(reader) else sig,links)

def setup_links():
    settings=json.loads((ROOT/"ayarlar.json").read_text(encoding="utf-8-sig"))
    return stamp.address(**settings)

def linkid(links):return hashlib.sha256("\n".join(links).encode()).hexdigest()

def render_design(w,h,kind,code,links,box=None,logo=None,total=None,dpi=144):
    data=design(w,h,kind,code,links,box,logo,total=total)
    with pdf.PdfDocument(data) as d:
        with closing(d[0]) as p:return print_image(p,dpi)

def dark(im):return im.convert("L").point(lambda v:255 if v<155 else 0)
def inkcount(mask):return mask.histogram()[255]

def shape_score(actual,expected):
    """Symmetric ink agreement with 1px tolerance; also reject unrelated extra ink."""
    a,e=dark(actual),dark(expected)
    if a.size!=e.size:a=a.resize(e.size,Image.Resampling.NEAREST)
    ac,ec=inkcount(a),inkcount(e)
    if not ac or not ec or not .65<=ac/ec<=1.38:return 0.
    am=ImageChops.multiply(a,e.filter(ImageFilter.MaxFilter(3)))
    em=ImageChops.multiply(e,a.filter(ImageFilter.MaxFilter(3)))
    return min(inkcount(am)/ac,inkcount(em)/ec)

@functools.lru_cache(maxsize=8)
def matrix(url):
    q=QRCode(None,QRErrorCorrectLevel.M);q.addData(url);q.make();n=q.getModuleCount()
    return tuple(tuple(bool(q.isDark(y,x)) for x in range(n)) for y in range(n))

def qr_positions(w,h,kind,box=None,total=None):
    if kind=="end":return [(w/2-24,h-(h*.54-20),32),(w/2+24,h-(h*.54-20),32)]
    x,y,a,b=box
    if a>80:
        cy=y+b-(23 if total is not None else 20)
        return [(x+57,cy,23),(x+83,cy,23)]
    return [(x+19.5,y+b-22.3,23),(x+48.5,y+b-22.3,23)]

def qr_score(im,w,h,kind,links,box=None,total=None,quick=False):
    pix=im.load(); sx,sy=im.width/w,im.height/h
    scores=[]
    for (cx,cy,size),url in zip(qr_positions(w,h,kind,box,total),links):
        m=matrix(url);n=len(m);step=size/(n+8);ok=bad=0
        # Quick sparse screen for the hundreds of potential old compact layouts.
        entries=((x,y) for y in range(n) for x in range(n) if not quick or (x*7+y*11)%31==0)
        for x,y in entries:
            ix=round((cx+(x+.5-n/2)*step)*sx-.5);iy=round((cy+(y+.5-n/2)*step)*sy-.5)
            if not(0<=ix<im.width and 0<=iy<im.height):return 0.
            value=pix[ix,iy]
            if (value<145)==m[y][x]:ok+=1
            else:bad+=1
        scores.append(ok/max(1,ok+bad))
    return min(scores)

def bounds(im,w,h,box):
    x,y,a,b=box
    return (round(x*im.width/w),round(y*im.height/h),round((x+a)*im.width/w),round((y+b)*im.height/h))

def number_score(actual,expected,w,h,kind,box,n):
    if kind=="end":region=(w/2-38,h-43,76,12)
    elif box[2]>80:region=(box[0]+2,box[1]+box[3]-10,36,9)
    else:region=(box[0]+36,box[1]+box[3]-9,30,8)
    p=bounds(actual,w,h,region)
    return shape_score(actual.crop(p),expected.crop(p))

def clear_qr_payload(im,w,h,kind,box,total):
    result=im.copy()
    from PIL import ImageDraw
    d=ImageDraw.Draw(result)
    for cx,cy,size in qr_positions(w,h,kind,box,total):
        d.rectangle(bounds(result,w,h,(cx-size/2,cy-size/2,size,size)),fill="white")
    return result

def qr_has_ink(im,w,h,kind,box,total):
    for cx,cy,size in qr_positions(w,h,kind,box,total):
        tile=dark(im.crop(bounds(im,w,h,(cx-size*.32,cy-size*.32,size*.64,size*.64))))
        density=inkcount(tile)/(tile.width*tile.height)
        if not .24<density<.76:return False
    return True

def candidate_boxes(w,h):
    seen=set()
    for b in list(scan.candidates(w,h))+[[(w-98)/2,h-47,98,36]]:
        b=tuple(round(float(x),3) for x in b)
        if b not in seen and b[0]>=0 and b[1]>=0 and b[0]+b[2]<=w and b[1]+b[3]<=h:
            seen.add(b);yield b

def locate_legacy(im,w,h,n,code,links,marked,logo):
    """Recognize only known ALFA layouts. Never replace an unverified textbook page."""
    g=im.convert("L")
    # First try the standard, dedicated final page. Two actual QR matrices plus
    # template agreement prevent a chapter page containing QR codes being replaced.
    for total in (n,None):
        q=qr_score(g,w,h,"end",links,total=total)
        expected=render_design(w,h,"end",code,links,logo=logo,total=total)
        score=shape_score(im,expected)
        structural=shape_score(clear_qr_payload(im,w,h,"end",None,total),clear_qr_payload(expected,w,h,"end",None,total)) if marked else 0
        if (q>.93 and score>.79) or (marked and structural>.90 and qr_has_ink(im,w,h,"end",None,total)):
            correct=total is not None and q>.95 and number_score(im,expected,w,h,"end",None,n)>.9 and n%2==0
            return {"kind":"end","box":None,"correct":correct}
    # Old compact stamps are generated only at these stable candidate locations.
    # Check actual QR fingerprints before expensive template comparison.
    templates={}
    for box in candidate_boxes(w,h):
        for total in (n,None):
            q=qr_score(g,w,h,"space",links,box,total,quick=True)
            if q<.82:continue
            q=qr_score(g,w,h,"space",links,box,total)
            if q<.91:continue
            a,b=box[2:]
            key=(a,b,total)
            if key not in templates:
                templates[key]=render_design(a,b,"space",code,links,(0,0,a,b),logo,total)
            actual=im.crop(bounds(im,w,h,box))
            exp=templates[key]
            score=shape_score(actual,exp)
            if score>.84:
                # Existing count is verifiable only with a new-template exact numeric region.
                expected=render_design(w,h,"space",code,links,box,logo,total) if total is not None else None
                correct=total is not None and q>.95 and n%2==0 and number_score(im,expected,w,h,"space",box,n)>.9
                return {"kind":"space","box":box,"correct":correct}
    if marked:
        # Wrong/outdated QR links can change all QR data modules while the rest of the
        # compact ALFA block remains the same. Match branding and layout separately.
        for box in candidate_boxes(w,h):
            a,b=box[2:]
            actual=im.crop(bounds(im,w,h,box))
            for total in (None,n):
                local=(0,0,a,b)
                if not qr_has_ink(actual,a,b,"space",local,total):continue
                key=(a,b,total)
                if key not in templates:templates[key]=render_design(a,b,"space",code,links,local,logo,total)
                # Strict match outside QR squares; never wipe surrounding book text.
                if shape_score(clear_qr_payload(actual,a,b,"space",local,total),clear_qr_payload(templates[key],a,b,"space",local,total))>.93:
                    return {"kind":"space","box":box,"correct":False}
    return None

def page_image_pdf(im,wh):
    b=io.BytesIO();im.save(b,"JPEG",quality=85,subsampling=0,optimize=True);jpeg=b.getvalue()
    pdfbuf=io.BytesIO();c=Canvas(pdfbuf,pagesize=wh,pageCompression=1)
    c.drawImage(ImageReader(io.BytesIO(jpeg)),0,0,*wh);c.showPage();c.save()
    return PdfReader(io.BytesIO(pdfbuf.getvalue())).pages[0],hashlib.sha256(jpeg).hexdigest()

def checked_marker(reader,last_sig,links):
    try:
        info=json.loads(str(reader.root_object.get(MARK,"")))
        if info.get("v") in (2,3) and info.get("sig")==last_sig and last_sig and info.get("kind") in ("end","space"):
            info["correct"]=info.get("count")==len(reader.pages) and len(reader.pages)%2==0 and info.get("links")==linkid(links)
            return info
    except Exception:pass
    return None

def audit_prepared(path,links,stop=None,logo=None,preserve_jpeg=True):
    """Read-only target inspection. Never render/re-encode a ready book."""
    guard(stop)
    reader=PdfReader(path)
    if reader.is_encrypted:return False,0,None
    n=len(reader.pages)
    if not n or n%2:return False,n,None
    with pdf.PdfDocument(path) as doc:
        if doc.get_formtype():return False,n,None
        sig=None
        for i in range(n):
            guard(stop)
            with closing(doc[i]) as pg:
                sig=q85_page(pg)
                if not is_a4(pg,reader.pages[i]):return False,n,None
                if not sig and not (preserve_jpeg and (jpeg_page(pg) or i==n-1)):return False,n,None
        with closing(doc[n-1]) as last:
            marker=marker_for(reader,last,sig,links)
            if marker is None:
                w,h=(v/scan.MM for v in last.get_size())
                marked=bool(reader.root_object.get("/ALFASon") or reader.root_object.get(MARK))
                marker=locate_legacy(print_image(last,144),w,h,n,stamp.idof(Path(path).name),links,marked,logo)
        return bool(marker and marker.get("correct")),n,(marker or {}).get("source")

def choose_new(src,n):
    r=scan.check(src)
    if r["kind"]=="odd":return "end",None,1
    if r["kind"]=="blank":return "end",None,0
    if r["kind"]=="space":return "space",r["box"],0
    return "end",None,2

def update_pdf(src,dest,links,stop=None,progress=lambda *_:None,logo=None,dedicated=False,a4=False,source_info=None,preserve_jpeg=False,notice=None):
    """Returns changed/unchanged. Original is not modified by this function."""
    guard(stop)
    reader=PdfReader(src)
    if reader.is_encrypted:raise ReviewRequired("Şifreli PDF, elle kontrol")
    n=len(reader.pages)
    if not n:raise ReviewRequired("Boş PDF")
    root=reader.root_object
    with pdf.PdfDocument(src) as doc:
        if doc.get_formtype():raise ReviewRequired("Etkileşimli form; elle kontrol")
        sigs=[];sized=[];jpegs=[]
        for i in range(n):
            guard(stop)
            with closing(doc[i]) as p:
                sigs.append(q85_page(p));sized.append(not a4 or is_a4(p,reader.pages[i]));jpegs.append(preserve_jpeg and jpeg_page(p))
        if preserve_jpeg and notice and any(jpegs):
            notice(f"JPEG/boş sayfa korunuyor · {sum(jpegs)}/{n} · yeniden Q85 yok")
        with closing(doc[n-1]) as last:
            wp,hp=last.get_size();w,h=wp/scan.MM,hp/scan.MM
            old_w,old_h=w,h;resize_last=not sized[-1]
            if min(w,h)<125 and not a4:raise ReviewRequired("QR yerleşimi için sayfa küçük")
            existing=marker_for(reader,last,sigs[-1],links)
            if existing is None:
                marked=bool(root.get("/ALFASon") or root.get(MARK))
                try:txt=reader.pages[-1].extract_text() or ""
                except Exception:txt=""
                marked=marked or ("BASKI SONU" in txt and ("Telegram" in txt or "WhatsApp" in txt))
                if min(w,h)>=125:
                    existing=locate_legacy(print_image(last,144),w,h,n,stamp.idof(src.name),links,marked,logo)
                # An old ALFA marker without a verified region may indicate an embedded
                # stamp or damaged document. Do not duplicate/delete content.
                if existing is None and marked:raise ReviewRequired("Eski ALFA QR konumu doğrulanamadı; elle kontrol")
            native_last=bool(preserve_jpeg and (jpegs[-1] or (existing and not sigs[-1])))
            if existing and existing["correct"] and all(s or j or (i==n-1 and native_last) for i,(s,j) in enumerate(zip(sigs,jpegs))) and all(sized):
                return "unchanged",n,0
            odd_existing=bool(existing and n%2)
            if existing:
                kind=existing["kind"];box=existing.get("box");add=0
                revise=not existing["correct"]
                if odd_existing:
                    # Keep content/parity, relocate verified QR to the new final back face.
                    old_kind,old_box=kind,box
                    kind,box,add="end",None,1
            else:
                kind,box,add=("end",None,1 if n%2 else 2) if dedicated else choose_new(src,n);revise=True
            # Detect the original QR before rescaling. On A4 regenerate the QR at
            # real physical size, never stretch its modules or trust stale geometry.
            erase=None;relocate=False
            if resize_last:
                wp,hp=A4;w,h=wp/scan.MM,hp/scan.MM
                if existing and existing["kind"]=="space":
                    erase=existing["box"]
                if kind=="space":
                    mapped=compact_fit(fit_box(box,old_w,old_h,w,h))
                    if mapped is None:
                        kind,box,add="end",None,1 if n%2 else 2
                        relocate=bool(erase)
                    else:box=mapped
                revise=True
            total=n+add
            code=stamp.idof(src.name)
            writer=PdfWriter();changed=0;last_sig=None;last_native=False
            for i in range(n):
                guard(stop)
                if i==n-1 and (odd_existing or relocate):
                    if odd_existing and old_kind=="end":
                        im=render_design(w,h,"note",code,links,logo=logo,dpi=300)
                    else:
                        if native_last:
                            old_region=erase if resize_last else old_box
                            region=fit_box(old_region,old_w,old_h,A4[0]/scan.MM,A4[1]/scan.MM)
                            pg=native_stamp(reader.pages[i],A4[0]/scan.MM,A4[1]/scan.MM,code,links,erase=region)
                            writer.add_page(pg);changed+=1;progress(i+1,n);continue
                        if resize_last:im=a4_image(last,erase)
                        else:
                            im=print_image(last,300);im.paste("white",bounds(im,w,h,old_box))
                    pg,last_sig=page_image_pdf(im,(wp,hp));writer.add_page(pg);changed+=1
                elif i==n-1 and add==0 and revise:
                    if kind=="end":
                        # Only confirmed dedicated QR or known blank last page.
                        im=render_design(w,h,"end",code,links,logo=logo,total=total,dpi=300)
                    else:
                        if not box:raise ReviewRequired("QR bölgesi belirsiz")
                        if native_last:
                            # Old verified compact stamp is erased only within its own region.
                            region=(fit_box(erase,old_w,old_h,w,h) if erase else (existing.get("box") if existing else None))
                            pg=native_stamp(reader.pages[i],A4[0]/scan.MM,A4[1]/scan.MM,code,links,box,total,logo,region)
                            writer.add_page(pg);changed+=1;last_native=True;progress(i+1,n);continue
                        im=a4_image(last,erase) if resize_last else print_image(last,300)
                        pbox=bounds(im,w,h,box)
                        # Replace only verified old stamp region or scan.check-confirmed blank area.
                        tile=render_design(box[2],box[3],"space",code,links,(0,0,box[2],box[3]),logo,total,300)
                        im.paste(tile.resize((pbox[2]-pbox[0],pbox[3]-pbox[1]),Image.Resampling.LANCZOS),pbox[:2])
                    pg,last_sig=page_image_pdf(im,(wp,hp));writer.add_page(pg);changed+=1
                elif sigs[i] and sized[i]:
                    writer.add_page(reader.pages[i])
                    if i==n-1:last_sig=sigs[i]
                elif jpegs[i] or (i==n-1 and native_last):
                    pg=reader.pages[i] if sized[i] else native_fit(reader.pages[i])
                    writer.add_page(pg)
                    if not sized[i]:changed+=1
                    if i==n-1:last_native=True
                else:
                    with closing(doc[i]) as p:
                        im=a4_image(p) if not sized[i] else print_image(p)
                        pg,digest=page_image_pdf(im,A4 if not sized[i] else p.get_size());writer.add_page(pg)
                    if i==n-1:last_sig=digest
                    changed+=1
                progress(i+1,n)
            if add:
                last_native=False
                if add==2:
                    pg,_=page_image_pdf(render_design(w,h,"note",code,links,logo=logo,dpi=300),(wp,hp));writer.add_page(pg)
                pg,last_sig=page_image_pdf(render_design(w,h,"end",code,links,logo=logo,total=total,dpi=300),(wp,hp));writer.add_page(pg)
                changed+=add
            if last_native:last_sig=native_page_sig(writer.pages[-1])
            info={"v":3 if last_native else 2,"count":total,"kind":kind,"box":box,"links":linkid(links),"sig":last_sig}
            if source_info is not None:info["source"]=source_info
            writer.root_object[NameObject("/ALFASon")]=TextStringObject("ALFA-2")
            writer.root_object[NameObject(MARK)]=TextStringObject(json.dumps(info,separators=(",",":")))
            with Path(dest).open("wb") as f:writer.write(f)
            writer.close()
    guard(stop)
    with pdf.PdfDocument(dest) as done:
        if len(done)!=total or total%2:raise ValueError("Son sayfa adedi yanlış")
        if a4:
            final_reader=PdfReader(dest)
            for i in range(total):
                guard(stop)
                with closing(done[i]) as pg:
                    if not is_a4(pg,final_reader.pages[i]) or not (q85_page(pg) or (preserve_jpeg and (jpeg_page(pg) or (i==total-1 and last_native)))):
                        raise ValueError(f"A4/Q85 doğrulaması başarısız: sayfa {i+1}")
        with closing(done[total-1]) as p:
            if (visual_sig(p) if last_native else q85_page(p))!=last_sig:raise ValueError("Son QR sayfası doğrulaması başarısız")
            final_im=print_image(p,144).convert("L")
            if qr_score(final_im,w,h,kind,links,box,total)<.91:raise ValueError("Son QR kodları görsel doğrulamadan geçmedi")
            expected=render_design(w,h,kind,code,links,box,logo,total)
            if number_score(final_im.convert("RGB"),expected,w,h,kind,box,total)<.78:raise ValueError("Son sayfa adedi görsel doğrulanamadı")
    return "changed",total,changed

def file_signature(p):
    st=p.stat();return st.st_size,st.st_mtime_ns

def replace_safely(src,temp,backup,signature,stop):
    guard(stop)
    if file_signature(src)!=signature:raise ValueError("Kaynak işlem sırasında değişti")
    backup.parent.mkdir(parents=True,exist_ok=True)
    # Keep a unique snapshot; never overwrite another run's backup.
    if backup.exists():raise FileExistsError("Yedek adı zaten var")
    shutil.copy2(src,backup)
    guard(stop)
    if file_signature(src)!=signature:raise ValueError("Kaynak yedekleme sırasında değişti")
    os.replace(temp,src)

def sources(items):
    seen=set()
    for p in items:
        p=Path(p)
        for f in (p.rglob("*") if p.is_dir() else [p]):
            relative=f.relative_to(p).parts if p.is_dir() else (f.name,)
            if any(x.casefold().startswith(("alfa_yedek","alfa_cikti",".alfa-","alfa_rapor")) for x in relative):continue
            if f.suffix.lower()!=".pdf" or not f.is_file():continue
            key=str(f.resolve()).casefold()
            if key not in seen:seen.add(key);yield f

def run(items,out,stop,tell=print):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    # Report directory is separate from source; changed originals are backed up in
    # their own folder's ALFA_YEDEK tree so the entire input folder stays ready.
    links=setup_links();files=sorted(sources(items),key=lambda p:str(p).casefold())
    ok=skip=bad=0;review=[]
    runid=time.strftime("%Y%m%d-%H%M%S")+"-"+os.urandom(3).hex()
    logo=ROOT/"logo.png";logo=logo if logo.exists() else None
    with (out/"islem.log").open("a",encoding="utf-8") as log:
        def report(s):
            print(time.strftime("%Y-%m-%d %H:%M:%S"),s,file=log,flush=True);tell(s)
        for k,src in enumerate(files):
            if stop.exists():break
            tell(f"#{k}/{len(files)}  {src.name}")
            try:
                signature=file_signature(src)
                with tempfile.TemporaryDirectory(prefix=".alfa-",dir=src.parent) as td:
                    tmp=Path(td)/"ready.pdf"
                    state,n,changed=update_pdf(src,tmp,links,stop,lambda a,b:tell(f"@{a}/{b}"),logo)
                    if state=="unchanged":
                        skip+=1;report(f"Atlandı • Zaten hazır • {src.name} • {n}");continue
                    backup=src.parent/"ALFA_YEDEK"/runid/src.name
                    replace_safely(src,tmp,backup,signature,stop)
                    ok+=1;report(f"Hazır • {src.name} • {n} • {changed} sayfa işlendi")
            except InterruptedError:break
            except Exception as e:
                bad+=1;review.append(f"{src} ⟶ {e}");report(f"Kontrol gerekli • {src.name} • {e}")
        report(("Durduruldu" if stop.exists() else "Bitti")+f" | {ok} güncellendi | {skip} zaten hazır | {bad} kontrol gerekli")
    if review:(out/("kontrol-"+runid+".txt")).write_text("\n".join(review),encoding="utf-8")
    return 1 if bad or not files else 0
