import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

class CompactStaffOrderTests(unittest.TestCase):
    def test_staff_edit_permissions_and_compact_tracking(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from PySide6.QtWidgets import QApplication, QMenu, QPushButton
        from database import ERPDatabase
        from widgets import Covers
        from ekran_siparis import SiparisView
        from kart_siparis import SiparisKarti
        from editor_siparis import SiparisEditor
        from tema import QSS
        from ayar_yonetimi import theme_styles
        app=QApplication.instance() or QApplication(['staff-order-ci'])
        root=Path(__file__).resolve().parents[1]
        previous=app.styleSheet()
        with tempfile.TemporaryDirectory() as directory:
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=directory)
            code=next(iter(db.katalog))
            order=db.yeni_siparis_olustur({'kod':'TEST','platform':'Manuel','ciro':50,'siparis_turu':''},
                [{'kod':code,'tur':'SB','adet':1,'hazir':0,'koli':0}])
            covers=Covers(db,root)
            view=SiparisView(db,covers,admin_mode=False)
            card=SiparisKarti(db,order,covers,view.open_editor,lambda *_:None,
                              allow_edit=False,allow_order_edit=True)
            try:
                actions=[a.text() for m in card.findChildren(QMenu) for a in m.actions()]
                self.assertIn('Siparişi düzenle',actions)
                self.assertFalse(any('sil' in a.lower() or 'kargo ücreti' in a.lower() for a in actions))
                view.open_editor(order['id'],'edit')
                editor=view.windows[f"{order['id']}:edit"]
                self.assertTrue(editor.note_edit.isReadOnly())
                self.assertTrue(editor.shipping.isEnabled())
                self.assertTrue(editor.qty_inputs[(code,'SB')].isEnabled())
                db.siparis_durumunu_degistir(order,'aktif')
                view.open_editor(order['id'],'track')
                hub=view.windows['track_hub']
                page=hub.pages[str(order['id'])]
                for theme in ('koyu','acik','kontrast'):
                    app.setStyleSheet(QSS+theme_styles(theme))
                    for width in (720,1100,1800):
                        hub.resize(width,650)
                        app.processEvents()
                        page._layout_bulk_toolbar()
                        app.processEvents()
                        for action in (page.select_all,page.only_unboxed):
                            self.assertGreaterEqual(action.height(),26)
                            self.assertLessEqual(action.height(),32)
                        self.assertGreaterEqual(page.select_all.contentsRect().height(),page.select_all.fontMetrics().height())
                        for control in page._bulk_widgets:
                            self.assertTrue(control.isVisible())
                            self.assertGreaterEqual(control.width(),control.minimumSizeHint().width())
                            self.assertTrue(control.parentWidget().rect().contains(control.geometry()))
                        for action in page.track_toolbar.findChildren(QPushButton):
                            self.assertGreaterEqual(action.width(), action.fontMetrics().horizontalAdvance(action.text())+6,
                                                    (theme, width, action.text()))
                        self.assertGreater(page.track_scroll.height(),100)
                prepare, undo = page.stage_actions['hazir']
                pack, unpack = page.stage_actions['koli']
                self.assertFalse(prepare.isEnabled())
                page.select_all.click()
                self.assertTrue(prepare.isEnabled())
                self.assertFalse(pack.isEnabled())
                prepare.click()
                self.assertFalse(prepare.isEnabled())
                self.assertTrue(pack.isEnabled())
                pack.click()
                self.assertTrue(unpack.isEnabled())
                with patch('editor_siparis.confirm', return_value=False):
                    undo.click()
                self.assertEqual(order['kitaplar'][0]['koli'],1)
                unpack.click()
                undo.click()
                self.assertEqual(order['kitaplar'][0]['hazir'],0)
                page.only_unprepared.click()
                self.assertFalse(page._selected_variants())
            finally:
                app.setStyleSheet(previous)
                for w in list(view.windows.values()):w.close()
                card.deleteLater()
                view.close()
                app.processEvents()
