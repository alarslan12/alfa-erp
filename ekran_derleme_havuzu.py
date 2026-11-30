"""Yöneticiye özel, çevrimdışı fason sipariş takibi."""
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QStandardPaths
from PySide6.QtWidgets import (QApplication, QDialog, QFileDialog, QFrame, QGridLayout,
    QHeaderView, QHBoxLayout, QLabel, QMessageBox, QProgressDialog, QTableWidget,
    QTableWidgetItem, QAbstractItemView, QVBoxLayout, QWidget, QPlainTextEdit,
    QButtonGroup, QComboBox, QDoubleSpinBox, QLineEdit, QSpinBox,
    QAbstractSpinBox, QFormLayout, QCheckBox)

from pdf_kitap import PdfKutuphane
from siparis_derleme_havuzu import (compile_snapshot, local_label, fason_totals,
    SB_PAGE_KURUS, RNK_PAGE_KURUS, pdf_page_count)
from widgets import button, confirm, error, text, cover_label, scrollable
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
    if total['eksik_kitap']:
        return (f"{_number(total['eksik_kitap'])} kitapta sayfa sayısı eksik; "
                "kesin maliyet ve kâr hesaplanamıyor.")
    mode = (f" · {total['yarim_siparis']} yarım baskı · {_number(total['baski_sayfa'])} baskı yüzü / {_number(total['sayfa'])} orijinal sayfa" if total['yarim_siparis'] else '')
    return (f"SB baskı: {_money(total['sb_maliyet_kurus'])} · "
            f"RNK baskı: {_money(total['rnk_maliyet_kurus'])} · "
            f"Spiral: {_money(total['spiral_kurus'])}" + mode)


