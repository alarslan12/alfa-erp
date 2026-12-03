"""Owner-only Firebase RTDB administration with Firebase Rules and no embedded admin secrets."""
from __future__ import annotations
import base64
import copy
from datetime import datetime, timezone
import uuid

from alfa_rtdb import DeviceError, Workstation, WORKSPACE_ID
from inventory_batches import stock_batches, batch_stock_quantity


def _owner(client):
    if not client.paired:
        raise DeviceError("Önce Firebase cihazını etkinleştir.")
    me = client._get("members/" + client.uid)
    if not isinstance(me, dict) or me.get("role") != "owner" or me.get("active") is not True:
        raise DeviceError("Bu işlem yalnızca yetkili Yönetici cihazında yapılabilir.", 403)


def staff_catalog_import(client, incoming):
    """Approved staff/owner may update books but not other admin settings."""
    if not isinstance(client,Workstation) or not client.paired:
        raise DeviceError("Önce Firebase cihaz yetkisini etkinleştir.",403)
    member=client._get("members/"+client.uid)
    if not isinstance(member,dict) or member.get("active") is not True or member.get("role") not in ("staff","owner"):
        raise DeviceError("Excel yükleme için onaylı Personel/Yönetici yetkisi gerekli.",403)
    return _catalog(client,incoming)


