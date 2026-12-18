"""Tamamlanan siparişlerin muhasebe özeti ve gün bazlı ödeme durumu.

Muhasebe dönemi tamamlanma_tarihi üzerinden belirlenir; havuz ve aktif
siparişlerden hiçbir tutar/kitap/sayfa muhasebe toplamına eklenmez.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from html import escape
import json
import os
import tempfile
import hashlib
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from analitik_veri import read_date, num, shipping_group
from siparis_arsivi import is_returned, shipping_fee_entered


def _money(value):
    """Read persisted numeric amounts, including old Turkish-format strings."""
    raw=str(value or "0").strip().replace(" ", "").replace("₺", "")
    if "," in raw and "." in raw:
        raw=(raw.replace(".", "").replace(",", ".")
             if raw.rfind(",")>raw.rfind(".") else raw.replace(",", ""))
    else:
        raw=raw.replace(",", ".")
    try:
        amount=Decimal(raw)
        return max(0.0,float(amount)) if amount.is_finite() else 0.0
    except (InvalidOperation, ValueError, OverflowError):
        return 0.0


def original_revenue(order):
    return 0.0 if shipping_group(order)=="telafi" else _money(order.get('ciro'))


def accounting_revenue(order):
    return 0.0 if is_returned(order) else original_revenue(order)


def accounting_shipping(order):
    """Known, non-negative shipping cost; refunds do not erase this expense."""
    return _money(order.get("kargo_ucreti"))


def after_shipping_revenue(order):
    """Final order revenue after returns and recorded shipping expenses."""
    return accounting_revenue(order) - accounting_shipping(order)


def cents(value):
    return int((Decimal(str(value))*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))


def financial_rows(orders):
    """Stable financial snapshot, independent of catalog/progress edits."""
    result=defaultdict(dict)
    for order in orders:
        if order.get('durum')!='tamamlandi':continue
        day=read_date(order.get('tamamlanma_tarihi'))
        if not day:continue
        key=str(order.get('bulut_id') or order.get('id'))
        result[day.isoformat()][key]={
            'gross':cents(accounting_revenue(order)),
            'shipping':cents(accounting_shipping(order)),
            'returned':is_returned(order),
            'missing':shipping_group(order) in ('telafi','acik_adres') and not shipping_fee_entered(order),
        }
    return dict(result)


def snapshot_net(rows):
    return sum(x['gross']-x['shipping'] for x in rows.values())


def payment_balance(payments, day, rows, signature):
    current=snapshot_net(rows)
    old=payments.baselines.get(day)
    marked=day in payments.paid
    if not marked:
        return {'paid':0,'delta':current,'review':False,'unknown':False,'changes':{}}
    if old is None:
        if payments.snapshots.get(day)==signature and signature:
            old={'net':current,'orders':rows}
        elif not payments.snapshots.get(day):
            # Legacy approvals with no signature also have no reliable amount.
            return {'paid':None,'delta':None,'review':True,'unknown':True,'changes':{}}
        else:
            return {'paid':None,'delta':None,'review':True,'unknown':True,'changes':{}}
    previous=old.get('orders')
    changes={}
    if isinstance(previous,dict):
        for key in sorted(set(previous)|set(rows)):
            before=previous.get(key)
            after=rows.get(key)
            if before==after:continue
            def net(x):return x['gross']-x['shipping'] if x else 0
            changes[key]={'before':before,'after':after,'delta':net(after)-net(before)}
    delta=current-old['net']
    return {'paid':old['net'],'delta':delta,'review':bool(delta or changes),
            'unknown':False,'changes':changes,'breakdown_known':isinstance(previous,dict)}


class PaymentDays:
    """Kullanıcı veri klasöründe atomik kayıt. Geçersiz dosyayı sessizce ezmez."""
    filename = 'alfa_muhasebe_gunleri.json'

    def __init__(self, data_dir):
        self.path = Path(data_dir) / self.filename
        self.paid = set()
        self.snapshots = {}
        self.baselines = {}
        self.cloud_rows = {}
        if self.path.exists():
            try:
                value = json.loads(self.path.read_text(encoding='utf-8'))
                if not isinstance(value, dict) or not isinstance(value.get('paid', []), list):
                    raise ValueError('Ödeme günleri dosyası geçersiz.')
                for value_str in value['paid']:
                    day = date.fromisoformat(value_str)
                    self.paid.add(day.isoformat())
                stored = value.get('snapshots', {})
                if not isinstance(stored, dict):
                    raise ValueError('Muhasebe kontrol dosyasında beklenmeyen imza formatı.')
                self.snapshots = {str(k):str(v) for k,v in stored.items() if k in self.paid}
                raw_baselines=value.get('baselines',{})
                if not isinstance(raw_baselines,dict):raise ValueError('Muhasebe tutar arşivi geçersiz.')
                for k,v in raw_baselines.items():
                    if not isinstance(v,dict) or type(v.get('net')) is not int or not isinstance(v.get('orders'),(dict,type(None))):
                        raise ValueError('Muhasebe tutar arşivi geçersiz.')
                self.baselines={k:v for k,v in raw_baselines.items() if k in self.paid}
            except (ValueError, OSError, TypeError) as exc:
                raise RuntimeError('Muhasebe ödeme dosyası okunamadı; eski kayıt korunuyor.') from exc

    def apply_cloud(self, rows):
        """Authoritative Firebase payment-day mirror; do not write another local copy."""
        valid=[x for x in rows if isinstance(x,dict) and x.get('accounting_day')]
        self.cloud_rows={str(x['accounting_day']):x for x in valid}
        self.paid={str(x['accounting_day']) for x in valid if x.get('paid')}
        self.baselines={str(x['accounting_day']):{'net':x['settled_net_cents'],
                        'orders':x.get('settled_orders')}
                        for x in valid if x.get('paid') and isinstance(x.get('settled_net_cents'),int)}
        self.snapshots={str(x['accounting_day']):str(x['completion_fingerprint'])
                        for x in valid if x.get('paid') and x.get('completion_fingerprint')}

    def effective_paid(self, signatures, rows=None):
        if rows is not None:
            return {day for day in self.paid if not payment_balance(self,day,rows.get(day,{}),signatures.get(day))['review']}
        # A new completed order or changed ciro/kargo invalidates a day's approval.
        return {day for day in self.paid if not self.snapshots.get(day) or
                self.snapshots[day] == signatures.get(day)}

    def set_paid(self, keys, paid, signatures=None, rows=None, legacy_baselines=None):
        keys = {date.fromisoformat(str(d)).isoformat() for d in keys}
        newer = (self.paid | keys) if paid else (self.paid - keys)
        snapshots = dict(self.snapshots)
        baselines = dict(self.baselines)
        if paid and signatures is not None:
            snapshots.update({day:signatures[day] for day in keys if day in signatures})
        elif not paid:
            for day in keys:
                snapshots.pop(day, None)
        if legacy_baselines is not None:
            for day,amount in legacy_baselines.items():
                if day not in self.paid or isinstance(baselines.get(day,{}).get('orders'),dict):raise ValueError('Doğrulanmış ödeme kaydı değiştirilemez.')
                baselines[day]={'net':int(amount),'orders':None}
            newer=self.paid.copy()
            snapshots=dict(self.snapshots)
        elif paid and rows is not None:
            baselines.update({day:{'net':snapshot_net(rows.get(day,{})),'orders':rows.get(day,{})} for day in keys})
        elif not paid:
            for day in keys:baselines.pop(day,None)
        if newer == self.paid and snapshots == self.snapshots and baselines==self.baselines:
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix='.alfa_payment_', suffix='.tmp', dir=self.path.parent)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump({'version':3, 'paid':sorted(newer), 'snapshots':snapshots,'baselines':baselines}, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        self.paid = newer
        self.snapshots = snapshots
        self.baselines = baselines
        return True


def completion_fingerprints(db):
    """Signature by completed date; a newly completed or edited order requires review."""
    groups = defaultdict(list)
    for order in db.siparisler:
        if db.siparis_durumu(order) != 'tamamlandi':
            continue
        day = read_date(order.get('tamamlanma_tarihi'))
        if day:
            groups[day.isoformat()].append((str(order.get('bulut_id') or order.get('id','')),
                order.get('ciro'),order.get('kargo_turu'),order.get('kargo_ucreti'),
                order.get('kitaplar')) + ((order['iade_tarihi'],) if is_returned(order) else ()))
    result={}
    for day,rows in groups.items():
        payload=json.dumps(sorted(rows,key=lambda row:row[0]),ensure_ascii=False,
                           sort_keys=True,default=str,separators=(',',':'))
        result[day]=hashlib.sha256(payload.encode('utf-8')).hexdigest()
    return result


def recover_legacy_snapshot(day, signature, paid_at, local_orders, remote_orders):
    """Reverse recorded post-approval financial edits, then prove the old hash.
    No approximation: missing history or nonmatching signatures return None.
    """
    import copy
    def stamp(value):
        try:
            dt=datetime.fromisoformat(str(value).replace('Z','+00:00'))
            return dt if dt.tzinfo is not None else None
        except (ValueError,TypeError):
            return None
    approved=stamp(paid_at)
    if not approved or not signature:return None
    old=[]
    for row in local_orders:
        if row.get('durum')!='tamamlandi' or str(row.get('tamamlanma_tarihi',''))[:10]!=day:continue
        uid=str(row.get('bulut_id') or '')
        source=remote_orders.get(uid)
        if not isinstance(source,dict) or source.get('deleted_at'):return None
        done=stamp(source.get('completed_at') or source.get('created_at'))
        if not done:return None
        if done>approved:continue
        reconstructed=copy.deepcopy(row)
        changes=[]
        for event in (source.get('event_log') or {}).values():
            if not isinstance(event,dict):continue
            when=stamp(event.get('created_at'))
            action=event.get('action')
            if action not in ('shipping_fee_edit','order_return','order_return_undo'):continue
            if when is None:return None
            if when>approved:changes.append((when,event))
        for _,event in sorted(changes,key=lambda x:x[0],reverse=True):
            detail=event.get('details') or {}
            if 'before' not in detail or 'after' not in detail:return None
            before=detail['before']
            if event['action']=='shipping_fee_edit':
                if reconstructed.get('kargo_ucreti')!=detail['after']:return None
                if before is None:
                    reconstructed.pop('kargo_ucreti',None)
                    reconstructed.pop('kargo_turu',None)
                else:
                    reconstructed['kargo_ucreti']=float(before)
                    kind=shipping_group(reconstructed)
                    if kind:reconstructed['kargo_turu']=kind
            else:
                if (reconstructed.get('iade_tarihi') or None)!=(detail['after'] or None):return None
                if before:reconstructed['iade_tarihi']=before
                else:reconstructed.pop('iade_tarihi',None)
        old.append(reconstructed)
    class Historical:
        siparisler=old
        @staticmethod
        def siparis_durumu(row):return row.get('durum')
    if completion_fingerprints(Historical()).get(day)!=signature:return None
    return financial_rows(old).get(day,{})


def accounting_days(db):
    """Returns completion dates and *informational* active-only creation dates."""
    completed = Counter()
    active = Counter()
    for order in db.siparisler:
        stage = db.siparis_durumu(order)
        if stage == 'tamamlandi':
            d = read_date(order.get('tamamlanma_tarihi'))
            if d:
                completed[d.isoformat()] += 1
        elif stage == 'aktif':
            d = read_date(order.get('tarih'))
            if d:
                active[d.isoformat()] += 1
    return completed, active


def completed_summary(db, start, end):
    """Report strictly of completed orders whose completion date is in [start,end]."""
    if start is None or end is None:
        raise ValueError('Rapor tarih aralığı seçilmedi.')
    start, end = sorted((date.fromisoformat(str(start)),date.fromisoformat(str(end))))
    chosen = []
    counts = Counter()
    daily = defaultdict(lambda: {'orders':0, 'gross':0.0, 'shipping':0.0, 'pages':0, 'sb':0, 'rnk':0})
    platform = defaultdict(lambda: {'orders':0,'gross':0.0,'pages':0,'books':0})
    book_totals = {}
    for order in db.siparisler:
        if db.siparis_durumu(order) != 'tamamlandi':
            continue
        completion = read_date(order.get('tamamlanma_tarihi'))
        if completion is None or not start <= completion <= end:
            continue
        chosen.append(order)
        day = daily[completion.isoformat()]
        gross = accounting_revenue(order)
        original=original_revenue(order)
        counts['gross_before_returns']+=original
        if is_returned(order):
            counts['returned_orders']+=1
            counts['returned_revenue']+=original
            day['returned_orders']=day.get('returned_orders',0)+1
            day['returned_revenue']=day.get('returned_revenue',0)+original
        group = shipping_group(order)
        ship = accounting_shipping(order)
        day['orders'] += 1; day['gross'] += gross; day['shipping'] += ship
        counts['gross'] += gross; counts['orders'] += 1
        counts['shipping'] += ship
        if group in ('telafi', 'acik_adres'):
            counts['shipping_' + group] += ship
            if not shipping_fee_entered(order):
                counts['shipping_missing'] += 1
        label = str(order.get('platform') or 'Bilinmiyor').strip() or 'Bilinmiyor'
        platform[label]['orders'] += 1; platform[label]['gross'] += gross
        for item in order.get('kitaplar', []):
            qty = max(0, int(num(item.get('adet'))))
            book = db.order_book_info(order,item) if hasattr(db,'order_book_info') else db.katalog.get(str(item.get('kod')), {})
            page = db._book_page_count(item,order) if hasattr(db,'order_book_info') else max(0, int(num(item.get('sayfa_birim') if item.get('sayfa_birim') is not None else book.get('sayfa'))))
            pages = qty * page
            kind = 'rnk' if str(item.get('tur','SB')).upper() == 'RNK' else 'sb'
            counts[kind] += qty; counts['pages_'+kind] += pages
            counts['pages'] += pages; counts['books'] += qty
            day[kind] += qty; day['pages'] += pages
            day['books'] = day.get('books', 0) + qty
            code = str(book.get('guncel_kod') or item.get('kod', ''))
            identity=(code,book.get('isim','')) if book.get('eslesme_bekliyor') else (code,'')
            bentry = book_totals.setdefault(identity, {
                'kod': code, 'isim': str(book.get('isim') or f'Kitap #{code}'),
                'sb': 0, 'rnk': 0, 'pages': 0,
            })
            bentry[kind] += qty
            bentry['pages'] += pages
            platform[label]['books'] += qty
            platform[label]['pages'] += pages
    # Pending active-address shipping is operational expense, separate from
    # the dated completed-only ledger and payment-day approvals.
    active_shipping=[o for o in db.siparisler if db.siparis_durumu(o)=='aktif'
                     and shipping_group(o)=='acik_adres' and o.get('kargo_ucreti') is not None]
    active_cost=sum(max(0.0,num(o.get('kargo_ucreti'))) for o in active_shipping)
    orders = counts['orders']
    days = (end - start).days + 1
    result = {
        'orders': orders,
        'gross': round(counts['gross'],2),
        'gross_before_returns':round(counts['gross_before_returns'],2),
        'returned_orders':counts['returned_orders'],
        'returned_revenue':round(counts['returned_revenue'],2),
        'return_order_ratio':100*counts['returned_orders']/orders if orders else 0.0,
        'return_revenue_ratio':100*counts['returned_revenue']/counts['gross_before_returns'] if counts['gross_before_returns']>0 else 0.0,
        'shipping_total': round(counts['shipping'],2),
        'active_address_shipping':round(active_cost,2),
        'active_address_shipping_count':len(active_shipping),
        'shipping_telafi': round(counts['shipping_telafi'],2),
        'shipping_acik_adres': round(counts['shipping_acik_adres'],2),
        'shipping_missing': counts['shipping_missing'],
        'after_shipping': round(counts['gross']-counts['shipping'],2),
        'avg_order': counts['gross']/orders if orders else 0.0,
        'per_book': counts['gross']/counts['books'] if counts['books'] else 0.0,
        'pages': counts['pages'], 'pages_sb':counts['pages_sb'], 'pages_rnk':counts['pages_rnk'],
        'books':counts['books'], 'sb':counts['sb'], 'rnk':counts['rnk'],
        'avg_pages':counts['pages']/orders if orders else 0.0,
        'avg_books':counts['books']/orders if orders else 0.0,
        'per_page': counts['gross']/counts['pages'] if counts['pages'] else 0.0,
        'avg_daily_completed':orders/days if days else 0.0,
        'unique_books':len(book_totals),
        'rnk_share':100*counts['rnk']/counts['books'] if counts['books'] else 0.0,
        'avg_pages_book':counts['pages']/counts['books'] if counts['books'] else 0.0,
        'shipping_ratio':100*counts['shipping']/counts['gross'] if counts['gross']>0 else 0.0,
        'working_days':sum(1 for value in daily.values() if value['orders']),
    }
    # Bounded data series: dates missing activity intentionally hold zero.
    points=[]
    for i in range(days):
        day = (start+timedelta(days=i)).isoformat()
        point = daily[day]
        points.append({'date':day,'label':day[5:7]+'/'+day[8:10], **point})
    platforms=sorted(({'name':key,**value} for key,value in platform.items()), key=lambda d:-d['orders'])
    books=sorted(({**value,'adet':value['sb']+value['rnk']} for value in book_totals.values()),
                 key=lambda row:(-row['adet'],str(row['isim']).casefold()))
    return {'start':start.isoformat(), 'end':end.isoformat(), 'metrics':result,
            'orders':sorted(chosen,key=lambda o:str(o.get('tamamlanma_tarihi','')),reverse=True),
            'daily':points,'platforms':platforms,'books_ranked':books}


def html_report(data, paid_days, review_days=None, balances=None):
    """Single-file, print-friendly HTML with escaped user-controlled text."""
    review_days = set(review_days or [])
    def esc(val): return escape(str(val), quote=True)
    def money(v): return f'{v:,.2f} TL'
    metric=data['metrics']
    paid_amount=sum(after_shipping_revenue(o) for o in data['orders']
                    if str(o.get('tamamlanma_tarihi',''))[:10] in paid_days)
    unpaid_amount=metric['after_shipping']-paid_amount
    unknown=0
    if balances is not None:
        paid_amount=sum(v['paid'] or 0 for v in balances.values())/100
        unpaid_amount=sum(v['delta'] or 0 for v in balances.values())/100
        unknown=sum(v['unknown'] for v in balances.values())
    known=not unknown or any(not v['unknown'] for v in (balances or {}).values())
    def balance_money(value):
        return ('—' if not known else money(value)+(' · kısmi' if unknown else ''))
    rows=[('Tamamlanan sipariş',metric['orders']),('İade öncesi ciro',money(metric['gross_before_returns'])),
          ('İade tutarı',money(metric['returned_revenue'])),('İade sonrası ciro',money(metric['gross'])),
          ('İade edilen sipariş',metric['returned_orders']),('İade / sipariş',f"%{metric['return_order_ratio']:.1f}"),
          ('İade / ciro',f"%{metric['return_revenue_ratio']:.1f}"),
          ('Ödenen ciro · iade/kargo sonrası',balance_money(paid_amount)),
          ('Ödenmeyen ciro · iade/kargo sonrası',balance_money(unpaid_amount)),
          ('Telafi kargo',money(metric['shipping_telafi'])),('Açık adres kargo',money(metric['shipping_acik_adres'])),
          ('Toplam kargo',money(metric['shipping_total'])),('İade ve kargo sonrası ciro',money(metric['after_shipping'])),
          ('Ortalama sipariş',money(metric['avg_order'])),('Toplam kitap',metric['books']),
          ('SB / RNK kitap',f"{metric['sb']} / {metric['rnk']}"),('Toplam sayfa',metric['pages']),
          ('SB / RNK sayfa',f"{metric['pages_sb']} / {metric['pages_rnk']}"),
          ('Sipariş başı sayfa',f"{metric['avg_pages']:.1f}"),
          ('Sipariş başı kitap',f"{metric['avg_books']:.1f}"),
          ('Sayfa başına ciro',money(metric['per_page'])),
          ('Renkli baskı oranı',f"{metric['rnk_share']:.1f}%"),
          ('Farklı kitap çeşidi',metric['unique_books']),
          ('Tamamlanan iş günü',metric['working_days']),
          ('Kargo / ciro oranı',f"{metric['shipping_ratio']:.1f}%")]
    if unknown:rows.append(('Önceki ödeme tutarı bilinmeyen gün',unknown))
    kpis=''.join(f'<div class="kpi"><small>{esc(k)}</small><strong>{esc(v)}</strong></div>' for k,v in rows)
    days=''.join('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in (
        d['date'], d['orders'], money(d['gross']), money(d['shipping']), money(d['gross']-d['shipping']),
        ('ÖNCEKİ TUTAR BİLİNMİYOR' if balances and balances.get(d['date'],{}).get('unknown') else 'FARK: '+money(balances[d['date']]['delta']/100) if balances and d['date'] in review_days and d['date'] in balances else 'ÖDENDİ' if d['date'] in paid_days else 'YENİDEN KONTROL' if d['date'] in review_days else 'ÖDENMEDİ' if d['orders'] else '—')
    ))+'</tr>' for d in data['daily'] if d['orders'] or (balances and d['date'] in balances))
    orders=''.join('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in (
        o.get('id',''), str(o.get('tamamlanma_tarihi',''))[:16].replace('T',' '),
        o.get('platform',''), 'İade edildi' if is_returned(o) else 'Tamamlandı', money(accounting_revenue(o)),
        money(num(o.get('kargo_ucreti'))) if o.get('kargo_ucreti') is not None else '—',
        o.get('kargo_turu') or '—'
    ))+'</tr>' for o in data['orders'])
    platforms=''.join(f'<tr><td>{esc(d["name"])}</td><td>{d["orders"]}</td><td>{esc(money(d["gross"]))}</td></tr>' for d in data['platforms'])
    bookrows=''.join('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in (
        x['kod'],x['isim'],x['adet'],x['sb'],x['rnk'],x['pages'])) + '</tr>'
        for x in data.get('books_ranked', []))
    return f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>ALFA ERP Muhasebe {esc(data['start'])}</title>
<style>body{{font:14px Arial,sans-serif;color:#1c2b3b;max-width:1100px;margin:25px auto;padding:0 18px}}h1{{margin-bottom:4px}}p{{color:#53657a}}.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:8px}}.kpi{{border:1px solid #bdcad8;border-radius:7px;padding:10px}}small{{display:block;color:#64748b}}strong{{display:block;font-size:17px;margin-top:4px}}table{{border-collapse:collapse;width:100%;margin:13px 0 25px}}th,td{{padding:7px;border-bottom:1px solid #d5dfea;text-align:left}}th{{background:#e8eff7}}h2{{margin-top:25px}}@media print{{body{{margin:8mm}}.kpi{{break-inside:avoid}}}}</style></head><body>
<h1>ALFA ERP · Muhasebe Raporu</h1><p>Gerçekleşen tamamlanma tarihi: {esc(data['start'])} — {esc(data['end'])} · Yalnızca tamamlanan siparişler</p>
<div class="tiles">{kpis}</div><h2>Günlük muhasebe</h2><table><thead><tr><th>Gün</th><th>Sipariş</th><th>Ciro</th><th>Kargo</th><th>Kargo sonrası</th><th>Ödeme</th></tr></thead><tbody>{days}</tbody></table>
<h2>Platformlar</h2><table><thead><tr><th>Platform</th><th>Sipariş</th><th>Ciro</th></tr></thead><tbody>{platforms}</tbody></table>
<h2>En çok tamamlanan kitaplar</h2><table><thead><tr><th>Kod</th><th>Kitap</th><th>Adet</th><th>SB</th><th>RNK</th><th>Sayfa</th></tr></thead><tbody>{bookrows}</tbody></table>
<h2>Tamamlanan sipariş listesi</h2><table><thead><tr><th>No</th><th>Tamamlanma</th><th>Platform</th><th>Durum</th><th>Ciro</th><th>Kargo</th><th>Kargo türü</th></tr></thead><tbody>{orders}</tbody></table>
<p>Not: İadeler siparişin tamamlanma döneminde satış cirosundan düşülür. Kargo sonrası tutar iade sonrası cirodan kayıtlı Telafi/Açık Adres giderleri düşülerek hesaplanır;; kâr hesabı değildir. Ücret kaydı eksik sipariş sayısı: {metric['shipping_missing']}.</p></body></html>'''
