"""Yöneticiye özel, çevrimdışı fason sipariş takibi."""
from pathlib import Path
import uuid
from PySide6.QtCore import QObject, QRunnable, QThreadPool, QPoint
from PySide6.QtGui import QPainter, QPen, QColor, QPixmap, QPolygon
from PySide6.QtWidgets import QWidgetAction
from shiboken6 import isValid
from siparis_derleme_havuzu import print_options, local_book_code, local_book_index, external_pdf_code

from PySide6.QtCore import QSignalBlocker, QTimer, Qt, QThread, Signal, QStandardPaths
from PySide6.QtWidgets import (QApplication, QDialog, QFileDialog, QFrame, QGridLayout,
    QHeaderView, QHBoxLayout, QLabel, QMessageBox, QProgressDialog, QTableWidget,
    QTableWidgetItem, QAbstractItemView, QVBoxLayout, QWidget, QPlainTextEdit,
    QButtonGroup, QComboBox, QDoubleSpinBox, QLineEdit, QSpinBox,
    QFormLayout, QCheckBox, QMenu, QTabBar, QSizePolicy)

from temali_combo import AlfaTemaliCombo
from pdf_kitap import PdfKutuphane
from kart_siparis import OrderMiniCover
from siparis_derleme_havuzu import (compile_snapshot, local_label, fason_totals,
    DEFAULT_RATES, spiral_bands, billed_pages, export_folder, pdf_page_count)
from widgets import button, confirm, error, text, cover_label, scrollable, order_edit_card, OrderCardGrid, configure_popup_window
from utils import metin_eslesiyor_mu


def _money(cents):
    if cents is None:
        return '—'
    return f'{cents / 100:,.2f}'.translate(str.maketrans(',.', '.,')) + ' TL'


def _number(value):
    return f'{value:,}'.replace(',', '.')


def _margin(value):
    return '—' if value is None else '%' + f'{value:.2f}'.replace('.', ',')


def _half_label(total):
    if not total['yarim_kitap']:
        return ''
    if total['yarim_kitap'] == total['kitap']:
        return ' · ½ baskı'
    return f" · {total['yarim_kitap']} kitap ½ baskı"


def _cost_breakdown(total):
    if total.get('tarife_disi'):
        return f"{total['tarife_disi']} kitap spiral aralıklarının dışında. Maliyet ve kâr hesaplanamadı."
    if total['eksik_kitap']:
        return (f"{_number(total['eksik_kitap'])} kitapta sayfa sayısı eksik; "
                "kesin maliyet ve kâr hesaplanamıyor.")
    mode = (f" · {total['yarim_kitap']} kitap yarım baskı · {_number(total['baski_sayfa'])} baskı yüzü / {_number(total['sayfa'])} orijinal sayfa" if total['yarim_siparis'] else '')
    return (f"SB baskı: {_money(total['sb_maliyet_kurus'])} · "
            f"RNK baskı: {_money(total['rnk_maliyet_kurus'])} · "
            f"Spiral: {_money(total['spiral_kurus'])}" + mode)


def _tariff_text(rates=None):
    rates = rates or DEFAULT_RATES
    sb, color = map(_money, rates[:2])
    bands = ' / '.join((f'{lo}–{hi}' if hi else f'{lo}+') + f' s. {_money(cost)}'
                       for lo,hi,cost in spiral_bands(rates))
    return f'SB {sb}/sayfa · RNK {color}/sayfa · Spiral/kitap: {bands}'


def _date(value):
    return value[:16].replace('T', ' ') if value else '—'


def _item(value):
    item = QTableWidgetItem(str(value))
    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return item


class _BatchDerleme(QThread):
    progress = Signal(str)
    result = Signal(object)

    def __init__(self, store, orders, folder, desktop, parent=None):
        super().__init__(parent)
        self.store, self.orders = store, orders
        self.folder, self.desktop = folder, desktop
        self.book_index = None

    def run(self):
        succeeded, failed = [], []
        try:
            from siparis_derle import derle_siparis
        except ImportError:
            self.result.emit(([], ['Derleme modülü kullanılamıyor.'], False))
            return
        for index, order in enumerate(self.orders, 1):
            if self.isInterruptionRequested():
                break
            sid = order['id']
            label = local_label(sid)
            try:
                snapshot, catalog = compile_snapshot(order, self.book_index)
                path = derle_siparis(
                    snapshot, catalog, self.folder, export_folder(self.desktop, order, len(self.orders) > 1),
                    external_root=self.store.external_root,
                    cancel=self.isInterruptionRequested,
                    progress=lambda n, total, _p, _pages:
                        self.progress.emit(f'{index}/{len(self.orders)} · {label} · Kitap {n}/{total}'))
            except InterruptedError:
                break
            except Exception as exc:
                failed.append(f'{label}: {exc}')
                continue
            succeeded.append(str(path))
            try:
                self.store.record_zip(sid, path, expected=order)
            except Exception:
                failed.append(f'{label}: ZIP kaydedildi fakat yerel derleme tarihi kaydedilemedi.')
        self.result.emit((succeeded, failed, self.isInterruptionRequested()))


def _plain(value, role='Muted', wrap=False):
    label = text(value, role, wrap)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


def _zip_badge(order, *, detailed=False):
    # This describes the recorded export, not whether a file is still on disk.
    stamp = order.get('last_zip_at')
    caption = '✓ ZIP oluşturuldu' if stamp else '! ZIP bekliyor'
    if detailed and stamp:
        caption += ' · ' + _date(stamp)
    badge = _plain(caption, 'VendorZipStatus')
    badge.setAccessibleName(local_label(order['id']) + ' · ' + caption)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setToolTip(('Son ZIP: ' + _date(stamp) + '\n' + (order.get('last_zip_path') or ''))
                     if stamp else 'Güncel sipariş için kayıtlı ZIP yok.')
    bg, fg, edge = (('#123d60','#f1faff','#8edaff') if stamp else
                    ('#493307','#fff3cf','#ffcf61'))
    style = 'solid' if stamp else 'dashed'
    badge.setStyleSheet(f'QLabel#VendorZipStatus {{background:{bg};color:{fg};'
                        f'border:2px {style} {edge};border-radius:14px;'
                        'font-size:12px;font-weight:800;padding:4px 7px;min-height:18px;}')
    return badge


class VendorTabs(QTabBar):
    """Paint fully inset pills without the platform tab overlap or pane baseline."""
    hovered = -1

    def mouseMoveEvent(self, event):
        self.hovered = self.tabAt(event.position().toPoint())
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self.hovered = -1
        self.update()
        super().leaveEvent(event)

    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        size.setHeight(max(36, self.fontMetrics().height()+16))
        size.setWidth(max(76, self.fontMetrics().horizontalAdvance(self.tabText(index))+36))
        return size

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink, base, hover, selected, active, edge, accent = self.colors
        for i in range(self.count()):
            rect = self.tabRect(i).adjusted(3, 3, -4, -3)
            if not rect.intersects(event.rect()):
                continue
            current = i == self.currentIndex()
            over = self.isEnabled() and self.hovered == i
            fill = (active if over else selected) if current else (hover if over else base)
            painter.setBrush(QColor(fill))
            painter.setPen(QPen(QColor(accent if current or over else edge), 2 if current else 1))
            painter.drawRoundedRect(rect, 13, 13)
            font = self.font()
            font.setBold(current)
            font.setUnderline(current and self.hasFocus())
            painter.setFont(font)
            painter.setPen(QColor(ink))
            title = painter.fontMetrics().elidedText(self.tabText(i).replace('&&','&'),
                                                     Qt.TextElideMode.ElideRight, rect.width()-12)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, title)
        painter.end()


class _RenderCover(QRunnable):
    def __init__(self, provider, key, source, target):
        super().__init__()
        self.provider, self.key = provider, key
        self.source, self.target = source, target

    def run(self):
        try:
            from pdf_kapak import render_first_page
            render_first_page(self.source, self.target)
            result = self.target
        except Exception:
            result = None
        self.provider.finished.emit(self.key, result)


class LocalCovers(QObject):
    """Keep local thumbnails separate from the catalog and manual covers."""
    finished = Signal(object, object)

    def __init__(self, store, covers, data_dir):
        super().__init__()
        self.store, self.covers = store, covers
        self.data_dir = data_dir
        self.pending = {}
        self.library = None
        self.finished.connect(self._loaded, Qt.ConnectionType.QueuedConnection)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.stopping = False
        QApplication.instance().aboutToQuit.connect(self.stop)

    def stop(self):
        self.stopping = True
        self.pending.clear()
        self.pool.clear()
        self.pool.waitForDone()

    def _loaded(self, key, result):
        for label in self.pending.pop(key, []):
            if result and isValid(label):
                label.reload_cover_from_disk()

    def path(self, book):
        if book.get('eslesme_bekliyor'):
            return None
        if book.get('_local_thumb') and book['_local_thumb'].is_file():
            return book['_local_thumb']
        if not book.get('external_pdf') and self.covers:
            existing = self.covers.path(book)
            if existing and Path(existing).is_file():
                return existing
        return None

    def watch(self, label):
        if self.stopping or label is None or not isValid(label):
            return
        book = label.book
        if book.get('eslesme_bekliyor'):
            return
        if self.path(book) and not (getattr(label,'_is_placeholder',False) or
                                   getattr(label,'_showing_placeholder',False)):
            return
        code = str(book['kod'])
        if book.get('external_pdf'):
            if not external_pdf_code(code):
                return
            source = self.store.external_root / (code+'.pdf')
        else:
            if not self.data_dir:
                return
            if self.library is None:
                self.library = PdfKutuphane(Path(self.data_dir))
            source = self.library.find(code, title=book.get('isim'))
        if not source:
            return
        try:
            stamp = source.stat()
        except OSError:
            return
        key = uuid.uuid5(uuid.NAMESPACE_URL, f'{source}:{stamp.st_mtime_ns}:{stamp.st_size}').hex
        target = self.store.path.parent / 'onizleme' / (key + '.jpg')
        book['_local_thumb'] = target
        if target.is_file():
            label.reload_cover_from_disk()
        elif key in self.pending:
            self.pending[key].append(label)
        else:
            self.pending[key] = [label]
            self.pool.start(_RenderCover(self, key, source, target))


