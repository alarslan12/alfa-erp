"""Windows GUI smoke checks against the Firebase desktop edition."""
import os, sys, tempfile, unittest
from unittest.mock import patch

class OfflineWorkstation:
    paired=False
    token=None
    uid=None

@unittest.skipUnless(sys.platform=='win32','Native GUI checks run on Windows CI')
class WindowsGuiTests(unittest.TestCase):
    def test_staff_edition_opens_without_network_or_login(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        with tempfile.TemporaryDirectory(prefix='alfa_firebase_staff_') as data:
            os.environ['ALFA_ERP_DATA_DIR']=data
            from PySide6.QtWidgets import QApplication
            from main import AlfaMain
            app=QApplication.instance() or QApplication(['alfa-staff-ci'])
            with patch('main.OWNER_EDITION',False), \
                 patch('main.Workstation',OfflineWorkstation):
                win=AlfaMain(admin_cloud=None)
                try:
                    self.assertEqual(win.stack.count(),5)
                    self.assertGreater(len(win.db.katalog),0)
                    self.assertEqual(win.inventory_view.count(),2)
                    self.assertTrue(win.db.cloud_required)
                    self.assertFalse(win.device.paired)
                    self.assertIsNone(win.catalog.local_order_btn)
                    self.assertNotIn('derleme',win.subnav)
                    self.assertIsNone(win._derleme_store)
                    self.assertEqual(win.settings_page.nav[1].text(),"Bildirimler && Cihazlar")
                    self.assertFalse(hasattr(win,"announcements_button"))
                    self.assertEqual(win.update_button.size(),win.cloud_connect.size())
                    self.assertEqual(win.report_button.size(),win.settings_btn.size())
                    self.assertEqual(win.update_button.width(),win.update_button.height())
                    self.assertEqual(win.cloud_badge.height(),win.update_button.height())
                    self.assertEqual(win.cloud_badge.width(),110)
                    win.navigate(3)
                    app.processEvents()
                    self.assertEqual(win.stack.currentIndex(),3)
                    # Exercise the real analytics widget after a successful
                    # PIN gate, including viewport resizing and report rebuild.
                    win._analytics_unlocked=True
                    win.navigate(2)
                    app.processEvents()
                    win.analytics.resize(1075,850)
                    app.processEvents()
                    win.analytics.refresh()
                    app.processEvents()
                    self.assertEqual(win.stack.currentIndex(),2)
                finally:
                    win.close()
                    app.processEvents()

    def test_edit_order_compact_quantity_grid_and_immediate_search(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from pathlib import Path
        from PySide6.QtWidgets import QApplication, QPushButton
        from database import ERPDatabase
        from widgets import Covers
        from editor_siparis import SiparisEditor
        from tema import QSS
        from ayar_yonetimi import theme_styles
        app=QApplication.instance() or QApplication(['alfa-editor-ci'])
        original_style=app.styleSheet()
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix='alfa_edit_ci_') as data:
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=data)
            mono=next(code for code,book in db.katalog.items() if not book.get('renkli_opsiyon'))
            color=next(code for code,book in db.katalog.items() if book.get('renkli_opsiyon'))
            codes=[mono,color]+[code for code in db.katalog if code not in (mono,color)][:3]
            order=db.yeni_siparis_olustur(
                {'kod':'CI-EDIT','platform':'Manuel','ciro':50,'siparis_turu':''},
                [{'kod':code,'tur':'SB','adet':1,'hazir':0,'koli':0} for code in codes[:4]])
            editor=SiparisEditor(db,Covers(db,root),order['id'],lambda:None,mode='edit')
            try:
                app.setStyleSheet(QSS+theme_styles('koyu'))
                editor.resize(1050,780)
                editor.show()
                app.processEvents()
                editor._reflow_edit_cards()
                self.assertGreaterEqual(editor._edit_columns,2)
                self.assertEqual(editor.rows_lay.getItemPosition(1)[:2],(0,1))
                spin=editor.qty_inputs[codes[0],'SB']
                self.assertEqual(spin.value(),1)
                for theme in ('koyu','acik','kontrast'):
                    app.setStyleSheet(QSS+theme_styles(theme))
                    app.processEvents()
                    self.assertEqual(spin.height(),30)
                    self.assertGreaterEqual(spin.contentsRect().height(),16)
                    self.assertEqual(spin.text(),'1')
                    from PySide6.QtGui import QImage
                    def render_count():
                        image=QImage(spin.size(),QImage.Format.Format_ARGB32_Premultiplied)
                        image.fill(0)
                        spin.render(image)
                        return tuple(image.pixel(x,y) for y in range(6,24) for x in range(2,74))
                    spin.clearFocus()
                    editor.edit_scroll.ensureWidgetVisible(spin)
                    app.processEvents()
                    before=render_count()
                    number_before=spin.pixmap().toImage().copy()
                    spin.setValue(8)
                    app.processEvents()
                    self.assertEqual(spin.text(),'8')
                    number_after=spin.pixmap().toImage().copy()
                    self.assertTrue(any(number_before.pixel(x,y)!=number_after.pixel(x,y)
                                        for y in range(6,24) for x in range(2,74)),
                                    'Counter bitmap must change with the number')
                    self.assertNotEqual(before,render_count(), 'Displayed counter must change')
                    self.assertEqual(spin.width(),76)
                    self.assertTrue(spin.parentWidget().rect().contains(spin.geometry()))
                    spin.setValue(100000)
                    self.assertEqual(spin.text(),'100000')
                    self.assertEqual(spin.pixmap().width(),76)
                    spin.setValue(1)
                steps={b.accessibleName():b for b in editor.findChildren(QPushButton,'OrderEditQtyStep')}
                steps[f'#{mono} SB artır'].click()
                self.assertEqual(spin.value(),2)
                steps[f'#{mono} SB azalt'].click()
                self.assertEqual(spin.value(),1)
                self.assertEqual(editor._edit_cards[0].width(),180)
                self.assertNotIn((mono,'RNK'),editor.qty_inputs)
                self.assertIn((color,'RNK'),editor.qty_inputs)
                self.assertEqual(editor._book_completer.popup().objectName(),'OrderBookSuggestions')
                editor._schedule_book_suggestions('')
                self.assertEqual(editor._book_model.rowCount(),0)
                query=db.katalog[mono]['isim'].strip()[:2]
                editor._schedule_book_suggestions(query)
                self.assertGreater(editor._book_model.rowCount(),0)
                self.assertLessEqual(editor._book_model.rowCount(),60)
                editor._schedule_book_suggestions(mono)
                self.assertEqual(editor._book_model.stringList(),[editor._book_label(db.katalog[mono])])
                editor._choose_book_suggestion(editor._book_label(db.katalog[mono]))
                self.assertEqual(editor.add_search.text(),editor._book_label(db.katalog[mono]))
                self.assertEqual(editor._resolve_book_code(codes[4]),codes[4])
                label=editor._book_label(db.katalog[codes[4]])
                self.assertEqual(editor._resolve_book_code(label),codes[4])
                editor.add_search.setText(codes[4])
                editor.add_book('SB')
                self.assertEqual(editor.qty_inputs[codes[4],'SB'].value(),1)
                editor.resize(760,650)
                app.processEvents()
                editor._reflow_edit_cards()
                self.assertEqual(editor.qty_inputs[codes[4],'SB'].value(),1)
                self.assertEqual(len(order['kitaplar']),4)  # no mutation before save
            finally:
                editor.close()
                app.setStyleSheet(original_style)
                app.processEvents()

    def test_order_tabs_detach_and_return_without_losing_page(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        with tempfile.TemporaryDirectory(prefix='alfa_tab_ui_') as data:
            os.environ['ALFA_ERP_DATA_DIR']=data
            from pathlib import Path
            from PySide6.QtWidgets import QApplication
            from PySide6.QtCore import QPoint, Qt
            from database import ERPDatabase
            from widgets import Covers
            from editor_siparis import SiparisTakipSekmeleri
            root=Path(__file__).resolve().parents[1]
            app=QApplication.instance() or QApplication(['alfa-tab-ci'])
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=data)
            code=next(iter(db.katalog))
            created=db.yeni_siparis_olustur(
                {'kod':'test-001','platform':'Manuel','ciro':50,'siparis_turu':''},
                [{'kod':code,'tur':'SB','adet':2,'hazir':0,'koli':0}])
            hub=SiparisTakipSekmeleri(db,Covers(db,root),lambda:None)
            try:
                hub.add_order(created['id'])
                hub.show()
                app.processEvents()
                self.assertEqual(hub.tabs.count(),1)
                page=hub.tabs.widget(0)
                self.assertIsNotNone(page)
                hub.detach_order(0,QPoint(30,30))
                app.processEvents()
                self.assertEqual(hub.tabs.count(),0)
                self.assertIn(str(created['id']),hub.detached)
                hub.reattach_order(created['id'])
                app.processEvents()
                self.assertEqual(hub.tabs.count(),1)
                self.assertIs(hub.tabs.widget(0),page)
                self.assertFalse(hub.detached)
            finally:
                hub.close()
                app.processEvents()

    def test_order_track_filter_chooses_unboxed_books(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        with tempfile.TemporaryDirectory(prefix='alfa_unboxed_') as data:
            os.environ['ALFA_ERP_DATA_DIR']=data
            from pathlib import Path
            from PySide6.QtWidgets import QApplication
            from database import ERPDatabase
            from widgets import Covers
            from editor_siparis import SiparisEditor
            root=Path(__file__).resolve().parents[1]
            app=QApplication.instance() or QApplication(['alfa-filter-ci'])
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=data)
            code=next(iter(db.katalog))
            order=db.yeni_siparis_olustur(
                {'kod':'test-002','platform':'Manuel','ciro':50,'siparis_turu':''},
                [{'kod':code,'tur':'SB','adet':1,'hazir':0,'koli':0}])
            db.siparis_durumunu_degistir(order,'aktif')
            editor=SiparisEditor(db,Covers(db,root),order['id'],lambda:None,
                                 mode='track',embedded=True)
            try:
                self.assertEqual(editor._visible_track_codes(),(code,))
                editor.only_unboxed.setChecked(True)
                app.processEvents()
                self.assertEqual(editor._visible_track_codes(),(code,))
                editor.only_unprepared.setChecked(True)
                app.processEvents()
                self.assertFalse(editor.only_unboxed.isChecked())
                self.assertTrue(editor.only_unprepared.isChecked())
            finally:
                editor.close()
                app.processEvents()

    def test_initial_note_popup_immediate_local_ack_and_click_routing(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        with tempfile.TemporaryDirectory(prefix='alfa_notice_ui_') as data:
            from pathlib import Path
            from PySide6.QtWidgets import QApplication, QDialog, QLabel
            from database import ERPDatabase
            from widgets import Covers
            from ekran_siparis import SiparisView
            from siparis_uyari_ui import OrderNoticeDialog
            from siparis_uyari import pending_notice
            app=QApplication.instance() or QApplication(['alfa-notice-ci'])
            root=Path(__file__).resolve().parents[1]
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=data)
            code=next(iter(db.katalog))
            def order(note):
                return db.yeni_siparis_olustur(
                    {'kod':'CI','platform':'Manuel','ciro':50,'siparis_turu':'','order_note':note},
                    [{'kod':code,'tur':'SB','adet':1,'hazir':0,'koli':0}])
            covers=Covers(db,root)
            first=order('23 numaralı kitap')
            second=order('Ayrı paket')
            view=SiparisView(db,covers,admin_mode=True)
            def review(dialog):
                labels=[w.text() for w in dialog.findChildren(QLabel)]
                self.assertFalse(any(s.startswith('Önce:') or s.startswith('Yeni:') for s in labels))
                dialog.checked.setChecked(True)
                dialog._confirm()
                return dialog.result()
            try:
                with patch.object(OrderNoticeDialog,'exec',review):
                    view.open_editor(first['id'],'notice')
                    app.processEvents()
                    self.assertFalse(pending_notice(first))
                    self.assertNotIn('track_hub',view.windows)
                    view.open_editor(second['id'],'track')
                    app.processEvents()
                    self.assertTrue(pending_notice(second))
                    page=view.windows['track_hub'].pages[str(second['id'])]
                    self.assertFalse(page.note_toggle.isEnabled())
                    self.assertIsNotNone(page.note_approve)
                    page.note_approve.setChecked(True)
                    app.processEvents()
                    self.assertFalse(pending_notice(second))
                    self.assertTrue(page.note_toggle.isEnabled())
                    self.assertTrue(page.note_text.isHidden())
                    page.note_toggle.click()
                    self.assertFalse(page.note_text.isHidden())
            finally:
                for w in list(view.windows.values()):w.close()
                view.close()
                app.processEvents()

    def test_owner_edition_opens_without_backend_calls(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        with tempfile.TemporaryDirectory(prefix='alfa_firebase_owner_') as data:
            os.environ['ALFA_ERP_DATA_DIR']=data
            from PySide6.QtWidgets import QApplication
            from main import AlfaMain
            app=QApplication.instance() or QApplication(['alfa-owner-ci'])
            with patch('main.OWNER_EDITION',True), \
                 patch('main.Workstation',OfflineWorkstation):
                win=AlfaMain(admin_cloud=None)
                try:
                    self.assertEqual(win.stack.count(),5)
                    self.assertIsNotNone(win.settings_page)
                    self.assertEqual(win.settings_page.stack.count(),4)
                    self.assertEqual(win.settings_page.nav[1].text(),"Bildirimler && Cihazlar")
                    self.assertEqual(win.settings_page.notification_split.count(),2)
                    self.assertEqual(win.settings_page._owner_tabs["devices"],1)
                    self.assertEqual(win.settings_page._owner_tabs["errors"],3)
                    self.assertEqual(win.update_button.size(),win.cloud_connect.size())
                    self.assertEqual(win.settings_btn.size(),win.cloud_connect.size())
                    self.assertFalse(hasattr(win,"announcements_button"))
                    self.assertEqual(win.update_button.width(),48)
                    self.assertEqual(win.update_button.height(),48)
                    self.assertEqual(win.cloud_badge.width(),110)
                    self.assertEqual(win.update_button.accessibleName(),"Duyurular ve Güncelleme Merkezi")
                    with patch("main.AnnouncementsDialog") as dialog:
                        win.update_button.click()
                        dialog.assert_called_once()
                    self.assertTrue(callable(win.db.owner_admin_request))
                    self.assertIn('derleme',win.subnav)
                    self.assertNotIn('derleme_bitti',win.subnav)
                    self.assertEqual(win.subnav['derleme'].text(),'Yerel Derlemeler')
                    self.assertIsNotNone(win.catalog.local_order_btn)
                    self.assertIsNone(win._derleme_store)
                    code=next(iter(win.db.katalog))
                    win.catalog.cart={code:{'SB':2,'RNK':0}}
                    with patch('ekran_katalog.error') as alert:
                        for local in (True, False):
                            win.catalog.shipping.clear()
                            win.catalog.make_order(local=local)
                            win.catalog.shipping.setText('REF')
                            win.catalog.make_order(local=local)
                            self.assertEqual(win.catalog.cart[code]['SB'],2)
                        self.assertEqual(alert.call_count,4)
                    self.assertIsNone(win._derleme_store)
                    with patch('ekran_katalog.confirm', return_value=True), \
                         patch.object(win.catalog, 'update_cart', wraps=win.catalog.update_cart) as rendered:
                        win.catalog.clear_cart()
                        rendered.assert_called_once()
                        self.assertFalse(win.catalog.cart)
                    win.catalog.cart={code:{'SB':2,'RNK':0}}
                    win.catalog.revenue.setValue(35.50)
                    with patch('ekran_katalog.error') as alert, \
                         patch.object(win.catalog, '_local_order_sink', return_value=None), \
                         patch.object(win.db, 'yeni_siparis_olustur', return_value=None):
                        win.catalog.make_order(local=True)
                        win.catalog.make_order()
                        self.assertEqual(alert.call_count,2)
                        self.assertEqual(win.catalog.cart[code]['SB'],2)
                    before=len(win.db.siparisler)
                    with patch.object(win.db,'yeni_siparis_olustur',side_effect=AssertionError('Cloud route used')) as cloud:
                        win.catalog.make_order(local=True)
                        cloud.assert_not_called()
                    self.assertEqual(len(win.db.siparisler),before)
                    win.open_order_status('derleme')
                    view=win._derleme_view
                    self.assertIs(win.stack.currentWidget(),view)
                    self.assertEqual(view.metrics['siparis'].text(),'1')
                    self.assertEqual(view.metrics['kitap'].text(),'2')
                    self.assertEqual(view.metrics['ciro_kurus'].text(),'35,50 TL')
                    self.assertEqual(view.table.item(0,0).text(),'D001')
                    from ekran_derleme_havuzu import _money, _margin, _number
                    from siparis_derleme_havuzu import fason_totals
                    totals=fason_totals(win._derleme_store.list())
                    self.assertIn('SB '+str(totals['sb_sayfa'])+' / RNK 0',view.table.item(0,1).toolTip())
                    self.assertIn(_money(totals['maliyet_kurus']),view.table.item(0,2).text())
                    from ekran_derleme_havuzu import VendorChoice
                    self.assertEqual(view.table.cellWidget(0,3).findChild(VendorChoice).currentText(),'Atanmadı')
                    self.assertEqual(view.metrics['kar_marji'].text(),_margin(totals['kar_marji']))
                    win._derleme_store.save_vendor('Test', [10,20,100,200,300,400])
                    view.refresh()
                    choice=view.table.cellWidget(0,3).findChild(VendorChoice)
                    choice.setCurrentIndex(1)
                    self.assertEqual(win._derleme_store.get(1)['fasoncu'],'Test')
                    view.vendor_tabs.setCurrentIndex(1)
                    self.assertEqual(view.table.rowCount(),0)
                    view.vendor_tabs.setCurrentIndex(2)
                    self.assertEqual(view.table.rowCount(),1)
                    view.table.cellWidget(0,3).findChild(VendorChoice).setCurrentIndex(0)
                    view.show_new_orders()
                    from ekran_derleme_havuzu import LocalDerlemeDialog
                    from widgets import ThemedCoverLabel
                    order=win._derleme_store.get(1)
                    detail=LocalDerlemeDialog(order,win.db.katalog,win.covers,view)
                    self.assertEqual(len(detail.findChildren(ThemedCoverLabel)),1)
                    self.assertEqual(len(detail.rows),1)
                    self.assertIn(_money(totals['maliyet_kurus']),detail.cost_summary.text())
                    detail.deleteLater()
                    editor=LocalDerlemeDialog(order,win.db.katalog,win.covers,view,editing=True)
                    editor.show()
                    app.processEvents()
                    local_field=editor.rows[code]['spins']['SB']
                    self.assertEqual(local_field.text(),'2')
                    self.assertEqual(local_field.height(),30)
                    self.assertEqual(editor.card_grid.grid.count(),1)
                    local_field.setValue(3)
                    preview=fason_totals([dict(ciro_kurus=order['ciro_kurus'],
                        kitaplar=[dict(order['kitaplar'][0],adet=3)])])
                    self.assertIn(_money(preview['maliyet_kurus']),editor.cost_summary.text())
                    info,items=editor.values()
                    win._derleme_store.update(1,info,items,win.db.katalog,expected=order)
                    editor.deleteLater()
                    view.refresh()
                    self.assertEqual(view.metrics['kitap'].text(),'3')
                    self.assertEqual(view.metrics['maliyet_kurus'].text(),_money(preview['maliyet_kurus']))
                    self.assertEqual(view.metrics['kar_marji'].text(),_margin(preview['kar_marji']))
                    view.table.selectRow(0)
                    self.assertTrue(view.edit_btn.isEnabled())
                    self.assertTrue(view.delete_btn.isEnabled())
                    with patch('ekran_derleme_havuzu.confirm',return_value=True):
                        view.change_completion()
                    self.assertEqual(view.metrics['siparis'].text(),'0')
                    view.done_tab.click()
                    self.assertEqual(view.metrics['siparis'].text(),'1')
                    self.assertEqual(view.metrics['kitap'].text(),'3')
                    self.assertEqual(view.metrics['maliyet_kurus'].text(),_money(preview['maliyet_kurus']))
                    self.assertEqual(view.metrics['kar_marji'].text(),_margin(preview['kar_marji']))
                    self.assertEqual(view.metrics['ciro_kurus'].text(),'35,50 TL')
                    self.assertEqual(len(win.db.siparisler),before)
                    app.processEvents()
                finally:
                    win.close()
                    app.processEvents()

    def test_external_pdf_import_dialog_and_real_page_count(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from pathlib import Path
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QPdfWriter, QPainter
        from ekran_derleme_havuzu import ExternalOrderDialog, LocalDerlemeDialog
        from siparis_derleme_havuzu import DerlemeHavuzu, pdf_page_count, fason_totals
        app=QApplication.instance() or QApplication(['alfa-external-ci'])
        with tempfile.TemporaryDirectory(prefix='alfa_external_ci_') as data:
            root=Path(data)
            store=DerlemeHavuzu(root)
            source=root/'external.pdf'
            writer=QPdfWriter(str(source))
            painter=QPainter(writer)
            painter.drawText(100,100,'One')
            writer.newPage()
            painter.drawText(100,100,'Two')
            painter.end()
            del painter, writer
            self.assertEqual(pdf_page_count(source),2)
            dialog=ExternalOrderDialog(store)
            try:
                dialog.reference.setText('EXT-ORDER')
                dialog.price.setValue(100)
                from unittest.mock import patch
                from PySide6.QtWidgets import QFileDialog
                with patch.object(QFileDialog, 'getOpenFileNames', return_value=([], 'PDF (*.pdf)')) as picker:
                    dialog.pick_files()
                    self.assertEqual(dialog.table.rowCount(),0)
                    self.assertTrue(picker.call_args.kwargs['options'] & QFileDialog.Option.DontUseNativeDialog)
                    picker.return_value=([str(source),str(source)], 'PDF (*.pdf)')
                    dialog.pick_files()
                self.assertEqual(dialog.table.rowCount(),1)
                dialog.files[0]['kind'].setCurrentText('RNK')
                dialog.files[0]['qty'].setValue(2)
                self.assertIn('62,20 TL',dialog.summary.text())
                dialog.half.setChecked(True)
                self.assertIn('61,10 TL',dialog.summary.text())
                dialog.half.setChecked(False)
                sid=store.add_external({'kod':dialog.reference.text(),'ciro':dialog.price.value()},dialog.values())
                order=store.get(sid)
                self.assertEqual(fason_totals([order])['rnk_sayfa'],4)
                editor=LocalDerlemeDialog(order,{},None,editing=True)
                try:
                    code=order['kitaplar'][0]['kod']
                    self.assertEqual(editor.rows[code]['spins']['RNK'].value(),2)
                    editor.rows[code]['spins']['RNK'].setValue(0)
                    editor.rows[code]['spins']['SB'].setValue(1)
                    info,items=editor.values()
                    store.update(sid,info,items,{},expected=order)
                    self.assertEqual(fason_totals([store.get(sid)])['sb_sayfa'],2)
                finally:
                    editor.close()
                    editor.deleteLater()
            finally:
                dialog.close()
                dialog.deleteLater()
                app.processEvents()


    def test_print_filters_scope_mixed_variant_progress_and_remember(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from pathlib import Path
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QCoreApplication, QEvent
        from database import ERPDatabase
        from widgets import Covers
        from editor_siparis import SiparisEditor
        from ekran_kitap_havuzu import SiparisKitapHavuzu
        root=Path(__file__).resolve().parents[1]
        app=QApplication.instance() or QApplication(['alfa-variant-ci'])
        with tempfile.TemporaryDirectory(prefix='alfa_variant_') as data:
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=data)
            code=next(c for c,b in db.katalog.items() if b.get('renkli_opsiyon'))
            order=db.yeni_siparis_olustur(
                {'kod':'CI-MIX','platform':'Manuel','ciro':50,'siparis_turu':''},
                [{'kod':code,'tur':k,'adet':2,'hazir':0,'koli':0} for k in ('SB','RNK')])
            db.siparis_durumunu_degistir(order,'aktif')
            covers=Covers(db,root)
            editor=SiparisEditor(db,covers,order['id'],lambda:None,mode='track')
            pool=None
            again=None
            try:
                editor.show()
                app.processEvents()
                editor.print_filter.buttons['RNK'].click()
                self.assertEqual(editor.print_filter.currentData(),'RNK')
                self.assertTrue(editor.print_filter.buttons['RNK'].isChecked())
                self.assertFalse(editor.print_filter.buttons['all'].isChecked())
                self.assertGreaterEqual(editor.select_all.width(),editor.select_all.minimumSizeHint().width())
                self.assertGreaterEqual(editor.select_all.height(),26)
                self.assertLessEqual(editor.select_all.height(),32)
                pills=editor.track_variant_widgets[(code,'RNK')]['hazir_pills']
                self.assertEqual((pills.count,pills.amount),(0,2))
                self.assertEqual(pills.cell_count(60),2)
                self.assertEqual(pills.cell_count(8),0)
                card=editor.track_cards_by_code[code]
                self.assertEqual(card.property('trackProgressStage'),'none')
                editor.only_unprepared.setChecked(True)
                editor.select_everything(True)
                self.assertEqual(editor._selected_variants(),{(code,'RNK')})
                self.assertTrue(editor.track_variant_widgets[(code,'SB')]['frame'].isHidden())
                self.assertFalse(editor.track_variant_widgets[(code,'RNK')]['frame'].isHidden())
                editor.bulk('hazir')
                items={i['tur']:i for i in order['kitaplar']}
                self.assertEqual(items['RNK']['hazir'],2)
                self.assertEqual(pills.count,2)
                self.assertEqual(card.property('trackProgressStage'),'ready')
                self.assertIn('3px solid',card.styleSheet())
                self.assertEqual(items['SB']['hazir'],0)
                self.assertEqual(editor._visible_track_codes(),())
                editor.only_unboxed.setChecked(True)
                self.assertEqual(editor._visible_track_codes(),(code,))
                editor.select_everything(True)
                editor.bulk('koli')
                self.assertEqual(items['RNK']['koli'],2)
                self.assertEqual(editor.track_variant_widgets[(code,'RNK')]['koli_pills'].count,2)
                self.assertEqual(card.property('trackProgressStage'),'boxed')
                from kart_siparis import refresh_accessible_order_widgets
                previous=app.property('alfa_colorblind')
                previous_theme=app.property('alfa_theme')
                try:
                    app.setProperty('alfa_colorblind',True)
                    app.setProperty('alfa_theme','koyu')
                    refresh_accessible_order_widgets()
                    self.assertIn('#00dfff',card.styleSheet())
                    self.assertEqual(card.property('trackProgressStage'),'boxed')
                finally:
                    app.setProperty('alfa_colorblind',previous)
                    app.setProperty('alfa_theme',previous_theme)
                    refresh_accessible_order_widgets()
                self.assertEqual(items['SB']['koli'],0)
                again=SiparisEditor(db,covers,order['id'],lambda:None,mode='track')
                self.assertEqual(again.print_filter.currentData(),'RNK')
                editor.only_unboxed.setChecked(False)
                editor.print_filter.buttons['all'].click()
                self.assertEqual(card.property('trackProgressStage'),'partial_boxed')
                self.assertIn('3px dashed',card.styleSheet())
                self.assertEqual(pills.accessibleName(),'Hazırlandı: 2/2 kitap')
                self.assertFalse(editor.track_variant_widgets[(code,'SB')]['frame'].isHidden())
                self.assertFalse(editor.track_variant_widgets[(code,'RNK')]['frame'].isHidden())
                pool=SiparisKitapHavuzu(db,covers,lambda _:None)
                self.assertEqual(pool.rows_data[0]['sb'],2)
                self.assertEqual(pool.rows_data[0]['rnk'],2)
                pool.print_filter.setCurrentIndex(pool.print_filter.findData('RNK'))
                self.assertEqual(pool.rows_data[0]['sb'],0)
                self.assertEqual(pool.rows_data[0]['rnk'],2)
                self.assertEqual(set(pool._card_states[code]['variants']),{'rnk'})
                card=pool._card_states[code]['card']
                pool.refresh()
                self.assertIs(pool._card_states[code]['card'],card)
                pool.print_filter.setCurrentIndex(pool.print_filter.findData('all'))
                self.assertEqual(set(pool._card_states[code]['variants']),{'sb','rnk'})
            finally:
                for window in (pool,again,editor):
                    if window is None:continue
                    window.close()
                    window.deleteLater()
                QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
                app.processEvents()

    def test_completed_date_filter_uses_selected_date_field(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from pathlib import Path
        from datetime import date, timedelta
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QCoreApplication, QEvent
        from database import ERPDatabase
        from widgets import Covers
        from ekran_siparis import SiparisView
        root=Path(__file__).resolve().parents[1]
        app=QApplication.instance() or QApplication(['alfa-dates-ci'])
        with tempfile.TemporaryDirectory(prefix='alfa_dates_') as data:
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=data)
            code=next(iter(db.katalog))
            order=db.yeni_siparis_olustur(
                {'kod':'CI-DATE','platform':'Manuel','ciro':50,'siparis_turu':''},
                [{'kod':code,'tur':'SB','adet':1,'hazir':0,'koli':0}])
            created=(date.today()-timedelta(days=5)).isoformat()
            completed=date.today().isoformat()
            order.update(durum='tamamlandi',tarih=created+'T08:00:00',
                         tamamlanma_tarihi=completed+'T11:00:00')
            view=SiparisView(db,Covers(db,root),admin_mode=True)
            try:
                view.change_status('tamamlandi')
                view.date_mode.setCurrentIndex(view.date_mode.findData('completed'))
                self.assertIn(completed,view.dates())
                view.set_range(completed,completed)
                self.assertEqual([o['id'] for o in view.filtered()],[order['id']])
                view.date_mode.setCurrentIndex(view.date_mode.findData('created'))
                self.assertIn(created,view.dates())
                view.set_range(completed,completed)
                self.assertEqual(view.filtered(),[])
                view.set_range(created,created)
                self.assertEqual([o['id'] for o in view.filtered()],[order['id']])
                order['tamamlanma_tarihi']=created+'T11:00:00'
                self.assertTrue(view.focus_order(order['id']))
                self.assertTrue(view._archive_open)
                order['iade_tarihi']=completed+'T12:00:00'
                self.assertTrue(view.focus_order(order['id']))
                self.assertTrue(view._returns_open)
                self.assertEqual([o['id'] for o in view.filtered()],[order['id']])
            finally:
                view.close()
                view.deleteLater()
                QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
                app.processEvents()


    def test_accounting_report_renders_daily_table_with_refund_and_unknown(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from pathlib import Path
        from datetime import date, timedelta
        from PySide6.QtWidgets import QApplication, QTableWidget, QPushButton
        from PySide6.QtCore import QCoreApplication, QEvent
        from database import ERPDatabase
        from ekran_analitik import AnalitikView
        from muhasebe_veri import financial_rows, completion_fingerprints
        app=QApplication.instance() or QApplication(['alfa-accounting-report-ci'])
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix='alfa_accounting_ci_') as data:
            db=ERPDatabase(root/'KİTAPS.xlsx',data_dir=data)
            code=next(iter(db.katalog))
            day=date.today()-timedelta(days=1)
            day_key=day.isoformat()
            today=date.today().isoformat()
            orders=[]
            for label,amount,key in (('REFUND',565,day_key),('OTHER',36042,day_key),('LEGACY',100,today)):
                o=db.yeni_siparis_olustur(
                    {'kod':'CI-'+label,'platform':'Manuel','ciro':amount,'siparis_turu':''},
                    [{'kod':code,'tur':'SB','adet':1,'hazir':1,'koli':1}])
                o.update(durum='tamamlandi',tamamlanma_tarihi=key+'T11:00:00')
                orders.append(o)
            opened=[]
            view=AnalitikView(db,opened.append,owner_edition=True)
            try:
                view.payments.set_paid([day_key],True,completion_fingerprints(db),financial_rows(db.siparisler))
                view.payments.set_paid([today],True,{today:'old-unknown-signature'})
                orders[0]['iade_tarihi']=today+'T12:00:00'
                view.start=day
                view.end=date.today()
                view._refresh_normal_now()
                view._report_timer.stop()
                # Call synchronously so exceptions fail unittest rather than
                # being swallowed by a Qt timer callback or sys.excepthook.
                view._render_report()
                tables=[t for t in view.result_content.findChildren(QTableWidget)
                        if t.columnCount()==7 and t.horizontalHeaderItem(6).text()=='Açık fark']
                self.assertEqual(len(tables),1)
                table=tables[0]
                actual={table.item(i,0).text(): (table.item(i,5).text(),table.item(i,6).text())
                        for i in range(table.rowCount())}
                self.assertEqual(actual[day_key][0],'FARK VAR')
                self.assertIn('-565',actual[day_key][1])
                self.assertEqual(actual[today],('ÖNCEKİ TUTAR ?','—'))
                cards=[w for w in view.result_content.findChildren(QPushButton)
                       if w.objectName()=='AccountingAdjustmentCard' and 'İade edildi' in w.text()]
                self.assertEqual(len(cards),1)
                cards[0].click()
                self.assertEqual(opened,[orders[0]['id']])
                from ekran_analitik import RevenuePill
                from PySide6.QtTest import QTest
                from PySide6.QtCore import Qt
                pills=view.result_content.findChildren(RevenuePill)
                net=next(p for p in pills if p._details is not None)
                self.assertTrue(net._details.isHidden())
                self.assertIn('İade kesintisi',net._details.text())
                self.assertIn('565.00',net._details.text())
                QTest.mouseClick(net,Qt.MouseButton.LeftButton)
                self.assertFalse(net._details.isHidden())
            finally:
                view.close()
                view.deleteLater()
                QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
                app.processEvents()


if __name__=='__main__':
    unittest.main()
