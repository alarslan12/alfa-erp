"""Kullanıcı ayarları ve taşınabilir yerel yedek (internet gerekmez)."""
from pathlib import Path
from functools import lru_cache
import json
import os
import tempfile
import shutil
import zipfile

DEFAULTS = {'tema': 'koyu', 'colorblind_mode': False, 'ozel_katalog': None, 'bildirim_sesi': 'ozan_karisik',
            'show_books_without_pages': False,
            'hide_blank_pages_migrated_v2026': False}
BACKUP_NAMES = ('alfa_siparisler.json', 'alfa_sepet_hafiza.json', 'alfa_siparis_sayac.json',
                'alfa_islem_gunlugu.jsonl', 'alfa_pdf_ayarlari.json',
                'alfa_ayarlar.json', 'alfa_katalog_ozel.xlsx',
                'alfa_muhasebe_gunleri.json')


class UserSettings:
    def __init__(self, data_dir):
        self.data_dir=Path(data_dir)
        self.path=self.data_dir/'alfa_ayarlar.json'
        self.values=dict(DEFAULTS)
        if self.path.is_file():
            try:
                stored=json.loads(self.path.read_text(encoding='utf-8'))
                if isinstance(stored,dict):
                    self.values.update({k:v for k,v in stored.items() if k in DEFAULTS})
            except (OSError,ValueError,TypeError):
                pass
        # Automatically use only the four bundled order announcements.
        if self.values.get('bildirim_sesi')!='ozan_karisik':
            self.values['bildirim_sesi']='ozan_karisik'
            self.save()
        # One-time preference migration: users requested blank-page books
        # hidden by default, including when previous release stored True.
        # After migrating, later manual checkbox decisions remain respected.
        if not self.values.get('hide_blank_pages_migrated_v2026'):
            self.values['show_books_without_pages']=False
            self.values['hide_blank_pages_migrated_v2026']=True
            self.save()

    def get(self,key,default=None):
        return self.values.get(key,default)

    def set(self,key,value):
        if key not in DEFAULTS:
            raise ValueError('Bilinmeyen ayar')
        self.values[key]=value
        self.save()

    def save(self):
        self.data_dir.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(prefix='.alfa_cfg_',suffix='.tmp',dir=str(self.data_dir))
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as f:
                json.dump(self.values,f,ensure_ascii=False,indent=2)
            os.replace(name,self.path)
        finally:
            if os.path.exists(name):os.unlink(name)


def write_backup(data_dir,target):
    data_dir=Path(data_dir)
    target=Path(target)
    if target.suffix.lower()!='.zip':
        target=target.with_suffix('.zip')
    target.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name in BACKUP_NAMES:
            file=data_dir/name
            if file.is_file():
                archive.write(file,arcname=name)
        archive.writestr('ALFA_ERP_YEDEK_OKU.txt',
                         'Bu yedek JSON veri, islem gunlugu ve ayarlari icerir. '
                         'PDF dosyalarinin kendisi ve kapak gorselleri dahil degildir.\n')
    return target


def restore_backup(data_dir,source):
    """Yalnızca beyaz listedeki isimlere izin ver; eski dosyaları ayrıca yedekle.

    Çağıran taraf restorasyondan sonra uygulamayı sonlandırmalı; eski bellekteki
    nesnelerle çalışıp yeni dosyaların üzerine yazılmamalıdır.
    """
    root=Path(data_dir)
    src=Path(source)
    if not src.is_file(): raise ValueError('Yedek ZIP bulunamadı.')
    with zipfile.ZipFile(src) as z:
        files={n for n in z.namelist() if n in BACKUP_NAMES and not n.endswith('/')}
        if 'alfa_siparisler.json' not in files:
            raise ValueError('Yedekte sipariş verisi bulunamadı.')
        # Ön kontrol: veriler yazılmadan önce JSON doğrulanmalı.
        for name in files:
            payload=z.read(name)
            if len(payload)>100*1024*1024: raise ValueError(f'Yedek girdisi çok büyük: {name}')
            if name.endswith('.json'):
                parsed=json.loads(payload.decode('utf-8'))
                if name=='alfa_siparisler.json' and not isinstance(parsed,list):
                    raise ValueError('Sipariş veri biçimi geçersiz.')
        root.mkdir(parents=True,exist_ok=True)
        previous=root/'yedekler'
        previous.mkdir(exist_ok=True)
        from datetime import datetime
        stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        # Tüm eski dosyaların geri dönüş kopyası.
        for name in files:
            existing=root/name
            if existing.is_file():
                shutil.copy2(existing,previous/f'{stamp}_{name}')
        for name in files:
            fd,tmp=tempfile.mkstemp(prefix='.alfa_restore_',suffix='.tmp',dir=str(root))
            try:
                with os.fdopen(fd,'wb') as stream:
                    stream.write(z.read(name));stream.flush();os.fsync(stream.fileno())
                os.replace(tmp,root/name)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
        # Başka bilgisayardan gelen mutlak katalog yolu bu makinede geçersiz
        # olabilir. Yedekteki özel katalog bu veri klasörüne taşındı.
        if 'alfa_katalog_ozel.xlsx' in files and 'alfa_ayarlar.json' in files:
            config_path=root/'alfa_ayarlar.json'
            configuration=json.loads(config_path.read_text(encoding='utf-8'))
            if isinstance(configuration,dict) and configuration.get('ozel_katalog'):
                configuration['ozel_katalog']=str(root/'alfa_katalog_ozel.xlsx')
                temp=root/'alfa_ayarlar_restore.tmp'
                temp.write_text(json.dumps(configuration,ensure_ascii=False,indent=2),encoding='utf-8')
                temp.replace(config_path)
    return sorted(files)