def _catalog(client, incoming):
    """Replace the active Firebase book catalog by the Excel's BOOK CODE.

    Never map titles by array position: older RTDB imports shifted code 508/
    509/510 while still looking plausible in the card list. Do not publish a
    new revision until the server confirms all active books and mobile data.
    """
    from pathlib import Path
    import json
    import os
    import tempfile
    from cihaz_sifreleme import DATA

    if not isinstance(incoming,list) or not 1 <= len(incoming) <= 2000:
        raise DeviceError("Katalog 1–2000 kitap içermeli.",422)
    prepared={}
    for raw in incoming:
        if not isinstance(raw,dict):
            raise DeviceError("Excel kitap kaydı geçersiz.",422)
        code=str(raw.get("code") or "").strip()
        name=str(raw.get("name") or "").strip()
        if not code or not name or len(code)>80 or len(name)>350:
            raise DeviceError("Excel'de kodu veya adı boş/geçersiz kitap var.",422)
        if any(ch in code for ch in '.#$[]/') or code in prepared:
            raise DeviceError("Tekrarlanan veya Firebase'de geçersiz kitap kodu: "+code,422)
        try:
            pages=int(raw.get("page_count") or 0)
        except (TypeError,ValueError,OverflowError):
            raise DeviceError("Sayfa sayısı geçersiz: "+code,422) from None
        if pages<0 or pages>100000:
            raise DeviceError("Sayfa sayısı aralık dışında: "+code,422)
        prepared[code]={
            "code":code,"name":name,
            "group_name":str(raw.get("group_name") or "Tekil Kitaplar")[:200],
            "page_count":pages,
            "supports_color":bool(raw.get("supports_color")),
        }
    current=client._get("books") or {}
    if not isinstance(current,dict):
        raise DeviceError("Firebase kitap arşivi beklenmeyen biçimde; yazma yapılmadı.",422)
    prev_public=client._get("public_catalog")
    if not isinstance(prev_public,(dict,list,type(None))):
        raise DeviceError("Firebase mobil katalog biçimi geçersiz; yazma yapılmadı.",422)

    # Preserve the old catalog as a local recoverable backup before ANY write.
    backup_dir=Path(DATA)/"catalog_backups"
    backup_dir.mkdir(parents=True,exist_ok=True)
    now=datetime.now(timezone.utc).isoformat()
    with tempfile.NamedTemporaryFile(
            mode="w",encoding="utf-8",prefix="before_excel_",
            suffix=".json",dir=backup_dir,delete=False) as snapshot:
        json.dump({"saved_at":now,"workspace_id":WORKSPACE_ID,
                   "books":current,"public_catalog":prev_public},
                  snapshot,ensure_ascii=False)
        backup_path=snapshot.name
    os.chmod(backup_path,0o600)

    grouped={}
    for uid,old in current.items():
        if not isinstance(old,dict):continue
        code=str(old.get("code") or "").strip()
        if code:grouped.setdefault(code,[]).append((uid,old))
    updates={};public={}
    for code,book in prepared.items():
        candidates=grouped.get(code,[])
        # Reuse the record with the matching book name if present, otherwise
        # keep a stable existing UUID. All duplicates become inactive.
        ordered=sorted(candidates,key=lambda x:(
            str(x[1].get("name") or "").casefold()!=book["name"].casefold(),
            x[1].get("is_active") is not True,str(x[0])))
        chosen_id,previous=(ordered[0] if ordered else (str(uuid.uuid4()),{}))
        pages=book["page_count"]
        # Blank/unknown page count does not erase a valid previous page count
        # when both code and title match. A renamed code needs Excel authority.
        if pages==0 and previous.get("name")==book["name"]:
            pages=max(0,int(previous.get("page_count") or 0))
        book=dict(book,page_count=pages)
        public[code]=dict(book)
        data={**previous,**book,
              "id":chosen_id,"workspace_id":WORKSPACE_ID,
              "is_active":True,"updated_at":now,
              "created_at":previous.get("created_at") or now,
              "version":int(previous.get("version") or 0)+1}
        if any(data.get(k)!=previous.get(k) for k in
               ("code","name","group_name","page_count","supports_color","is_active")):
            updates[chosen_id]=data
        for duplicate_id,duplicate in ordered[1:]:
            if duplicate.get("is_active") is not False:
                updates[duplicate_id]={**duplicate,"is_active":False,
                                      "updated_at":now,
                                      "version":int(duplicate.get("version") or 0)+1}
    for uid,old in current.items():
        if not isinstance(old,dict):continue
        if str(old.get("code") or "") not in prepared and old.get("is_active") is not False:
            updates[uid]={**old,"is_active":False,"updated_at":now,
                          "version":int(old.get("version") or 0)+1}

    # A single PATCH avoids an hours-long 500-item update and is atomic for
    # the books subtree. Some older rules reject parent PATCH while allowing
    # child PUT; in that case retry only at individual permitted leaf paths.
    if updates:
        try:
            client._request("PATCH","books",updates,timeout=45)
        except DeviceError as error:
            if error.status not in (400,403,405):
                raise
            for uid,data in updates.items():
                client._request("PUT","books/"+uid,data)

    actual=client._get("books") or {}
    if not isinstance(actual,dict):
        raise DeviceError("Katalog doğrulanamadı; eski yedek korundu.",409)
    active={}
    for row in actual.values():
        if not isinstance(row,dict) or row.get("is_active") is not True:
            continue
        code=str(row.get("code") or "").strip()
        if code in active:
            raise DeviceError("Bulutta yinelenen aktif kitap kodu "+code+
                              "; önceki katalog yedeği korundu.",409)
        active[code]=row
    if set(active)!=set(public):
        raise DeviceError("Katalog sunucu doğrulaması başarısız: "+
                          str(len(active))+" aktif / "+str(len(public))+
                          " Excel kitabı. Önceki yedek korundu.",409)
    for code,book in public.items():
        remote=active[code]
        if any(remote.get(k)!=book.get(k) for k in book):
            raise DeviceError("Firebase kitap kodu "+code+
                              " Excel'deki bilgiyle uyuşmuyor; yedek korundu.",409)

    # RTDB can decode dense numeric-key maps as JSON arrays, so normalize
    # readback by each book's explicit code instead of list indexes.
    def as_code_map(raw):
        rows=raw.values() if isinstance(raw,dict) else raw
        return {str(row["code"]):row for row in (rows or [])
                if isinstance(row,dict) and row.get("code") is not None}

    client._request("PUT","public_catalog",public)
    public_readback=as_code_map(client._get("public_catalog"))
    if public_readback!=public:
        raise DeviceError("Mobil katalog yazıldı ancak doğrulanamadı; "
                          "revizyon artırılmadı, yedek saklandı.",409)
    client._bump("catalog")
    client._catalog_cache=public
    return {"count":len(public),"updated":len(updates),
            "verified":True,"backup":str(backup_path)}


