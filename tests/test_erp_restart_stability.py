import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from database import ERPDatabase
from alfa_hatalar import native_crash_kind


class RestartTests(unittest.TestCase):
    def test_catalog_restart_and_server_authority(self):
        with tempfile.TemporaryDirectory() as folder:
            def start(uid):
                db=ERPDatabase.__new__(ERPDatabase)
                db.siparis_dosyasi=str(Path(folder)/'orders.json')
                db.cloud_epoch='a'
                db.cloud_catalog_revision=None
                db.katalog={}
                db.kitaplar=[]
                db.gruplar={}
                db.restore_catalog_cache(uid)
                return db
            data=dict(catalog_revision=5,books=[dict(code='1',name='Yeni',is_active=True,page_count=0)])
            start('one').apply_cloud_catalog(data)
            self.assertFalse(start('other').katalog)
            db=start('one')
            self.assertEqual(db.katalog['1']['sayfa'],0)
            data['books'][0]['page_count']=140
            self.assertTrue(db.apply_cloud_catalog(data))
            self.assertEqual(db.katalog['1']['sayfa'],140)
            db._catalog_file.write_text('{',encoding='utf-8')
            self.assertFalse(start('one').katalog)

    def test_warm_start_skips_excel(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(ERPDatabase,'katalog_yukle') as read:
                db=ERPDatabase(data_dir=folder,catalog_uid='one')
                read.assert_called_once()
                db.apply_cloud_catalog(dict(catalog_revision=7,books=[
                    dict(code='12',name='Test',page_count=100,is_active=True)]))
                read.reset_mock()
                warm=ERPDatabase(data_dir=folder,catalog_uid='one')
                read.assert_not_called()
                self.assertEqual(warm.katalog['12']['sayfa'],100)

    def test_codes(self):
        self.assertEqual(native_crash_kind('Windows fatal exception: code 0x8001010e'),'NativeCrash_COMWrongThread')

    def test_active_detail_uses_saveable_editor(self):
        from ekran_derleme_havuzu import DerlemeHavuzuView
        view=SimpleNamespace(selected=lambda:[{'completed_at':None}],_worker=None,edit_selected=Mock())
        DerlemeHavuzuView.show_detail(view)
        view.edit_selected.assert_called_once_with()
