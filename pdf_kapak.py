"""Local PDF first-page cover cache; never uploads PDFs or JPEGs to Firebase.

Reuse the already-supported PdfKutuphane code matcher. A fingerprint of each
source PDF (path/size/mtime) skips unchanged pages, retaining manually imported
JPEG covers as higher-priority overrides. Runs in a QThread from Settings.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QImage, QPainter, QTransform
from PySide6.QtPdf import QPdfDocument

from pdf_kitap import PdfKutuphane, affected_books

CACHE_VERSION=3
MAX_PDFS=4000
MAX_SOURCE_BYTES=850*1024*1024


def _atomic_json(destination,content):
    destination.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix=".alfa_cover_",suffix=".tmp",dir=destination.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            json.dump(content,out,ensure_ascii=False,indent=2)
        os.replace(temp,destination)
    finally:
        if os.path.exists(temp):os.unlink(temp)


def render_first_page(source,target):
    """Render using the official QtPdf module; original source is read-only."""
    pdf=QPdfDocument()
    try:
        pdf.load(str(source))
        if pdf.pageCount()<1:
            raise ValueError("PDF ilk sayfası okunamıyor (şifreli/bozuk olabilir)")
        points=pdf.pagePointSize(0)
        width=max(1,float(points.width()))
        height=max(1,float(points.height()))
        # Preserve page aspect ratio, and bound memory/thumbnail size.
        landscape=width>height
        # Size for the FINAL upright picture (rotated dimensions swapped).
        fit_w,fit_h=(height,width) if landscape else (width,height)
        factor=min(480/fit_w,690/fit_h)
        size=QSize(max(1,int(width*factor)),max(1,int(height*factor)))
        picture=pdf.render(0,size)
        if picture.isNull():
            raise ValueError("PDF kapağı oluşturulamadı")
        if landscape:
            # A landscape first page is physically a rotated portrait cover.
            # Correct orientation is +90 degrees (opposite of old 270/-90).
            # Never crop or stretch the content.
            picture=picture.transformed(
                QTransform().rotate(90),
                Qt.TransformationMode.SmoothTransformation)
            size=picture.size()
        # PDFium page backgrounds can be transparent; JPEG lacks alpha.
        # Paint on white before encoding or text-only covers become black.
        opaque=QImage(size,QImage.Format.Format_RGB32)
        opaque.fill(Qt.GlobalColor.white)
        painter=QPainter(opaque)
        try:painter.drawImage(0,0,picture)
        finally:painter.end()
        target.parent.mkdir(parents=True,exist_ok=True)
        fd,temp=tempfile.mkstemp(prefix=".alfa_pdf_",suffix=".tmp",dir=target.parent)
        os.close(fd)
        try:
            if not opaque.save(temp,"JPEG",83):
                raise OSError("JPEG kapağı diske kaydedilemedi")
            os.replace(temp,target)
        finally:
            if os.path.exists(temp):os.unlink(temp)
    finally:
        pdf.close()


def _load_dict(path):
    try:
        value=json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value,dict) else {}
    except (OSError,ValueError):
        return {}


def _stamp(path):
    try:
        stat=path.stat()
        return [stat.st_size,stat.st_mtime_ns] if stat.st_size else None
    except OSError:
        return None


def refresh_pdf_covers(data_dir,book_codes,progress=None,*,library=None,force=False):
    """Retry misses, retaining healthy matches across catalog and app restarts."""
    from widgets import IMAGE_SUFFIXES,normal
    data_dir=Path(data_dir)
    pdf=library or PdfKutuphane(data_dir)
    root=pdf.folder
    if not root or not root.is_dir():
        return {"matched":0,"created":0,"unchanged":0,"manual":0,
                "missing":len(book_codes),"errors":0,"message":"PDF klasörü seçilmedi"}
    manual=data_dir/"kapaklar"
    folder=manual/"pdf_otomatik"
    folder.mkdir(parents=True,exist_ok=True)
    manifest=folder/"alfa_pdf_kapak_onbellek.json"
    saved=_load_dict(manifest)
    if saved.get("version")!=CACHE_VERSION:
        saved={}
    entries=saved.get("entries",{})
    previous=saved.get("books",{})
    if not isinstance(entries,dict):entries={}
    if not isinstance(previous,dict):previous={}
    titles,ready={},{}
    for book in book_codes:
        row=book if isinstance(book,dict) else {"kod":book}
        code=str(row.get("kod") or row.get("code") or "")
        if code.isdecimal():
            code=str(int(code))
            titles[code]=str(row.get("isim") or row.get("name") or "")
            ready[code]=bool(row.get("sayfa") or row.get("page_count"))
    if len(titles)>MAX_PDFS:
        raise ValueError("PDF kapak taraması güvenlik sınırını aşıyor")
    files={str(f.relative_to(root)):f for f in pdf.inventory(force=force)}
    old_paths=saved.get("paths")
    same_root=(str(root)==saved.get("source_folder") and isinstance(old_paths,list)
               and all(isinstance(p,str) for p in old_paths))
    changed=set(files).symmetric_difference(old_paths) if same_root else set()
    affected=affected_books(changed,titles) if same_root else set(titles)
    with os.scandir(manual) as rows:
        manual_files={normal(Path(f.name).stem):Path(f.path) for f in rows
                      if f.name.lower().endswith(IMAGE_SUFFIXES) and f.is_file()}
    stats=dict(matched=0,created=0,unchanged=0,manual=0,missing=0,errors=0,
               pdf_found=len(files),checked=0,error_examples=[],changed_codes=[])
    matched=set()
    current=dict(entries)
    # A retired code may return after unrelated folder revisions.
    snapshots={k:dict(v,retry=True) for k,v in previous.items()
               if k not in titles and isinstance(v,dict)}
    for index,code in enumerate(sorted(titles,key=int),1):
        if progress:progress(index-1,len(titles))
        title=titles[code]
        old=previous.get(code)
        if not isinstance(old,dict):old={}
        target=folder/(code+".jpg")
        cover=_stamp(target)
        override=manual_files.get(code) or manual_files.get(normal(title))
        manual_stamp=[str(override),_stamp(override)] if override else None
        if manual_stamp and not manual_stamp[1]:manual_stamp=None
        prior_path=old.get('path')
        src=files.get(prior_path) if isinstance(prior_path,str) else None
        stale=(code in affected or old.get('title')!=title or
               old.get('ready')!=ready[code] or old.get('retry') or not src)
        state=dict(title=title,ready=ready[code],manual=manual_stamp,cover=cover,
                   auto_title=old.get('auto_title'),retry=True)
        snapshots[code]=state
        try:
            if stale:
                stats['checked']+=1
                if not pdf._scanned:pdf.index_files()
                src=pdf.find(code,title=title)
            if not src:
                stats['missing']+=1
                continue
            rel=str(src.relative_to(root))
            state['path']=rel
            matched.add(rel)
            stats['matched']+=1
            if manual_stamp:
                stats['manual']+=1
                state['retry']=False
                continue
            stat=src.stat()
            signature=[str(root),rel,stat.st_size,stat.st_mtime_ns]
            if (entries.get(code)==signature and cover and old.get('auto_title',title)==title and
                    not old.get('retry') and
                    (old.get('cover')==cover or not old) and
                    (not (force or not old) or not QImage(str(target)).isNull())):
                stats['unchanged']+=1
            else:
                if stat.st_size>MAX_SOURCE_BYTES:
                    raise ValueError("PDF boyutu sınırı aşıldı")
                render_first_page(src,target)
                state['cover']=_stamp(target)
                current[code]=signature
                stats['created']+=1
            state.update(retry=False,auto_title=title)
        except (OSError,ValueError,RuntimeError) as exc:
            stats['errors']+=1
            if len(stats['error_examples'])<20:
                stats['error_examples'].append(f"#{code}: {str(exc)[:120]}")
        finally:
            if any(state.get(k)!=old.get(k) for k in ('cover','manual','auto_title','title')):
                stats['changed_codes'].append(code)
    if progress:progress(len(titles),len(titles))
    unmatched=[rel for rel in files if rel not in matched]
    stats['unmatched_pdf']=len(unmatched)
    stats['unmatched_pdf_examples']=unmatched[:30]
    # Keep last good signatures during a disconnected drive or failed render.
    updated=dict(version=CACHE_VERSION,entries=current,books=snapshots,
                 source_folder=str(root),paths=list(files))
    if updated!=saved and titles:
        _atomic_json(manifest,updated)
    report=data_dir/"alfa_pdf_eslestirme_raporu.json"
    diagnostic=dict(source_folder=str(root),summary=stats)
    try:
        if _load_dict(report)!=diagnostic:_atomic_json(report,diagnostic)
    except OSError:
        pass
    return stats
