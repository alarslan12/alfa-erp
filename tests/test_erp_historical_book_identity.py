"""No Firebase writes: historical order identity survives catalog re-numbering."""
import copy
import tempfile
import unittest
from pathlib import Path
from database import ERPDatabase
from muhasebe_veri import completion_fingerprints
from widgets import Covers


ROOT=Path(__file__).resolve().parents[1]


class HistoricalBookIdentityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=ERPDatabase(ROOT/'KİTAPS.xlsx',data_dir=self.tmp.name)
        self.db.cloud_epoch='history-epoch'
        self.order={'id':'historical','status':'tamamlandi','created_at':'2026-12-10T10:00:00Z',
                    'completed_at':'2026-12-10T12:00:00Z','gross_amount':100,
                    'shipping_reference':'TEST','version':4,'order_number':1}
        self.line={'order_id':'historical','book_code':'10','book_name_snapshot':'DUS Protetik Diş Tedavisi',
                   'page_count_snapshot':120,'quantity':2,'prepared_count':2,'boxed_count':2,'print_type':'SB'}
        self.catalog=[self.book('10','Tamamen farklı kitap',800),self.book('52','DUS Protetik',121)]

    @staticmethod
    def book(code,title,pages):
        return {'code':code,'name':title,'page_count':pages,'is_active':True,'group_name':'DUS'}

    def payload(self,lines=None,revision=1,books=None):
        return {'epoch':'history-epoch','orders':[self.order],
                'items':[self.line] if lines is None else lines,
                'catalog_revision':revision,'books':self.catalog if books is None else books}

    def import_order(self):
        self.db.apply_cloud_snapshot(self.payload())
        return self.db.siparisler[0]

    def test_cached_order_enriched_without_mutating_paid_day_or_outbox(self):
        # Reproduce the previous release: the cache has only raw old codes.
        from mobil_siparis_donusum import convert_mobile_order
        old=convert_mobile_order(self.order,[self.line],{'10':{'sayfa':120}})
        old['id']=1
        self.db.siparisler=[old]
        before=completion_fingerprints(self.db)
        original=copy.deepcopy(old['kitaplar'])
        self.db.cloud_api=object()
        changes=self.db.apply_cloud_snapshot(self.payload())
        self.assertIn(1,changes)
        group=self.db.siparis_gruplari(old)[0]
        self.assertEqual(group['isim'],'DUS Protetik Diş Tedavisi')
        self.assertEqual(group['kod'],'10')
        self.assertEqual(group['guncel_kod'],'52')
        self.assertEqual(group['sayfa_birim'],120)
        self.assertEqual(self.db.siparis_ozeti(old)['sayfa'],240)
        self.assertEqual(old['kitaplar'],original)
        self.assertEqual(completion_fingerprints(self.db),before)
        self.assertEqual(self.db.pending_count,0)
        self.assertNotIn('kitap_gecmis_kimlikleri',self.db._business(old))
        self.assertEqual(self.db.order_output_rows(old)[0]['kod'],'52')
        self.assertEqual(self.db.apply_cloud_snapshot(self.payload()),[])

    def test_catalog_only_sync_reprojects_without_changing_history(self):
        order=self.import_order()
        before=completion_fingerprints(self.db)
        sig=self.db.order_book_display_signature(order)
        self.db.apply_cloud_snapshot({'epoch':'history-epoch','catalog_revision':2,'books':[
            self.book('52','Yeni başka kitap',100),self.book('88','DUS Protetik',125)]})
        self.assertNotEqual(self.db.order_book_display_signature(order),sig)
        self.assertEqual(self.db.order_output_rows(order)[0]['kod'],'88')
        self.assertEqual(completion_fingerprints(self.db),before)

    def test_retired_unknown_and_ambiguous_books_never_get_wrong_covers_or_pdf(self):
        order=self.import_order()
        covers=Covers(self.db,self.tmp.name)
        (covers.user/'10.png').write_bytes(b'not the original book')
        for i,books in enumerate(([self.book('10','Unrelated',5)],
             [self.book('10','DUS Protetik',120),self.book('52','DUS Protetik',120)]),2):
            self.db.apply_cloud_snapshot({'epoch':'history-epoch','catalog_revision':i,'books':books})
            info=self.db.siparis_gruplari(order)[0]['kitap']
            self.assertEqual(info['isim'],'DUS Protetik Diş Tedavisi')
            self.assertTrue(info['eslesme_bekliyor'])
            self.assertIsNone(covers.path(info))
            with self.assertRaises(ValueError):self.db.order_output_rows(order)
        # A retired raw code must not block a brand-new workstation's full sync.
        self.db.siparisler=[]
        self.db.apply_cloud_snapshot(self.payload(revision=4,books=[self.book('52','DUS Protetik',121)]))
        self.assertEqual(self.db.order_output_rows(self.db.siparisler[0])[0]['kod'],'52')

    def test_original_page_counts_per_print_variant_and_unknown_snapshot(self):
        color={**self.line,'print_type':'RNK','page_count_snapshot':150}
        self.db.apply_cloud_snapshot(self.payload(lines=[self.line,color]))
        order=self.db.siparisler[0]
        self.assertEqual(self.db.siparis_ozeti(order)['sayfa'],540)
        self.assertEqual([i['sayfa_birim'] for i in self.db.order_output_rows(order)],[120,150])
        # No name = no safe evidence that a reused code still identifies the book.
        self.db.siparisler=[]
        self.db.apply_cloud_snapshot(self.payload(lines=[{**self.line,'book_name_snapshot':'10'}]))
        unknown=self.db.siparisler[0]
        self.assertTrue(self.db.siparis_gruplari(unknown)[0]['kitap']['eslesme_bekliyor'])
        with self.assertRaises(ValueError):self.db.order_output_rows(unknown)

    def test_same_code_but_different_old_titles_never_relabel(self):
        order=self.import_order()
        order['durum']='aktif'
        with self.assertRaisesRegex(ValueError,'Eski kitap kodları'):
            self.db.siparis_duzenle(order,{**order},[{**order['kitaplar'][0],'adet':3}])
        self.assertEqual(order['kitaplar'][0]['adet'],2)
        self.assertEqual(self.db.order_output_rows(order)[0]['kod'],'52')

    def test_reused_number_in_different_orders_is_not_one_book(self):
        order=self.import_order()
        new={**self.order,'id':'new','order_number':2}
        line={**self.line,'order_id':'new','book_name_snapshot':'Tamamen farklı kitap','page_count_snapshot':800}
        payload=self.payload(lines=[self.line,line])
        payload['orders']=[self.order,new]
        self.db.apply_cloud_snapshot(payload)
        self.assertEqual([self.db.siparis_gruplari(o)[0]['guncel_kod'] for o in self.db.siparisler],['52','10'])
        self.assertEqual(self.db.siparisler[0]['kitaplar'][0]['kod'],'10')
        self.assertEqual(self.db.siparisler[1]['kitaplar'][0]['kod'],'10')


if __name__=='__main__':
    unittest.main()