def theme_styles(name):
    """Baz QSS'in üstüne önemli renkler için son katman; ayar hemen uygulanır."""
    if name=='kontrast':
        return '''
        QWidget#AppRoot, QWidget#AppBody, QDialog#OrderTrackWindow,
        QDialog#OrderEditWindow, QDialog#BookPoolDialog {background:#060b11; color:#ffffff;}
        QFrame#OrderRow, QFrame#Panel, QFrame#Card, QFrame#AnalyticsMetric,
        QFrame#AnalyticsTable, QFrame#AnalyticsToolbar, QFrame#SettingsCard,
        QFrame#AuditEvent, QFrame#BookPoolToolbar {background:#101b2b; border:1px solid #85a9ce;}
        QFrame#OrderRow:hover, QFrame#AuditEvent:hover {border:2px solid #59d3ff;}
        QPushButton:focus, QComboBox:focus, QLineEdit:focus {border:2px solid #f6d67b;}
        QFrame#OrderRow[orderSelected="true"] {border:2px solid #ffdb6f;}
        QPushButton#OrderPoolCTA, QPushButton#OrderPrintCTA {
            border-radius:9px; font-size:12px; font-weight:900;
            padding:6px 13px; min-height:0; max-height:38px;
        }
        QPushButton#OrderPoolCTA {background:#57469e; color:#fff; border:2px solid #c8b5ff;}
        QPushButton#OrderPrintCTA {background:#efb05f; color:#152335; border:2px solid #ffe7a4;}
        QPushButton#OrderPrintCTA:disabled {background:#3a4550; color:#b5c0cd; border-color:#657587;}
        QPushButton#TrackSelectAllToggle:checked {background:#8e63c0; color:#fff; border-color:#d9beff;}
        QWidget#InventoryHost {background:#060b11;color:#ffffff;}
        QPushButton#InventoryModeTab {background:#142741;color:#ffffff;border:1px solid #a3d4ff;}
        QPushButton#InventoryModeTab:checked {background:#195c9a;border:2px solid #ffe28e;color:#ffffff;}
        QPushButton#TrackUnpreparedToggle:checked {background:#927038; color:#fff; border-color:#f5d183;}
        QPlainTextEdit#OrderNoteInput {background:#060b11;color:#fff;border:1px solid #a3d4ff;placeholder-text-color:#b7ccdf;}
        QFrame#ProductionMetric {background:#101b2b;border:1px solid #85a9ce;}
        QLabel#ProductionMetricCaption,QLabel#ProductionMetricDetail {color:#e6f0ff;}
        '''
    if name=='acik':
        return '''
        QWidget#AppRoot, QWidget#AppBody, QMainWindow,
        QDialog#OrderTrackWindow, QDialog#OrderEditWindow,
        QDialog#BookPoolDialog, QWidget#AnalyticsPage, QWidget#SettingsPage {
            background:#f6f1e8; color:#23384f;
        }
        QLabel {color:#30465d;}
        QLabel#PageTitle {color:#203950;}
        QFrame#TrackPendingFilters {background:#e9dfcf; border-color:#a48e71;}
        QLabel#Muted, QLabel#Tiny, QLabel#AnalyticsHint, QLabel#AccountingHelp {color:#6d7d8f;}
        QPushButton {
            background:#f1e8d8; color:#294158; border:1px solid #c7b89e;
        }
        QPushButton:hover {background:#eadfcb; border-color:#ad936f;}
        QPushButton:disabled, QToolButton:disabled, QComboBox:disabled,
        QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
            background:#eee6da; color:#a19789; border:1px solid #d2c4b0;
        }
        QToolButton {background:#f1e8d8; color:#294158; border:1px solid #c7b89e;}
        QToolButton:hover {background:#eadfcb; border-color:#ad936f;}
        QPushButton#Accent {background:#d8a25f; color:#fffaf1; border-color:#c89557;}
        QPushButton#Success {background:#cde7d8; color:#24513f; border-color:#8ab79e;}
        QPushButton#Danger {background:#efd6d1; color:#723f44; border-color:#d3a0a0;}
        QPushButton#InventoryModeTab {background:#e8dcc9;color:#28485f;border:1px solid #ad9677;}
        QPushButton#InventoryModeTab:hover {background:#d5c2a6;color:#18334d;border-color:#a88c65;}
        QPushButton#InventoryModeTab:checked {background:#d8a45c;color:#17324b;border:2px solid #a97d3c;}
        QPushButton#Nav {color:#31506b; background:transparent;}
        QPushButton#Nav:hover {background:#efe4d4; color:#21405b;}
        QPushButton#Nav:checked {color:#21405b; background:#e2d2bb; border-bottom:2px solid #c89252;}
        QPushButton#SettingsGear {color:#2f4a62; background:#eee2d2; border-color:#c8b69f;}
        QPushButton#Segment:checked, QPushButton#OrderType:checked, QPushButton#SettingsNav:checked {
            background:#d8c3a5; color:#2f4359; border-color:#b38d61;
        }
        QCheckBox {color:#33485d;}
        QLineEdit, QComboBox, QSpinBox, QTextEdit, QDoubleSpinBox {
            background:#fbf7ef; color:#22384d; border:1px solid #cbbca5;
        }
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QTextEdit:focus, QDoubleSpinBox:focus {
            border-color:#c89252;
        }
        QComboBox QAbstractItemView {background:#fffaf2;color:#22384d;selection-background-color:#e8d9c5;}
        QTableWidget#LocalDerlemeTable {background:#fffaf4;alternate-background-color:#f5eee4;color:#22384d;gridline-color:#deceb7;selection-background-color:#c4ddeb;selection-color:#22384d;}
        QTableWidget#LocalDerlemeTable::item:selected {background:#c4ddeb;color:#22384d;}
        QLabel#LocalDerlemeCounts {color:#554687;}
        QTableWidget#AnalyticsDataTable {
            background:#fffaf4; color:#22384d; alternate-background-color:#f5eee4; gridline-color:#deceb7;
        }
        QHeaderView::section {background:#eadfcf;color:#2a435a;}
        QScrollBar:vertical, QScrollBar:horizontal {background:#e9decd;}
        QScrollBar::handle:vertical, QScrollBar::handle:horizontal {background:#baa98d;}
        QFrame#Header, QFrame#OrdersSubbar {background:#f1e8dc; border-color:#d7c9b3;}
        QFrame#Panel, QFrame#Card, QFrame#OrderRow, QFrame#BasketRow,
        QFrame#CatalogToolbar, QFrame#BasketPanel, QFrame#BookHead, QFrame#BasketGroup,
        QFrame#CompactBookCard, QFrame#PortraitBookCard, QFrame#OrderToolbar,
        QFrame#OrderFilterSegment, QFrame#OrderEditPanel, QFrame#OrderEditBookRow,
        QFrame#TrackBookCard, QFrame#PoolBookRow, QFrame#PoolOrderLinks,
        QFrame#TrackVariantSB, QFrame#TrackVariantRNK,
        QFrame#AnalyticsMetric, QFrame#AnalyticsToolbar, QFrame#SettingsCard,
        QFrame#AnalyticsTable, QFrame#AuditEvent, QFrame#BookPoolToolbar,
        QFrame#AccountingCalendarPanel, QFrame#AccountingPill, QFrame#PoolOverviewGroup,
        QFrame#PoolOverviewBook {
            background:#fbf7ef; border:1px solid #d7c9b3;
        }
        QFrame#OrderRow:hover, QFrame#AnalyticsMetric:hover, QFrame#PoolOverviewBook:hover,
        QFrame#AccountingPill:hover {border:2px solid #c89252;}
        QFrame#TrackVariantSB {background:#efe8fb;border:1px solid #baaed6;}
        QFrame#TrackVariantRNK {background:#fff0e5;border:1px solid #ddb396;}
        QFrame#OrderRow[orderSelected="true"] {background:#efe8db;border:2px solid #b38655;}
        QLabel#BookName, QLabel#PortraitBookName, QLabel#TrackBookName,
        QLabel#PoolBookName, QLabel#OrderID, QLabel#OrderEditBookName,
        QLabel#TrackBookInfo, QLabel#BookPages, QLabel#AnalyticsCaption,
        QLabel#AnalyticsTitle, QLabel#AnalyticsSection, QLabel#AnalyticsTableTitle,
        QLabel#SettingsTitle, QLabel#SettingsHeading, QLabel#AuditHeading,
        QLabel#AuditDescription, QLabel#AuditChildTitle, QLabel#SettingsPath,
        QLabel#OrderMeta, QLabel#OrderMetrics, QLabel#OrderQuantity,
        QLabel#OrderDoneDate, QLabel#AccountingMonthTitle, QLabel#AccountingWeekday,
        QLabel#AccountingPeriod, QLabel#AccountingLegend, QLabel#AccountingSelection,
        QLabel#AccountingPillTitle {
            color:#2e465e;
        }
        QLabel#AnalyticsValue {color:#2b6588;}
        QLabel#OrderMoney, QLabel#AccountingPillValue {color:#1f7a63;}
        QLabel#OrderShippingCost {color:#7a4c28;background:#f7e4cc;border:1px solid #d6b28c;}
        QLabel#SettingsPath, QLabel#AccountingSelection {background:#f2eadf;border:1px solid #cfbea7;}
        QFrame#OrderEditRevenueBox {background:#f7efe4;border:1px solid #d5c0a1;}
        QLineEdit#OrderEditRevenueInput {color:#173b56;background:#fffaf2;}
        QLabel#OrderEditCurrencyLabel {color:#236e55;}
        QPushButton#AccountingMonthArrow, QPushButton#AccountingQuick {
            background:#e8dcc9; color:#294158; border:1px solid #c8b395;
        }
        QPushButton#AccountingMonthArrow:hover, QPushButton#AccountingQuick:hover {background:#ddceb7;}
        QPushButton#AccountingDay {
            background:#f7f1e7; color:#31485f; border:1px solid #d3c4ad;
        }
        QPushButton#AccountingDay:hover {background:#ebdec9; border:2px solid #c89252;}
        QPushButton#AccountingDay[outsideMonth="true"] {color:#9b907f;}
        QPushButton#AccountingDay[accountState="done"] {background:#e4bf62;color:#6a4713;border:1px solid #cf9d28;}
        QPushButton#AccountingDay[accountState="review"] {background:#edc887;color:#724c14;border:2px dashed #c89252;}
        QPushButton#AccountingDay[accountState="paid"] {background:#89bce4;color:#17334c;border:1px solid #5d99ca;}
        QPushButton#AccountingDay[accountState="active"] {background:#dfe9f1;color:#35516a;border:1px solid #acc0d1;}
        QPushButton#AccountingDay[selectedDay="true"] {border:3px solid #35516a;}
        QPushButton#AccountingPaidAction {background:#9fc7e6;color:#17334c;border:1px solid #5d99ca;}
        QPushButton#AccountingPaidAction:hover {background:#8bb8dc;}
        QPushButton#AccountingUnpaidAction {background:#eadfc9;color:#6c4d22;border:1px solid #c5a46a;}
        QPushButton#AccountingUnpaidAction:hover {background:#e0d1b5;}
        QLabel#BadgeSB {color:#6a5896; background:#ece5f7;}
        QLabel#BadgeRNK {color:#94552e; background:#f6e6da;}
        QWidget#StandaloneHeader, QWidget#StandaloneQuantities,
        QWidget#StandaloneCounterSB, QWidget#StandaloneCounterRNK {border-color:#ccb9a1;}
        QWidget#StandaloneCounterSB {background:#e9e3f3;}
        QWidget#StandaloneCounterRNK {background:#f3dfd3;}
        QFrame#AnalyticsMetricGroup {background:#f4ebdd; border:1px solid #d8c6ad;}
        QLabel#AnalyticsGroupTitle {color:#45536b; background:transparent;}
        QLabel#AnalyticsGroupTitle[groupKind="finance"] {color:#17765a;}
        QLabel#AnalyticsGroupTitle[groupKind="shipping"] {color:#98611e;}
        QLabel#AnalyticsGroupTitle[groupKind="orders"] {color:#236c9e;}
        QLabel#AnalyticsGroupTitle[groupKind="books"] {color:#7453a0;}
        QLabel#AnalyticsGroupTitle[groupKind="printing"] {color:#a95436;}
        QFrame#CompletedArchiveBar {background:#f4e9d7; border:1px solid #d3bea0;}
        QLabel#ArchiveStatus {color:#40516a;}
        QPushButton#ArchiveToggle {background:#edd2a5; color:#694719; border:1px solid #c5a071;}
        QPushButton#ArchiveToggle:hover {background:#e5c392; border-color:#b58a50;}
        QPushButton#ArchiveLoadMore {background:#e3dfd1; color:#38536d; border:1px solid #afc0c3;}
        QPushButton#ArchiveLoadMore:hover {background:#d5d9c9;}
        QLabel#StandaloneName, QLabel#StandalonePages, QLabel#StandaloneCount,
        QLabel#StandaloneSB, QLabel#StandaloneRNK {color:#284158;}
        /* Üst işlem butonları her temada eş biçimde görünmeli. */
        QPushButton#OrderPoolCTA, QPushButton#OrderPrintCTA {
            border-radius:9px; font-size:12px; font-weight:900;
            padding:6px 13px; min-height:0; max-height:38px;
        }
        QPushButton#OrderPoolCTA {
            background:#ded2ed; color:#523d76; border:1px solid #b9a2ce;
        }
        QPushButton#OrderPoolCTA:hover {background:#d0bfdf; border-color:#8f6eae;}
        QPushButton#OrderPoolCTA:pressed {background:#c3add8;}
        QPushButton#OrderPrintCTA {
            background:#f1ca95; color:#563715; border:1px solid #d3a46c;
        }
        QPushButton#OrderPrintCTA:hover {background:#e7b878; border-color:#bc8240;}
        QPushButton#OrderPrintCTA:pressed {background:#dca568;}
        QPushButton#OrderPrintCTA:disabled {
            background:#efe7da; color:#9d907f; border:1px solid #d5c9b9;
        }
        QPushButton#Success:hover {background:#b5dcc6; color:#24513f; border-color:#6fa88a;}
        QPushButton#Success:disabled {background:#e2e4dc; color:#8b9990; border-color:#c6cec1;}
        QFrame#OrderToolbar {background:#f8f2e9; border:1px solid #d6c5ab;}
        QFrame#OrderFilterSegment {background:#eee3d3; border:1px solid #d4c3aa;}
        QLineEdit#OrderSearch, QComboBox#OrderFilter, QPushButton#CalendarTrigger,
        QPushButton#OrderReset, QToolButton#OrderSortReverse {
            background:#fcf8f1; color:#30475d; border:1px solid #cbbba5;
            border-radius:8px;
        }
        QLineEdit#OrderSearch:focus, QComboBox#OrderFilter:focus,
        QPushButton#CalendarTrigger:focus, QPushButton#OrderReset:focus,
        QToolButton#OrderSortReverse:focus {border-color:#bc8b52;}
        QFrame#OrderRow[orderStatus="havuz"] {border-left:3px solid #c49b64;}
        QFrame#OrderRow[orderStatus="aktif"] {border-left:3px solid #659bc3;}
        QFrame#OrderRow[orderStatus="tamamlandi"] {border-left:3px solid #6ba88b;}
        QFrame#OrderRow:hover {background:#fcf5e9; border-color:#b99b73;}
        QFrame#OrderRow[orderSelected="true"] {background:#f1e7f9; border:2px solid #9b79bb;}
        QFrame#OrderRow[orderRecent="true"] {background:#e6f1f5; border:2px solid #6aa6c9;}
        QFrame#OrderRow[orderFocused="true"] {border:2px solid #c69651;}
        QDialog#OrderTrackTabsWindow {background:#f6f1e8;}
        QFrame#TrackTabsHeader {background:#eadfce; border:1px solid #ccb99d;}
        QLabel#TrackTabsHeading {color:#2c4a64;}
        QLabel#TrackTabsHelp {color:#6c7c8d;}
        QLabel#TrackTabsCount {background:#f6eee1; color:#38546b; border:1px solid #cbb89c;}
        QTabWidget#OrderTrackTabs::pane {background:#fbf7ef; border:1px solid #d1c0a9;}
        QTabBar#OrderTrackTabBar::tab {background:#e9ddca; border-color:#cdbba1; color:#36516b;}
        QTabBar#OrderTrackTabBar::tab:selected {background:#f9f1e6; border-color:#b68b55; border-bottom:3px solid #c89457; color:#25415b;}
        QTabBar#OrderTrackTabBar::tab:hover {background:#f3e7d5;}
        QFrame#TrackActionToolbar {background:#f6eee3; border:1px solid #d0bea5;}
        QLabel#TrackActionsHeading, QLabel#TrackControlsCaption {color:#456783;}
        QFrame#TrackZoneDivider {background:#ccb99e;}
        QFrame#OrderRightPanel {background:#f5ecdf; border:1px solid #d4c2a9;}
        QFrame#OrderProgressGroup {background:#fcf7ef; border:1px solid #d5c8b5;}
        QLabel#OrderProgressCaption {color:#45617a;}
        QLabel#OrderProgressNumber {color:#29455e;}
        QLabel#OrderPoolInfo {color:#8f621e;}
        QLabel#PoolActiveScope {background:#d9e9dd; color:#28644d; border:1px solid #90bea4;}
        QFrame#TrackActionReady {background:#eae5f5; border:1px solid #b3a5d4;}
        QFrame#TrackActionBoxed {background:#dbefea; border:1px solid #8fbdb4;}
        QLabel#TrackActionLabel {color:#405770;}
        QPushButton#TrackBulkPositive {background:#a8dfc4; color:#1e5a42; border:1px solid #77bd9a;}
        QPushButton#TrackBulkPositive:hover {background:#8cd6b4; border-color:#469e76;}
        QPushButton#TrackBulkNegative {background:#e1e7ec; color:#35536d; border:1px solid #adbccd;}
        QPushButton#TrackBulkNegative:hover {background:#cfdce6; border-color:#789bb8;}
        QPushButton#TrackBulkPositive:disabled, QPushButton#TrackBulkNegative:disabled {background:#e7e2d9; color:#a8a097; border-color:#d0c7b7;}
        QFrame#TrackActionToolbar {border-color:#c8b49b;}

        QFrame#OrderToolbar QLineEdit#OrderSearch,
        QFrame#OrderToolbar QComboBox#OrderFilter,
        QFrame#OrderToolbar QPushButton#CalendarTrigger,
        QFrame#OrderToolbar QPushButton#OrderReset,
        QFrame#OrderToolbar QToolButton#OrderSortReverse {
            background:#fcf8f1; color:#30475d; border:1px solid #cbbba5;
        }
        QFrame#OrderToolbar QLineEdit#OrderSearch:hover,
        QFrame#OrderToolbar QComboBox#OrderFilter:hover,
        QFrame#OrderToolbar QPushButton#CalendarTrigger:hover,
        QFrame#OrderToolbar QPushButton#OrderReset:hover,
        QFrame#OrderToolbar QToolButton#OrderSortReverse:hover {
            background:#f3e8d9; border-color:#bc8b52;
        }
        QFrame#OrderToolbar QLabel#OrderMetrics {color:#3c566e;}
        QLabel#OrderSelectedCount {
            color:#31506a; background:#ede3d3; border:1px solid #cbb89d;
        }
        QWidget#CatalogToolbar, QFrame#CatalogToolbar {
            background:#f7efe4; border:1px solid #d6c5ab; border-radius:10px;
        }
        QWidget#CatalogToolbar QLineEdit {
            background:#fffaf3; color:#294158; border:1px solid #ccb79d; border-radius:9px;
            padding:8px 12px;
        }
        QWidget#CatalogToolbar QLineEdit:focus {border-color:#bc8b52;}
        QWidget#CatalogToolbar QLabel#Muted {color:#6d7d8f;}
        QFrame#BasketPanel {
            background:#f7efe4; border-left:1px solid #d7c7af; border-top:0; border-right:0; border-bottom:0;
        }
        QFrame#BasketTotals {background:transparent; border-top:1px solid #d8c7af;}
        QFrame#BasketGroup {background:#fbf6ef; border:1px solid #d9c9b0; border-radius:10px;}
        QFrame#BasketRow {background:#f9f3ea; border:1px solid #ddceb8;}
        QLabel#BasketGroupTitle {color:#8f6228;}
        QPushButton#DangerText {color:#b45a67; background:transparent; border:0;}
        QPushButton#DangerText:hover {color:#8d3f4b; background:#f4e7e4; border-radius:6px;}
        QPushButton#QuickSB {background:#e8def6; color:#5a4a86; border:1px solid #b9a6d2;}
        QPushButton#QuickSB:hover {background:#ddd0f0; border-color:#8c71b2;}
        QPushButton#QuickRNK {background:#f1ddcf; color:#8b5735; border:1px solid #d6af91;}
        QPushButton#QuickRNK:hover {background:#e9ceb8; border-color:#bc835c;}
        QPushButton#OrderType {background:#ebe0d1; color:#52657a; border:1px solid #d4c2a8;}
        QPushButton#OrderType:hover {background:#e1d3c0;}
        QWidget#FloatingPrice {background:transparent; border:0;}
        QLineEdit#FloatingPriceInput {
            background:rgba(255,250,242,0.92); color:#2d455c; border:1px solid #ccb89e;
        }
        QLineEdit#FloatingPriceInput:focus {background:#fffaf2; border-color:#bc8b52;}
        QLabel#FloatingPriceLabel {background:transparent;}
        QFrame#BookHead {background:#eae0d2; border:1px solid #d2bea3;}
        QLabel#BookName {color:#294158;}
        QLabel#BookPages {color:#a26c34;}
        QCheckBox#BookSelect {color:#6b7a8d;}
        QFrame#PoolOverviewGroup {background:#f8f1e7; border:1px solid #d8c7af;}
        QFrame#PoolOverviewBook {background:#fbf7ef; border:1px solid #d7c7ae;}
        QFrame#PoolOverviewBook:hover {border:2px solid #bc8b52;}
        QMenu#OrdersHoverMenu {background:#fffaf2; border:1px solid #d4c3aa; border-top:2px solid #c89252;}
        QMenu#OrdersHoverMenu::item {color:#2d465d;}
        QMenu#OrdersHoverMenu::item:selected {background:#efe4d4; color:#8a6129;}
        QTabWidget#OrderTrackTabs::pane {background:#fbf7ef; border:1px solid #d1c0a9;}
        QProgressBar {background:#e7dccd;}
        QProgressBar::chunk {background:#6fa88a;}

        /* V4.35: complete light-mode coverage for interactive components. */
        QWidget#StandaloneHeader {
            background:#e9dcc8; border:1px solid #cbb89d; border-bottom:0;
        }
        QWidget#StandaloneHeader:hover {background:#e4d4bd; border-color:#b9986c;}
        QLabel#StandaloneName {color:#2e455e; background:transparent;}
        QLabel#StandalonePages {color:#87633e; background:transparent;}
        QWidget#StandaloneQuantities {border-color:#c7b79f;}
        QWidget#StandaloneCounterSB {background:#ddd4ee;}
        QWidget#StandaloneCounterRNK {background:#edd0b8;}
        QWidget#StandaloneCounterSB QLabel#StandaloneSB,
        QWidget#StandaloneCounterRNK QLabel#StandaloneRNK,
        QLabel#StandaloneCount {color:#2d4055;}
        QWidget#StandaloneCounterSB QPushButton#StandaloneStep {
            background:#a494cb; color:#1f1d3d; border:0;
        }
        QWidget#StandaloneCounterRNK QPushButton#StandaloneStep {
            background:#c99673; color:#422910; border:0;
        }
        QWidget#StandaloneCounterSB QPushButton#StandaloneStep:hover {background:#8975b8; color:white;}
        QWidget#StandaloneCounterRNK QPushButton#StandaloneStep:hover {background:#ba7d55; color:white;}
        QPushButton#OrdersSubnav[orderStage="havuz"] {color:#93632a; background:transparent;}
        QPushButton#OrdersSubnav[orderStage="aktif"] {color:#326b97; background:transparent;}
        QPushButton#OrdersSubnav[orderStage="tamamlandi"] {color:#267a5d; background:transparent;}
        QPushButton#OrdersSubnav[orderStage="havuz"]:hover {
            background:#eedcc1; color:#704b23;
        }
        QPushButton#OrdersSubnav[orderStage="aktif"]:hover {
            background:#dcebf3; color:#215778;
        }
        QPushButton#OrdersSubnav[orderStage="tamamlandi"]:hover {
            background:#d8ebdd; color:#1f694f;
        }
        QPushButton#OrdersSubnav[orderStage="havuz"]:checked {
            background:#e5cba7; color:#61401c; border-bottom:3px solid #b8874b;
        }
        QPushButton#OrdersSubnav[orderStage="aktif"]:checked {
            background:#d2e3ef; color:#244d6a; border-bottom:3px solid #5a99c3;
        }
        QPushButton#OrdersSubnav[orderStage="tamamlandi"]:checked {
            background:#cfe6d8; color:#235e49; border-bottom:3px solid #60a77e;
        }
        QFrame#OrderToolbar QLineEdit#OrderSearch {
            background:#fffbf4; color:#2a4059; border:1px solid #cbb99e;
        }
        QFrame#OrderToolbar QLineEdit#OrderSearch:hover {
            background:#fffdf8; border-color:#b79c79;
        }
        QFrame#OrderToolbar QLineEdit#OrderSearch:focus {
            background:#fffdf8; border:2px solid #c79556;
            selection-background-color:#ead1a9; selection-color:#223b54;
        }
        QPushButton#CopyCode {
            background:#efe7da; color:#2d445a; border:1px solid #c7b69c;
            text-align:left;
        }
        QPushButton#CopyCode:hover {background:#e5d9c7; color:#213d55; border-color:#ae9169;}
        QPushButton#CopyCode:pressed {background:#dbcbb5;}
        QFrame#OrderRow[orderStatus="havuz"],
        QFrame#OrderRow[orderStatus="aktif"],
        QFrame#OrderRow[orderStatus="tamamlandi"] {
            background:#faf5ed; border-top:1px solid #d7c6ad;
            border-right:1px solid #d7c6ad; border-bottom:1px solid #d7c6ad;
        }
        QFrame#OrderRow[orderStatus="havuz"] {border-left:3px solid #bb995f;}
        QFrame#OrderRow[orderStatus="aktif"] {border-left:3px solid #6a9fbf;}
        QFrame#OrderRow[orderStatus="tamamlandi"] {border-left:3px solid #77ae92;}
        QFrame#OrderRow[orderStatus="havuz"]:hover {background:#f5e9d7; border-color:#b99a71;}
        QFrame#OrderRow[orderStatus="aktif"]:hover {background:#edf3f6; border-color:#83a8c2;}
        QFrame#OrderRow[orderStatus="tamamlandi"]:hover {background:#e8f2e9; border-color:#81b498;}
        QFrame#OrderRow[orderSelected="true"],
        QFrame#OrderRow[orderSelected="true"]:hover {
            background:#ede4f5; border:2px solid #9e7cb9;
        }
        QFrame#OrderRow[orderRecent="true"],
        QFrame#OrderRow[orderRecent="true"]:hover {
            background:#e0eef4; border:2px solid #70a9c8;
        }
        QFrame#OrderRow[orderFocused="true"] {border:2px solid #b8894e;}
        QFrame#OrderRow[orderSelected="true"][orderRecent="true"] {
            background:#e7e1f2; border:2px solid #a181bf;
        }
        QLabel#OrderID, QLabel#OrderMeta, QLabel#OrderMetrics,
        QLabel#OrderProgressCaption, QLabel#OrderProgressNumber {color:#2e455a;}
        QLabel#OrderDoneTag {background:#d6ecdf; color:#2c7356; border:1px solid #8dbc9f;}
        QLabel#OrderDoneDate {color:#38795e;}
        QProgressBar#ReadyProgress, QProgressBar#BoxProgress {background:#dce2e2;}
        QProgressBar#ReadyProgress::chunk {background:#78afe2;}
        QProgressBar#BoxProgress::chunk {background:#79bea0;}
        QPushButton#DetailAction, QToolButton#MoreActions {
            background:#efe6d7; color:#2b455e; border:1px solid #cbb69a;
        }
        QPushButton#DetailAction:hover, QToolButton#MoreActions:hover {
            background:#e2d3be; color:#23415b; border-color:#ae8f67;
        }
        QPushButton#DetailAction:disabled, QToolButton#MoreActions:disabled {
            background:#eee8dd; color:#a09689;
        }
        QMenu#OrderActionsMenu {background:#fffaf2; border:1px solid #d2c0a9;}
        QMenu#OrderActionsMenu::item {color:#294257;}
        QMenu#OrderActionsMenu::item:selected {background:#ebddca; color:#4b3621;}
        QMenu#OrderActionsMenu::separator {background:#d7c5b0;}
        QDialog#OrderTrackTabsWindow, QDialog#OrderTrackWindow {background:#f6f0e6;}
        QFrame#TrackTabsHeader {background:#eee2d0; border:1px solid #cdb99d;}
        QLabel#TrackTabsHeading {color:#2d4b64;}
        QLabel#TrackTabsHelp {color:#687a89;}
        QLabel#TrackTabsCount {background:#f9f1e5; color:#36516a; border:1px solid #d0bda3;}
        QTabWidget#OrderTrackTabs::pane {
            background:#faf5ec; border:1px solid #cfbca0;
        }
        QTabBar#OrderTrackTabBar::tab {
            background:#e9dcc9; color:#2a4860; border:1px solid #c6b297;
            border-bottom:2px solid #c6b297;
        }
        QTabBar#OrderTrackTabBar::tab:hover {
            background:#decab0; color:#25435b; border-color:#a98a60;
        }
        QTabBar#OrderTrackTabBar::tab:selected {
            background:#d7e5ec; color:#25435b; border:1px solid #8eafc3;
            border-bottom:3px solid #5e91ad;
        }
        QFrame#TrackActionToolbar {background:#f3e8d9; border:1px solid #c7af8f;}
        QLabel#TrackActionsHeading, QLabel#TrackControlsCaption {color:#36566f;}
        QLabel#TrackActionLabel {color:#36556d; background:transparent;}
        QPushButton#TrackSelectAllToggle, QPushButton#TrackUnpreparedToggle, QPushButton#TrackUnboxedToggle {
            background:#e9dfcf; color:#304b62; border:1px solid #bfa98b;
            min-height:0; max-height:44px;
        }
        QPushButton#TrackSelectAllToggle:hover, QPushButton#TrackUnpreparedToggle:hover, QPushButton#TrackUnboxedToggle:hover {
            background:#deceb9; color:#263f56; border-color:#a78c68;
        }
        QPushButton#TrackSelectAllToggle:checked {
            background:#d9c6ea; color:#533d73; border:1px solid #ac91c5;
        }
        QPushButton#TrackSelectAllToggle:checked:hover {background:#cdb6e2;}
        QPushButton#TrackUnpreparedToggle:checked, QPushButton#TrackUnboxedToggle:checked {
            background:#f1d6a7; color:#785123; border:1px solid #c7a06b;
        }
        QPushButton#TrackUnpreparedToggle:checked:hover, QPushButton#TrackUnboxedToggle:checked:hover {background:#ebc68d;}
        QFrame#TrackActionReady {background:#e9e2f3; border:1px solid #b6a3d0;}
        QFrame#TrackActionReady:hover {background:#e0d4f1; border-color:#9d7bc6;}
        QFrame#TrackActionBoxed:hover {background:#c9e7da; border-color:#67a58c;}
        QFrame#TrackActionBoxed {background:#def0e9; border:1px solid #8cbfad;}
        QPushButton#PdfAction, QPushButton#TrackPdfButton {
            background:#e4e6e1; color:#2c4c63; border:1px solid #b4b9ae;
        }
        QPushButton#PdfAction:hover, QPushButton#TrackPdfButton:hover {
            background:#d2dfdb; border-color:#7ba59f;
        }
        QFrame#TrackBookCard {background:#fbf7ef; border:1px solid #d7c5a8;}
        QFrame#TrackBookCard:hover {background:#f3ebdd; border:1px solid #bfa076;}
        QFrame#TrackBookCard[trackSelected="true"] {background:#eee6f4; border:2px solid #af91c8;}
        QFrame#TrackBookCard[trackRecent="true"] {background:#e8f1f3; border:2px solid #81adbd;}
        QFrame#TrackBookCard[trackSelected="true"][trackRecent="true"] {
            background:#e9e4f1; border:2px solid #a789bf;
        }
        QWidget#TrackControlZone, QWidget#TrackCoverZone {background:transparent;}
        QFrame#TrackZoneDivider {background:#cfbfaa;}
        QLabel#TrackBookName {color:#30465d;}
        QLabel#TrackBookInfo {color:#6e7984;}
        QLabel#TrackCode {background:#efe5d5; color:#976b36; border:1px solid #d1b998;}
        QPushButton#TrackPrintFilter {background:#e9dfcf;color:#30465d;border:1px solid #b0a08c;}
        QPushButton#TrackPrintFilter:hover {background:#d8c6ad;border-color:#8c765c;}
        QPushButton#TrackPrintFilter:checked {background:#c4d9ed;color:#183f65;border:2px solid #497ba5;}
        QPushButton#TrackPrintFilter:focus {border:2px solid #29445d;}
        QLabel#TrackVariantTitleSB {color:#242930;}
        QFrame#TrackVariantSB,QFrame#PoolVariantSB {background:#e4e7eb;border:1px solid #8e98a2;}
        QLabel#TrackVariantTitleRNK {color:#8a4c20;}
        QFrame#TrackVariantRNK,QFrame#PoolVariantRNK {background:#f8e7d3;border:1px solid #c39361;}
        QLabel#TrackVariantAmount, QLabel#TrackStepLabel {color:#425a72;}
        QLabel#TrackStepCount {background:#fffaf2; color:#29445d; border:1px solid #c9b69a;}
        QPushButton#TrackStep {background:#e5d8c5; color:#29465e; border:1px solid #c9b397;}
        QPushButton#TrackStep:hover {background:#d7c3a8; border-color:#a7885f;}
        QPushButton#TrackStep:disabled {background:#eee9df; color:#999b93; border-color:#d4caba;}
        QLabel#TrackFilterEmpty {background:#f5eee2; border:1px dashed #c9ad89; color:#516a7b;}
        QFrame#TrackVariantSB {background:#ece5f7; border:1px solid #baabda;}
        QFrame#TrackVariantRNK {background:#f6e6d9; border:1px solid #d8ab8a;}
        QPushButton#TrackBulkPositive {background:#a8dcc2; color:#245540; border:1px solid #76b594;}
        QPushButton#TrackBulkPositive:hover {background:#8dceb0; color:#214e3b;}
        QPushButton#TrackBulkNegative {background:#e2e9e9; color:#395669; border:1px solid #adc0c5;}
        QPushButton#TrackBulkNegative:hover {background:#d1dfe1; color:#305265;}
        QPushButton#TrackBulkPositive:disabled, QPushButton#TrackBulkNegative:disabled {
            background:#eee9df; color:#a39d91; border:1px solid #d5cabc;
        }
        QCheckBox::indicator:unchecked {background:#fffaf2; border:1px solid #9d9b90;}
        QCheckBox::indicator:checked {background:#bd9665; border:1px solid #9f7747;}

        /* V4.36: son açık tema kaçakları ve takvim/detay iyileştirmeleri. */
        QPushButton#SmallAction, QPushButton#CalendarArrow,
        QPushButton#AnalyticsExport, QPushButton#SettingsNav,
        QPushButton#ArchiveLoadMore {
            background:#efe5d6; color:#2d455b; border:1px solid #c8b79e;
        }
        QPushButton#SmallAction:hover, QPushButton#CalendarArrow:hover,
        QPushButton#AnalyticsExport:hover, QPushButton#SettingsNav:hover,
        QPushButton#ArchiveLoadMore:hover {
            background:#e5d8c6; color:#213e56; border-color:#ae9168;
        }
        QDialog#DatePickerDialog {
            background:#f6f0e6; color:#294158; border:1px solid #cfbea6;
        }
        QLabel#CalendarTitle {color:#24435b; font-size:15px; font-weight:900;}
        QLabel#CalendarHelp, QLabel#CalendarSelection {color:#5d7186;}
        QLabel#CalendarMonth {color:#28445d; font-size:13px; font-weight:900;}
        QLabel#CalendarWeekday {color:#6f8093; font-weight:800;}
        QPushButton#CalendarArrow {
            background:#efe5d6; color:#32506a; border:1px solid #c8b69f; border-radius:10px;
        }
        QPushButton#CalendarArrow:hover {background:#e2d3bd; border-color:#ae8d63;}
        QPushButton#CalendarDay {
            background:#fbf7ef; color:#2f4860; border:1px solid #d3c5b0; border-radius:10px;
            font-weight:800;
        }
        QPushButton#CalendarDay:hover {background:#f2e7d7; border-color:#bc9159;}
        QPushButton#CalendarDay[otherMonth="true"] {
            background:#f3ecdf; color:#a1937f; border:1px solid #e0d3c0;
        }
        QPushButton#CalendarDay[hasOrder="true"] {
            background:#d8ece2; color:#285d4a; border:2px solid #80c5a2;
        }
        QPushButton#CalendarDay[selectedDay="true"] {
            background:#ead6b8; color:#5f411a; border:2px solid #cc9959;
        }
        QPushButton#CalendarDay[hasOrder="true"][selectedDay="true"] {
            background:#dbe8d8; color:#36533f; border:2px solid #b28a57;
        }
        QLabel#CalendarMarker {color:#4da57d;}
        QDialog#OrderEditWindow, QDialog#OrderTrackWindow, QDialog#OrderTrackTabsWindow {
            background:#f6f0e6;
        }
        QFrame#OrderEditPanel, QFrame#OrderEditBookRow,
        QFrame#OrderArchiveHeader, QFrame#OrderArchiveCard {
            background:#fbf7ef; border:1px solid #d6c6ae;
        }
        QFrame#OrderEditBookRow:hover, QFrame#OrderArchiveCard:hover {
            background:#f2e8da; border-color:#ba8f5a;
        }
        QLabel#OrderEditSection {color:#48627c;}
        QLabel#OrderEditPlatform {
            background:#dfeaf0; color:#254d6b; border:1px solid #adc0cd;
        }
        QComboBox#OrderBookSearch {
            background:#fffaf2; color:#294158; border:1px solid #ccb79d;
        }
        QComboBox#OrderBookSearch:hover {background:#f6efe3; border-color:#b99261;}
        QComboBox#OrderBookSearch:focus {border:2px solid #c79556;}
        QFrame#PoolBookRow:hover {background:#f1e8da; border:1px solid #b58d5c;}
        QFrame#PoolBookRow[poolRecent="true"] {background:#e6f0ef; border:1px solid #8eb8b1;}
        QPushButton#AccountingPaidAction:disabled, QPushButton#AccountingUnpaidAction:disabled {
            background:#eee6da; color:#a19789; border:1px solid #d2c4b0;
        }
        QPushButton#AccountingDay[selectedDay="true"] {border:3px solid #bc8b52;}
        QPushButton#AccountingDay[outsideMonth="true"] {
            background:#f3ecdf; color:#a1937f; border:1px solid #e0d3c0;
        }
        QPushButton#AccountingDay[selectedDay="true"][accountState="done"] {border:3px solid #8d671f;}
        QPushButton#AccountingDay[selectedDay="true"][accountState="paid"] {border:3px solid #4678a6;}
        QPushButton#AccountingDay[selectedDay="true"][accountState="active"] {border:3px solid #8c6f46;}
        QPushButton#AccountingDay[accountState="review"],QPushButton#AccountingDay[selectedDay="true"][accountState="review"] {border:3px dashed #946122;}
        QPushButton#AccountingAdjustmentCard {background:#fff0d8;color:#3e3529;border:2px solid #a77b43;}
        QPushButton#AccountingAdjustmentCard:hover {background:#f2dfbf;border-color:#785323;}
        QPushButton#DetailAction:pressed, QToolButton#MoreActions:pressed,
        QPushButton#SmallAction:pressed, QPushButton#CalendarArrow:pressed {
            background:#dcc9b2;
        }
        QFrame#OrderRightPanel {background:#f6efe4; border:1px solid #c8b89f;}
        QFrame#OrderProgressGroup {background:#fcf7ef; border:1px solid #d3c5b1;}
        QPushButton#DetailAction, QToolButton#MoreActions {
            background:#efe6d7; color:#2b455e; border:1px solid #cbb69a;
        }
        QPushButton#DetailAction:hover, QToolButton#MoreActions:hover {
            background:#e5d7c3; color:#23415b; border-color:#ae8f67;
        }
        QPushButton#OrderPoolCTA:disabled, QPushButton#OrderPrintCTA:disabled {
            background:#eee6da; color:#a19789; border:1px solid #d2c4b0;
        }
                QFrame#OrderRightPanel {border-color:#c8b89f;}
        /* v1.1: book overview popup must not inherit the dark-mode white
           labels and dark card backgrounds when app theme is light. */
        QDialog#BookPoolDialog {background:#f6f1e8;color:#243a51;}
        QFrame#BookPoolToolbar {background:#fffaf3;border:1px solid #d7c7af;}
        QFrame#PoolBookRow {background:#fffaf3;border:1px solid #cdbba3;}
        QFrame#PoolBookRow:hover {background:#f5ecde;border:1px solid #b99567;}
        QFrame#PoolBookRow[poolRecent="true"] {background:#e5f0f5;border:2px solid #6aa6c9;}
        QLabel#PoolBookName {color:#243a51;}
        QLabel#PoolBookInfo {color:#53677b;}
        QLabel#PoolQuantityPill {color:#704e1c;background:#f4e4c5;border:1px solid #d0ae74;}
        QFrame#PoolVariantSB {background:#e4e7eb;border:1px solid #8e98a2;}
        QFrame#PoolVariantRNK {background:#f8e7d3;border:1px solid #c39361;}
        QLabel#PoolVariantTitle {color:#2b4058;}
        QLabel#PoolVariantCount {color:#334961;}
        QLabel#PoolMiniLabel {color:#4e647b;}
        QLabel#PoolMiniValue {color:#23394f;background:#f9f6ef;border:1px solid #bfad95;}
        QFrame#PoolOrderLinks {background:#f2e9dc;border:1px solid #d0bea4;}
        QLabel#PoolLinksTitle {color:#35546e;}
        QPushButton#PoolOrderLink {color:#264660;background:#dce9f0;border:1px solid #aac4d6;}
        QPushButton#PoolOrderLink:hover {color:#16394f;background:#c4dce9;border-color:#7da7c5;}
        QLabel#PoolActiveScope {color:#28644d;background:#d9e9dd;border:1px solid #90bea4;}
        QLabel#BookPoolTitle,QLabel#OrderMetrics {color:#243a51;}
        QLabel#Muted {color:#526b80;}
        QPushButton#StaffThemeSwitch:checked {background:#c3dbe9;color:#1d475f;border:1px solid #78a5c4;}
        QPushButton#StaffThemeSwitch {background:#e2d9ca;color:#2b4560;border:1px solid #b9a48a;}
        QPlainTextEdit#OrderNoteInput {background:#fffaf3;color:#23384f;border:1px solid #b5a18a;placeholder-text-color:#687887;selection-background-color:#bad8e9;selection-color:#203c52;}
        QPlainTextEdit#OrderNoteInput:focus {border-color:#688eae;}
        QListView#OrderBookSuggestions {background:#fffaf3;color:#23384f;border:1px solid #7d9bb1;selection-background-color:#c8dfea;selection-color:#17394f;}
        QListView#OrderBookSuggestions::item {background:#fffaf3;color:#23384f;}
        QListView#OrderBookSuggestions::item:selected,QListView#OrderBookSuggestions::item:hover {background:#c8dfea;color:#17394f;}
        QFrame#OrderEditBookRow QSpinBox#OrderEditQty {background:#fffaf3;color:#23384f;border-color:#7d9bb1;}
        QFrame#OrderEditBookRow QLineEdit#OrderEditQtyText {color:#23384f;}
        QFrame#EditPortraitCard {background:#fbf7ef;border-color:#c6b8a4;}
        QLabel#EditPortraitName {color:#23384f;}
        QLabel#EditPortraitPages {color:#48627c;}
        QLabel#EditPortraitPdf {background:#e7eef3;color:#23384f;border-color:#9eb3c5;}
        QFrame#EditCountSB {background:#ddd4ee;}
        QFrame#EditCountRNK {background:#edd0b8;}
        QLabel#EditCountTag {color:#283e55;}
        QFrame#EditPortraitCard QLabel#EditQuantityField {background:#fffaf3;color:#23384f;border-color:#7d9bb1;selection-background-color:#c8dfea;selection-color:#17394f;}
        QFrame#EditPortraitCard QLabel#EditQuantityField:disabled {background:#eee6da;color:#605e58;}
        QPushButton#EditPortraitRemove {background:#f3dce0;color:#762d43;border-color:#ce9eaa;}
        QSpinBox#OrderEditQty {color:#23384f;background:#fffaf3;}
        QLineEdit#OrderBookSearch {color:#23384f;background:#fffaf3;border-color:#7d9bb1;}
        QLineEdit#OrderEditQtyText {color:#23384f;background:transparent;border:0;padding:0;margin:0;min-height:0;}
        QLineEdit#OrderEditQtyText:disabled {color:#818181;}
        QPushButton#OrderEditQtyStep {background:#e5edf3;color:#23384f;border-color:#7d9bb1;}
        QPushButton#OrderEditQtyStep:hover {background:#c7dfed;}
        QPushButton#OrderEditQtyStep:disabled {background:#e2e1dc;color:#818181;}
        QFrame#ProductionMetric {background:#fffaf3;border:1px solid #c6b8a4;}
        QFrame#ProductionMetric[productionTone="remaining"] {background:#fff0d7;border:1px solid #ce9a56;border-left:3px solid #bf7e26;}
        QFrame#ProductionMetric[productionTone="print"] {background:#f2eafb;border:1px solid #b49bcf;border-left:3px solid #8b6aba;}
        QFrame#ProductionMetric[productionTone="packing"] {background:#e5f3e9;border:1px solid #87b59a;border-left:3px solid #449264;}
        QLabel#ProductionMetricCaption,QLabel#ProductionMetricDetail {color:#4a6074;}
        QLabel#ProductionMetricValue {color:#253d56;}
        QLabel#ProductionMetricValue[productionTone="remaining"] {color:#935709;}
        QLabel#ProductionMetricValue[productionTone="print"] {color:#67449d;}
        QLabel#ProductionMetricValue[productionTone="packing"] {color:#246e47;}
        '''
    # Koyu tema tamamen temel QSS üzerinden uygulanır; eski açık tema
    # bloğunun bu yoldan kazara yüklenmesini önlüyoruz.
    return ''


