# database.py - ALFA ERP Yetki Korumalı Sepet Hafızalı ve Merged Hücre Çözümleyicili Veri Motoru
from utils import siparis_numarasi
import os
import json
import tempfile
import shutil
import uuid
import hashlib
import copy
import time
import re
import unicodedata
from pathlib import Path
from datetime import datetime
import openpyxl
from utils import tr_kucult
from islem_gunlugu import AuditLog
from decimal import Decimal, InvalidOperation
from siparis_uyari import clean_note, pending_notice, make_notice, revision, acknowledge

class ERPDatabase:
    def __init__(self, excel_dosyasi=None, data_dir=None, allow_missing_pages=False, *, staff_mode=False, catalog_uid=None):
        self.staff_mode=bool(staff_mode)
        self.allow_missing_pages=bool(allow_missing_pages)
        self.excel_dosyasi = str(excel_dosyasi or (Path(__file__).resolve().parent / "KİTAPS.xlsx"))
        self.katalog = {}
        self._book_title_index=None
        self.gruplar = {}
        self.kitaplar = []
        self.secili_siparisler = {}
        self.siparisler = []
        self.son_incelenen_sid = None
        
        # Sepet Hafıza (Session Precaution) Yapılandırması (Permission Denied önlemi için güvenli dizin)
        local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
        hedef_klasor = str(data_dir or os.environ.get("ALFA_ERP_DATA_DIR") or Path(local_app_data) / "AlfaERP")
        try:
            os.makedirs(hedef_klasor, exist_ok=True)
            self.sepet_dosyasi = os.path.join(hedef_klasor, "alfa_sepet_hafiza.json")
        except Exception:
            self.sepet_dosyasi = "alfa_sepet_hafiza.json"

        self.siparis_dosyasi = os.path.join(os.path.dirname(self.sepet_dosyasi), "alfa_siparisler.json")
        self.audit = AuditLog(os.path.dirname(self.sepet_dosyasi))
        self.bulut_gorulenler_dosyasi = os.path.join(
            os.path.dirname(self.sepet_dosyasi), 'alfa_bulut_gorulenler.json')
        self.cloud_api=None
        self.cloud_accounting_rows=[]
        self.cloud_accounting_loaded=False
        self.cloud_required=False
        self.cloud_epoch=None
        # Restore a previously verified Firebase workspace on offline restart.
        # Never invent an epoch on a new or unpaired workstation.
        epoch_marker=Path(self.siparis_dosyasi).parent/'alfa_cloud_epoch.json'
        if epoch_marker.is_file():
            try:
                saved=json.loads(epoch_marker.read_text(encoding='utf-8'))
                if isinstance(saved,dict):
                    self.cloud_epoch=str(saved.get('epoch') or '').strip() or None
            except (OSError,ValueError,TypeError):
                pass
        # Compact server-timestamped production events cached for owner
        # FlexFlow. Read-only, bounded, and never added to order/outbox data.
        self.production_events=[]
        self._production_history_path=Path(self.siparis_dosyasi).parent/'alfa_flexflow_olaylari.json'
        if self._production_history_path.exists():
            try:
                cache=json.loads(self._production_history_path.read_text(encoding='utf-8'))
                if isinstance(cache,dict) and str(cache.get('epoch'))==str(self.cloud_epoch):
                    values=cache.get('events') or []
                    if isinstance(values,list):
                        self.production_events=[x for x in values[:12000] if isinstance(x,dict)]
            except (OSError,ValueError,TypeError):
                # An invalid optional analytics cache must not block order work.
                self.production_events=[]
        self.cloud_catalog_revision=None
        self._cloud_applying=False
        # Durable optimistic outbox: all network writes happen in a QThread.
        self._pending_file=Path(self.siparis_dosyasi).parent/'alfa_outbox.json'
        self.conflict_archive_dir=self._pending_file.parent/'alfa_conflict_archive'
        self.conflict_archive_error=False
        self._pending={};self._progress_events=[];self._status_events=[];self._conflicts=[];self._next_revision=0
        self._pending_started=0.0
        # Protect locally deleted orders against a late, pre-delete Firebase
        # snapshot arriving while the optimistic outbox is still in flight.
        self._deleted_cloud_ids=set()
        if self._pending_file.exists():
            try:
                stored=json.loads(self._pending_file.read_text(encoding='utf-8'))
                self._pending=stored.get('edits',{})
                self._deleted_cloud_ids.update(str(p.get('uuid')) for p in
                    self._pending.values() if p.get('delete') and p.get('uuid'))
                self._progress_events=stored.get('progress',[])
                self._status_events=stored.get('status_events',[])
                # Existing V6 queue retained; sequence new actions monotonically.
                for event in self._progress_events+self._status_events:
                    self._next_revision=max(self._next_revision,int(event.get('sequence',0)))
                self._conflicts=stored.get('conflicts',[])
                self._next_revision=max(self._next_revision,int(stored.get('revision',0)))
                if self._pending or self._progress_events or self._status_events:self._pending_started=time.monotonic()-3
            except (OSError,ValueError,TypeError):
                raise RuntimeError('Bekleyen bulut işlemleri okunamadı; veri kaybını önlemek için işlem durduruldu.')
        if self.staff_mode and self._conflicts and self._compact_staff_conflicts():
            self._write_outbox()
        self.inventory_products=[]
        self.inventory_sales=[]
        self.inventory_revision=None
        self.siparisleri_yukle()
        # A durable queued receipt survives a crash between the two local writes.
        for event in self._status_events:
            if event.get('kind')!='notice_ack':continue
            order=next((o for o in self.siparisler if str(o['id'])==str(event['local_id'])),None)
            if order and revision(order)==event.get('notice_revision') and pending_notice(order):
                order['order_notice']=acknowledge(order,revision(order),event.get('actor','local'))
        self.sayac_dosyasi = os.path.join(os.path.dirname(self.sepet_dosyasi), "alfa_siparis_sayac.json")
        self._son_id = max((int(x["id"]) for x in self.siparisler if str(x.get("id", "")).isdigit()), default=0)
        if os.path.exists(self.sayac_dosyasi):
            with open(self.sayac_dosyasi, "r", encoding="utf-8") as f:
                self._son_id = max(self._son_id, int(json.load(f).get("son_id", 0)))
        self.sepet_kurtarilabilir = False
        self.hafiza_sepet = {}
        
        if catalog_uid:
            self.restore_catalog_cache(catalog_uid)
        if not self.katalog:
            self.katalog_yukle()
        self.sepet_hafiza_kontrol()

    @staticmethod
    def _atomik_json_yaz(hedef, veri):
        klasor = os.path.dirname(os.path.abspath(hedef))
        os.makedirs(klasor, exist_ok=True)
        fd, gecici = tempfile.mkstemp(prefix=".alfa_", suffix=".tmp", dir=klasor)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(veri, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(gecici, hedef)
        finally:
            if os.path.exists(gecici):
                os.remove(gecici)

    def siparisleri_yukle(self):
        if not os.path.exists(self.siparis_dosyasi):
            return
        try:
            with open(self.siparis_dosyasi, "r", encoding="utf-8") as f:
                veri = json.load(f)
            if not isinstance(veri, list) or not all(isinstance(x, dict) for x in veri):
                raise ValueError("Sipariş verisi liste biçiminde olmalı")
            self.siparisler = veri
        except (OSError, ValueError, TypeError) as e:
            print(f"❌ Siparişler okunamadı; dosya korunuyor: {e}")
            raise RuntimeError("Sipariş verileri yüklenemedi; veri kaybını önlemek için uygulama durduruldu") from e

    def siparisleri_kaydet(self):
        # İşlem günlüğü, bellek içindeki değişmiş objeden değil diskteki SON
        # başarılı kayıttan fark alır. Veri yazımı başarısızsa log oluşmaz.
        before = []
        if os.path.exists(self.siparis_dosyasi):
            with open(self.siparis_dosyasi, 'r', encoding='utf-8') as handle:
                before = json.load(handle)
            if not isinstance(before, list):
                raise ValueError('Sipariş veri dosyası bozuk; üzerine yazılamaz.')
            # Avoid a full second disk copy on every button click.
            backup=os.path.join(os.path.dirname(self.siparis_dosyasi), "alfa_siparisler_onceki.json")
            if not os.path.exists(backup) or time.time()-os.path.getmtime(backup)>60:
                shutil.copy2(self.siparis_dosyasi, backup)
        if self.cloud_required and not self.cloud_api and not self._cloud_applying:
            raise ValueError('Cihaz yönetici tarafından eşleştirilmeden sipariş değiştirilemez.')
        if self.cloud_required and self.cloud_api and not self.cloud_epoch and not self._cloud_applying:
            raise ValueError('Bulut ilk eşitlemesi henüz tamamlanmadı. Bağlantı kurulduğunda tekrar deneyin.')
        if self.cloud_api and not self._cloud_applying:
            self._queue_changes(before)
        self._atomik_json_yaz(self.siparis_dosyasi, self.siparisler)
        # Cloud audit is authoritative; no expensive duplicate local per-click diff.

    @staticmethod
    def _business(row):
        return {k:v for k,v in row.items() if k not in ('bulut_id','bulut_version','bulut_siparis_no','bulut_istem_id','kitap_gecmis_kimlikleri')}

    STAFF_CONFLICT_LIMIT=100

    def _compact_staff_conflicts(self):
        """Move reviewed and overflow entries to durable local archive first.

        Archive files retain full rejected batches; never replay or delete them.
        Content-addressed filenames make retries after a crash idempotent.
        On a disk error retain the full original list.
        """
        if not self.staff_mode:return False
        active=[entry for entry in self._conflicts if not entry.get('reviewed_at')]
        retained=active[-self.STAFF_CONFLICT_LIMIT:]
        keep={id(entry) for entry in retained}
        archived=[entry for entry in self._conflicts if id(entry) not in keep]
        if not archived:
            self.conflict_archive_error=False
            return False
        try:
            digest=hashlib.sha256(json.dumps(archived,ensure_ascii=False,
                sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()
            target=self.conflict_archive_dir/('conflicts_'+digest+'.json')
            # Always atomically replace the deterministic archive, so a failed
            # previous attempt cannot be mistaken for a complete archive.
            self._atomik_json_yaz(str(target),{'conflicts':archived})
        except (OSError,ValueError,TypeError):
            self.conflict_archive_error=True
            return False
        self.conflict_archive_error=False
        self._conflicts=retained
        return True

    def _write_outbox(self):
        self._compact_staff_conflicts()
        self._atomik_json_yaz(str(self._pending_file),{
            'edits':self._pending,'progress':self._progress_events,
            'status_events':self._status_events,'conflicts':self._conflicts,
            'revision':self._next_revision})

    @property
    def unreviewed_cloud_conflicts(self):
        return [x for x in self._conflicts if not x.get('reviewed_at')]

    def mark_cloud_conflicts_reviewed(self, entries=None):
        """Acknowledge archived errors only; never discard failed work evidence."""
        stamp=datetime.now().astimezone().isoformat(timespec='seconds')
        count=0
        changed=[]
        original=list(self._conflicts)
        selected=None if entries is None else {id(entry) for entry in entries}
        for entry in self._conflicts:
            if not entry.get('reviewed_at') and (selected is None or id(entry) in selected):
                entry['reviewed_at']=stamp
                changed.append(entry)
                count+=1
        if count:
            try:
                self._write_outbox()
            except OSError:
                self._conflicts=original
                for entry in changed:entry.pop('reviewed_at',None)
                raise
        return count

    @property
    def pending_count(self):
        return len(self._pending)+len(self._progress_events)+len(self._status_events)

    @staticmethod
    def _order_content_signature(order):
        """Only business fields and book quantities; status/counters are separate RPCs."""
        items=tuple(sorted((str(x.get('kod') or ''),
                           str(x.get('tur','SB')).upper(),
                           int(x.get('adet') or 0))
                          for x in order.get('kitaplar',[]) if isinstance(x,dict)))
        return (str(order.get('platform') or ''),
                str(order.get('kod') or ''),
                str(order.get('siparis_turu') or ''),
                round(float(order.get('ciro') or 0),2),
                str(order.get('tarih') or ''), str(order.get('order_note') or ''),
                revision(order), items, order.get('yarim_baski') is True)

    def _queue_changes(self,before):
        """No HTTP here: record current local state and a durable outbox only."""
        old={str(x['id']):x for x in before}
        current={str(x['id']):x for x in self.siparisler}
        for sid,prior in old.items():
            if sid not in current:
                if not prior.get('bulut_id') and sid in self._pending:
                    # The creation never reached Firebase: cancel it locally.
                    self._pending.pop(sid,None)
                    self._status_events[:]=[e for e in self._status_events if str(e.get('local_id'))!=sid]
                    self._progress_events[:]=[e for e in self._progress_events if str(e.get('local_id'))!=sid]
                    self._write_outbox()
                    continue
                if not prior.get('bulut_id'):
                    raise ValueError('Eski yerel sipariş buluta eşitlenmeden silinemez.')
                self._next_revision+=1
                self._pending[sid]={'revision':self._next_revision,'delete':True,
                    'uuid':prior['bulut_id'],'version':int(prior['bulut_version'])}
        for sid,row in current.items():
            prior=old.get(sid)
            if prior and self._business(prior)==self._business(row):continue
            if prior and (prior.get('iade_tarihi')!=row.get('iade_tarihi') or
                          str(prior.get('iade_sebebi') or '')!=str(row.get('iade_sebebi') or '')):
                a,b=copy.deepcopy(self._business(prior)),copy.deepcopy(self._business(row))
                for field in ('iade_tarihi','iade_sebebi'):
                    a.pop(field,None);b.pop(field,None)
                if a!=b or not row.get('bulut_id') or sid in self._pending:
                    raise ValueError('İade işlemi yalnız eşitlenmiş tek siparişte yapılabilir.')
                self._next_revision+=1
                self._status_events.append({'kind':'return_state','sequence':self._next_revision,
                    'op_id':str(uuid.uuid4()),'local_id':sid,'order_id':row['bulut_id'],
                    'previous_returned_at':prior.get('iade_tarihi'),
                    'returned_at':row.get('iade_tarihi'),
                    'previous_return_reason':prior.get('iade_sebebi') or '',
                    'return_reason':row.get('iade_sebebi') or ''})
                continue
            if prior and row.get('bulut_id') and sid not in self._pending and (
                    prior.get('kargo_ucreti')!=row.get('kargo_ucreti') or prior.get('kargo_turu')!=row.get('kargo_turu')):
                a,b=copy.deepcopy(self._business(prior)),copy.deepcopy(self._business(row))
                for key in ('kargo_ucreti','kargo_turu'):
                    a.pop(key,None);b.pop(key,None)
                if a==b:
                    self._next_revision+=1
                    self._status_events.append({'kind':'shipping_fee','sequence':self._next_revision,
                        'op_id':str(uuid.uuid4()),'local_id':sid,'order_id':row['bulut_id'],
                        'previous_fee':prior.get('kargo_ucreti'),'shipping_fee':row.get('kargo_ucreti')})
                    continue
            if prior and not prior.get('bulut_id') and sid not in self._pending:
                raise ValueError('Eski yerel siparişler önce yönetici aracından buluta aktarılmalı.')
            # Semantic change detection: cloud-origin orders can contain
            # immutable snapshots and metadata that differ from local models.
            # A button click changing only status/counts must NEVER become a
            # heavy full-order edit (stale version => 409 / apparent rollback).
            # A locally reviewed note may precede the original create/edit
            # receipt. Queue subsequent progress/status separately, never
            # overwrite the pending structural save or skip its receipt.
            has_ack=any(e.get('kind')=='notice_ack' and str(e.get('local_id'))==sid
                        and e.get('notice_revision')==revision(prior or {})
                        for e in self._status_events)
            if prior and ((row.get('bulut_id') and sid not in self._pending) or has_ack):
                same_content=self._order_content_signature(prior)==self._order_content_signature(row)
                previous_status=self.siparis_durumu(prior)
                next_status=self.siparis_durumu(row)
                status_changed=previous_status!=next_status
                fee_changed=(prior.get('kargo_ucreti')!=row.get('kargo_ucreti') or
                             prior.get('kargo_turu')!=row.get('kargo_turu'))
                if same_content and (not fee_changed or
                                     (status_changed and next_status=='tamamlandi')):
                    previous_items={(str(i.get('kod')),str(i.get('tur','SB')).upper()):i
                                    for i in prior.get('kitaplar',[])}
                    updates=[]
                    for item in row.get('kitaplar',[]):
                        key=(str(item.get('kod')),str(item.get('tur','SB')).upper())
                        old_item=previous_items.get(key)
                        if old_item is None:continue
                        old_ready=int(old_item.get('hazir') or 0)
                        old_boxed=int(old_item.get('koli') or 0)
                        target_ready=int(item.get('hazir') or 0)
                        target_boxed=int(item.get('koli') or 0)
                        dr=target_ready-old_ready
                        dk=target_boxed-old_boxed
                        if dr or dk:
                            self._next_revision+=1
                            updates.append({'kind':'progress',
                                'sequence':self._next_revision,'op_id':str(uuid.uuid4()),
                                'local_id':sid,'order_id':row.get('bulut_id'),
                                'book_code':key[0],'print_type':key[1],
                                'notice_revision':revision(prior),
                                'delta_ready':dr,'delta_boxed':dk,
                                'base_ready':old_ready,'base_boxed':old_boxed,
                                'target_ready':target_ready,'target_boxed':target_boxed})
                    def enqueue_status(a,b):
                        self._next_revision+=1
                        self._status_events.append({'kind':'status',
                            'sequence':self._next_revision,'op_id':str(uuid.uuid4()),
                            'local_id':sid,'order_id':row.get('bulut_id'),
                            'from_status':a,'to_status':b,'notice_revision':revision(prior),
                            'shipping_fee':row.get('kargo_ucreti') if b=='tamamlandi' else None})
                    if status_changed and next_status=='aktif':
                        enqueue_status(previous_status,next_status)
                        # Status must come before queued progress events.
                        for event in updates:
                            self._next_revision+=1
                            event['sequence']=self._next_revision
                    self._progress_events.extend(updates)
                    if status_changed and next_status!='aktif':
                        enqueue_status(previous_status,next_status)
                    if status_changed or updates:
                        continue
                    if not fee_changed:
                        # Other local-only metadata is not a business edit.
                        continue
            request_id=row.get('bulut_istem_id') or str(uuid.uuid4())
            row['bulut_istem_id']=request_id
            self._next_revision+=1
            self._pending[sid]={'revision':self._next_revision,'delete':False}
        if self.pending_count and not self._pending_started:
            self._pending_started=time.monotonic()
        if self.pending_count:self._write_outbox()

    @staticmethod
    def _without_counts(row):
        result=copy.deepcopy(ERPDatabase._business(row))
        for item in result.get('kitaplar',[]):
            item.pop('hazir',None);item.pop('koli',None)
        return result

    @staticmethod
    def _without_status(row):
        result=copy.deepcopy(ERPDatabase._without_counts(row))
        for key in ('durum','isleme_alinma_tarihi','tamamlanma_tarihi',
                    'kargo_ucreti','kargo_turu'):
            result.pop(key,None)
        return result

    def next_outbox_batch(self,max_events=30):
        """One dependency-ordered batch. Never send progress before a pending start.

        Edits without cloud IDs are creations and must be sent before their events.
        Events retain the order of the user's actions across fast successive clicks.
        """
        current={str(x['id']):x for x in self.siparisler}
        for sid, entry in self._pending.items():
            row=current.get(sid)
            if row is not None and not row.get('bulut_id'):
                return self._commit_batch({sid:entry},current)
        # Status and progress are sequenced through their monotonic local sequence.
        combined=sorted(self._progress_events+self._status_events,
                        key=lambda e:int(e.get('sequence',0)))
        if combined:
            first=combined[0];kind=first.get('kind','progress')
            if kind=='notice_ack':
                sid=str(first['local_id'])
                # An initial note/edit must reach the server before its exact
                # revision can be acknowledged. No network wait in the UI.
                if sid in self._pending:
                    return self._commit_batch({sid:self._pending[sid]},current)
                event=copy.deepcopy(first)
                event['order_id']=(current.get(sid) or {}).get('bulut_id') or event.get('order_id') or ''
                return {'kind':'notice_ack','events':[event]}
            selected=[]
            for event in combined:
                if event.get('kind','progress')!=kind:break
                if kind=='progress':
                    # Normal path: all books for one order are one atomic PUT.
                    # Error recovery sets max_events=1 to isolate bad events;
                    # that mode MUST still return exactly one event.
                    if selected and (max_events==1 or
                       str(event.get('order_id'))!=str(first.get('order_id'))):
                        break
                elif len(selected)>=max_events:
                    break
                evt=copy.deepcopy(event)
                evt['order_id']=(current.get(str(evt.get('local_id'))) or {}).get('bulut_id') or evt.get('order_id') or ''
                selected.append(evt)
            return {'kind':kind,'events':selected}
        if self._pending:
            return self._commit_batch(dict(list(self._pending.items())[:max_events]),current)
        return None

    def _commit_batch(self, entries, current):
        edits=[];revisions={}
        for sid,p in entries.items():
            revisions[sid]=p['revision']
            if p.get('delete'):
                edits.append({'local_id':sid,'uuid':p['uuid'],
                              'version':p['version'],'delete':True})
                continue
            row=current.get(sid)
            if row is None:continue
            order_copy=copy.deepcopy(row)
            if not row.get('bulut_id') and any(str(e.get('local_id'))==sid and
                    e.get('kind')=='notice_ack' for e in self._status_events):
                # All later actions have their own durable events. A new order
                # starts in Havuz on the server, then replays them in order.
                order_copy['durum']='havuz'
            edits.append({'local_id':sid,'uuid':row.get('bulut_id'),
                'version':int(row.get('bulut_version') or 0),
                'request_id':row.get('bulut_istem_id'),'order':order_copy})
        return {'kind':'commit','edits':edits,'revisions':revisions} if edits else None

    def confirm_outbox(self,batch,results):
        by_id={str(x.get('id')):x for x in self.siparisler}
        if batch['kind'] in ('status','progress','notice_ack','shipping_fee','return_state'):
            acknowledged={str(r['op_id']) for r in results}
            target=self._progress_events if batch['kind']=='progress' else self._status_events
            target[:]=[e for e in target if str(e['op_id']) not in acknowledged]
            for r in results:
                for row in self.siparisler:
                    if str(row.get('bulut_id'))==str(r.get('order_id')):
                        if batch['kind']=='notice_ack':
                            notice=r.get('notice') or {}
                            if revision(row)==notice.get('revision'):
                                row['order_notice']=notice
                            if int(row.get('bulut_version') or 0)==int(r.get('base_version') or 0):
                                row['bulut_version']=int(r['version'])
                            else:
                                row['bulut_version']=0
                        elif batch['kind'] in ('shipping_fee','return_state'):
                            # Another device may have changed unrelated fields.
                            # Force a full fresh row rather than claiming its new version.
                            row['bulut_version']=0
                        else:
                            row['bulut_version']=max(int(row.get('bulut_version') or 0),int(r['version']))
                        break
        else:
            for result in results:
                sid=str(result['local_id']);row=by_id.get(sid)
                if row is not None:
                    row.update(bulut_id=result['uuid'],bulut_version=int(result['version']),
                        bulut_siparis_no=int(result['order_number']))
                state=self._pending.get(sid)
                if state is not None:
                    if state['revision']==batch['revisions'].get(sid):
                        if row is not None and isinstance(result.get('notice_state'),dict):
                            state_notice=result['notice_state'].get('order_notice') or {}
                            local_notice=row.get('order_notice') or {}
                            row.update(result['notice_state'])
                            if (state_notice.get('revision')==local_notice.get('revision') and
                                    local_notice.get('ack_revision')==local_notice.get('revision') and
                                    any(e.get('kind')=='notice_ack' and str(e.get('local_id'))==sid and
                                        e.get('notice_revision')==local_notice.get('revision')
                                        for e in self._status_events)):
                                if state_notice.get('ack_revision')!=state_notice.get('revision'):
                                    row['order_notice']={**state_notice,**{k:local_notice[k] for k in
                                        ('ack_revision','ack_by','ack_at') if k in local_notice}}
                        self._pending.pop(sid,None)
                    elif state.get('delete'):
                        state['version']=int(result['version'])
        if not self.pending_count:self._pending_started=0
        self._write_outbox()
        self._cloud_applying=True
        try:self.siparisleri_kaydet()
        finally:self._cloud_applying=False

    def quarantine_batch(self,batch,message):
        """Never re-post a permanent 409 forever. Preserve evidence for recovery."""
        self._conflicts.append({'at':datetime.now().astimezone().isoformat(),
            'reason':str(message)[:240],'batch':copy.deepcopy(batch)})
        if batch['kind'] in ('status','progress','notice_ack','shipping_fee','return_state'):
            target=self._progress_events if batch['kind']=='progress' else self._status_events
            ids={str(x['op_id']) for x in batch['events']}
            target[:]=[e for e in target if str(e['op_id']) not in ids]
        else:
            for sid,rev in batch['revisions'].items():
                if self._pending.get(sid,{}).get('revision')==rev:
                    self._pending.pop(sid,None)
        if not self.pending_count:self._pending_started=0
        # Force a later pull to reconcile any optimistic state that the server
        # explicitly rejected. Do not leave it looking synchronized forever.
        ids={str(e.get('local_id')) for e in batch.get('events',batch.get('edits',[]))}
        for row in self.siparisler:
            if str(row.get('id')) in ids and row.get('bulut_id'):
                row['bulut_version']=0
            if batch['kind']=='notice_ack' and str(row.get('id')) in ids:
                # Rejected old receipts never dismiss a newer remote revision.
                notice=row.get('order_notice') or {}
                if any(e.get('notice_revision')==revision(row) for e in batch['events']):
                    for key in ('ack_revision','ack_at','ack_by'):notice.pop(key,None)
        self._write_outbox()
        self._cloud_applying=True
        try:self.siparisleri_kaydet()
        finally:self._cloud_applying=False

    def recover_old_outbox(self,payload):
        """Conservatively convert V6 old full-order edits into ordered actions.

        Only plain status/progress changes are migrated. Structural changes are
        retained for manual review, not silently overwritten. Never synthesize
        negative count deltas from a potentially stale cross-device snapshot.
        """
        if not self._pending:return
        cloud={str(o.get('id')):o for o in payload.get('orders',[])}
        lines={}
        for item in payload.get('items',[]):
            lines.setdefault(str(item.get('order_id')),{})[(str(item.get('book_code')),
                str(item.get('print_type')).upper())]=item
        changed=False
        for sid,pending in list(self._pending.items()):
            row=next((o for o in self.siparisler if str(o.get('id'))==sid),None)
            if not row or not row.get('bulut_id') or pending.get('delete'):continue
            if any(str(e.get('local_id'))==sid for e in self._progress_events+self._status_events):
                continue
            remote=cloud.get(str(row['bulut_id']))
            if not remote or remote.get('deleted_at'):continue
            # Never mistake a note-only or revision-only edit for legacy
            # progress/status recovery: such a migration would lose the note.
            if (str(row.get('order_note') or '') != str(remote.get('order_note') or '') or
                    revision(row)!=revision(remote)):
                continue
            if (str(row.get('kod',''))!=str(remote.get('shipping_reference') or '') or
                str(row.get('platform',''))!=str(remote.get('platform') or '') or
                str(row.get('siparis_turu',''))!=str(remote.get('order_type') or '') or
                (row.get('yarim_baski') is True)!=(remote.get('half_print') is True) or
                abs(float(row.get('ciro') or 0)-float(remote.get('gross_amount') or 0))>0.009):
                continue
            remote_lines=lines.get(str(row['bulut_id']),{})
            local_lines={(str(i.get('kod')),str(i.get('tur','SB')).upper()):i for i in row.get('kitaplar',[])}
            if local_lines.keys()!=remote_lines.keys() or any(
                int(local_lines[k].get('adet',0))!=int(remote_lines[k].get('quantity',0))
                for k in local_lines):continue
            # Historic counters may be old; reconcile only safe, nonnegative deltas.
            deltas=[]
            for key,item in local_lines.items():
                earlier=remote_lines[key]
                dr=int(item.get('hazir',0))-int(earlier.get('prepared_count') or 0)
                dk=int(item.get('koli',0))-int(earlier.get('boxed_count') or 0)
                if dr<0 or dk<0:
                    deltas=None;break
                if dr or dk:deltas.append((key,dr,dk))
            if deltas is None:continue
            source=str(remote.get('status') or 'havuz');target=self.siparis_durumu(row)
            prefix=[];suffix=[]
            if source!=target:
                if source=='havuz' and target in ('aktif','tamamlandi'):
                    prefix=[('havuz','aktif')]
                    if target=='tamamlandi':suffix=[('aktif','tamamlandi')]
                elif source=='aktif' and target in ('havuz','tamamlandi'):
                    if target=='tamamlandi':suffix=[('aktif','tamamlandi')]
                    elif deltas:continue
                    else:prefix=[('aktif','havuz')]
                elif source=='tamamlandi' and target=='aktif' and not deltas:
                    prefix=[('tamamlandi','aktif')]
                else:continue
            elif deltas and source!='aktif':continue
            self._pending.pop(sid,None)
            for from_status,to_status in prefix:
                self._next_revision+=1
                self._status_events.append({'kind':'status','sequence':self._next_revision,
                     'op_id':str(uuid.uuid4()),'local_id':sid,'order_id':row['bulut_id'],
                     'from_status':from_status,'to_status':to_status,'notice_revision':revision(remote),'shipping_fee':None})
            for key,dr,dk in deltas:
                self._next_revision+=1
                self._progress_events.append({'kind':'progress','sequence':self._next_revision,
                     'op_id':str(uuid.uuid4()),'local_id':sid,'order_id':row['bulut_id'],
                     'book_code':key[0],'print_type':key[1],'notice_revision':revision(remote),
                     'delta_ready':dr,'delta_boxed':dk})
            for from_status,to_status in suffix:
                self._next_revision+=1
                self._status_events.append({'kind':'status','sequence':self._next_revision,
                     'op_id':str(uuid.uuid4()),'local_id':sid,'order_id':row['bulut_id'],
                     'from_status':from_status,'to_status':to_status,'notice_revision':revision(remote),
                     'shipping_fee':row.get('kargo_ucreti')})
            changed=True
        if changed:self._write_outbox()

    @staticmethod
    def _book_identity_key(name):
        """Conservative exact title equality, including known Turkish short forms."""
        value=unicodedata.normalize('NFKC',str(name or '')).replace('İ','i').casefold().replace('ı','i')
        value=' '.join(re.findall(r'[^\W_]+', value, flags=re.UNICODE))
        # These are explicit catalog spelling changes, not fuzzy matching.
        value=re.sub(r'\bprotetik diş tedavisi\b','protetik',value)
        value=re.sub(r'\brestoratif diş tedavisi\b','restoratif',value)
        return value

    @staticmethod
    def _saved_title(value, code):
        name=str(value or '').strip()
        return name if name and name not in (str(code), f'#{code}', f'Kitap #{code}') else ''

    def _cloud_book_identities(self, lines, local=None):
        """Keep the server's original book identity outside business/order lines."""
        identities={}
        local_titles={}
        if local:
            local_titles={str(x.get('kod')):self._saved_title(x.get('isim'),x.get('kod'))
                          for x in local.get('kitaplar',[]) if x.get('isim')}
            for code,record in (local.get('kitap_gecmis_kimlikleri') or {}).items():
                if record.get('isim'):local_titles[code]=record['isim']
        for line in lines:
            code=str(line.get('book_code') or '').strip()
            if not code:continue
            name=self._saved_title(line.get('book_name_snapshot'),code) or local_titles.get(code,'')
            saved=max(0,int(line.get('page_count_snapshot') or 0))
            if code not in identities:
                identities[code]={'isim':name,'sayfa':saved,'tur_sayfa':{}}
            else:
                previous=identities[code]
                if name and previous['isim'] and self._book_identity_key(name)!=self._book_identity_key(previous['isim']):
                    previous.update(isim='',celiski=True)
                elif name and not previous.get('celiski'):
                    previous['isim']=name
                if saved and not previous['sayfa']:previous['sayfa']=saved
            identities[code]['tur_sayfa'][str(line.get('print_type','SB')).upper()]=saved
        return identities

    def order_book_info(self,order,item):
        """Resolve historical display/PDF identity without changing order codes."""
        code=str(item.get('kod') or '').strip()
        records=order.get('kitap_gecmis_kimlikleri') or {}
        record=records.get(code)
        title=self._saved_title(record.get('isim'),code) if record is not None else self._saved_title(item.get('isim'),code)
        current=self.katalog.get(code)
        # Old purely local records have no cloud snapshot; retain legacy behavior.
        if record is None and not title and not order.get('bulut_id') and current:
            title=str(current.get('isim') or '')
        match=None
        key=self._book_identity_key(title)
        if key and not (record or {}).get('celiski'):
            # Never infer identity from a reused number; exact titles must be unique.
            if self._book_title_index is None:
                self._book_title_index={}
                for k,b in self.katalog.items():
                    self._book_title_index.setdefault(self._book_identity_key(b.get('isim')),[]).append((str(k),b))
            matches=self._book_title_index.get(key,[])
            if len(matches)==1:match=matches[0]
        if match:
            current_code,book=match
            return {**book,'kod':current_code,'isim':title,'eski_kod':code,
                    'kod_etiketi':f'#{current_code}' if current_code==code else f'#{current_code} (eski #{code})',
                    'guncel_kod':current_code,'eslesme_bekliyor':False}
        return {'kod':code,'isim':title or f'Kitap #{code} (kimlik doğrulanamadı)',
                'eski_kod':code,'guncel_kod':None,'eslesme_bekliyor':True,
                'kod_etiketi':f'#{code} (eşleşme bekliyor)','grup':'Eşleşme bekliyor','sayfa':0}

    def _convert_cloud_order(self,row,lines,local=None):
        from mobil_siparis_donusum import convert_mobile_order
        # Supply safe per-order fallback rows, including retired codes, without
        # treating today's reused code as the original title or page count.
        identities=self._cloud_book_identities(lines,local)
        order={'kitap_gecmis_kimlikleri':identities,'bulut_id':row.get('id')}
        catalog={}
        prior={(str(x.get('kod')),str(x.get('tur','SB')).upper()):x
               for x in (local or {}).get('kitaplar',[])}
        for code,record in identities.items():
            book=self.order_book_info(order,{'kod':code})
            catalog[code]=book
        converted=convert_mobile_order(row,lines,catalog)
        converted['yarim_baski'] = row.get('half_print') is True
        for item in converted['kitaplar']:
            key=(str(item['kod']),str(item['tur']))
            record=identities[key[0]]
            old=prior.get(key)
            if old and not record['tur_sayfa'].get(key[1]):
                # Preserve existing payment fingerprints for legacy zero pages.
                item['sayfa_birim']=old.get('sayfa_birim',item['sayfa_birim'])
        converted['kitap_gecmis_kimlikleri']=identities
        return converted

    def order_book_display_signature(self,order):
        # Used by cached cards and open detail pages after a catalog-only sync.
        return tuple((g['kod'],g['guncel_kod'],g['isim'],g['sayfa_birim'],g['kitap_grubu'])
                     for g in self.siparis_gruplari(order))

    def order_output_rows(self,order,codes=None):
        """Project only uniquely verified current PDF codes; fail closed."""
        selected=None if codes is None else {str(c) for c in codes}
        rows=[]; seen=set()
        for item in order.get('kitaplar',[]):
            code=str(item.get('kod'))
            if selected is not None and code not in selected:continue
            book=self.order_book_info(order,item)
            target=book['guncel_kod']
            if target is None:
                raise ValueError(f"{book['isim']} — yeni kitap kodu doğrulanmadı.")
            key=(target,str(item.get('tur','SB')).upper())
            if key in seen:
                raise ValueError('Birden fazla eski satır aynı güncel kitap koduna eşleşiyor.')
            seen.add(key)
            rows.append({**item,'kod':target,'isim':book['isim'],
                         'sayfa_birim':self._book_page_count(item,order)})
        return rows

    def apply_cloud_snapshot(self,payload):
        if not isinstance(payload,dict):
            raise ValueError('Bulut yanıtı geçersiz.')
        reset_changes=[]
        full_order_snapshot=('orders' in payload and 'items' in payload)
        # Revision-aware snapshots omit unchanged order rows entirely.
        # Keep the existing local orders; only process books/inventory/accounting.
        if 'orders' not in payload and 'items' not in payload:
            if str(payload.get('epoch') or '') != str(self.cloud_epoch or ''):
                raise ValueError('Bulut sıfırlaması tam sipariş verisi gerektiriyor.')
            payload = {**payload, 'orders':[], 'items':[]}
        if not isinstance(payload.get('orders'),list) or not isinstance(payload.get('items'),list):
            raise ValueError('Bulut sipariş verisi geçersiz.')
        # Bulut çalışma alanı nesil kimliği değişince eski yerel test verilerini
        # yeniden içe aktarma veya güncelleme. Önce geri alınabilir yedekle.
        new_epoch=str(payload.get('epoch') or '')
        if new_epoch and new_epoch!=self.cloud_epoch:
            marker=Path(self.siparis_dosyasi).parent/'alfa_cloud_epoch.json'
            old_epoch=None
            if marker.exists():
                try:old_epoch=json.loads(marker.read_text(encoding='utf-8')).get('epoch')
                except (OSError,ValueError):old_epoch=None
            if old_epoch!=new_epoch:
                # Preserve any unsent edits instead of resetting the local outbox.
                if self.pending_count:
                    raise ValueError('Yeni Firebase nesli algılandı ancak bekleyen yerel işlemler var. İşlemler korunuyor; önce kuyruğu inceleyin.')
                reset_changes=['__siparisler__'] if self.siparisler else []
                data_root=Path(self.siparis_dosyasi).parent
                backup=data_root/'arsiv_eski_test_kayitlari'
                backup.mkdir(parents=True,exist_ok=True)
                for name in ('alfa_siparisler.json','alfa_siparisler_onceki.json',
                             'alfa_siparis_sayac.json','alfa_bulut_gorulenler.json',
                             'alfa_muhasebe_gunleri.json','alfa_islem_gunlugu.jsonl',
                             'alfa_sepet_hafiza.json','alfa_bildirim_durumu.json',
                             'alfa_outbox.json','alfa_flexflow_olaylari.json'):
                    old_file=data_root/name
                    if old_file.exists():
                        dest=backup/(new_epoch+'_'+name)
                        counter=1
                        while dest.exists():
                            dest=backup/(new_epoch+'_'+str(counter)+'_'+name)
                            counter+=1
                        shutil.move(str(old_file),str(dest))
                self.siparisler.clear();self._son_id=0
                self.cloud_accounting_rows=[];self.cloud_accounting_loaded=False
                self.production_events=[]
                self.secili_siparisler={};self.hafiza_sepet={}
                self._pending.clear();self._progress_events.clear();self._status_events.clear();self._conflicts.clear()
                self._pending_started=0
                self._write_outbox()
                self._atomik_json_yaz(self.siparis_dosyasi,[])
                self._atomik_json_yaz(self.sayac_dosyasi,{'son_id':0})
                self._atomik_json_yaz(marker,{'epoch':new_epoch})
            self.cloud_epoch=new_epoch
        self.recover_old_outbox(payload)
        if full_order_snapshot:
            from flexflow_operasyon import extract_history
            # Event logs are already present in the received order snapshot:
            # no extra Firebase request, and no copied names/addresses.
            extracted=extract_history(payload['orders'],days=90)
            if extracted!=self.production_events or not self._production_history_path.exists():
                self.production_events=extracted
                try:
                    self._atomik_json_yaz(
                        str(self._production_history_path),
                        {'epoch':self.cloud_epoch,'events':extracted})
                except OSError:
                    pass  # Optional analytics cache; never prevent order sync.
        catalog_changed=self.apply_cloud_catalog(payload)
        accounting_changed=False
        if isinstance(payload.get('accounting_days'),list):
            accounting_changed=self.cloud_accounting_rows!=payload['accounting_days']
            self.cloud_accounting_rows=payload['accounting_days']
            self.cloud_accounting_loaded=True
        inventory_changed=False
        if isinstance(payload.get('inventory_products'),list):
            new_rev=payload.get('inventory_revision')
            if new_rev!=self.inventory_revision:
                self.inventory_products=payload['inventory_products']
                self.inventory_sales=payload.get('inventory_sales') or []
                self.inventory_revision=new_rev
                inventory_changed=True
        items={}
        for item in payload['items']:items.setdefault(str(item['order_id']),[]).append(item)
        existing={str(o['bulut_id']):o for o in self.siparisler if o.get('bulut_id')}
        pending_requests={str(o.get('bulut_istem_id')) for o in self.siparisler
            if str(o.get('id')) in self._pending and o.get('bulut_istem_id')}
        staged=[]
        pending_order_ids=set(self._pending)
        pending_order_ids.update(str(e.get('local_id')) for e in self._progress_events+self._status_events)
        deleted_inflight=self._deleted_cloud_ids | {
            str(p.get('uuid')) for p in self._pending.values()
            if p.get('delete') and p.get('uuid')}
        for row in payload['orders']:
            uid=str(row.get('id') or '')
            if not uid:continue
            # A concurrent GET can return the order as it looked just before
            # our successful soft-delete; never re-add that ghost into the pool.
            if uid in deleted_inflight:continue
            local=existing.get(uid)
            if local is None and str(row.get('client_request_id') or '') in pending_requests:
                continue  # Creation reached server; preserve local optimistic row until ack.
            if row.get('deleted_at'):
                if local is not None and str(local['id']) not in self._pending:
                    staged.append((uid,None))
            elif local is not None and str(local['id']) in pending_order_ids:
                continue  # Keep optimistic state until its pending work is acknowledged.
            elif local is None or int(local.get('bulut_version',0))!=int(row.get('version') or 0):
                staged.append((uid,self._convert_cloud_order(row,items.get(uid,[]),local)))
            elif uid in items or row.get('order_number'):
                # A full sync also repairs already cached, same-version orders.
                # Never replace their original lines or invalidate paid-day checks.
                patch = {}
                if 'half_print' in row and (local.get('yarim_baski') is True) != (row['half_print'] is True):
                    patch['yarim_baski'] = row['half_print'] is True
                number = siparis_numarasi({'bulut_siparis_no':row.get('order_number')})
                if number and number != str(local.get('bulut_siparis_no')):
                    patch['bulut_siparis_no'] = int(number)
                if uid in items:
                    identities = self._cloud_book_identities(items[uid],local)
                    if identities != local.get('kitap_gecmis_kimlikleri'):
                        patch['kitap_gecmis_kimlikleri'] = identities
                if patch:
                    staged.append((uid,{**local, **patch}))
        if full_order_snapshot:
            # A complete RTDB response is authoritative, including zero rows.
            # Old local cloud orders omitted after production cutover are ghosts;
            # retain work explicitly in the durable outbox and never prune it.
            remote_ids={str(r.get('id')) for r in payload['orders']
                        if isinstance(r,dict) and r.get('id') and not r.get('deleted_at')}
            staged_ids={uid for uid,_ in staged}
            protected=pending_order_ids
            for local in list(self.siparisler):
                uid=str(local.get('bulut_id') or '')
                if uid and uid not in remote_ids and uid not in staged_ids and str(local.get('id')) not in protected:
                    staged.append((uid,None))
                    staged_ids.add(uid)
        if not staged:return reset_changes+(['__muhasebe__'] if accounting_changed else [])+(['__katalog__'] if catalog_changed else [])+(['__envanter__'] if inventory_changed else [])
        previous=[dict(x) for x in self.siparisler]
        ids={int(x['id']) for x in self.siparisler if str(x.get('id','')).isdigit()}
        latest=max(ids or {0});changed=[]
        try:
            for uid,converted in staged:
                current=existing.get(uid)
                if converted is None:
                    changed.append(current['id']);self.siparisler.remove(current)
                elif current is not None:
                    sid=current['id'];current.clear();current.update(converted);current['id']=sid;changed.append(sid)
                else:
                    intended=int(converted.get('bulut_siparis_no') or 0)
                    sid=intended if intended>=1 and intended not in ids else latest+1
                    while sid in ids:sid+=1
                    latest=max(latest,sid);ids.add(sid)
                    converted['id']=sid;self.siparisler.append(converted);changed.append(sid)
            self._cloud_applying=True
            self.siparisleri_kaydet()
            self._son_id=latest
            self._atomik_json_yaz(self.sayac_dosyasi,{'son_id':latest})
        except Exception:
            self.siparisler=previous;raise
        finally:self._cloud_applying=False
        if accounting_changed:changed.append('__muhasebe__')
        if catalog_changed:changed.append('__katalog__')
        if inventory_changed:changed.append('__envanter__')
        return reset_changes+changed

    def restore_catalog_cache(self, uid):
        # Keep the first grid and PDF watcher on the last known catalog.
        # Never use this cache as a server revision or write it to the cloud.
        import hashlib
        key=hashlib.sha256(str(uid).encode()).hexdigest()
        path=Path(self.siparis_dosyasi).parent/('catalog_'+key+'.json')
        self._catalog_file=None
        try:
            cached=json.loads(path.read_text(encoding='utf-8'))
            if isinstance(cached,dict) and cached.get('epoch')==self.cloud_epoch:
                self.apply_cloud_catalog(cached)
        except (OSError,ValueError,TypeError,OverflowError):
            pass
        finally:
            self._restored_revision=self.cloud_catalog_revision
            self.cloud_catalog_revision=None
            self._catalog_file=path

    def apply_cloud_catalog(self,payload):
        revision=payload.get('catalog_revision')
        rows=payload.get('books')
        if not isinstance(rows,list) or not revision:return False
        if revision==self.cloud_catalog_revision:return False
        mapping={};books=[];groups={}
        archived={}
        for row in rows:
            if not isinstance(row,dict):continue
            code=str(row.get('code') or '').strip()
            if not code:continue
            book={'kod':code,'isim':str(row.get('name') or code),
                 'sayfa':max(0,int(row.get('page_count') or 0)),
                 'renkli_opsiyon':bool(row.get('supports_color')),
                 'grup':str(row.get('group_name') or 'Tekil Kitaplar')}
            book['grup_temiz']=tr_kucult(book['grup'])
            if not row.get('is_active'):
                archived[code]=book
                continue
            mapping[code]=book;books.append(book)
        if not mapping:
            raise ValueError('Bulut katalog boş, yerel katalog korunuyor.')
        # The RTDB UUID-key iteration order is NOT the book code order.
        def sort_code(book):
            code=str(book.get('kod') or '').strip()
            return (0,int(code),code) if code.isdecimal() else (1,code.casefold(),code)
        books.sort(key=sort_code)
        for book in books:
            groups.setdefault(book['grup'],[]).append(book['kod'])
        if (getattr(self,'_catalog_file',None) and self.cloud_catalog_revision is None
                and getattr(self,'_restored_revision',None)==revision
                and mapping==self.katalog and archived==self.archived_catalog):
            self.cloud_catalog_revision=revision
            return False
        self.katalog.clear();self.katalog.update(mapping)
        self._book_title_index=None
        self.kitaplar.clear();self.kitaplar.extend(books)
        self.gruplar.clear();self.gruplar.update(groups)
        self.archived_catalog=archived
        self.cloud_catalog_revision=revision
        path=getattr(self,'_catalog_file',None)
        if path:
            fields=('code','name','page_count','group_name','supports_color','is_active')
            snapshot=[{k:r.get(k) for k in fields} for r in rows if isinstance(r,dict)]
            try:
                self._atomik_json_yaz(str(path),dict(epoch=self.cloud_epoch,
                    catalog_revision=revision,books=snapshot))
            except OSError:
                pass
        return True

    def bulut_bilinen_kayitlar(self):
        """Imported IDs and deletion tombstones. Prevents re-import after local deletion."""
        known = {str(o['bulut_id']) for o in self.siparisler if o.get('bulut_id')}
        if os.path.exists(self.bulut_gorulenler_dosyasi):
            with open(self.bulut_gorulenler_dosyasi, encoding='utf-8') as f:
                stored = json.load(f)
            if not isinstance(stored, list) or not all(isinstance(x,str) for x in stored):
                raise ValueError('Bulut aktarılan kayıtlar dosyası geçersiz.')
            known.update(stored)
        return known

    def bulut_siparislerini_havuza_al(self, batches, errors=None):
        """Import fresh mobile orders once, preserving every existing desktop order."""
        known = self.bulut_bilinen_kayitlar()
        next_id = max([0, self._son_id] +
                      [int(o['id']) for o in self.siparisler if str(o.get('id', '')).isdigit()])
        imported = []
        for row, items in batches:
            cloud_id = str(row.get('id', '')).strip()
            if not cloud_id or cloud_id in known:
                continue
            try:
                order = self._convert_cloud_order(row, items)
            except (ValueError, TypeError, KeyError, OverflowError) as exc:
                if errors is None:
                    # Preserve the original strict behavior for existing callers.
                    raise
                errors.append('Sipariş ' + cloud_id[:12] + ': ' + str(exc)[:160])
                continue
            next_id += 1
            order['id'] = next_id
            imported.append(order)
            known.add(cloud_id)
        if not imported:
            return []
        self.siparisler.extend(imported)
        try:
            self.siparisleri_kaydet()
        except Exception:
            del self.siparisler[-len(imported):]
            raise
        self._son_id = next_id
        try:
            self._atomik_json_yaz(self.sayac_dosyasi, {'son_id': next_id})
        except OSError:
            pass  # Orders file remains the authoritative counter.
        return [row['id'] for row in imported]

    def yeni_siparis_id(self):
        yeni = self._son_id + 1
        self._atomik_json_yaz(self.sayac_dosyasi, {"son_id": yeni})
        self._son_id = yeni
        return yeni

    # Durumlar tek kayıtta tutulur; eski kayıtlar aktif sipariş kabul edilir.
    DURUMLAR = ("havuz", "aktif", "tamamlandi")

    @staticmethod
    def siparis_durumu(siparis):
        durum = siparis.get("durum", "aktif")
        return durum if durum in ERPDatabase.DURUMLAR else "aktif"

    @staticmethod
    def kolileme_tamam(siparis):
        kitaplar = siparis.get("kitaplar", [])
        if not isinstance(kitaplar, list) or not kitaplar:
            return False
        try:
            return all(int(k["adet"]) > 0 and
                       int(k.get("koli", 0)) >= int(k["adet"]) for k in kitaplar)
        except (KeyError, TypeError, ValueError):
            return False

    def durumdaki_siparisler(self, durum):
        if durum not in self.DURUMLAR:
            raise ValueError("Geçersiz sipariş durumu")
        return [s for s in self.siparisler if self.siparis_durumu(s) == durum]

    @staticmethod
    def kargo_kategorisi(siparis):
        """Telafi öncelikli; normal açık adres siparişini ayrı tut."""
        kind = tr_kucult(siparis.get('siparis_turu', ''))
        platform = tr_kucult(siparis.get('platform', ''))
        if 'telafi' in kind:
            return 'telafi'
        if 'acik adres' in platform or 'acik adres' in kind:
            return 'acik_adres'
        return None

    def siparis_durumunu_degistir(self, siparis, yeni_durum, kargo_ucreti=None):
        from datetime import datetime
        eski = self.siparis_durumu(siparis)
        if siparis.get('iade_tarihi'):
            raise ValueError('Önce Yönetici iade işaretini geri almalı.')
        if (eski, yeni_durum) not in (("havuz", "aktif"), ("aktif", "tamamlandi"), ("aktif", "havuz"), ("tamamlandi", "aktif")):
            raise ValueError("İzin verilmeyen sipariş geçişi")
        if yeni_durum in ('aktif','tamamlandi') and pending_notice(siparis):
            raise ValueError('Sipariş güncellemesi okunup onaylanmadan işlem yapılamaz.')
        if yeni_durum == "tamamlandi" and not self.kolileme_tamam(siparis):
            raise ValueError("Bütün kitaplar kolilenmeden sipariş tamamlanamaz")
        if siparis not in self.siparisler:
            raise ValueError("Sipariş bulunamadı")
        category = self.kargo_kategorisi(siparis) if yeni_durum == 'tamamlandi' else None
        if category is not None:
            if kargo_ucreti is None:
                raise ValueError('Telafi veya açık adres siparişinde kargo ücreti girilmelidir.')
            try:
                fee = Decimal(str(kargo_ucreti).strip().replace(',', '.'))
            except (InvalidOperation, ValueError) as exc:
                raise ValueError('Kargo ücreti sayı olmalıdır.') from exc
            if not fee.is_finite() or not Decimal('0') <= fee <= Decimal('10000000'):
                raise ValueError('Kargo ücreti 0 ile 10.000.000 TL arasında olmalıdır.')
            fee = float(round(fee, 2))
        onceki = dict(siparis)
        if category is not None:
            siparis['kargo_ucreti'] = fee
            siparis['kargo_turu'] = category
        siparis["durum"] = yeni_durum
        if yeni_durum == "aktif":
            siparis["isleme_alinma_tarihi"] = datetime.now().astimezone().isoformat(timespec="seconds")
            siparis.pop("tamamlanma_tarihi", None)
        elif yeni_durum == "tamamlandi":
            siparis["tamamlanma_tarihi"] = datetime.now().astimezone().isoformat(timespec="seconds")
        else:
            siparis.pop("isleme_alinma_tarihi", None)
            siparis.pop("tamamlanma_tarihi", None)
        try:
            self.siparisleri_kaydet()
        except Exception:
            siparis.clear()
            siparis.update(onceki)
            raise

    def set_order_returned(self,siparis,returned,reason=None):
        if siparis not in self.siparisler or self.siparis_durumu(siparis)!='tamamlandi':
            raise ValueError('Yalnız tamamlanan sipariş iade edilebilir.')
        if self.cloud_api or self.cloud_required:
            if not getattr(self,'owner_admin_request',None):
                raise ValueError('Yönetici yetkisi gerekli.')
            if (not siparis.get('bulut_id') or str(siparis['id']) in self._pending or
                any(str(e.get('local_id'))==str(siparis['id']) for e in self._status_events+self._progress_events)):
                raise ValueError('Önce siparişin bulut eşitlemesi tamamlanmalı.')
        reason = ' '.join(str(reason or '').split()) if returned else ''
        if returned and (not reason or len(reason)>500):
            raise ValueError('İade sebebi 1–500 karakter arasında olmalıdır.')
        if (bool(siparis.get('iade_tarihi'))==bool(returned) and
                (not returned or siparis.get('iade_sebebi','')==reason)):return
        old=dict(siparis)
        if returned:
            if not siparis.get('iade_tarihi'):
                siparis['iade_tarihi']=datetime.now().astimezone().isoformat(timespec='seconds')
            siparis['iade_sebebi']=reason
        else:
            siparis.pop('iade_tarihi',None)
            siparis.pop('iade_sebebi',None)
        try:self.siparisleri_kaydet()
        except Exception:
            siparis.clear();siparis.update(old)
            raise

    def set_open_address_shipping_fee(self,siparis,value):
        if self.kargo_kategorisi(siparis)!='acik_adres':
            raise ValueError('Yalnız açık adres siparişi.')
        return self.set_shipping_fee(siparis,value)

    def set_shipping_fee(self,siparis,value):
        """Owner UI only; cloud method independently checks workstation role."""
        if siparis not in self.siparisler or self.siparis_durumu(siparis) not in ('aktif','tamamlandi'):
            raise ValueError('Yalnız aktif veya tamamlanan sipariş düzenlenebilir.')
        category=self.kargo_kategorisi(siparis)
        if category not in ('acik_adres','telafi') or (category=='telafi' and self.siparis_durumu(siparis)!='tamamlandi'):
            raise ValueError('Yalnız açık adres veya tamamlanan telafi siparişi.')
        if self.cloud_api or self.cloud_required:
            if not siparis.get('bulut_id') or str(siparis['id']) in self._pending:
                raise ValueError('Önce siparişin bulut eşitlemesi tamamlanmalı.')
            if not getattr(self,'owner_admin_request',None):
                raise ValueError('Yönetici yetkisi gerekli.')
        try:fee=Decimal(str(value).replace(',','.'))
        except (InvalidOperation,ValueError) as exc:raise ValueError('Geçersiz kargo ücreti.') from exc
        if not fee.is_finite() or not Decimal(0)<=fee<=Decimal(10000000):
            raise ValueError('Kargo ücreti 0 ile 10.000.000 TL arasında olmalı.')
        old=dict(siparis)
        siparis['kargo_ucreti']=float(round(fee,2))
        siparis['kargo_turu']=category
        try:self.siparisleri_kaydet()
        except Exception:
            siparis.clear();siparis.update(old)
            raise

    def siparis_sil(self, siparis):
        """Her durumdaki siparişi onay sonrasında atomik yedekli kayıtla sil."""
        if siparis.get('iade_tarihi'):
            raise ValueError('İadeli kayıt korunur; önce iade işaretini geri alın.')
        if self.siparis_durumu(siparis) not in ('havuz', 'aktif', 'tamamlandi'):
            raise ValueError('Geçersiz sipariş durumu.')
        if siparis not in self.siparisler:
            raise ValueError('Sipariş bulunamadı.')
        position = self.siparisler.index(siparis)
        if siparis.get('bulut_id'):
            previous_seen = self.bulut_bilinen_kayitlar()
            previous_seen.add(str(siparis['bulut_id']))
            self._atomik_json_yaz(self.bulut_gorulenler_dosyasi, sorted(previous_seen))
        cloud_id=str(siparis.get('bulut_id') or '')
        if cloud_id:self._deleted_cloud_ids.add(cloud_id)
        self.siparisler.pop(position)
        try:
            self.siparisleri_kaydet()
        except Exception:
            self.siparisler.insert(position, siparis)
            if cloud_id:self._deleted_cloud_ids.discard(cloud_id)
            raise

    def _book_page_count(self, item, order=None):
        """Fallback for v2.0.15 snapshots stored as 0 despite a known book page count."""
        code=str(item.get("kod") or "").strip()
        try:
            saved=max(0,int(item.get("sayfa_birim") if item.get("sayfa_birim") is not None else item.get("sayfa") or 0))
        except (TypeError,ValueError):
            saved=0
        if order is not None:
            record=(order.get('kitap_gecmis_kimlikleri') or {}).get(code)
            if record is not None:
                # Firebase's positive original value is authoritative; do not
                # display an old cached fallback from a reused code.
                original=(record.get('tur_sayfa') or {}).get(str(item.get('tur','SB')).upper(),record.get('sayfa'))
                if original:return int(original)
                info=self.order_book_info(order,item)
                return max(0,int(info.get('sayfa') or 0))
        if saved:
            return saved  # Keep a valid historical snapshot, even after catalog changes.
        try:
            return max(0,int((self.order_book_info(order,item) if order is not None else self.katalog.get(code,{})).get("sayfa") or 0))
        except (TypeError,ValueError):
            return 0

    def siparis_ozeti(self, siparis):
        """Kitap adedi, SB/RNK adedi ve toplam basılacak sayfa."""
        sb = rnk = sayfa = hazir = koli = 0
        for item in siparis.get("kitaplar", []):
            try:
                adet = max(0, int(item.get("adet", 0)))
                kitap_sayfa = self._book_page_count(item,siparis)
                hazir += min(adet, max(0, int(item.get("hazir", 0))))
                koli += min(adet, max(0, int(item.get("koli", 0))))
            except (ValueError, TypeError):
                continue
            if str(item.get("tur", "SB")).upper() in ("RNK", "RENKLİ", "RENKLI"):
                rnk += adet
            else:
                sb += adet
            sayfa += adet * kitap_sayfa
        return {"adet": sb + rnk, "sb": sb, "rnk": rnk, "sayfa": sayfa, "hazir": hazir, "koli": koli}

    def siparis_duzenle(self, siparis, alanlar, yeni_kitaplar):
        """Havuz/aktif siparişlerde tüm alanları tek atomik işlemle kaydeder."""
        if self.siparis_durumu(siparis) not in ("havuz", "aktif"):
            raise ValueError("Tamamlanan sipariş önce aktife geri alınmalıdır")
        if siparis not in self.siparisler:
            raise ValueError("Sipariş bulunamadı")
        if any(e.get('kind')=='notice_ack' and str(e.get('local_id'))==str(siparis['id'])
               for e in self._status_events):
            raise ValueError('Bu siparişin önceki okundu kaydı eşitlenirken yeniden düzenlenemez.')
        if not yeni_kitaplar:
            raise ValueError("Sipariş en az bir kitap içermelidir")
        historical=any(self.order_book_info(siparis,x)['guncel_kod']!=str(x.get('kod'))
                       for x in siparis.get('kitaplar',[]))
        if historical:
            def quantities(rows):
                return sorted((str(x.get('kod')),str(x.get('tur','SB')).upper(),int(x.get('adet',0)),
                               int(x.get('hazir',0)),int(x.get('koli',0))) for x in rows)
            if quantities(yeni_kitaplar)!=quantities(siparis['kitaplar']):
                raise ValueError('Eski kitap kodları doğrulanmadan siparişin kitap satırları değiştirilemez.')
        if not historical and not all(str(x.get("kod", "")) in self.katalog for x in yeni_kitaplar):
            raise ValueError("Katalogda bulunmayan kitap kodu var")
        if not str(alanlar.get("kod", "")).strip():
            raise ValueError("Kargo kodu / adres boş olamaz")
        # Compensation orders have no sale revenue; never persist a hidden
        # stale price when an order is reclassified as Telafi.
        is_telafi = "telafi" in tr_kucult(alanlar.get("siparis_turu", ""))
        try:
            ciro = 0.0 if is_telafi else float(str(alanlar.get("ciro", 0)).replace(",", "."))
        except (ValueError, TypeError) as exc:
            raise ValueError("Ciro sayısal olmalıdır") from exc
        if not 0 <= ciro < 1_000_000_000:
            raise ValueError("Ciro geçerli aralıkta değil")
        temiz = []
        birlesmis = {}
        for item in yeni_kitaplar:
            kod = str(item.get("kod", "")).strip()
            tur = str(item.get("tur", "SB")).upper()
            if tur not in ("SB", "RNK"):
                raise ValueError("Kitap türü SB veya RNK olmalıdır")
            try:
                adet = int(item.get("adet", 0))
                hazir = int(item.get("hazir", 0))
                koli = int(item.get("koli", 0))
            except (ValueError, TypeError) as exc:
                raise ValueError("Kitap miktarları tam sayı olmalıdır") from exc
            if adet <= 0 or not (0 <= koli <= hazir <= adet):
                raise ValueError("Geçersiz kitap / hazırlık / koli adedi")
            key = (kod, tur)
            if key not in birlesmis:
                info=self.katalog.get(kod,{})
                pages=max(0,int(info.get("sayfa") or 0))
                birlesmis[key] = {"kod": kod, "tur": tur, "adet": 0, "hazir": 0,
                                  "koli": 0,"isim":str(info.get("isim") or kod),
                                  "sayfa":pages,"sayfa_birim":pages}
            for fld, val in (("adet", adet), ("hazir", hazir), ("koli", koli)):
                birlesmis[key][fld] += val
        temiz = copy.deepcopy(siparis["kitaplar"]) if historical else list(birlesmis.values())
        note = clean_note(alanlar.get("order_note", siparis.get("order_note")))
        onceki = dict(siparis)
        siparis.update({
            "platform": str(alanlar.get("platform", "")).strip(),
            "kod": str(alanlar["kod"]).strip(),
            "ciro": ciro,
            "siparis_turu": str(alanlar.get("siparis_turu", "")).strip(),
            "yarim_baski": alanlar.get("yarim_baski", siparis.get("yarim_baski")) is True,
            "kitaplar": temiz,
        })
        try:
            if not historical:
                siparis.pop("kitap_gecmis_kimlikleri",None)
            if note or "order_note" in siparis:
                siparis["order_note"] = note
            notice = make_notice(onceki, siparis)
            if notice:
                siparis["order_notice"] = notice
            self.siparisleri_kaydet()
        except Exception:
            siparis.clear()
            siparis.update(onceki)
            raise

    def queue_notice_ack(self, siparis, expected):
        """Persist receipt before closing the dialog; existing worker sends it."""
        if siparis not in self.siparisler or revision(siparis)!=expected:
            raise ValueError('Sipariş yeniden değişti; güncel uyarıyı açın.')
        if not pending_notice(siparis):return
        if not (self.cloud_api or self.cloud_required):
            self.apply_notice_ack(siparis,expected,acknowledge(siparis,expected))
            return
        sid=str(siparis['id'])
        if not siparis.get('bulut_id') and sid not in self._pending:
            raise ValueError('Sipariş önce bulutla eşleştirilmelidir.')
        actor=str(getattr(self.cloud_api,'uid',None) or 'local')
        receipt=acknowledge(siparis,expected,actor)
        previous_revision=self._next_revision
        previous_started=self._pending_started
        self._next_revision+=1
        event={'kind':'notice_ack','sequence':self._next_revision,'op_id':str(uuid.uuid4()),
               'local_id':sid,'order_id':siparis.get('bulut_id'),
               'notice_revision':expected,'actor':actor}
        self._status_events.append(event)
        if not self._pending_started:self._pending_started=time.monotonic()
        try:
            self._write_outbox()
        except Exception:
            self._status_events.remove(event)
            self._next_revision=previous_revision
            self._pending_started=previous_started
            raise
        # Queue is authoritative even if cache write fails. Do not report an
        # accepted receipt until local cache also succeeds.
        try:
            self.apply_notice_ack(siparis,expected,receipt)
        except Exception:
            self._status_events.remove(event)
            self._next_revision=previous_revision
            self._pending_started=previous_started
            self._write_outbox()
            raise

    def apply_notice_ack(self, siparis, expected, notice, base_version=None, version=None):
        if siparis not in self.siparisler or revision(siparis) != expected:
            raise ValueError('Sipariş yeniden değişti; güncel uyarıyı açın.')
        previous = siparis.get('order_notice')
        previous_version = siparis.get('bulut_version')
        if notice.get('ack_revision') != expected:
            raise ValueError('Okundu onayı doğrulanamadı.')
        siparis['order_notice'] = notice
        if version is not None and previous_version == base_version:
            siparis['bulut_version'] = version
        self._cloud_applying = True
        try:
            self.siparisleri_kaydet()
        except Exception:
            siparis['order_notice'] = previous
            if previous_version is None:
                siparis.pop('bulut_version',None)
            else:
                siparis['bulut_version'] = previous_version
            raise
        finally:
            self._cloud_applying = False

    def siparis_ilerleme_degistir(self, siparis, kod, tur, hazir, koli):
        """Tek kitap varyantı için basıldı/kolilendi sayısını güvenle kaydeder."""
        if pending_notice(siparis):
            raise ValueError('Önce sipariş güncellemesini okuyup onaylayın.')
        if self.siparis_durumu(siparis) not in ("havuz", "aktif"):
            raise ValueError("Bu siparişin ilerlemesi değiştirilemez")
        if siparis not in self.siparisler:
            raise ValueError("Sipariş bulunamadı")
        item = next((x for x in siparis.get("kitaplar", [])
                     if str(x.get("kod")) == str(kod) and str(x.get("tur", "SB")).upper() == str(tur).upper()), None)
        if item is None:
            raise ValueError("Kitap siparişte bulunamadı")
        adet = int(item.get("adet", 0))
        if not (0 <= koli <= hazir <= adet):
            raise ValueError("Önce hazırlanma, sonra kolileme işaretlenmelidir")
        onceki = (item.get("hazir", 0), item.get("koli", 0))
        item["hazir"], item["koli"] = hazir, koli
        try:
            self.siparisleri_kaydet()
        except Exception:
            item["hazir"], item["koli"] = onceki
            raise

    def siparis_toplu_ilerlet(self, siparis, kitap_kodlari, hedef, *, variants=None):
        """Seçili kitap kodlarının SB/RNK varyantlarını tek kayıtla ilerletir.

        Kolilemede daha önce hazırlanmış olmayan kopya otomatik hazırlanmaz;
        işlem reddedilir ve sipariş olduğu gibi kalır.
        """
        if pending_notice(siparis):
            raise ValueError('Önce sipariş güncellemesini okuyup onaylayın.')
        if self.siparis_durumu(siparis) != 'aktif':
            raise ValueError('İlerleme yalnızca aktif siparişte yapılabilir.')
        if siparis not in self.siparisler:
            raise ValueError('Sipariş bulunamadı.')
        if hedef not in ('hazir', 'koli'):
            raise ValueError('Bilinmeyen ilerleme işlemi.')
        kodlar = {str(k) for k in kitap_kodlari}
        if not kodlar:
            raise ValueError('En az bir kitap seçilmelidir.')
        hedefler = [x for x in siparis.get('kitaplar', [])
                    if str(x.get('kod')) in kodlar and (variants is None or
                    (str(x.get('kod')), str(x.get('tur','SB')).upper()) in variants)]
        if not hedefler:
            raise ValueError('Seçilen kitaplar siparişte bulunamadı.')
        if hedef == 'koli' and any(int(x.get('hazir', 0)) != int(x.get('adet', 0))
                                   for x in hedefler):
            raise ValueError('Toplu kolilemeden önce seçili kitapların tamamı hazırlanmalıdır.')
        onceki = [(x, x.get('hazir', 0), x.get('koli', 0)) for x in hedefler]
        for x in hedefler:
            x[hedef] = int(x['adet'])
        try:
            self.siparisleri_kaydet()
        except Exception:
            for x, hazir, koli in onceki:
                x['hazir'], x['koli'] = hazir, koli
            raise
        return len(hedefler)

    def siparis_kitaplarini_degistir(self, siparis, yeni_kitaplar):
        self.siparis_duzenle(siparis, {
            "platform": siparis.get("platform", ""),
            "kod": siparis.get("kod", ""),
            "ciro": siparis.get("ciro", 0),
            "siparis_turu": siparis.get("siparis_turu", ""),
        }, yeni_kitaplar)

    def siparis_gruplari(self, siparis):
        """Aynı kitap kodunu SB ve RNK varyantlarıyla tek başlık altında toplar."""
        gruplar = {}
        for item in siparis.get("kitaplar", []):
            kod = str(item.get("kod", "")).strip()
            if not kod:
                continue
            tur = str(item.get("tur", "SB")).upper()
            try:
                adet = max(0, int(item.get("adet", 0)))
                hazir = min(adet, max(0, int(item.get("hazir", 0))))
                koli = min(hazir, max(0, int(item.get("koli", 0))))
            except (ValueError, TypeError):
                continue
            bilgi = self.order_book_info(siparis,item)
            grup = gruplar.setdefault(kod, {
                "kod": kod, "isim": bilgi.get("isim", kod), "kitap_grubu": bilgi.get("grup", ""),
                "kitap": bilgi, "guncel_kod": bilgi["guncel_kod"], "kod_etiketi": bilgi["kod_etiketi"],
                "sayfa_birim": self._book_page_count(item,siparis),
                "adet": 0, "hazir": 0, "koli": 0,
                "sb": 0, "sb_hazir": 0, "sb_koli": 0,
                "rnk": 0, "rnk_hazir": 0, "rnk_koli": 0,
            })
            grup["adet"] += adet
            grup["hazir"] += hazir
            grup["koli"] += koli
            if tur == "RNK":
                grup["rnk"] += adet
                grup["rnk_hazir"] += hazir
                grup["rnk_koli"] += koli
            else:
                grup["sb"] += adet
                grup["sb_hazir"] += hazir
                grup["sb_koli"] += koli
        liste = list(gruplar.values())
        # Numeric book-code order applies consistently to order details,
        # overview, active tracking and archive. Never change saved order lines.
        def book_sort_key(group):
            code = str(group.get("guncel_kod") or group.get("kod") or "").strip()
            return (0, int(code), code) if code.isdecimal() else (1, code.casefold(), code)
        liste.sort(key=book_sort_key)
        for g in liste:
            g["sayfa_toplam"] = g["sayfa_birim"] * g["adet"]
            g["hazir_sayfa"] = g["sayfa_birim"] * max(0, g["adet"] - g["hazir"])
        return liste

    def siparis_ara_metin(self, siparis):
        alanlar = [siparis_numarasi(siparis), str(siparis.get("platform", "")), str(siparis.get("kod", "")), str(siparis.get("siparis_turu", ""))]
        for grup in self.siparis_gruplari(siparis):
            alanlar.extend([grup.get("kod", ""), grup.get("guncel_kod", ""), grup.get("isim", ""), grup.get("kitap_grubu", "")])
        return " ".join(str(x) for x in alanlar if x)

    def durum_istatistikleri(self, durum):
        toplam = {"siparis": 0, "ciro": 0.0, "adet": 0, "sayfa": 0, "sb": 0, "rnk": 0, "hazir": 0, "koli": 0, "hazir_sayfa": 0}
        for siparis in self.durumdaki_siparisler(durum):
            ozet = self.siparis_ozeti(siparis)
            toplam["siparis"] += 1
            toplam["ciro"] += float(siparis.get("ciro", 0) or 0)
            for anahtar in ("adet", "sayfa", "sb", "rnk", "hazir", "koli"):
                toplam[anahtar] += ozet.get(anahtar, 0)
            toplam["hazir_sayfa"] += sum(g["sayfa_birim"] * max(0, g["adet"] - g["hazir"]) for g in self.siparis_gruplari(siparis))
        return toplam

    def _bul_excel(self):
        adaylar = [
            self.excel_dosyasi,
            "KİTAPS.xlsx",
            "KITAPS.xlsx",
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "KİTAPS.xlsx"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "KITAPS.xlsx"),
        ]
        for aday in adaylar:
            if aday and os.path.exists(aday):
                return aday
        return None

    def sepet_hafiza_kontrol(self):
        """Uygulama açılışında yarım kalmış sepet var mı kontrol eder."""
        if os.path.exists(self.sepet_dosyasi):
            try:
                with open(self.sepet_dosyasi, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict) and any(isinstance(t, dict) and any(isinstance(v, int) and v > 0 for v in t.values()) for t in data.values()):
                        self.hafiza_sepet = data
                        self.sepet_kurtarilabilir = True
            except Exception as e:
                print(f"⚠️ Sepet hafızası okunamadı: {e}")

    def sepeti_hafizaya_kaydet(self):
        """Sepetteki her değişiklikte verileri güvenli JSON deposuna yazar."""
        try:
            self._atomik_json_yaz(self.sepet_dosyasi, self.secili_siparisler)
        except Exception as e:
            print(f"❌ Sepet hafızaya kaydedilemedi: {e}")

    def sepeti_hafizadan_sil(self):
        """Sipariş tamamlandığında veya reddedildiğinde hafızayı temizler."""
        if os.path.exists(self.sepet_dosyasi):
            try:
                os.remove(self.sepet_dosyasi)
            except Exception:
                pass

    def katalog_yukle(self):
        dosya = self._bul_excel()
        if not dosya:
            print(f"❌ HATA: '{self.excel_dosyasi}' konumunda Excel dosyası bulunamadı!")
            return

        try:
            wb = openpyxl.load_workbook(dosya, data_only=True)
            ws = wb.active

            # 1. Adım: Tüm Birleştirilmiş Hücreleri (Merged Cells) Doğru Koordinatlarla Haritalandır
            merged_lookup = {}
            for m_range in ws.merged_cells.ranges:
                min_c, min_r, max_c, max_r = m_range.min_col, m_range.min_row, m_range.max_col, m_range.max_row
                parent_val = ws.cell(row=min_r, column=min_c).value
                if parent_val is None or str(parent_val).strip() == "":
                    for rr in range(min_r, max_r + 1):
                        for cc in range(min_c, max_c + 1):
                            v = ws.cell(row=rr, column=cc).value
                            if v is not None and str(v).strip() != "":
                                parent_val = v
                                break
                        if parent_val is not None and str(parent_val).strip() != "":
                            break

                if parent_val is not None and str(parent_val).strip() != "":
                    temiz_parent = " - ".join([p.strip() for p in str(parent_val).splitlines() if p.strip()])
                    for r in range(min_r, max_r + 1):
                        for c in range(min_c, max_c + 1):
                            merged_lookup[(r, c)] = temiz_parent

            def hucre_oku(r, c):
                if (r, c) in merged_lookup:
                    return merged_lookup[(r, c)]
                val = ws.cell(row=r, column=c).value
                if val is None:
                    return ""
                return " - ".join([p.strip() for p in str(val).splitlines() if p.strip()])

            # 2. Adım: Başlık satırını ve sütun indekslerini tespit et
            baslik_satiri = 1
            for r in range(1, min(10, ws.max_row + 1)):
                satir_metni = " ".join([tr_kucult(ws.cell(row=r, column=c).value or "") for c in range(1, ws.max_column + 1)])
                if "kod" in satir_metni and ("ad" in satir_metni or "sayfa" in satir_metni):
                    baslik_satiri = r
                    break

            kod_col = None
            isim_col = None
            sayfa_col = None
            renkli_col = None
            grup_cols = []
            haric_kelimeler = ("fiyat", "stok", "maliyet", "tutar", "barkod", "adet", "koli")

            for c in range(1, ws.max_column + 1):
                baslik = tr_kucult(hucre_oku(baslik_satiri, c))
                if "kod" in baslik and kod_col is None:
                    kod_col = c
                elif ("kitap ad" in baslik or baslik in ("ad", "adi", "isim", "kitap")) and isim_col is None:
                    isim_col = c
                elif "sayfa" in baslik and sayfa_col is None:
                    sayfa_col = c
                elif "renk" in baslik and renkli_col is None:
                    renkli_col = c
                elif any(k in baslik for k in ("grub", "grup", "kategor", "seri", "set", "bolum", "klinik", "brans", "tur")):
                    grup_cols.append(c)

            # Başlığı olmasa bile yan sütunlara yazılmış (ÇTS Klinik, TTS Klinik vb.) merged/metin kategori sütunlarını yakala
            ana_sutunlar = {kod_col, isim_col, sayfa_col, renkli_col}
            for c in range(1, ws.max_column + 1):
                if c in ana_sutunlar or c in grup_cols:
                    continue
                baslik = tr_kucult(hucre_oku(baslik_satiri, c))
                if any(hk in baslik for hk in haric_kelimeler):
                    continue
                for r in range(baslik_satiri + 1, ws.max_row + 1):
                    v = hucre_oku(r, c)
                    v_low = tr_kucult(v)
                    if v_low and v_low not in ("nan", "none", "nat", "x", "evet", "hayir", "var", "yok") and not v_low.replace(".", "", 1).isdigit():
                        grup_cols.append(c)
                        break

            self.katalog.clear()
            self._book_title_index=None
            self.kitaplar.clear()
            self.gruplar.clear()

            basarili = 0
            for r in range(baslik_satiri + 1, ws.max_row + 1):
                kod_ham = ws.cell(row=r, column=kod_col).value if kod_col else None
                sayfa_ham = ws.cell(row=r, column=sayfa_col).value if sayfa_col else None
                if kod_ham is None or (sayfa_ham is None and not self.allow_missing_pages):
                    continue
                try:
                    sayfa = int(float(sayfa_ham))
                    if sayfa <= 0:
                        if not self.allow_missing_pages:continue
                        sayfa=0
                except (ValueError, TypeError):
                    if not self.allow_missing_pages:continue
                    sayfa=0

                try:
                    kod_str = str(int(float(kod_ham))) if str(kod_ham).strip().replace(".", "", 1).isdigit() else str(kod_ham).strip()
                except Exception:
                    kod_str = str(kod_ham).strip()

                isim = hucre_oku(r, isim_col) if isim_col else f"Kitap #{kod_str}"
                if self.allow_missing_pages and (not isim_col or not str(isim).strip() or not kod_str):
                    continue
                renkli_val = tr_kucult(hucre_oku(r, renkli_col)) if renkli_col else ""
                renkli_opsiyon = (renkli_val == "x") or ("partial" in renkli_val) or (renkli_val == "evet")

                satir_kategorileri = []
                for gc in grup_cols:
                    g_val = hucre_oku(r, gc).strip()
                    if g_val and tr_kucult(g_val) not in ("nan", "none", "nat", ""):
                        if g_val not in satir_kategorileri:
                            satir_kategorileri.append(g_val)

                grup_ham = " - ".join(satir_kategorileri) if satir_kategorileri else "Tekil Kitaplar"
                grup_temiz = tr_kucult(grup_ham)

                veri = {
                    "kod": kod_str,
                    "isim": isim,
                    "sayfa": sayfa,
                    "renkli_opsiyon": renkli_opsiyon,
                    "grup": grup_ham,
                    "grup_temiz": grup_temiz,
                }
                self.katalog[kod_str] = veri
                self.kitaplar.append(veri)

                if grup_ham not in self.gruplar:
                    self.gruplar[grup_ham] = []
                self.gruplar[grup_ham].append(kod_str)
                basarili += 1

            wb.close()
            print(f"Katalog yuklendi: {basarili} kitap, {len(self.gruplar)} kategori.")

        except Exception as e:
            print(f"Excel katalog okuma hatasi: {e!a}")
    @staticmethod
    def _kargo_kodu_esleme_anahtari(value):
        """Normalize a shipping code without fuzzy matching other addresses."""
        value=str(value or '').strip()
        if not value:
            return None
        compact=''.join(value.split())
        if compact.isdecimal():
            return ('numeric',compact)
        return ('text',' '.join(value.casefold().split()))

    def ayni_kargo_kodlu_siparisler(self,code):
        """Existing orders with the same code; no new Firebase request."""
        key=self._kargo_kodu_esleme_anahtari(code)
        if key is None:
            return []
        matches=[
            row for row in self.siparisler
            if isinstance(row,dict) and not row.get('deleted_at')
            and self._kargo_kodu_esleme_anahtari(row.get('kod'))==key
        ]
        return sorted(matches,key=lambda row:str(row.get('tarih') or ''),reverse=True)

    def yeni_siparis_olustur(self, alanlar, kitaplar):
        """Katalog sepetini havuza ekler; eski JSON şemasını aynen kullanır."""
        if not str(alanlar.get("kod") or "").strip():
            raise ValueError("Kargo kodu / adres boş olamaz.")
        is_telafi = alanlar.get("siparis_turu") == "Telafi Sipariş"
        try:
            ciro = 0.0 if is_telafi else float(str(alanlar.get("ciro", 0)).replace(",", "."))
        except (TypeError, ValueError) as exc:
            raise ValueError("Ciro sayısal olmalı.") from exc
        if not 0 <= ciro < 1_000_000_000 or (not is_telafi and ciro < 0.01):
            raise ValueError("Normal sipariş için sıfırdan büyük bir ciro girin.")
        temiz = self._temiz_kitaplar(kitaplar)
        # ID yazımıyla sipariş kaydını tek dosyada bütünlüklü tutar.
        sid = max([0, self._son_id] + [int(s['id']) for s in self.siparisler if str(s.get('id','')).isdigit()]) + 1
        yeni = {"id": sid, "tarih": datetime.now().astimezone().isoformat(timespec="seconds"),
                "platform": str(alanlar.get("platform", "Manuel"))[:100],
                "kod": str(alanlar["kod"]).strip()[:500], "ciro": ciro,
                "siparis_turu": str(alanlar.get("siparis_turu", ""))[:100],
                "yarim_baski": alanlar.get("yarim_baski") is True,
                "durum": "havuz", "kitaplar": temiz}
        note = clean_note(alanlar.get("order_note"))
        if note:
            yeni["order_note"] = note
            yeni["order_notice"] = make_notice(None, yeni)
        previous_pending = self._pending.get(str(sid))
        self.siparisler.append(yeni)
        try:
            self.siparisleri_kaydet()
        except Exception:
            self.siparisler.pop()
            # The outbox is persisted before the order file. Undo only this insert.
            if self._pending.get(str(sid)) != previous_pending:
                if previous_pending is None:
                    self._pending.pop(str(sid), None)
                else:
                    self._pending[str(sid)] = previous_pending
                self._write_outbox()
            raise
        # Sipariş dosyası otoritedir. Sayaç güncellemesi başarısız olsa bile
        # kalıcı siparişi var olmadığı sanıp tekrar oluşturmayız.
        self._son_id = sid
        try:
            self._atomik_json_yaz(self.sayac_dosyasi, {"son_id": sid})
        except OSError:
            pass
        return yeni

    def _temiz_kitaplar(self, kitaplar):
        if not isinstance(kitaplar, list) or not kitaplar:
            raise ValueError("En az bir kitap seçilmeli.")
        total = {}
        for k in kitaplar:
            code = str(k.get('kod','')).strip()
            kind = str(k.get('tur','SB')).upper()
            if code not in self.katalog or kind not in ('SB','RNK'):
                raise ValueError("Kitap kodu veya baskı türü geçersiz.")
            try:
                n, ready, box = (int(k.get(x,0)) for x in ('adet','hazir','koli'))
            except (TypeError, ValueError) as exc:
                raise ValueError("Adet, hazır ve koli sayısal olmalı.") from exc
            if not 1 <= n <= 100000 or not 0 <= box <= ready <= n:
                raise ValueError("Önce hazırla, sonra kolile. Adet 1-100000 aralığında olmalı.")
            key = (code,kind)
            if key not in total:
                catalog_book=self.katalog[code]
                pages=max(0,int(catalog_book.get("sayfa") or 0))
                total[key] = {'kod':code, 'tur':kind, 'adet':0, 'hazir':0,
                              'koli':0, 'isim':str(catalog_book.get("isim") or code),
                              'sayfa':pages,'sayfa_birim':pages}
            for name,num in [('adet',n),('hazir',ready),('koli',box)]:
                total[key][name] += num
        return list(total.values())

    def sepeti_oku(self):
        if not os.path.exists(self.sepet_dosyasi):
            return {}
        with open(self.sepet_dosyasi,encoding='utf8') as file:
            cart=json.load(file)
        return cart if isinstance(cart,dict) else {}

    def sepeti_yaz(self, cart):
        if not isinstance(cart,dict):
            raise ValueError('Sepet veri biçimi hatalı.')
        self._atomik_json_yaz(self.sepet_dosyasi,cart)

    def yedek_al(self):
        folder = Path(self.siparis_dosyasi).parent / 'yedekler'
        folder.mkdir(parents=True,exist_ok=True)
        dest=folder/f"alfa_yedek_{datetime.now():%Y%m%d_%H%M%S_%f}.json"
        if os.path.exists(self.siparis_dosyasi):
            shutil.copy2(self.siparis_dosyasi,dest)
        else:
            dest.write_text('[]',encoding='utf8')
        return dest
