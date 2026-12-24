"""Local outsourcing order store and ZIP regression tests (no network)."""
from pathlib import Path
import tempfile
import sqlite3
from contextlib import closing
import json
import unittest
from decimal import Decimal
from zipfile import ZipFile

from siparis_derle import derle_siparis
from siparis_derleme_havuzu import DerlemeHavuzu, compile_snapshot, order_totals, local_label, fason_totals, spiral_kurus


class DerlemeHavuzuTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.store = DerlemeHavuzu(self.root)
        self.catalog = {'11': {'isim': 'Kitap 11', 'sayfa': 120, 'renkli_opsiyon': True},
                        '12': {'isim': 'Kitap 12', 'sayfa': 50, 'renkli_opsiyon': False}}
        self.items = [{'kod': '11', 'tur': 'SB', 'adet': 2},
                      {'kod': '11', 'tur': 'RNK', 'adet': 1}]

    def add(self, price=100):
        return self.store.add({'kod': 'REF', 'siparis_turu':'Telafi Sipariş' if price==0 else 'Normal Sipariş', 'ciro': price, 'order_note': 'Fason notu'},
                              self.items, self.catalog)

    def test_separate_persistent_groups_and_snapshot_totals(self):
        self.assertEqual(self.add('100,25'), 1)
        self.assertEqual(self.add('10.10'), 2)
        self.assertEqual(order_totals(self.store.list()), dict(
            siparis=2, kitap=6, sayfa=720, ciro_kurus=11035))
        self.store.set_completed(1, True)
        self.catalog['11']['sayfa'] = 900
        reopened = DerlemeHavuzu(self.root)
        self.assertEqual(order_totals(reopened.list()), dict(
            siparis=1, kitap=3, sayfa=360, ciro_kurus=1010))
        self.assertEqual(order_totals(reopened.list(True)), dict(
            siparis=1, kitap=3, sayfa=360, ciro_kurus=10025))
        self.assertTrue(reopened.get(1)['completed_at'])
        self.assertNotIn('hazir', reopened.get(1)['kitaplar'][0])
        self.assertNotIn('koli', reopened.get(1)['kitaplar'][0])
        reopened.set_completed(1, False)
        self.assertEqual(len(reopened.list()), 2)
        self.assertEqual(reopened.list(True), [])
        self.assertEqual([p.name for p in self.root.iterdir()], ['owner_derleme'])

    def test_bulk_completion_is_atomic_and_id_not_reused(self):
        one, two = self.add(), self.add()
        with self.assertRaises(ValueError):
            self.store.set_completed_many([one, 9999], True)
        self.assertEqual(len(self.store.list()), 2)
        self.store.set_completed_many([one, two], True)
        self.assertEqual(len(self.store.list(True)), 2)
        self.assertEqual(self.add(), 3)

    def test_zip_does_not_complete_order_and_uses_separate_name(self):
        sid = self.add()
        pdfs = self.root / 'pdfs'
        pdfs.mkdir()
        desktop = self.root / 'desktop'
        desktop.mkdir()
        (pdfs / '11.pdf').write_bytes(b'%PDF-1.4\nexample')
        order, catalog = compile_snapshot(self.store.get(sid))
        path = derle_siparis(order, catalog, pdfs, desktop)
        self.store.record_zip(sid, path)
        self.assertEqual(path.name, 'D001.zip')
        with ZipFile(path) as archive:
            note = archive.read('BASKI_TALIMATI.txt').decode('utf-8-sig')
            self.assertIn('Sipariş Kodu: D001', note)
            self.assertIn('Toplam Sayfa Sayısı: 360', note)
            self.assertIn('Toplam Kitap Sayısı: 3', note)
            self.assertIn('Fason notu', note)
        self.assertEqual(len(self.store.list()), 1)
        self.assertTrue(self.store.get(sid)['last_zip_at'])
        self.assertIsNone(self.store.get(sid)['completed_at'])

    def test_invalid_orders_leave_no_rows(self):
        for info, items in [
            ({'kod':'REF','ciro': 'NaN'}, self.items),
            ({'kod':'REF','ciro': -1}, self.items),
            ({'kod':'REF','ciro': 10}, []),
            ({'kod':'REF','ciro': 10}, [{'kod': '12', 'tur': 'RNK', 'adet': 1}]),
        ]:
            with self.assertRaises(ValueError):
                self.store.add(info, items, self.catalog)
        self.assertEqual(self.store.list(), [])

    def test_edit_preserves_snapshot_and_invalidates_stale_zip(self):
        sid = self.add()
        self.store.record_zip(sid, 'old.zip')
        old = self.store.get(sid)
        self.catalog['11']['sayfa'] = 900
        self.store.update(sid, {'kod': 'REF', 'ciro': 150, 'order_note': 'Yeni'},
                          [{'kod': '11', 'tur': 'SB', 'adet': 3},
                           {'kod': '12', 'tur': 'SB', 'adet': 2}],
                          self.catalog, expected=old)
        edited = self.store.get(sid)
        self.assertEqual(edited['created_at'], old['created_at'])
        self.assertEqual(order_totals([edited]), dict(
            siparis=1, kitap=5, sayfa=460, ciro_kurus=15000))
        self.assertIsNone(edited['last_zip_at'])
        self.assertIsNone(edited['last_zip_path'])
        with self.assertRaises(ValueError):
            self.store.record_zip(sid, 'stale.zip', expected=old)
        self.store.record_zip(sid, 'current.zip', expected=edited)
        with self.assertRaises(ValueError):
            self.store.update(sid, {'kod':'REF','ciro': 1}, self.items, self.catalog, expected=old)
        self.assertEqual(self.store.get(sid)['last_zip_path'], 'current.zip')

    def test_soft_delete_atomic_and_does_not_reuse_number(self):
        first, second = self.add(), self.add()
        self.store.set_completed(second, True)
        with self.assertRaises(ValueError):
            self.store.delete_many([first, 9999])
        self.assertEqual(len(self.store.list()), 1)
        self.store.delete_many([first, second])
        self.assertEqual(self.store.list(), [])
        self.assertEqual(self.store.list(True), [])
        with self.assertRaises(ValueError):
            self.store.get(first)
        with closing(sqlite3.connect(self.store.path)) as db, db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM orders WHERE deleted_at IS NOT NULL').fetchone()[0], 2)
        self.assertEqual(self.add(), 3)
        self.assertEqual(local_label(3), 'D003')
        self.assertEqual(local_label(1000), 'D1000')

    def test_existing_v220_database_migrates_without_changing_rows(self):
        with closing(sqlite3.connect(self.store.path)) as db, db:
            for col in ('deleted_at', 'tarife', 'fasoncu', 'telafi'):
                db.execute(f'ALTER TABLE orders DROP COLUMN {col}')
            db.execute("""INSERT INTO orders (id, kod, ciro_kurus, order_note, kitaplar, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)""",
                       (7, 'OLD', 500, 'Not', json.dumps([dict(kod='11', tur='SB', adet=1,
                          isim='Kitap 11', sayfa=120, sayfa_birim=120)]), '2026-11-28T12:00:00'))
        reopened = DerlemeHavuzu(self.root)
        self.assertEqual(local_label(reopened.get(7)['id']), 'D007')
        self.assertEqual(reopened.get(7)['kod'], 'OLD')
        self.assertIsNone(reopened.get(7)['fasoncu'])
        self.assertIsNone(reopened.get(7)['tarife'])
        self.assertEqual(reopened.add({'kod':'REF','ciro': 1}, self.items, self.catalog), 8)

    def test_order_save_failure_does_not_queue_a_missing_order(self):
        from database import ERPDatabase
        from unittest.mock import patch
        db = ERPDatabase(data_dir=self.root)
        db.katalog = self.catalog
        db.cloud_api = object()
        write = db._atomik_json_yaz

        def fail_orders(path, data):
            if path == db.siparis_dosyasi:
                raise OSError('disk full')
            write(path, data)

        with patch.object(db, '_atomik_json_yaz', side_effect=fail_orders):
            with self.assertRaises(OSError):
                db.yeni_siparis_olustur(dict(kod='A', ciro=5), self.items)
        self.assertFalse(db.siparisler)
        self.assertEqual(db.pending_count, 0)
        self.assertFalse(json.loads(db._pending_file.read_text('utf-8'))['edits'])
        created = db.yeni_siparis_olustur(dict(kod='A', ciro=5), self.items)
        reopened = ERPDatabase(data_dir=self.root)
        self.assertEqual(reopened.siparisler[0]['id'], created['id'])
        self.assertEqual(reopened.pending_count, 1)

    def test_required_fields_for_both_destinations(self):
        from database import ERPDatabase
        for code, value in [(' ', 1), (None, 1), ('OK', None), ('OK', 0), ('OK', 'bad')]:
            data = dict(kod=code, ciro=value)
            with self.assertRaises(ValueError):
                self.store.add(data, self.items, self.catalog)
            with self.assertRaises(ValueError):
                ERPDatabase.yeni_siparis_olustur(None, data, self.items)
        self.assertEqual(self.store.list(), [])

    def test_custom_spiral_limits_half_and_frozen_history(self):
        from siparis_derleme_havuzu import DEFAULT_RATES
        custom = [*DEFAULT_RATES, 60, 100, 120]
        self.assertEqual([spiral_kurus(n, custom) for n in (1,60,61,100,101,120,121)],
                         [3000,3000,3500,3500,4000,4000,4500])
        self.store.save_vendor('Bir', custom)
        self.store.save_vendor('İki', DEFAULT_RATES)
        a, b = self.add(), self.add()
        self.store.assign([a], 'Bir')
        self.store.assign([b], 'İki')
        self.assertEqual(fason_totals(self.store.list())['spiral_kurus'], 3*(4000+3000))
        self.assertEqual(fason_totals([dict(self.store.get(a), yarim_baski=True)])['spiral_kurus'], 9000)
        self.store.set_completed(a,True)
        self.store.save_vendor('Bir', [*DEFAULT_RATES, 50, 75, 95], editing=True)
        reopened = DerlemeHavuzu(self.root)
        self.assertEqual(reopened.get(a)['tarife'], custom)
        reopened.set_completed(a,False)
        self.assertEqual(fason_totals([reopened.get(a)])['spiral_kurus'],13500)

    def test_invalid_limits_keep_vendor_and_active_order(self):
        from siparis_derleme_havuzu import DEFAULT_RATES
        self.store.save_vendor('A',DEFAULT_RATES)
        sid = self.add()
        self.store.assign([sid], 'A')
        for values in ([1], [0,2,3], [2,2,3], [10,20,15], [1,2,1000000], [1,2,3.5]):
            with self.assertRaises(ValueError):
                self.store.save_vendor('A', [*DEFAULT_RATES,*values], editing=True)
            self.assertEqual(self.store.vendors()['A'],list(DEFAULT_RATES))
            self.assertEqual(self.store.get(sid)['tarife'],list(DEFAULT_RATES))

    def test_vendor_prices_and_completion(self):
        a, b = self.add(), self.add()
        self.store.save_vendor('A', [10,20,100,200,300,400])
        self.store.save_vendor('B', [30,40,400,500,600,700])
        self.store.assign([a], 'A')
        self.store.assign([b], 'B')
        total = fason_totals(self.store.list())
        self.assertEqual(total['maliyet_kurus'], 120*(10*2+20+30*2+40)+1500)
        self.store.set_completed(a, True)
        self.store.save_vendor('A', [50]*6, editing=True)
        self.assertEqual(DerlemeHavuzu(self.root).get(a)['tarife'][0], 10)
        with self.assertRaises(ValueError):
            self.store.assign([b,a], 'A')
        self.assertEqual(self.store.get(b)['fasoncu'], 'B')
        self.store.set_completed(a, False)
        self.assertEqual(self.store.get(a)['tarife'][0], 50)
        self.store.save_vendor('A', [60]*6, editing=True)
        self.assertEqual(self.store.get(a)['tarife'][0], 60)
        self.store.assign([a], None)
        self.assertIsNone(self.store.get(a)['tarife'])

    def test_batch_vendor_directories(self):
        from siparis_derleme_havuzu import export_folder, DEFAULT_RATES
        for bad in ('../X', 'CON', 'X:', 'Atanmadı', 'A/B', 'NUL.txt'):
            with self.assertRaises(ValueError):
                self.store.save_vendor(bad, DEFAULT_RATES)
        a,b,c,d = [self.add() for _ in range(4)]
        for name, ids in [('A',[a,b]), ('B',[c])]:
            self.store.save_vendor(name, DEFAULT_RATES)
            self.store.assign(ids, name)
        (self.root/'11.pdf').write_bytes(b'%PDF-1.4\nexample')
        for order in self.store.list():
            out = export_folder(self.root, order, True)
            path = derle_siparis(*compile_snapshot(order), self.root, out)
            self.store.record_zip(order['id'], path, expected=order)
        for name, count in [('A',2), ('B',1), ('Atanmadı',1)]:
            self.assertEqual(len(list((self.root/name).glob('*.zip'))), count)
        self.store.assign([a], 'B')
        self.assertIsNone(self.store.get(a)['last_zip_path'])

    def test_spiral_tariff_boundaries(self):
        for pages, expected in [(1, 3000), (299, 3000), (300, 3000),
                                (301, 3500), (399, 3500), (400, 3500),
                                (401, 4000), (499, 4000), (500, 4500), (501, 4500)]:
            with self.subTest(pages=pages):
                self.assertEqual(spiral_kurus(pages), expected)
        with self.assertRaises(ValueError):
            spiral_kurus(0)

    def test_fason_cost_per_copy_and_page_type(self):
        sid = self.add(600)
        totals = fason_totals(self.store.list())
        self.assertEqual(totals['sb_sayfa'], 240)
        self.assertEqual(totals['rnk_sayfa'], 120)
        self.assertEqual(totals['kitap'], 3)
        self.assertEqual(totals['sb_maliyet_kurus'], 10800)
        self.assertEqual(totals['rnk_maliyet_kurus'], 6600)
        self.assertEqual(totals['spiral_kurus'], 9000)
        self.assertEqual(totals['maliyet_kurus'], 26400)
        self.assertEqual(totals['kar_kurus'], 33600)
        self.assertEqual(totals['kar_marji'], Decimal(56))
        self.catalog['11']['sayfa'] = 1000
        self.assertEqual(fason_totals(self.store.list()), totals)
        self.store.set_completed(sid, True)
        self.assertEqual(fason_totals(self.store.list())['maliyet_kurus'], 0)
        self.assertEqual(fason_totals(self.store.list(True)), totals)

    def test_group_margin_uses_total_revenue_and_cost(self):
        self.add(600)
        self.add(200)
        totals = fason_totals(self.store.list())
        self.assertEqual(totals['maliyet_kurus'], 52800)
        self.assertEqual(totals['kar_kurus'], 27200)
        self.assertEqual(totals['kar_marji'], Decimal(34))
        self.store.delete_many([1])
        self.assertEqual(fason_totals(self.store.list())['kar_marji'], Decimal(-32))

    def test_missing_page_counts_and_zero_revenue_do_not_invent_profit(self):
        self.add(0)
        zero = fason_totals(self.store.list())
        self.assertEqual(zero['kar_kurus'], -26400)
        self.assertIsNone(zero['kar_marji'])
        self.catalog['12']['sayfa'] = 0
        self.store.add({'kod':'REF','ciro': 100}, [{'kod': '12', 'tur': 'SB', 'adet': 2}], self.catalog)
        totals = fason_totals(self.store.list())
        self.assertEqual(totals['eksik_kitap'], 2)
        self.assertIsNone(totals['maliyet_kurus'])
        self.assertIsNone(totals['kar_kurus'])
        self.assertIsNone(totals['kar_marji'])

    def test_external_pdf_persists_and_exports_without_catalog_folder(self):
        first = self.root / 'dis.pdf'
        second = self.root / 'renkli.pdf'
        first.write_bytes(b'%PDF-1.4\nfirst source')
        second.write_bytes(b'%PDF-1.4\nsecond source')
        files = [dict(path=first, tur='SB', adet=2, pages=300),
                 dict(path=second, tur='RNK', adet=1, pages=500)]
        sid = self.store.add_external({'kod': 'EXT-REF', 'ciro': 1000}, files,
            page_counter=lambda p: 300 if b'first' in p.read_bytes() else 500)
        saved = self.store.get(sid)
        self.assertTrue(all(i['external_pdf'] for i in saved['kitaplar']))
        totals = fason_totals([saved])
        self.assertEqual((totals['kitap'], totals['sb_sayfa'], totals['rnk_sayfa']), (3,600,500))
        self.assertEqual(totals['maliyet_kurus'], 65000)
        first.unlink()
        second.unlink()
        reopened = DerlemeHavuzu(self.root)
        desktop = self.root / 'desktop'
        desktop.mkdir()
        snapshot, catalog = compile_snapshot(reopened.get(sid))
        archive = derle_siparis(snapshot, catalog, None, desktop, external_root=reopened.external_root)
        self.assertEqual(archive.name, 'D001.zip')
        with ZipFile(archive) as z:
            names = [n for n in z.namelist() if n.endswith('.pdf')]
            self.assertEqual(len(names),2)
            self.assertEqual({z.read(n) for n in names}, {b'%PDF-1.4\nfirst source', b'%PDF-1.4\nsecond source'})
            self.assertTrue(any(n.startswith('Siyah/2 ADET') for n in names))
            self.assertTrue(any(n.startswith('Renkli/1 ADET') for n in names))
        code = saved['kitaplar'][0]['kod']
        reopened.update(sid, {'kod': 'EXT-REF', 'ciro': 900},
                        [dict(kod=code, tur='RNK', adet=3)], {}, expected=saved)
        edited = reopened.get(sid)['kitaplar'][0]
        self.assertTrue(edited['external_pdf'])
        self.assertEqual((edited['tur'], edited['adet'], edited['sayfa_birim']), ('RNK',3,300))
        reopened.delete_many([sid])
        self.assertTrue((reopened.external_root / (code+'.pdf')).is_file())

    def test_external_import_failure_keeps_originals_and_no_partial_order(self):
        source = self.root / 'ok.pdf'
        source.write_bytes(b'%PDF-1.4\noriginal')
        bad = self.root / 'bad.pdf'
        bad.write_bytes(b'not pdf')
        files = [dict(path=source, tur='SB', adet=1, pages=5),
                 dict(path=bad, tur='SB', adet=1, pages=5)]
        with self.assertRaises(ValueError):
            self.store.add_external({'kod':'REF','ciro':50},files,page_counter=lambda p:5)
        self.assertEqual(self.store.list(),[])
        self.assertEqual(list(self.store.external_root.iterdir()),[])
        self.assertTrue(source.is_file())
        self.assertTrue(bad.is_file())
        with self.assertRaises(ValueError):
            self.store.add_external({'kod':'REF','ciro':50},files[:1],page_counter=lambda p:6)
        self.assertEqual(list(self.store.external_root.iterdir()),[])
        with self.assertRaises(InterruptedError):
            self.store.add_external({'kod':'REF','ciro':50},files[:1],page_counter=lambda p:5,cancel=lambda:True)
        self.assertEqual(self.store.list(),[])
        self.assertEqual(list(self.store.external_root.iterdir()),[])

    def test_half_print_rounds_each_copy_and_changes_spiral_band(self):
        self.catalog['11']['sayfa'] = 601
        sid = self.store.add({'kod':'REF','ciro':1000,'yarim_baski':True},self.items,self.catalog)
        order = self.store.get(sid)
        self.assertEqual(order['yarim_baski'],1)
        total = fason_totals([order])
        self.assertEqual(total['sayfa'],1803)
        self.assertEqual(total['sb_sayfa'],602)
        self.assertEqual(total['rnk_sayfa'],301)
        self.assertEqual(total['baski_sayfa'],903)
        self.assertEqual(total['spiral_kurus'],10500)
        self.assertEqual(total['maliyet_kurus'],54145)
        self.store.record_zip(sid,'old.zip')
        old=self.store.get(sid)
        self.store.update(sid,{'kod':'REF','ciro':1000,'yarim_baski':False},self.items,self.catalog,expected=old)
        updated=self.store.get(sid)
        self.assertEqual(updated['yarim_baski'],0)
        self.assertEqual(updated['kitaplar'],order['kitaplar'])
        self.assertIsNone(updated['last_zip_path'])
        self.assertEqual(fason_totals([updated])['spiral_kurus'],13500)
        with self.assertRaises(ValueError):
            self.store.record_zip(sid,'stale.zip',expected=old)
        self.assertEqual(DerlemeHavuzu(self.root).get(sid)['yarim_baski'],0)

    def test_half_print_existing_db_default_and_zip_instruction(self):
        sid = self.add()
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute('ALTER TABLE orders DROP COLUMN yarim_baski')
        reopened=DerlemeHavuzu(self.root)
        old=reopened.get(sid)
        self.assertEqual(old['yarim_baski'],0)
        reopened.update(sid,{'kod':'REF','ciro':100,'yarim_baski':True},self.items,self.catalog,expected=old)
        pdfs=self.root/'pdfs'
        desktop=self.root/'desktop'
        pdfs.mkdir()
        desktop.mkdir()
        content=b'%PDF-1.4\nunchanged'
        (pdfs/'11.pdf').write_bytes(content)
        snapshot,catalog=compile_snapshot(reopened.get(sid))
        archive=derle_siparis(snapshot,catalog,pdfs,desktop)
        with ZipFile(archive) as z:
            note=z.read('BASKI_TALIMATI.txt').decode('utf-8-sig')
            self.assertIn('Toplam Sayfa Sayısı: 360',note)
            self.assertIn('Baskı yüzü sayısı: 180',note)
            self.assertIn('1 yüzde 2 sayfa',note)
            self.assertTrue(all(z.read(n)==content for n in z.namelist() if n.endswith('.pdf')))

    def test_recompile_after_half_toggle_preserves_both_valid_archives(self):
        sid=self.add()
        pdfs=self.root/'pdfs'
        desktop=self.root/'desktop'
        pdfs.mkdir()
        desktop.mkdir()
        content=b'%PDF-1.4\noriginal data'
        (pdfs/'11.pdf').write_bytes(content)
        original=self.store.get(sid)
        order,catalog=compile_snapshot(original)
        first=derle_siparis(order,catalog,pdfs,desktop)
        self.store.record_zip(sid,first,expected=original)
        original_bytes=first.read_bytes()
        self.store.update(sid,{'kod':'REF','ciro':100,'yarim_baski':True},
                          self.items,self.catalog,expected=self.store.get(sid))
        edited=self.store.get(sid)
        self.assertIsNone(edited['last_zip_path'])
        order,catalog=compile_snapshot(edited)
        second=derle_siparis(order,catalog,pdfs,desktop)
        self.store.record_zip(sid,second,expected=edited)
        self.assertEqual(second.name,'D001 (2).zip')
        self.assertEqual(first.read_bytes(),original_bytes)
        with ZipFile(second) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('Baskı yüzü sayısı: 180',z.read('BASKI_TALIMATI.txt').decode('utf-8-sig'))
            for item in z.infolist():
                if item.filename.endswith('.pdf'):
                    self.assertEqual(z.read(item),content)
                    self.assertLess(item.extract_version,45)
        self.assertEqual(self.store.get(sid)['last_zip_path'],str(second))
