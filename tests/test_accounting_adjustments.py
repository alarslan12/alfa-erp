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