_TARIFF_TEXT = (f'SB {_money(SB_PAGE_KURUS)}/sayfa · RNK {_money(RNK_PAGE_KURUS)}/sayfa · '
                'Spiral/kitap: 1–300 s. 30 TL / 301–400 s. 35 TL / '
                '401–499 s. 40 TL / 500+ s. 45 TL')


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
            snapshot, catalog = compile_snapshot(order)
            try:
                path = derle_siparis(
                    snapshot, catalog, self.folder, self.desktop, external_root=self.store.external_root,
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
        paths, _ = QFileDialog.getOpenFileNames(self, 'PDF dosyaları seç', str(Path.home()), 'PDF (*.pdf)')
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
        self.setWindowTitle(local_label(order['id']) + (' · Düzenle' if editing else ' · Sipariş ayrıntısı'))
        self.resize(900, 650)
        layout = QVBoxLayout(self)
        layout.setSpacing(9)
        self.summary = _plain('', 'PageTitle')
        layout.addWidget(self.summary)
        self.cost_summary = _plain('', 'Title', True)
        self.cost_summary.setToolTip(_TARIFF_TEXT)
        layout.addWidget(self.cost_summary)
        self.cost_detail = _plain('', 'Muted', True)
        layout.addWidget(self.cost_detail)
        layout.addWidget(_plain(f"Oluşturuldu: {_date(order['created_at'])} · Bitiş: {_date(order['completed_at'])} · Son ZIP: {_date(order['last_zip_at'])}"))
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
            self.note.setFixedHeight(68)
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
        content = QWidget()
        self.book_layout = QVBoxLayout(content)
        self.book_layout.setContentsMargins(3, 3, 6, 3)
        self.book_layout.setSpacing(6)
        self.book_layout.addStretch()
        area = scrollable(content)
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
        elif len(query) >= 6:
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
            spin = row['spins']['SB']
            if spin.isEnabled():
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
        card = QFrame()
        card.setObjectName('PoolOverviewBook')
        card.setMinimumHeight(84)
        line = QHBoxLayout(card)
        line.setContentsMargins(8, 5, 10, 5)
        line.setSpacing(10)
        if external:
            marker = _plain('PDF', 'Title')
            marker.setFixedWidth(52)
            line.addWidget(marker)
        else:
            line.addWidget(cover_label(book, self.covers, 52, 74))
        info = QVBoxLayout()
        info.setSpacing(3)
        info.addWidget(_plain(book['isim'], 'TrackBookName', True))
        source_label = 'Dış PDF' if external else f'#{code}'
        info.addWidget(_plain(f'{source_label} · {_number(page)} sayfa/adet', 'TrackBookInfo'))
        line.addLayout(info, 1)
        row = dict(card=card, variants=variants, page=page, book=book, spins={})
        self.rows[code] = row
        for kind in ('SB', 'RNK'):
            qty = variants.get(kind, {}).get('adet', 0)
            if self.editing:
                allowed = external or kind in variants or (code in self.catalog and
                          (kind == 'SB' or bool(book.get('renkli_opsiyon'))))
                if not allowed:
                    continue
                controls = QHBoxLayout()
                controls.setSpacing(3)
                controls.addWidget(_plain(kind, 'Title'))
                spin = QSpinBox()
                spin.setObjectName('OrderEditQty')
                spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
                spin.lineEdit().setObjectName('OrderEditQtyText')
                spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
                spin.setFixedSize(72, 36)
                spin.setRange(0, 100000)
                spin.setValue(qty if variants else (1 if kind == 'SB' else 0))
                minus = button('−', 'OrderEditQtyStep')
                plus = button('+', 'OrderEditQtyStep')
                for control in (minus, plus):
                    control.setFixedSize(30, 36)
                    control.setEnabled(allowed)
                spin.setEnabled(allowed)
                minus.clicked.connect(spin.stepDown)
                plus.clicked.connect(spin.stepUp)
                spin.valueChanged.connect(self.update_summary)
                controls.addWidget(minus)
                controls.addWidget(spin)
                controls.addWidget(plus)
                row['spins'][kind] = spin
                line.addLayout(controls)
            elif qty:
                line.addWidget(_plain(f'{kind}  × {qty}', 'LocalDerlemeCounts'))
        if self.editing:
            remove = button('Kaldır', 'PoolDeleteAction')
            remove.clicked.connect(lambda _=False, c=code: self.remove_row(c))
            line.addWidget(remove)
        else:
            total = sum(i['adet'] for i in variants.values())
            pages = sum(i['adet'] * i['sayfa_birim'] for i in variants.values())
            line.addWidget(_plain(f'{total} kitap · {_number(pages)} sayfa', 'Muted'))
        self.book_layout.insertWidget(self.book_layout.count()-1, card)

    def remove_row(self, code):
        row = self.rows.pop(code)
        self.book_layout.removeWidget(row['card'])
        row['card'].deleteLater()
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
            total = fason_totals([dict(ciro_kurus=round(self.price.value()*100), kitaplar=items, yarim_baski=self.half.isChecked())])
        self.summary.setText(f"{local_label(self.order['id'])} · {_money(total['ciro_kurus'])} · "
                             f"{_number(total['kitap'])} kitap · {_number(total['sayfa'])} sayfa")
        self.cost_summary.setText(f"SB {_number(total['sb_sayfa'])} · RNK {_number(total['rnk_sayfa'])} baskı yüzü · "
                                  f"Maliyet {_money(total['maliyet_kurus'])} · "
                                  f"Brüt kâr {_money(total['kar_kurus'])} ({_margin(total['kar_marji'])})")
        self.cost_detail.setText(_cost_breakdown(total))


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
            layout.setContentsMargins(13, 8, 13, 8)
            layout.addWidget(text(name, 'Muted'))
            value = text('0', 'Kpi')
            layout.addWidget(value)
            self.metrics[key] = value
            metrics.addWidget(card, row, col)
            metrics.setColumnStretch(col, 1)
        root.addLayout(metrics)
        self.tariff = _plain(_TARIFF_TEXT, 'Muted', True)
        root.addWidget(self.tariff)

        tools = QHBoxLayout()
        self.detail_btn = button('Sipariş ayrıntısı')
        self.detail_btn.clicked.connect(self.show_detail)
        self.edit_btn = button('Düzenle')
        self.edit_btn.clicked.connect(self.edit_selected)
        self.delete_btn = button('Sil', 'PoolDeleteAction')
        self.delete_btn.clicked.connect(self.delete_selected)
        self.compile_btn = button('Seçili siparişleri ZIP derle', 'Accent')
        self.compile_btn.clicked.connect(self.compile_selected)
        self.complete_btn = button('Fason baskı bitti · Onayla', 'Success')
        self.complete_btn.clicked.connect(self.change_completion)
        for widget in (self.detail_btn, self.edit_btn, self.delete_btn, self.compile_btn, self.complete_btn):
            tools.addWidget(widget)
        tools.addStretch()
        self.refresh_btn = button('Yenile')
        self.refresh_btn.clicked.connect(self.refresh)
        tools.addWidget(self.refresh_btn)
        root.addLayout(tools)

        self.table = QTableWidget(0, 12)
        self.table.setObjectName('LocalDerlemeTable')
        self.table.setHorizontalHeaderLabels([
            'Yerel No', 'Referans', 'Oluşturuldu', 'Kitap', 'SB yüz', 'RNK yüz',
            'Orijinal sayfa', 'Ciro', 'Fason maliyeti', 'Brüt kâr', 'Son ZIP', 'Bitiş onayı'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setMinimumSectionSize(55)
        self.table.horizontalHeaderItem(8).setToolTip(_TARIFF_TEXT)
        self.table.horizontalHeaderItem(9).setToolTip('Ciro − fason maliyeti; kargo, vergi ve diğer giderler hariç.')
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table.cellDoubleClicked.connect(lambda *_: self.show_detail())
        root.addWidget(self.table, 1)
        self.empty = text('', 'Muted')
        root.addWidget(self.empty)
        root.addWidget(text('ZIP oluşturmak siparişi bitirmez. Fason baskı tamamlandığında onaylayın.', 'Muted'))
        self.refresh()

    def set_completed(self, completed):
        self.completed = bool(completed)
        self.open_tab.setChecked(not self.completed)
        self.done_tab.setChecked(self.completed)
        self.complete_btn.setText('Havuza geri al' if completed else 'Fason baskı bitti · Onayla')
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

    def refresh(self):
        try:
            rows = self.store.list(self.completed)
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
        self.metrics['maliyet_kurus'].setToolTip(_cost_breakdown(totals) + '\n' + _TARIFF_TEXT)
        self.metrics['kar_kurus'].setToolTip('Ciro − fason maliyeti; diğer giderler hariç.')
        self.tariff.setText(_TARIFF_TEXT + (' · ' + _cost_breakdown(totals) if totals['eksik_kitap'] else ''))
        self.table.clearSelection()
        self.table.setRowCount(len(rows))
        for i, order in enumerate(rows):
            total = fason_totals([order])
            values = (local_label(order['id']), (order['kod'] or '—') + (' · ½ baskı' if order.get('yarim_baski') else ''), _date(order['created_at']),
                      _number(total['kitap']), _number(total['sb_sayfa']), _number(total['rnk_sayfa']),
                      _number(total['sayfa']), _money(total['ciro_kurus']), _money(total['maliyet_kurus']),
                      _money(total['kar_kurus']), _date(order['last_zip_at']), _date(order['completed_at']))
            for col, value in enumerate(values):
                item = _item(value)
                if col in (3, 4, 5, 6, 7, 8, 9):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if col == 8:
                    item.setToolTip(_cost_breakdown(total) + '\n' + _TARIFF_TEXT)
                if col == 10 and order['last_zip_path']:
                    item.setToolTip(order['last_zip_path'])
                self.table.setItem(i, col, item)
        self.empty.setText('Bu grupta henüz sipariş yok.' if not rows else
                           f'{len(rows)} sipariş · Ctrl veya Shift ile çoklu seçim')
        self._update_actions()

    def import_external(self):
        if self._worker is not None:
            return
        dialog = ExternalOrderDialog(self.store, self)
        try:
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.set_completed(False)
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
            chosen = QFileDialog.getExistingDirectory(self, 'Kitap PDF klasörünü seç', str(Path.home()))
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
        if cancelled:
            message += '\nİşlem iptal edildi; tamamlanan ZIP dosyaları korundu.'
        if failed:
            message += '\n\n' + '\n'.join(failed[:12])
            if len(failed) > 12:
                message += f'\n+ {len(failed)-12} hata'
            QMessageBox.warning(self, 'Derleme sonucu', message)
        else:
            QMessageBox.information(self, 'Derleme sonucu', message)
