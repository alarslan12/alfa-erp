from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image,ImageDraw,ImageFont,ImageStat
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader
from pypdfium2 import PdfDocument
import advanced as a
import scan_enhance as s
import ocr_engine as o

def font_path():
    for p in [Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),Path("C:/Windows/Fonts/segoeui.ttf")]:
        if p.is_file():return str(p)
    raise RuntimeError("Test fontu yok")

class EnhanceTests(unittest.TestCase):
    def test_mild_profile(self):
        im=Image.new("RGB",(700,500),(230,230,230))
        d=ImageDraw.Draw(im);d.rectangle((40,40,600,60),fill=(130,130,130))
        d.rectangle((40,100,600,110),fill=(25,135,230))
        d.point((650,400),fill=(195,195,195))
        out=s.smart_text(s.clean_scan(im,1),1)
        self.assertGreater(out.getpixel((400,300))[0],im.getpixel((400,300))[0])
        self.assertLess(out.getpixel((50,50))[0],130)
        self.assertGreater(out.getpixel((50,50))[0],80) # no harsh binary black
        self.assertEqual(out.getpixel((80,105)),im.getpixel((80,105)))
        self.assertGreater(out.getpixel((650,400))[0],195)
        self.assertEqual(out.size,im.size)

    def test_contours_and_hole(self):
        mask=Image.new("L",(100,100));d=ImageDraw.Draw(mask)
        d.rectangle((10,10,80,80),255);d.rectangle((30,30,60,60),0)
        self.assertEqual(len(a.contours(mask)),2)
        self.assertIsNone(a.contours(mask,limit=1))

    def test_improved_ocr_pdf(self):
        try:o.check("eng")
        except RuntimeError as e:self.skipTest(str(e))
        with TemporaryDirectory() as td:
            root=Path(td);src=root/"src.pdf";opt=root/"opt.pdf"
            c=Canvas(str(src),pagesize=(360,240));c.setFont("Helvetica",22)
            c.drawString(20,185,"ALFA COPY CENTER");c.drawString(20,130,"Searchable document")
            c.setFillColorRGB(0.1,.65,.9);c.rect(20,30,120,30,fill=1,stroke=0);c.showPage();c.save()
            conf={"dpi":300,"smart":True,"smart_strength":1,"scan_clean":True,"clean_strength":1,
                  "ocr":True,"ocr_lang":"eng","vector":True,"ocr_guided":True,"deskew":True}
            a.make_optimized(src,opt,conf)
            p=PdfReader(opt).pages[0]
            txt=p.extract_text()
            self.assertIn("ALFA",txt);self.assertIn("CENTER",txt)
            self.assertIn(b" m",p.get_contents().get_data()) # traced vector outlines
            cover=root/"cover.png";Image.new("RGB",(100,150),"white").save(cover)
            prepared=root/"q85.pdf";a.make_optimized(src,prepared,conf,full=True)
            done=root/"done.pdf";a.finish(prepared,done,[{"rotation":0,"crop":[0,0,1,1]}],True,cover,options=conf)
            pages=PdfReader(done).pages
            self.assertEqual(len(pages),2);self.assertIn("ALFA",pages[1].extract_text())
            self.assertIn("CENTER",pages[1].extract_text())
            # Actual rendered colors remain unchanged for diagrams and hidden text does not overlay visibly.
            with PdfDocument(opt) as doc:
                page=doc[0];b=page.render(scale=1);im=b.to_pil().convert("RGB");b.close();page.close()
                r,g,blue=im.getpixel((70,195));self.assertGreater(blue,180);self.assertGreater(g,120);self.assertLess(r,65)
            self.assertEqual(len(PdfReader(src).pages),1)

if __name__=="__main__":unittest.main()
