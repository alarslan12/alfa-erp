"""Owner-only outsourcing orders. Separate SQLite; no ERPDatabase or cloud calls."""
from contextlib import closing, contextmanager
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
import sqlite3
import uuid
import re

from siparis_baski_filtresi import billed_pages


def _now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def _amount_cents(value):
    try:
        amount = Decimal(str(value).replace(',', '.'))
        if not amount.is_finite() or not 0 <= amount < 1_000_000_000:
            raise ValueError('Ciro geçerli aralıkta değil.')
        return int((amount * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    except (InvalidOperation, TypeError) as exc:
        raise ValueError('Ciro sayısal olmalı.') from exc


def order_totals(orders):
    result = dict(siparis=0, kitap=0, sayfa=0, ciro_kurus=0)
    for order in orders:
        result['siparis'] += 1
        result['ciro_kurus'] += order['ciro_kurus']
        for item in order['kitaplar']:
            result['kitap'] += item['adet']
            result['sayfa'] += item['adet'] * item['sayfa_birim']
    return result


# All prices are integer kuruş. These rates apply to the local outsourcing pool only.
SB_PAGE_KURUS = 45
RNK_PAGE_KURUS = 55


DEFAULT_RATES = (SB_PAGE_KURUS, RNK_PAGE_KURUS, 3000, 3500, 4000, 4500)


def vendor_name(value):
    name = ' '.join(str(value or '').split())
    if (not name or len(name)>60 or name.endswith('.') or
            re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or
            re.fullmatch(r'(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(?:\..*)?',name,re.I)
            or name.casefold() in ('atanmadı','tümü')):
        raise ValueError('Geçerli, benzersiz bir fasoncu adı girin (en fazla 60 karakter).')
    return name


def export_folder(desktop, order, batch):
    root = Path(desktop)
    vendor = order.get('fasoncu')
    if not vendor and not batch:
        return root
    path = root / (vendor_name(vendor) if vendor else 'Atanmadı')
    path.mkdir(exist_ok=True)
    if path.is_symlink() or path.resolve().parent != root.resolve():
        raise ValueError('Fasoncu klasörü güvenli bir yerel dizin değil.')
    return path


def validate_local(info):
    if not str(info.get('kod') or '').strip():
        raise ValueError('Sipariş kodunu veya adresi girin.')
    cents = _amount_cents(info.get('ciro'))
    if not cents and info.get('siparis_turu') != 'Telafi Sipariş':
        raise ValueError('Sıfırdan büyük bir ciro girin.')
    return cents


DEFAULT_LIMITS = (300, 400, 499)


def spiral_limits(rates):
    # V2.5 stored six prices. The optional suffix stores inclusive upper bounds.
    limits = tuple(rates[6:]) if len(rates) != 6 else DEFAULT_LIMITS
    if (len(limits) != 3 or any(type(n) is not int for n in limits)
            or not 0 < limits[0] < limits[1] < limits[2] <= 999999):
        raise ValueError('Spiral üst sınırları 1 ile 999999 arasında ve artan sırada olmalı.')
    return limits


def spiral_bands(rates):
    """Legacy 6/9 values or [SB, RNK, [[first, last (0 = open), cents], ...]]."""
    if len(rates) == 3 and isinstance(rates[2], (list, tuple)):
        bands = rates[2]
    else:
        a,b,c = spiral_limits(rates)
        bands = [(1,a,rates[2]),(a+1,b,rates[3]),(b+1,c,rates[4]),(c+1,0,rates[5])]
    if not bands:
        raise ValueError('En az bir spiral aralığı ekleyin.')
    previous = None
    for i, row in enumerate(bands, 1):
        if not isinstance(row,(tuple,list)) or len(row)!=3 or any(type(v) is not int for v in row):
            raise ValueError('Spiral aralığı ve ücreti gerekli.')
        low, high, cents = row
        if not 1 <= low <= 1000000 or (high and not low <= high <= 1000000):
            raise ValueError(f'{i}. aralığın üst sınırı başlangıçtan küçük olamaz.')
        if previous is not None and (not previous or low != previous + 1):
            raise ValueError(f'{i}. aralık önceki üst sınırın bir fazlasından başlamalı.')
        if not 0 <= cents <= 99999999:
            raise ValueError('Spiral ücretini kontrol edin.')
        previous = high
    return bands


def spiral_kurus(pages, rates=DEFAULT_RATES):
    if pages <= 0:
        raise ValueError('Spiral fiyatı için kitap sayfa sayısı gerekli.')
    for low, high, cents in spiral_bands(rates):
        if low <= pages and (not high or pages <= high):
            return cents
    return None


def print_options(item, default_half=False):
    return dict(yarim_baski=bool(item.get('yarim_baski', default_half)),
                tek_yon=bool(item.get('tek_yon')), spiralsiz=bool(item.get('spiralsiz')),
                kitap_notu=str(item.get('kitap_notu') or '').strip()[:1000])


def _apply_options(book, item):
    for key, value in print_options(item).items():
        if key in item:
            if value or key == 'yarim_baski':
                book[key] = value
            else:
                book.pop(key, None)


def local_book_index(catalog):
    from database import ERPDatabase
    index = {}
    for code, book in catalog.items():
        key = ERPDatabase._book_identity_key(book.get('isim'))
        if key:
            index[key] = None if key in index else str(code)
    return index


def local_book_code(item, index):
    from database import ERPDatabase
    code = str(item['kod'])
    if item.get('external_pdf') or index is None:
        return code
    return index.get(ERPDatabase._book_identity_key(item.get('isim')))


def fason_totals(orders):
    """Current tariff estimate from the preserved local per-book snapshots.

    No catalog lookup, Firebase write or historical data mutation. A missing
    page count makes cost and margin unknown, rather than overstating profit.
    Margin is revenue-weighted: (revenue - cost) / revenue.
    """
    orders = list(orders)
    result = order_totals(orders)
    result.update(sb_sayfa=0, rnk_sayfa=0, baski_sayfa=0, yarim_siparis=0, yarim_kitap=0, eksik_kitap=0, tarife_disi=0,
                  sb_maliyet_kurus=0, rnk_maliyet_kurus=0, spiral_kurus=0)
    for order in orders:
        rates = order.get('tarife') or DEFAULT_RATES
        half = bool(order.get('yarim_baski', False))
        result['yarim_siparis'] += int(any(x.get('yarim_baski', half) for x in order['kitaplar']))
        for item in order['kitaplar']:
            qty, pages = item['adet'], item['sayfa_birim']
            result['yarim_kitap'] += qty if item.get('yarim_baski', half) else 0
            kind = item['tur']
            if kind not in ('SB', 'RNK') or pages <= 0:
                result['eksik_kitap'] += qty
                continue
            pages = billed_pages(pages, item.get('yarim_baski', half))
            result['baski_sayfa'] += pages * qty
            key = 'sb' if kind == 'SB' else 'rnk'
            rate = rates[0 if kind == 'SB' else 1]
            result[key + '_sayfa'] += pages * qty
            result[key + '_maliyet_kurus'] += pages * qty * rate
            spiral = 0 if item.get('spiralsiz') else spiral_kurus(pages, rates)
            if spiral is None:
                result['tarife_disi'] += qty
            else:
                result['spiral_kurus'] += spiral * qty
    if result['eksik_kitap'] or result['tarife_disi']:
        result.update(maliyet_kurus=None, kar_kurus=None, kar_marji=None)
    else:
        cost = result['sb_maliyet_kurus'] + result['rnk_maliyet_kurus'] + result['spiral_kurus']
        revenue = result['ciro_kurus']
        profit = revenue - cost
        result.update(maliyet_kurus=cost, kar_kurus=profit,
                      kar_marji=Decimal(profit) * 100 / Decimal(revenue) if revenue else None)
    return result


def external_pdf_code(code):
    return bool(re.fullmatch(r'EXT-[0-9a-f]{32}', str(code)))


def pdf_page_count(path):
    """Count actual PDF pages locally, without modifying or uploading the file."""
    from PySide6.QtPdf import QPdfDocument
    pdf = QPdfDocument()
    try:
        pdf.load(str(path))
        pages = pdf.pageCount()
        if pages < 1:
            raise ValueError(f'PDF okunamadı veya şifreli: {Path(path).name}')
        return pages
    finally:
        pdf.close()


def local_label(sid):
    return f'D{int(sid):03d}'


class DerlemeHavuzu:
    """Local persistent snapshots. A ZIP export never marks a job completed."""
    def __init__(self, data_dir):
        self.path = Path(data_dir) / 'owner_derleme' / 'siparisler.sqlite3'
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.external_root = self.path.parent / 'external_pdfs'
        with self._connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kod TEXT NOT NULL, ciro_kurus INTEGER NOT NULL,
                order_note TEXT NOT NULL, kitaplar TEXT NOT NULL,
                created_at TEXT NOT NULL, completed_at TEXT,
                last_zip_at TEXT, last_zip_path TEXT, deleted_at TEXT,
                yarim_baski INTEGER NOT NULL DEFAULT 0
            )""")
            db.execute('BEGIN IMMEDIATE')
            columns = {row[1] for row in db.execute('PRAGMA table_info(orders)')}
            if 'yarim_baski' not in columns:
                db.execute('ALTER TABLE orders ADD COLUMN yarim_baski INTEGER NOT NULL DEFAULT 0')
            if 'deleted_at' not in columns:
                db.execute('ALTER TABLE orders ADD COLUMN deleted_at TEXT')

            for name, definition in [('fasoncu', 'TEXT'), ('tarife', 'TEXT'), ('telafi','INTEGER NOT NULL DEFAULT 0')]:
                if name not in columns:
                    db.execute(f'ALTER TABLE orders ADD COLUMN {name} {definition}')
            db.execute('CREATE TABLE IF NOT EXISTS vendors (name TEXT PRIMARY KEY, rates TEXT NOT NULL)')

    def vendors(self):
        with self._connection() as db:
            return {row['name']:json.loads(row['rates']) for row in db.execute('SELECT * FROM vendors ORDER BY name')}

    def save_vendor(self, name, rates, *, editing=False, original_name=None):
        name = vendor_name(name)
        spiral_bands(rates)
        if any(type(v) is not int or not 0 <= v <= 99999999 for v in rates[:2]):
            raise ValueError('Tarife tutarlarını kontrol edin.')
        raw = json.dumps(list(rates))
        with self._connection() as db:
            db.execute('BEGIN IMMEDIATE')
            names = [r[0] for r in db.execute('SELECT name FROM vendors')]
            old = (original_name or name) if editing else None
            if editing and old not in names:
                raise ValueError('Fasoncu bulunamadı.')
            if any(x != old and x.casefold() == name.casefold() for x in names):
                raise ValueError('Bu fasoncu zaten kayıtlı.')
            if editing:
                db.execute('UPDATE vendors SET name=?, rates=? WHERE name=?',(name,raw,old))
                if old != name:
                    db.execute("""UPDATE orders SET fasoncu=?, last_zip_at=NULL, last_zip_path=NULL
                                  WHERE fasoncu=? AND completed_at IS NULL AND deleted_at IS NULL""",(name,old))
                db.execute('UPDATE orders SET tarife=? WHERE fasoncu=? AND completed_at IS NULL AND deleted_at IS NULL',(raw,name))
            else:
                db.execute('INSERT INTO vendors VALUES (?,?)',(name,raw))
        return name

    def delete_vendor(self, name):
        with self._connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('DELETE FROM vendors WHERE name=?',(name,)).rowcount != 1:
                raise ValueError('Fasoncu bulunamadı.')
            db.execute("""UPDATE orders SET fasoncu=NULL, tarife=NULL, last_zip_at=NULL, last_zip_path=NULL
                          WHERE fasoncu=? AND completed_at IS NULL AND deleted_at IS NULL""",(name,))

    def assign(self, ids, name):
        with self._connection() as db:
            db.execute('BEGIN IMMEDIATE')
            rates = None
            if name:
                vendor = db.execute('SELECT rates FROM vendors WHERE name=?',(name,)).fetchone()
                if not vendor:
                    raise ValueError('Fasoncu bulunamadı.')
                rates = vendor[0]
            for sid in set(ids):
                row = db.execute('SELECT fasoncu FROM orders WHERE id=? AND completed_at IS NULL AND deleted_at IS NULL',(sid,)).fetchone()
                if not row:
                    raise ValueError('Aktif sipariş bulunamadı. Listeyi yenileyin.')
                if row[0] != name:
                    db.execute('UPDATE orders SET fasoncu=?, tarife=?, last_zip_at=NULL, last_zip_path=NULL WHERE id=?',(name,rates,sid))

    @contextmanager
    def _connection(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    @staticmethod
    def _snapshot(items, catalog, previous=()):
        old = {(str(item['kod']), item['tur']): item for item in previous}
        prior = {str(item['kod']): item for item in previous}
        index = None
        external = {str(item['kod']): item for item in previous
                    if item.get('external_pdf') and external_pdf_code(item['kod'])}
        result = {}
        for item in items:
            code = str(item.get('kod', '')).strip()
            kind = str(item.get('tur', '')).upper()
            book = catalog.get(code)
            key = (code, kind)
            saved = old.get(key) or external.get(code)
            if saved is None and code in prior:
                # A new SB/RNK variant must keep the original book identity.
                if index is None:
                    index = local_book_index(catalog)
                current = catalog.get(local_book_code(prior[code], index))
                if not current or (kind == 'RNK' and not current.get('renkli_opsiyon')):
                    raise ValueError(f'#{code}: güncel kitap veya baskı seçeneği bulunamadı.')
                saved = prior[code]
            if (book is None and saved is None) or kind not in ('SB', 'RNK'):
                raise ValueError('Kitap kodu veya baskı türü geçersiz.')
            if kind == 'RNK' and saved is None and not book.get('renkli_opsiyon'):
                raise ValueError(f'#{code}: renkli baskı seçeneği yok.')
            qty = int(item.get('adet', 0))
            if not 1 <= qty <= 100000:
                raise ValueError('Adet 1–100000 aralığında olmalı.')
            if key not in result:
                if saved is not None:
                    result[key] = dict(saved, tur=kind, adet=0)
                else:
                    pages = max(0, int(book.get('sayfa') or 0))
                    result[key] = dict(kod=code, tur=kind, adet=0,
                                       isim=str(book.get('isim') or code),
                                       sayfa=pages, sayfa_birim=pages)
            _apply_options(result[key], item)
            result[key]['adet'] += qty
            if result[key]['adet'] > 100000:
                raise ValueError('Toplam kitap adedi 100000 sınırını aşıyor.')
        if not result:
            raise ValueError('En az bir kitap seçilmeli.')
        return list(result.values())

    def add(self, info, items, catalog):
        books = self._snapshot(items, catalog)
        return self._insert(info, books)

    def _insert(self, info, books):
        cents = validate_local(info)
        with self._connection() as db:
            cursor = db.execute("""INSERT INTO orders
                (kod, ciro_kurus, order_note, kitaplar, created_at, yarim_baski, telafi)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (str(info.get('kod') or '').strip()[:500], cents,
                 str(info.get('order_note') or '').strip()[:2000],
                 json.dumps(books, ensure_ascii=False), _now(), int(bool(info.get('yarim_baski', False))), int(info.get('siparis_turu')=='Telafi Sipariş')))
            return cursor.lastrowid

    def add_external(self, info, files, *, catalog=None, page_counter=pdf_page_count, cancel=None, progress=None):
        """Copy explicitly selected PDFs into the owner-only local archive.
        
        Each file is one book; count pages from the archived copy. On failure
        clean up only the files created by this attempt, never original PDFs.
        """
        if not str(info.get('kod') or '').strip():
            raise ValueError('Sipariş kodu gerekli.')
        validate_local(info)
        files = list(files)
        if not files:
            raise ValueError('En az bir kitap veya PDF seçin.')
        self.external_root.mkdir(parents=True, exist_ok=True)
        created, books = [], []
        try:
            for index, item in enumerate(files, 1):
                if cancel and cancel():
                    raise InterruptedError('PDF yükleme iptal edildi.')
                if 'kod' in item:
                    books.extend(self._snapshot([item], catalog or {}))
                    continue
                source = Path(item['path']).expanduser().resolve()
                kind, qty = str(item.get('tur', '')).upper(), int(item.get('adet', 0))
                if kind not in ('SB', 'RNK') or not 1 <= qty <= 100000:
                    raise ValueError('Baskı türü veya adet geçersiz.')
                if source.suffix.lower() != '.pdf' or not source.is_file():
                    raise ValueError('Yalnız mevcut PDF dosyaları yüklenebilir.')
                code = 'EXT-' + uuid.uuid4().hex
                dest = self.external_root / (code + '.pdf')
                if progress:
                    progress(index, len(files), source.name)
                with source.open('rb') as inp, dest.open('xb') as out:
                    created.append(dest)
                    if inp.read(5) != b'%PDF-':
                        raise ValueError(f'Geçersiz PDF: {source.name}')
                    inp.seek(0)
                    while True:
                        if cancel and cancel():
                            raise InterruptedError('PDF yükleme iptal edildi.')
                        chunk = inp.read(1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                pages = int(page_counter(dest))
                if pages <= 0 or (item.get('pages') is not None and pages != int(item['pages'])):
                    raise ValueError(f'PDF sayfa sayısı değişmiş veya okunamadı: {source.name}')
                books.append(dict(kod=code, tur=kind, adet=qty, isim=source.stem,
                                  sayfa=pages, sayfa_birim=pages, external_pdf=True))
                _apply_options(books[-1], item)
            if cancel and cancel():
                raise InterruptedError('PDF yükleme iptal edildi.')
            # Validate duplicates before committing the mixed order.
            if len({book['kod'] for book in books}) != len(books):
                raise ValueError('Aynı kitabı tekrar eklemek yerine adedi artırın.')
            return self._insert(info, books)
        except Exception:
            for dest in created:
                try:
                    dest.unlink(missing_ok=True)
                except OSError:
                    pass
            raise

    @staticmethod
    def _decode(row):
        order = dict(row)
        order["tarife"] = json.loads(order["tarife"]) if order["tarife"] else None
        order['kitaplar'] = json.loads(order['kitaplar'])
        return order

    def list(self, completed=False):
        clause = 'IS NOT NULL' if completed else 'IS NULL'
        sort = 'completed_at DESC, id DESC' if completed else 'id DESC'
        with self._connection() as db:
            return [self._decode(row) for row in db.execute(
                f'SELECT * FROM orders WHERE deleted_at IS NULL AND completed_at {clause} ORDER BY {sort}')]

    def get(self, sid):
        with self._connection() as db:
            row = db.execute('SELECT * FROM orders WHERE id=? AND deleted_at IS NULL', (sid,)).fetchone()
        if row is None:
            raise ValueError('Yerel derleme siparişi bulunamadı.')
        return self._decode(row)

    def set_completed(self, sid, completed):
        self.set_completed_many([sid], completed)

    def set_completed_many(self, ids, completed):
        ids = list(dict.fromkeys(ids))
        with self._connection() as db:
            stamp = _now() if completed else None
            for sid in ids:
                cursor = db.execute(
                    'UPDATE orders SET completed_at=? WHERE id=? AND deleted_at IS NULL AND completed_at '
                    + ('IS NULL' if completed else 'IS NOT NULL'), (stamp, sid))
                if cursor.rowcount != 1:
                    raise ValueError('Sipariş bulunamadı veya durumu zaten değişti.')
                if not completed:
                    db.execute("""UPDATE orders SET fasoncu=NULL, last_zip_at=NULL, last_zip_path=NULL
                                  WHERE id=? AND fasoncu NOT IN (SELECT name FROM vendors)""",(sid,))
                    db.execute('UPDATE orders SET tarife=(SELECT rates FROM vendors WHERE name=orders.fasoncu) WHERE id=?',(sid,))

    def update(self, sid, info, items, catalog, *, expected=None):
        cents = _amount_cents(info.get('ciro', 0))
        code = str(info.get('kod') or '').strip()[:500]
        note = str(info.get('order_note') or '').strip()[:2000]
        with self._connection() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM orders WHERE id=? AND deleted_at IS NULL', (sid,)).fetchone()
            if row is None:
                raise ValueError('Yerel derleme siparişi bulunamadı.')
            order = self._decode(row)
            if expected is not None and order != expected:
                raise ValueError('Sipariş değişmiş. Yenileyip tekrar düzenleyin.')
            validate_local({**info,'siparis_turu':'Telafi Sipariş' if order['telafi'] else ''})
            books = self._snapshot(items, catalog, order['kitaplar'])
            half = int(bool(info.get('yarim_baski', order['yarim_baski'])))
            # Do not invalidate a legacy ZIP merely by opening and saving
            # the editor, which also sends explicit values for default flags.
            for book in books:
                if book.get('yarim_baski') == bool(half):
                    book.pop('yarim_baski', None)
            previous = [dict(item) for item in order['kitaplar']]
            for book in previous:
                if book.get('yarim_baski') == bool(order['yarim_baski']):
                    book.pop('yarim_baski', None)
            changed = (code != order['kod'] or note != order['order_note'] or books != previous or half != order['yarim_baski'])
            if not changed:
                books = order['kitaplar']
            db.execute('''UPDATE orders SET kod=?, ciro_kurus=?, order_note=?, kitaplar=?,
                yarim_baski=?, last_zip_at=?, last_zip_path=? WHERE id=?''',
                (code, cents, note, json.dumps(books, ensure_ascii=False), half,
                 None if changed else order['last_zip_at'],
                 None if changed else order['last_zip_path'], sid))

    def delete_many(self, ids):
        # Soft delete: hide records from both groups, keep historical data and IDs.
        with self._connection() as db:
            stamp = _now()
            for sid in dict.fromkeys(ids):
                cursor = db.execute('UPDATE orders SET deleted_at=? WHERE id=? AND deleted_at IS NULL', (stamp, sid))
                if cursor.rowcount != 1:
                    raise ValueError('Sipariş bulunamadı veya zaten silinmiş.')

    def record_zip(self, sid, path, *, expected=None):
        with self._connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if expected is not None:
                row = db.execute('SELECT * FROM orders WHERE id=? AND deleted_at IS NULL', (sid,)).fetchone()
                if row is None or any(self._decode(row)[key] != expected[key] for key in ('kod', 'order_note', 'kitaplar', 'yarim_baski', 'fasoncu')):
                    raise ValueError('Sipariş derleme sırasında değişti; yeni ZIP gerekiyor.')
            cursor = db.execute(
                'UPDATE orders SET last_zip_at=?, last_zip_path=? WHERE id=? AND deleted_at IS NULL',
                (_now(), str(path), sid))
            if cursor.rowcount != 1:
                raise ValueError('Derleme siparişi bulunamadı.')


def compile_snapshot(order, index=None):
    """Use stored book titles/pages, not subsequently changed catalog entries."""
    label = local_label(order['id'])
    reference = order.get('kod', '').strip()
    snapshot = dict(id=order['id'], kod=label + (' / ' + reference if reference else ''),
                    order_note=order.get('order_note', ''),
                    kitaplar=[dict(item) for item in order['kitaplar']],
                    local_derleme=True, yarim_baski=bool(order.get('yarim_baski', False)))
    catalog = {}
    for item in snapshot['kitaplar']:
        code = local_book_code(item, index)
        if not code:
            raise ValueError(f"#{item['kod']} · {item['isim']} için tek bir arşiv eşleşmesi yok.")
        if code in catalog and catalog[code]['original'] != item['kod']:
            raise ValueError('İki eski kayıt aynı kitaba eşleşiyor. Siparişi kontrol edin.')
        catalog[code] = dict(isim=item['isim'], sayfa=item['sayfa_birim'], original=item['kod'])
        item['kod'] = code
    return snapshot, catalog
