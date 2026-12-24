"""Offline tests for station identity, accessible controls and vendor pricing."""
import os
import tempfile
import unittest
from pathlib import Path

from database import ERPDatabase
from siparis_derleme_havuzu import DerlemeHavuzu, spiral_kurus, fason_totals
from utils import siparis_numarasi


class NumberAndTariffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication(['erp-ci'])

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)

    def test_two_stations_share_display_number_and_keep_separate_ids(self):
        from widgets import Covers
        from ekran_siparis import SiparisView
        from kargo_fisi import olustur_html
        from PySide6.QtWidgets import QLabel
        for local_id in (71,72):
            db = ERPDatabase(data_dir=self.root/str(local_id))
            db._son_id = local_id-1
            code = next(iter(db.katalog))
            order = db.yeni_siparis_olustur(dict(kod='X',ciro=22),[dict(kod=code,tur='SB',adet=1)])
            self.assertEqual(siparis_numarasi(order), str(local_id))
            order.update(bulut_id='shared',bulut_version=4)
            db.cloud_epoch = 'test'
            db.siparisleri_kaydet()
            view = SiparisView(db,Covers(db,self.root))
            try:
                view.refresh()
                db.apply_cloud_snapshot(dict(epoch='test',orders=[dict(id='shared',order_number=71,version=4)],items=[]))
                self.assertEqual(order['id'],local_id)
                self.assertEqual(siparis_numarasi(order),'71')
                self.assertTrue(view.focus_order(local_id))
                self.assertEqual(view.search.text(),'#71')
                self.assertEqual(view.filtered(),[order])
                card = view._row_cache[str(local_id)]
                self.assertEqual(card.findChild(QLabel,'OrderID').text(),'#71')
                self.assertIn('#71',olustur_html([order],db))
                self.assertFalse(db.pending_count)
                self.assertEqual(order['kitaplar'][0]['kod'],code)
            finally:
                view.close()
                view.deleteLater()

    def test_manual_ranges_and_history(self):
        from ekran_derleme_havuzu import TariffDialog, _tariff_text
        store = DerlemeHavuzu(self.root)
        dlg = TariffDialog(store)
        self.addCleanup(dlg.deleteLater)
        dlg.field.setText('Baskı')
        dlg.rows[0][1].setValue(101)
        dlg.add_btn.click()
        self.assertEqual(dlg.rows[1][0].value(),102)
        dlg.rows[1][2].setValue(42)
        dlg.rows[1][0].setValue(105)
        self.assertEqual(dlg.rows[0][1].value(),104)
        dlg.rows[0][1].setValue(101)
        dlg.rows[1][1].setValue(220)
        dlg.save()
        rates = DerlemeHavuzu(self.root).vendors()['Baskı']
        self.assertEqual(spiral_kurus(101,rates),3000)
        self.assertEqual(spiral_kurus(102,rates),4200)
        self.assertEqual(spiral_kurus(220,rates),4200)
        self.assertIn('102–220',_tariff_text(rates))
        self.assertIsNone(spiral_kurus(221,rates))
        order = dict(tarife=rates,ciro_kurus=12000,kitaplar=[dict(tur='SB',adet=1,sayfa_birim=221)])
        self.assertIsNone(fason_totals([order])['kar_kurus'])
        self.assertEqual(fason_totals([dict(order,yarim_baski=True)])['spiral_kurus'],4200)
        for low in (99,103):
            with self.assertRaises(ValueError):
                store.save_vendor('Baskı',[45,55,[[1,101,35],[low,0,50]]],editing=True)
        self.assertEqual(store.vendors()['Baskı'],rates)

    def test_many_intervals_and_custom_first_bound(self):
        from ekran_derleme_havuzu import TariffDialog
        store=DerlemeHavuzu(self.root)
        dlg=TariffDialog(store)
        self.addCleanup(dlg.deleteLater)
        dlg.rows[0][0].setValue(11)
        for n in range(1,7):
            dlg.rows[-1][1].setValue(n*100)
            dlg.add_btn.click()
        self.assertEqual(len(dlg.rows),7)
        dlg.remove_band(dlg.rows[2])
        self.assertEqual(dlg.rows[2][0].value(),201)
        self.assertIsNone(spiral_kurus(10,dlg.values()))
        self.assertEqual(spiral_kurus(2000,dlg.values()),3000)

    def test_color_mode_changes_stage_hues_in_place(self):
        from ayar_yonetimi import apply_visual_preferences, contrast_ratio
        from editor_siparis import SiparisEditor
        from widgets import Covers
        from PySide6.QtTest import QTest
        db = ERPDatabase(data_dir=self.root)
        code = next(iter(db.katalog))
        order=db.yeni_siparis_olustur(dict(kod='X',ciro=10),[dict(kod=code,tur='SB',adet=3,hazir=2,koli=1)])
        db.siparis_durumunu_degistir(order,'aktif')
        view=SiparisEditor(db,Covers(db,self.root),order['id'],lambda:None,mode='track')
        previous=self.app.styleSheet()
        props={k:self.app.property(k) for k in ('alfa_theme','alfa_colorblind')}
        try:
            view.show()
            view.select_everything(True)
            for theme in ('koyu','acik','kontrast'):
                apply_visual_preferences(dict(tema=theme,colorblind_mode=True))
                QTest.qWait(50)
                entry=view.track_variant_widgets[(code,'SB')]
                for stage,color,ink in [('hazir','#ffdf32','#332800'),('koli','#65dfff','#082332')]:
                    step=entry['buttons'][stage,1]
                    self.assertTrue(step.isEnabled())
                    frame=step.grab().toImage()
                    self.assertTrue(any(frame.pixelColor(x,y).name()==color for x in range(frame.width())
                                        for y in range(frame.height())),(theme,stage))
                    self.assertGreaterEqual(contrast_ratio(color,ink),4.5)
                self.assertEqual(view._selected_variants(),{(code,'SB')})
                apply_visual_preferences(dict(tema=theme,colorblind_mode=False))
                self.assertFalse(self.app.property('alfa_colorblind'))
        finally:
            view.close()
            view.deleteLater()
            for key,value in props.items():
                self.app.setProperty(key,value)
            self.app.setStyleSheet(previous)
