import tempfile, unittest, shutil
from pathlib import Path
from pypdf import PdfReader,PdfWriter
from PIL import Image
from reportlab.pdfgen.canvas import Canvas
import course_tools as c
import advanced as a
import print_ready as r

def book(path, text="Sample"):
    cv=Canvas(str(path),pagesize=(595,842));cv.drawString(40,700,text);cv.save()

class Workflows(unittest.TestCase):
    def test_split(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/"100 Book.pdf";writer=PdfWriter()
            for i in range(85):writer.add_blank_page(595,842)
            with src.open("wb") as f:writer.write(f)
            data=src.read_bytes()
            self.assertEqual(c.split_one(src,root/"stop",lambda *_:None),2)
            self.assertEqual([len(PdfReader(f).pages) for f in sorted((root/"100 Book").glob("*.pdf"))],[84,1])
            self.assertEqual(src.read_bytes(),data)
            with self.assertRaises(FileExistsError):c.split_one(src,root/"stop",lambda *_:None)
    def test_cover(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);targets=p/"books";covers=p/"covers";out=p/"out"
            targets.mkdir();covers.mkdir()
            for n in (100,101):book(targets/f"{n} Book.pdf")
            book(covers/"100.pdf","Cover")
            Image.new("RGB",(200,300),"red").save(covers/"101.PNG")
            self.assertEqual(c.run("COVER",[covers,targets],out,p/"stop",lambda *_:None),0)
            self.assertEqual(len(PdfReader(out/"100 Book.pdf").pages),2)
            self.assertIn("Cover",PdfReader(out/"100 Book.pdf").pages[0].extract_text())
            self.assertEqual(len(PdfReader(out/"101 Book.pdf").pages),2)
            self.assertEqual(len(PdfReader(targets/"100 Book.pdf").pages),1)
    def test_ready_desktop(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);src=p/"100 Book.pdf";cv=Canvas(str(src),pagesize=(612,792));cv.drawString(40,700,"Letter sample");cv.showPage();cv.save();data=src.read_bytes()
            out=p/"ready";out2=p/"second"
            self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            self.assertEqual(c.run("READY",[out],out2,p/"stop",lambda *_:None),0)
            self.assertEqual(src.read_bytes(),data)
            self.assertTrue(all(abs(float(pg.mediabox.width)-595.28)<1 and abs(float(pg.mediabox.height)-841.89)<1 for pg in PdfReader(out/src.name).pages))
            self.assertEqual(list(out2.iterdir()),[out2/src.name])
            self.assertEqual((out/src.name).read_bytes(),(out2/src.name).read_bytes())
    def test_course(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);src=p/"101 Book.pdf";book(src);cover=p/"101.png"
            Image.new("RGB",(200,300),"red").save(cover)
            dest=p/"101 Final.pdf"
            c.finish_course(src,dest,[{"crop":[.01,.01,.99,.99]}],cover,p/"stop",{})
            reader=PdfReader(dest);n=len(reader.pages)
            self.assertEqual(n%2,0)
            self.assertEqual(r.update_pdf(dest,p/"again.pdf",r.setup_links())[0],"unchanged")
            self.assertFalse((p/"again.pdf").exists())
            self.assertTrue(all(abs(float(x.mediabox.width)-595.28)<1 for x in reader.pages))
    @unittest.skipUnless(shutil.which("tesseract"),"Tesseract unavailable")
    def test_course_ocr(self):
        with tempfile.TemporaryDirectory() as td:
            try:a.ocr.check("eng")
            except Exception:self.skipTest("English model unavailable")
            p=Path(td);src=p/"101 Sample.pdf";cover=p/"101.png"
            cv=Canvas(str(src));cv.setFont("Helvetica",22);cv.drawString(60,600,"Searchable sample document");cv.save()
            Image.new("RGB",(200,280),"white").save(cover)
            dest=p/"101 Result.pdf"
            c.finish_course(src,dest,[{"crop":[0,0,1,1]}],cover,p/"stop",{"ocr":True,"ocr_lang":"eng"})
            self.assertIn("Searchable",PdfReader(dest).pages[1].extract_text())
if __name__=="__main__":unittest.main()