def colorblind_enabled():
    from PySide6.QtWidgets import QApplication
    app=QApplication.instance()
    return bool(app and app.property('alfa_colorblind'))


def colorblind_styles(light=False):
    """Independent accessibility overlay: strongly contrasting status colors."""
    panel, hover, ink = ('#d4f4ff','#a9eaff','#00466c') if light else ('#103650','#12536a','#00e5ff')
    packed, warning = ('#005b8c','#755000') if light else ('#00dfff','#ffed00')
    yellow_bg,yellow_text=('#fff3a0','#503600') if light else ('#393b0a','#fff56a')
    return f"""
QFrame#OrderRow[orderStatus="tamamlandi"],
QFrame#OrderRow[orderStatus="tamamlandi"][orderRecent="true"],
QFrame#OrderRow[orderStatus="tamamlandi"][orderSelected="true"],
QFrame#OrderRow[orderStatus="tamamlandi"][orderFocused="true"],
QFrame#OrderRow[orderStatus="tamamlandi"][orderSelected="true"][orderRecent="true"] {{
    background:{panel};border:2px solid {packed};border-left:5px solid {packed};
}}
QFrame#OrderRow[orderStatus="tamamlandi"]:hover,
QFrame#OrderRow[orderStatus="tamamlandi"][orderRecent="true"]:hover,
QFrame#OrderRow[orderStatus="tamamlandi"][orderSelected="true"]:hover,
QFrame#OrderRow[orderStatus="tamamlandi"][orderFocused="true"]:hover,
QFrame#OrderRow[orderStatus="tamamlandi"][orderSelected="true"][orderRecent="true"]:hover {{
    background:{panel};border:2px solid {packed};border-left:5px solid {packed};
}}
QLabel#OrderDoneTag,QLabel#OrderStatusBadgeDone,QLabel#OrderPlatformDone {{
    background:#00dfff;color:#082332;border:2px solid #005477;font-weight:900;
}}
QLabel#OrderDoneDate {{color:{ink};font-weight:900;}}
QFrame#OrderArchiveHeader {{background:{panel};border:2px solid {packed};}}
QPushButton#OrdersSubnav[orderStage="tamamlandi"] {{color:{ink};border-color:{packed};}}
QPushButton#OrdersSubnav[orderStage="tamamlandi"]:hover,
QPushButton#OrdersSubnav[orderStage="tamamlandi"]:checked {{
    background:#00dfff;color:#082332;border:2px solid #005477;
}}
QProgressBar#ReadyProgress::chunk {{background:{warning};}}
QProgressBar#BoxProgress::chunk {{background:{packed};}}
QFrame#TrackActionBoxed {{background:{panel};border:2px solid {packed};}}
QFrame#TrackActionBoxed:hover {{background:{hover};border:2px solid {packed};}}
QPushButton#Success:enabled,QPushButton#TrackBulkPositive:enabled {{
    background:#00dfff;color:#082332;border:2px solid #005477;font-weight:900;
}}
QPushButton#Success:enabled:hover,QPushButton#TrackBulkPositive:enabled:hover {{
    background:#83f1ff;color:#082332;border:2px solid #00a7d2;
}}
QFrame#TrackActionReady QPushButton#TrackBulkPositive:enabled {{
    background:#ffdf32;color:#332800;border:2px solid #c49a00;
}}
QFrame#TrackActionReady QPushButton#TrackBulkPositive:enabled:hover {{
    background:#fff48a;color:#332800;border:2px solid #c49a00;
}}
QFrame#ProductionMetric[productionTone="packing"] {{background:{panel};border:2px solid {packed};}}
QLabel#ProductionMetricValue[productionTone="packing"] {{color:{ink};font-weight:900;}}
QFrame#ProductionMetric[productionTone="remaining"],
QFrame#ProductionMetric[productionTone="print"] {{background:{yellow_bg};border:2px solid {warning};}}
QLabel#ProductionMetricValue[productionTone="remaining"],
QLabel#ProductionMetricValue[productionTone="print"] {{color:{yellow_text};font-weight:900;}}
QPushButton#OrderNoticeInline {{background:#ffed00;color:#292200;border:2px solid #755000;font-weight:900;font-size:14px;padding:10px;}}
QLabel#OrderReviewHeading {{background:#ffed00;color:#292200;border:2px solid #755000;font-size:17px;font-weight:900;padding:12px;border-radius:8px;}}
QLabel#OrderReviewNew {{background:#00dfff;color:#082332;border:2px solid #005477;font-weight:900;padding:9px;border-radius:6px;}}
QLabel#OrderReviewOld {{background:#ffdf32;color:#3d2c00;border:2px solid #755000;font-weight:850;padding:9px;border-radius:6px;}}
QLabel#OrderReviewNote {{background:#fff17a;color:#302400;font-weight:900;padding:9px;border-radius:6px;}}
QPushButton#OrderReviewConfirm:enabled {{background:#ffed00;color:#292200;border:2px solid #755000;font-weight:900;padding:9px;}}
"""