_OPTIONS = (('yarim_baski','Yarım hesapla · 2 sayfa / yüz'),
            ('tek_yon','Tek yönlü baskı'), ('spiralsiz','Spiralleme yok'))


def _option_summary(options):
    labels = ('½ baskı', 'Tek yön', 'Spiralsiz', 'Not')
    return ' · '.join(label for label, key in zip(labels, ('yarim_baski','tek_yon','spiralsiz','kitap_notu'))
                      if options.get(key))


def _features_button():
    btn = button('Özellikler  ▾', 'LocalOptions')
    btn.setAutoDefault(False)
    btn.setStyleSheet("""
        QPushButton#LocalOptions {min-height:24px; padding:2px 8px; border-radius:12px;}
        QPushButton#LocalOptions[marked="true"] {background:#21476c;color:white;border:1px solid #91cfff;}
        QPushButton#LocalOptions:enabled:hover, QPushButton#LocalOptions[marked="true"]:hover {
            background:#285a86; border-color:#bde6ff; color:white;}
    """)
    return btn


def _refresh_button(btn, options):
    summary = _option_summary(options)
    btn.setText(('Özellikler · ' + str(sum(bool(v) for v in options.values())) if summary else 'Özellikler')+'  ▾')
    btn.setToolTip((summary or 'Baskı seçenekleri') + ('\n' + options['kitap_notu'] if options['kitap_notu'] else ''))
    if btn.property('marked') != bool(summary):
        btn.setProperty('marked', bool(summary))
        btn.style().unpolish(btn)
        btn.style().polish(btn)


def _features(anchor, rows, refresh, *, readonly=False, bulk=False):
    if not rows:
        return
    menu = QMenu(anchor)
    menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    action = QWidgetAction(menu)
    panel = QFrame()
    panel.setObjectName('LocalPrintPanel')
    light = QApplication.instance().property('alfa_theme') == 'acik'
    bg, line = ('#fffaf2','#6284a1') if light else ('#142638','#6e9aba')
    panel.setStyleSheet(f'QFrame#LocalPrintPanel {{background:{bg};border:1px solid {line};border-radius:10px;}}')
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14,12,14,12)
    layout.setSpacing(10)
    layout.addWidget(_plain(f'{len(rows)} kitap · Toplu özellikler' if bulk else 'Kitap özellikleri','Title'))
    checks = {}
    for key, caption in _OPTIONS:
        box = QCheckBox(caption)
        values = {row['options'][key] for row in rows}
        if len(values) > 1:
            box.setCheckState(Qt.CheckState.PartiallyChecked)
            box.setToolTip('Karışık seçim korunur. Değiştirmek için tıklayın.')
        else:
            box.setChecked(values.pop())
        if readonly:
            box.setText(('✓ ' if box.isChecked() else '— ') + caption)
        box.setEnabled(not readonly)
        checks[key] = box
        layout.addWidget(box)
    note = QPlainTextEdit()
    note.setObjectName('OrderNoteInput')
    note.setFixedHeight(78)
    surface, ink = ('#fffaf3','#142c42') if light else ('#0e1b2a','#f5faff')
    note.setStyleSheet(f'QPlainTextEdit#OrderNoteInput {{background:{surface};color:{ink};'
                       f'border:1px solid {line};padding:6px;border-radius:7px;}}'
                       'QPlainTextEdit#OrderNoteInput:focus {border:2px solid #488ac2;}')
    note.setPlaceholderText('Kitaba özel baskı notu')
    note.setReadOnly(readonly)
    if bulk:
        replace = QCheckBox('Seçilenlerin notunu değiştir')
        layout.addWidget(replace)
        note.setEnabled(False)
        replace.toggled.connect(note.setEnabled)
    else:
        note.setPlainText(rows[0]['options']['kitap_notu'])
    layout.addWidget(note)
    apply = button('Kapat' if readonly else 'Uygula', 'Accent')
    def save():
        if not readonly:
            if note.isEnabled() and len(note.toPlainText()) > 1000:
                return error(panel, 'Kitap notu en fazla 1000 karakter olabilir.')
            for row in rows:
                for key, box in checks.items():
                    if box.checkState() != Qt.CheckState.PartiallyChecked:
                        row['options'][key] = box.isChecked()
                if note.isEnabled():
                    row['options']['kitap_notu'] = note.toPlainText().strip()
            refresh()
        menu.close()
    apply.clicked.connect(save)
    layout.addWidget(apply)
    action.setDefaultWidget(panel)
    menu.addAction(action)
    menu.popup(anchor.mapToGlobal(anchor.rect().bottomLeft()))


_PRICE_STYLE = '''
QDoubleSpinBox {padding:4px 9px; min-height:23px;}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {width:0px; height:0px; border:0;}
'''


class _LocalOptions:
    def filter_books(self, query):
        query = query.strip()
        self.matches.clear()
        exact = query.lstrip('#').strip()
        if exact in self.catalog and int(self.catalog[exact].get('sayfa') or 0)>0:
            book = self.catalog[exact]
            self.matches.addItem(f"#{exact} · {book.get('isim', exact)}", exact)
        elif len(query) >= 2:
            for code, book in self.catalog.items():
                if int(book.get('sayfa') or 0)<=0:
                    continue
                if metin_eslesiyor_mu(query, dict(book, kod=str(code))):
                    self.matches.addItem(f"#{code} · {book.get('isim', code)}", str(code))
                    if self.matches.count() >= 60:
                        break
        self.matches.setPlaceholderText('Eşleşme yok' if query else 'Kitap seçin')
        if self.matches.count():
            self.matches.setCurrentIndex(0)
        self.add_btn.setEnabled(self.matches.count() > 0)

    def apply_all(self, key, state):
        if key == 'spiralsiz':
            self.default_no_spiral = state == Qt.CheckState.Checked
        for row in self.option_rows():
            row['options'][key] = state == Qt.CheckState.Checked
        self.update_summary()

    def refresh_options(self):
        rows = self.option_rows()
        self.bulk.setEnabled(bool(rows) and not getattr(self, 'worker', None))
        for row in rows:
            _refresh_button(row['features'], row['options'])
        for box, key in ((self.half, 'yarim_baski'), (self.no_spiral, 'spiralsiz')):
            if rows:
                values = {row['options'][key] for row in rows}
                with QSignalBlocker(box):
                    box.setTristate(len(values) > 1)
                    if len(values) > 1:
                        box.setCheckState(Qt.CheckState.PartiallyChecked)
                    else:
                        box.setChecked(values.pop())

    def open_bulk(self):
        rows = self.bulk_rows()
        def refresh():
            if len(rows) == len(self.option_rows()):
                self.default_no_spiral = all(row['options']['spiralsiz'] for row in rows)
            self.update_summary()
        _features(self.bulk, rows, refresh, bulk=True)

    def half_default(self):
        return self.half.checkState() == Qt.CheckState.Checked

    def options_bar(self):
        bar = QHBoxLayout()
        self.half = QCheckBox('Tümünü yarım hesapla · 2 sayfa / yüz')
        self.half.setChecked(bool(getattr(self, 'order', {}).get('yarim_baski')))
        saved_books = getattr(self, 'order', {}).get('kitaplar', [])
        self.default_no_spiral = bool(saved_books) and all(x.get('spiralsiz') for x in saved_books)
        self.no_spiral = QCheckBox('Tümü spiralsiz')
        self.no_spiral.setToolTip('Tüm kitapların spiral ücreti kaldırılır. Baskı ücreti korunur.')
        self.half.checkStateChanged.connect(lambda state: self.apply_all('yarim_baski', state))
        self.no_spiral.checkStateChanged.connect(lambda state: self.apply_all('spiralsiz', state))
        self.bulk = _features_button()
        self.bulk.setText('Tüm kitapların özellikleri  ▾')
        self.bulk.clicked.connect(self.open_bulk)
        bar.addWidget(self.half)
        bar.addSpacing(12)
        bar.addWidget(self.no_spiral)
        bar.addStretch()
        bar.addWidget(self.bulk)
        return bar


class _ExternalImport(QThread):
    progress = Signal(str)
    result = Signal(object)

    def __init__(self, store, info, files, parent):
        super().__init__(parent)
        self.store, self.info, self.files = store, info, files
        self.catalog = {f['kod']:dict(parent.catalog[f['kod']]) for f in files if 'kod' in f}

    def run(self):
        try:
            sid = self.store.add_external(self.info, self.files, catalog=self.catalog,
                cancel=self.isInterruptionRequested,
                progress=lambda n, total, name: self.progress.emit(f'{n}/{total} · {name}'))
            self.result.emit((sid, ''))
        except Exception as exc:
            self.result.emit((None, str(exc)))


