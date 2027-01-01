"""Five-tool workflows; OCR sources preserved except explicit in-place cover edits."""
from pathlib import Path
import os, shutil, tempfile, re, hashlib, json
from contextlib import closing
import pypdfium2 as pdf
from pypdf import PdfReader, PdfWriter, PageObject, Transformation
from pypdf.generic import NameObject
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

def fingerprint(src,stop):
    signature=ready.file_signature(src);h=hashlib.sha256()
    with src.open("rb") as f:
        while True:
            ready.guard(stop);chunk=f.read(1024*1024)
            if not chunk:break
            h.update(chunk)
    if ready.file_signature(src)!=signature:raise ValueError("Kaynak değişti")
    return {"size":signature[0],"mtime_ns":signature[1],"sha256":h.hexdigest()}

def ready_one(src,dest,stop,tell,links=None,source_info=None,target_sig=None,repair_existing=False):
    if src.resolve()==dest.resolve():raise ValueError("Kaynak ve hedef aynı dosya")
    signature=ready.file_signature(src)
    if source_info is not None and signature!=(source_info["size"],source_info["mtime_ns"]):
        raise ValueError("Kaynak işlem sırasında değişti")
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".alfa-") as td:
        tmp=Path(td)/"ready.pdf"
        original=dest if repair_existing else src
        if repair_existing and ready.file_signature(dest)!=target_sig:raise ValueError("Hedef işlem sırasında değişti")
        state,n,changed=ready.update_pdf(original,tmp,links or ready.setup_links(),stop,lambda a,b:tell(f"@{a}/{b}"),logo(),a4=True,source_info=source_info,preserve_jpeg=True,notice=tell)
        if state=="unchanged":
            if repair_existing:return state,n,changed
            shutil.copy2(src,tmp)
        ready.guard(stop)
        if signature!=ready.file_signature(src):raise ValueError("Kaynak işlem sırasında değişti")
        if target_sig is None:publish(tmp,dest)
        else:
            if ready.file_signature(dest)!=target_sig:raise ValueError("Hedef işlem sırasında değişti")
            os.replace(tmp,dest)
    return state,n,changed

def book_key(path):
    code=adv.leading_code(path)
    return ("code",code) if code is not None else ("name",path.name.casefold())

def book_index(files):
    result={}
    for f in files:result.setdefault(book_key(f),[]).append(f)
    return result