# WCAG 2.2 / WCAG2ICT 1.4.1, 1.4.3 and 1.4.11. Treat small text as
# 4.5:1 and meaningful edges/graphics as 3:1, across each theme's surfaces.
ACCESSIBLE_SURFACES = {
    False: ('#0d1927', '#31465b'),
    True: ('#ffffff', '#d7e1ea'),
}


# Machado, Oliveira & Fernandes (2009), DOI 10.1109/TVCG.2009.113.
# Supplementary checks in linear sRGB. Never filter cover artwork or the display.
_PROTAN = (
    ((.458064,.679578,-.137642),(.092785,.846313,.060902),(-.007494,-.016807,1.024301)),
    ((.152286,1.052583,-.204868),(.114503,.786281,.099216),(-.003882,-.048116,1.051998)),
)


@lru_cache(maxsize=4096)
def _linear_rgb(color):
    rgb = (int(color[i:i+2],16)/255 for i in (1,3,5))
    return tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb)


def _luminance(rgb):
    return sum(v*w for v,w in zip(rgb,(.2126,.7152,.0722)))


def relative_luminance(color):
    return _luminance(_linear_rgb(color))


def _ratio(a,b):
    return (max(a,b)+.05)/(min(a,b)+.05)


def contrast_ratio(first, second):
    return _ratio(relative_luminance(first),relative_luminance(second))


