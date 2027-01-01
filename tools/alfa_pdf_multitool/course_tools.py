"""Five-tool production workflows; original files are never overwritten."""
from pathlib import Path
import os, shutil, tempfile, re
from contextlib import closing
import pypdfium2 as pdf
from pypdf import PdfReader, PdfWriter, PageObject, Transformation
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
import advanced as adv
import print_ready as ready

def sources(items):
    seen=set(); result=[]
    for item in items:
        p=Path(item)
        for f in (p.iterdir() if p.is_dir() else [p]):
            if not f.is_file() or f.suffix.lower()!=".pdf":continue
            key=str(f.resolve()).casefold()
            if key not in seen:seen.add(key);result.append(f)
    return sorted(result,key=lambda f:re.sub(r"\d+",lambda m:m[0].zfill(12),str(f).casefold()))

def cover_index(folder):
    result={}
    for p in Path(folder).rglob("*"):
        if p.is_file() and p.suffix.lower() in (".pdf",".jpg",".jpeg",".png"):
            code=adv.leading_code(p)
            if code is not None:result.setdefault(code,[]).append(p)
    return result

def find_cover(index,code):
    found=index.get(code,[])
    if len(found)!=1:raise ValueError(f"Kapak kodu {code}: {len(found)} eşleşme (tam 1 gerekli)")
    if found[0].suffix.lower()==".pdf" and len(PdfReader(found[0]).pages)!=1:
        raise ValueError("Kapak PDF tek sayfa olmalı: "+found[0].name)
    return found[0]

def cover_image(path):
    if Path(path).suffix.lower()==".pdf":
        with pdf.PdfDocument(path) as doc:
            if len(doc)!=1:raise ValueError("Kapak PDF tek sayfa olmalı")
            return adv.render(doc,0,300)[0]
    return adv.cover_image(path)

def publish(tmp,dest):
    with dest.open("xb"):pass
    try:os.replace(tmp,dest)
    except BaseException:dest.unlink(missing_ok=True);raise

def logo():
    p=ready.ROOT/"logo.png"
    return p if p.exists() else None

def ready_one(src,dest,stop,tell):
    signature=ready.file_signature(src)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".alfa-") as td:
        tmp=Path(td)/"ready.pdf"
        state,n,changed=ready.update_pdf(src,tmp,ready.setup_links(),stop,lambda a,b:tell(f"@{a}/{b}"),logo(),a4=True)
        if state=="unchanged":shutil.copy2(src,tmp)
        ready.guard(stop)
        if signature!=ready.file_signature(src):raise ValueError("Kaynak işlem sırasında değişti")
        publish(tmp,dest)
    return state,n,changed

def prepend(src,cover,dest,stop):
    reader=PdfReader(src)
    if not len(reader.pages):raise ValueError("Boş PDF")
    with pdf.PdfDocument(src) as doc:
        with closing(doc[0]) as first:w,h=first.get_size()
    sig=ready.file_signature(src)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".alfa-") as td:
        td=Path(td); tmp=td/"out.pdf";writer=PdfWriter()
        if cover.suffix.lower()==".pdf":
            cr=PdfReader(cover);p=cr.pages[0];p.transfer_rotation_to_content()
            box=p.cropbox;pw,ph=float(box.width),float(box.height)
            scale=min(w/pw,h/ph);target=PageObject.create_blank_page(width=w,height=h)
            t=Transformation().translate(-float(box.left),-float(box.bottom)).scale(scale).translate((w-pw*scale)/2,(h-ph*scale)/2)
            target.merge_transformed_page(p,t)
            writer.add_page(target)
        else:
            cp=td/"cover.pdf";c=Canvas(str(cp),pagesize=(w,h));adv.fit(c,cover_image(cover),w,h,95);c.showPage();c.save()
            writer.add_page(PdfReader(cp).pages[0])
        for p in reader.pages:ready.guard(stop);writer.add_page(p)
        with tmp.open("wb") as f:writer.write(f)
        writer.close()
        if len(PdfReader(tmp).pages)!=len(reader.pages)+1:raise ValueError("Kapak sayfa sayısı yanlış")
        ready.guard(stop)
        if sig!=ready.file_signature(src):raise ValueError("Kaynak değişti")
        publish(tmp,dest)
    return len(reader.pages)+1

