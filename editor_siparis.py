"""Yerel Qt pencereleri: takip ve düzenleme ayrı açılır."""
from utils import siparis_numarasi
from pathlib import Path
from utils import otomatik_platform_bul, format_kargo_kodu, metin_eslesiyor_mu, tr_kucult
from PySide6.QtCore import Qt, QUrl, QTimer, QMimeData, Signal, QThread, QStandardPaths, QStringListModel, QEvent
from PySide6.QtGui import QDesktopServices, QColor, QDrag
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QFrame, QLabel, QScrollArea,
    QCheckBox, QSpinBox, QDoubleSpinBox, QLineEdit, QComboBox, QFormLayout, QGridLayout, QAbstractSpinBox, QCompleter,
    QMessageBox, QFileDialog, QTabWidget, QTabBar, QPushButton, QSizePolicy, QApplication, QPlainTextEdit, QProgressDialog
)
from widgets import (text, button, cover_label, scrollable, clear_layout, error, confirm,
                     order_edit_card, OrderCardGrid, configure_popup_window, show_popup)
from kart_siparis import ProgressCover, set_boxed_card_style
from ayar_yonetimi import colorblind_enabled, accessible_status_colors
from pdf_kitap import PdfKutuphane
from ilerleme_kontrol import sonraki_ilerleme, buton_durumlari
from siparis_uyari import pending_notice, revision, initial_note_notice
from siparis_uyari_ui import plain
from siparis_baski_filtresi import print_matches, filtered_group, print_filter_combo, print_filter_buttons
from siparis_ilerleme_gostergesi import TrackProgressPills


def ciro_metinini_sayiya_cevir(raw):
    """Accept TR/EN money input without rewriting text/caret during entry."""
    import re
    value = str(raw).strip().replace('\u00a0', '').replace(' ', '').replace('₺', '')
    value = re.sub(r'(?i)tl$', '', value)
    if not value:
        return 0.0
    if not re.fullmatch(r'[0-9.,]+', value):
        raise ValueError('Ciro için yalnızca rakam, virgül ve nokta kullanın.')
    if ',' in value and '.' in value:
        decimal = ',' if value.rfind(',') > value.rfind('.') else '.'
    elif ',' in value:
        decimal = ',' if len(value.rsplit(',', 1)[-1]) <= 2 else None
    elif '.' in value:
        decimal = '.' if len(value.rsplit('.', 1)[-1]) <= 2 else None
    else:
        decimal = None
    if decimal:
        integral, fraction = value.rsplit(decimal, 1)
        normalized = integral.replace(',', '').replace('.', '') + '.' + fraction
    else:
        normalized = value.replace(',', '').replace('.', '')
    try:
        amount = float(normalized)
    except ValueError as exc:
        raise ValueError('Geçerli bir ciro tutarı girin.') from exc
    if not 0 <= amount < 1_000_000_000:
        raise ValueError('Ciro tutarı 0 ile 1 milyar TL arasında olmalıdır.')
    return round(amount, 2)


class _DerlemeIsParcacigi(QThread):
    """Copies PDF bytes to ZIP without blocking the GUI thread."""
    completed = Signal(str)
    failed = Signal(str)
    progress = Signal(int, int, int, int)

    def __init__(self, snapshot, catalog, folder, desktop, codes, parent=None):
        super().__init__(parent)
        self.snapshot = snapshot
        self.catalog = catalog
        self.folder = folder
        self.desktop = desktop
        self.codes = codes

    def run(self):
        try:
            # The Personel build deliberately excludes this owner-only module.
            from siparis_derle import derle_siparis
            path = derle_siparis(
                self.snapshot, self.catalog, self.folder, self.desktop,
                codes=self.codes, progress=lambda a, b, c, d: self.progress.emit(a, b, c, d),
                cancel=self.isInterruptionRequested,
            )
        except Exception as exc:
            self.failed.emit(str(exc))
        else:
            self.completed.emit(str(path))


