"""Yöneticiye özel, çevrimdışı fason sipariş takibi."""
from pathlib import Path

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


def _cost_breakdown(total):
    if total.get('tarife_disi'):
        return f"{total['tarife_disi']} kitap spiral aralıklarının dışında. Maliyet ve kâr hesaplanamadı."
    if total['eksik_kitap']:
        return (f"{_number(total['eksik_kitap'])} kitapta sayfa sayısı eksik; "
                "kesin maliyet ve kâr hesaplanamıyor.")
    mode = (f" · {total['yarim_siparis']} yarım baskı · {_number(total['baski_sayfa'])} baskı yüzü / {_number(total['sayfa'])} orijinal sayfa" if total['yarim_siparis'] else '')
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
                snapshot, catalog = compile_snapshot(order)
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
                        f'border:2px {style} {edge};border-radius:10px;'
                        'font-size:12px;font-weight:800;padding:2px 5px;min-height:16px;}')
    return badge


class _ExternalImport(QThread):
    progress = Signal(str)
    result = Signal(object)

    def __init__(self, store, info, files, parent):
        super().__init__(parent)
        self.store, self.info, self.files = store, info, files

    def run(self):
        try:
            sid = self.store.add_external(self.info, self.files,
                cancel=self.isInterruptionRequested,
                progress=lambda n, total, name: self.progress.emit(f'{n}/{total} · {name}'))
            self.result.emit((sid, ''))
        except Exception as exc:
            self.result.emit((None, str(exc)))