def _upsert_product(client,product):
    """Edit master-product metadata without touching quantities or batches."""
    if not isinstance(product,dict):
        raise DeviceError("Ürün bilgileri geçersiz",422)
    pid=str(product.get("id") or uuid.uuid4())
    if not pid or any(ch in pid for ch in ".#$[]/"):
        raise DeviceError("Geçersiz ürün kimliği",422)
    title=str(product.get("title") or "").strip()
    if not title:
        raise DeviceError("Ürün adı zorunlu",422)
    allowed=("sku","title","category","tags","description",
             "attributes","image_url","active")
    for _ in range(8):
        old,etag,_=client._request("GET","inventory/products/"+pid,etag=True)
        if old is not None and not isinstance(old,dict):
            raise DeviceError("Ürün kaydı bozuk",422)
        now=datetime.now(timezone.utc).isoformat()
        fresh=copy.deepcopy(old) if old else {
            "quantity":0,"cost_price":0.0,"sale_price":0.0,
            "in_inventory":False,"sales_history":{}}
        for key in allowed:
            if key in product:
                fresh[key]=copy.deepcopy(product[key])
        fresh.update(id=pid,title=title,workspace_id=WORKSPACE_ID,
                     updated_at=now,created_at=(old or {}).get("created_at") or now)
        fresh["version"]=int((old or {}).get("version") or 0)+1
        if old is None:
            fresh["in_inventory"]=False
        try:
            client._request("PUT","inventory/products/"+pid,fresh,match=etag)
            try:client._bump("inventory")
            except DeviceError:pass
            return {"product":fresh}
        except DeviceError as exc:
            if exc.status!=409:raise
    raise DeviceError("Ürün eşzamanlı düzenleniyor; yeniden deneyin",409)



def _archive_product(client,product_id,active):
    """Soft archive/restore; never remove purchases or sales from Firebase."""
    pid=str(product_id or "")
    if not pid:
        raise DeviceError("Ürün kimliği gerekli",422)
    for _ in range(8):
        old,etag,_=client._request("GET","inventory/products/"+pid,etag=True)
        if not isinstance(old,dict):
            raise DeviceError("Ürün bulunamadı",404)
        updated=copy.deepcopy(old)
        now=datetime.now(timezone.utc).isoformat()
        updated["active"]=bool(active)
        updated["archived_at"]=None if active else now
        updated["archived_by"]=None if active else client.uid
        updated["version"]=int(old.get("version") or 0)+1
        updated["updated_at"]=now
        try:
            client._request("PUT","inventory/products/"+pid,updated,match=etag)
            try:client._bump("inventory")
            except DeviceError:pass
            return {"active":bool(active),"product_id":pid}
        except DeviceError as exc:
            if exc.status!=409:raise
    raise DeviceError("Ürün başka cihazda değiştiriliyor; yeniden dene",409)


def _cancel_sale(client,product_id,sale_id,reason):
    """Compensate a completed sale inside ONE conditional product write.

    Keep the original sale, purchase lot and costs for immutable audit.
    Exactly one reversal is possible, even when two owners click together.
    """
    pid=str(product_id or "")
    sid=str(sale_id or "")
    reason=str(reason or "").strip()[:180]
    if not pid or not sid or not reason:
        raise DeviceError("Satış, ürün ve iptal nedeni zorunludur",422)
    for _ in range(8):
        old,etag,_=client._request("GET","inventory/products/"+pid,etag=True)
        if not isinstance(old,dict):
            raise DeviceError("Satışa ait ürün bulunamadı",404)
        updated=copy.deepcopy(old)
        history=updated.get("sales_history") or {}
        sale=history.get(sid)
        if not isinstance(sale,dict):
            raise DeviceError("Bu satış kaydı bulunamadı",404)
        if sale.get("cancelled_at"):
            return {"already_cancelled":True,"sale_id":sid}
        batches=stock_batches(updated)
        lot_id=str(sale.get("batch_id") or "")
        batch=batches.get(lot_id)
        if not isinstance(batch,dict):
            raise DeviceError("Eski alım partisi bulunamadı; otomatik iptal güvenli değil",409)
        qty=int(sale.get("quantity") or 0)
        total=int(batch.get("quantity") or 0)
        remaining=int(batch.get("remaining") or 0)
        if qty<1 or remaining<0 or remaining+qty>total:
            raise DeviceError("Stok hareketleri tutarsız; iptal için manuel inceleme gerekli",409)
        if batch_stock_quantity(updated)!=int(updated.get("quantity") or 0):
            raise DeviceError("Stok ve parti toplamları farklı; iptal engellendi",409)
        batch["remaining"]=remaining+qty
        batches[lot_id]=batch
        now=datetime.now(timezone.utc).isoformat()
        sale.update(cancelled_at=now,cancelled_by=client.uid,cancel_reason=reason)
        history[sid]=sale
        updated.update(stock_batches=batches,sales_history=history,
                       quantity=int(old.get("quantity") or 0)+qty,
                       updated_at=now,version=int(old.get("version") or 0)+1)
        try:
            client._request("PUT","inventory/products/"+pid,updated,match=etag)
            try:client._bump("inventory")
            except DeviceError:pass
            return {"cancelled":True,"sale_id":sid,"restored_quantity":qty}
        except DeviceError as exc:
            if exc.status!=409:raise
    raise DeviceError("İptal sırasında eşzamanlı stok değişikliği; yeniden dene",409)