def sync_ready(items,out,stop,tell,cache_path=None):
    """Source OCR archive stays untouched; target is a persistent print cache."""
    out=Path(out);files=sources(items)
    if not files:tell("PDF bulunamadı.");return 1
    if any((p if p.is_dir() else p.parent).resolve()==out.resolve() for p in map(Path,items)):
        tell("HATA · Kaynak ve hedef klasör farklı olmalı.");return 1
    out.mkdir(parents=True,exist_ok=True)
    target=book_index(sources([out]));source=book_index(files)
    links=ready.setup_links();links_id=ready.linkid(links);ok=skip=bad=0
    # Private application cache, never inside either library folder. A changed
    # target stat or QR links invalidate the entry and force a real PDF audit.
    cache_path=Path(cache_path) if cache_path else (ready.ROOT/"ready-sync-cache.json" if os.name=="nt" else None)
    cache={}
    if cache_path:
        try:
            data=json.loads(cache_path.read_text(encoding="utf-8"))
            if data.get("v")==1 and isinstance(data.get("entries"),dict):cache=data["entries"]
        except (OSError,ValueError,AttributeError):pass
    def remember(dest,sig,n,info):
        if cache_path:
            cache[str(dest.resolve()).casefold()]={"sig":list(sig),"links":links_id,"count":n,"source":info}
    try:
        for k,src in enumerate(files):
            if stop.exists():break
            tell(f"#{k}/{len(files)}  {src.name}")
            try:
                key=book_key(src);found=target.get(key,[])
                if len(source[key])!=1:raise ValueError("Kaynakta aynı kitap kodu birden fazla")
                if len(found)>1:raise ValueError("Hedefte aynı kitap kodu birden fazla")
                dest=found[0] if found else out/src.name
                if src.resolve()==dest.resolve():raise ValueError("Kaynak ve hedef aynı dosya")
                target_sig=ready.file_signature(dest) if found else None
                info=None;repair_existing=False
                if found:
                    entry=cache.get(str(dest.resolve()).casefold(),{})
                    if isinstance(entry,dict) and entry.get("sig")==list(target_sig) and entry.get("links")==links_id and isinstance(entry.get("count"),int) and entry["count"]>0:
                        valid,n,old=True,entry["count"],entry.get("source")
                    else:
                        try:valid,n,old=ready.audit_prepared(dest,links,stop,logo())
                        except InterruptedError:raise
                        except Exception:valid,n,old=False,0,None
                    if ready.file_signature(dest)!=target_sig:raise ValueError("Hedef denetim sırasında değişti")
                    if valid:
                        if not isinstance(old,dict) or not old.get("sha256"):
                            # No reliable historical provenance: honor user's request to
                            # keep the existing ready target. Remember today's source
                            # as baseline locally; do not alter the target PDF.
                            if cache_path:remember(dest,target_sig,n,fingerprint(src,stop))
                            skip+=1;tell(f"Zaten hazır · {dest.name} · {n} (eski hedef; başlangıç kabul edildi)");continue
                        st=ready.file_signature(src)
                        if (old.get("size"),old.get("mtime_ns"))==(st[0],st[1]):
                            remember(dest,target_sig,n,old)
                            skip+=1;tell(f"Zaten hazır · {dest.name} · {n}");continue
                        info=fingerprint(src,stop)
                        if old.get("sha256")==info["sha256"] or (target_sig[0]==info["size"] and fingerprint(dest,stop)["sha256"]==info["sha256"]):
                            remember(dest,target_sig,n,info)
                            skip+=1;tell(f"Zaten hazır · {dest.name} · {n}");continue
                        # Do not discard a separately compressed JPEG edition because
                        # its OCR master changed; only explicit target removal refreshes it.
                        if ready.manual_jpeg_book(dest,stop):
                            remember(dest,target_sig,n,info)
                            skip+=1;tell(f"JPEG hedef korundu · {dest.name} · kaynak değişmiş");continue
                        tell(f"Kaynak güncellenmiş · {src.name}")
                    elif n>0:
                        repair_existing=True
                        tell(f"Mevcut hedefin yalnız eksikleri tamamlanıyor · {dest.name}")
                if info is None:info=fingerprint(src,stop)
                _,n,_=ready_one(src,dest,stop,tell,links,info,target_sig,repair_existing)
                remember(dest,ready.file_signature(dest),n,info)
                ok+=1;tell(f"{'Yenilendi' if found else 'Aktarıldı'} · {dest.name} · {n}")
            except InterruptedError:break
            except Exception as e:bad+=1;tell(f"HATA · {src.name} · {e}")
    finally:
        if cache_path:
            try:
                with tempfile.TemporaryDirectory(dir=cache_path.parent,prefix=".alfa-cache-") as td:
                    tmp=Path(td)/"cache.json"
                    tmp.write_text(json.dumps({"v":1,"entries":cache},ensure_ascii=False,separators=(",",":")),encoding="utf-8")
                    os.replace(tmp,cache_path)
            except OSError:pass
    tell(("Durduruldu" if stop.exists() else "Bitti")+f" | {ok} aktarıldı/yenilendi | {skip} hazır | {bad} hata")
    return int(bool(bad))