class ExternalOrderDialog(_LocalOptions, QDialog):
    """Combine local catalog records and private PDF imports."""
    def __init__(self, store, parent=None, *, catalog=None, covers=None):
        super().__init__(parent)
        self.store = store
        self.catalog = catalog or {}
        self.covers = covers
        self.worker = None
        self.files = []
        self.result_data = None
        configure_popup_window(self)
        self.setWindowTitle('Yeni yerel sipariş')
        self.resize(1060, 680)
        root = QVBoxLayout(self)
        root.setContentsMargins(18,14,18,14)
        root.setSpacing(10)
        root.addWidget(_plain('Yeni yerel sipariş', 'PageTitle'))
        root.addWidget(_plain('Arşiv kitaplarını ve dış PDF’leri aynı siparişe ekleyebilirsiniz.', wrap=True))
        self.reference = QLineEdit()
        self.reference.setMaxLength(500)
        self.reference.setPlaceholderText('Sipariş kodu / kargo referansı')
        self.price = QDoubleSpinBox()
        self.price.setStyleSheet(_PRICE_STYLE)
        self.price.setDecimals(2)
        self.price.setRange(0, 999999999.99)
        self.price.setSuffix(' TL')
        self.price.valueChanged.connect(self.update_summary)
        self.note = QPlainTextEdit()
        self.note.setObjectName('OrderNoteInput')
        self.note.setFixedHeight(52)
        self.note.setPlaceholderText('İsteğe bağlı sipariş notu')
        fields = QHBoxLayout()
        fields.addWidget(_plain('Sipariş kodu','Title'))
        fields.addWidget(self.reference, 3)
        fields.addWidget(_plain('Ciro','Title'))
        fields.addWidget(self.price, 1)
        root.addLayout(fields)
        root.addWidget(self.note)
        controls = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Arşivde kitap adı veya kod ara')
        self.matches = VendorChoice()
        self.matches.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.add_btn = button('+ Arşivden ekle', 'Accent')
        self.add_btn.clicked.connect(self.add_book)
        self.search.textChanged.connect(self.filter_books)
        self.search.returnPressed.connect(self.add_book)
        self.pdf_btn = button('+ PDF seç')
        self.pdf_btn.clicked.connect(self.pick_files)
        self.remove_btn = button('Seçileni kaldır')
        self.remove_btn.clicked.connect(self.remove_files)
        for widget in (self.add_btn, self.pdf_btn, self.remove_btn):
            widget.setAutoDefault(False)
        controls.addWidget(self.search, 2)
        controls.addWidget(self.matches, 3)
        controls.addWidget(self.add_btn)
        controls.addWidget(self.pdf_btn)
        controls.addWidget(self.remove_btn)
        root.addLayout(controls)
        self.filter_books('')
        root.addLayout(self.options_bar())
        self.table = QTableWidget(0, 6)
        self.table.setObjectName('LocalDerlemeTable')
        self.table.setHorizontalHeaderLabels(['Kapak','Kitap / PDF', 'Sayfa', 'Baskı', 'Adet', 'Özellikler'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setMinimumSectionSize(60)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(5, 164)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(4, 172)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(3, 118)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        root.addWidget(self.table, 1)
        self.summary = _plain('', 'Title', True)
        root.addWidget(self.summary)
        self.status = _plain('', 'Muted', True)
        root.addWidget(self.status)
        actions = QHBoxLayout()
        actions.addStretch()
        self.cancel_btn = button('İptal')
        self.cancel_btn.clicked.connect(self.reject)
        self.save_btn = button('Yerel siparişi kaydet', 'Success')
        self.save_btn.setAutoDefault(False)
        self.cancel_btn.setAutoDefault(False)
        self.save_btn.clicked.connect(self.save)
        actions.addWidget(self.cancel_btn)
        actions.addWidget(self.save_btn)
        root.addLayout(actions)
        self.update_summary()

    def pick_files(self):
        # Avoid Windows shell/COM file dialog failures (0x80040155).
        paths, _ = QFileDialog.getOpenFileNames(
            self, 'PDF dosyaları seç', str(Path.home()), 'PDF (*.pdf)',
            options=QFileDialog.Option.DontUseNativeDialog | QFileDialog.Option.DontUseCustomDirectoryIcons)
        self.add_paths(paths)

    def add_paths(self, paths):
        known = {entry['path'] for entry in self.files}
        errors = []
        for raw in paths:
            path = str(Path(raw).resolve())
            if path in known:
                continue
            try:
                pages = pdf_page_count(path)
            except Exception as exc:
                errors.append(str(exc))
                continue
            known.add(path)
            self.add_entry(Path(path).name, pages, path=path)
        if errors:
            error(self, '\n'.join(errors[:10]))

    def option_rows(self):
        return self.files

    def add_book(self):
        code = self.matches.currentData()
        if not code or self.worker:
            return
        for row in self.files:
            if row.get('kod') == code:
                row['qty'].stepUp()
                return
        book = self.catalog[code]
        pages = int(book.get('sayfa') or 0)
        if pages < 1:
            return error(self, 'Arşivde bu kitabın sayfa sayısı eksik.')
        self.add_entry(book['isim'], pages, code=code)
        self.search.clear()

    def add_entry(self, title, pages, *, path=None, code=None):
        row = self.table.rowCount()
        self.table.insertRow(row)
        if code:
            book = dict(self.catalog[code], kod=code)
            cover = cover_label(book, self.covers, 40, 54)
            if isinstance(self.covers, LocalCovers):
                self.covers.watch(cover)
            caption = f'#{code} · {title}'
        else:
            cover = _plain('PDF', 'TrackBookInfo')
            cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cover.setFixedSize(40,54)
            from PySide6.QtPdf import QPdfDocument
            pdf = QPdfDocument()
            try:
                pdf.load(path)
                if pdf.pageCount():
                    size = pdf.pagePointSize(0).toSize()
                    size.scale(96,132,Qt.AspectRatioMode.KeepAspectRatio)
                    image = pdf.render(0, size)
                    if not image.isNull():
                        cover.setPixmap(QPixmap.fromImage(image).scaled(40,54,
                            Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            finally:
                pdf.close()
            caption = f'PDF · {title}'
        self.table.setCellWidget(row, 0, cover)
        name = _item(caption)
        name.setToolTip(path or caption)
        self.table.setItem(row, 1, name)
        page_count = _item(_number(pages))
        page_count.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.setItem(row, 2, page_count)
        kind = VendorChoice()
        kind.addItem('SB')
        if not code or self.catalog[code].get('renkli_opsiyon'):
            kind.addItem('RNK')
        kind.setAccessibleName(caption + ' baskı türü')
        kind.ensurePolished()
        kind.setFixedSize(max(94, kind.sizeHint().width()), max(34, kind.sizeHint().height()))
        qty = QSpinBox()
        qty.setRange(1,100000)
        qty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qty.setAccessibleName(caption + ' adet')
        qty.setStyleSheet("""
            QSpinBox {padding:1px 3px; border-radius:9px;}
            QSpinBox::up-button,QSpinBox::down-button {width:0px;height:0px;border:0;}
        """)
        # Offscreen Windows and desktop fonts can differ even at the same DPI.
        qty.ensurePolished()
        metrics = qty.lineEdit().fontMetrics()
        digits = len(str(qty.maximum()))
        widest = max(metrics.horizontalAdvance(str(n)*digits) for n in range(10))
        qty.setFixedSize(max(74, widest+18), max(34, metrics.height()+14))
        controls = QWidget()
        line = QHBoxLayout(controls)
        line.setContentsMargins(0,0,0,0)
        line.setSpacing(4)
        for symbol, method in [('−',qty.stepDown),('+',qty.stepUp)]:
            step = button(symbol)
            step.setAccessibleName(caption + (' adet azalt' if symbol == '−' else ' adet artır'))
            step.setFixedSize(32,qty.height())
            step.setAutoDefault(False)
            step.setStyleSheet('QPushButton {padding:0;font-size:16px;border-radius:10px;}')
            step.clicked.connect(method)
            line.addWidget(step)
        line.insertWidget(1,qty)
        controls.setMinimumWidth(line.sizeHint().width())
        features = _features_button()
        entry = dict(path=path, pages=pages, kind=kind, qty=qty, features=features,
                     options=print_options({}, self.half_default()))
        entry['options']['spiralsiz'] = self.default_no_spiral
        if code:
            entry['kod'] = code
        self.files.append(entry)
        features.clicked.connect(lambda: _features(features, [entry], self.update_summary))
        kind.currentTextChanged.connect(self.update_summary)
        qty.valueChanged.connect(self.update_summary)
        for col, widget in ((3,kind),(4,controls),(5,features)):
            cell = QWidget()
            holder = QHBoxLayout(cell)
            holder.setContentsMargins(3,0,3,0)
            holder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            holder.addWidget(widget)
            self.table.setCellWidget(row,col,cell)
        for col in (3,4,5):
            cell = self.table.cellWidget(row,col)
            self.table.setColumnWidth(col, max(self.table.columnWidth(col), cell.sizeHint().width()+16))
        self.table.setRowHeight(row,max(68,kind.height()+16,qty.height()+16))
        self.update_summary()

    def _selection_changed(self):
        count = len(self.table.selectionModel().selectedRows())
        self.remove_btn.setEnabled(bool(count))
        self.bulk.setText(f'Seçilenlerin özellikleri ({count})  ▾' if count else 'Tüm kitapların özellikleri  ▾')

    def bulk_rows(self):
        selected = self.table.selectionModel().selectedRows()
        return [self.files[i.row()] for i in selected] if selected else self.files

    def remove_files(self):
        for row in sorted({i.row() for i in self.table.selectionModel().selectedRows()}, reverse=True):
            self.files.pop(row)
            self.table.removeRow(row)
        self.update_summary()

    def values(self):
        return [dict({'kod':x['kod']} if 'kod' in x else {'path':x['path']},
                     pages=x['pages'], tur=x['kind'].currentText(), adet=x['qty'].value(),
                     **x['options']) for x in self.files]

    def update_summary(self, *_):
        self.refresh_options()
        self._selection_changed()
        items = [dict(x, sayfa_birim=x['pages']) for x in self.values()]
        total = fason_totals([dict(ciro_kurus=round(self.price.value()*100), kitaplar=items, yarim_baski=self.half_default())])
        self.summary.setText(f"{_number(total['kitap'])} kitap · SB {_number(total['sb_sayfa'])} / "
            f"RNK {_number(total['rnk_sayfa'])} baskı yüzü · Spiral {_money(total['spiral_kurus'])} · Maliyet {_money(total['maliyet_kurus'])} · "
            f"Brüt kâr {_money(total['kar_kurus'])} ({_margin(total['kar_marji'])})")
        self.save_btn.setEnabled(bool(items) and self.worker is None)

    def save(self):
        if self.worker is not None:
            return
        if self.price.value() <= 0:
            return error(self, 'Sıfırdan büyük bir ciro girin.')
        if not self.reference.text().strip():
            return error(self, 'Sipariş kodunu girin.')
        if not self.files:
            return error(self, 'En az bir kitap veya PDF seçin.')
        info = dict(kod=self.reference.text(), ciro=self.price.value(), order_note=self.note.toPlainText(), yarim_baski=self.half_default())
        worker = _ExternalImport(self.store, info, self.values(), self)
        self.worker = worker
        self.result_data = None
        for w in (self.reference, self.price, self.note, self.half, self.no_spiral, self.table, self.add_btn, self.search, self.matches, self.pdf_btn, self.bulk, self.remove_btn, self.save_btn):
            w.setEnabled(False)
        self.cancel_btn.setText('Yüklemeyi iptal et')
        self.status.setText('Yerel sipariş kaydediliyor…')
        worker.progress.connect(self.status.setText)
        worker.result.connect(self._store_result)
        worker.finished.connect(self._finished)
        QApplication.instance().aboutToQuit.connect(self.stop_worker)
        worker.start()

    def stop_worker(self):
        if self.worker is not None:
            self.worker.requestInterruption()
            self.worker.wait()

    def _store_result(self, result):
        self.result_data = result

    def _finished(self):
        worker, self.worker = self.worker, None
        QApplication.instance().aboutToQuit.disconnect(self.stop_worker)
        worker.deleteLater()
        sid, message = self.result_data or (None, 'PDF yükleme tamamlanamadı.')
        if sid is not None:
            self.accept()
            return
        for w in (self.reference, self.price, self.note, self.half, self.no_spiral, self.table, self.add_btn, self.search, self.matches, self.pdf_btn, self.bulk, self.remove_btn):
            w.setEnabled(True)
        self.add_btn.setEnabled(bool(self.matches.count()))
        self.cancel_btn.setText('İptal')
        self.status.setText(message)
        self.update_summary()

    def reject(self):
        if self.worker is not None:
            self.worker.requestInterruption()
            self.status.setText('Yükleme iptal ediliyor...')
            return
        super().reject()

    def closeEvent(self, event):
        if self.worker is not None:
            self.reject()
            event.ignore()
            return
        super().closeEvent(event)


class LocalDerlemeDialog(_LocalOptions, QDialog):
    """Cover strips and quantities, without shared ERP production controls."""
    def __init__(self, order, catalog, covers, parent=None, *, editing=False):
        super().__init__(parent)
        self.order, self.catalog, self.covers = order, catalog, covers
        self.book_index = local_book_index(catalog)
        self.editing = editing
        self.rows = {}
        configure_popup_window(self)
        self.setWindowTitle(local_label(order['id']) + (' · Düzenle' if editing else ' · Sipariş ayrıntısı'))
        self.resize(1000, 740)
        layout = QVBoxLayout(self)
        layout.setSpacing(9)
        self.summary = _plain('', 'PageTitle')
        layout.addWidget(self.summary)
        self.cost_summary = _plain('', 'Title', True)
        self.cost_summary.setToolTip(_tariff_text(order.get('tarife')))
        layout.addWidget(self.cost_summary)
        self.cost_detail = _plain('', 'Muted', True)
        layout.addWidget(self.cost_detail)
        history = QHBoxLayout()
        history.addWidget(_zip_badge(order, detailed=True))
        history.addWidget(_plain(f"Oluşturuldu: {_date(order['created_at'])} · Bitiş: {_date(order['completed_at'])}", wrap=True), 1)
        layout.addLayout(history)
        if editing:
            form = QFormLayout()
            self.reference = QLineEdit(order['kod'])
            self.reference.setMaxLength(500)
            self.price = QDoubleSpinBox()
            self.price.setStyleSheet(_PRICE_STYLE)
            self.price.setDecimals(2)
            self.price.setRange(0, 999999999.99)
            self.price.setValue(order['ciro_kurus'] / 100)
            self.price.valueChanged.connect(self.update_summary)
            self.price.setSuffix(' TL')
            self.note = QPlainTextEdit(order['order_note'])
            self.note.setObjectName('OrderNoteInput')
            self.note.setFixedHeight(48)
            form.addRow('Referans', self.reference)
            form.addRow('Ciro', self.price)
            form.addRow('Sipariş notu', self.note)
            layout.addLayout(form)
            layout.addLayout(self.options_bar())
            if order['completed_at']:
                layout.addWidget(_plain('Bitmiş sipariş düzenleniyor. Durumu değişmez; kitap veya not değişirse yeni ZIP derleyin.', wrap=True))
            search_row = QHBoxLayout()
            self.search = QLineEdit()
            self.search.setObjectName('OrderBookSearch')
            self.search.setPlaceholderText('Kitap adı veya tam kod ile ara')
            self.matches = VendorChoice()
            self.matches.setMinimumWidth(240)
            self.matches.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            self.add_btn = button('Kitap ekle', 'Accent')
            self.add_btn.setAutoDefault(False)
            self.add_btn.clicked.connect(self.add_book)
            self.search.textChanged.connect(self.filter_books)
            self.search.returnPressed.connect(self.add_book)
            search_row.addWidget(self.search, 1)
            search_row.addWidget(self.matches, 1)
            search_row.addWidget(self.add_btn)
            layout.addLayout(search_row)
            self.filter_books('')
        else:
            layout.addWidget(_plain('Referans: ' + (order['kod'] or '—'), 'Title', True))
            if order['order_note']:
                note = QPlainTextEdit(order['order_note'])
                note.setObjectName('OrderNoteInput')
                note.setReadOnly(True)
                note.setFixedHeight(76)
                layout.addWidget(note)
        self.card_grid = OrderCardGrid(card_height=392) if editing else OrderCardGrid(card_width=172, card_height=288)
        area = scrollable(self.card_grid)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(area, 1)
        grouped = {}
        for item in order['kitaplar']:
            grouped.setdefault(str(item['kod']), {})[item['tur']] = item
        for code, variants in grouped.items():
            self.add_row(code, variants)
        actions = QHBoxLayout()
        actions.addStretch()
        close = button('İptal' if editing else 'Kapat')
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        if editing:
            self.save_btn = button('Değişiklikleri kaydet', 'Success')
            actions.addWidget(self.save_btn)
        layout.addLayout(actions)
        self.update_summary()

    def option_rows(self):
        return list(self.rows.values())

    bulk_rows = option_rows

    def add_book(self):
        code = self.matches.currentData()
        if code is None:
            return
        existing = next((r for r in self.rows.values() if r['current'] == code), None)
        if existing:
            row = existing
            spin = row['spins'].get('SB')
            if spin is not None and spin.isEnabled():
                spin.setValue(max(1, spin.value()))
                spin.setFocus()
        elif code in self.rows:
            return error(self, 'Bu numara eski bir kitaba ait. Önce eski kaydı kontrol edin.')
        else:
            self.add_row(code, {})
        self.search.clear()
        self.update_summary()

    def add_row(self, code, variants):
        saved = next(iter(variants.values()), {})
        current = local_book_code(saved, self.book_index) if saved else code
        book = dict(self.catalog.get(current, {}))
        external = bool(saved.get('external_pdf'))
        book.update(kod=current or code, isim=book.get('isim') or saved.get('isim') or code,
                    external_pdf=external, eslesme_bekliyor=current is None)
        if saved:
            book['sayfa'] = saved['sayfa_birim']
        options = print_options(saved, self.half_default() if self.editing and not saved
                                else self.order.get('yarim_baski', False))
        if not saved and self.editing:
            options['spiralsiz'] = self.default_no_spiral
        features = _features_button()
        features.setAccessibleName(book['isim'] + ' · Özellikler')
        def attach(card, fields):
            row = dict(card=card, variants=variants, page=page, book=book, spins=fields,
                       current=current, features=features, options=options)
            self.rows[code] = row
            features.clicked.connect(lambda: _features(features, [row], self.update_summary, readonly=not self.editing))
            _refresh_button(features, options)
            card.setFixedHeight(self.card_grid.card_height)
            card.layout().addWidget(features)
            self.card_grid.add_card(card)

        page = int(saved.get('sayfa_birim', book.get('sayfa', 0)) or 0)
        if self.editing:
            available = {}
            for kind in ('SB','RNK'):
                if external or kind in variants or (current in self.catalog and
                        (kind == 'SB' or bool(book.get('renkli_opsiyon')))):
                    available[kind] = variants.get(kind, {}).get('adet', 0 if variants or kind == 'RNK' else 1)
            display_book = dict(book, sayfa=page)
            card, fields = order_edit_card(display_book, self.covers, available, external=False,
                remove=lambda _=False,c=code:self.remove_row(c))
            if isinstance(self.covers, LocalCovers):
                from widgets import ThemedCoverLabel
                self.covers.watch(card.findChild(ThemedCoverLabel))
            attach(card, fields)
            for field in fields.values():
                field.valueChanged.connect(self.update_summary)
            return
        card = QFrame()
        card.setObjectName('EditPortraitCard')
        card.setFixedSize(self.card_grid.card_width, self.card_grid.card_height)
        stack = QVBoxLayout(card)
        stack.setContentsMargins(6, 6, 6, 6)
        stack.setSpacing(3)
        def caption(value, role, height):
            label = _plain(value, role, True)
            label.setFixedHeight(height)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setToolTip(value)
            stack.addWidget(label)
        caption(book['isim'], 'EditPortraitName', 40)
        media = cover_label(book,self.covers,88,124)
        if isinstance(self.covers, LocalCovers):
            self.covers.watch(media)
        media.setAlignment(Qt.AlignmentFlag.AlignCenter)
        media.setFixedSize(88,124)
        stack.addWidget(media,0,Qt.AlignmentFlag.AlignHCenter)
        source = f'PDF {len(self.rows)+1:02d}' if external else f'#{current or code}'
        half = options['yarim_baski']
        pages = f'½ · {billed_pages(page,True)} yüz' if half else f'{page} sayfa'
        caption(f'{source} · {pages}', 'EditPortraitPages', 19)
        quantities = '   '.join(f"{kind} × {variants[kind]['adet']}" for kind in ('SB','RNK') if kind in variants)
        caption(quantities, 'LocalDerlemeCounts', 24)
        original = sum(v['adet']*v['sayfa_birim'] for v in variants.values())
        caption(f'Toplam {_number(original)} sayfa', 'TrackBookInfo', 17)
        attach(card, {})

    def remove_row(self, code):
        row = self.rows.pop(code)
        self.card_grid.remove_card(row['card'])
        self.update_summary()

    def values(self):
        items = []
        for code, row in self.rows.items():
            for kind, spin in row['spins'].items():
                if spin.value():
                    items.append(dict(kod=code, tur=kind, adet=spin.value(), **row['options']))
        return dict(kod=self.reference.text(), ciro=self.price.value(),
                    order_note=self.note.toPlainText(), yarim_baski=self.half_default()), items

    def update_summary(self, *_):
        if self.editing:
            self.refresh_options()
        if not self.editing:
            total = fason_totals([self.order])
        else:
            items = []
            for row in self.rows.values():
                for kind, spin in row['spins'].items():
                    if not spin.value():
                        continue
                    page = row['variants'].get(kind, {}).get('sayfa_birim', row['book'].get('sayfa', 0))
                    items.append(dict(tur=kind, adet=spin.value(), sayfa_birim=max(0, int(page or 0)), **row['options']))
            total = fason_totals([dict(tarife=self.order.get("tarife"), ciro_kurus=round(self.price.value()*100), kitaplar=items, yarim_baski=self.half_default())])
        if self.editing:
            for code, row in self.rows.items():
                pages = row['page']
                label = row['card'].findChild(QLabel, 'EditPortraitPages')
                source = 'Dış PDF' if row['book'].get('external_pdf') else f"#{row['current'] or code}"
                if label:
                    detail = f'½ · {billed_pages(pages, True)} yüz' if row['options']['yarim_baski'] else f'{pages} sayfa'
                    label.setText(f'{source} · {detail}')
                    label.setToolTip(f'{pages} sayfa/adet')
        mode = _half_label(total)
        self.summary.setText(f"{local_label(self.order['id'])} · {_money(total['ciro_kurus'])} · "
                             f"{_number(total['kitap'])} kitap · {_number(total['sayfa'])} sayfa{mode}")
        self.cost_summary.setText(f"SB {_number(total['sb_sayfa'])} · RNK {_number(total['rnk_sayfa'])} baskı yüzü · "
                                  f"Maliyet {_money(total['maliyet_kurus'])} · "
                                  f"Brüt kâr {_money(total['kar_kurus'])} ({_margin(total['kar_marji'])})")
        self.cost_detail.setText(_cost_breakdown(total))


class TariffDialog(QDialog):
    """Keep changes in the dialog until the entire tariff is valid."""
    def __init__(self, store, name=None, parent=None):
        super().__init__(parent)
        self.store, self.name, self.saved = store, name, None
        self.rows = []
        rates = store.vendors()[name] if name else DEFAULT_RATES
        self.setWindowTitle('Fasoncuyu düzenle' if name else 'Yeni fasoncu')
        self.setObjectName('VendorTariff')
        room = self.screen().availableGeometry()
        self.narrow = room.width() < max(760, 460 + 27*self.fontMetrics().horizontalAdvance('8'))
        self.band_labels = {}
        self.setStyleSheet("""
            QDialog#VendorTariff QLineEdit#VendorName,
            QDialog#VendorTariff QAbstractSpinBox {
                min-height:30px; padding:2px 5px; border-radius:9px;
                font-size:13px; font-weight:650;
            }
            /* NoButtons in Qt 6.12.0 collapses the embedded line edit to 1 px.
               Leave the edit geometry intact and remove the native subcontrols. */
            QDialog#VendorTariff QAbstractSpinBox::up-button,
            QDialog#VendorTariff QAbstractSpinBox::down-button,
            QDialog#VendorTariff QAbstractSpinBox::up-arrow,
            QDialog#VendorTariff QAbstractSpinBox::down-arrow {
                width:0px; height:0px; border:0; padding:0; margin:0; image:none;
            }
            QDialog#VendorTariff QPushButton {
                min-height:30px; padding:2px 13px; border-radius:10px;
                font-size:12px; font-weight:750;
            }
            QDialog#VendorTariff QPushButton#TariffStep,
            QDialog#VendorTariff QPushButton#RemoveBand {
                min-width:32px; min-height:32px; padding:0; font-size:16px;
            }
            QDialog#VendorTariff QPushButton:enabled:hover {
                background:#235e92; color:white; border-color:#99d5ff;
            }
            QDialog#VendorTariff QPushButton:enabled:pressed {background:#143956; color:white;}
            QDialog#VendorTariff QLabel#BandLabel {font-size:12px;font-weight:750;}
        """)
        root = QVBoxLayout(self)
        pad = 9 if self.narrow else 20
        root.setContentsMargins(pad,10,pad,10)
        root.setSpacing(6 if self.narrow else 11)
        root.addWidget(_plain('Fasoncu adı', 'BandLabel'))
        self.field = QLineEdit(name or '')
        self.field.setObjectName('VendorName')
        self.field.setMaxLength(60)
        self.field.setAccessibleName('Fasoncu adı')
        self.field.setPlaceholderText('Fasoncu adı')
        root.addWidget(self.field)
        pages = QGridLayout()
        self.costs = []
        for i, label in enumerate(('Siyah-beyaz / sayfa','Renkli / sayfa')):
            stacked = room.width() < 510
            pages.addWidget(_plain(label, 'BandLabel'),i if stacked else 0,0 if stacked else i)
            spin = self.number(rates[i], label, money=True)
            self.costs.append(spin)
            pages.addWidget(self.stepper(spin),i if stacked else 1,1 if stacked else i)
        root.addLayout(pages)
        heading = QHBoxLayout()
        heading.addWidget(_plain('Spiral tarifesi', 'Title'))
        heading.addStretch()
        self.add_btn = button('+ Aralık ekle', 'Accent')
        self.add_btn.setAutoDefault(False)
        self.add_btn.clicked.connect(self.append_band)
        heading.addWidget(self.add_btn)
        root.addLayout(heading)
        self.body = QWidget()
        self.grid = QGridLayout(self.body)
        self.grid.setContentsMargins(0,0,5,0)
        self.grid.setSpacing(6 if self.narrow else 10)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.headers = ('İlk sayfa','Son sayfa','Birim ücret')
        if self.narrow:
            self.grid.setColumnStretch(1,1)
        else:
            for col, label in enumerate(self.headers):
                self.grid.addWidget(_plain(label,'BandLabel'),0,col,Qt.AlignmentFlag.AlignHCenter)
                self.grid.setColumnStretch(col, (3,3,4)[col])
        self.scroll = scrollable(self.body)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        root.addWidget(self.scroll)
        self.hint = _plain('', 'Muted', True)
        root.addWidget(self.hint)
        footer_note = _plain('Bitmiş işlerin tarifesi korunur.', 'Muted', True)
        footer = QHBoxLayout()
        footer.addWidget(footer_note, 1)
        cancel = button('Vazgeç')
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.save_btn = button('Kaydet','Accent')
        self.save_btn.clicked.connect(self.save)
        footer.addWidget(cancel)
        footer.addWidget(self.save_btn)
        root.addLayout(footer)
        for low, high, cost in spiral_bands(rates) if name else [(1,0,DEFAULT_RATES[2])]:
            self.insert_band(low,high,cost)
        self.relayout()
        self.save_btn.setDefault(True)

    def stepper(self, spin):
        group = QWidget()
        line = QHBoxLayout(group)
        line.setContentsMargins(0,0,0,0)
        line.setSpacing(5)
        for sign, method, role in (('−',spin.stepDown,'azalt'), ('+',spin.stepUp,'artır')):
            step = button(sign, 'TariffStep')
            step.setAutoDefault(False)
            step.setAutoRepeat(True)
            step.setAutoRepeatDelay(450)
            step.setAccessibleName(spin.accessibleName() + ' ' + role)
            step.clicked.connect(method)
            line.addWidget(step)
        line.insertWidget(1,spin,1)
        group.setMinimumWidth(spin.minimumWidth()+82)
        group.setFixedHeight(42)
        return group

    def number(self, value, label, *, money=False, upper=False):
        spin = QDoubleSpinBox() if money else QSpinBox()
        spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        spin.setKeyboardTracking(False)
        spin.setAccessibleName(label)
        if money:
            spin.setDecimals(2)
            spin.setSingleStep(1.0 if label == 'Spiral ücreti' else 0.01)
            spin.setRange(0,999999.99)
            spin.setSuffix(' TL')
            spin.setValue(value/100)
        else:
            spin.setRange(0 if upper else 1,1000000)
            if upper:
                spin.setSpecialValueText('Sınırsız')
                spin.setToolTip('Son aralık için 0 değeri sınırsız anlamına gelir.')
            spin.setValue(value)
        spin.setGroupSeparatorShown(False)
        spin.ensurePolished()
        example = '888888,88 TL' if money else '8888888'
        spin.setMinimumWidth(max(100,spin.lineEdit().fontMetrics().horizontalAdvance(example)+24))
        return spin

    def insert_band(self, low, high, cents):
        start = self.number(low,'Alt sınır')
        stop = self.number(high,'Üst sınır',upper=True)
        price = self.number(cents,'Spiral ücreti',money=True)
        remove = button('×','RemoveBand')
        remove.setAutoDefault(False)
        remove.setToolTip('Aralığı kaldır')
        row = (start, stop, price, remove)
        self.rows.append(row)
        start.valueChanged.connect(lambda n: self.follow(row,0,n))
        stop.valueChanged.connect(lambda n: self.follow(row,1,n))
        remove.clicked.connect(lambda: self.remove_band(row))

    def follow(self, row, column, value):
        if row not in self.rows:
            return
        i = self.rows.index(row)
        if column == 0 and i:
            other = self.rows[i-1][1]
            with QSignalBlocker(other):
                other.setValue(value-1)
        elif column == 1 and value and i+1 < len(self.rows):
            other = self.rows[i+1][0]
            with QSignalBlocker(other):
                other.setValue(value+1)
        self.check()

    def split_last_band(self):
        from PySide6.QtGui import QIntValidator
        first, last = self.rows[-1][:2]
        low = first.value()
        if low >= 1000000:
            self.hint.setText('Yeni aralık için ilk sayfa 1.000.000’dan küçük olmalı.')
            return
        popup = QMenu(self.add_btn)
        popup.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        action = QWidgetAction(popup)
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14,12,14,12)
        layout.addWidget(_plain(f'{low}. sayfadan başlayan aralığın son sayfası', 'Title'))
        field = QLineEdit()
        field.setObjectName('SplitEnd')
        field.setPlaceholderText('Örneğin 101')
        field.setValidator(QIntValidator(low,999999,field))
        layout.addWidget(field)
        hint = _plain('Yeni aralık bir sonraki sayfadan başlar.', 'Muted')
        layout.addWidget(hint)
        apply = button('Aralığı ekle','Accent')
        apply.setEnabled(False)
        layout.addWidget(apply)
        def update():
            value = field.text()
            valid = value.isdecimal() and low <= int(value) <= 999999
            apply.setEnabled(valid)
            hint.setText(f'Yeni başlangıç: {int(value)+1}. sayfa' if valid
                         else f'{low} ile 999999 arasında bir sayı girin.')
        def commit():
            if apply.isEnabled():
                last.setValue(int(field.text()))
                popup.close()
                self.append_band()
        field.textChanged.connect(update)
        field.returnPressed.connect(commit)
        apply.clicked.connect(commit)
        action.setDefaultWidget(panel)
        popup.addAction(action)
        popup.popup(self.add_btn.mapToGlobal(self.add_btn.rect().bottomLeft()))
        field.setFocus()

    def append_band(self):
        end = self.rows[-1][1].value()
        if not end:
            self.split_last_band()
            return
        if end >= 1000000:
            self.rows[-1][1].setFocus()
            self.rows[-1][1].selectAll()
            self.hint.setText('Son sayfa 1.000.000 olduğunda yeni aralık eklenemez.')
            return
        self.insert_band(end+1,0,round(self.rows[-1][2].value()*100))
        self.relayout()
        stop = self.rows[-1][1]
        stop.setFocus()
        stop.selectAll()
        QTimer.singleShot(0,self,lambda: self.scroll.ensureWidgetVisible(self.rows[-1][0]))

    def remove_band(self,row):
        if len(self.rows) == 1:
            return
        i = self.rows.index(row)
        self.rows.pop(i)
        for label in self.band_labels.pop(row, []):
            self.grid.removeWidget(label)
            label.deleteLater()
        for control in (*[spin.parentWidget() for spin in row[:3]], row[-1]):
            self.grid.removeWidget(control)
            control.hide()
            control.deleteLater()
        if i < len(self.rows):
            self.rows[i][0].setValue(row[0].value())
        self.relayout()

    def relayout(self):
        for i, row in enumerate(self.rows,1):
            if self.narrow and row not in self.band_labels:
                self.band_labels[row] = [_plain(label,'BandLabel') for label in self.headers]
            for col, control in enumerate(row):
                title = f"{i}. aralık " + ('alt sınır','üst sınır','ücret','sil')[col]
                control.setAccessibleName(title)
                if col < 3:
                    group = self.stepper(control) if control.parentWidget() is None else control.parentWidget()
                    group.layout().itemAt(0).widget().setAccessibleName(title+' azalt')
                    group.layout().itemAt(2).widget().setAccessibleName(title+' artır')
                    if self.narrow:
                        y = (i-1)*3+col
                        label = self.band_labels[row][col]
                        label.setText(f'{i} · {self.headers[col]}')
                        self.grid.addWidget(label,y,0)
                        self.grid.addWidget(group,y,1)
                        label.show()
                    else:
                        self.grid.addWidget(group,i,col)
                    group.show()
                else:
                    if self.narrow:
                        self.grid.addWidget(control,(i-1)*3,2)
                    else:
                        self.grid.addWidget(control,i,col)
                    control.setVisible(len(self.rows)>1)
        self.grid.invalidate()
        self.body.ensurePolished()
        room = self.screen().availableGeometry()
        width = self.grid.minimumSize().width()+70
        self.setMinimumWidth(min(max(720,width),room.width()-22))
        height = self.grid.sizeHint().height()
        count = len(self.rows) * (3 if self.narrow else 1)
        height = max(height, count * (42 + self.grid.spacing()) + (0 if self.narrow else 28))
        self.body.setMinimumHeight(height)
        limit = min(296,max(88,room.height()-300))
        self.scroll.setFixedHeight(min(height+6,limit))
        self.check()
        self.adjustSize()

    def values(self):
        return [*(round(spin.value()*100) for spin in self.costs),
                [[a.value(),b.value(),round(p.value()*100)] for a,b,p,_ in self.rows]]

    def check(self):
        try:
            bands = spiral_bands(self.values())
        except ValueError as exc:
            self.hint.setText(str(exc))
            return False
        low, end = bands[0][0], bands[-1][1]
        if low > 1 or end:
            self.hint.setText('Aralık dışındaki kitaplarda maliyet ve kâr gösterilmez.')
        else:
            self.hint.setText('Son sayfa dahildir. Son satırda 0, sınırsız anlamına gelir.')
        return True

    def save(self):
        if not self.check():
            return
        try:
            self.saved = self.store.save_vendor(self.field.text(),self.values(),editing=bool(self.name),original_name=self.name)
        except Exception as exc:
            return error(self,str(exc))
        self.accept()


class VendorChoice(AlfaTemaliCombo):
    def __init__(self):
        super().__init__()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet('QComboBox {padding:2px 8px;border-radius:12px;}'
                          'QComboBox:enabled:hover {border-color:#62b4ff;}')

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.count() < 2:
            return
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(self.palette().text().color(), 2))
            center = QPoint(self.width()-15, self.height()//2)
            painter.drawPolyline(QPolygon([center+QPoint(-4,-2), center+QPoint(0,2), center+QPoint(4,-2)]))

    def wheelEvent(self, event):
        # Scrolling through orders must never reassign a job.
        event.ignore()


class VendorOrderStrip(QWidget):
    """Reserve room for the reference and totals when the table narrows."""
    def __init__(self):
        super().__init__()
        self.covers = []
        self.book_count = 0
        self.more = _plain('', 'TrackBookName')

    def resizeEvent(self, event):
        super().resizeEvent(event)
        visible = min(len(self.covers), max(0,(self.width()-212)//56))
        for index, cover in enumerate(self.covers):
            cover.setVisible(index < visible)
        extra = self.book_count - visible
        self.more.setVisible(extra > 0)
        self.more.setText(f'+{extra}' if extra else '')


class DerlemeHavuzuView(QWidget):
    def __init__(self, store, pdf_data_dir, parent=None, *, catalog=None, covers=None):
        super().__init__(parent)
        self.store = store
        self.pdf_data_dir = pdf_data_dir
        self.catalog = catalog or (lambda: {})
        self.covers = LocalCovers(store, covers, pdf_data_dir)
        self.completed = False
        self._worker = None
        self._progress = None
        self._result = None
        self._rows = []
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(9)
        header = QHBoxLayout()
        self.heading = text('Yerel Derlemeler', 'PageTitle')
        header.addWidget(self.heading)
        header.addWidget(text('Yalnız bu bilgisayar · Firebase ve genel analitik dışında', 'Muted'))
        header.addStretch()
        root.addLayout(header)
        tabs = QHBoxLayout()
        self.group_tabs = QButtonGroup(self)
        self.group_tabs.setExclusive(True)
        self.open_tab = button('Derleme Havuzu', 'OrdersSubnav')
        self.done_tab = button('Bitmiş Derleme Siparişleri', 'OrdersSubnav')
        for completed, tab in ((False, self.open_tab), (True, self.done_tab)):
            tab.setCheckable(True)
            self.group_tabs.addButton(tab)
            tab.clicked.connect(lambda _=False, c=completed: self.set_completed(c))
            tabs.addWidget(tab)
        self.open_tab.setChecked(True)
        tabs.addStretch()
        self.import_btn = button('+ Yerel sipariş · Arşiv / PDF', 'Accent')
        self.import_btn.clicked.connect(self.import_external)
        tabs.addWidget(self.import_btn)
        root.addLayout(tabs)

        vendors = QHBoxLayout()
        self.vendor_tabs = VendorTabs()
        self.vendor_tabs.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.vendor_tabs.setDrawBase(False)
        self.vendor_tabs.setObjectName('VendorTabs')
        self.vendor_tabs.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_accessible_style()
        self.vendor_tabs.setExpanding(False)
        self.vendor_tabs.setElideMode(Qt.TextElideMode.ElideRight)
        self.vendor_tabs.setUsesScrollButtons(True)
        self.vendor_tabs.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.vendor_tabs.customContextMenuRequested.connect(self.vendor_menu)
        self.vendor_tabs.currentChanged.connect(self.refresh)
        vendors.addWidget(self.vendor_tabs, 1)
        self.add_vendor = button('+ Fasoncu')
        self.add_vendor.clicked.connect(lambda: self.vendor_dialog())
        vendors.addWidget(self.add_vendor)
        root.addLayout(vendors)

        metrics = QGridLayout()
        self.metrics = {}
        for index, (key, name) in enumerate((
            ('siparis', 'TOPLAM SİPARİŞ'), ('kitap', 'TOPLAM KİTAP'),
            ('sayfa', 'ORİJİNAL SAYFA'), ('sb_rnk', 'SB / RNK BASKI YÜZÜ'),
            ('ciro_kurus', 'TOPLAM CİRO'), ('maliyet_kurus', 'FASON MALİYETİ'),
            ('kar_kurus', 'BRÜT KÂR'), ('kar_marji', 'BRÜT KÂR MARJI'))):
            row, col = divmod(index, 4)
            card = QFrame()
            card.setObjectName('AnalyticsMetric')
            layout = QVBoxLayout(card)
            layout.setContentsMargins(10, 4, 10, 4)
            layout.setSpacing(2)
            layout.addWidget(text(name, 'Muted'))
            value = text('0', 'Kpi')
            layout.addWidget(value)
            self.metrics[key] = value
            metrics.addWidget(card, row, col)
            metrics.setColumnStretch(col, 1)
        root.addLayout(metrics)
        self.tariff = _plain('', 'Muted', True)
        root.addWidget(self.tariff)

        tools = QHBoxLayout()
        self.detail_btn = button('Ayrıntı')
        self.detail_btn.clicked.connect(self.show_detail)
        self.edit_btn = button('Düzenle')
        self.edit_btn.clicked.connect(self.edit_selected)
        self.delete_btn = button('Sil', 'PoolDeleteAction')
        self.delete_btn.clicked.connect(self.delete_selected)
        self.compile_btn = button('ZIP derle', 'Accent')
        self.compile_btn.clicked.connect(self.compile_selected)
        self.complete_btn = button('Baskıyı onayla', 'Success')
        self.complete_btn.clicked.connect(self.change_completion)
        for widget in (self.detail_btn, self.edit_btn, self.delete_btn, self.compile_btn, self.complete_btn):
            tools.addWidget(widget)
        tools.addStretch()
        self.refresh_btn = button('Yenile')
        self.refresh_btn.clicked.connect(self.refresh)
        tools.addWidget(self.refresh_btn)
        root.addLayout(tools)

        self.table = QTableWidget(0, 5)
        self.table.setObjectName('LocalDerlemeTable')
        for action in (self.detail_btn, self.edit_btn, self.delete_btn, self.compile_btn, self.complete_btn,
                       self.refresh_btn, self.add_vendor, self.import_btn):
            action.setStyleSheet('QPushButton {min-height:25px;max-height:25px;padding:2px 12px;border-radius:13px;}')
        self.table.setHorizontalHeaderLabels(['No', 'Sipariş ve kitaplar', 'Ciro ve giderler', 'Fasoncu', 'ZIP durumu'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setMinimumSectionSize(55)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(3, 156)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(4, 164)
        self.table.verticalHeader().setDefaultSectionSize(82)
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table.cellDoubleClicked.connect(lambda *_: self.show_detail())
        root.addWidget(self.table, 1)
        self.empty = text('', 'Muted')
        root.addWidget(self.empty)
        root.addWidget(text('ZIP oluşturmak siparişi bitirmez. Fason baskı tamamlandığında onaylayın.', 'Muted'))
        self.refresh()

    def refresh_accessible_style(self):
        # Standalone pills need four edges, unlike tabs attached to a pane.
        app = QApplication.instance()
        light = app.property('alfa_theme') == 'acik'
        accessible = app.property('alfa_colorblind') or app.property('alfa_theme') == 'kontrast'
        ink, base, hover, selected, active, edge, accent = (
            ('#16334d','#fffaf3','#d7e9f7','#c3dff7','#abd2f4','#63778a','#155681')
            if light else
            ('#f5faff','#1b293c','#304c6a','#21466a','#345d81','#839ab5','#94d3ff'))
        if accessible:
            accent = '#614200' if light else '#ffdb77'
        self.vendor_tabs.colors = ink, base, hover, selected, active, edge, accent
        self.vendor_tabs.setMouseTracking(True)
        self.vendor_tabs.update()

    def set_completed(self, completed):
        self.completed = bool(completed)
        self.open_tab.setChecked(not self.completed)
        self.done_tab.setChecked(self.completed)
        self.complete_btn.setText('Havuza geri al' if completed else 'Baskıyı onayla')
        self.refresh()

    def selected(self):
        rows = sorted({idx.row() for idx in self.table.selectionModel().selectedRows()})
        return [self._rows[i] for i in rows if i < len(self._rows)]

    def _update_actions(self):
        selected = self.selected()
        busy = self._worker is not None
        self.detail_btn.setEnabled(len(selected) == 1 and not busy)
        self.edit_btn.setEnabled(len(selected) == 1 and not busy)
        self.delete_btn.setEnabled(bool(selected) and not busy)
        self.open_tab.setEnabled(not busy)
        self.done_tab.setEnabled(not busy)
        self.compile_btn.setEnabled(bool(selected) and not busy)
        self.complete_btn.setEnabled(bool(selected) and not busy)
        self.refresh_btn.setEnabled(not busy)
        self.import_btn.setEnabled(not busy)

        self.add_vendor.setEnabled(not busy)
        self.vendor_tabs.setEnabled(not busy)
        self.table.setEnabled(not busy)

    def current_vendor(self):
        tabs = self.vendor_tabs
        return tabs.tabData(tabs.currentIndex()) if tabs.count() else ''

    def show_new_orders(self):
        self.vendor_tabs.setCurrentIndex(0)
        self.set_completed(False)

    def vendor_menu(self, point):
        tabs = self.vendor_tabs
        index = tabs.tabAt(point)
        name = tabs.tabData(index) if index >= 0 else None
        if self._worker is not None or not name or name not in self.vendors:
            return
        menu = QMenu(self)
        edit = menu.addAction('Düzenle')
        remove = menu.addAction('Sil')
        choice = menu.exec(tabs.mapToGlobal(point))
        menu.deleteLater()
        try:
            if choice is edit:
                self.vendor_dialog(name)
            elif choice is remove:
                count = sum(row['fasoncu'] == name for row in self.store.list(False))
                if confirm(self, f'“{name}” silinsin mi? {count} aktif iş Atanmadı grubuna geçer ve '
                           'varsayılan tarifeye döner. Bitmiş işler ve ZIP dosyaları korunur.'):
                    self.store.delete_vendor(name)
                    self.refresh()
        except Exception as exc:
            error(self, str(exc))
            self.refresh()

    def vendor_dialog(self, name=None):
        dlg = TariffDialog(self.store,name,self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            for i in range(self.vendor_tabs.count()):
                if self.vendor_tabs.tabData(i) == dlg.saved:
                    self.vendor_tabs.setCurrentIndex(i)
                    break
        dlg.deleteLater()

    def assign_order(self, sid, name):
        if self._worker is not None:
            return
        try:
            self.store.assign([sid], name)
        except Exception as exc:
            error(self, str(exc))
        self.refresh()

    def order_card(self, order, total):
        card = VendorOrderStrip()
        card.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        strip = QHBoxLayout(card)
        strip.setContentsMargins(7, 3, 7, 3)
        strip.setSpacing(6)
        grouped = {}
        titles = []
        for item in order['kitaplar']:
            titles.append(f"{item['adet']}× {item['tur']} · {item['isim']}")
            book, counts = grouped.setdefault(item['kod'], (item, dict(sb=0,rnk=0,adet=0)))
            counts[item['tur'].lower()] += item['adet']
            counts['adet'] += item['adet']
        for book, counts in list(grouped.values())[:4]:
            current = local_book_code(book, self.book_index)
            title = (self.live_catalog.get(current) or {}).get('isim') or book['isim']
            preview = dict(book, kod=current or book['kod'], isim=title, _compact_preview=True,
                           eslesme_bekliyor=current is None)
            cover = OrderMiniCover(preview, self.covers, counts, 50, 70)
            self.covers.watch(cover)
            cover.setAccessibleName(f"{title} · SB {counts['sb']} · RNK {counts['rnk']}")
            strip.addWidget(cover)
            card.covers.append(cover)
        card.book_count = len(grouped)
        strip.addWidget(card.more)
        details = QVBoxLayout()
        details.setSpacing(1)
        details.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        state = 'Bitti' if self.completed else ''
        mode = _half_label(total)
        note = 'Not var' if order['order_note'].strip() else ''
        lines = [order['kod'], f"{total['kitap']} kitap · {total['baski_sayfa']} yüz{mode}", ' · '.join(filter(None, (state, note)))]
        for i, line in enumerate(lines):
            if not line:
                continue
            label = _plain(line, 'TrackBookName' if i == 0 else 'TrackBookInfo')
            label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            details.addWidget(label)
        strip.addLayout(details, 1)
        extra = [_date(order['created_at']), f"{total['sayfa']} sayfa · SB {total['sb_sayfa']} / RNK {total['rnk_sayfa']}",
                 *titles, order['order_note']]
        return card, '\n'.join(lines + extra)

    def refresh(self):
        try:
            rows = self.store.list(self.completed)
            self.vendors = self.store.vendors()
            tabs = self.vendor_tabs
            selected = self.current_vendor()
            names = list(self.vendors)
            if self.completed:
                names.extend(sorted({r['fasoncu'] for r in rows if r['fasoncu']} - set(names)))
            if selected and selected not in names:
                selected = ''
            options = [('', 'Tümü'), (None, 'Atanmadı')] + [(v,v) for v in names]
            if [tabs.tabData(i) for i in range(tabs.count())] != [v for v,_ in options]:
                tabs.blockSignals(True)
                try:
                    while tabs.count():
                        tabs.removeTab(0)
                    for value, label in options:
                        idx = tabs.addTab(label.replace('&', '&&'))
                        tabs.setTabData(idx, value)
                        tabs.setTabToolTip(idx, label + (' · Sağ tık ile düzenle veya sil' if value in self.vendors else ''))
                        if value == selected:
                            tabs.setCurrentIndex(idx)
                finally:
                    tabs.blockSignals(False)
            if selected != '':
                rows = [r for r in rows if r['fasoncu'] == selected]
        except Exception as exc:
            error(self, f'Yerel derleme havuzu okunamadı: {exc}')
            return
        self._rows = rows
        totals = fason_totals(rows)
        for key, label in self.metrics.items():
            if key == 'sb_rnk':
                label.setText(f"{_number(totals['sb_sayfa'])} / {_number(totals['rnk_sayfa'])}")
            elif key == 'kar_marji':
                label.setText(_margin(totals[key]))
                label.setToolTip('Toplam brüt kâr / toplam ciro × 100; ciro sıfırsa hesaplanmaz.')
            elif key.endswith('_kurus'):
                label.setText(_money(totals[key]))
            else:
                label.setText(_number(totals[key]))
        self.metrics['maliyet_kurus'].setToolTip(_cost_breakdown(totals))
        self.metrics['kar_kurus'].setToolTip('Ciro − fason maliyeti, diğer giderler hariç.')
        rates = {_tariff_text(r['tarife']) for r in rows}
        tariff = (next(iter(rates), _tariff_text(self.vendors.get(selected))) if len(rates) <= 1
                  else 'Farklı tarifeler · Her iş kendi fiyatlarıyla hesaplandı.')
        self.tariff.setToolTip(tariff)
        if len(tariff)>155:
            tariff = tariff.split('Spiral/kitap')[0] + 'Spiral aralıkları için üzerine gelin'
        self.tariff.setText(tariff + (' · ' + _cost_breakdown(totals) if totals['eksik_kitap'] or totals['tarife_disi'] else ''))
        self.table.setRowCount(0)
        self.table.setRowCount(len(rows))
        self.live_catalog = self.catalog()
        self.book_index = local_book_index(self.live_catalog) if self.live_catalog else None
        if self.covers.library is not None:
            configured = PdfKutuphane(Path(self.pdf_data_dir))
            if configured.folder != self.covers.library.folder:
                self.covers.library = configured
            else:
                self.covers.library.inventory()
                if not self.covers.library._scanned:
                    self.covers.library.index_files()
        zip_width = 164
        for i, order in enumerate(rows):
            total = fason_totals([order])
            number = _item(local_label(order['id']))
            number.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(i, 0, number)
            card, tooltip = self.order_card(order, total)
            item = _item('')
            item.setToolTip(tooltip + '\n' + (order['last_zip_path'] or ''))
            self.table.setItem(i, 1, item)
            self.table.setCellWidget(i, 1, card)
            amounts = _item(f"Ciro  {_money(total['ciro_kurus'])}\nMaliyet  {_money(total['maliyet_kurus'])}"
                            f"\nKâr  {_money(total['kar_kurus'])}")
            amounts.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            amounts.setToolTip(_cost_breakdown(total) + '\n' + _tariff_text(order['tarife']))
            self.table.setItem(i, 2, amounts)
            combo = VendorChoice()
            combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            combo.addItem('Atanmadı', None)
            for vendor in names:
                combo.addItem(vendor, vendor)
            combo.setCurrentIndex(combo.findText(order['fasoncu'] or 'Atanmadı'))
            combo.setEnabled(not self.completed)
            # Theme popups use setCurrentIndex, keyboard navigation uses activated.
            combo.currentIndexChanged.connect(lambda idx, sid=order['id'], box=combo:
                                              self.assign_order(sid, box.itemData(idx)))
            selector = QWidget()
            layout = QVBoxLayout(selector)
            layout.setContentsMargins(6, 0, 6, 0)
            combo.setMinimumHeight(32)
            combo.setMaximumHeight(34)
            combo.setToolTip(combo.currentText())
            combo.setAccessibleName(f"{local_label(order['id'])} fasoncusu")
            layout.setSpacing(4)
            layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            layout.addWidget(combo)
            self.table.setCellWidget(i, 3, selector)
            status = QWidget()
            stack = QVBoxLayout(status)
            stack.setContentsMargins(5,0,5,0)
            stack.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            stack.setSpacing(4)
            badge = _zip_badge(order)
            stack.addWidget(badge)
            stamp = _plain(_date(order['last_zip_at']) if order['last_zip_at'] else 'Derleme gerekli', 'Muted')
            stamp.setAlignment(Qt.AlignmentFlag.AlignCenter)
            stack.addWidget(stamp)
            self.table.setCellWidget(i, 4, status)
            badge.ensurePolished()
            zip_width = max(zip_width, stack.sizeHint().width() + 14)
            self.table.setRowHeight(i, max(82, stack.sizeHint().height() + 12))
        self.table.setColumnWidth(4, zip_width)
        self.empty.setText('Bu grupta henüz sipariş yok.' if not rows else
                           f'{len(rows)} sipariş · Ctrl veya Shift ile çoklu seçim')
        self._update_actions()

    def import_external(self):
        if self._worker is not None:
            return
        dialog = ExternalOrderDialog(self.store, self, catalog=self.catalog(), covers=self.covers)
        try:
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.show_new_orders()
        finally:
            dialog.deleteLater()

    def show_detail(self):
        selected = self.selected()
        if len(selected) != 1 or self._worker is not None:
            return
        # Active details use the existing validated editor and explicit save.
        if not selected[0].get('completed_at'):
            return self.edit_selected()
        dialog = LocalDerlemeDialog(selected[0], self.catalog(), self.covers, self)
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    def edit_selected(self):
        selected = self.selected()
        if len(selected) != 1 or self._worker is not None:
            return
        order = selected[0]
        catalog = self.catalog()
        dialog = LocalDerlemeDialog(order, catalog, self.covers, self, editing=True)
        def save():
            try:
                info, items = dialog.values()
                self.store.update(order['id'], info, items, catalog, expected=order)
            except Exception as exc:
                error(dialog, exc)
                return
            dialog.accept()
        dialog.save_btn.clicked.connect(save)
        try:
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.refresh()
        finally:
            dialog.deleteLater()

    def delete_selected(self):
        selected = self.selected()
        if not selected or self._worker is not None:
            return
        if not confirm(self, f'{len(selected)} yerel sipariş listeden silinsin mi? '
                       'Mevcut ZIP ve PDF dosyaları silinmez.'):
            return
        try:
            self.store.delete_many([order['id'] for order in selected])
        except Exception as exc:
            error(self, exc)
        self.refresh()

    def change_completion(self):
        selected = self.selected()
        if not selected or self._worker is not None:
            return
        target = not self.completed
        action = 'bitmiş olarak onaylansın mı?' if target else 'derleme havuzuna geri alınsın mı?'
        if not confirm(self, f'{len(selected)} seçili fason siparişi {action}'):
            return
        try:
            self.store.set_completed_many([o['id'] for o in selected], target)
        except Exception as exc:
            error(self, exc)
        self.refresh()

    def compile_selected(self):
        orders = self.selected()
        if not orders or self._worker is not None:
            return
        pdfs = PdfKutuphane(Path(self.pdf_data_dir))
        requires_catalog = any(not item.get('external_pdf') for order in orders for item in order['kitaplar'])
        if requires_catalog and (pdfs.folder is None or not pdfs.folder.is_dir()):
            chosen = QFileDialog.getExistingDirectory(
                self, 'Kitap PDF klasörünü seç', str(Path.home()),
                options=QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontUseNativeDialog | QFileDialog.Option.DontUseCustomDirectoryIcons)
            if not chosen:
                return
            try:
                pdfs.set_folder(chosen)
            except Exception as exc:
                return error(self, exc)
        desktop = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
        if not desktop or not Path(desktop).is_dir():
            return error(self, 'Windows Masaüstü klasörüne erişilemiyor.')
        app = QApplication.instance()
        worker = _BatchDerleme(self.store, orders, str(pdfs.folder) if pdfs.folder else None, desktop, app)
        dialog = QProgressDialog('Yerel ZIP hazırlanıyor...', 'İptal', 0, 0, self)
        dialog.setWindowTitle('Derleme Havuzu')
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.setMinimumDuration(0)
        dialog.setAutoClose(False)
        worker.book_index = local_book_index(self.catalog())
        self._worker, self._progress = worker, dialog
        self._result = None
        dialog.canceled.connect(worker.requestInterruption)
        worker.progress.connect(dialog.setLabelText)
        worker.result.connect(self._store_result)
        worker.finished.connect(self._compile_finished)
        app.aboutToQuit.connect(self.stop_worker)
        self._update_actions()
        dialog.show()
        worker.start()

    def stop_worker(self):
        if self._worker is not None:
            self._worker.requestInterruption()
            self._worker.wait()

    def _compile_finished(self):
        worker, dialog = self._worker, self._progress
        self._worker = self._progress = None
        QApplication.instance().aboutToQuit.disconnect(self.stop_worker)
        dialog.close()
        dialog.deleteLater()
        worker.deleteLater()
        self.refresh()
        result, self._result = self._result, None
        if result is not None:
            self._compile_result(result)

    def _store_result(self, result):
        self._result = result

    def _compile_result(self, result):
        paths, failed, cancelled = result
        message = f'{len(paths)} ZIP Masaüstüne kaydedildi.'
        if paths:
            message += '\n\nYeni dosyalar:\n' + '\n'.join(str(p) for p in paths[:12])
            if len(paths) > 12:
                message += f'\n+ {len(paths)-12} dosya'
        if cancelled:
            message += '\nİşlem iptal edildi; tamamlanan ZIP dosyaları korundu.'
        if failed:
            message += '\n\n' + '\n'.join(failed[:12])
            if len(failed) > 12:
                message += f'\n+ {len(failed)-12} hata'
            QMessageBox.warning(self, 'Derleme sonucu', message)
        else:
            QMessageBox.information(self, 'Derleme sonucu', message)
