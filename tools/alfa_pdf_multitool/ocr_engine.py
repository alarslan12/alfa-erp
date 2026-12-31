"""Tesseract local OCR adapter. Explicit installation/language checks, no data uploads."""
from pathlib import Path
import csv, io, os, re, shutil, subprocess
from PIL import Image, ImageDraw
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parent

def executable():
    paths=[os.getenv("ALFA_TESSERACT"),shutil.which("tesseract"),
           ROOT/"ocr"/"tesseract.exe",
           Path(os.getenv("ProgramFiles","C:/Program Files"))/"Tesseract-OCR"/"tesseract.exe",
           Path(os.getenv("LOCALAPPDATA",""))/"Programs"/"Tesseract-OCR"/"tesseract.exe"]
    for p in paths:
        if p and Path(p).is_file():return str(p)
    raise RuntimeError("Tesseract 5 bulunamadı. OCR_KUR.cmd dosyasını bir kez çalıştırın.")

def tessdata():
    for path in [os.getenv("ALFA_TESSDATA"), ROOT/"ocr"/"tessdata",
                 Path(os.getenv("LOCALAPPDATA",""))/"ALFA_PDF_MultiTool"/"ocr"/"tessdata"]:
        if path and Path(path).is_dir() and list(Path(path).glob("*.traineddata")):
            return ["--tessdata-dir",str(path)]
    return []

def run(args, data=None, stop=None, timeout=120):
    from time import monotonic
    env=os.environ.copy();env.setdefault("OMP_THREAD_LIMIT","2")
    cmd=[executable(),*args[:2],*tessdata(),*args[2:]]
    flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,creationflags=flags)
    start=monotonic()
    try:
        while True:
            if stop and Path(stop).exists():raise InterruptedError("OCR iptal edildi")
            if monotonic()-start>timeout:raise TimeoutError("OCR sayfa zaman aşımı")
            try:
                out,err=p.communicate(input=data,timeout=.4)
                return p.returncode,out.decode("utf-8",errors="replace"),err.decode("utf-8",errors="replace")
            except subprocess.TimeoutExpired:
                data=None
    finally:
        if p.poll() is None:p.kill();p.communicate()

def check(language="tur+eng"):
    if language not in ("tur","tur+eng","eng"):raise ValueError("Geçersiz OCR dili")
    code,out,err=run(["--list-langs"])
    if code!=0:raise RuntimeError("OCR dil listesi okunamadı: "+err.strip())
    available=set(out.splitlines()[1:])
    missing=set(language.split("+"))-available
    if missing:raise RuntimeError("OCR dil paketi eksik: "+", ".join(sorted(missing))+". OCR_KUR.cmd çalıştırın.")
    return available

def png(im):
    b=io.BytesIO();im.save(b,"PNG");return b.getvalue()

def orient(im,stop=None,dpi=300):
    """Apply OCR OSD rotation only on credible evidence. Failure is non-destructive."""
    thumb=im.copy();thumb.thumbnail((2000,2000))
    code,out,err=run(["stdin","stdout","--dpi",str(dpi),"--psm","0","-l","osd"],png(thumb),stop)
    if code!=0:return im,0
    angle=re.search(r"Rotate:\s*(\d+)",out); confidence=re.search(r"Orientation confidence:\s*([\d.]+)",out)
    if angle and confidence and float(confidence[1])>=9:
        r=int(angle[1])
        if r in (90,180,270):return im.rotate(-r,expand=True),r
    return im,0

def recognize(im,language="tur+eng",stop=None,dpi=300):
    # TSV explicitly writes word coordinates; no OCR substitutions in the visible original.
    code,out,err=run(["stdin","stdout","-l",language,"--dpi",str(dpi),"--psm","3","-c","tessedit_create_tsv=1"],png(im),stop)
    if code!=0:raise RuntimeError("OCR hatası: "+err.strip()[-400:])
    if not out.startswith("level\tpage_num\t"):raise RuntimeError("OCR TSV çıktısı geçersiz.")
    words=[]
    for row in csv.DictReader(io.StringIO(out),delimiter="\t"):
        try:
            txt=(row.get("text") or "").strip();conf=float(row["conf"])
            l,t,w,h=(int(row[k]) for k in ("left","top","width","height"))
            if txt and conf>=0 and w>0 and h>0:
                words.append((txt,conf,l,t,w,h))
        except (ValueError,KeyError,TypeError):continue
    return words

def word_mask(size,words):
    mask=Image.new("L",size);d=ImageDraw.Draw(mask)
    for _,conf,l,t,w,h in words:
        if conf<35:continue
        # Limit tracing to OCR word boxes, with narrow padding to protect glyph edges.
        pad=max(1,round(h*.07))
        d.rectangle((max(0,l-pad),max(0,t-pad),min(size[0]-1,l+w+pad),min(size[1]-1,t+h+pad)),fill=255)
    return mask

def register_font():
    name="AlfaOCRText"
    if name in pdfmetrics.getRegisteredFontNames():return name
    windir=Path(os.getenv("WINDIR","C:/Windows"))
    candidates=[windir/"Fonts"/"segoeui.ttf",windir/"Fonts"/"arial.ttf",
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    for p in candidates:
        if p.is_file():
            pdfmetrics.registerFont(TTFont(name,str(p)));return name
    raise RuntimeError("Unicode OCR metin katmanı için Segoe UI veya Arial bulunamadı.")

def overlay(canvas,words,image_size,x,y,w,h):
    """Render invisible Unicode text in recognized coordinates (search/select only)."""
    if not words:return
    font=register_font();sx=w/image_size[0];sy=h/image_size[1]
    for text,conf,left,top,ww,hh in words:
        if conf<20:continue
        size=max(1,hh*sy*.92);natural=pdfmetrics.stringWidth(text,font,size)
        if natural<=0:continue
        t=canvas.beginText();t.setTextRenderMode(3);t.setFont(font,size)
        t.setTextOrigin(x+left*sx,y+h-(top+hh)*sy+size*.12)
        t.setHorizScale(max(10,min(500,100*ww*sx/natural)))
        t.textOut(text+" ");canvas.drawText(t)
