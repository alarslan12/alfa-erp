from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,io,json,unittest
from unittest.mock import patch
from PIL import Image
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader,PdfWriter
from pypdf.generic import NameObject,TextStringObject
from pypdfium2 import PdfDocument
import print_ready as p
import scan,stamp,work
LINKS=("https://wa.me/message/EXAMPLETEST","https://t.me/example_print")

def hashfile(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def book(path,n,blank=False):
    c=Canvas(str(path),pagesize=A4)
    for i in range(n):
        if not(blank and i==n-1):c.drawString(70,450,f"ORIGINAL CONTENT {i+1}")
        c.showPage()
    c.save()
def legacy(src,dest,links,compact=False,flatten=False):
    r=PdfReader(src);w=PdfWriter();w.append(str(src))
    a,b=(float(A4[0])/scan.MM,float(A4[1])/scan.MM)
    if compact:
        box=next(scan.candidates(a,b))
        # Ensure the source body is outside stamp candidate area.
        w.pages[-1].merge_page(PdfReader(io.BytesIO(p.design(a,b,"space",stamp.idof(dest.name),links,box))).pages[0])
    else:w.add_page(PdfReader(io.BytesIO(p.design(a,b,"end",stamp.idof(dest.name),links))).pages[0])
    w.root_object[NameObject("/ALFASon")]=TextStringObject("ALFA-1")
    w.write(str(dest));w.close()

class PrintReadyTests(unittest.TestCase):
    @patch("print_ready.setup_links",return_value=LINKS)
    def test_batch_and_skip(self,_mock):
        with TemporaryDirectory() as d:
            root=Path(d); stop=root/"stop"; source=root/"100 book.pdf";book(source,1)
            original=hashfile(source)
            self.assertEqual(p.run([root],root/"ALFA_Cikti"/"READY",stop,lambda *_:None),0)
            reader=PdfReader(source);self.assertEqual(len(reader.pages),2)
            meta=json.loads(str(reader.root_object[p.MARK]));self.assertEqual(meta["count"],2)
            done_hash=hashfile(source);mtime=source.stat().st_mtime_ns
            self.assertEqual(p.run([root],root/"ALFA_Cikti"/"READY",stop,lambda *_:None),0)
            self.assertEqual(hashfile(source),done_hash);self.assertEqual(source.stat().st_mtime_ns,mtime)
            backups=list((root/"ALFA_YEDEK").rglob("*.pdf"))
            self.assertEqual(len(backups),1);self.assertEqual(hashfile(backups[0]),original)
            self.assertEqual(p.update_pdf(source,root/"unused.pdf",LINKS),("unchanged",2,0))
            self.assertFalse((root/"unused.pdf").exists())

    def test_legacy_variants(self):
        with TemporaryDirectory() as d:
            root=Path(d);links=LINKS;one=root/"base.pdf";book(one,1)
            even=root/"even.pdf";book(even,2)
            for compact in (False,True):
                name="102 compact.pdf" if compact else "101 full.pdf"
                old=root/name;legacy(even if compact else one,old,links,compact)
                # flatten legacy QR via the real old Q85 motor; it retains ALFA-1 metadata
                td=root/("flat"+str(compact));td.mkdir()
                flat=td/name;work.convert(old,flat,"Q85")
                # update does not touch the first Q85 image, only the old QR page.
                with PdfDocument(flat) as doc:
                    pg=doc[0];before=p.q85_page(pg);pg.close()
                self.assertTrue(before)
                final=root/("updated"+name)
                state,n,changed=p.update_pdf(flat,final,links)
                self.assertEqual((state,n,changed),("changed",2,1))
                with PdfDocument(final) as doc:
                    pg=doc[0];self.assertEqual(p.q85_page(pg),before);pg.close()
                self.assertEqual(p.update_pdf(final,root/"unused.pdf",links),("unchanged",2,0))

    def test_blank_and_wrong_link(self):
        with TemporaryDirectory() as d:
            root=Path(d);links=LINKS
            s=root/"103 blank.pdf";book(s,2,True)
            out=root/"ready.pdf";self.assertEqual(p.update_pdf(s,out,links)[1],2)
            # Current valid metadata with outdated links must be revised without append.
            new=("https://wa.me/message/OTHER123","https://t.me/example_print")
            out2=root/"new.pdf";self.assertEqual(p.update_pdf(out,out2,new),("changed",2,1))
            self.assertEqual(p.update_pdf(out2,root/"unused.pdf",new),("unchanged",2,0))

    def test_odd_legacy(self):
        with TemporaryDirectory() as d:
            root=Path(d);links=LINKS;base=root/"base.pdf";book(base,2)
            old=root/"104 old.pdf";legacy(base,old,links,False)
            final=root/"104 ready.pdf";self.assertEqual(p.update_pdf(old,final,links)[1],4)
            self.assertEqual(p.update_pdf(final,root/"unused.pdf",links),("unchanged",4,0))

    def test_a4_mixed_and_bypass(self):
        with TemporaryDirectory() as d:
            root=Path(d);src=root/"200 mixed.pdf";out=root/"ready.pdf"
            c=Canvas(str(src),pagesize=A4)
            c.drawString(70,450,"A4 BODY");c.showPage()
            for wh in ((420,595),(800,500)):
                c.setPageSize(wh);c.setFillColorRGB(0,0,0);c.rect(10,10,wh[0]-20,wh[1]-20,fill=1)
                c.showPage()
            c.save()
            flat=root/"200 flat.pdf";work.convert(src,flat,"Q85")
            with PdfDocument(flat) as doc:
                with p.closing(doc[0]) as pg:before=p.q85_page(pg)
            original=hashfile(flat)
            self.assertEqual(p.update_pdf(flat,out,LINKS,a4=True)[1],4)
            self.assertEqual(hashfile(flat),original)
            reader=PdfReader(out)
            with PdfDocument(out) as doc:
                for i in range(len(doc)):
                    with p.closing(doc[i]) as pg:
                        self.assertTrue(p.is_a4(pg,reader.pages[i]))
                        self.assertTrue(p.q85_page(pg))
                        if i==0:self.assertEqual(p.q85_page(pg),before)
                        if i==2:
                            im=p.print_image(pg,72)
                            self.assertGreater(im.getpixel((im.width//2,5))[0],240)
                            self.assertLess(im.getpixel((im.width//2,im.height//2))[0],20)
            self.assertEqual(p.update_pdf(out,root/"unused.pdf",LINKS,a4=True),("unchanged",4,0))

    def test_a4_existing_dedicated_and_compact_qr(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            # Old non-A4 PDF with a verified dedicated or embedded QR.
            for compact in (False,True):
                src=root/f"201 {compact}.pdf";old=root/f"202 {compact}.pdf";out=root/f"203 {compact}.pdf"
                c=Canvas(str(src),pagesize=(720,960))
                for i in range(2 if compact else 1):
                    c.drawString(70,450,"BODY");c.showPage()
                c.save()
                state,n,_=p.update_pdf(src,old,LINKS)
                meta=json.loads(str(PdfReader(old).root_object[p.MARK]))
                self.assertEqual(meta["kind"],"space" if compact else "end")
                self.assertEqual(n,2)
                state,n,_=p.update_pdf(old,out,LINKS,a4=True)
                self.assertEqual((state,n),("changed",4 if compact else 2))
                self.assertEqual(p.update_pdf(out,root/"unused.pdf",LINKS,a4=True),("unchanged",n,0))
                rr=PdfReader(out)
                self.assertTrue(all(abs(float(pg.mediabox.width)-A4[0])<1 for pg in rr.pages))
                self.assertTrue(all(abs(float(pg.mediabox.height)-A4[1])<1 for pg in rr.pages))

    def test_unverified_marker(self):
        with TemporaryDirectory() as d:
            root=Path(d);src=root/"100 ambiguous.pdf";book(src,2)
            w=PdfWriter();w.append(str(src));w.root_object[NameObject("/ALFASon")]=TextStringObject("ALFA-1")
            marked=root/"marked.pdf";w.write(str(marked));w.close()
            with self.assertRaises(p.ReviewRequired):p.update_pdf(marked,root/"out.pdf",LINKS)
            self.assertFalse((root/"out.pdf").exists())

if __name__=="__main__":unittest.main()
