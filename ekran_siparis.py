"""Sipariş listesi: tek kompakt filtre şeridi, kart önbelleği ve dinamik seçim."""
from utils import siparis_numarasi
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox, QCheckBox,
    QFrame, QToolButton, QListView, QAbstractItemView, QSizePolicy, QDialog, QGridLayout, QInputDialog
)
from PySide6.QtCore import Qt, QTimer
from widgets import text, button, scrollable, error, confirm, show_popup
from utils import metin_eslesiyor_mu
from kart_siparis import SiparisKarti
from editor_siparis import SiparisEditor
from takvim import TarihPopup
from kargo_fisi import dosyaya_yaz, tarayicida_ac
from kargo_ucreti import request_shipping_cost
from siparis_arsivi import ayir_tamamlananlar, completed_page, PAGE_SIZE, shipping_fee_entered, is_returned
from temali_combo import AlfaTemaliCombo
from siparis_uyari import pending_notice, revision, initial_note_notice
from siparis_uyari_ui import OrderNoticeDialog
from siparis_uretim_ozeti import production_summary, count_text, money_text
from siparis_baski_filtresi import order_date


class SiparisView(QWidget):
    def __init__(self, db, covers, on_open_pool=None, admin_mode=False):
        super().__init__()
        self.db = db
        self.admin_mode = bool(admin_mode)
        self.covers = covers
        self.status = 'havuz'
        self.selected = set()
        self.from_date = self.to_date = None
        self.windows = {}
        self.popup = None
        self.on_open_pool = on_open_pool
        self._row_cache = {}
        self._row_signatures = {}
        self._row_progress_signatures = {}
        self._rendered_order_ids = ()
        self._empty_row = None
        self._recent_sid = None
        # Tamamlananlar: yalnızca son 3 günlük kartları otomatik oluştur.
        # Arşiv siparişleri kullanıcı çağırana kadar widget olarak yüklenmez.
        self._archive_open = False
        self._returns_open = False
        self._completed_page = 0
        self._completed_pages = 1
        self._archive_count = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)
        self.toolbar = QFrame()
        self.toolbar.setObjectName('OrderToolbar')
        outer = QVBoxLayout(self.toolbar)
        outer.setContentsMargins(9, 5, 9, 5)
        outer.setSpacing(6)

        filters = QHBoxLayout()
        filters.setSpacing(8)
        self.search = QLineEdit()
        self.search.setObjectName('OrderSearch')
        self.search.setPlaceholderText('Sipariş no, kargo kodu veya kitap adıyla arayın...')
        self.search.setToolTip('Sipariş numarası, kitap adı veya kargo kodu araması')
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(36)
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(250)
        self._search_timer.timeout.connect(lambda: self.refresh_rows(reset_position=True))
        self.search.textChanged.connect(lambda *_: self._search_timer.start())
        filters.addWidget(self.search, 1)

        self.filter_segment = QFrame()
        self.filter_segment.setObjectName('OrderFilterSegment')
        segment = QHBoxLayout(self.filter_segment)
        segment.setContentsMargins(4, 3, 4, 3)
        segment.setSpacing(4)
        self.day = AlfaTemaliCombo()
        self.day.setObjectName('OrderFilter')
        self.day.setMaxVisibleItems(12)
        self.day.setFixedSize(142, 36)
        self.day.currentIndexChanged.connect(self.on_day_changed)
        self.day.setToolTip('Sadece sipariş bulunan tarihleri gösterir')
        segment.addWidget(self.day)
        self.date_mode=AlfaTemaliCombo()
        self.date_mode.setObjectName('OrderFilter')
        self.date_mode.addItem('Kayıt tarihi','created')
        self.date_mode.addItem('Tamamlanma tarihi','completed')
        self.date_mode.setCurrentIndex(1)
        self.date_mode.setFixedSize(150,36)
        self.date_mode.hide()
        self.date_mode.currentIndexChanged.connect(self._date_mode_changed)
        segment.addWidget(self.date_mode)
        self.calendar_btn = button('▦  Takvim', 'CalendarTrigger')
        self.calendar_btn.setFixedSize(94, 36)
        self.calendar_btn.setToolTip('Bir gün seç; Shift ile tarih aralığı seç')
        self.calendar_btn.clicked.connect(self.open_calendar)
        segment.addWidget(self.calendar_btn)
        self.sort = AlfaTemaliCombo()
        self.sort.setObjectName('OrderFilter')
        self.sort.setMaxVisibleItems(10)
        self.sort.setFixedSize(153, 36)
        for label, kind in (
            ('Eklenme tarihi', 'date'), ('Sipariş no', 'id'),
            ('Ciro', 'money'), ('Kitap sayısı', 'adet'), ('Sayfa sayısı', 'sayfa'),
        ):
            self.sort.addItem(label, kind)
        self.sort.currentIndexChanged.connect(lambda *_:self.refresh_rows(reset_position=True))
        self.sort.setToolTip('Sıralama ölçütü')
        segment.addWidget(self.sort)
        self.reverse_btn = QToolButton()
        self.reverse_btn.setObjectName('OrderSortReverse')
        self.reverse_btn.setText('↓')
        self.reverse_btn.setCheckable(True)
        self.reverse_btn.setFixedSize(36, 36)
        self.reverse_btn.setToolTip('Sıralamayı tersine çevir')
        self.reverse_btn.toggled.connect(self.reverse_sort)
        segment.addWidget(self.reverse_btn)
        reset = button('Temizle', 'OrderReset')
        reset.setFixedSize(72, 36)
        reset.setToolTip('Arama, tarih ve sıralamayı sıfırla')
        reset.clicked.connect(self.reset_filters)
        segment.addWidget(reset)
        filters.addWidget(self.filter_segment)
        outer.addLayout(filters)

        # Production totals are independent of search/date filters. The
        # existing action row stays below; other order tabs remain unchanged.
        self.production_panel = QWidget()
        self.production_panel.setObjectName('ProductionSummary')
        self.production_grid = QGridLayout(self.production_panel)
        self.production_grid.setContentsMargins(0,0,0,0)
        self.production_grid.setSpacing(6)
        self.production_cards = []
        self.production_values = {}
        self._production_columns = None
        for key, heading, tone, tip in (
            ('orders','Aktif sipariş','neutral','Filtrelerden bağımsız tüm aktif siparişler'),
            ('books','Toplam kitap','neutral','Aktif siparişlerdeki tüm SB ve RNK kitap nüshaları'),
            ('remaining','Kalan kitap','remaining','Henüz kolilenmemiş tüm kitaplar; baskı bekleyenler dahil'),
            ('print_waiting','Basılacak kitap','print','Henüz hazır olarak işaretlenmemiş kitap nüshaları'),
            ('pack_ready','Kolilemeye hazır','packing','Hazırlanmış, henüz kolilenmemiş kitap nüshaları'),
            ('revenue','Toplam ciro','neutral','Tüm aktif siparişlerin kayıtlı cirosu; kâr değildir'),
        ):
            tile=QFrame()
            tile.setObjectName('ProductionMetric')
            tile.setProperty('productionTone',tone)
            tile.setToolTip(tip)
            tile.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            lay=QVBoxLayout(tile)
            lay.setContentsMargins(9,6,9,6)
            lay.setSpacing(1)
            cap=text(heading,'ProductionMetricCaption')
            value=text('0','ProductionMetricValue')
            value.setProperty('productionTone',tone)
            detail=text('','ProductionMetricDetail',wrap=True)
            lay.addWidget(cap);lay.addWidget(value);lay.addWidget(detail)
            self.production_cards.append(tile)
            self.production_values[key]=(value,detail)
        outer.addWidget(self.production_panel)
        self._layout_production_summary(6)
        self.production_panel.hide()

        summary = QHBoxLayout()
        summary.setSpacing(9)
        self.metrics = text('', 'OrderMetrics')
        summary.addWidget(self.metrics)
        summary.addStretch()
        self.all_cb = QCheckBox('Görünen siparişleri seç')
        self.all_cb.stateChanged.connect(self.select_visible)
        summary.addWidget(self.all_cb)
        self.selected_label = text('0 seçili', 'OrderSelectedCount')
        summary.addWidget(self.selected_label)
        self.pool_btn = button('▤  Siparişlere genel bakış', 'OrderPoolCTA')
        self.pool_btn.setToolTip('Kitap bazlı toplam baskı havuzunu aç')
        self.pool_btn.setAccessibleName('Siparişlere genel bakış penceresini aç')
        self.pool_btn.clicked.connect(lambda: self.on_open_pool() if self.on_open_pool else None)
        self.print_btn = button('▣  Seçilenlerin kargo fişi', 'OrderPrintCTA')
        self.print_btn.setToolTip('İşaretlediğiniz siparişlerin kargo fişlerini oluşturur')
        self.print_btn.setAccessibleName('Seçilen siparişlerin kargo fişlerini oluştur')
        self.print_btn.clicked.connect(self.print_selected)
        # Yan yana duran ana işlemler aynı yükseklik, köşe yarıçapı,
        # tipografi ve hover davranışını tema üzerinden paylaşır.
        for action in (self.pool_btn, self.print_btn):
            action.setFixedHeight(38)
            action.setMinimumWidth(178)
            action.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        summary.addWidget(self.pool_btn)
        summary.addWidget(self.print_btn)
        outer.addLayout(summary)
        root.addWidget(self.toolbar)

        self.archive_header = QFrame()
        self.archive_header.setObjectName('CompletedArchiveBar')
        arch_layout = QHBoxLayout(self.archive_header)
        arch_layout.setContentsMargins(12, 5, 12, 5)
        arch_layout.setSpacing(10)
        self.archive_text = text('Son 3 günün tamamlanan siparişleri', 'ArchiveStatus')
        arch_layout.addWidget(self.archive_text)
        arch_layout.addStretch(1)
        self.archive_btn = button('Arşivi aç', 'ArchiveToggle')
        self.archive_btn.setToolTip('3 günden eski tamamlanan siparişleri yalnızca talep edildiğinde görüntüler')
        self.archive_btn.clicked.connect(self.toggle_archive)
        arch_layout.addWidget(self.archive_btn)
        self.returns_btn=button('İade edildi','ArchiveToggle')
        self.returns_btn.clicked.connect(self.toggle_returns)
        arch_layout.addWidget(self.returns_btn)
        self.archive_header.setVisible(False)
        root.addWidget(self.archive_header)
        self.shipping_filter_bar=QFrame()
        self.shipping_filter_bar.setObjectName('CompletedArchiveBar')
        fee_layout=QHBoxLayout(self.shipping_filter_bar)
        fee_layout.setContentsMargins(12,5,12,5)
        fee_layout.addWidget(text('Kargo takibi','ArchiveStatus'))
        self.shipping_filter=AlfaTemaliCombo()
        self.shipping_filter.setObjectName('OrderFilter')
        self.shipping_filter.setMinimumWidth(220)
        for label,mode in (('Tüm siparişler','all'),('Kargo ücreti girilmedi','pending'),('Kargo ücreti girildi','entered')):
            self.shipping_filter.addItem(label,mode)
        self.shipping_filter.currentIndexChanged.connect(self._shipping_filter_changed)
        fee_layout.addWidget(self.shipping_filter)
        self.shipping_counts=text('','ArchiveStatus');fee_layout.addWidget(self.shipping_counts)
        fee_layout.addStretch(1)
        self.shipping_filter_bar.hide()
        root.addWidget(self.shipping_filter_bar)

        self.rows = QWidget()
        self.rows_lay = QVBoxLayout(self.rows)
        self.rows_lay.setSpacing(8)
        self.rows_lay.setContentsMargins(1, 1, 6, 6)
        self.rows_scroll = scrollable(self.rows)
        self.rows_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(self.rows_scroll, 1)
        self.pagination = QFrame()
        self.pagination.setObjectName('CompletedArchiveBar')
        pager=QHBoxLayout(self.pagination);pager.setContentsMargins(8,3,8,3)
        pager.addStretch()
        self.prev_page=button('‹ Önceki','ArchiveLoadMore')
        self.prev_page.clicked.connect(lambda:self.change_completed_page(-1))
        pager.addWidget(self.prev_page)
        self.page_caption=text('1 / 1','ArchiveStatus')
        pager.addWidget(self.page_caption)
        self.next_page=button('Sonraki ›','ArchiveLoadMore')
        self.next_page.clicked.connect(lambda:self.change_completed_page(1))
        pager.addWidget(self.next_page)
        pager.addStretch()
        self.pagination.hide()
        root.addWidget(self.pagination)
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(90)
        self._resize_timer.timeout.connect(self._adapt_cards)
        self._scroll_restore_timer=QTimer(self)
        self._scroll_restore_timer.setSingleShot(True)
        self._scroll_restore_timer.timeout.connect(self._restore_scroll_position)
        self._scroll_restore_position=0
        self.refresh()
        self._resize_timer.start(0)

    def showEvent(self,event):
        super().showEvent(event)
        self._resize_timer.start(0)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if event.size().width()!=event.oldSize().width() and hasattr(self,'_resize_timer'):
            self._resize_timer.start()

    def _adapt_cards(self):
        width=self.rows_scroll.viewport().width()
        self._layout_production_summary(6 if width>=1050 else 3)
        compact=width<1080
        for card in self._row_cache.values():
            card.set_compact_mode(compact)
        # Preserve every function when the window is narrow; use shorter labels
        # instead of generating a window-wide horizontal scrollbar.
        self.all_cb.setText('Seç' if compact else 'Görünen siparişleri seç')
        if self.status=='aktif':
            self._refresh_production_summary(len(self.filtered()))
            if compact and not (self.search.text().strip() or self.day.currentData() or self.from_date or self.to_date):
                self.metrics.setText('Tüm aktif siparişler')
        self.pool_btn.setText('▤  Kitap havuzu' if compact else '▤  Siparişlere genel bakış')
        self.print_btn.setText('▣  Kargo fişi' if compact else '▣  Seçilenlerin kargo fişi')
        # Dar pencere boyutlarında metin kısalır; iki buton yine aynı
        # geometri ve hizada kalır. Kartları yeniden üretmeye gerek yok.
        for action in (self.pool_btn, self.print_btn):
            action.setMinimumWidth(112 if compact else 178)

    def _layout_production_summary(self, columns):
        if self._production_columns==columns:return
        self._production_columns=columns
        while self.production_grid.count():
            self.production_grid.takeAt(0)
        for col in range(6):
            self.production_grid.setColumnStretch(col,1 if col<columns else 0)
        for i,tile in enumerate(self.production_cards):
            self.production_grid.addWidget(tile,i//columns,i%columns)

    def _refresh_production_summary(self, visible_count):
        active_orders=self.current()
        totals=production_summary(active_orders,self.db._book_page_count)
        n=count_text
        details={
            'orders': 'Tüm aktif siparişler',
            'books': f"SB {n(totals['sb'])}  ·  RNK {n(totals['rnk'])}",
            'remaining': f"{n(totals['boxed'])}/{n(totals['books'])} kolilendi · %{totals['packed_percent']}",
            'print_waiting': f"{n(totals['print_pages'])} sayfa" + (' + eksik' if totals['unknown_print'] else ''),
            'pack_ready': f"{n(totals['ready'])} hazır · {n(totals['boxed'])} kolili",
            'revenue': f"{n(totals['pages'])} toplam sayfa" + (' + eksik' if totals['unknown_pages'] else ''),
        }
        for key,(value,detail) in self.production_values.items():
            value.setText(money_text(totals[key]) if key=='revenue' else n(totals[key]))
            detail.setText(details[key])
        self.production_values['print_waiting'][1].setToolTip(
            f"Basılacak SB: {n(totals['print_sb'])} · RNK: {n(totals['print_rnk'])}"
            + (f" · Sayfa bilgisi eksik: {n(totals['unknown_print'])} nüsha" if totals['unknown_print'] else ''))
        self.production_values['revenue'][1].setToolTip(
            f"Toplam bilinen sayfa: {n(totals['pages'])}"
            + (f" · Sayfa bilgisi eksik: {n(totals['unknown_pages'])} nüsha" if totals['unknown_pages'] else ''))
        self.metrics.setText(f"{n(visible_count)} / {n(totals['orders'])} sipariş gösteriliyor"
                             if visible_count!=totals['orders'] else 'Üretim özeti · Tüm aktif siparişler')

    def current(self):
        return [o for o in self.db.siparisler if self.db.siparis_durumu(o) == self.status]

    def _completed_partitions(self):
        return ayir_tamamlananlar([o for o in self.current() if not is_returned(o)])

    def _shipping_mode(self):
        return (self.shipping_filter.currentData() or 'all') if self.admin_mode and self.status=='tamamlandi' else 'all'

    def _shipping_eligible(self,order):
        return self.db.kargo_kategorisi(order) in ('acik_adres','telafi')

    def _completed_source(self):
        mode=self._shipping_mode()
        rows=self.current()
        if self._returns_open:
            rows=[o for o in rows if is_returned(o)]
        elif mode=='all':
            recent,archived=self._completed_partitions()
            return archived if self._archive_open else recent
        if mode!='all':
            rows=[o for o in rows if self._shipping_eligible(o) and shipping_fee_entered(o)==(mode=='entered')]
        return rows

    def _shipping_filter_changed(self,*_):
        if not self.admin_mode or self.status!='tamamlandi':return
        self._archive_open=False
        self.from_date=self.to_date=None
        self.calendar_btn.setText('▦  Takvim')
        self.refresh(reset_date=True)

    def toggle_returns(self):
        if self.status!='tamamlandi':return
        self._returns_open=not self._returns_open
        self._archive_open=False
        self.from_date=self.to_date=None
        self.calendar_btn.setText('▦  Takvim')
        self.refresh(reset_date=True)
        self.rows_scroll.verticalScrollBar().setValue(0)

    def _date_mode_changed(self,*_):
        self.from_date=self.to_date=None
        self.calendar_btn.setText('▦  Takvim')
        self.refresh(reset_date=True)

    def _date_key(self,order):
        return order_date(order,self.date_mode.currentData() if self.status=='tamamlandi' else 'created')

    def dates(self):
        source=self._completed_source() if self.status=='tamamlandi' else self.current()
        return sorted({day for order in source if len(day:=self._date_key(order))==10},reverse=True)

    def toggle_archive(self):
        if self.status != 'tamamlandi' or self._returns_open or self._shipping_mode()!='all':
            return
        self._archive_open = not self._archive_open
        self._completed_page = 0
        self._completed_pages = 1
        self.from_date = self.to_date = None
        self.calendar_btn.setText('▦  Takvim')
        self.refresh(reset_date=True)
        self.rows_scroll.verticalScrollBar().setValue(0)

    def change_completed_page(self,delta):
        if self.status!='tamamlandi':return
        self._completed_page=max(0,min(self._completed_pages-1,self._completed_page+delta))
        self.refresh_rows()
        self.rows_scroll.verticalScrollBar().setValue(0)
        self._schedule_scroll_restore(0)

    def change_status(self, status):
        if status not in ('havuz', 'aktif', 'tamamlandi'):
            return
        if self.status != status:
            self.status = status
            self._returns_open=False
            self.shipping_filter.blockSignals(True)
            self.shipping_filter.setCurrentIndex(0)
            self.shipping_filter.blockSignals(False)
            self._archive_open = False
            self._completed_page = 0
            self._completed_pages = 1
            self.selected.clear()
            self.from_date = self.to_date = None
            self._search_timer.stop()
            self.search.blockSignals(True)
            self.search.clear()
            self.search.blockSignals(False)
            self.calendar_btn.setText('▦  Takvim')
            self.refresh(reset_date=True)
        else:
            self.refresh()

    def refresh(self, reset_date=False):
        if reset_date:self._completed_page=0
        selected_date = None if reset_date else self.day.currentData()
        available=self.dates()
        self.day.blockSignals(True)
        if getattr(self,'_date_options',None)!=available:
            self._date_options=available
            self.day.clear()
            self.day.addItem('Tarih seç', None)
            for value in available:
                try:
                    label=datetime.fromisoformat(value).strftime('%d.%m.%Y')
                except ValueError:
                    label=value
                self.day.addItem(label,value)
        self.day.setCurrentIndex(max(0, self.day.findData(selected_date)))
        self.day.blockSignals(False)
        self.refresh_rows()
        self.refresh_open_track_progress()

    def refresh_open_track_progress(self):
        for editor in list(self.windows.values()):
            if isinstance(editor, SiparisEditor):
                editor.refresh_number()
        hub=self.windows.get('track_hub')
        if hub is not None:
            try:
                for page in list(hub.pages.values()):
                    order=page.current()
                    if not order:continue
                    page.refresh_number()
                    status=self.db.siparis_durumu(order)
                    if (getattr(page,'_rendered_notice',None)!=(revision(order),pending_notice(order)) or
                            getattr(page,'_rendered_status',None)!=status or
                            getattr(page,'_rendered_half',False)!=(order.get('yarim_baski') is True) or
                            getattr(page,'_rendered_fee',None)!=order.get('kargo_ucreti') or
                            getattr(page,'_rendered_book_identity',None)!=self.db.order_book_display_signature(order)):
                        page.build_ui()
                    elif status=='aktif' and not pending_notice(order):
                        page.refresh_progress_labels()
                hub._retitle()
            except RuntimeError:
                pass

    def on_day_changed(self, *_):
        if self.day.currentData() is not None:
            self.from_date = self.to_date = None
            self.calendar_btn.setText('▦  Takvim')
        self.refresh_rows(reset_position=True)

    def reverse_sort(self, checked):
        self.reverse_btn.setText('↑' if checked else '↓')
        self.refresh_rows(reset_position=True)

    def filtered(self):
        day = self.day.currentData()
        query = self.search.text().strip()
        result = []
        if self.status == 'tamamlandi':
            source = self._completed_source()
        else:
            source = self.current()
        for order in source:
            date = self._date_key(order)
            if (day or self.from_date or self.to_date) and not date:continue
            if day and date != day:
                continue
            if self.from_date and date < self.from_date:
                continue
            if self.to_date and date > self.to_date:
                continue
            if query.startswith('#') and query[1:].isdigit():
                if siparis_numarasi(order)!=query[1:]:continue
            elif query and not metin_eslesiyor_mu(query, self.db.siparis_ara_metin(order)):
                continue
            result.append(order)
        reverse = not self.reverse_btn.isChecked()
        kind = self.sort.currentData()
        if kind == 'id':
            result.sort(key=lambda o:int(siparis_numarasi(o)) if siparis_numarasi(o).isdecimal() else -1, reverse=reverse)
        elif kind == 'money':
            result.sort(key=lambda o:float(o.get('ciro',0) or 0), reverse=reverse)
        elif kind in ('adet','sayfa'):
            result.sort(key=lambda o:self.db.siparis_ozeti(o)[kind], reverse=reverse)
        elif self.status == 'tamamlandi':
            result.sort(key=self._date_key,reverse=reverse)
        else:
            result.sort(key=lambda o:str(o.get('tarih','')), reverse=reverse)
        self._archive_count = len(result) if self.status == 'tamamlandi' else 0
        if self.status == 'tamamlandi':
            page,self._completed_page,self._completed_pages=completed_page(result,self._completed_page)
            return page
        return result

    def _signature(self, order):
        # Hazır/koli miktarları bilerek bu imzaya katılmıyor:
        # sadece ilerleme değiştiğinde 30 kapak yeniden üretilmiyor.
        books = tuple((str(i.get('kod','')), str(i.get('tur','SB')),
                       int(i.get('adet',0))) for i in order.get('kitaplar', []))
        return (siparis_numarasi(order), self.db.siparis_durumu(order), str(order.get('kod','')),
                str(order.get('platform','')), str(order.get('tarih','')),
                str(order.get('tamamlanma_tarihi','')),
                str(order.get('ciro',0)), str(order.get('siparis_turu','')),
                order.get('kargo_ucreti'),order.get('iade_tarihi'),order.get('iade_sebebi'),revision(order), pending_notice(order), books,self.db.order_book_display_signature(order))

    def refresh_rows(self, *_, reset_position=False):
        old_pos = self.rows_scroll.verticalScrollBar().value()
        if reset_position:self._completed_page=0
        orders = self.filtered()
        totals = {'adet':0,'sayfa':0}
        revenue = 0
        # Do not detach/reinsert every widget on a progress-only refresh.
        ordered_ids=tuple(str(o['id']) for o in orders)
        signatures={str(o['id']):self._signature(o) for o in orders}
        relayout=(ordered_ids!=self._rendered_order_ids or not orders or
                  any(sid not in self._row_cache or self._row_signatures.get(sid)!=sig
                      for sid,sig in signatures.items()))
        if relayout:
            while self.rows_lay.count():
                item=self.rows_lay.takeAt(0)
                widget=item.widget()
                if widget:
                    widget.hide()
                    if widget is self._empty_row:
                        widget.deleteLater()
                        self._empty_row=None
        rendered_ids=set(ordered_ids)
        for sid in list(self._row_cache):
            # Arşiv sayfaları arasında widget biriktirme: yalnızca gerçekten
            # görünen kartlar önbellekte tutulur. Verilerde değişiklik yok.
            if sid not in rendered_ids:
                old = self._row_cache.pop(sid)
                old.hide();old.deleteLater()
                self._row_signatures.pop(sid, None)
                self._row_progress_signatures.pop(sid,None)
        for order in orders:
            sid = str(order['id'])
            overview = self.db.siparis_ozeti(order)
            totals['adet'] += overview['adet']
            totals['sayfa'] += overview['sayfa']
            if not is_returned(order):revenue += float(order.get('ciro',0) or 0)
            signature = signatures[sid]
            progress=tuple((str(i.get('kod','')),str(i.get('tur','SB')),int(i.get('hazir',0) or 0),int(i.get('koli',0) or 0)) for i in order.get('kitaplar',[]))
            if sid not in self._row_cache or self._row_signatures.get(sid) != signature:
                old = self._row_cache.pop(sid, None)
                if old is not None:
                    old.hide();old.deleteLater()
                self._row_cache[sid] = SiparisKarti(
                    self.db, order, self.covers, self.open_editor,
                    self.change_order, self.check_order,
                    selected=sid in self.selected, on_delete=self.delete_order if self.admin_mode else None,
                    allow_edit=self.admin_mode, allow_order_edit=True,
                )
                self._row_signatures[sid] = signature
            else:
                if self._row_progress_signatures.get(sid)!=progress:
                    self._row_cache[sid].refresh_progress(self.db, order)
                self._row_cache[sid].set_selected(sid in self.selected)
            self._row_progress_signatures[sid]=progress
            widget = self._row_cache[sid]
            widget.set_compact_mode(self.rows_scroll.viewport().width()<1080)
            self._update_recent_style(widget, sid)
            if relayout:
                self.rows_lay.addWidget(widget)
                widget.show()
        if not orders:
            if self._returns_open or self._shipping_mode()!='all':
                empty_note='Bu iade/kargo filtresine uygun sipariş yok.'
            elif self.status == 'tamamlandi' and not self._archive_open:
                empty_note = 'Son 3 günde tamamlanan sipariş bulunamadı. Daha eski kayıtlar için Arşivi açın.'
            elif self.status == 'tamamlandi':
                empty_note = 'Arşivde bu arama veya tarih seçimine uygun sipariş yok.'
            else:
                empty_note = 'Bu filtreye uygun sipariş yok. Arama veya tarih seçimini temizleyebilirsiniz.'
            self._empty_row = text(empty_note, 'Muted')
            self.rows_lay.addWidget(self._empty_row)
        if relayout:self.rows_lay.addStretch()
        self._rendered_order_ids=ordered_ids
        self.metrics.setText(
            f"{len(orders)} sipariş    ·    {totals['adet']} kitap    ·    "
            f"{totals['sayfa']:,} sayfa    ·    {revenue:,.2f} TL"
        )
        completed = self.status == 'tamamlandi'
        self.archive_header.setVisible(completed)
        self.date_mode.setVisible(completed)
        self.shipping_filter_bar.setVisible(completed and self.admin_mode)
        if completed:
            recent, archived = self._completed_partitions()
            first=self._completed_page*PAGE_SIZE+1 if orders else 0
            last=self._completed_page*PAGE_SIZE+len(orders) if orders else 0
            fee_scope=self._shipping_mode()!='all'
            scope='İade edildi' if self._returns_open else ('Tüm geçmiş · Kargo' if fee_scope else ('Arşiv' if self._archive_open else 'Son 3 gün'))
            self.archive_text.setText(f'{scope} · {first}–{last} / {self._archive_count} sipariş')
            self.archive_btn.setVisible(not fee_scope and not self._returns_open)
            self.returns_btn.setText('← Tamamlananlara dön' if self._returns_open else f'İade edildi ({sum(is_returned(o) for o in self.current())})')
            if self.admin_mode:
                eligible=[o for o in self.current() if self._shipping_eligible(o)]
                count=sum(shipping_fee_entered(o) for o in eligible)
                self.shipping_counts.setText(f'Bekleyen: {len(eligible)-count} · Girilen: {count}')
            self.archive_btn.setText('← Son 3 güne dön' if self._archive_open else f'Arşivi aç  ({len(archived)})')
            self.archive_btn.setEnabled(bool(archived) or self._archive_open)
            self.pagination.setVisible(self._completed_pages>1)
            self.page_caption.setText(f'{self._completed_page+1} / {self._completed_pages}')
            self.prev_page.setEnabled(self._completed_page>0)
            self.next_page.setEnabled(self._completed_page+1<self._completed_pages)
        else:
            self.pagination.hide()
        active = self.status == 'aktif'
        self.production_panel.setVisible(active)
        if active:
            self._layout_production_summary(6 if self.rows_scroll.viewport().width()>=1050 else 3)
            self._refresh_production_summary(len(orders))
        for widget in (self.all_cb, self.selected_label, self.print_btn, self.pool_btn):
            widget.setVisible(active)
        self._update_selected(orders)
        self._schedule_scroll_restore(0 if reset_position else old_pos)

    def _schedule_scroll_restore(self,pos):
        self._scroll_restore_position=pos
        self._scroll_restore_timer.start(0)

    def _restore_scroll_position(self):
        self.rows_scroll.verticalScrollBar().setValue(self._scroll_restore_position)

    def _update_selected(self, orders=None):
        self.selected_label.setText(f'{len(self.selected)} seçili')
        self.print_btn.setEnabled(bool(self.selected))
        orders = self.filtered() if orders is None else orders
        visible_ids = {str(o['id']) for o in orders}
        is_all = bool(visible_ids) and visible_ids.issubset(self.selected)
        self.all_cb.blockSignals(True)
        self.all_cb.setChecked(is_all)
        self.all_cb.blockSignals(False)

    def _update_recent_style(self, row, sid):
        recent = str(sid) == self._recent_sid
        if row.property('orderRecent') != recent:
            row.setProperty('orderRecent', recent)
            row.style().unpolish(row)
            row.style().polish(row)
            row.update()

    def mark_recent(self, sid):
        self._recent_sid = str(sid)
        for code, row in self._row_cache.items():
            self._update_recent_style(row, code)

    def check_order(self, sid, checked):
        sid = str(sid)
        if checked:
            self.selected.add(sid)
        else:
            self.selected.discard(sid)
        if sid in self._row_cache:
            self._row_cache[sid].set_selected(checked)
        self._update_selected()

    def select_visible(self, checked):
        ids = {str(o['id']) for o in self.filtered()}
        if checked:
            self.selected.update(ids)
        else:
            self.selected.difference_update(ids)
        for sid in ids:
            if sid in self._row_cache:
                self._row_cache[sid].set_selected(sid in self.selected)
        self._update_selected()

    def change_order(self, order, new_status):
        if new_status in ('aktif','tamamlandi') and pending_notice(order):
            return error(self,'Önce sipariş güncellemesini okuyup onaylayın.')
        action = {'aktif':'aktife alınsın','tamamlandi':'tamamlansın',
                  'havuz':'havuza geri alınsın'}.get(new_status, 'değiştirilsin')
        shipping_fee = None
        if new_status == 'tamamlandi':
            category = self.db.kargo_kategorisi(order)
            if category:
                label = 'Telafi siparişi' if category == 'telafi' else 'Normal açık adres siparişi'
                shipping_fee = request_shipping_cost(self, order, category)
                if shipping_fee is None:
                    return
        if not confirm(self, f"#{siparis_numarasi(order)} numaralı sipariş {action} mı?"):
            return
        try:
            self.db.siparis_durumunu_degistir(order, new_status, kargo_ucreti=shipping_fee)
        except Exception as exc:
            return error(self, exc)
        self.selected.discard(str(order['id']))
        self.mark_recent(order['id'])
        self.refresh()

    def delete_order(self, order):
        durum = self.db.siparis_durumu(order)
        ad = {'tamamlandi':'tamamlanan sipariş', 'aktif':'aktif sipariş',
              'havuz':'havuz siparişi'}.get(durum, 'sipariş')
        if not confirm(self, f"#{siparis_numarasi(order)} numaralı {ad} kalıcı olarak silinsin mi?\n"
                       "Önce verinizi yedeklemeniz önerilir."):
            return
        try:
            self.db.siparis_sil(order)
        except Exception as exc:
            return error(self, exc)
        self._recent_sid = None
        self.refresh()

    def _after_editor_updated(self):
        self.refresh()
        # A concurrently open book-pool popup should not display stale totals.
        main=self.window()
        pool=getattr(main,'bookpool',None)
        if pool is not None and pool.isVisible():
            pool.refresh()

    def open_editor(self, sid, tab='track'):
        """Sipariş penceresini aç; olası hatayı sessizce yutmak yerine göster."""
        if tab == 'edit':
            order=next((o for o in self.db.siparisler if str(o['id'])==str(sid)),None)
            if not order or self.db.siparis_durumu(order) not in ('havuz','aktif'):
                return error(self,'Yalnız havuzdaki veya aktif siparişler düzenlenebilir.')
        if tab in ('return_state','return_reason'):
            if not self.admin_mode:return error(self,'Bu işlem yalnız Yönetici tarafından yapılabilir.')
            order=next((o for o in self.db.siparisler if str(o['id'])==str(sid)),None)
            if not order:return error(self,'Sipariş bulunamadı.')
            is_refund=is_returned(order)
            if tab=='return_reason' and not is_refund:
                return error(self,'Sipariş henüz iade edilmemiş.')
            if tab=='return_state' and is_refund:
                if not confirm(self,f'#{siparis_numarasi(order)} numaralı siparişin iade işareti geri alınsın mı?'):return
                try:self.db.set_order_returned(order,False)
                except Exception as exc:return error(self,exc)
            else:
                from iade_nedeni import request_return_reason
                reason,accepted=request_return_reason(
                    self,siparis_numarasi(order),str(order.get('iade_sebebi') or ''))
                if not accepted:return
                reason=' '.join(reason.split())
                if not reason or len(reason)>500:
                    return error(self,'İade sebebi 1–500 karakter olmalıdır.')
                if tab=='return_state' and not confirm(self,f'#{siparis_numarasi(order)} numaralı sipariş iade olarak işaretlensin ve cirosu düşülsün mü?'):return
                try:self.db.set_order_returned(order,True,reason=reason)
                except Exception as exc:return error(self,exc)
            self._after_editor_updated()
            main=self.window()
            if getattr(main,'analytics',None) is not None:main.analytics.refresh()
            return
        if tab=='shipping_fee':
            if not self.admin_mode:return error(self,'Bu işlem Yönetici Paneli üzerinden yapılır.')
            order=next((o for o in self.db.siparisler if str(o['id'])==str(sid)),None)
            category=self.db.kargo_kategorisi(order) if order else None
            if not order or category not in ('acik_adres','telafi') or (category=='telafi' and self.db.siparis_durumu(order)!='tamamlandi'):
                return error(self,'Yalnız açık adres veya tamamlanan telafi siparişi.')
            fee=request_shipping_cost(self,order,category,editing=True)
            if fee is None:return
            try:self.db.set_shipping_fee(order,fee)
            except Exception as exc:return error(self,exc)
            self._after_editor_updated()
            main=self.window()
            if getattr(main,'analytics',None) is not None:main.analytics.refresh()
            return
        mode = 'edit' if tab == 'edit' else 'track'
        if mode=='track':
            order=next((o for o in self.db.siparisler if str(o['id'])==str(sid)),None)
            if order and pending_notice(order) and (tab=='notice' or not initial_note_notice(order)):
                dialog=OrderNoticeDialog(self.db,self.covers,order,self,open_detail=tab!='notice')
                accepted=dialog.exec()==QDialog.DialogCode.Accepted
                dialog.deleteLater()
                if not accepted:return
                # Refresh after the card's clicked signal has unwound.
                QTimer.singleShot(0,self._after_editor_updated)
            if tab=='notice':
                return
        self.mark_recent(sid)
        if mode == 'track':
            from editor_siparis import SiparisTakipSekmeleri
            key = 'track_hub'

            def build_track_window():
                hub = SiparisTakipSekmeleri(self.db, self.covers, self._after_editor_updated, self,
                                           on_edit=lambda order_id:self.open_editor(order_id,'edit'))
                self.windows[key] = hub
                hub.destroyed.connect(lambda obj=None,k=key:self.windows.pop(k,None))
                return hub

            window = None
            try:
                window = self.windows.get(key)
                if window is None:
                    window = build_track_window()
                try:
                    window.add_order(sid)
                except RuntimeError:
                    # Daha önce silinmiş Qt nesnesinin Python referansı kalmış.
                    self.windows.pop(key, None)
                    window = build_track_window()
                    window.add_order(sid)
                show_popup(window)
                window.raise_()
                window.activateWindow()
            except Exception as exc:
                self.windows.pop(key, None)
                error(self, f'Sipariş #{sid} detayı açılamadı:\n{type(exc).__name__}: {exc}')
            return

        key = f'{sid}:{mode}'
        try:
            if key in self.windows:
                try:
                    window = self.windows[key]
                    show_popup(window)
                    window.raise_()
                    window.activateWindow()
                    return
                except RuntimeError:
                    self.windows.pop(key, None)
            window = SiparisEditor(self.db, self.covers, sid, self._after_editor_updated, self, mode=mode,
                                   can_edit_note=self.admin_mode)
            self.windows[key] = window
            window.destroyed.connect(lambda obj=None,k=key:self.windows.pop(k,None))
            window.show()
        except Exception as exc:
            self.windows.pop(key, None)
            error(self, f'Sipariş #{sid} düzenleme ekranı açılamadı:\n{type(exc).__name__}: {exc}')

    def focus_order(self, sid):
        """Show the exact order in its actual return/archive scope."""
        sid = str(sid)
        order=next((o for o in self.current() if str(o.get('id'))==sid),None)
        if order is None:return False
        if self.status=='tamamlandi':
            self.shipping_filter.blockSignals(True)
            self.shipping_filter.setCurrentIndex(0)
            self.shipping_filter.blockSignals(False)
            self._returns_open=is_returned(order)
            self._archive_open=not self._returns_open and bool(ayir_tamamlananlar([order])[1])
            self.date_mode.blockSignals(True)
            self.date_mode.setCurrentIndex(self.date_mode.findData('completed'))
            self.date_mode.blockSignals(False)
        self.from_date = self.to_date = None
        self.calendar_btn.setText('▦  Takvim')
        self.day.blockSignals(True)
        self.day.setCurrentIndex(0)
        self.day.blockSignals(False)
        self._search_timer.stop()
        self.search.blockSignals(True)
        number = siparis_numarasi(order)
        self.search.setText('#'+number if number.isdigit() else number)
        self.search.blockSignals(False)
        self._completed_page=0
        self.refresh(reset_date=True)
        if sid in self._row_cache:
            self.mark_recent(sid)
            row = self._row_cache[sid]
            row.setProperty('orderFocused', True)
            row.style().unpolish(row);row.style().polish(row)
            row.update()
            self.rows_scroll.ensureWidgetVisible(row)
            return True
        return False

    def print_selected(self):
        orders = [o for o in self.current() if str(o['id']) in self.selected]
        if not orders:
            return error(self, 'Önce en az bir aktif sipariş seçin.')
        try:
            tarayicida_ac(dosyaya_yaz(orders, self.db))
        except Exception as exc:
            error(self, exc)

    def open_calendar(self):
        self.popup = TarihPopup(self.dates(), self)
        self.popup.selected.connect(self.set_range)
        self.popup.open()

    def set_range(self, start, end):
        self.from_date = start
        self.to_date = (end or start) if start else None
        self.day.blockSignals(True)
        self.day.setCurrentIndex(0)
        self.day.blockSignals(False)
        if start:
            if end:
                self.calendar_btn.setText(f'▦ {start[8:10]}.{start[5:7]} – {end[8:10]}.{end[5:7]}')
            else:
                self.calendar_btn.setText(f'▦ {start[8:10]}.{start[5:7]}')
        else:
            self.calendar_btn.setText('▦  Takvim')
        self.refresh_rows(reset_position=True)

    def reset_filters(self):
        self.shipping_filter.blockSignals(True)
        self.shipping_filter.setCurrentIndex(0)
        self.shipping_filter.blockSignals(False)
        self._search_timer.stop()
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.from_date = self.to_date = None
        self.calendar_btn.setText('▦  Takvim')
        self.sort.blockSignals(True)
        self.sort.setCurrentIndex(0)
        self.sort.blockSignals(False)
        self.reverse_btn.blockSignals(True)
        self.reverse_btn.setChecked(False)
        self.reverse_btn.setText('↓')
        self.reverse_btn.blockSignals(False)
        self.refresh(reset_date=True)
        self.rows_scroll.verticalScrollBar().setValue(0)

    def clear_dates(self):
        self.from_date = self.to_date = None
        self.calendar_btn.setText('▦  Takvim')
        self.day.setCurrentIndex(0)
        self.refresh_rows(reset_position=True)