class SiparisEditor(QDialog):
    def __init__(self, db, covers, sid, on_updated, parent=None, mode='track', embedded=False, *, can_edit_note=True, on_edit=None):
        super().__init__(parent)
        self.db = db
        self.covers = covers
        self.sid = sid
        self.on_updated = on_updated
        self.mode = mode
        self.can_edit_note=can_edit_note
        self.on_edit=on_edit
        self._note_open_key=None
        self._note_expanded=False
        self.pdfs = PdfKutuphane(Path(db.sepet_dosyasi).parent)
        self.embedded = embedded
        if embedded:
            # A QDialog embedded in QTabWidget must behave like a QWidget.
            self.setWindowFlags(Qt.WindowType.Widget)
        else:
            configure_popup_window(self)
        self._track_columns = None
        self.print_filter = None
        self._print_kind = 'all'
        self._pending_mode = None
        self._track_layout_signature = None
        self._bulk_toolbar_layout_mode = None
        self._track_cards = []
        self.track_scroll = None
        self.code_checks = {}
        self.track_variant_widgets = {}
        self.track_covers = {}
        self.header_summary = None
        self._recent_code = None
        self.track_cards_by_code = {}
        self._rendered_status = None
        self._parent_refresh_timer = QTimer(self)
        self._parent_refresh_timer.setSingleShot(True)
        self._parent_refresh_timer.setInterval(140)
        self._parent_refresh_timer.timeout.connect(self.on_updated)
        self._track_layout_timer=QTimer(self)
        self._track_layout_timer.setSingleShot(True)
        self._track_layout_timer.timeout.connect(self._refresh_track_layout)
        self._edit_layout_timer=QTimer(self)
        self._edit_layout_timer.setSingleShot(True)
        self._edit_layout_timer.timeout.connect(self._reflow_edit_cards)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        if mode == 'edit':
            self.setObjectName('OrderEditWindow')
            self.setWindowTitle(f'ALFA ERP · Sipariş #{siparis_numarasi(self.current())} · Sipariş Düzenle')
            self.resize(1050, 780)
            self.setMinimumSize(760, 520)
        else:
            self.setObjectName('OrderTrackWindow')
            self.setWindowTitle(f'ALFA ERP · Sipariş #{siparis_numarasi(self.current())} · Kitap Takibi')
            self.resize(1180, 740)
            # Embedded pages must not force their parent tab pane to be wider
            # than the available window: that clipped the lower control bar.
            self.setMinimumSize(0, 0) if embedded else self.setMinimumSize(920, 600)

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(8, 5, 8, 7) if mode!='edit' else self.root.setContentsMargins(14,12,14,14)
        self.root.setSpacing(4 if mode!='edit' else 10)
        self.header_lay = QHBoxLayout()
        self.header_lay.setSpacing(8)
        self.root.addLayout(self.header_lay)
        self.body = QWidget()
        self.body.installEventFilter(self)
        self.body_lay = QVBoxLayout(self.body)
        self.body_lay.setContentsMargins(0, 0, 0, 0)
        self.body_lay.setSpacing(4 if mode!='edit' else 9)
        self.root.addWidget(self.body, 1)
        self.build_ui()

    def current(self):
        return next((x for x in self.db.siparisler if str(x.get('id')) == str(self.sid)), None)

    def refresh_number(self):
        order = self.current()
        number = siparis_numarasi(order)
        if not number or number == getattr(self, '_shown_number', None):
            return
        self._shown_number = number
        title = 'Sipariş Düzenle' if self.mode=='edit' else 'Kitap Takibi'
        self.setWindowTitle(f'ALFA ERP · Sipariş #{number} · {title}')
        if self.header_lay.count():
            heading = self.header_lay.itemAt(0).widget()
            if isinstance(heading, QLabel) and ' · ' in heading.text():
                heading.setText(f"Sipariş #{number} · " + heading.text().split(' · ', 1)[1])
        if self.window().objectName() == 'DetachedOrderWindow':
            self.window().setWindowTitle(f'ALFA ERP · Sipariş #{number}')

    def build_ui(self):
        # Cancel pending layouts before replacing their widgets.
        self._track_layout_timer.stop()
        self._edit_layout_timer.stop()
        # Reset references to widgets before scheduling their destruction.
        self.track_scroll=None
        self.edit_scroll=None
        self.print_filter=None
        if hasattr(self, '_book_completer'):
            self._book_completer.popup().hide()
        self.track_variant_widgets={}
        self.track_covers={}
        self.track_cards_by_code={}
        self.code_checks={}
        self._track_cards=[]
        self._bulk_action_rows=[]
        self.header_summary=None
        self.note_panel=None
        self.note_text=None
        self.note_approve=None
        self.note_toggle=None
        clear_layout(self.header_lay)
        clear_layout(self.body_lay)
        order = self.current()
        if not order:
            self.header_lay.addWidget(text('Sipariş bulunamadı', 'PageTitle'))
            return

        self._rendered_status = self.db.siparis_durumu(order)
        self._rendered_notice = (revision(order),pending_notice(order))
        self._rendered_fee = order.get('kargo_ucreti')
        self._rendered_book_identity=self.db.order_book_display_signature(order)
        if self.mode == 'edit':
            self.header_lay.addWidget(text(f'Sipariş #{siparis_numarasi(order)} · Düzenleme', 'PageTitle'))
            self.header_lay.addWidget(text('Kargo, platform, ciro ve kitap adetlerini güncelle.', 'Muted'))
        else:
            summary = self.db.siparis_ozeti(order)
            self.header_lay.addWidget(text(f'Sipariş #{siparis_numarasi(order)} · ' + ('Kitap Listesi' if self._rendered_status=='havuz' else 'Kitap Takibi'), 'PageTitle'))
            badge_role = {'aktif':'OrderStatusBadgeActive', 'tamamlandi':'OrderStatusBadgeDone', 'havuz':'OrderStatusBadgePool'}.get(self._rendered_status, 'OrderStatusBadgePool')
            stage_name = {'aktif':'● AKTİF', 'tamamlandi':'✓ TAMAMLANDI', 'havuz':'○ HAVUZ'}.get(self._rendered_status, '')
            self.header_lay.addWidget(text(stage_name, badge_role))
            self.header_summary = text(f"SB {summary['sb']} · RNK {summary['rnk']} · Hazır {summary['hazir']}/{summary['adet']} · Koli {summary['koli']}/{summary['adet']}", 'Muted')
            self.header_summary.setWordWrap(True)
            self.header_summary.setMinimumWidth(0)
            self.header_summary.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
            self.header_lay.addWidget(self.header_summary,1)
        if self.mode=='edit':self.header_lay.addStretch()
        if self.mode != 'edit' and self._can_compile():
            compile_button = button('▣  Siparişi Derle', 'PdfAction')
            compile_button.setToolTip('Tüm kitapların orijinal PDF dosyalarını değiştirmeden ZIP olarak Masaüstüne kaydet')
            compile_button.clicked.connect(lambda checked=False: self.compile_order())
            self.header_lay.addWidget(compile_button)
        if self.mode!='edit' and self.on_edit and self._rendered_status in ('havuz','aktif'):
            edit=button('Düzenle','TrackHeaderAction')
            edit.clicked.connect(lambda checked=False:self.on_edit(self.sid))
            self.header_lay.addWidget(edit)
        close = button('Kapat', 'TrackHeaderAction' if self.mode!='edit' else 'Secondary')
        close.clicked.connect(lambda: self.track_host.close_order_tab(self.sid) if self.embedded and hasattr(self, 'track_host') else self.close())
        self.header_lay.addWidget(close)

        if self.mode != 'edit' and self._rendered_status=='aktif' and self.db.kargo_kategorisi(order)=='acik_adres':
            fee=order.get('kargo_ucreti')
            self.body_lay.addWidget(text(f"Açık adres · Kargo gideri: {float(fee):,.2f} TL" if fee is not None else 'Açık adres · Kargo gideri henüz girilmedi','OrderShippingCost'))
        if self.mode != 'edit':
            if order.get('order_note') or (pending_notice(order) and initial_note_notice(order)):
                self._build_note_panel(order)
            if pending_notice(order):
                # Initial notes use an inline, revision-bound checkbox. Other
                # changes retain the existing complete review of every diff.
                if not initial_note_notice(order):
                    warning=button('⚠ Siparişle ilgili güncelleme var · incele','OrderNoticeInline')
                    def read_notice():
                        from siparis_uyari_ui import OrderNoticeDialog
                        current=self.current()
                        if current and pending_notice(current):
                            dialog=OrderNoticeDialog(self.db,self.covers,current,self,open_detail=True)
                            accepted=dialog.exec()==QDialog.DialogCode.Accepted
                            dialog.deleteLater()
                            if not accepted:return
                        QTimer.singleShot(0,self._after_inline_notice)
                    warning.clicked.connect(read_notice)
                    self.body_lay.addWidget(warning)
                self.body_lay.addStretch()
                return
        if self.mode != 'edit':
            active_track=self._rendered_status=='aktif'
            factory=print_filter_buttons if active_track else print_filter_combo
            self.print_filter = factory(self.db,self,'detail_print_kind')
            self._print_kind = self.print_filter.currentData() or 'all'
            self.print_filter.currentIndexChanged.connect(self._print_filter_changed)
            if not active_track:
                self.body_lay.addWidget(self.print_filter,0,Qt.AlignmentFlag.AlignLeft)
        if self.mode == 'edit':
            self.build_edit()
        elif self.db.siparis_durumu(order) == 'tamamlandi':
            self.build_archive()
        elif self.db.siparis_durumu(order) == 'havuz':
            self.build_pool_overview()
        else:
            self.build_track()

    def _after_inline_notice(self):
        self.build_ui()
        self.on_updated()

    def _build_note_panel(self,order):
        expected=revision(order)
        pending=pending_notice(order)
        note=str(order.get('order_note') or '')
        key=(expected,note,pending)
        if self._note_open_key!=key:
            self._note_open_key=key
            self._note_expanded=pending or not expected
        panel=QFrame()
        panel.setObjectName('TrackNotePanel')
        self.note_panel=panel
        col=QVBoxLayout(panel)
        col.setContentsMargins(5,2,5,3);col.setSpacing(2)
        row=QHBoxLayout();row.setSpacing(5)
        self.note_toggle=button('▾ Sipariş notu' if self._note_expanded else '▸ Sipariş notu','TrackNoteToggle')
        self.note_toggle.setEnabled(not pending)
        row.addWidget(self.note_toggle,1)
        if pending and initial_note_notice(order):
            self.note_approve=QCheckBox('Okudum · Onayla')
            self.note_approve.setObjectName('TrackNoteApprove')
            def approve(checked):
                if not checked:return
                current=self.current()
                try:
                    if not current or revision(current)!=expected or str(current.get('order_note') or '')!=note:
                        raise ValueError('Sipariş değişti. Güncel notu yeniden okuyun.')
                    self.db.queue_notice_ack(current,expected)
                except Exception as exc:
                    self.note_approve.blockSignals(True)
                    self.note_approve.setChecked(False)
                    self.note_approve.blockSignals(False)
                    error(self,exc)
                    return
                self.note_approve.setEnabled(False)
                QTimer.singleShot(0,self._after_inline_notice)
            self.note_approve.toggled.connect(approve)
            row.addWidget(self.note_approve)
        elif not pending and expected:
            row.addWidget(text('✓ Onaylandı','Muted'))
        col.addLayout(row)
        self.note_text=QPlainTextEdit(note)
        self.note_text.setReadOnly(True)
        self.note_text.setFixedHeight(54)
        self.note_text.setObjectName('TrackNoteText')
        self.note_text.setStyleSheet('font-size:13px;font-weight:750;background:#fff0cc;color:#754900;padding:3px;border-radius:5px;')
        col.addWidget(self.note_text)
        self.note_text.setVisible(self._note_expanded)
        def toggle():
            if pending:return
            self._note_expanded=not self._note_expanded
            self.note_text.setVisible(self._note_expanded)
            self.note_toggle.setText(('▾' if self._note_expanded else '▸')+' Sipariş notu')
        self.note_toggle.clicked.connect(toggle)
        self.body_lay.addWidget(panel)

    def _print_filter_changed(self,*_):
        self._print_kind = self.print_filter.currentData() or 'all'
        if self.track_scroll is not None:
            for check in self.code_checks.values():
                check.blockSignals(True)
                check.setChecked(False)
                check.blockSignals(False)
            for code,card in self.track_cards_by_code.items():
                if card.property('trackSelected'):
                    card.setProperty('trackSelected',False)
                    card.style().unpolish(card);card.style().polish(card);card.update()
            self.refresh_progress_labels()
        else:
            self.build_ui()

    def _filtered_groups(self, order):
        return [g for group in self.db.siparis_gruplari(order)
                if (g:=filtered_group(group,self._print_kind))['adet']>0]

    def _variant_matches(self, item):
        return print_matches(item,self._print_kind,self._pending_mode)

    def _selected_variants(self):
        order=self.current() or {}
        return {(str(item.get('kod')),str(item.get('tur','SB')).upper())
                for item in order.get('kitaplar',[])
                if str(item.get('kod')) in self.code_checks
                and self.code_checks[str(item.get('kod'))].isChecked()
                and self._variant_matches(item)}

    def build_pool_overview(self):
        """Havuzdaki kitapları baskı işlemleri olmadan grup grup göster."""
        order = self.current()
        summary = self.db.siparis_ozeti(order)
        self.header_summary.setText(
            f"{summary['adet']} kitap · {summary['sayfa']:,} sayfa · SB {summary['sb']} / RNK {summary['rnk']}")
        heading = text('SİPARİŞ HAVUZU · KİTAP LİSTESİ', 'OrderEditSection')
        self.body_lay.addWidget(heading)
        groups = {}
        for entry in self._filtered_groups(order):
            group_name = str(entry.get('kitap_grubu') or 'Diğer')
            groups.setdefault(group_name, []).append(entry)
        view = QWidget(); outer = QVBoxLayout(view)
        outer.setContentsMargins(2,2,7,8); outer.setSpacing(12)
        for group_name, books in groups.items():
            group_frame=QFrame();group_frame.setObjectName('PoolOverviewGroup')
            group_lay=QVBoxLayout(group_frame)
            group_lay.setContentsMargins(12,10,12,12);group_lay.setSpacing(9)
            total = sum(int(b.get('adet',0)) for b in books)
            group_lay.addWidget(text(f'{group_name}   ·   {len(books)} çeşit / {total} kitap','PoolOverviewHeading'))
            grid=QGridLayout();grid.setSpacing(9)
            for idx,entry in enumerate(books):
                code=str(entry['kod'])
                book=entry['kitap']
                card=QFrame();card.setObjectName('PoolOverviewBook')
                lay=QHBoxLayout(card);lay.setContentsMargins(8,7,8,7);lay.setSpacing(9)
                lay.addWidget(cover_label(book,self.covers,75,107))
                info=QVBoxLayout();info.setSpacing(5)
                title=text(entry['isim'],'TrackBookName',wrap=True)
                info.addWidget(title)
                info.addWidget(text(f"{entry['kod_etiketi']} · {entry.get('sayfa_birim',0)} sayfa",'Muted'))
                for kind,label in (('sb','⚫ SİYAH-BEYAZ'),('rnk','🎨 RENKLİ')):
                    if entry.get(kind):info.addWidget(text(f'{label} · {entry[kind]} adet','TrackVariantTitleSB' if kind=='sb' else 'TrackVariantTitleRNK'))
                info.addStretch()
                lay.addLayout(info,1)
                if self._can_compile():
                    compile_book = button('▣ Derle', 'PdfAction')
                    compile_book.setToolTip('Yalnız bu kitabı ZIP olarak hazırla')
                    compile_book.clicked.connect(lambda checked=False,c=code:self.compile_order([c]))
                    lay.addWidget(compile_book)
                grid.addWidget(card,idx//3,idx%3)
            group_lay.addLayout(grid)
            outer.addWidget(group_frame)
        if not groups:
            outer.addWidget(text('Siparişte henüz kitap bulunmuyor.','Muted'))
        outer.addStretch()
        area=scrollable(view)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body_lay.addWidget(area,1)

    def build_archive(self):
        """Tamamlanan siparişi değiştirilemeyen okunabilir arşiv olarak göster."""
        order = self.current()
        overview = self.db.siparis_ozeti(order)
        date_value = str(order.get('tamamlanma_tarihi') or order.get('tarih') or '')
        bar = QFrame(); bar.setObjectName('OrderArchiveHeader')
        line = QHBoxLayout(bar)
        line.setContentsMargins(12,8,12,8)
        line.addWidget(text('↩ İade edilen sipariş' if order.get('iade_tarihi') else '✓ Tamamlanan sipariş arşivi', 'Title'))
        line.addStretch()
        line.addWidget(text(f"Tarih: {date_value[:16].replace('T',' ')}   ·   {overview['adet']} kitap   ·   {overview['sayfa']:,} sayfa", 'Muted'))
        self.body_lay.addWidget(bar)
        category=self.db.kargo_kategorisi(order)
        if category in ('telafi','acik_adres'):
            group = 'Telafi siparişi' if category == 'telafi' else 'Açık adres siparişi'
            fee=order.get('kargo_ucreti')
            self.body_lay.addWidget(text(f"{group} · Kargo gideri: {float(fee):,.2f} TL" if fee is not None else f'{group} · Kargo gideri henüz girilmedi','OrderShippingCost'))
        content = QWidget(); grid = QGridLayout(content)
        grid.setContentsMargins(4,4,6,8)
        grid.setHorizontalSpacing(10); grid.setVerticalSpacing(10)
        groups = self._filtered_groups(order)
        for i, group in enumerate(groups):
            code = str(group['kod'])
            book = group['kitap']
            card = QFrame(); card.setObjectName('OrderArchiveCard')
            row = QHBoxLayout(card); row.setContentsMargins(9,8,9,8); row.setSpacing(10)
            set_boxed_card_style(card,group,True)
            thumb=ProgressCover(book,self.covers,group,86,121,active=True,show_partial=False)
            thumb.allow_cover_hover=False
            row.addWidget(thumb)
            info = QVBoxLayout(); info.setSpacing(4)
            name = text(group['isim'],'TrackBookName',wrap=True)
            info.addWidget(name)
            info.addWidget(text(f"{group['kod_etiketi']} · {group['sayfa_birim']} sayfa",'Muted'))
            for kind,label in (('sb','⚫ SİYAH-BEYAZ'),('rnk','🎨 RENKLİ')):
                if group.get(kind):info.addWidget(text(f'{label} · {group[kind]} adet','TrackVariantTitleSB' if kind=='sb' else 'TrackVariantTitleRNK'))
            info.addWidget(text(f"{group.get('adet',0)} kitap · {group.get('sayfa',group.get('adet',0)*group.get('sayfa_birim',0))} sayfa",'Muted'))
            info.addStretch()
            row.addLayout(info,1)
            if self._can_compile():
                compile_book = button('▣ Derle', 'PdfAction')
                compile_book.setToolTip('Yalnız bu kitabı ZIP olarak hazırla')
                compile_book.clicked.connect(lambda checked=False,c=code:self.compile_order([c]))
                row.addWidget(compile_book)
            grid.addWidget(card,i//3,i%3)
        grid.setColumnStretch(0,1);grid.setColumnStretch(1,1);grid.setColumnStretch(2,1)
        self.body_lay.addWidget(scrollable(content),1)

    def _find_variant(self, code, kind):
        order = self.current()
        if not order:
            return None
        return next((i for i in order.get('kitaplar', [])
                     if str(i.get('kod')) == str(code)
                     and str(i.get('tur', 'SB')).upper() == kind), None)

    def step_progress(self, code, kind, field, delta):
        """Tek tıklamayla kayıt, ardından sadece ilgili etiket/kapakların yenilenmesi."""
        order = self.current()
        if not order or self.db.siparis_durumu(order) != 'aktif':
            return
        item = self._find_variant(code, kind)
        if item is None:
            return
        try:
            ready, boxed = sonraki_ilerleme(
                item['adet'], item.get('hazir', 0), item.get('koli', 0), field, delta
            )
            if (ready, boxed) == (int(item.get('hazir', 0)), int(item.get('koli', 0))):
                return
            self.db.siparis_ilerleme_degistir(order, code, kind, ready, boxed)
        except Exception as exc:
            return error(self, exc)
        self._recent_code = str(code)
        self._update_card_styles()
        self.refresh_progress_labels()
        self._parent_refresh_timer.start()

    def refresh_progress_labels(self):
        """Kaydırmayı ve kitap seçimlerini sıfırlamadan sayaçları güncelle."""
        order = self.current()
        if not order:
            return
        active = self.db.siparis_durumu(order) == 'aktif'
        variants = {(str(item.get('kod')),str(item.get('tur','SB')).upper()):item for item in order.get('kitaplar',[])}
        for (code, kind), controls in self.track_variant_widgets.items():
            item = variants.get((code,kind))
            if not item:
                continue
            amount = int(item['adet'])
            ready = int(item.get('hazir', 0))
            boxed = int(item.get('koli', 0))
            controls['hazir'].setText(f'{ready}/{amount}')
            controls['koli'].setText(f'{boxed}/{amount}')
            controls['hazir_pills'].set_progress(ready,amount)
            controls['koli_pills'].set_progress(boxed,amount)
            for (field, delta), enabled in buton_durumlari(amount, ready, boxed, active).items():
                controls['buttons'][(field, delta)].setEnabled(enabled)
        groups = {str(g['kod']): filtered_group(g,self._print_kind) for g in self.db.siparis_gruplari(order)}
        for code, cover in self.track_covers.items():
            if code in groups:
                cover.set_progress(groups[code], active=active)
                card=self.track_cards_by_code.get(code)
                if card is not None:
                    set_boxed_card_style(card,groups[code],active)
        summary = self.db.siparis_ozeti(order)
        if self.header_summary:
            self.header_summary.setText(
                f"SB {summary['sb']} · RNK {summary['rnk']} · "
                f"Hazır {summary['hazir']}/{summary['adet']} · Koli {summary['koli']}/{summary['adet']}"
            )
        # A card may become fully prepared immediately after a bulk or single
        # item update. Hide it without rebuilding the card or resetting selection.
        if getattr(self,'track_scroll',None) is not None:
            self.reflow_track()

    def build_track(self):
        order = self.current()
        status = self.db.siparis_durumu(order)
        summary = self.db.siparis_ozeti(order)

        toolbar = QFrame()
        toolbar.setObjectName('TrackActionToolbar')
        toolbar_lay = QVBoxLayout(toolbar)
        toolbar_lay.setContentsMargins(5, 3, 5, 3)
        toolbar_lay.setSpacing(3)
        toolbar.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Fixed)
        # Compact controls share a single row on wide windows; narrower
        # windows wrap without clipping or hiding any actions.
        self.track_toolbar = toolbar
        self._bulk_row_widgets=[]
        self._bulk_action_rows=[]
        for index in range(6):
            row_box=QWidget()
            row_box.setObjectName('TrackActionsRow')
            row_box.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            row_box.setFixedHeight(40)
            row_layout=QHBoxLayout(row_box)
            row_layout.setContentsMargins(0,0,0,0)
            row_layout.setSpacing(7)
            self._bulk_row_widgets.append(row_box)
            self._bulk_action_rows.append(row_layout)
            toolbar_lay.addWidget(row_box)
            row_box.setVisible(index==0)

        self.select_all = button('☐  Hepsini seç', 'TrackSelectAllToggle')
        self.select_all.setCheckable(True)
        self.select_all.setFixedHeight(28)
        self.select_all.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Fixed)
        self.select_all.setAccessibleName('Hepsini seç')
        self.select_all.setToolTip('Görünen kitapları toplu işlem için seç veya seçimi kaldır')
        self.select_all.toggled.connect(self.select_everything)
        # One pillbox split into two independent-looking, mutually exclusive
        # filters; no additional top-level toolbar item or width inflation.
        self.pending_filters = QFrame()
        self.pending_filters.setObjectName('TrackPendingFilters')
        self.pending_filters.setFixedHeight(30)
        pending_row = QHBoxLayout(self.pending_filters)
        pending_row.setContentsMargins(0, 0, 0, 0)
        pending_row.setSpacing(0)
        self.only_unprepared = button('◯  Hazır değil', 'TrackUnpreparedToggle')
        self.only_unprepared.setProperty('pendingStage', 'hazir')
        self.only_unprepared.setCheckable(True)
        self.only_unprepared.setFixedHeight(28)
        self.only_unprepared.setToolTip('Henüz hazırlanması tamamlanmayan kitaplar')
        self.only_unprepared.toggled.connect(self.toggle_unprepared)
        self.only_unboxed = button('◯  Koli bekliyor', 'TrackUnboxedToggle')
        self.only_unboxed.setProperty('pendingStage', 'koli')
        self.only_unboxed.setCheckable(True)
        self.only_unboxed.setFixedHeight(28)
        self.only_unboxed.setToolTip('Henüz tamamı kolilenmeyen kitaplar')
        self.only_unboxed.toggled.connect(self.toggle_unboxed)
        pending_row.addWidget(self.only_unprepared, 1)
        pending_row.addWidget(self.only_unboxed, 1)
        self.only_unprepared.blockSignals(True)
        self.only_unboxed.blockSignals(True)
        self.only_unprepared.setChecked(self._pending_mode=='hazir')
        self.only_unboxed.setChecked(self._pending_mode=='koli')
        self.only_unprepared.blockSignals(False)
        self.only_unboxed.blockSignals(False)
        self.only_unprepared.setText(('●' if self._pending_mode=='hazir' else '◯')+'  Hazır değil')
        self.only_unboxed.setText(('●' if self._pending_mode=='koli' else '◯')+'  Koli bekliyor')

        segments = []
        self.stage_actions = {}
        for title, positive, operation, role in (
            ('Hazırlama', 'Hazırla', 'hazir', 'TrackActionReady'),
            ('Kolileme', 'Kolile', 'koli', 'TrackActionBoxed'),
        ):
            segment = QFrame()
            segment.setObjectName(role)
            segment.setAccessibleName(title)
            segment_row = QHBoxLayout(segment)
            segment_row.setContentsMargins(5, 2, 5, 2)
            segment_row.setSpacing(5)
            plus = button(('①  ' if operation == 'hazir' else '②  ') + positive, 'TrackBulkPositive')
            plus.setAccessibleName(f'Seçilen kitapları {positive.lower()}')
            plus.clicked.connect(lambda checked=False,target=operation:self.bulk(target))
            minus = button('Geri al', 'TrackBulkNegative')
            minus.setAccessibleName(f'Seçilen kitapların {title.lower()} işlemini geri al')
            minus.setToolTip(f'Seçili kitaplarda {title.lower()} durumunu sıfırla')
            minus.clicked.connect(lambda checked=False,target=operation:self.bulk_clear(target))
            self.stage_actions[operation] = (plus, minus)
            segment_row.addWidget(plus, 3)
            segment_row.addWidget(minus, 2)
            segments.append(segment)
        pdf_actions = QWidget()
        pdf_actions_row = QHBoxLayout(pdf_actions)
        pdf_actions_row.setContentsMargins(0, 0, 0, 0)
        pdf_actions_row.setSpacing(4)
        pdf_bulk = button('▣  PDF Aç', 'PdfAction')
        pdf_bulk.setFixedHeight(28)
        pdf_bulk.setToolTip('Seçili kitapların yerel PDF dosyalarını açar')
        pdf_bulk.clicked.connect(self.open_selected_pdfs)
        pdf_actions_row.addWidget(pdf_bulk, 1)
        if self._can_compile():
            compile_selected = button('▣  Derle', 'PdfAction')
            compile_selected.setFixedHeight(28)
            compile_selected.setToolTip('Seçili kitapların orijinal PDF dosyalarını baskı talimatıyla tek ZIP yap')
            compile_selected.clicked.connect(self.compile_selected_order)
            pdf_actions_row.addWidget(compile_selected, 1)
        self.print_filter.buttons['SB'].setText('SB')
        self.print_filter.buttons['RNK'].setText('RNK')
        self._bulk_widgets = [self.select_all, *segments, self.print_filter, self.pending_filters, pdf_actions]
        # Keep theme colors and focus cues. A lower edge recedes on press.
        compact_rule = """
            QPushButton {min-height:26px; max-height:26px; margin:0;
                         padding:0 9px; font-size:13px; font-weight:750; border-radius:8px;}
            QPushButton#TrackBulkPositive, QPushButton#TrackBulkNegative,
            QPushButton#TrackSelectAllToggle, QPushButton#PdfAction {
                border-bottom:3px solid rgba(0,0,0,95); border-top:1px solid rgba(255,255,255,90);}
            QPushButton:pressed {border-bottom:1px solid rgba(0,0,0,80); padding-top:2px;}
            QPushButton:focus {border:2px solid #559de0;}
        """
        for control in self._bulk_widgets:
            control.setParent(toolbar)
            buttons = [control] if isinstance(control,QPushButton) else control.findChildren(QPushButton)
            for action in buttons:
                action.setStyleSheet(compact_rule)
                action.ensurePolished()
                sample = '☐ Hepsini seç' if action is self.select_all else action.text()
                span = action.fontMetrics().horizontalAdvance(sample) + 6
                action.setStyleSheet(compact_rule + f'QPushButton {{min-width:{span}px;}}')
                action.ensurePolished()
            if control in (self.pending_filters,*segments):
                control.setStyleSheet('QFrame {min-height:35px;max-height:35px;border-radius:16px;padding:0;margin:0;}')
            control.ensurePolished()
            if control.layout():
                control.layout().activate()
        self.select_all.setMinimumWidth(max(self.select_all.minimumWidth(),
            self.select_all.fontMetrics().horizontalAdvance('✓ 9999 seçili') + 30))
        self.body_lay.addWidget(toolbar)

        self.code_checks = {}
        self.track_variant_widgets = {}
        self.track_covers = {}
        self.track_cards_by_code = {}
        self.track_body = QWidget()
        self.track_body.setObjectName('TrackGridBody')
        self.track_grid = QVBoxLayout(self.track_body)
        self.track_grid.setContentsMargins(0, 0, 0, 0)
        self.track_grid.setSpacing(0)
        self.track_inner = QWidget()
        self.track_cards_grid = QGridLayout(self.track_inner)
        self.track_cards_grid.setContentsMargins(4, 4, 5, 8)
        self.track_cards_grid.setHorizontalSpacing(10)
        self.track_cards_grid.setVerticalSpacing(10)
        self.track_cards_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.track_grid.addWidget(self.track_inner, 0, Qt.AlignmentFlag.AlignTop)
        self.track_grid.addStretch(1)
        self._track_cards = []
        self._build_variants={(str(i.get('kod')),str(i.get('tur','SB')).upper()):i for i in order.get('kitaplar',[])}
        for group in self.db.siparis_gruplari(order):
            card = self.make_track_card(group, status)
            self._track_cards.append(card)
        self._filter_empty_label = text('Bu filtreye uygun kitap bulunmuyor. Tümünü görmek için filtreyi kapatın.', 'TrackFilterEmpty')
        self._filter_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._filter_empty_label.setMinimumHeight(96)
        self._filter_empty_label.setVisible(False)
        if not self._track_cards:
            self._filter_empty_label.setText('Bu siparişte kitap yok.')
        self.track_scroll = scrollable(self.track_body)
        self.track_scroll.setObjectName('TrackScroll')
        self.track_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body_lay.addWidget(self.track_scroll, 1)
        self._track_columns = None
        self._track_layout_signature = None
        self._bulk_toolbar_layout_mode = None
        self.refresh_progress_labels()
        self._layout_bulk_toolbar()
        self._track_layout_timer.start(0)

    def make_track_card(self, group, status):
        """Solda daha büyük kapak/bilgi, sağda SB/RNK/PDF işlemleri."""
        code = str(group['kod'])
        book = group['kitap']
        card = QFrame()
        card.setObjectName('TrackBookCard')
        card.setMinimumWidth(356)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        card.setProperty('trackRecent', code == self._recent_code)
        set_boxed_card_style(card, group, status in ('aktif','tamamlandi'))
        self.track_cards_by_code[code] = card
        root = QHBoxLayout(card)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # Birinci bölüm: kitap kapağı ve hemen altındaki tanımlayıcı bilgiler.
        cover_zone = QWidget()
        cover_zone.setObjectName('TrackCoverZone')
        cover_zone.setFixedWidth(140)
        cover_layout = QVBoxLayout(cover_zone)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        cover_layout.setSpacing(4)
        cover = ProgressCover(book, self.covers, group, 125, 178,
                              active=status in ('aktif', 'tamamlandi'))
        self.track_covers[code] = cover
        cover_layout.addWidget(cover, 0, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        name = QLabel(group['isim'])
        name.setObjectName('TrackBookName')
        name.setWordWrap(True)
        name.setMaximumHeight(41)
        name.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        name.setToolTip(group['isim'])
        cover_layout.addWidget(name)
        details = QLabel(f"{group['kod_etiketi']} · {group['sayfa_birim']} sayfa")
        details.setObjectName('TrackBookInfo')
        details.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        cover_layout.addWidget(details)
        subgroup = QLabel(str(group.get('kitap_grubu', '')))
        subgroup.setObjectName('TrackBookInfo')
        subgroup.setWordWrap(True)
        subgroup.setMaximumHeight(30)
        subgroup.setToolTip(str(group.get('kitap_grubu', '')))
        subgroup.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        cover_layout.addWidget(subgroup)
        cover_layout.addStretch()
        root.addWidget(cover_zone)
        root.addWidget(self.make_track_divider())

        # İkinci bölüm: seçim + kod ve mevcut baskı varyantları.
        control_zone = QWidget()
        control_zone.setObjectName('TrackControlZone')
        controls = QVBoxLayout(control_zone)
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(6)
        top = QHBoxLayout()
        top.setSpacing(6)
        pick = QCheckBox()
        pick.setAccessibleName(f'Kitap {code} toplu işlem seçimi')
        pick.setToolTip('Bu kitabı toplu işlem veya PDF açmak için seç')
        self.code_checks[code] = pick
        pick.toggled.connect(lambda checked,c=code:self._set_track_selected(c,checked))
        top.addWidget(pick)
        top.addWidget(text(f'#{code}', 'TrackCode'))
        top.addStretch()
        top.addWidget(text('BASKI KONTROLÜ', 'TrackControlsCaption'))
        controls.addLayout(top)
        for kind in ('SB', 'RNK'):
            item = self._build_variants.get((code,kind))
            if item:
                controls.addWidget(self.variant_panel(code, kind, item, status))
        pdf = button('▣  PDF Aç', 'TrackPdfButton')
        pdf.setToolTip(f'#{code} numaralı kitabın PDF dosyasını aç')
        pdf.clicked.connect(lambda checked=False,c=code:self.open_pdfs([c]))
        controls.addWidget(pdf)
        if self._can_compile():
            compile_book = button('▣  Derle', 'TrackPdfButton')
            compile_book.setToolTip('Yalnız bu kitabın orijinal PDF dosyasını ZIP olarak Masaüstüne kaydet')
            compile_book.clicked.connect(lambda checked=False,c=code:self.compile_order([c]))
            controls.addWidget(compile_book)
        controls.addStretch()
        root.addWidget(control_zone, 1)
        return card

    def _set_track_selected(self, code, selected):
        card = self.track_cards_by_code.get(str(code))
        if card is not None:
            card.setProperty('trackSelected', bool(selected))
            card.style().unpolish(card)
            card.style().polish(card)
            card.update()
        self._sync_select_all()

    def _update_card_styles(self):
        for code, card in self.track_cards_by_code.items():
            if card.property('trackRecent') == (code == self._recent_code):continue
            card.setProperty('trackRecent', code == self._recent_code)
            card.style().unpolish(card)
            card.style().polish(card)
            card.update()

    @staticmethod
    def make_track_divider():
        divider = QFrame()
        divider.setObjectName('TrackZoneDivider')
        divider.setFrameShape(QFrame.Shape.NoFrame)
        divider.setFixedWidth(1)
        return divider

    def _refresh_track_layout(self):
        if self.track_scroll is not None:
            self._layout_bulk_toolbar()
            self.reflow_track()

    def _layout_bulk_toolbar(self):
        if not getattr(self,'_bulk_action_rows',None) or self.track_scroll is None:
            return
        # Pack whole control groups by measured size hints, with as many
        # rows as the current width needs. Never shrink labels to fit.
        controls=self._bulk_widgets
        available=max(1,self.body.width()-14)
        groups=[[]]
        used=0
        widths = [max(c.minimumWidth(), c.minimumSizeHint().width(), c.sizeHint().width()) for c in controls]
        wrap = sum(widths) + 7*(len(widths)-1) > available
        for control, width in zip(controls, widths):
            if groups[-1] and (used+7+width>available or (wrap and control is self.print_filter)):
                groups.append([])
                used=0
            used+=width+(7 if groups[-1] else 0)
            groups[-1].append(control)
        signature=tuple(len(group) for group in groups)
        if self._bulk_toolbar_layout_mode==signature:return
        self._bulk_toolbar_layout_mode=signature
        for layout in self._bulk_action_rows:
            while layout.count():layout.takeAt(0)
        for index,group in enumerate(groups):
            for control in group:
                self._bulk_action_rows[index].addWidget(control,0 if control is self.select_all else 1,Qt.AlignmentFlag.AlignVCenter)
                control.show()
            self._bulk_action_rows[index].addStretch(0)
        for index,row in enumerate(self._bulk_row_widgets):
            row.setVisible(index<len(groups))
        margins=self.track_toolbar.layout().contentsMargins()
        self.track_toolbar.setFixedHeight(margins.top()+margins.bottom()+2+40*len(groups)+3*(len(groups)-1))

    def _needs_preparation(self, code):
        order=self.current()
        if not order:return False
        return any(
            str(item.get('kod'))==str(code) and
            int(item.get('adet',0))>int(item.get('hazir',0))
            for item in order.get('kitaplar',[])
        )

    def _needs_boxing(self, code):
        order = self.current()
        if not order:
            return False
        return any(
            str(item.get('kod')) == str(code)
            and int(item.get('adet', 0)) > int(item.get('koli', 0))
            for item in order.get('kitaplar', [])
        )

    def toggle_unprepared(self, enabled):
        if enabled and self.only_unboxed.isChecked():
            self.only_unboxed.blockSignals(True)
            self.only_unboxed.setChecked(False)
            self.only_unboxed.blockSignals(False)
            self.only_unboxed.setText('◯  Koli bekliyor')
        self.select_everything(False)
        self._pending_mode = 'hazir' if enabled else ('koli' if self.only_unboxed.isChecked() else None)
        self.only_unprepared.setText(
            '●  Hazır değil' if enabled else '◯  Hazır değil')
        self.reflow_track()

    def toggle_unboxed(self, enabled):
        if enabled and self.only_unprepared.isChecked():
            self.only_unprepared.blockSignals(True)
            self.only_unprepared.setChecked(False)
            self.only_unprepared.blockSignals(False)
            self.only_unprepared.setText('◯  Hazır değil')
        self.select_everything(False)
        self._pending_mode = 'koli' if enabled else ('hazir' if self.only_unprepared.isChecked() else None)
        self.only_unboxed.setText(
            '●  Koli bekliyor' if enabled else '◯  Koli bekliyor')
        self.reflow_track()

    def _visible_track_codes(self):
        matched={str(i.get('kod')) for i in (self.current() or {}).get('kitaplar',[])
                 if self._variant_matches(i)}
        return tuple(c for c in self.track_cards_by_code if c in matched)

    def _sync_select_all(self):
        if not getattr(self,'select_all',None) or not getattr(self,'code_checks',None):
            return
        visible=self._visible_track_codes()
        all_selected=bool(visible) and all(self.code_checks[c].isChecked() for c in visible)
        self.select_all.blockSignals(True)
        self.select_all.setChecked(all_selected)
        count = sum(self.code_checks[c].isChecked() for c in visible)
        self.select_all.setText(f'✓ {count} seçili' if all_selected else
                                f'{count}/{len(visible)} seçili' if count else '☐ Hepsini seç')
        self.select_all.setAccessibleName(f'Hepsini seç · {count} / {len(visible)} kitap seçili')
        self.select_all.setEnabled(bool(visible))
        self.select_all.blockSignals(False)
        order = self.current()
        active = bool(order and self.db.siparis_durumu(order) == 'aktif' and not pending_notice(order))
        chosen = [item for item in (order or {}).get('kitaplar', [])
                  if self._variant_matches(item) and str(item['kod']) in self.code_checks
                  and self.code_checks[str(item['kod'])].isChecked()]
        ready = all(int(row.get('hazir',0)) == int(row['adet']) for row in chosen)
        for stage, (advance, undo) in self.stage_actions.items():
            remaining = sum(int(row['adet']) - int(row.get(stage,0)) for row in chosen)
            allowed = stage == 'hazir' or ready
            advance.setEnabled(active and allowed and remaining > 0)
            undo.setEnabled(active and any(int(row.get(stage,0)) > 0 for row in chosen))
            advance.setToolTip('Önce kitap seçin' if not chosen else
                               'Önce seçilen tüm kitapları hazırlayın' if not allowed else
                               f'{remaining} adet kaldı')

    def reflow_track(self):
        if not self.track_scroll or not hasattr(self,'track_cards_grid'):
            return
        width=self.track_scroll.viewport().width()
        # Include margins, borders, translated labels and multi-digit counters.
        minimum = max((max(370, card.minimumSizeHint().width()) for card in self._track_cards), default=370)
        cols = min(4, max(1, (width-2)//(minimum+10)))
        visible_codes=self._visible_track_codes()
        matched={(str(i.get('kod')),str(i.get('tur','SB')).upper()) for i in (self.current() or {}).get('kitaplar',[]) if self._variant_matches(i)}
        for key,entry in self.track_variant_widgets.items():
            entry['frame'].setVisible(key in matched)
        signature=(cols,visible_codes,self._print_kind,self._pending_mode)
        if signature==self._track_layout_signature:
            self._sync_select_all()
            return
        self._track_layout_signature=signature
        self._track_columns=cols
        # A hidden selected card must never accidentally be included in a
        # subsequent bulk command or PDF operation.
        hidden=set(self.track_cards_by_code)-set(visible_codes)
        for code in hidden:
            check=self.code_checks[code]
            if check.isChecked():
                check.blockSignals(True);check.setChecked(False);check.blockSignals(False)
                card=self.track_cards_by_code[code]
                card.setProperty('trackSelected',False)
                card.style().unpolish(card);card.style().polish(card);card.update()
        while self.track_cards_grid.count():
            self.track_cards_grid.takeAt(0)
        for code,card in self.track_cards_by_code.items():
            card.setVisible(code in visible_codes)
        for index, code in enumerate(visible_codes):
            self.track_cards_grid.addWidget(
                self.track_cards_by_code[code], index//cols,index%cols)
        if not visible_codes:
            self._filter_empty_label.setVisible(True)
            self.track_cards_grid.addWidget(self._filter_empty_label,0,0,1,cols)
        else:
            self._filter_empty_label.hide()
        for col in range(4):
            self.track_cards_grid.setColumnStretch(col,1 if col<cols else 0)
        self._sync_select_all()

    def variant_panel(self, code, kind, item, status):
        """Kompakt SB/RNK paneli: satırlar yatay, kontroller net ve kapakla hizalı."""
        amount = int(item['adet'])
        ready = int(item.get('hazir', 0))
        boxed = int(item.get('koli', 0))
        frame = QFrame()
        frame.setObjectName('TrackVariantSB' if kind == 'SB' else 'TrackVariantRNK')
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(6, 5, 6, 5)
        layout.setSpacing(4)
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(4)
        heading=text('⚫ SİYAH-BEYAZ' if kind=='SB' else '🎨 RENKLİ', 'TrackVariantTitleSB' if kind=='SB' else 'TrackVariantTitleRNK',wrap=True)
        header.addWidget(heading,1)
        header.addWidget(text(f'{amount} ad.', 'TrackVariantAmount'))
        layout.addLayout(header)

        entry = {'buttons': {}, 'frame':frame}
        for label, field, count in (('Hazır', 'hazir', ready), ('Koli', 'koli', boxed)):
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(4)
            tag = text(label, 'TrackStepLabel')
            tag.setProperty('stepStage', field)
            tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tag.setMinimumWidth(max(44, tag.fontMetrics().horizontalAdvance(label)+6))
            row.addWidget(tag)
            count_label = text(f'{count}/{amount}', 'TrackStepCount')
            count_label.setProperty('stepStage', field)
            count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            count_label.setMinimumWidth(max(40, count_label.fontMetrics().horizontalAdvance(f'{amount}/{amount}')+10))
            row.addWidget(count_label)
            pills=TrackProgressPills(field,count,amount,frame)
            entry[field+'_pills']=pills
            row.addWidget(pills,1)
            minus = button('−', 'TrackStep')
            minus.setFixedSize(24, 24)
            minus.setToolTip(f'{kind} · ' + ('Hazır' if field == 'hazir' else 'Koli') + ' azalt')
            minus.clicked.connect(lambda checked=False, c=code, k=kind, f=field:
                                  self.step_progress(c, k, f, -1))
            entry['buttons'][(field, -1)] = minus
            row.addWidget(minus)
            plus = button('+', 'TrackStep')
            plus.setFixedSize(24, 24)
            plus.setToolTip(f'{kind} · ' + ('Hazır' if field == 'hazir' else 'Koli') + ' artır' + (' (önce hazırlanmalı)' if field == 'koli' else ''))
            plus.clicked.connect(lambda checked=False, c=code, k=kind, f=field:
                                 self.step_progress(c, k, f, 1))
            entry['buttons'][(field, 1)] = plus
            row.addWidget(plus)
            for step in (minus, plus):
                step.setProperty('stepStage', field)
                step.setFixedSize(28, 28)
                step.setAccessibleName(step.toolTip())
                step.setStyleSheet("QPushButton {min-width:24px; max-width:24px; min-height:24px; max-height:24px; border-radius:8px; border-bottom:3px solid rgba(0,0,0,95);"
                                   "padding:0; font-weight:800;} QPushButton:pressed {padding-top:2px;border-bottom:0;}")
            layout.addLayout(row)
            entry[field] = count_label
        self.track_variant_widgets[(code, kind)] = entry
        for (field, delta), enabled in buton_durumlari(amount, ready, boxed, status == 'aktif').items():
            entry['buttons'][(field, delta)].setEnabled(enabled)
        return frame

    def choose_pdf_folder(self):
        source = str(self.pdfs.folder or Path.home())
        path = QFileDialog.getExistingDirectory(self, 'Kitap PDF klasörünü seç', source)
        if not path:
            return False
        try:
            self.pdfs.set_folder(path)
        except Exception as exc:
            error(self, exc)
            return False
        QMessageBox.information(self, 'PDF klasörü', f'PDF dosyaları bu klasörde aranacak:\n{path}')
        return True

    def _can_compile(self):
        # The edition is assigned by the actual desktop entry point.
        return bool(getattr(self.db, 'owner_admin_request', None))

    def compile_selected_order(self):
        if not self._can_compile():
            return error(self, 'Sipariş derleme yalnız Yönetici uygulamasında kullanılabilir.')
        codes = [code for code, checkbox in self.code_checks.items()
                 if checkbox.isChecked()]
        if not codes:
            return error(self, 'Derlemek için önce kitapları seç.')
        self.compile_order(codes)

    def compile_order(self, codes=None):
        """Local-only package; full order, selected books or a single book."""
        if not self._can_compile():
            return error(self, 'Sipariş derleme yalnız Yönetici uygulamasında kullanılabilir.')
        order = self.current()
        if not order:
            return error(self, 'Sipariş bulunamadı.')
        if self.pdfs.folder is None or not self.pdfs.folder.is_dir():
            if not self.choose_pdf_folder():
                return
        desktop = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DesktopLocation)
        if not desktop or not Path(desktop).is_dir():
            return error(self, 'Windows Masaüstü klasörüne erişilemiyor.')

        application = QApplication.instance()
        jobs = getattr(application, '_alfa_order_compile_jobs', None)
        if jobs is None:
            jobs = {}
            application._alfa_order_compile_jobs = jobs
        job_key = str(order.get('id'))
        if job_key in jobs:
            return error(self, 'Bu siparişin derlemesi halen devam ediyor.')

        # Snapshot: Firebase/local order data is never edited by the worker.
        snapshot = {
            'id': order.get('id'), 'bulut_siparis_no': order.get('bulut_siparis_no'),
            'kod': order.get('kod'),
            'order_note': order.get('order_note'),
            'kitaplar': [],
        }
        source={**order,'kitaplar':[row for row in order.get('kitaplar',[])
                                  if codes is None or print_matches(row,self._print_kind)]}
        try:
            snapshot['kitaplar']=self.db.order_output_rows(source,codes)
        except ValueError as exc:
            return error(self,str(exc))
        catalog = {str(code): dict(book) for code, book in self.db.katalog.items()}
        worker = _DerlemeIsParcacigi(
            snapshot, catalog, str(self.pdfs.folder), desktop,
            None, application)
        dialog = QProgressDialog('Sipariş PDF dosyaları yerelde hazırlanıyor...',
                                 'İptal', 0, 0)
        dialog.setWindowTitle('Sipariş Derleniyor')
        dialog.setWindowModality(Qt.WindowModality.NonModal)
        dialog.setMinimumDuration(0)
        dialog.setAutoClose(False)
        jobs[job_key] = (worker, dialog)
        dialog.canceled.connect(worker.requestInterruption)
        worker.progress.connect(
            lambda index, total, page, pages: dialog.setLabelText(
                f'Kitap {index}/{total} · Orijinal PDF ZIP içine ekleniyor...'))
        worker.completed.connect(
            lambda path: QMessageBox.information(
                None, 'Sipariş Derlendi',
                'Sipariş ZIP dosyası Masaüstüne kaydedildi:\n' + path))
        worker.failed.connect(
            lambda detail: QMessageBox.warning(
                None, 'Sipariş Derlenemedi',
                detail + '\nEksik bir ZIP Masaüstüne kaydedilmedi.'))
        def finish():
            dialog.close()
            dialog.deleteLater()
            jobs.pop(job_key, None)
        worker.finished.connect(finish)
        worker.finished.connect(worker.deleteLater)
        dialog.show()
        worker.start()

    def open_selected_pdfs(self):
        codes = [code for code, check in self.code_checks.items() if check.isChecked()]
        if not codes:
            return error(self, 'PDF açmak için önce kitapları seç.')
        self.open_pdfs(codes)

    def open_pdfs(self, codes):
        if self.pdfs.folder is None or not self.pdfs.folder.is_dir():
            if not self.choose_pdf_folder():
                return
        try:
            projected=self.db.order_output_rows(self.current(),codes)
        except ValueError as exc:
            return error(self,str(exc))
        found, missing = self.pdfs.resolve_many(list(dict.fromkeys(row['kod'] for row in projected)))
        if len(found) > 8 and not confirm(self, f'{len(found)} PDF ayrı pencerelerde açılacak. Devam edilsin mi?'):
            return
        failed = []
        for file in found:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(file))):
                failed.append(file.name)
        if missing or failed:
            sections = []
            if missing:
                sections.append('PDF bulunamayan kitap kodları: ' + ', '.join(missing))
            if failed:
                sections.append('Açılamayan dosyalar: ' + ', '.join(failed))
            sections.append('Dosya isimlerini örn. 31.pdf veya kitap_31.pdf olarak düzenleyebilirsin.')
            error(self, '\n'.join(sections))

    def select_everything(self, state):
        # Only visible books are selected. Filtered-out books are not changed.
        for code in self._visible_track_codes():
            check=self.code_checks[code]
            check.blockSignals(True)
            check.setChecked(bool(state))
            check.blockSignals(False)
            card=self.track_cards_by_code[code]
            if card.property('trackSelected')!=bool(state):
                card.setProperty('trackSelected',bool(state))
                card.style().unpolish(card);card.style().polish(card);card.update()
        self._sync_select_all()

    def bulk(self, target):
        codes = [code for code, check in self.code_checks.items() if check.isChecked()]
        if not codes:
            return error(self, 'Önce kitapları seç.')
        try:
            self.db.siparis_toplu_ilerlet(self.current(), codes, target, variants=self._selected_variants())
        except Exception as exc:
            return error(self, exc)
        self._recent_code = str(codes[0])
        self._update_card_styles()
        self.refresh_progress_labels()
        self._parent_refresh_timer.start()


    def bulk_clear(self, target):
        codes = {code for code, check in self.code_checks.items() if check.isChecked()}
        if not codes:
            return error(self, 'Önce kitapları seçin.')
        order = self.current()
        if not order or self.db.siparis_durumu(order) != 'aktif':
            return error(self, 'Bu işlem yalnızca aktif siparişte yapılabilir.')
        if pending_notice(order):
            return error(self,'Önce sipariş güncellemesini okuyup onaylayın.')
        chosen = [item for item in order.get('kitaplar', [])
                  if str(item.get('kod')) in codes and self._variant_matches(item)]
        if not chosen:
            return
        if target == 'hazir' and any(int(item.get('koli',0)) for item in chosen):
            if not confirm(self, 'Hazırlamayı geri almak seçili kitapların kolilemesini de sıfırlar. Devam edilsin mi?'):
                return
        originals = [(item, int(item.get('hazir',0)), int(item.get('koli',0)))
                     for item in chosen]
        try:
            for item, hazir, koli in originals:
                if target == 'hazir':
                    item['hazir'] = 0
                    item['koli'] = 0
                else:
                    item['koli'] = 0
            # Bütün seçili kitaplar için bir defa kayıt yaz.
            self.db.siparisleri_kaydet()
        except Exception as exc:
            for item, hazir, koli in originals:
                item['hazir'] = hazir
                item['koli'] = koli
            return error(self, exc)
        self._recent_code = next(iter(codes))
        self._update_card_styles()
        self.refresh_progress_labels()
        self._parent_refresh_timer.start()

    def _shipping_edited(self, value):
        self.platform_value = otomatik_platform_bul(value)
        self.platform_label.setText(self.platform_value)

    def _format_shipping(self):
        value = self.shipping.text().strip()
        formatted = format_kargo_kodu(value)
        if formatted != value:
            self.shipping.setText(formatted)

    def build_edit(self):
        order = self.current()
        self._edit_content_signature=self.db._order_content_signature(order)
        if any(self.db.order_book_info(order,row)['guncel_kod']!=str(row.get('kod'))
               for row in order.get('kitaplar',[])):
            self.body_lay.addWidget(text('Bu sipariş eski kitap kodları içeriyor. Kitap satırları güvenlik için düzenlemeye kapalı. Doğru kitapları sipariş detayında görebilirsiniz.','Muted',wrap=True))
            self.body_lay.addStretch()
            return
        status = self.db.siparis_durumu(order)
        editable = status in ('havuz', 'aktif')
        header = text('GÖNDERİ VE SİPARİŞ BİLGİLERİ', 'OrderEditSection')
        self.body_lay.addWidget(header)

        info_panel = QFrame(); info_panel.setObjectName('OrderEditPanel')
        info_grid = QGridLayout(info_panel)
        info_grid.setContentsMargins(10, 8, 10, 8)
        info_grid.setHorizontalSpacing(12)
        info_grid.setVerticalSpacing(4)

        self.shipping = QLineEdit(str(order.get('kod', '')))
        self.shipping.setPlaceholderText('Kargo kodu veya açık adres')
        self.platform_value = str(order.get('platform') or otomatik_platform_bul(self.shipping.text()))
        self.platform_label = QLabel(self.platform_value)
        self.platform_label.setObjectName('OrderEditPlatform')
        self.platform_label.setMinimumHeight(35)
        self.shipping.textEdited.connect(self._shipping_edited)
        self.shipping.editingFinished.connect(self._format_shipping)

        # QDoubleSpinBox's suffix/locale painting misaligned the edit cursor in
        # some Windows scaling configurations. Use a plain, stable text field.
        self.revenue = QLineEdit()
        self.revenue.setObjectName('OrderEditRevenueInput')
        self.revenue.setText(f"{float(order.get('ciro', 0) or 0):.2f}".replace('.', ','))
        self.revenue.setPlaceholderText('Örnek: 1234,50')
        self.revenue.setToolTip('Ciro tutarı. 1234,50 veya 1234.50 yazabilirsiniz.')
        self.revenue.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.revenue.setMinimumHeight(38)
        self.revenue.setMaxLength(24)
        self.revenue_box = QFrame()
        self.revenue_box.setObjectName('OrderEditRevenueBox')
        revenue_lay = QHBoxLayout(self.revenue_box)
        revenue_lay.setContentsMargins(5, 2, 10, 2)
        revenue_lay.setSpacing(5)
        revenue_lay.addWidget(self.revenue, 1)
        suffix = QLabel('TL')
        suffix.setObjectName('OrderEditCurrencyLabel')
        suffix.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        suffix.setFixedWidth(26)
        revenue_lay.addWidget(suffix)
        self.kind = QComboBox()
        kinds = ['Normal Sipariş', 'Telafi Sipariş', 'Özel Sipariş', 'Toplu Sipariş']
        current_kind = str(order.get('siparis_turu', '') or 'Normal Sipariş')
        if current_kind not in kinds:
            kinds.insert(0, current_kind)
        self.kind.addItems(kinds)
        self.kind.setCurrentText(current_kind)

        for col, (label, widget) in enumerate((('KARGO KODU / ADRES', self.shipping), ('PLATFORM · OTOMATİK', self.platform_label))):
            info_grid.addWidget(text(label, 'Tiny'), 0, col)
            info_grid.addWidget(widget, 1, col)
        for col, (label, widget) in enumerate((('CİRO', self.revenue_box), ('SİPARİŞ TÜRÜ', self.kind))):
            caption=text(label, 'Tiny')
            info_grid.addWidget(caption, 2, col)
            info_grid.addWidget(widget, 3, col)
            if col==0:
                self.revenue_caption=caption
        self.telafi_caption=QLabel(
            'Telafi · 0 TL ciro · Kargo gideri tamamlanırken girilir')
        self.telafi_caption.setObjectName('OrderShippingCost')
        self.telafi_caption.setWordWrap(True)
        info_grid.addWidget(self.telafi_caption, 3, 0)
        self.kind.currentTextChanged.connect(self._sync_compensation_kind)
        info_grid.setColumnStretch(0, 3)
        info_grid.setColumnStretch(1, 2)
        self.shipping.setEnabled(editable)
        self.revenue.setEnabled(editable)
        self.kind.setEnabled(editable)
        self._sync_compensation_kind(self.kind.currentText())
        self.note_edit=QPlainTextEdit(str(order.get('order_note') or ''))
        self.note_edit.setObjectName('OrderNoteInput')
        self.note_edit.setPlaceholderText('İsteğe bağlı operatör notu (boş bırakılabilir)')
        self.note_edit.setFixedHeight(48)
        self.note_edit.setReadOnly(not self.can_edit_note)
        self.note_edit.setEnabled(editable)
        if not self.can_edit_note:self.note_edit.setToolTip('Mevcut sipariş notunu yalnız Yönetici değiştirebilir.')
        info_grid.addWidget(text('SİPARİŞ NOTU (OPSİYONEL)', 'Tiny'),4,0,1,2)
        info_grid.addWidget(self.note_edit,5,0,1,2)
        self.body_lay.addWidget(info_panel)

        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(text('KİTAPLAR VE BASKI ADETLERİ', 'OrderEditSection'))
        top.addStretch()
        self.add_search = QLineEdit()
        self.add_search.setObjectName('OrderBookSearch')
        self.add_search.setMinimumWidth(210)
        self.add_search.setPlaceholderText('Kitap adı (2 harf) veya kod...')
        self._book_model = QStringListModel(self.add_search)
        self._book_completer = QCompleter(self._book_model, self.add_search)
        self._book_completer.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        self._book_completer.setMaxVisibleItems(8)
        # A standalone completer avoids QLineEdit's second, conflicting prefix
        # filter. Our catalog matcher is the sole source of suggestions.
        self._book_completer.setWidget(self.add_search)
        popup = self._book_completer.popup()
        popup.setObjectName('OrderBookSuggestions')
        popup.setUniformItemSizes(True)
        popup.setSpacing(2)
        popup.setMouseTracking(True)
        self.add_search.textEdited.connect(self._schedule_book_suggestions)
        self._book_completer.activated[str].connect(self._choose_book_suggestion)
        add_sb = button('+ SB ekle', 'QuickSB')
        add_sb.setAutoDefault(False)
        add_sb.clicked.connect(lambda checked=False: self.add_book('SB'))
        add_rnk = button('+ RNK ekle', 'QuickRNK')
        add_rnk.setAutoDefault(False)
        add_rnk.clicked.connect(lambda checked=False: self.add_book('RNK'))
        self.add_search.setEnabled(editable)
        add_sb.setEnabled(editable)
        add_rnk.setEnabled(editable)
        top.addWidget(self.add_search, 1)
        top.addWidget(add_sb)
        top.addWidget(add_rnk)
        self.body_lay.addLayout(top)

        rows = OrderCardGrid(); rows.setObjectName('OrderEditBooks')
        self.edit_grid = rows
        self.rows_lay = rows.grid
        self.qty_inputs = {}
        self._edit_cards = rows.cards
        self._edit_columns = 0
        self.edit_scroll = scrollable(rows)
        self.edit_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.edit_scroll.viewport().installEventFilter(self)
        self.body_lay.addWidget(self.edit_scroll, 1)
        for group in self.db.siparis_gruplari(order):
            self.add_book_row(str(group['kod']), reflow=False)
        self._reflow_edit_cards()

        footer = QHBoxLayout()
        footer.setSpacing(10)
        footer.addWidget(text('Kaydedilen adet değişiklikleri mevcut hazırlanma/kolileme sayılarının üstüne çıkmaz.', 'Muted'))
        footer.addStretch()
        self.save_btn = button('Değişiklikleri kaydet', 'Accent')
        self.save_btn.setEnabled(editable)
        self.save_btn.clicked.connect(self.save_edit)
        footer.addWidget(self.save_btn)
        self.body_lay.addLayout(footer)

    def _sync_compensation_kind(self,kind):
        from utils import tr_kucult
        is_telafi='telafi' in tr_kucult(kind)
        if is_telafi:
            self.revenue.setText('0,00')
        self.revenue_box.setVisible(not is_telafi)
        self.revenue_caption.setVisible(not is_telafi)
        self.telafi_caption.setVisible(is_telafi)
        self.revenue.setEnabled(
            not is_telafi and self.db.siparis_durumu(self.current()) in ('havuz','aktif'))

    @staticmethod
    def _book_label(book):
        return f"#{book['kod']} · {book['isim']}"

    def _matching_books(self, typed, limit=None):
        typed = typed.strip()
        direct = typed.removeprefix('#').strip()
        if direct.isdecimal() and direct in self.db.katalog:
            return [self.db.katalog[direct]]
        if len(typed) < 2:
            return []
        matches = []
        for book in self.db.kitaplar:
            if metin_eslesiyor_mu(typed, book):
                matches.append(book)
                if limit is not None and len(matches) >= limit:
                    break
        return matches

    def _schedule_book_suggestions(self, typed):
        # Update on the same keystroke; do not hide/reopen for every character.
        self._refresh_book_suggestions(typed)

    def _refresh_book_suggestions(self, typed=None):
        typed = self.add_search.text() if typed is None else typed
        matches = self._matching_books(typed, limit=60)
        self._book_model.setStringList([self._book_label(book) for book in matches])
        if matches and self.add_search.hasFocus():
            self._book_completer.setCompletionPrefix('')
            self._book_completer.complete()
        else:
            self._book_completer.popup().hide()

    def _choose_book_suggestion(self, label):
        self.add_search.setText(label)
        self._book_completer.popup().hide()
        self._book_model.setStringList([])

    def _resolve_book_code(self, typed):
        typed = typed.strip()
        direct = typed.removeprefix('#').strip()
        if direct in self.db.katalog:
            return direct
        # Only accept a complete generated dropdown label, not a numeric
        # prefix accidentally followed by an unrelated title.
        if typed.startswith('#') and ' · ' in typed:
            code = typed[1:].split(' · ', 1)[0]
            book = self.db.katalog.get(code)
            if book and self._book_label(book) == typed:
                return code
        if len(typed) < 2:
            return None
        found = self._matching_books(typed)
        exact = [book for book in found if tr_kucult(book['isim']) == tr_kucult(typed)]
        if len(exact) == 1:
            return str(exact[0]['kod'])
        if len(found) == 1:
            return str(found[0]['kod'])
        return None

    def eventFilter(self, watched, event):
        if (watched is getattr(self,'body',None) and event.type()==QEvent.Type.Resize
                and getattr(self,'track_scroll',None) is not None):
            self._track_layout_timer.start(0)
        if (getattr(self, 'edit_scroll', None) is not None
                and watched is self.edit_scroll.viewport()
                and event.type() == QEvent.Type.Resize):
            self._edit_layout_timer.start(0)
        return super().eventFilter(watched, event)

    def _reflow_edit_cards(self):
        if getattr(self, 'edit_scroll', None) is None:
            return
        self.edit_grid.reflow()
        self._edit_columns = self.edit_grid.columns

    def add_book_row(self, code, reflow=True):
        code = str(code)
        if (code, 'SB') in self.qty_inputs:
            return
        book = self.db.katalog.get(code)
        if not book:
            return
        entries = {str(x.get('tur','SB')).upper(): x for x in self.current()['kitaplar'] if str(x.get('kod')) == code}
        editable = self.db.siparis_durumu(self.current()) in ('havuz','aktif')
        variants = {'SB': int(entries.get('SB', {}).get('adet', 0))}
        if book.get('renkli_opsiyon') or 'RNK' in entries:
            variants['RNK'] = int(entries.get('RNK', {}).get('adet', 0))
        group, fields = order_edit_card(book, self.covers, variants, editable=editable)
        for kind, field in fields.items():
            self.qty_inputs[code, kind] = field
        self.edit_grid.add_card(group)
        if reflow:
            self._reflow_edit_cards()

    def add_book(self, kind='SB'):
        """Seçilen kitap, tercih edilen SB/RNK sayacına doğrudan eklenir."""
        code = self._resolve_book_code(self.add_search.text())
        if not code or code not in self.db.katalog:
            return error(self,'Kitap kodunu yaz veya en az 2 karakter girip listeden bir kitap seç.')
        book = self.db.katalog[code]
        if kind == 'RNK' and not book.get('renkli_opsiyon', False):
            return error(self,'Bu kitabın katalogda renkli baskı seçeneği bulunmuyor.')
        self._book_completer.popup().hide()
        self._book_model.setStringList([])
        self.add_book_row(code)
        spin = self.qty_inputs.get((code,kind))
        if spin and spin.isEnabled():
            spin.setValue(spin.value()+1)
            self.edit_scroll.ensureWidgetVisible(spin)
            spin.setFocus()
        else:
            return error(self,'Seçilen baskı türü bu kitap için kullanılamıyor.')

    def save_edit(self):
        current=self.current()
        if not current or self.db._order_content_signature(current)!=self._edit_content_signature:
            return error(self,'Sipariş başka cihazda değişti; düzenleme penceresini kapatıp güncel veriyi açın.')
        old = {(str(i['kod']), str(i.get('tur', 'SB')).upper()): i for i in self.current().get('kitaplar', [])}
        items = []
        for (code, kind), spin in self.qty_inputs.items():
            n = spin.value()
            if not n:
                continue
            prev = old.get((code, kind), {})
            ready = min(n, int(prev.get('hazir', 0)))
            boxed = min(ready, int(prev.get('koli', 0)))
            items.append({'kod': code, 'tur': kind, 'adet': n, 'hazir': ready, 'koli': boxed})
        if not items:
            return error(self, 'Siparişte en az bir kitap olmalı.')
        try:
            self.db.siparis_duzenle(
                self.current(),
                {'kod': format_kargo_kodu(self.shipping.text()), 'platform': self.platform_value,
                 'ciro': 0.0 if 'telafi' in self.kind.currentText().casefold()
                         else ciro_metinini_sayiya_cevir(self.revenue.text()),
                 'siparis_turu': self.kind.currentText(), 'order_note':self.note_edit.toPlainText() if self.can_edit_note else current.get('order_note','')},
                items,
            )
        except Exception as exc:
            return error(self, exc)
        self.on_updated()
        self.build_ui()
        QMessageBox.information(self, 'ALFA ERP', 'Sipariş değişiklikleri kaydedildi.')



class OrderDockTabBar(QTabBar):
    """Reorder tabs normally; tear them off by dragging beyond the strip."""
    tearOff = Signal(int, object)
    reattachDrop = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._down_index = -1
        self._down_point = None
        self.setAcceptDrops(True)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._down_index = self.tabAt(event.position().toPoint())
            self._down_point = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        outside = not self.rect().adjusted(-20,-30,20,30).contains(event.position().toPoint())
        index = self._down_index
        self._down_index = -1
        if (event.button() == Qt.MouseButton.LeftButton and index >= 0
            and outside and self._down_point is not None
            and (event.position().toPoint() - self._down_point).manhattanLength() > 40):
            self.tearOff.emit(index, event.globalPosition().toPoint())
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat('application/x-alfa-order-tab'):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat('application/x-alfa-order-tab'):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        if event.mimeData().hasFormat('application/x-alfa-order-tab'):
            sid = bytes(event.mimeData().data('application/x-alfa-order-tab')).decode('utf-8','ignore')
            self.reattachDrop.emit(sid)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)


