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
                self.assertEqual(set(page.stage_checks), {'hazir','koli'})
                self.assertFalse(any('Derle' in w.text() for w in page.findChildren(QPushButton)))
                page.stage_checks['koli'].click()
                self.assertTrue(page.stage_checks['hazir'].isChecked())
                self.assertEqual(order['kitaplar'][0]['hazir'],0)
                page.stage_checks['hazir'].click()
                self.assertFalse(page.stage_checks['koli'].isChecked())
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

    def test_active_order_half_print_tabs_and_close_all(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from PySide6.QtWidgets import QApplication, QPushButton
        from PySide6.QtCore import QPoint
        from database import ERPDatabase
        from widgets import Covers
        from editor_siparis import SiparisTakipSekmeleri
        from copy import deepcopy
        app=QApplication.instance() or QApplication(['tabs-ci'])
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=directory)
            db.owner_admin_request = lambda: True
            code=next(iter(db.katalog))
            db.katalog[code]['sayfa']=101
            hub=SiparisTakipSekmeleri(db,Covers(db,root),lambda:None)
            self.addCleanup(hub.close)
            for ref in ('T01','T02'):
                order=db.yeni_siparis_olustur({'kod':ref,'platform':'Manuel','ciro':50,'siparis_turu':''},
                    [{'kod':code,'tur':'SB','adet':2,'hazir':0,'koli':0}])
                db.siparis_durumunu_degistir(order,'aktif')
                hub.add_order(order['id'])
            hub.show()
            app.processEvents()
            before=deepcopy(order)
            page=hub.tabs.currentWidget()
            self.assertFalse(any('Derle' in w.text() for w in page.findChildren(QPushButton)))
            page.half_print.click()
            self.assertIn('102 yüz',page.half_print.text())
            self.assertIn('101 → 51',page.page_labels[0][0].text())
            self.assertEqual(order,before)
            self.assertFalse(hub.tabs.widget(0).half_print.isChecked())
            bar=hub.tabs.tabBar()
            bar.moveTab(1,0)
            bar.tabButton(0,bar.ButtonPosition.RightSide).click()
            self.assertNotIn(str(order['id']),hub.pages)
            self.assertEqual(hub.tabs.count(),1)
            hub.add_order(order['id'])
            self.assertTrue(hub.tabs.currentWidget().half_print.isChecked())
            hub.detach_order(0,QPoint(10,10))
            floating=next(iter(hub.detached.values()))
            next(w for w in hub.tabs.cornerWidget().findChildren(QPushButton) if w.text()=='×').click()
            self.assertFalse(floating.isVisible())
            self.assertFalse(hub.pages or hub.detached or hub.tabs.count())
            hub.add_order(order['id'])
            self.assertEqual(hub.tabs.count(),1)
            hub.close()
            app.processEvents()

    def test_vendor_context_actions_and_local_half_print(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from PySide6.QtWidgets import QApplication, QLabel, QPushButton
        from database import ERPDatabase
        from widgets import Covers
        from ekran_derleme_havuzu import DerlemeHavuzuView, LocalDerlemeDialog, TariffDialog, VendorChoice
        from siparis_derleme_havuzu import DerlemeHavuzu, DEFAULT_RATES
        app=QApplication.instance() or QApplication(['vendors-ci'])
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            store=DerlemeHavuzu(directory)
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=directory)
            covers=Covers(db,root)
            code=next(iter(db.katalog))
            db.katalog[code]['sayfa']=101
            store.save_vendor('A',DEFAULT_RATES)
            store.save_vendor('B',DEFAULT_RATES)
            def add():
                return store.add(dict(kod='REF',ciro=100,yarim_baski=True),
                                 [dict(kod=code,adet=2,tur='SB')],db.katalog)
            active, done=add(),add()
            store.assign([active,done],'A')
            store.set_completed(done,True)
            with self.assertRaises(ValueError):
                store.save_vendor('b',DEFAULT_RATES,editing=True,original_name='A')
            dialog=TariffDialog(store,'A')
            self.assertFalse(dialog.field.isReadOnly())
            dialog.close()
            store.save_vendor('Yeni', [50]*6, editing=True, original_name='A')
            self.assertEqual(store.get(active)['fasoncu'],'Yeni')
            self.assertEqual(store.get(done)['fasoncu'],'A')
            self.assertEqual(store.get(done)['tarife'][0],DEFAULT_RATES[0])
            for editing in (True,False):
                detail=LocalDerlemeDialog(store.get(active),db.katalog,covers,editing=editing)
                self.assertTrue(any('51 yüz' in w.text() for w in detail.findChildren(QLabel)))
                detail.close()
            view=DerlemeHavuzuView(store,directory,catalog=lambda:db.katalog,covers=covers)
            view.show()
            app.processEvents()
            self.assertFalse(any('Tarifeyi düzenle' in w.text() for w in view.findChildren(QPushButton)))
            tabs=view.vendor_tabs
            pos=tabs.tabRect(next(i for i in range(tabs.count()) if tabs.tabData(i)=='Yeni')).center()
            with patch('ekran_derleme_havuzu.QMenu') as menu, patch('ekran_derleme_havuzu.confirm') as confirm:
                edit, delete=object(),object()
                menu.return_value.addAction.side_effect=[edit,delete]*3
                menu.return_value.exec.side_effect=[edit,delete,delete]
                with patch.object(view,'vendor_dialog') as edit_dialog:
                    view.vendor_menu(pos)
                    edit_dialog.assert_called_once_with('Yeni')
                confirm.return_value=False
                view.vendor_menu(pos)
                self.assertIn('Yeni',store.vendors())
                confirm.return_value=True
                view.vendor_menu(pos)
            self.assertNotIn('Yeni',store.vendors())
            self.assertIsNone(store.get(active)['fasoncu'])
            self.assertIsNone(store.get(active)['tarife'])
            view.set_completed(True)
            self.assertEqual(view.table.cellWidget(0,3).findChild(VendorChoice).currentText(),'A')
            store.set_completed(done,False)
            self.assertIsNone(store.get(done)['fasoncu'])
            view.close()
