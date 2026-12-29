"""Fast local outsourcing bundle: source PDFs are stored WITHOUT modification.

Only archive entry names are randomized. The original PDF bytes, including any
metadata, watermarks, attachments, annotations and other PDF content, remain
unchanged. No PDF is opened, rendered, re-encoded or uploaded to Firebase.
"""
from __future__ import annotations

from utils import siparis_numarasi
import os
from pathlib import Path
import re
import secrets
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_STORED

from pdf_kitap import PdfKutuphane


class DerlemeHatasi(ValueError):
    """Do not publish an incomplete outsourced printing package."""


def _check_cancel(cancel):
    if cancel is not None and cancel():
        raise InterruptedError('Sipariş derlemesi iptal edildi; eksik ZIP kaydedilmedi.')


def _zip_entry(name):
    """No source filename, timestamp or local permissions in the ZIP entry."""
    entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    entry.compress_type = ZIP_STORED
    entry.create_system = 0
    entry.external_attr = 0
    entry.comment = b''
    entry.extra = b''
    return entry


def _add_file(archive, source, name, cancel):
    """Stream raw bytes directly to ZIP, no rasterization or compression overhead."""
    _check_cancel(cancel)
    entry = _zip_entry(name)
    entry.file_size = source.stat().st_size
    expected_size = entry.file_size
    copied = 0
    # Standard ZIP for small PDFs; ZIP64 only when the actual size requires it.
    with open(source, 'rb') as input_file, archive.open(entry, 'w') as output:
        while True:
            _check_cancel(cancel)
            data = input_file.read(1024 * 1024)
            if not data:
                break
            output.write(data)
            copied += len(data)
    if copied != expected_size or source.stat().st_size != copied:
        raise DerlemeHatasi('PDF derleme sırasında değişti; tekrar deneyin.')


def _random_alias(seen):
    while True:
        alias = secrets.token_hex(6).upper()
        if alias not in seen:
            seen.add(alias)
            return alias


def _book_pages(item, catalog):
    """Match Database._book_page_count: prefer historical per-book snapshot."""
    code = str(item.get('kod') or '').strip()
    raw = item.get('sayfa_birim') if item.get('sayfa_birim') is not None else item.get('sayfa')
    try:
        saved = max(0, int(raw or 0))
    except (TypeError, ValueError):
        saved = 0
    if saved:
        return saved
    try:
        return max(0, int((catalog.get(code) or {}).get('sayfa') or 0))
    except (TypeError, ValueError):
        return 0