def _acquire_product(client,product_id,quantity,unit_cost):
    """Owner adds a distinct timestamped purchase-cost batch with ETag CAS."""
    pid=str(product_id or "")
    try:
        qty=int(quantity)
        cost=round(float(unit_cost),2)
    except (TypeError,ValueError,OverflowError):
        raise DeviceError("Alım adedi veya maliyeti geçersiz",422) from None
    if qty<1 or qty>100000 or not 0<=cost<=999999999:
        raise DeviceError("Alım adedi veya maliyeti geçersiz",422)
    batch_id=str(uuid.uuid4())
    for _ in range(8):
        current,etag,_=client._request("GET","inventory/products/"+pid,etag=True)
        if not isinstance(current,dict) or not current.get("active",True):
            raise DeviceError("Katalog ürünü bulunamadı",404)
        fresh=copy.deepcopy(current)
        if batch_stock_quantity(fresh)!=int(fresh.get("quantity") or 0):
            raise DeviceError("Stok toplamı ile parti kayıtları uyuşmuyor",409)
        batches=stock_batches(fresh)
        now=datetime.now(timezone.utc).isoformat()
        batch={"id":batch_id,"quantity":qty,"remaining":qty,
               "unit_cost":cost,"received_at":now,"device_id":client.uid}
        batches[batch_id]=batch
        fresh.update(stock_batches=batches,
                     quantity=int(fresh.get("quantity") or 0)+qty,
                     cost_price=cost,in_inventory=True,
                     updated_at=now,version=int(fresh.get("version") or 0)+1)
        try:
            client._request("PUT","inventory/products/"+pid,fresh,match=etag)
            try:client._bump("inventory")
            except DeviceError:pass
            return {"product_id":pid,"batch":batch,"quantity":fresh["quantity"]}
        except DeviceError as exc:
            if exc.status!=409:raise
    raise DeviceError("Stok başka bilgisayarda değişti; yeniden deneyin",409)


