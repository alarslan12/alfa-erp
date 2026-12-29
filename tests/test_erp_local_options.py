"""Local-only mixed orders, ZIP reference integrity and vendor preview checks."""
import os
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication, QCheckBox, QPlainTextEdit, QPushButton
from PySide6.QtGui import QPdfWriter, QPainter, QPageLayout, QColor
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from ayar_yonetimi import apply_visual_preferences
from ekran_derleme_havuzu import DerlemeHavuzuView, ExternalOrderDialog, LocalDerlemeDialog
from pdf_kitap import PdfKutuphane
from siparis_derleme_havuzu import DerlemeHavuzu, compile_snapshot, fason_totals, local_book_index
from siparis_derle import derle_siparis


class LocalOptionsTests(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.addCleanup(self.app.setStyleSheet, self.app.styleSheet())
        for key in ('alfa_theme', 'alfa_colorblind'):
            self.addCleanup(self.app.setProperty, key, self.app.property(key))
        apply_visual_preferences({})
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = DerlemeHavuzu(self.root)
        self.cat = {'506':dict(isim='DUS Anatomi', sayfa=101, renkli_opsiyon=True)}
        self.info = dict(kod='TEST', ciro=350)
        self.book = dict(kod='506', tur='SB', adet=2)
        self.pdf = self.root / 'personal.pdf'
        writer = QPdfWriter(str(self.pdf))
        writer.setPageOrientation(QPageLayout.Orientation.Landscape)
        with QPainter(writer) as painter:
            painter.fillRect(0,0,writer.width(),writer.height(),QColor('#245c97'))
        del writer

    def show(self, widget):
        self.addCleanup(widget.deleteLater)
        self.addCleanup(widget.close)
        widget.show()
        self.app.processEvents()
        return widget

    def test_mixed_order_menu_and_zip(self):
        d = self.show(ExternalOrderDialog(self.store, catalog=self.cat))
        d.search.setText('#506')
        d.add_btn.click()
        d.add_paths([self.pdf])
        self.assertEqual(len(d.files), 2)
        self.assertEqual(d.files[0]['kod'], '506')
        d.files[0]['qty'].setValue(2)
        d.files[0]['features'].click()
        self.app.processEvents()
        menu = self.app.activePopupWidget()
        for box in menu.findChildren(QCheckBox):
            box.click()
        menu.findChild(QPlainTextEdit).setPlainText('Mavi kapak')
        menu.findChild(QPushButton).click()
        self.app.processEvents()
        self.assertEqual(d.half.checkState(), Qt.CheckState.PartiallyChecked)
        self.assertFalse(d.files[1]['options']['tek_yon'])
        d.table.selectRow(1)
        self.assertEqual(d.bulk_rows(), [d.files[1]])
        d.table.clearSelection()
        d.bulk.click()
        self.app.processEvents()
        menu = self.app.activePopupWidget()
        one = next(b for b in menu.findChildren(QCheckBox) if b.text()=='Tek yönlü baskı')
        one.setChecked(True)
        menu.findChild(QPushButton).click()
        self.app.processEvents()
        self.assertTrue(all(f['tek_yon'] for f in d.values()))
        d.reference.setText('TEST')
        d.price.setValue(350)
        d.save()
        for _ in range(200):
            if d.worker is None:
                break
            QTest.qWait(20)
        self.assertIsNone(d.worker)
        order = self.store.get(1)
        self.assertEqual(order['kitaplar'][0]['kitap_notu'], 'Mavi kapak')
        total = fason_totals([order])
        self.assertEqual(total['baski_sayfa'], 103)
        self.assertEqual(total['spiral_kurus'], 3000)
        (self.root/'506.pdf').write_bytes(self.pdf.read_bytes())
        package = derle_siparis(*compile_snapshot(order), self.root, self.root,
                               external_root=self.store.external_root)
        with ZipFile(package) as archive:
            note = archive.read('BASKI_TALIMATI.txt').decode('utf-8-sig')
            self.assertIn('Kitap #506',note)
            self.assertIn('Kitap 02',note)
            self.assertNotIn('personal.pdf',note)
            self.assertEqual(note.count('Spiralleme yok'),1)
            self.assertEqual(note.count('Tek yönlü baskı'),2)
            self.assertIn('Not: Mavi kapak',note)
            for name in archive.namelist():
                if name.endswith('.pdf'):
                    self.assertIn(name,note)
                    self.assertEqual(archive.read(name), self.pdf.read_bytes())
        self.store.record_zip(1, package)
        editor = self.show(LocalDerlemeDialog(self.store.get(1),self.cat,None,editing=True))
        self.store.update(1,*editor.values(),self.cat)
        self.assertIsNotNone(self.store.get(1)['last_zip_at'])
        editor.rows['506']['options']['kitap_notu']='Kırmızı kapak'
        self.store.update(1,*editor.values(),self.cat)
        self.assertIsNone(self.store.get(1)['last_zip_at'])

    def test_renumbered_landscape_and_external_cover(self):
        sid = self.store.add_external(self.info, [self.book,dict(path=self.pdf,tur='SB',adet=1)], catalog=self.cat)
        current = {'506':dict(isim='Yeni kitap',sayfa=50),'142':self.cat['506']}
        archive = self.root/'library'
        archive.mkdir()
        self.pdf.rename(archive/'142.pdf')
        PdfKutuphane(self.root).set_folder(archive)
        view = self.show(DerlemeHavuzuView(self.store,self.root,catalog=lambda:current))
        self.assertTrue(view.covers.pool.waitForDone(10000))
        self.app.processEvents()
        covers = view.table.cellWidget(0,1).covers
        self.assertEqual(covers[0].book_code,'142')
        self.assertEqual(len(covers),2)
        for cover in covers:
            self.assertFalse(cover._showing_placeholder)
            self.assertGreater(cover.pixmap().height(),cover.pixmap().width())
        self.assertEqual(self.store.get(sid)['kitaplar'][0]['kod'],'506')
        snapshot, _ = compile_snapshot(self.store.get(sid),local_book_index(current))
        self.assertEqual(snapshot['kitaplar'][0]['kod'],'142')
        current['143']=current['142']
        with self.assertRaises(ValueError):
            compile_snapshot(self.store.get(sid),local_book_index(current))

    def test_mixed_failure_cleans_only_new_copies(self):
        with self.assertRaises(ValueError):
            self.store.add_external(self.info, [dict(path=self.pdf,tur='SB',adet=1), self.book], catalog={})
        self.assertEqual(self.store.list(),[])
        self.assertTrue(self.pdf.is_file())
        self.assertFalse(list(self.store.external_root.glob('*.pdf')))

    def test_vendor_pill_bottom_border(self):
        view = self.show(DerlemeHavuzuView(self.store, self.root))
        tabs = view.vendor_tabs
        rect = tabs.tabRect(0)
        QTest.mouseMove(tabs,rect.center())
        self.app.processEvents()
        shot = tabs.grab(rect).toImage()
        edge = QColor(tabs.colors[-1])
        self.assertTrue(any(shot.pixelColor(shot.width()//2, y) == edge
                            for y in range(shot.height()*2//3,shot.height())))

    def test_order_spiral_toggle_independent_of_half_and_selection(self):
        self.cat['507'] = dict(isim='Biyokimya',sayfa=620,renkli_opsiyon=True)
        d = self.show(ExternalOrderDialog(self.store, catalog=self.cat))
        for code in self.cat:
            d.search.setText(code)
            d.add_btn.click()
        d.files[0]['qty'].setValue(2)
        d.files[1]['kind'].setCurrentText('RNK')
        self.assertIn('Spiral 105,00 TL', d.summary.text())
        d.half.click()
        self.assertIn('Spiral 95,00 TL', d.summary.text())
        d.table.selectRow(0)
        d.no_spiral.click()
        self.assertIn('Spiral 0,00 TL',d.summary.text())
        d.files[1]['features'].click()
        self.app.processEvents()
        menu = self.app.activePopupWidget()
        next(x for x in menu.findChildren(QCheckBox) if x.text()=='Spiralleme yok').click()
        menu.findChild(QPushButton).click()
        self.app.processEvents()
        self.assertEqual(d.no_spiral.checkState(),Qt.CheckState.PartiallyChecked)
        self.assertIn('Spiral 35,00 TL',d.summary.text())
        sid = self.store.add_external(dict(self.info,yarim_baski=True),d.values(),catalog=self.cat)
        self.store.save_vendor('Özel',[45,55,[[1,200,2500],[201,0,4300]]])
        self.store.assign([sid],'Özel')
        order = self.store.get(sid)
        self.assertEqual(fason_totals([order])['spiral_kurus'],4300)
        e = self.show(LocalDerlemeDialog(order,self.cat,None,editing=True))
        e.no_spiral.click()
        self.assertIn('Spiral: 0,00 TL',e.cost_detail.text())
        self.store.update(sid,*e.values(),self.cat)
        total = fason_totals([self.store.get(sid)])
        self.assertEqual(total['spiral_kurus'],0)
        self.assertEqual(total['maliyet_kurus'],102*45+310*55)
        self.assertEqual(total['kar_kurus'],35000-total['maliyet_kurus'])
        e.no_spiral.click()
        self.assertIn('Spiral: 93,00 TL',e.cost_detail.text())
