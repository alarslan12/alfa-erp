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
    def test_replace_cover_preserves_ocr_and_streams(self):
        import io,hashlib
        from reportlab.lib.utils import ImageReader
        from pypdf.generic import NameObject
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);targets=p/"books";covers=p/"covers";out=p/"out"
            targets.mkdir();covers.mkdir()
            src=targets/"100 Book.pdf";base=p/"raw.pdf"
            im=io.BytesIO();Image.new("RGB",(300,400),"silver").save(im,"JPEG",quality=65);im.seek(0)
            cv=Canvas(str(base),pagesize=(595,842))
            cv.drawString(40,700,"OLD COVER");cv.showPage()
            cv.drawImage(ImageReader(im),0,0,595,842)
            text=cv.beginText(40,700);text.setTextRenderMode(3);text.textLine("Hidden OCR searchable words");cv.drawText(text);cv.showPage();cv.save()
            w=PdfWriter(clone_from=base);w.add_metadata({"/Title":"Original OCR Book"});w.add_outline_item("Cover bookmark",0);w.add_outline_item("Body bookmark",1);w.write(src);w.close()
            book(covers/"100.pdf","NEW COVER")
            before=src.read_bytes()
            old=PdfReader(src);old_body=old.pages[1]
            old_image=next(iter(old_body["/Resources"]["/XObject"].values())).get_object()._data
            old_content=old_body.get_contents().get_data()
            self.assertEqual(c.run("COVER_REPLACE",[covers,targets],out,p/"stop",lambda *_:None),0)
            self.assertEqual(src.read_bytes(),before)
            new=PdfReader(out/src.name)
            self.assertEqual(len(new.pages),2)
            self.assertIn("NEW COVER",new.pages[0].extract_text())
            self.assertNotIn("OLD COVER",new.pages[0].extract_text())
            self.assertIn("Hidden OCR searchable words",new.pages[1].extract_text())
            self.assertEqual(new.pages[1].get_contents().get_data(),old_content)
            self.assertEqual(next(iter(new.pages[1]["/Resources"]["/XObject"].values())).get_object()._data,old_image)
            self.assertEqual(new.metadata.title,"Original OCR Book")
            self.assertEqual([new.get_destination_page_number(item) for item in new.outline],[0,1])

    def test_replace_inplace_png_and_unmatched(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);targets=p/"books";covers=p/"covers";targets.mkdir();covers.mkdir()
            src=targets/"007 Book.pdf";cv=Canvas(str(src),pagesize=(595,842))
            cv.drawString(40,700,"Old cover");cv.showPage();cv.drawString(40,700,"Interior");cv.showPage();cv.save()
            Image.new("RGB",(200,300),"red").save(covers/"7.png")
            unmatched=targets/"8 No match.pdf";book(unmatched);before=unmatched.read_bytes()
            self.assertEqual(c.run("COVER_REPLACE_INPLACE",[covers,targets],targets,p/"stop",lambda *_:None),0)
            new=PdfReader(src)
            self.assertEqual(len(new.pages),2)
            self.assertNotIn("Old cover",new.pages[0].extract_text())
            self.assertIn("Interior",new.pages[1].extract_text())
            self.assertEqual(unmatched.read_bytes(),before)
            self.assertEqual(len(list(targets.iterdir())),2)
            # Duplicate numeric cover: do not touch the original.
            Image.new("RGB",(200,300),"blue").save(covers/"007.jpg")
            original=src.read_bytes()
            self.assertEqual(c.run("COVER_REPLACE_INPLACE",[covers,targets],targets,p/"stop",lambda *_:None),1)
            self.assertEqual(src.read_bytes(),original)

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
    def test_ready_persistent_target(self):
        import json,os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);src=p/"OCR";out=p/"PRINT";src.mkdir();out.mkdir()
            old=src/"100 Book.pdf";book(old,"Original")
            existing=out/"100 Previous name.pdf"
            r.update_pdf(old,existing,r.setup_links(),a4=True)  # legacy prepared, no source provenance
            before=existing.read_bytes();mtime=existing.stat().st_mtime_ns
            new=src/"101 New.pdf";book(new,"New original")
            original=new.read_bytes()
            extra=out/"999 Unrelated.pdf";book(extra);extra_data=extra.read_bytes()
            self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            dest=out/new.name;prepared=dest.read_bytes();prepared_mtime=dest.stat().st_mtime_ns
            self.assertEqual(existing.read_bytes(),before)
            self.assertEqual(existing.stat().st_mtime_ns,mtime)
            self.assertEqual(new.read_bytes(),original)
            self.assertEqual(extra.read_bytes(),extra_data)
            self.assertEqual(json.loads(str(PdfReader(dest).root_object[r.MARK]))["source"]["size"],len(original))
            with patch("print_ready.update_pdf",side_effect=AssertionError("ready books must not be rewritten")):
                self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            self.assertEqual(dest.read_bytes(),prepared);self.assertEqual(dest.stat().st_mtime_ns,prepared_mtime)
            # A genuinely edited OCR source refreshes only its own print cache.
            book(new,"Updated OCR source");updated=new.read_bytes()
            self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            self.assertNotEqual(dest.read_bytes(),prepared)
            self.assertEqual(new.read_bytes(),updated)
            self.assertEqual(existing.stat().st_mtime_ns,mtime)
            self.assertTrue(r.audit_prepared(dest,r.setup_links())[0])
            # An invalid existing target is repaired from the original.
            dest.write_bytes(b"not a PDF")
            self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            self.assertTrue(r.audit_prepared(dest,r.setup_links())[0])
            self.assertEqual(sorted(x.name for x in out.iterdir()),["100 Previous name.pdf","101 New.pdf","999 Unrelated.pdf"])
            self.assertEqual(c.run("READY",[src],src,p/"stop",lambda *_:None),1)
            self.assertEqual(new.read_bytes(),updated)

    def test_ready_verified_cache_and_legacy_revision(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);s=p/"src";o=p/"dst";s.mkdir();o.mkdir()
            src=s/"222 Book.pdf";dst=o/src.name;book(src,"Before")
            r.update_pdf(src,dst,r.setup_links(),a4=True)
            cache=p/"cache.json";old=dst.read_bytes()
            self.assertEqual(c.sync_ready([s],o,p/"stop",lambda *_:None,cache),0)
            self.assertTrue(cache.exists());self.assertEqual(dst.read_bytes(),old)
            with patch("print_ready.audit_prepared",side_effect=AssertionError("cached audit")),patch("print_ready.update_pdf",side_effect=AssertionError("cached update")):
                self.assertEqual(c.sync_ready([s],o,p/"stop",lambda *_:None,cache),0)
            book(src,"After");self.assertEqual(c.sync_ready([s],o,p/"stop",lambda *_:None,cache),0)
            self.assertNotEqual(dst.read_bytes(),old)
            self.assertTrue(r.audit_prepared(dst,r.setup_links())[0])
            self.assertEqual(list(o.iterdir()),[dst])

    def test_manual_jpeg_preservation_and_partial_target(self):
        import io
        from PIL import ImageDraw
        from reportlab.lib.utils import ImageReader
        from unittest.mock import patch
        def manual(path,sizes):
            cv=Canvas(str(path))
            for wh in sizes:
                im=Image.new("RGB",(600,800),"white");ImageDraw.Draw(im).rectangle((60,60,500,250),fill="black")
                b=io.BytesIO();im.save(b,"JPEG",quality=60,subsampling=2);b.seek(0)
                cv.setPageSize(wh);cv.drawImage(ImageReader(b),0,0,*wh);cv.showPage()
            cv.save()
        def images(path,i):
            pg=PdfReader(path).pages[i]
            return [x.get_object()._data for x in pg["/Resources"]["/XObject"].values() if x.get_object().get("/Subtype")=="/Image"]
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);src=p/"OCR";out=p/"PRINT";src.mkdir();out.mkdir()
            a=src/"100 Book.pdf";manual(a,[(420,595),(595.28,841.89)])
            b=out/a.name;before=[images(a,i) for i in range(2)]
            self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            self.assertEqual([images(b,i) for i in range(2)],before)
            self.assertTrue(r.audit_prepared(b,r.setup_links())[0])
            self.assertEqual(len(PdfReader(b).pages),2)
            old=b.read_bytes()
            with patch("print_ready.update_pdf",side_effect=AssertionError("manual JPEG already ready")):
                self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            self.assertEqual(b.read_bytes(),old)
            # Existing manually compressed target must be repaired, not replaced by OCR source.
            s=src/"101 Other.pdf";book(s,"OCR original")
            t=out/s.name;manual(t,[(420,595)]);data=images(t,0)
            self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            self.assertEqual(images(t,0),data)
            self.assertTrue(r.audit_prepared(t,r.setup_links())[0])
            self.assertTrue(all(abs(float(pg.mediabox.width)-595.28)<1 for pg in PdfReader(t).pages))
            old=t.read_bytes();book(s,"Edited OCR master")
            self.assertEqual(c.run("READY",[src],out,p/"stop",lambda *_:None),0)
            self.assertEqual(t.read_bytes(),old)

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