@lru_cache(maxsize=4096)
def _protan_levels(color):
    rgb = _linear_rgb(color)
    return (_luminance(rgb), *(_luminance(
        max(0,min(1,sum(x*y for x,y in zip(row,rgb)))) for row in matrix
    ) for matrix in _PROTAN))


def minimum_protan_contrast(first, second):
    """Minimum of original WCAG ratio and simulations at severities 0.5 and 1."""
    return min(_ratio(a,b) for a,b in zip(_protan_levels(first),_protan_levels(second)))


def _linear_mix(first,second,amount):
    def encode(v):
        return round(255*(12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055))
    return '#%02x%02x%02x'%tuple(encode(a+(b-a)*amount)
                                for a,b in zip(_linear_rgb(first),_linear_rgb(second)))


def _mix_color(first, second, amount):
    rgb = [round(int(first[i:i+2],16)*(1-amount)+int(second[i:i+2],16)*amount)
           for i in (1,3,5)]
    return '#%02x%02x%02x'%tuple(rgb)


@lru_cache(maxsize=2048)
def _contrast_fit(color, backgrounds, minimum):
    def score(candidate):
        return min(minimum_protan_contrast(candidate,bg) for bg in backgrounds)
    if score(color)>=minimum:
        return color
    end=max(('#ffffff','#000000'),key=score)
    low,high=0.,1.
    for _ in range(16):
        mid=(low+high)/2
        if score(_linear_mix(color,end,mid))>=minimum:
            high=mid
        else:
            low=mid
    return _linear_mix(color,end,high)


