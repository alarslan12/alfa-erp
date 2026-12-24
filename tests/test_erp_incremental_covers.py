"""Local-only cover scans. Count real matching and rendering calls."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

from pdf_kapak import refresh_pdf_covers
from pdf_kitap import PdfKutuphane


class IncrementalCovers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.pdf=self.root/'pdfs'
        self.pdf.mkdir()
        self.lib=PdfKutuphane(self.root)
        self.lib.set_folder(self.pdf)
        self.target=self.root/'kapaklar'/'pdf_otomatik'
        self.books=[dict(kod=str(i),isim='Kitap adı '+str(i),sayfa=80) for i in (1,2,3)]
        self.db=SimpleNamespace(kitaplar=self.books,sepet_dosyasi=self.root/'cart.json',
                                siparis_dosyasi=self.root/'orders.json')
        renderer=patch('pdf_kapak.render_first_page',side_effect=self.render)
        self.draw=renderer.start()
        self.addCleanup(renderer.stop)

    @staticmethod
    def render(src,target):
        if src.read_bytes()==b'bad':raise ValueError('incomplete')
        from PySide6.QtGui import QImage
        image=QImage(8,12,QImage.Format.Format_RGB32)
        image.fill(0xff225588)
        if not image.save(str(target),'JPEG'):raise OSError('test jpeg')

    def run_scan(self,**kwargs):
        return refresh_pdf_covers(self.root,self.books,library=self.lib,**kwargs)

    def test_stable_catalog_reuses_directory_and_matching_after_restart(self):
        for i in range(1,4):(self.pdf/f'{i}.pdf').write_bytes(b'ok')
        self.assertEqual(self.run_scan()['created'],3)
        scandir=os.scandir
        def check_directory(path):
            self.assertNotEqual(Path(path),self.pdf)
            return scandir(path)
        with patch('os.scandir',side_effect=check_directory), \
                patch.object(self.lib,'find',side_effect=AssertionError('re-matched')):
            self.assertEqual(self.run_scan()['unchanged'],3)
        self.lib=PdfKutuphane(self.root)
        with patch.object(self.lib,'index_files',side_effect=AssertionError('index rebuilt')):
            self.assertEqual(self.run_scan()['checked'],0)
        self.assertEqual(self.draw.call_count,3)

    def test_missing_bad_and_newly_paginated_only(self):
        self.books.append(dict(kod='4',isim='Dört',sayfa=0))
        for i in (1,2,4):(self.pdf/f'{i}.pdf').write_bytes(b'bad' if i==2 else b'ok')
        first=self.run_scan()
        self.assertEqual((first['missing'],first['errors'],first['created']),(1,1,2))
        (self.pdf/'2.pdf').write_bytes(b'fixed')
        (self.pdf/'3.pdf').write_bytes(b'new')
        self.books[-1]['sayfa']=100
        self.draw.reset_mock()
        with patch.object(self.lib,'find',wraps=self.lib.find) as find:
            result=self.run_scan(force=True)
            self.assertEqual([c.args[0] for c in find.call_args_list],['2','3','4'])
        self.assertEqual(result['created'],2)
        self.assertEqual(self.draw.call_count,2)
        self.assertEqual(self.run_scan()['checked'],0)

    def test_manual_override_missing_jpeg_source_changes_and_recovery(self):
        for i in range(1,4):(self.pdf/f'{i}.pdf').write_bytes(b'ok')
        self.run_scan()
        manual=self.target.parent/'1.jpg'
        manual.write_bytes((self.target/'1.jpg').read_bytes())
        (self.pdf/'1.pdf').write_bytes(b'changed')
        (self.pdf/'2.pdf').write_bytes(b'changed')
        (self.target/'3.jpg').unlink()
        result=self.run_scan()
        self.assertEqual((result['manual'],result['created']),(1,2))
        manual.unlink()
        self.assertEqual(self.run_scan()['created'],1)
        old=(self.target/'2.jpg').read_bytes()
        (self.pdf/'2.pdf').write_bytes(b'bad')
        self.assertEqual(self.run_scan()['errors'],1)
        self.assertEqual((self.target/'2.jpg').read_bytes(),old)
        (self.pdf/'2.pdf').unlink()
        self.assertEqual(self.run_scan(force=True)['missing'],1)
        self.assertEqual((self.target/'2.jpg').read_bytes(),old)

    def test_title_reassignment_and_new_duplicate_never_guess(self):
        from widgets import Covers
        self.books=[dict(kod='1',isim='DUSDATA 33 Endodonti',sayfa=120)]
        source=self.pdf/'DUSDATA 33 Endodonti.pdf'
        source.write_bytes(b'ok')
        self.assertEqual(self.run_scan()['created'],1)
        sub=self.pdf/'sub'
        sub.mkdir()
        (sub/source.name).write_bytes(b'duplicate')
        self.assertEqual(self.run_scan(force=True)['missing'],1)
        self.books[0]['isim']='Yeni kitap'
        self.assertEqual(self.run_scan()['missing'],1)
        covers=Covers(self.db,self.root)
        self.assertIsNone(covers.path(self.books[0]))
        self.assertTrue((self.target/'1.jpg').is_file())

    def test_changed_cover_updates_live_cards_only(self):
        from widgets import Covers,cover_label,refresh_all_cover_labels
        from kart_siparis import ProgressCover
        covers=Covers(self.db,self.root)
        one=cover_label(self.books[0],covers)
        two=cover_label(self.books[1],covers)
        active=ProgressCover(self.books[0],covers,dict(adet=1))
        for w in (one,two,active):self.addCleanup(w.deleteLater)
        self.assertTrue(one._is_placeholder and active._showing_placeholder)
        (self.pdf/'1.pdf').write_bytes(b'ok')
        self.run_scan()
        covers.refresh()
        with patch.object(two,'reload_cover_from_disk') as reload:
            refresh_all_cover_labels({'1'})
            reload.assert_not_called()
        self.assertFalse(one._is_placeholder or active._showing_placeholder)

    def test_watched_subdirectory_and_coalesced_excel(self):
        from ayar_yonetimi import UserSettings
        from ekran_ayarlar import SettingsPage
        from PySide6.QtTest import QTest
        sub=self.pdf/'sub'
        sub.mkdir()
        page=SettingsPage(self.db,UserSettings(self.root))
        self.addCleanup(page.deleteLater)
        self.addCleanup(page._stop_cover_worker)
        def wait_for(ready):
            for _ in range(180):
                QTest.qWait(25)
                if ready() and page._cover_worker is None:return
            self.fail((page.pdf_status.text(),page._cover_watch.directories(),str(sub),
                       page._cover_timer.isActive(),page._cover_worker is not None))
        page.generate_pdf_covers()
        self.books.append(dict(kod='4',isim='Ek',sayfa=110))
        page.generate_pdf_covers()
        wait_for(lambda:page._cover_library and sub in {Path(p).resolve() for p in page._cover_watch.directories()}
                 and not page._cover_timer.isActive())
        (sub/'4.pdf').write_bytes(b'added after startup')
        wait_for(lambda:(self.target/'4.jpg').exists())
        self.assertEqual(self.draw.call_count,1)
        (self.target/'4.jpg').unlink()
        wait_for(lambda:(self.target/'4.jpg').exists())
        self.assertEqual(self.draw.call_count,2)