class OrderDragHandle(QPushButton):
    def __init__(self,sid,parent=None):
        super().__init__('↔  Buradan tutup sekme çubuğuna sürükle',parent)
        self.sid = str(sid)
        self._start = None

    def mousePressEvent(self,event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._start = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self,event):
        if (not (event.buttons() & Qt.MouseButton.LeftButton)
            or self._start is None
            or (event.position().toPoint()-self._start).manhattanLength() < 12):
            super().mouseMoveEvent(event)
            return
        drag = QDrag(self)
        data = QMimeData()
        data.setData('application/x-alfa-order-tab',self.sid.encode('utf-8'))
        drag.setMimeData(data)
        drag.exec(Qt.DropAction.MoveAction)
        self._start = None


class DetachedOrderWindow(QDialog):
    """A floating order editor which returns to its dock on close."""
    def __init__(self,host,page,location):
        super().__init__(host.parentWidget())
        self.host = host
        self.page = page
        self.sid = str(page.sid)
        configure_popup_window(self)
        self.setObjectName('DetachedOrderWindow')
        self.setWindowTitle(f'ALFA ERP · Sipariş #{siparis_numarasi(page.current())}')
        self.resize(1100,740)
        self.setMinimumSize(750,540)
        root = QVBoxLayout(self)
        root.setContentsMargins(8,8,8,8)
        root.setSpacing(6)
        controls=QHBoxLayout()
        controls.addWidget(OrderDragHandle(self.sid,self),1)
        dock=QPushButton('↩  Sekmeye geri al')
        dock.clicked.connect(lambda:host.reattach_order(self.sid))
        controls.addWidget(dock)
        root.addLayout(controls)
        page.setParent(self)
        root.addWidget(page,1)
        self.move(location)
        self.show()

    def closeEvent(self,event):
        if self.host is not None and self.sid in self.host.detached:
            self.host.reattach_order(self.sid,from_close=True)
        super().closeEvent(event)