def contrast_color(color, background, minimum=4.5):
    return _contrast_fit(color,(background,),minimum)


def accessible_ink(color, light, minimum=4.5, background=None):
    # Bound all three fill families, including saturated warning and status panels.
    surfaces = (background,) if background else (
        ACCESSIBLE_SURFACES[light][1], *(
            ('#ffe29a','#c2ebff') if light else ('#57420b','#064767')))
    return _contrast_fit(replace_red_green(color),surfaces,minimum)


def accessible_status_colors(light=False):
    # Blue and gold plus shapes and words. These edges pass 3:1 against the
    # high-contrast base surfaces; text colors pass 4.5:1.
    return {
        'blue': '#005b8c' if light else '#9be7ff',
        'gold': '#755000' if light else '#ffe36a',
        'ink': '#152335' if light else '#f5f8ff',
        'muted': '#374e65' if light else '#c6d6e5',
        'surface': ACCESSIBLE_SURFACES[light][0],
        'selected': '#005b8c' if light else '#b8eaff',
        'selected_ink': '#ffffff' if light else '#102237',
    }


def accessible_base_styles(styles, light=False):
    """Keep all QSS geometry and selectors; constrain base surface luminance.

    Theme color definitions are normalized by role, including color declarations
    in gradients, selection states, input controls and disabled controls. Explicit
    semantic overlays and painter colors are specified separately. No book artwork,
    application data, or stylesheet URLs are modified.
    """
    import re
    from functools import lru_cache
    surface,limit=ACCESSIBLE_SURFACES[light]
    status=accessible_status_colors(light)
    token=re.compile(r'#[0-9a-fA-F]{6}(?![0-9a-fA-F])|#[0-9a-fA-F]{3}(?![0-9a-fA-F])|rgba?\(\s*\d+\s*,\s*\d+\s*,\s*\d+(?:\s*,\s*[\d.]+)?\s*\)|\b(?:white|black)\b',re.I)
    @lru_cache(maxsize=4096)
    def transform(raw,role):
        low=raw.lower()
        if low in ('white','black'):color={'white':'#ffffff','black':'#000000'}[low]
        elif low.startswith('#'):
            color=low if len(low)==7 else '#'+''.join(c*2 for c in low[1:])
        else:
            parts=low[low.index('(')+1:-1].split(',')
            channels=[int(v) for v in parts[:3]]
            if max(channels)>255:return raw
            if len(parts)==4 and float(parts[3])==0:return raw
            color='#%02x%02x%02x'%tuple(channels)
        if role=='selected_bg':return status['selected']
        if role=='selected_fg':return status['selected_ink']
        if role=='surface':
            # Preserve tonal hierarchy within the background band. In light
            # mode the original brighter colors remain nearer white.
            # Preserve warm/cool status cues instead of collapsing every fill to grey-blue.
            import colorsys
            hue, saturation, value = colorsys.rgb_to_hsv(
                *(int(color[i:i+2],16)/255 for i in (1,3,5)))
            amount = relative_luminance(color)
            if saturation > .25 and value > .18:
                warm = hue*360 < 72 or hue*360 >= 320
                if warm:
                    start, end = ('#fffaf0','#ffe29a') if light else ('#251f12','#57420b')
                else:
                    start, end = ('#f3fbff','#c2ebff') if light else ('#0b1c30','#064767')
                return _mix_color(start,end,min(1,.24+(1-amount if light else amount*2.8)))
            return _mix_color(surface,limit,1-amount if light else min(1,amount*2.6))
        if role=='edge':return accessible_ink(color,light,3.2)
        return accessible_ink(color,light,4.7)

    def block(match):
        selectors,body=match.groups()
        graphic=any(marker in selectors for marker in ('::chunk','::handle','::indicator','::up-arrow','::down-arrow'))
        def declaration(m):
            prefix,prop,value=m.groups()
            if prop=='selection-background-color':role='selected_bg'
            elif prop=='selection-color':role='selected_fg'
            elif prop in ('color','placeholder-text-color'):role='text'
            elif prop.startswith('border') or prop in ('outline','outline-color'):role='edge'
            elif prop in ('background','background-color','alternate-background-color'):
                role='edge' if graphic else 'surface'
            else:return m.group(0)
            # A real image URL must never be rewritten (even if named white).
            if 'url(' in value.lower():return m.group(0)
            return prefix+token.sub(lambda x:transform(x.group(0),role),value)
        body=re.sub(r'(\b([a-z-]+)\s*:\s*)([^;}]+)',declaration,body)
        return selectors+'{'+body+'}'
    return re.sub(r'([^{}]+)\{([^{}]*)\}',block,styles)


