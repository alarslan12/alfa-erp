from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import hashlib, json, unittest
from PIL import Image
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader
import pypdfium2 as pdf
import advanced as a

class AdvancedTests(unittest.TestCase):
    def test_pipeline(self):
        with TemporaryDirectory() as folder:
            root=Path(folder); src=root/"100 örnek.pdf"; covers=root/"KAPAKLAR";covers.mkdir()
            c=Canvas(str(src))
            for i in range(85):
                c.setPageSize((72,108) if i!=84 else (108,72));c.drawString(8,40,str(i+1));c.showPage()
            c.save(); original=hashlib.sha256(src.read_bytes()).digest()
            cover=covers/"100 kapak.png";Image.new("RGB",(200,300),"orange").save(cover)
            excel=root/"kitap.xlsx"
            # Minimal ordinary Excel sheet without requiring openpyxl on Windows.
            with ZipFile(excel,"w") as z:
                z.writestr("xl/worksheets/sheet1.xml",'''<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Sıra No</t></is></c><c r="B1" t="inlineStr"><is><t>Kitap Adı</t></is></c></row><row r="2"><c r="A2"><v>100</v></c><c r="B2" t="inlineStr"><is><t>DUSAK Konu ADÇ Radyoloji</t></is></c></row></sheetData></worksheet>''')
            match=a.match(src,excel,covers)
            self.assertEqual(match["name"],"100 DUSAK Konu ADÇ Radyoloji.pdf")
            self.assertEqual(a.chunks(85),[(0,84),(84,85)])
            opt=root/"opt.pdf"
            a.make_optimized(src,opt,{"dpi":300,"text":1,"vector":True,"portrait":True},full=True)
            with pdf.PdfDocument(opt) as d:
                self.assertEqual(len(d),85)
                for i in (0,84):
                    page=d[i];w,h=page.get_size();page.close();self.assertLess(w,h)
            a.preview(opt,84,root/"preview.png")
            with Image.open(root/"preview.png") as im:self.assertLess(im.width,im.height)
            # Full output validation on a smaller subset, including crop+rotation.
            from pypdf import PdfWriter
            writer=PdfWriter();writer.append(str(opt),pages=(0,2));sample=root/"sample.pdf";writer.write(str(sample));writer.close()
            dest=root/match["name"]
            edits=[{"rotation":0,"crop":[.05,.05,.95,.95]},{"rotation":90,"crop":[0,0,1,1]}]
            a.finish(sample,dest,edits,True,cover)
            pages=PdfReader(dest).pages
            self.assertEqual(len(pages),3)
            for p in pages:
                self.assertAlmostEqual(float(p.mediabox.width),A4[0],places=2)
                self.assertAlmostEqual(float(p.mediabox.height),A4[1],places=2)
            with pdf.PdfDocument(dest) as d:
                p=d[0];bmp=p.render(scale=.1);im=bmp.to_pil().convert("RGB");r,g,b=im.getpixel((im.width//2,im.height//2));bmp.close();p.close();self.assertGreater(r,200);self.assertLess(b,70)
            cropped=root/"crop.pdf"
            a.finish(src,cropped,[{"rotation":0,"crop":[.1,.1,.9,.9]} for _ in range(85)])
            cp=PdfReader(cropped).pages[0]
            self.assertAlmostEqual(float(cp.mediabox.width),72*.8,places=2)
            self.assertIn("1",cp.extract_text())
            self.assertEqual(hashlib.sha256(src.read_bytes()).digest(),original)
            with self.assertRaises(FileExistsError):a.finish(sample,dest,edits,True,cover)
            Image.new("RGB",(2,2)).save(covers/"100 ikinci.jpg")
            with self.assertRaises(ValueError):a.match(src,excel,covers)
            stop=root/"stop";stop.touch()
            with self.assertRaises(InterruptedError):a.make_optimized(src,root/"cancel.pdf",{},stop)
            self.assertFalse((root/"cancel.pdf").exists())
    def test_crop_and_color(self):
        im=Image.new("RGB",(100,100),(220,220,220)); im.putpixel((50,50),(120,120,120)); im.putpixel((70,70),(240,10,10))
        out=a.optimize(im,{"background":4,"text":4})
        self.assertEqual(out.getpixel((20,20)),(255,255,255));self.assertEqual(out.getpixel((50,50)),(0,0,0));self.assertEqual(out.getpixel((70,70)),(240,10,10))
        self.assertEqual(a.transformed(im,90,[.1,.2,.8,.9]).size,(70,70))
        with self.assertRaises(ValueError):a.transformed(im,0,[.9,0,.2,1])
    def test_deskew_blank(self):
        im=Image.new("RGB",(200,100),"white")
        self.assertEqual(a.correction(im).size,im.size)

if __name__=="__main__":unittest.main()
