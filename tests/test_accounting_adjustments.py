"""Signed differences must not reopen or double count entire settled days."""
import copy
import tempfile
import unittest
from muhasebe_veri import PaymentDays,financial_rows,payment_balance,snapshot_net
from rtdb_owner_admin import _payment
from alfa_rtdb import DeviceError

DAY='2026-12-03'


def order(key,amount,**extra):
    return dict(id=key,durum='tamamlandi',tamamlanma_tarihi=DAY,ciro=amount,**extra)


class AccountingDifferenceTests(unittest.TestCase):
    def test_return_and_late_shipping_keep_original_paid_total(self):
        orders=[order('a',4700,platform='Açık adres'),order('b',300)]
        with tempfile.TemporaryDirectory() as folder:
            p=PaymentDays(folder)
            p.set_paid([DAY],True,{DAY:'old'},financial_rows(orders))
            orders[0]['kargo_ucreti']=50
            orders[1]['iade_tarihi']=DAY
            rows=financial_rows(orders)
            p=PaymentDays(folder)
            b=payment_balance(p,DAY,rows[DAY],'new')
            self.assertEqual((b['paid'],b['delta'],b['review']),(500000,-35000,True))
            self.assertEqual(b['changes']['a']['delta'],-5000)
            self.assertEqual(b['changes']['b']['delta'],-30000)
            self.assertEqual(b['paid']+b['delta'],snapshot_net(rows[DAY]))
            self.assertNotIn(DAY,p.effective_paid({DAY:'new'},rows))
            p.set_paid([DAY],True,{DAY:'new'},rows)
            b=payment_balance(PaymentDays(folder),DAY,rows[DAY],'new')
            self.assertEqual((b['paid'],b['delta'],b['review']),(465000,0,False))

    def test_already_paid_shipping_is_not_deducted_again_on_refund(self):
        orders=[order('a',36042,platform='Açık adres',kargo_ucreti=111),
                order('b',565)]
        with tempfile.TemporaryDirectory() as folder:
            p=PaymentDays(folder)
            p.set_paid([DAY],True,{DAY:'old'},financial_rows(orders))
            orders[1]['iade_tarihi']=DAY
            rows=financial_rows(orders)
            b=payment_balance(p,DAY,rows[DAY],'new')
            self.assertEqual((b['paid'],b['delta']),(3649600,-56500))
            self.assertEqual(set(b['changes']),{'b'})

    def test_amount_only_legacy_correction_preserves_order_data(self):
        with tempfile.TemporaryDirectory() as folder:
            p=PaymentDays(folder)
            p.set_paid([DAY],True,{DAY:'old'})
            rows=financial_rows([order('a',36042,kargo_ucreti=111)])
            p.set_paid([DAY],True,{DAY:'new'},rows,{DAY:3604200})
            p.set_paid([DAY],True,{DAY:'new'},rows,{DAY:3649600})
            b=payment_balance(PaymentDays(folder),DAY,rows[DAY],'new')
            self.assertEqual((b['paid'],b['delta']),(3649600,-56500))
            self.assertFalse(b['breakdown_known'])

    def test_new_order_positive_delta_and_progress_only_no_difference(self):
        rows=[order('a',100)]
        with tempfile.TemporaryDirectory() as folder:
            p=PaymentDays(folder)
            p.set_paid([DAY],True,{DAY:'old'},financial_rows(rows))
            rows[0]['kitaplar']=[{'kod':'1','hazir':1}]
            self.assertFalse(payment_balance(p,DAY,financial_rows(rows)[DAY],'other')['review'])
            rows.append(order('b',200))
            self.assertEqual(payment_balance(p,DAY,financial_rows(rows)[DAY],'new')['delta'],20000)
            self.assertEqual(payment_balance(p,DAY,{},'')['delta'],-10000)

    def test_legacy_unknown_never_invents_paid_amount(self):
        with tempfile.TemporaryDirectory() as folder:
            p=PaymentDays(folder)
            p.set_paid([DAY],True,{DAY:'old'})
            rows=financial_rows([order('a',700)])
            self.assertTrue(payment_balance(p,DAY,rows[DAY],'new')['unknown'])
            self.assertEqual(payment_balance(p,DAY,rows[DAY],'old')['paid'],70000)
            p.set_paid([DAY],True,{DAY:'new'},rows,{DAY:100000})
            b=payment_balance(PaymentDays(folder),DAY,rows[DAY],'new')
            self.assertEqual((b['paid'],b['delta']),(100000,-30000))