def split_one(src,stop,tell):
    dest=src.with_suffix("")
    if dest.exists():raise FileExistsError("Parça klasörü mevcut: "+dest.name)
    reader=PdfReader(src);n=len(reader.pages);sig=ready.file_signature(src)
    if not n:raise ValueError("Boş PDF")
    with tempfile.TemporaryDirectory(dir=src.parent,prefix=".alfa-") as td:
        tmp=Path(td)/"parts";tmp.mkdir()
        for k,(a,b) in enumerate(adv.chunks(n),1):
            ready.guard(stop)
            writer=PdfWriter()
            writer.append(reader,pages=(a,b),import_outline=False)
            part=tmp/f"{src.stem} - {k:03d}.pdf"
            with part.open("wb") as f:writer.write(f)
            writer.close()
            if len(PdfReader(part).pages)!=b-a:raise ValueError("Parça sayfa sayısı yanlış")
            tell(f"@{b}/{n}")
        ready.guard(stop)
        if sig!=ready.file_signature(src):raise ValueError("Kaynak değişti")
        # Rename complete folder, never replace an existing populated folder.
        if dest.exists():raise FileExistsError("Parça klasörü mevcut")
        tmp.rename(dest)
    return (n+83)//84

def run(mode,items,out,stop,tell=print):
    out=Path(out);index=cover_index(items[0]) if mode=="COVER" else {}
    files=sources(items[1:] if mode=="COVER" else items)
    if not files:tell("PDF bulunamadı.");return 1
    if mode!="SPLIT":out.mkdir(parents=True,exist_ok=True)
    ok=skip=bad=0
    for k,src in enumerate(files):
        if stop.exists():break
        tell(f"#{k}/{len(files)}  {src.name}")
        try:
            dest=out/src.name
            if mode=="READY":
                state,n,changed=ready_one(src,dest,stop,tell)
                if state=="unchanged":skip+=1;tell(f"Zaten hazır · {src.name} · {n} (aynen kopyalandı)")
                else:ok+=1;tell(f"Hazır · {src.name} · {n}")
            elif mode=="COVER":
                code=adv.leading_code(src)
                if code is None:raise ValueError("Kitap adının başında sayısal kod yok")
                n=prepend(src,find_cover(index,code),dest,stop)
                ok+=1;tell(f"Kapak eklendi · {src.name} · {n}")
            else:
                n=split_one(src,stop,tell);ok+=1;tell(f"Bölündü · {src.name} · {n} parça")
        except InterruptedError:break
        except Exception as e:bad+=1;tell(f"HATA · {src.name} · {e}")
    tell(("Durduruldu" if stop.exists() else "Bitti")+f" | {ok} işlendi | {skip} hazır | {bad} hata")
    return int(bool(bad))

def finish_course(src,dest,edits,cover,stop,options):
    dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True)
    lang=options.get("ocr_lang","tur+eng") if options.get("ocr") else None
    # A4/Q85 after the crop. Compose cover first in staging so QR parity and
    # numeric total describe the actual final book, not the pre-cover body.
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".alfa-") as td:
        td=Path(td);stage=td/dest.name;final=td/"ready.pdf"
        with pdf.PdfDocument(src) as doc:
            n=len(doc)
            if n!=len(edits):raise ValueError("Kırpma sayfa sayısı uyuşmuyor")
            c=Canvas(str(stage),pagesize=A4)
            adv.fit(c,cover_image(cover),*A4,85);c.showPage()
            for i,e in enumerate(edits):
                ready.guard(stop);im,_=adv.render(doc,i,300)
                im=adv.transformed(im,int(e.get("rotation",0)),e.get("crop",[0,0,1,1]))
                adv.fit(c,im,*A4,85,lang,stop);c.showPage();adv.notify(f"@{i+1}/{n}")
            c.save()
        state,total,_=ready.update_pdf(stage,final,ready.setup_links(),stop,lambda a,b:adv.notify(f"@{a}/{b}"),logo(),dedicated=True)
        ready.guard(stop)
        publish(stage if state=="unchanged" else final,dest)
        adv.notify(f"Kapak ve QR dahil: {total}")