class SiparisTakipSekmeleri(QDialog):
    """Birden fazla sipariş detayını tek popup içinde sekmeler halinde toplar."""
    def __init__(self, db, covers, on_updated, parent=None, *, on_edit=None):
        super().__init__(parent)
        self.on_edit=on_edit
        self.db = db
        self.covers = covers
        self.on_updated = on_updated
        self.pages = {}
        self.detached = {}
        configure_popup_window(self)
        self.setObjectName('OrderTrackTabsWindow')
        self.setWindowTitle('ALFA ERP · Sipariş Detayları')
        self.resize(1220, 740)
        self.setMinimumSize(980, 620)
        root = QVBoxLayout(self)
        root.setContentsMargins(5, 4, 5, 5)
        root.setSpacing(2)
        tabs_header = QFrame()
        tabs_header.setObjectName('TrackTabsHeader')
        tabs_header_lay = QHBoxLayout(tabs_header)
        tabs_header_lay.setContentsMargins(6, 2, 6, 2)
        tabs_header_lay.setSpacing(6)
        tabs_header_lay.addWidget(text('AÇIK SİPARİŞ DETAYLARI', 'TrackTabsHeading'))
        tabs_header_lay.addStretch(1)
        self.tabs_count = text('0 sekme', 'TrackTabsCount')
        tabs_header_lay.addWidget(self.tabs_count)
        root.addWidget(tabs_header)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("OrderTrackTabs")
        self.tabs.setTabBar(OrderDockTabBar(self.tabs))
        self.tabs.tabBar().setObjectName('OrderTrackTabBar')
        self.tabs.setDocumentMode(False)
        self.tabs.tabBar().setDrawBase(False)
        self.tabs.tabBar().setUsesScrollButtons(True)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().tearOff.connect(self.detach_order)
        self.tabs.tabBar().reattachDrop.connect(self.reattach_order)
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self._close_index)
        self.tabs.currentChanged.connect(lambda _index:self._retitle())
        root.addWidget(self.tabs, 1)

    def showEvent(self, event):
        super().showEvent(event)
        screen = self.screen()
        if screen and not (self.isMaximized() or self.isFullScreen()):
            bounds = screen.availableGeometry()
            width = min(self.width(), max(700, bounds.width() - 35))
            height = min(self.height(), max(500, bounds.height() - 35))
            self.setMinimumSize(min(700, width), min(500, height))
            if self.size().width() > width or self.size().height() > height:
                self.resize(width, height)
            if not getattr(self, '_positioned_once', False):
                frame = self.frameGeometry()
                frame.moveCenter(bounds.center())
                self.move(frame.topLeft())
                self._positioned_once = True

    def closeEvent(self,event):
        # A detached editor must not retain a pointer to a closing host.
        # Dock live pages before this popup is destroyed.
        for sid in list(self.detached):
            self.reattach_order(sid)
        super().closeEvent(event)

    def add_order(self, sid):
        sid = str(sid)
        if sid in self.pages:
            page=self.pages[sid]
            current=page.current()
            if current and getattr(page,'_rendered_notice',None)!=(revision(current),pending_notice(current)):
                page.build_ui()
            if sid in self.detached:
                show_popup(self.detached[sid])
                self.detached[sid].raise_()
                self.detached[sid].activateWindow()
                return
            self.tabs.setCurrentWidget(self.pages[sid])
            self._retitle()
            return
        page = SiparisEditor(self.db, self.covers, sid, self.on_updated, self, mode='track', embedded=True, on_edit=self.on_edit)
        self.pages[sid] = page
        page.track_host = self
        self.tabs.addTab(page, f'#{siparis_numarasi(page.current())}')
        self.tabs.setCurrentWidget(page)
        self._retitle()

    def close_order_tab(self, sid):
        sid = str(sid)
        page = self.pages.get(sid)
        if page is None:
            return
        if sid in self.detached:
            self.reattach_order(sid)
        index = self.tabs.indexOf(page)
        if index >= 0:
            self._close_index(index)

    def _close_index(self, index):
        widget = self.tabs.widget(index)
        if widget is None:
            return
        sid = str(getattr(widget, 'sid', ''))
        self.tabs.removeTab(index)
        widget.deleteLater()
        self.pages.pop(sid, None)
        self._retitle()
        if not self.pages:
            self.close()

    def detach_order(self,index,global_position):
        page=self.tabs.widget(index)
        if page is None:
            return
        sid=str(page.sid)
        if sid in self.detached:
            return
        self.tabs.removeTab(index)
        window=DetachedOrderWindow(self,page,global_position)
        self.detached[sid]=window
        self._retitle()

    def reattach_order(self,sid,from_close=False):
        sid=str(sid)
        window=self.detached.pop(sid,None)
        if window is None:
            return
        page=self.pages.get(sid)
        if page is not None:
            window.layout().removeWidget(page)
            page.setParent(self.tabs)
            self.tabs.addTab(page,f'#{siparis_numarasi(page.current())}')
            self.tabs.setCurrentWidget(page)
            page.show()
        window.host=None
        if not from_close:
            window.close()
        window.deleteLater()
        show_popup(self)
        self._retitle()

    def refresh_accessible_style(self):
        # Retitle only existing tabs; never rebuild order data on a theme toggle.
        light=QApplication.instance().property('alfa_theme')=='acik'
        normal={'aktif':'#276e9b' if light else '#66b6ff',
                'tamamlandi':'#277a58' if light else '#6ce0b0',
                'havuz':'#936024' if light else '#f1c38f'}
        p=accessible_status_colors(light)
        colors={'aktif':p['ink'],'tamamlandi':p['blue'],'havuz':p['gold']} if colorblind_enabled() else normal
        for index in range(self.tabs.count()):
            page=self.tabs.widget(index)
            order=page.current() if page else None
            state=self.db.siparis_durumu(order) if order else 'havuz'
            self.tabs.tabBar().setTabTextColor(index,QColor(colors[state]))

    def _retitle(self):
        count = self.tabs.count()
        self.tabs_count.setText(f'{count} sekme · {len(self.detached)} ayrı pencere')
        light = bool(QApplication.instance() and QApplication.instance().property('alfa_theme') == 'acik')
        if light:
            stage_labels = {'aktif': ('AKTİF', '#276e9b', '●'),
                            'tamamlandi': ('TAMAMLANDI', '#277a58', '✓'),
                            'havuz': ('HAVUZ', '#936024', '○')}
        else:
            stage_labels = {'aktif': ('AKTİF', '#66b6ff', '●'),
                            'tamamlandi': ('TAMAMLANDI', '#6ce0b0', '✓'),
                            'havuz': ('HAVUZ', '#f1c38f', '○')}
        for index in range(self.tabs.count()):
            page = self.tabs.widget(index)
            sid = str(getattr(page, 'sid', ''))
            order = page.current() if page else None
            state = self.db.siparis_durumu(order) if order else 'havuz'
            sid = siparis_numarasi(order) or sid
            label, color, symbol = stage_labels[state]
            if colorblind_enabled():
                p=accessible_status_colors(light)
                color=p['blue'] if state=='tamamlandi' else p['gold'] if state=='havuz' else p['ink']
            self.tabs.setTabText(index, f'{symbol} #{sid} · {label}')
            self.tabs.tabBar().setTabTextColor(index, QColor(color))
            self.tabs.setTabToolTip(index, f'Sipariş #{sid} — {label}')
            if page and page._rendered_status != state:
                page.build_ui()
        current = self.tabs.currentWidget()
        if current is not None:
            sid = siparis_numarasi(current.current())
            self.setWindowTitle(f'ALFA ERP · Sipariş Detayları · #{sid}')
        else:
            self.setWindowTitle('ALFA ERP · Sipariş Detayları')