def _accessible_indicator_asset(app, checked_ink):
    """Small generated PNG tick; Qt QSS supports image URLs on all supported PCs."""
    from PySide6.QtCore import Qt,QDir,QTemporaryDir
    from PySide6.QtGui import QPixmap,QPainter,QPen,QColor
    from pathlib import Path
    directory=getattr(app,'_alfa_accessible_icons',None)
    if directory is None:
        directory=QTemporaryDir()
        app._alfa_accessible_icons=directory
    if not directory.isValid():return ''
    path=Path(directory.path())/('check_'+checked_ink[1:]+'.png')
    if not path.exists():
        icon=QPixmap(13,13);icon.fill(Qt.GlobalColor.transparent)
        painter=QPainter(icon)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen=QPen(QColor(checked_ink),2.3,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen);painter.drawLine(2,6,5,9);painter.drawLine(5,9,11,3)
        painter.end()
        if not icon.save(str(path),'PNG'):return ''
    return QDir.fromNativeSeparators(str(path))


def accessible_control_styles(light=False, tick_path=''):
    p=accessible_status_colors(light)
    edge=p['blue'];focus=p['gold'];surface=p['surface'];ink=p['ink']
    selected=p['selected'];selected_ink=p['selected_ink']
    image=f'image:url("{tick_path}");' if tick_path else ''
    # A visible mark plus solid/outlined states; the color also meets the
    # non-text ratio. Higher specificity covers the compact CopyCheck control.
    return f"""
QCheckBox::indicator:unchecked,QCheckBox#CopyCheck::indicator:unchecked {{
    background:{surface};border:2px solid {edge};border-radius:3px;image:none;
}}
QCheckBox::indicator:checked,QCheckBox#CopyCheck::indicator:checked {{
    background:{selected};border:2px solid {edge};border-radius:3px;{image}
}}
QCheckBox::indicator:indeterminate,QCheckBox#CopyCheck::indicator:indeterminate {{
    background:{surface};border:3px dashed {focus};
}}
QCheckBox::indicator:focus,QCheckBox#CopyCheck::indicator:focus {{
    border:2px dashed {focus};
}}
QRadioButton::indicator:unchecked {{background:{surface};border:2px solid {edge};border-radius:8px;}}
QRadioButton::indicator:checked {{background:{selected};border:3px solid {edge};border-radius:8px;}}
QCheckBox:focus,QRadioButton:focus,QPushButton:focus,QToolButton:focus,QComboBox:focus,QLineEdit:focus,QSpinBox:focus,
QDoubleSpinBox:focus,QTextEdit:focus,QPlainTextEdit:focus,QAbstractItemView:focus {{
    border:2px dashed {focus};
}}
QPushButton:checked,QToolButton:checked,QTabBar::tab:selected,
QPushButton#Nav:checked,QPushButton#SettingsNav:checked,QPushButton#SettingsThemeOption:checked,
QPushButton#Segment:checked,QPushButton#OrderType:checked,QPushButton#InventoryModeTab:checked,
QPushButton#TrackSelectAllToggle:checked,QPushButton#TrackUnpreparedToggle:checked,
QPushButton#TrackUnboxedToggle:checked,QPushButton#TrackPrintFilter:checked,
QPushButton#OrdersSubnav:checked,QPushButton#StaffThemeSwitch:checked {{
    border-bottom:3px solid {edge};font-weight:900;
}}
QPushButton#Nav:focus,QPushButton#SettingsNav:focus,QPushButton#SettingsThemeOption:focus,
QPushButton#TrackPrintFilter:focus,QPushButton#OrdersSubnav:focus,
QLineEdit#OrderSearch:focus,QLineEdit#FloatingPriceInput:focus,QComboBox#OrderBookSearch:focus,
QPlainTextEdit#OrderNoteInput:focus, QTabBar#OrderTrackTabBar::tab:selected:focus {{
    border:2px dashed {focus};
}}
QAbstractItemView::item:selected {{background:{selected};color:{selected_ink};font-weight:800;}}
QLabel#HudCloud[connectionState="online"],QPushButton#HudCloud[connectionState="online"] {{color:{edge};}}
QLabel#HudCloud[connectionState="warning"],QPushButton#HudCloud[connectionState="warning"],
QLabel#HudCloud[connectionState="pending"],QPushButton#HudCloud[connectionState="pending"] {{color:{focus};}}
QLabel#HudCloud[connectionState="offline"],QPushButton#HudCloud[connectionState="offline"] {{color:{ink};border:2px dashed {focus};}}
QFrame#TrackVariantSB,QFrame#PoolVariantSB {{border:2px solid {edge};}}
QFrame#TrackVariantRNK,QFrame#PoolVariantRNK {{border:2px dashed {focus};}}
QProgressBar::chunk {{background:{edge};}}
QScrollBar::handle:vertical,QScrollBar::handle:horizontal {{background:{edge};}}
QLabel#OrderSelectedTag {{color:{edge};font-weight:900;}}
QPushButton#AccountingDay[accountState="paid"] {{border:2px solid {edge};}}
QPushButton#AccountingDay[accountState="done"] {{border:2px solid {focus};}}
QPushButton#AccountingDay[accountState="active"] {{border:2px dotted {edge};}}
QPushButton#AccountingDay[accountState="review"] {{border:2px dashed {focus};}}
QFrame#OrderRow[orderSelected="true"] {{border:3px solid {edge};}}
QFrame#OrderRow[orderFocused="true"] {{border:3px dashed {focus};}}
"""