class ExternalOrderDialog(QDialog):
    """Create one local order from one or more explicitly selected PDF files."""
    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.worker = None
        self.files = []
        self.result_data = None
        configure_popup_window(self)
        self.setWindowTitle('Dışarıdan sipariş yükle')
        self.resize(900, 550)
        root = QVBoxLayout(self)
        root.addWidget(_plain('Dışarıdan sipariş yükle', 'PageTitle'))
        root.addWidget(_plain('Her PDF bir kitap olarak kabul edilir. Dosyalar yerel arşive kopyalanır; katalog ve Firebase değişmez.', wrap=True))
        form = QFormLayout()
        self.reference = QLineEdit()
        self.reference.setMaxLength(500)
        self.reference.setPlaceholderText('Sipariş kodu / kargo referansı')
        self.price = QDoubleSpinBox()
        self.price.setDecimals(2)
        self.price.setRange(0, 999999999.99)
        self.price.setSuffix(' TL')
        self.price.valueChanged.connect(self.update_summary)
        self.note = QPlainTextEdit()
        self.note.setObjectName('OrderNoteInput')
        self.note.setFixedHeight(52)
        self.note.setPlaceholderText('İsteğe bağlı sipariş notu')
        form.addRow('Sipariş kodu', self.reference)
        form.addRow('Ciro', self.price)
        form.addRow('Not', self.note)
        self.half = QCheckBox('Sayfa sayısını yarım hesapla (2 sayfa / 1 yüz)')
        self.half.toggled.connect(self.update_summary)
        form.addRow(self.half)
        root.addLayout(form)
        controls = QHBoxLayout()
        self.add_btn = button('PDF dosyaları seç', 'Accent')
        self.add_btn.clicked.connect(self.pick_files)
        self.remove_btn = button('Seçileni kaldır')
        self.remove_btn.clicked.connect(self.remove_files)
        controls.addWidget(self.add_btn)
        controls.addWidget(self.remove_btn)
        controls.addStretch()
        root.addLayout(controls)
        self.table = QTableWidget(0, 4)
        self.table.setObjectName('LocalDerlemeTable')
        self.table.setHorizontalHeaderLabels(['PDF / Kitap', 'Sayfa', 'Baskı türü', 'Adet'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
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
        self.save_btn.clicked.connect(self.save)
        actions.addWidget(self.cancel_btn)
        actions.addWidget(self.save_btn)
        root.addLayout(actions)
        self.update_summary()

    def pick_files(self):
        # Avoid Windows shell/COM file dialog failures (0x80040155).
        paths, _ = QFileDialog.getOpenFileNames(
            self, 'PDF dosyaları seç', str(Path.home()), 'PDF (*.pdf)',
            options=QFileDialog.Option.DontUseNativeDialog)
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
            row = self.table.rowCount()
            self.table.insertRow(row)
            title = _item(Path(path).name)
            title.setToolTip(path)
            self.table.setItem(row, 0, title)
            self.table.setItem(row, 1, _item(_number(pages)))
            kind = QComboBox()
            kind.addItems(['SB', 'RNK'])
            qty = QSpinBox()
            qty.setRange(1, 100000)
            qty.setValue(1)
            kind.currentTextChanged.connect(self.update_summary)
            qty.valueChanged.connect(self.update_summary)
            self.table.setCellWidget(row, 2, kind)
            self.table.setCellWidget(row, 3, qty)
            # Include the styled table cell insets and focus borders.
            self.table.setRowHeight(row, max(kind.sizeHint().height(), qty.sizeHint().height()) + 14)
            self.files.append(dict(path=path, pages=pages, kind=kind, qty=qty))
        self.update_summary()
        if errors:
            error(self, '\n'.join(errors[:10]))

    def remove_files(self):
        for row in sorted({i.row() for i in self.table.selectionModel().selectedRows()}, reverse=True):
            self.files.pop(row)
            self.table.removeRow(row)
        self.update_summary()

    def values(self):
        return [dict(path=x['path'], pages=x['pages'], tur=x['kind'].currentText(),
                     adet=x['qty'].value()) for x in self.files]

    def update_summary(self, *_):
        items = [dict(tur=x['tur'], adet=x['adet'], sayfa_birim=x['pages']) for x in self.values()]
        total = fason_totals([dict(ciro_kurus=round(self.price.value()*100), kitaplar=items, yarim_baski=self.half.isChecked())])
        self.summary.setText(f"{_number(total['kitap'])} kitap · SB {_number(total['sb_sayfa'])} / "
            f"RNK {_number(total['rnk_sayfa'])} baskı yüzü · Maliyet {_money(total['maliyet_kurus'])} · "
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
            return error(self, 'En az bir PDF seçin.')
        info = dict(kod=self.reference.text(), ciro=self.price.value(), order_note=self.note.toPlainText(), yarim_baski=self.half.isChecked())
        worker = _ExternalImport(self.store, info, self.values(), self)
        self.worker = worker
        self.result_data = None
        for w in (self.reference, self.price, self.note, self.half, self.table, self.add_btn, self.remove_btn, self.save_btn):
            w.setEnabled(False)
        self.cancel_btn.setText('Yüklemeyi iptal et')
        self.status.setText('PDF dosyaları yerel arşive kopyalanıyor...')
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
        for w in (self.reference, self.price, self.note, self.half, self.table, self.add_btn, self.remove_btn):
            w.setEnabled(True)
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


class LocalDerlemeDialog(QDialog):
    """Cover strips and quantities, without shared ERP production controls."""
    def __init__(self, order, catalog, covers, parent=None, *, editing=False):
        super().__init__(parent)
        self.order, self.catalog, self.covers = order, catalog, covers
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
            self.half = QCheckBox('Sayfa sayısını yarım hesapla (2 sayfa / 1 yüz)')
            self.half.setChecked(bool(order.get('yarim_baski')))
            self.half.toggled.connect(self.update_summary)
            form.addRow(self.half)
            layout.addLayout(form)
            if order['completed_at']:
                layout.addWidget(_plain('Bitmiş sipariş düzenleniyor. Durumu değişmez; kitap veya not değişirse yeni ZIP derleyin.', wrap=True))
            search_row = QHBoxLayout()
            self.search = QLineEdit()
            self.search.setObjectName('OrderBookSearch')
            self.search.setPlaceholderText('Kitap adı veya tam kod ile ara')
            self.matches = QComboBox()
            self.matches.setMinimumWidth(240)
            self.add_btn = button('Kitap ekle', 'Accent')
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
        self.card_grid = OrderCardGrid() if editing else OrderCardGrid(card_width=172, card_height=248)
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

    def filter_books(self, query):
        query = query.strip()
        self.matches.clear()
        exact = query.lstrip('#').strip()
        if exact in self.catalog:
            book = self.catalog[exact]
            self.matches.addItem(f"#{exact} · {book.get('isim', exact)}", exact)
        elif len(query) >= 2:
            for code, book in self.catalog.items():
                if metin_eslesiyor_mu(query, dict(book, kod=str(code))):
                    self.matches.addItem(f"#{code} · {book.get('isim', code)}", str(code))
                    if self.matches.count() >= 60:
                        break
        self.add_btn.setEnabled(self.matches.count() > 0)

    def add_book(self):
        code = self.matches.currentData()
        if code is None:
            return
        if code in self.rows:
            row = self.rows[code]
            spin = row['spins'].get('SB')
            if spin is not None and spin.isEnabled():
                spin.setValue(max(1, spin.value()))
                spin.setFocus()
        else:
            self.add_row(code, {})
        self.search.clear()
        self.update_summary()

    def add_row(self, code, variants):
        saved = next(iter(variants.values()), {})
        book = dict(self.catalog.get(code, {}))
        book.update(kod=code, isim=saved.get('isim', book.get('isim', code)))
        external = bool(saved.get('external_pdf'))
        if external:
            book['sayfa'] = saved['sayfa_birim']
        page = int(saved.get('sayfa_birim', book.get('sayfa', 0)) or 0)
        if self.editing:
            available = {}
            for kind in ('SB','RNK'):
                if external or kind in variants or (code in self.catalog and
                        (kind == 'SB' or bool(book.get('renkli_opsiyon')))):
                    available[kind] = variants.get(kind, {}).get('adet', 0 if variants or kind == 'RNK' else 1)
            display_book = dict(book, sayfa=page)
            card, fields = order_edit_card(display_book, self.covers, available, external=external,
                remove=lambda _=False,c=code:self.remove_row(c))
            self.rows[code] = dict(card=card, variants=variants, page=page, book=book, spins=fields)
            for field in fields.values():
                field.valueChanged.connect(self.update_summary)
            self.card_grid.add_card(card)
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
        media = _plain('PDF','EditPortraitPdf') if external else cover_label(book,self.covers,88,124)
        media.setAlignment(Qt.AlignmentFlag.AlignCenter)
        media.setFixedSize(88,124)
        stack.addWidget(media,0,Qt.AlignmentFlag.AlignHCenter)
        source = 'PDF' if external else f'#{code}'
        half = self.order.get('yarim_baski')
        pages = f'½ · {billed_pages(page,True)} yüz' if half else f'{page} sayfa'
        caption(f'{source} · {pages}', 'EditPortraitPages', 19)
        quantities = '   '.join(f"{kind} × {variants[kind]['adet']}" for kind in ('SB','RNK') if kind in variants)
        caption(quantities, 'LocalDerlemeCounts', 24)
        original = sum(v['adet']*v['sayfa_birim'] for v in variants.values())
        caption(f'Toplam {_number(original)} sayfa', 'TrackBookInfo', 17)
        self.rows[code] = dict(card=card, variants=variants, page=page, book=book, spins={})
        self.card_grid.add_card(card)

    def remove_row(self, code):
        row = self.rows.pop(code)
        self.card_grid.remove_card(row['card'])
        self.update_summary()

    def values(self):
        items = []
        for code, row in self.rows.items():
            for kind, spin in row['spins'].items():
                if spin.value():
                    items.append(dict(kod=code, tur=kind, adet=spin.value()))
        return dict(kod=self.reference.text(), ciro=self.price.value(),
                    order_note=self.note.toPlainText(), yarim_baski=self.half.isChecked()), items

    def update_summary(self, *_):
        if not self.editing:
            total = fason_totals([self.order])
        else:
            items = []
            for row in self.rows.values():
                for kind, spin in row['spins'].items():
                    if not spin.value():
                        continue
                    page = row['variants'].get(kind, {}).get('sayfa_birim', row['book'].get('sayfa', 0))
                    items.append(dict(tur=kind, adet=spin.value(), sayfa_birim=max(0, int(page or 0))))
            total = fason_totals([dict(tarife=self.order.get("tarife"), ciro_kurus=round(self.price.value()*100), kitaplar=items, yarim_baski=self.half.isChecked())])
        if self.editing:
            for code, row in self.rows.items():
                pages = row['page']
                label = row['card'].findChild(QLabel, 'EditPortraitPages')
                source = 'Dış PDF' if any(v.get('external_pdf') for v in row['variants'].values()) else f'#{code}'
                if label:
                    detail = f'½ · {billed_pages(pages, True)} yüz' if self.half.isChecked() else f'{pages} sayfa'
                    label.setText(f'{source} · {detail}')
                    label.setToolTip(f'{pages} sayfa/adet')
        mode = ' · ½ baskı' if total['yarim_siparis'] else ''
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
        self.setMinimumWidth(490)
        self.setStyleSheet("""
            QDialog#VendorTariff QLineEdit#VendorName,
            QDialog#VendorTariff QAbstractSpinBox {
                min-height:26px; max-height:26px; padding:1px 8px;
                border-radius:12px; font-size:13px; font-weight:650;
            }
            /* Qt 6.12.0 collapses the editor to 1px with NoButtons + QSS.
               Keep the normal edit geometry and hide only the arrow controls. */
            QDialog#VendorTariff QAbstractSpinBox::up-button,
            QDialog#VendorTariff QAbstractSpinBox::down-button {
                width:0px; height:0px; border:0; padding:0; margin:0;
            }
            QDialog#VendorTariff QAbstractSpinBox::up-arrow,
            QDialog#VendorTariff QAbstractSpinBox::down-arrow {
                image:none; width:0px; height:0px;
            }
            QDialog#VendorTariff QPushButton {
                min-height:26px; max-height:26px; padding:1px 12px;
                border-radius:13px; font-size:12px; font-weight:750;
            }
            QDialog#VendorTariff QPushButton#RemoveBand {
                min-width:26px; max-width:26px; padding:0; font-size:16px;
            }
            QDialog#VendorTariff QLabel#BandLabel {font-size:12px;font-weight:750;}
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(16,13,16,14)
        root.setSpacing(9)
        self.field = QLineEdit(name or '')
        self.field.setObjectName('VendorName')
        self.field.setMaxLength(60)
        self.field.setAccessibleName('Fasoncu adı')
        self.field.setPlaceholderText('Fasoncu adı')
        root.addWidget(self.field)
        pages = QGridLayout()
        self.costs = []
        for i, label in enumerate(('Siyah-beyaz / sayfa','Renkli / sayfa')):
            pages.addWidget(_plain(label, 'BandLabel'),0,i)
            spin = self.number(rates[i], label, money=True)
            self.costs.append(spin)
            pages.addWidget(spin,1,i)
        root.addLayout(pages)
        heading = QHBoxLayout()
        heading.addWidget(_plain('Spiral ücretleri','Title'))
        heading.addStretch()
        self.add_btn = button('+ Aralık ekle', 'Accent')
        self.add_btn.clicked.connect(self.append_band)
        heading.addWidget(self.add_btn)
        root.addLayout(heading)
        self.body = QWidget()
        self.grid = QGridLayout(self.body)
        self.grid.setContentsMargins(0,0,5,0)
        self.grid.setSpacing(6)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        for col, label in enumerate(('Alt sınır','Üst sınır','Kitap başına')):
            self.grid.addWidget(_plain(label,'BandLabel'),0,col)
            self.grid.setColumnStretch(col, (3,3,4)[col])
        self.scroll = scrollable(self.body)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(self.scroll)
        self.hint = _plain('', 'Muted', True)
        root.addWidget(self.hint)
        root.addWidget(_plain('Yarım baskıda baskı yüzü sayılır. Bitmiş işler eski tarifeyi korur.', 'Muted', True))
        footer = QHBoxLayout()
        footer.addStretch()
        cancel = button('Vazgeç')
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

    def number(self, value, label, *, money=False, upper=False):
        spin = QDoubleSpinBox() if money else QSpinBox()
        spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        spin.setKeyboardTracking(False)
        spin.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        spin.setAccessibleName(label)
        if money:
            spin.setDecimals(2)
            spin.setRange(0,999999.99)
            spin.setSuffix(' TL')
            spin.setValue(value/100)
        else:
            spin.setRange(0 if upper else 1,1000000)
            if upper:
                spin.setSpecialValueText('Sınırsız')
                spin.setToolTip('Son aralık için 0 değeri sınırsız anlamına gelir.')
            spin.setValue(value)
        return spin

    def insert_band(self, low, high, cents):
        start = self.number(low,'Alt sınır')
        stop = self.number(high,'Üst sınır',upper=True)
        price = self.number(cents,'Spiral ücreti',money=True)
        remove = button('×','RemoveBand')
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

    def append_band(self):
        end = self.rows[-1][1].value()
        if not end or end >= 1000000:
            self.rows[-1][1].setFocus()
            self.rows[-1][1].selectAll()
            self.hint.setText('Önce son satırın üst sınırını girin. Örneğin 101 yazarsanız yeni satır 102 ile başlar.')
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
        for control in row:
            self.grid.removeWidget(control)
            control.hide()
            control.deleteLater()
        if i < len(self.rows):
            self.rows[i][0].setValue(row[0].value())
        self.relayout()

    def relayout(self):
        for i, row in enumerate(self.rows,1):
            for col, control in enumerate(row):
                self.grid.addWidget(control,i,col)
                control.setAccessibleName(f"{i}. aralık " + ('alt sınır','üst sınır','ücret','sil')[col])
            row[-1].setEnabled(len(self.rows)>1)
        self.scroll.setFixedHeight(25+min(len(self.rows),5)*39)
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
            self.save_btn.setEnabled(False)
            return False
        self.save_btn.setEnabled(True)
        low, end = bands[0][0], bands[-1][1]
        if low > 1 or end:
            self.hint.setText('Aralık dışındaki kitaplarda maliyet ve kâr gösterilmez.')
        else:
            self.hint.setText('Üst sınır dahildir. Son satırda 0 sınırsızdır.')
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
        self.covers = covers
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
        self.import_btn = button('Dışarıdan sipariş yükle', 'Accent')
        self.import_btn.clicked.connect(self.import_external)
        tabs.addWidget(self.import_btn)
        root.addLayout(tabs)

        vendors = QHBoxLayout()
        self.vendor_tabs = QTabBar()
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

        self.table = QTableWidget(0, 4)
        self.table.setObjectName('LocalDerlemeTable')
        for action in (self.detail_btn, self.edit_btn, self.delete_btn, self.compile_btn, self.complete_btn,
                       self.refresh_btn, self.add_vendor, self.import_btn):
            action.setStyleSheet('QPushButton {min-height:25px;max-height:25px;padding:2px 12px;border-radius:13px;}')
        self.table.setHorizontalHeaderLabels(['No', 'Sipariş ve kitaplar', 'Ciro ve giderler', 'Fasoncu'])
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
        self.table.setColumnWidth(3, 175)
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
        self.vendor_tabs.setStyleSheet(f"""
            QTabBar#VendorTabs::tab {{
                margin:2px 4px 2px 0; padding:5px 12px; min-height:16px;
                border:2px solid {edge}; border-radius:13px;
                color:{ink}; background:{base}; font-weight:750;
            }}
            QTabBar#VendorTabs::tab:enabled:hover {{background:{hover}; border-color:{accent};}}
            QTabBar#VendorTabs::tab:selected {{background:{selected}; border-color:{accent}; font-weight:900;}}
            QTabBar#VendorTabs::tab:selected:enabled:hover {{background:{active};}}
            QTabBar#VendorTabs::tab:selected:focus {{border-style:dashed;}}
        """)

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
            if book.get('external_pdf'):
                cover = _plain(f"PDF\n{counts['adet']}×", 'TrackBookInfo')
                cover.setFixedSize(50,70)
                cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
            else:
                cover = OrderMiniCover(dict(book,_compact_preview=True),self.covers,counts,50,70)
                cover.setAccessibleName(f"{book['isim']} · SB {counts['sb']} · RNK {counts['rnk']}")
            strip.addWidget(cover)
            card.covers.append(cover)
        card.book_count = len(grouped)
        strip.addWidget(card.more)
        details = QVBoxLayout()
        details.setSpacing(1)
        details.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        state = 'Bitti' if self.completed else ''
        mode = ' · ½ baskı' if order['yarim_baski'] else ''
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
        vendor_width = self.table.columnWidth(3)
        for i, order in enumerate(rows):
            total = fason_totals([order])
            self.table.setItem(i, 0, _item(local_label(order['id'])))
            card, tooltip = self.order_card(order, total)
            item = _item('')
            item.setToolTip(tooltip + '\n' + (order['last_zip_path'] or ''))
            self.table.setItem(i, 1, item)
            self.table.setCellWidget(i, 1, card)
            amounts = _item(f"Ciro  {_money(total['ciro_kurus'])}\nMaliyet  {_money(total['maliyet_kurus'])}"
                            f"\nKâr  {_money(total['kar_kurus'])}")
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
            combo.setStyleSheet('QComboBox {border-radius:13px;padding:2px 8px; min-height:25px; max-height:27px;}')
            combo.setMaximumHeight(34)
            combo.setToolTip(combo.currentText())
            combo.setAccessibleName(f"{local_label(order['id'])} fasoncusu")
            layout.setSpacing(4)
            layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            layout.addWidget(combo)
            badge = _zip_badge(order)
            layout.addWidget(badge)
            self.table.setCellWidget(i, 3, selector)
            # Account for text metrics, layout margins, cell padding and grid.
            badge.ensurePolished()
            vendor_width = max(vendor_width, badge.sizeHint().width() + 24)
            self.table.setRowHeight(i, max(82, layout.sizeHint().height() + 12))
        if vendor_width > self.table.columnWidth(3):
            self.table.setColumnWidth(3, vendor_width)
        self.empty.setText('Bu grupta henüz sipariş yok.' if not rows else
                           f'{len(rows)} sipariş · Ctrl veya Shift ile çoklu seçim')
        self._update_actions()

    def import_external(self):
        if self._worker is not None:
            return
        dialog = ExternalOrderDialog(self.store, self)
        try:
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.show_new_orders()
        finally:
            dialog.deleteLater()

    def show_detail(self):
        selected = self.selected()
        if len(selected) != 1 or self._worker is not None:
            return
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
                options=QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontUseNativeDialog)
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