def prepend(src,cover,dest,stop,replace=False,inplace=False):
    """Change only the cover page; clone source PDF streams, OCR and outline."""
    src,cover,dest=map(Path,(src,cover,dest))
    if src.resolve()==cover.resolve():raise ValueError("Kitap ve kapak aynı PDF")
    if inplace and src.resolve()!=dest.resolve():raise ValueError("Yerinde güncelleme hedefi hatalı")
    if not inplace and dest.exists():raise FileExistsError("Hedef dosya mevcut")
    sig=ready.file_signature(src);cover_sig=ready.file_signature(cover)
    reader=PdfReader(src)
    if reader.is_encrypted:raise ValueError("Şifreli PDF")
    n=len(reader.pages)
    if not n:raise ValueError("Boş PDF")
    if replace and n<2:raise ValueError("Tek sayfalık PDF: iç sayfa yok; güvenlik için atlandı")
    with pdf.PdfDocument(src) as doc:
        with closing(doc[0]) as first:w,h=first.get_size()
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".alfa-") as td:
        td=Path(td);tmp=td/"out.pdf"
        if cover.suffix.lower()==".pdf":
            cr=PdfReader(cover)
            if cr.is_encrypted or len(cr.pages)!=1:raise ValueError("Kapak PDF tek sayfa ve şifresiz olmalı")
            p=cr.pages[0];p.transfer_rotation_to_content()
            box=p.cropbox;pw,ph=float(box.width),float(box.height)
            scale=min(w/pw,h/ph);target=PageObject.create_blank_page(width=w,height=h)
            t=Transformation().translate(-float(box.left),-float(box.bottom)).scale(scale).translate((w-pw*scale)/2,(h-ph*scale)/2)
            target.merge_transformed_page(p,t)
        else:
            cp=td/"cover.pdf";c=Canvas(str(cp),pagesize=(w,h));adv.fit(c,cover_image(cover),w,h,95);c.showPage();c.save()
            cr=PdfReader(cp);target=cr.pages[0]
        ready.guard(stop)
        writer=PdfWriter(clone_from=reader)
        if replace:
            # Keep the original first page's reference (bookmarks/links to page one).
            # Clone the new cover's resources into the writer, replace its dictionary,
            # and detach the temporary tail page. Never render any interior page.
            added=writer.add_page(target)
            first=writer.pages[0];parent=first.raw_get("/Parent")
            first.clear()
            first.update({key:added.raw_get(key) for key in added.keys() if key!="/Parent"})
            first[NameObject("/Parent")]=parent
            writer.remove_page(len(writer.pages)-1,clean=True)
            # Drop the obsolete cover stream where it is no longer referenced.
            writer.compress_identical_objects(remove_duplicates=False,remove_unreferenced=True)
        else:
            writer.insert_page(target,0)
        ready.guard(stop)
        with tmp.open("wb") as f:writer.write(f)
        writer.close();cr.close();reader.close()
        expected=n if replace else n+1
        with pdf.PdfDocument(tmp) as check:
            if len(check)!=expected:raise ValueError("Kapak sayfa sayısı yanlış")
            # Verify the new cover page can actually render before publishing.
            with closing(check[0]) as first:
                bm=first.render(scale=.25);bm.close()
        ready.guard(stop)
        if sig!=ready.file_signature(src) or cover_sig!=ready.file_signature(cover):raise ValueError("Kitap veya kapak işlem sırasında değişti")
        if inplace:os.replace(tmp,dest)
        else:publish(tmp,dest)
    return expected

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
    if mode=="READY":return sync_ready(items,out,stop,tell)
    out=Path(out);is_cover=mode.startswith("COVER");replace="REPLACE" in mode;inplace="INPLACE" in mode
    index=cover_index(items[0]) if is_cover else {}
    files=sources(items[1:] if is_cover else items)
    if not files:tell("PDF bulunamadı.");return 1
    if mode!="SPLIT" and not inplace:out.mkdir(parents=True,exist_ok=True)
    ok=skip=bad=0
    for k,src in enumerate(files):
        if stop.exists():break
        tell(f"#{k}/{len(files)}  {src.name}")
        try:
            dest=out/src.name
            if is_cover:
                code=adv.leading_code(src)
                if code is None:raise ValueError("Kitap adının başında sayısal kod yok")
                if not index.get(code):
                    skip+=1;tell(f"Atlandı · Kapak yok · {src.name}");continue
                n=prepend(src,find_cover(index,code),src if inplace else dest,stop,replace=replace,inplace=inplace)
                ok+=1;tell(f"Kapak {'değiştirildi' if replace else 'eklendi'} · {src.name} · {n}")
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