def _payment(client,days,paid,fingerprints,financial=None,expected=None,legacy_baselines=None,legacy_recovery=None):
    from datetime import date
    from muhasebe_veri import financial_rows,snapshot_net,recover_legacy_snapshot
    from mobil_siparis_donusum import _timestamp
    if not isinstance(days,list) or not days or len(days)>366:
        raise DeviceError("Geçersiz muhasebe dönemi",422)
    try:
        days=list(dict.fromkeys(date.fromisoformat(str(d)).isoformat() for d in days))
    except ValueError:
        raise DeviceError("Geçersiz muhasebe tarihi",422) from None
    rows=client._get("accounting") or {}
    existing={str(v.get("accounting_day")):v for v in rows.values()}
    now=datetime.now(timezone.utc).isoformat()
    if financial is None or expected is None:
        # Older client may not overwrite a newer monetary baseline.
        raise DeviceError("Muhasebe kaydı için Güncelleme Merkezi'nden yeni sürümü yükleyin.",409)
    if not isinstance(financial,dict) or not isinstance(expected,dict):
        raise DeviceError("Muhasebe önizlemesi geçersiz",422)
    if legacy_baselines is not None and (not isinstance(legacy_baselines,dict) or set(legacy_baselines)!=set(days)):
        raise DeviceError("Eski ödeme tutarı geçersiz",422)
    if legacy_recovery is not None and (not isinstance(legacy_recovery,list) or len(days)!=1 or legacy_baselines is not None):
        raise DeviceError('Geçmiş ödeme doğrulaması geçersiz',422)
    # Check the actual financial snapshot against the owner preview, not the
    # historical fingerprint. No catalog/progress data is needed for money.
    source=client._get("orders") or {}
    remote=[]
    for uid,entry in source.items():
        if not isinstance(entry,dict) or entry.get("deleted_at") or entry.get("status")!="tamamlandi":continue
        completed=_timestamp(entry.get("completed_at") or entry.get("created_at"))
        if completed[:10] not in days:continue
        remote.append({"bulut_id":uid,"durum":"tamamlandi","tamamlanma_tarihi":completed,
                       "ciro":entry.get("gross_amount"),"platform":entry.get("platform"),
                       "kod":entry.get("shipping_reference"),"siparis_turu":entry.get("order_type"),
                       "kargo_ucreti":entry.get("shipping_fee"),"iade_tarihi":entry.get("returned_at")})
    actual=financial_rows(remote)
    prepared=[]
    for day in days:
        previous=existing.get(day)
        if financial.get(day,{})!=actual.get(day,{}):
            raise DeviceError("Sipariş tutarları değişmiş veya eşitleme bekliyor. Güncel veriyi kontrol edin.",409)
        if expected.get(day)!=previous:
            raise DeviceError("Muhasebe başka cihazda değişti; yeniden kontrol edin.",409)
        uid=str((previous or {}).get("id") or uuid.uuid5(uuid.UUID(WORKSPACE_ID),"accounting:"+day))
        path="accounting/"+uid
        before,etag,_=client._request("GET",path,etag=True)
        if before!=previous or not etag:
            raise DeviceError("Muhasebe başka cihazda değişti; yeniden kontrol edin.",409)
        if legacy_recovery is not None:
            if not previous or not previous.get('paid') or isinstance(previous.get('settled_net_cents'),int):
                raise DeviceError('Eski ödeme kaydı değişmiş; yeniden kontrol edin.',409)
            if financial_rows(legacy_recovery).get(day,{})!=actual.get(day,{}):
                raise DeviceError('Güncel sipariş görünümü değişmiş.',409)
            recovered=recover_legacy_snapshot(day,previous.get('completion_fingerprint'),previous.get('paid_at'),legacy_recovery,source)
            if recovered is None:
                raise DeviceError('Geçmiş ödeme tutarı kayıtlarla kesin doğrulanamadı. Gerçek önceki ödenen tutarı girin.',409)
            row={**previous,'settled_net_cents':snapshot_net(recovered),'settled_orders':recovered,'updated_at':now}
        elif legacy_baselines is not None:
            amount=legacy_baselines[day]
            if not previous or not previous.get("paid") or isinstance(previous.get("settled_net_cents"),int):
                raise DeviceError("Eski ödeme kaydı değişmiş; yeniden kontrol edin.",409)
            if type(amount) is not int or abs(amount)>100000000000000:
                raise DeviceError("Eski ödeme tutarı geçersiz",422)
            row={**previous,"settled_net_cents":amount,"settled_orders":None,"updated_at":now}
        else:
            current=actual.get(day,{})
            if paid and not current and not previous:
                raise DeviceError("Seçili günde tamamlanan sipariş bulunmuyor.",409)
            row={**(previous or {}),"id":uid,"workspace_id":WORKSPACE_ID,"accounting_day":day,
                 "paid":bool(paid),"completion_fingerprint":str((fingerprints or {}).get(day) or ""),
                 "paid_at":now if paid else None,"updated_at":now,
                 "settled_net_cents":snapshot_net(current) if paid else None,
                 "settled_orders":current if paid else None}
        prepared.append((path,row,etag))
    written=0
    try:
        for path,row,etag in prepared:
            client._request("PUT",path,row,match=etag)
            written+=1
    except DeviceError as exc:
        if written:
            client._bump("orders")
            raise DeviceError(f"{written} gün kaydedildi; kalan günlerde çakışma var. Güncel muhasebeyi kontrol edin.",409) from exc
        raise
    client._bump("orders")
    return {"accounting_days":list((client._get("accounting") or {}).values())}