def derle_siparis(order, catalog, pdf_folder, desktop, *, codes=None,
                  progress=None, cancel=None, external_root=None):
    """Export one ZIP with the original PDF bytes. No incomplete ZIP on failure.

    codes=None exports every book. Specifying codes exports those selected
    books including all of their SB/RNK variants and quantities.
    """
    sid = siparis_numarasi(order).strip()
    if not re.fullmatch(r'[0-9]{1,10}', sid):
        raise DerlemeHatasi('Geçerli bir sayısal sipariş numarası bulunamadı.')
    root = Path(pdf_folder).expanduser().resolve() if pdf_folder else None
    desktop = Path(desktop).expanduser().resolve()
    if not desktop.is_dir():
        raise DerlemeHatasi('Windows Masaüstü klasörü bulunamadı.')

    selected = None if codes is None else {str(code) for code in codes}
    if selected is not None and not selected:
        raise DerlemeHatasi('Derlemek için en az bir kitap seçin.')
    amounts = {}
    total_pages = 0
    billed_total = 0
    half = bool(order.get('local_derleme') and order.get('yarim_baski'))
    local_options = {}
    external_codes = set()
    for item in order.get('kitaplar', []):
        code = str(item.get('kod', ''))
        if selected is not None and code not in selected:
            continue
        kind = str(item.get('tur', 'SB')).upper()
        if kind not in ('SB', 'RNK'):
            raise DerlemeHatasi('Kitap baskı türü geçersiz.')
        try:
            qty = int(item.get('adet', 0))
        except (ValueError, TypeError):
            raise DerlemeHatasi('Kitap baskı adedi geçersiz.') from None
        if qty < 0:
            raise DerlemeHatasi('Kitap baskı adedi negatif olamaz.')
        if qty:
            if order.get('local_derleme') and item.get('external_pdf'):
                if not re.fullmatch(r'EXT-[0-9a-f]{32}', code):
                    raise DerlemeHatasi('Dış PDF kimliği geçersiz.')
                external_codes.add(code)
            key = (code, kind)
            amounts[key] = amounts.get(key, 0) + qty
            pages = _book_pages(item, catalog)
            total_pages += qty * pages
            if order.get('local_derleme'):
                from siparis_derleme_havuzu import print_options
                local_options[key] = print_options(item, half)
            billed_total += qty * ((pages + 1) // 2 if local_options.get(key, {}).get('yarim_baski') else pages)
    items = [(code, kind, qty) for (code, kind), qty in amounts.items()]
    if not items:
        raise DerlemeHatasi('Seçilen kitaplarda derlenecek baskı bulunamadı.')
    if selected is not None and selected - {code for code, _, _ in items}:
        raise DerlemeHatasi('Seçilen kitaplardan biri bu siparişte bulunamadı.')

    library = None
    if any(code not in external_codes for code, _, _ in items):
        if root is None or not root.is_dir():
            raise DerlemeHatasi('Yerel kitap PDF klasörü bulunamadı.')
        library = PdfKutuphane(root)
        library.folder = root
        library.scan()
    managed_root = Path(external_root).resolve() if external_root else None
    resolved = []
    for code, kind, qty in items:
        if code in external_codes:
            if managed_root is None:
                raise DerlemeHatasi('Dış PDF arşivi bulunamadı.')
            source = managed_root / (code + '.pdf')
            allowed_root = managed_root
        else:
            title = str((catalog.get(code) or {}).get('isim') or '')
            source = library.find(code, title=title)
            allowed_root = root
        if source is None:
            raise DerlemeHatasi('Sipariş #' + sid + ' · PDF bulunamadı: kitap kodu ' + code)
        source = Path(source).resolve()
        if not source.is_file() or not source.is_relative_to(allowed_root) or source.stat().st_size == 0:
            raise DerlemeHatasi('PDF kaynağı bulunamadı, boş veya izin verilen yerel klasörün dışında.')
        resolved.append((source, kind, qty))

    _check_cancel(cancel)
    aliases = set()
    entries = []
    for source, kind, qty in resolved:
        alias = _random_alias(aliases)
        filename = str(qty) + ' ADET - DOSYA_' + alias + '.pdf'
        folder = 'Siyah' if kind == 'SB' else 'Renkli'
        entries.append((source, folder + '/' + filename, qty))

    order_code = str(order.get('kod') or '').replace('\r', ' ').replace('\n', ' ').strip()
    note = [
        'Sipariş Kodu: ' + (order_code if order_code else 'Belirtilmedi'),
        'Toplam Sayfa Sayısı: ' + str(total_pages),
        'Toplam Kitap Sayısı: ' + str(sum(x[2] for x in entries)),
    ]
    if local_options and all(x['yarim_baski'] for x in local_options.values()):
        note.extend(['Baskı düzeni: 1 yüzde 2 sayfa (yarım sayfa hesabı)',
                     'Baskı yüzü sayısı: ' + str(billed_total)])
    elif any(x['yarim_baski'] for x in local_options.values()):
        note.append('Baskı yüzü sayısı: ' + str(billed_total))
    if local_options and any(any(x.values()) for x in local_options.values()):
        note.extend(['', 'Kitap bazında baskı talimatları'])
        numbers = {}
        for (code, kind, qty), (_, path, _) in zip(items, entries):
            options = local_options[code, kind]
            number = numbers.setdefault(code, len(numbers) + 1)
            ref = f'Kitap {number:02d}' if code in external_codes else f'Kitap #{code}'
            note.append(f'{ref} · {kind} · {path}')
            flags = ['1 yüzde 2 sayfa' if options['yarim_baski'] else '1 yüzde 1 sayfa']
            if options['tek_yon']:
                flags.append('Tek yönlü baskı')
            flags.append('Spiralleme yok' if options['spiralsiz'] else 'Spiralli')
            note.append('  ' + ' · '.join(flags))
            if options['kitap_notu']:
                note.extend('  Not: ' + line for line in options['kitap_notu'].splitlines())
    order_note = str(order.get('order_note') or '').strip()
    if order_note:
        note.extend(['', 'Sipariş Notu:', order_note])

    base = ('D' + sid.zfill(3)) if order.get('local_derleme') else ('Sipariş ' + sid)
    # Keep the temporary archive on the same drive as the Desktop, so the
    # final rename is fast and never uses a slow cross-volume copy.
    with tempfile.TemporaryDirectory(prefix='.alfa_siparis_derleme_', dir=desktop.parent) as workspace:
        temp_zip = Path(workspace) / 'derleme.zip'
        with ZipFile(temp_zip, 'w', compression=ZIP_STORED, allowZip64=True) as archive:
            for folder in ('Siyah/', 'Renkli/'):
                archive.writestr(_zip_entry(folder), b'')
            total = len(entries)
            for index, (source, name, _qty) in enumerate(entries, 1):
                _add_file(archive, source, name, cancel)
                if progress is not None:
                    progress(index, total, 1, 1)
            archive.writestr(_zip_entry('BASKI_TALIMATI.txt'),
                             '\r\n'.join(note).encode('utf-8-sig'))
        _check_cancel(cancel)

        # Check the central directory and every expected entry without a
        # second full multi-GB read. Never expose an empty reservation as ZIP.
        with ZipFile(temp_zip, 'r') as check:
            expected_names = {'Siyah/', 'Renkli/', 'BASKI_TALIMATI.txt'} | {name for _, name, _ in entries}
            if set(check.namelist()) != expected_names or len(check.infolist()) != len(expected_names):
                raise DerlemeHatasi('ZIP dosya listesi doğrulanamadı.')
            if any(check.getinfo(name).file_size <= 0 for _, name, _ in entries):
                raise DerlemeHatasi('ZIP içinde boş PDF bulundu.')
            if check.read('BASKI_TALIMATI.txt') != '\r\n'.join(note).encode('utf-8-sig'):
                raise DerlemeHatasi('ZIP baskı talimatı doğrulanamadı.')
        _check_cancel(cancel)

        # Publish the fully closed archive atomically and without overwriting
        # older bundles. Windows rename fails if the target already exists.
        for i in range(1, 10000):
            destination = desktop / (base + ('' if i == 1 else ' (' + str(i) + ')') + '.zip')
            try:
                if os.name == 'nt':
                    os.rename(temp_zip, destination)
                else:
                    os.link(temp_zip, destination)
                return destination
            except FileExistsError:
                continue
        raise DerlemeHatasi('Masaüstünde yeni dosya adı oluşturulamadı.')