class FakeClient:
    def __init__(self):
        self.data={'orders':{'a':{'status':'tamamlandi','gross_amount':700,
                    'completed_at':DAY+'T12:00:00+00:00'}},
                   'accounting':{'row':{'id':'row','accounting_day':DAY,
                    'paid':True,'completion_fingerprint':'old','settled_net_cents':100000,
                    'updated_at':'old'}}}
        self.writes=0
    def _get(self,path):
        node=self.data
        for key in path.split('/'):
            node=node.get(key) if isinstance(node,dict) else None
        return copy.deepcopy(node)
    def _request(self,method,path,body=None,**kw):
        if method=='GET':return self._get(path),'etag',{}
        if method=='PUT':
            if kw.get('match')!='etag':raise AssertionError('missing conditional write')
            key=path.split('/')[-1]
            self.data['accounting'][key]=copy.deepcopy(body)
            self.writes+=1
            return body,'etag',{}
        raise AssertionError(method)
    def _bump(self,*_):pass


class CloudPaymentTests(unittest.TestCase):
    def test_reapproval_allows_changed_old_fingerprint(self):
        client=FakeClient()
        current=financial_rows([order('a',700)])
        expected={DAY:client._get('accounting/row')}
        result=_payment(client,[DAY],True,{DAY:'new'},current,expected)
        self.assertEqual(result['accounting_days'][0]['settled_net_cents'],70000)
        self.assertEqual(result['accounting_days'][0]['completion_fingerprint'],'new')
        self.assertEqual(client.writes,1)

    def test_stale_preview_and_concurrent_approval_do_not_write(self):
        client=FakeClient()
        expected={DAY:client._get('accounting/row')}
        for current,old in ((financial_rows([order('a',999)]),expected),
                            (financial_rows([order('a',700)]),{DAY:None})):
            with self.assertRaises(DeviceError):
                _payment(client,[DAY],True,{DAY:'new'},current,old)
        self.assertEqual(client.writes,0)


class LegacyRecoveryTests(unittest.TestCase):
    def test_verified_return_and_shipping_history_reconstructs_original(self):
        from muhasebe_veri import recover_legacy_snapshot, completion_fingerprints
        initial=[order('a',565,bulut_id='a',kitaplar=[]),
                 order('b',36042,bulut_id='b',kitaplar=[],platform='Açık adres')]
        class DB:
            siparisler=initial
            @staticmethod
            def siparis_durumu(row):return row['durum']
        signature=completion_fingerprints(DB())[DAY]
        later=copy.deepcopy(initial)
        later[0]['iade_tarihi']=DAY+'T14:00:00+00:00'
        later[1].update(kargo_ucreti=111.0,kargo_turu='acik_adres')
        approved=DAY+'T13:00:00+00:00'
        source={
            'a':{'completed_at':DAY+'T12:00:00+00:00','event_log':{
                'r':{'action':'order_return','created_at':DAY+'T14:00:00+00:00',
                     'details':{'before':None,'after':later[0]['iade_tarihi']}}}},
            'b':{'completed_at':DAY+'T12:00:00+00:00','event_log':{
                's':{'action':'shipping_fee_edit','created_at':DAY+'T15:00:00+00:00',
                     'details':{'before':None,'after':111.0}}}}}
        restored=recover_legacy_snapshot(DAY,signature,approved,later,source)
        self.assertEqual(snapshot_net(restored),3660700)
        self.assertEqual(snapshot_net(financial_rows(later)[DAY])-snapshot_net(restored),-67600)
        self.assertEqual(later[1]['kargo_ucreti'],111.0)
        self.assertIsNone(recover_legacy_snapshot(DAY,'wrong',approved,later,source))
        source['b']['event_log'].clear()
        self.assertIsNone(recover_legacy_snapshot(DAY,signature,approved,later,source))

    def test_unknown_html_totals_not_reported_as_zero(self):
        from muhasebe_veri import completed_summary,html_report
        class DB:
            katalog={}
            siparisler=[order('a',700,kitaplar=[])]
            @staticmethod
            def siparis_durumu(row):return row['durum']
        data=completed_summary(DB(),DAY,DAY)
        balance={DAY:{'paid':None,'delta':None,'unknown':True,'review':True,'changes':{}}}
        report=html_report(data,set(),{DAY},balance)
        self.assertIn('Ödenen ciro · iade/kargo sonrası</small><strong>—',report)
        self.assertIn('Ödenmeyen ciro · iade/kargo sonrası</small><strong>—',report)
        self.assertIn('ÖNCEKİ TUTAR BİLİNMİYOR',report)