def _report_keys(raw):
    if not isinstance(raw,list) or len(raw)>70:
        raise DeviceError("En fazla 70 hata kaydı seçilebilir.",422)
    keys=list(dict.fromkeys(str(x) for x in raw))
    if any(not k or len(k)>90 or any(c in k for c in ".#$[]/") for k in keys):
        raise DeviceError("Hata raporu kimliği geçersiz",422)
    return keys


def _remove_error_reports(client,ids,reviewed_only=False):
    reviewed=client.read_error_acks() if reviewed_only else None
    removed=0
    failures=[]
    for key in _report_keys(ids):
        if reviewed is not None and key not in reviewed:
            continue
        try:
            # Delete the report first; if live rules reject deletion, keep its
            # review receipt. A missing report can still have an orphan ack.
            if client._get("error_reports/"+key) is not None:
                client._request("DELETE","error_reports/"+key)
            if client._get("error_acks/"+key) is not None:
                client._request("DELETE","error_acks/"+key)
            removed+=1
        except DeviceError as exc:
            failures.append({"id":key,"status":exc.status})
    return {"removed":removed,"failures":failures}


def admin_request(cloud,action,timeout=None,**kwargs):
    client=cloud if isinstance(cloud,Workstation) else Workstation()
    _owner(client)
    if action=="admin_catalog":
        return _catalog(client,kwargs.get("books"))
    if action=="admin_devices":
        members=client._get("members") or {}
        requests=client._get("device_requests") or {}
        if not isinstance(members,dict) or not isinstance(requests,dict):
            raise DeviceError("Cihaz listesi veri biçimi geçersiz",422)
        devices=[]
        for uid,row in members.items():
            if not isinstance(row,dict):
                continue
            request=requests.get(uid) or {}
            if not isinstance(request,dict):
                request={}
            devices.append({"id":uid,"device_name":row.get("name") or request.get("name") or uid,
                "active":row.get("active") is True,
                "device_role":row.get("role"),
                "last_seen_at":row.get("last_seen_at"),
                "created_at":row.get("created_at") or request.get("created_at"),
                "is_current":uid==client.uid})
        return {"devices":devices}
    if action in ("admin_revoke","admin_rename_device"):
        uid=str(kwargs.get("id") or "")
        if not uid or len(uid)>128 or any(c in uid for c in ".#$[]/"):
            raise DeviceError("Cihaz kimliği geçersiz",422)
        if action=="admin_revoke" and uid==client.uid:
            raise DeviceError("Kendi yönetici cihazını iptal edemezsin",422)
        name=str(kwargs.get("name") or "").strip()
        if action=="admin_rename_device" and (not name or len(name)>120):
            raise DeviceError("Cihaz adı 1–120 karakter olmalıdır",422)
        for _ in range(4):
            old,etag,_=client._request("GET","members/"+uid,etag=True)
            if not isinstance(old,dict) or not etag:
                raise DeviceError("Cihaz bulunamadı veya sürümü doğrulanamadı",404)
            fresh=dict(old)
            if action=="admin_revoke":
                fresh["active"]=False
            else:
                fresh["name"]=name
            try:
                client._request("PUT","members/"+uid,fresh,match=etag)
                return {"updated":True}
            except DeviceError as exc:
                if exc.status!=409:
                    raise
        raise DeviceError("Cihaz başka bir yönetici tarafından değiştirildi",409)
    if action=="admin_prune_devices":
        members=client._get("members") or {}
        if not isinstance(members,dict):
            raise DeviceError("Cihaz kayıtları okunamadı",422)
        candidates=[uid for uid,record in members.items()
                    if isinstance(record,dict) and record.get("active") is False
                    and uid!=client.uid][:80]
        removed=0
        failures=[]
        for uid in candidates:
            try:
                record,etag,_=client._request("GET","members/"+uid,etag=True)
                if (not isinstance(record,dict) or record.get("active") is not False
                        or uid==client.uid):
                    continue
                # A concurrently re-approved device must never be deleted.
                if not etag:
                    raise DeviceError("Cihaz sürümü doğrulanamadı",409)
                client._request("DELETE","members/"+uid,match=etag)
                removed+=1
                try:
                    request,request_etag,_=client._request(
                        "GET","device_requests/"+uid,etag=True)
                    if request is not None and request_etag:
                        client._request("DELETE","device_requests/"+uid,match=request_etag)
                except DeviceError:
                    # The inactive membership was removed. Leave an unrelated
                    # or newly changed pairing request for explicit review.
                    pass
            except DeviceError as exc:
                failures.append({"id":uid,"status":exc.status})
        return {"removed":removed,"failures":failures}
    if action=="admin_review_errors":
        done=0
        failures=[]
        for key in _report_keys(kwargs.get("ids")):
            try:
                if client._get("error_reports/"+key) is not None:
                    if client._get("error_acks/"+key) is None:
                        client.review_error_report(key)
                    done+=1
            except DeviceError as exc:
                failures.append({"id":key,"status":exc.status})
        return {"reviewed":done,"failures":failures}
    if action=="admin_delete_error":
        return _remove_error_reports(client,[kwargs.get("id") or ""])
    if action=="admin_delete_errors":
        return _remove_error_reports(client,kwargs.get("ids"))
    if action=="admin_purge_reviewed_errors":
        return _remove_error_reports(client,kwargs.get("ids"),reviewed_only=True)
    if action=="admin_audit":
        # Archived legacy records are intentionally NOT readable by
        # staff/owner RTDB rules. Fetching it used to return HTTP 401, falsely
        # shown as "Firebase oturumu gecersiz".
        # Only user-requested refresh accesses this data; no background loop.
        orders=client._get("orders") or {}
        activities=[]
        for row in orders.values():
            if not isinstance(row,dict):continue
            for event in (row.get("event_log") or {}).values():
                if isinstance(event,dict):activities.append(event)
        # Old imported audit records can be large; read only once on demand.
        # Production reset removes legacy audit while preserving book catalog.
        legacy_unavailable=False
        try:
            audit=client._get("audit") or {}
        except DeviceError as exc:
            if exc.status not in (403,404):
                raise
            audit={}
            legacy_unavailable=True
        return {"device_activity":activities,
                "audit_events":list(audit.values()) if isinstance(audit,dict) else [],
                "legacy_unavailable":legacy_unavailable}
    if action=="admin_inventory_upsert":
        return _upsert_product(client,kwargs.get("product"))
    if action=="admin_inventory_archive":
        return _archive_product(client,kwargs.get("product_id"),kwargs.get("active"))
    if action=="admin_inventory_cancel_sale":
        return _cancel_sale(client,kwargs.get("product_id"),
                            kwargs.get("sale_id"),kwargs.get("reason"))
    if action=="admin_inventory_acquire":
        return _acquire_product(client,kwargs.get("product_id"),
                                kwargs.get("quantity"),kwargs.get("unit_cost"))
    if action=="admin_inventory_image":
        if kwargs.get("mime")!="image/jpeg":
            raise DeviceError("Sadece JPEG görsel destekleniyor",422)
        data=str(kwargs.get("image_base64") or "")
        try:picture=base64.b64decode(data,validate=True)
        except Exception:raise DeviceError("Resim verisi geçersiz",422) from None
        if not 0<len(picture)<=262144:
            raise DeviceError("Firebase ücretsiz kota için görsel en fazla 256KB olmalı",413)
        # Embedding a tiny image is intentionally explicit: avoids needing
        # paid Cloud Storage for Firebase. Never store Admin SDK credentials.
        return {"url":"data:image/jpeg;base64,"+data}
    if action=="admin_payment":
        return _payment(client,kwargs.get("days") or [],kwargs.get("paid"),
                        kwargs.get("fingerprints") or {},kwargs.get("financial"),
                        kwargs.get("expected"),kwargs.get("legacy_baselines"),kwargs.get("legacy_recovery"))
    if action=="admin_setup_code":
        raise DeviceError(
            "Firebase'de kurulum kodu gerekmez. Personel uygulamasını kurup "
            "Cihaz yetkisi düğmesinden UID'yi oluşturun; Yönetici panelinden onaylayın.")
    raise DeviceError("Bu yönetici işlemi Firebase'de henüz etkin değil: "+str(action),503)