def stage_styles(light=False):
    """Stage identity remains visible before a selection and on disabled actions."""
    gold, blue = ('#755000','#005477') if light else ('#ffe36a','#9be7ff')
    warm, cool = ('#fff3c2','#ddf5ff') if light else ('#40320e','#0b3855')
    rules = []
    for name, stage, edge, fill, action, ink, line in (
        ('TrackActionReady','hazir',gold,warm,'#ffdf32','#332800','dashed'),
        ('TrackActionBoxed','koli',blue,cool,'#004b78','#ffffff','solid'),
    ):
        group = 'QFrame#TrackActionToolbar QFrame#'+name
        focus = '#171717' if stage=='hazir' else '#ffffff'
        rules.append(f"""
{group}, {group}:hover {{background:{fill};border:2px {line} {edge};}}
{group} QPushButton#TrackBulkPositive:enabled,
QPushButton#TrackStep[stepStage="{stage}"]:enabled,
QPushButton[pendingStage="{stage}"]:checked {{
    background:{action};color:{ink};border:2px {line} {edge};font-weight:900;
}}
{group} QPushButton#TrackBulkPositive:disabled,
QLabel#TrackStepLabel[stepStage="{stage}"],
QLabel#TrackStepCount[stepStage="{stage}"] {{
    color:{edge};background:{fill};border:1px {line} {edge};border-radius:5px;
}}
{group} QPushButton#TrackBulkNegative:enabled {{background:{fill};color:{edge};border:1px solid {edge};}}
{group} QCheckBox {{color:{edge};background:transparent;}}
{group} QPushButton#TrackBulkNegative:focus {{border:2px dotted {edge};}}
{group} QPushButton#TrackBulkPositive:focus,QPushButton#TrackStep[stepStage="{stage}"]:focus {{
    border:2px dotted {focus};
}}
""")
    return ''.join(rules)


def apply_visual_preferences(config):
    """Apply saved independent mode to existing and newly created widgets."""
    from PySide6.QtWidgets import QApplication
    from tema import QSS
    app=QApplication.instance()
    name=config.get('tema','koyu')
    enabled=config.get('colorblind_mode',False) is True
    app.setProperty('alfa_theme',name)
    app.setProperty('alfa_colorblind',enabled)
    base=QSS+theme_styles(name)+static_completed_styles(name)+settings_hud_styles(name)
    if enabled:
        light=name=='acik'
        tick=_accessible_indicator_asset(app,accessible_status_colors(light)['selected_ink'])
        base=accessible_base_styles(base,light)+colorblind_styles(light)+accessible_control_styles(light,tick)+stage_styles(light)
    app.setStyleSheet(base+return_card_styles(name,enabled))
    from kart_siparis import refresh_accessible_order_widgets
    refresh_accessible_order_widgets()
    for widget in app.allWidgets():
        refresh=getattr(widget,'refresh_accessible_style',None)
        if refresh is not None:refresh()


def static_completed_styles(name):
    bg,edge=('#e8f2e9','#77ae92') if name=='acik' else ('#19302f','#468b78')
    selectors=[]
    for state in ('','[orderRecent="true"]','[orderSelected="true"]','[orderFocused="true"]','[orderSelected="true"][orderRecent="true"]'):
        selectors.extend(['QFrame#OrderRow[orderStatus="tamamlandi"]'+state,
                          'QFrame#OrderRow[orderStatus="tamamlandi"]'+state+':hover'])
    return ','.join(selectors)+f' {{background:{bg};border:1px solid {edge};border-left:4px solid {edge};}}'


def replace_red_green(styles):
    """Map red/green UI palette hues, preserving lightness and opacity.
    Does not alter book artwork or neutral/blue/purple/yellow colors.
    """
    import colorsys,re
    def mapped(r,g,b):
        h,l,s=colorsys.rgb_to_hls(r/255,g/255,b/255)
        hue=h*360
        if s<.15:return r,g,b
        if 72<=hue<174:target=195/360
        elif hue<22 or hue>=333:target=47/360
        else:return r,g,b
        return tuple(round(v*255) for v in colorsys.hls_to_rgb(target,l,s))
    def hex_color(match):
        value=match.group(1)
        r,g,b=(int(value[i:i+2],16) for i in (0,2,4))
        return '#%02x%02x%02x'%mapped(r,g,b)
    def rgb_color(match):
        r,g,b=(int(match.group(i)) for i in (2,3,4))
        if min(r,g,b)<0 or max(r,g,b)>255:return match.group(0)
        r,g,b=mapped(r,g,b)
        return f'{match.group(1)}({r},{g},{b}{match.group(5)})'
    styles=re.sub(r'#([0-9a-fA-F]{6})(?![0-9a-zA-Z_-])',hex_color,styles)
    return re.sub(r'\b(rgb|rgba)\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(,\s*[\d.]+)?\s*\)',
                  lambda m:rgb_color(m) if m.group(5) else rgb_color_with_no_alpha(m,mapped),styles)


def rgb_color_with_no_alpha(match,mapped):
    r,g,b=(int(match.group(i)) for i in (2,3,4))
    if min(r,g,b)<0 or max(r,g,b)>255:return match.group(0)
    return 'rgb(%d,%d,%d)'%mapped(r,g,b)


def accessible_ui_color(color):
    if not colorblind_enabled() or not isinstance(color,str):return color
    from PySide6.QtWidgets import QApplication
    return accessible_ink(color,QApplication.instance().property('alfa_theme')=='acik')


def return_card_styles(name,accessible):
    if accessible:
        bg,edge,ink=('#fff0bb','#a06b00','#593900') if name=='acik' else ('#3b3018','#ffdf58','#fff2a1')
    else:
        bg,edge,ink=('#f4e6f8','#9155a8','#55266b') if name=='acik' else ('#30223e','#c087e4','#f1d6ff')
    selectors=[]
    for st in ('','[orderRecent="true"]','[orderSelected="true"]','[orderFocused="true"]','[orderSelected="true"][orderRecent="true"]'):
        s='QFrame#OrderRow[orderStatus="tamamlandi"][orderReturned="true"]'+st
        selectors.extend([s,s+':hover'])
    return ','.join(selectors)+f' {{background:{bg};border:2px solid {edge};border-left:5px solid {edge};}}'+f' QLabel#OrderReturnedTag {{background:{bg};color:{ink};border:1px solid {edge};border-radius:6px;font-weight:900;padding:4px;}} QLabel#OrderReturnedDate {{color:{ink};font-weight:800;}}'

def settings_hud_styles(name):
    palettes={
        'koyu':('#102033','#15283d','#203951','#405f7b','#eff7ff','#a8c1d7','#79c9f5','#1e4965','#80e3be','#f1c27b'),
        'acik':('#f0e7dc','#fff9f1','#ede1d1','#c7b69f','#263d53','#536779','#276b9b','#d7e9f1','#17694c','#875912'),
        'kontrast':('#07111e','#101f31','#1d3652','#a2c9ef','#ffffff','#dceaff','#73d8ff','#234a70','#80ffda','#ffe57f'),
    }
    shell,card,button,border,ink,muted,accent,active,green,amber=palettes.get(name,palettes['koyu'])
    return f"""
    QFrame#ErpHudHeader {{background:{shell};border:0;border-bottom:1px solid {border};border-radius:0;}}
    QFrame#SettingsNavShell {{background:{shell};border:1px solid {border};border-radius:13px;}}
    QFrame#HudShell {{background:{card};border:1px solid {border};border-radius:12px;}}
    QPushButton#SettingsNav {{background:{button};color:{ink};border:1px solid {border};border-radius:10px;padding:0 14px;font-size:12px;font-weight:750;}}
    QPushButton#SettingsNav:checked {{background:{active};color:{ink};border:1px solid {accent};}}
    QPushButton#SettingsNav:hover,QPushButton#SettingsControl:hover,QPushButton#HudAction:hover {{border-color:{accent};background:{active};}}
    QFrame#SettingsCard {{background:{card};border:1px solid {border};border-radius:14px;}}
    QFrame#SettingsInset {{background:{shell};border:1px solid {border};border-radius:10px;}}
    QLabel#SettingsHeading {{color:{ink};font-size:14px;font-weight:800;}}
    QLabel#SettingsHint {{color:{muted};font-size:12px;}}
    QLabel#SettingsStatusPill {{color:{green};background:{shell};border:1px solid {border};border-radius:10px;padding:8px 10px;font-size:12px;font-weight:750;}}
    QPushButton#SettingsControl,QPushButton#HudAction {{color:{ink};background:{button};border:1px solid {border};border-radius:10px;padding:0 8px;font-weight:700;}}
    QPushButton#HudAction {{border-radius:10px;min-width:0;min-height:0;padding:0;margin:0;}}
    QPushButton#HudAction:checked {{background:{active};border-color:{accent};}}
    QPushButton#HudAction[updateAvailable="true"] {{color:{amber};border-color:{amber};}}
    QLabel#HudCloud, QPushButton#HudCloud {{background:{button};color:{muted};border:1px solid {border};border-radius:10px;font-size:11px;font-weight:750;padding:0 3px;}}
    QLabel#HudCloud[connectionState="online"], QPushButton#HudCloud[connectionState="online"] {{color:{green};}}
    QLabel#HudCloud[connectionState="pending"],QLabel#HudCloud[connectionState="warning"],QPushButton#HudCloud[connectionState="pending"],QPushButton#HudCloud[connectionState="warning"] {{color:{amber};}}
    QSplitter::handle:horizontal {{background:transparent;}}
    """

