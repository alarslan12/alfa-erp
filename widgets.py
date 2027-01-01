"""Tekrarlanan masaüstü bileşenleri, kapak eşleme ve düzen yardımcıları."""
from pathlib import Path
from functools import lru_cache
import shutil, re, unicodedata, json
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QLinearGradient, QImageReader, QKeySequence, QShortcut
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QHBoxLayout, QFrame, QScrollArea, QPushButton, QMessageBox, QApplication, QInputDialog, QGridLayout, QSizePolicy, QLayout
from tema import MUTED, AMBER

class _PopupFullscreenShortcut(QShortcut):
    """Owned by the popup; F11 returns to the previous normal/maximized state."""
    def __init__(self, window):
        super().__init__(QKeySequence('F11'), window)
        self.setContext(Qt.ShortcutContext.WindowShortcut)
        self._was_maximized=False
        self.activated.connect(self.toggle)

    def toggle(self):
        window=self.parent()
        if window is None or not window.isWindow():return
        if window.isFullScreen():
            if self._was_maximized:window.showMaximized()
            else:window.showNormal()
        else:
            self._was_maximized=window.isMaximized()
            window.showFullScreen()


def configure_popup_window(window):
    """Before first show: retain dialog modality, parent and close behavior."""
    if not window.isWindow() or hasattr(window,'_alfa_fullscreen_shortcut'):
        return
    window.setWindowFlag(Qt.WindowType.WindowMinMaxButtonsHint,True)
    window._alfa_fullscreen_shortcut=_PopupFullscreenShortcut(window)


def show_popup(window):
    """Raise a reused popup without resetting maximized/fullscreen geometry."""
    if window.isMinimized():
        window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
    window.show()


IMAGE_SUFFIXES = ('.jpg','.jpeg','.png','.webp','.bmp')

def normal(text):
    t=str(text).replace('İ','i').replace('I','i').replace('ı','i')
    return ''.join(c for c in unicodedata.normalize('NFKD',t.lower()) if c.isalnum() and not unicodedata.combining(c))

class Covers:
    def __init__(self, db, root):
        self.db=db; self.root=Path(root); self.user=Path(db.sepet_dosyasi).parent/'kapaklar'
        self.user.mkdir(exist_ok=True,parents=True)
        self.refresh()
    def refresh(self):
        self._path_cache={}
        self.manual_index={}
        self.auto_index={}
        manual_dirs=(self.root/'assets'/'kapaklar',self.root/'kapaklar',self.user)
        for directory in manual_dirs:
            if not directory.exists():continue
            for file in directory.iterdir():
                if file.is_file() and file.suffix.lower() in IMAGE_SUFFIXES:
                    self.manual_index[normal(file.stem)]=file
        automated=self.user/'pdf_otomatik'
        self._auto_titles={}
        if automated.is_dir():
            try:
                meta=json.loads((automated/'alfa_pdf_kapak_onbellek.json').read_text(encoding='utf-8'))
                self._auto_titles={k:normal(v['auto_title']) for k,v in meta['books'].items()
                                   if isinstance(v,dict) and v.get('auto_title')}
            except (OSError,ValueError,KeyError,TypeError,AttributeError):
                pass
            for file in automated.iterdir():
                if file.is_file() and file.suffix.lower() in IMAGE_SUFFIXES:
                    self.auto_index[normal(file.stem)]=file
        self._aliases=[]
        for index in (self.manual_index,self.auto_index):
            aliases={}
            for key,file in index.items():
                match=re.fullmatch(r'(?:kitap|kod|book)?0*([0-9]+)(?:kapak|cover)?',key)
                if match:aliases.setdefault(match.group(1),file)
            self._aliases.append(aliases)
        # Backward-compatible index for non-cover callers.
        self.index={**self.auto_index,**self.manual_index}

    def path(self,book):
        if book.get('eslesme_bekliyor'):return None
        code=str(book['kod'])
        title=normal(book['isim'])
        cache_key=(code,title)
        if cache_key not in self._path_cache:
            self._path_cache[cache_key]=self._find_path(code,title)
        return self._path_cache[cache_key]

    def _find_path(self,code,title):
        # Manual overrides have priority EVEN if named after the book
        # rather than its numeric code. Auto renders are a fallback only.
        for index,aliases in zip((self.manual_index,self.auto_index),self._aliases):
            if index is self.auto_index and self._auto_titles.get(code,title)!=title:
                continue  # A reused catalog number must not show the previous book.
            for key in (normal(code),title):
                if key in index:return index[key]
            if code in aliases:return aliases[code]
        return None

    def import_file(self, book, source):
        src=Path(source)
        if src.suffix.lower() not in IMAGE_SUFFIXES:raise ValueError('JPG, PNG, WEBP veya BMP seçin.')
        dst=self.user/(str(book['kod'])+src.suffix.lower())
        if src.resolve()!=dst.resolve():shutil.copy2(src,dst)
        self.refresh();return dst
    def import_folder(self, source):
        src=Path(source); count=0
        for file in src.rglob('*'):
            if file.suffix.lower() not in IMAGE_SUFFIXES or not file.is_file():continue
            # Yalnızca katalogda doğru bir kitapla eşleşen resimleri içeri al.
            key=normal(file.stem)
            found=None
            books=list(self.db.katalog.values())
            for book in books:
                if key in (normal(book['kod']),normal(book['isim'])):
                    found=book;break
            if not found:
                # 'kitap_29', '29-kapak', 'BOOK-29' ve benzeri eski adları da karşıla.
                matches=re.findall(r'(?<!\d)\d{1,5}(?!\d)', file.stem)
                for n in matches:
                    code=str(int(n))
                    if code in self.db.katalog:
                        found=self.db.katalog[code];break
            if found:self.import_file(found,file);count+=1
        self.refresh();return count

def _cover_theme_is_light():
    app = QApplication.instance()
    return bool(app and app.property('alfa_theme') == 'acik')


def fallback_cover_pixmap(book, w, h):
    """Gerçek kapak olmayan kitaplar için aktif temada oluşturulan geçici kapak.

    Görsel dosyası yoktur; bu pixmap kullanıcının tema tercihi değiştiğinde
    yeniden çizilebilir. Böylece krem/koyu renkler birbirine karışmaz.
    """
    light = _cover_theme_is_light()
    base_fill = '#f2e6d5' if light else '#233348'
    g1 = '#efe0c8' if light else '#38516a'
    g2 = '#dbc7ad' if light else '#242938'
    accent = '#b58950' if light else '#d5b88b'
    text_color = '#35506a' if light else '#f1e4d5'
    pix = QPixmap(w, h)
    pix.fill(QColor(base_fill))
    painter = QPainter(pix)
    gradient = QLinearGradient(0, 0, w, h)
    gradient.setColorAt(0, QColor(g1))
    gradient.setColorAt(1, QColor(g2))
    painter.fillRect(0, 0, w, h, gradient)
    painter.setPen(QColor(accent))
    font = QFont('Segoe UI', 17)
    font.setBold(True)
    painter.setFont(font)
    if book and book.get('_compact_preview'):
        painter.setPen(QColor('#16324c' if light else '#f4f9ff'))
        font.setPixelSize(12)
        painter.setFont(font)
        painter.drawText(1,h-28,w-2,24,Qt.AlignmentFlag.AlignCenter,'#'+str(book.get('kod','')))
        painter.end()
        return pix
    painter.drawText(8, 26, 'A')
    font = QFont('Segoe UI', max(6, min(9, w // 10)))
    font.setBold(True)
    painter.setFont(font)
    title = str(book.get('isim', 'KİTAP')) if book else 'KİTAP'
    painter.setPen(QColor(text_color))
    painter.drawText(6, h // 2 - 5, w - 12, h // 2,
                     Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignTop, title[:64])
    painter.setPen(QColor(accent))
    painter.drawText(6, h - 8, '#' + str(book.get('kod', '')) if book else '')
    painter.end()
    return pix


@lru_cache(maxsize=384)
def _cached_cover_image(path, stamp, w, h):
    """Cache CPU-backed QImages, never application-owned QPixmaps.
    QImages may safely outlive QApplication during Windows shutdown.
    """
    reader=QImageReader(path)
    size=reader.size()
    if size.isValid() and size.width()>0 and size.height()>0:
        size.scale(max(1,w),max(1,h),Qt.AspectRatioMode.KeepAspectRatio)
        reader.setScaledSize(size)
    image=reader.read()
    if image.isNull():
        raise OSError("Kapak okunamadı")
    return image.scaled(max(1,w),max(1,h),Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)


def cached_cover_pixmap(path, stamp, w, h):
    image=_cached_cover_image(path,stamp,w,h)
    # The widget owns the converted GUI resource. No module-global pixmaps.
    return QPixmap.fromImage(image) if not image.isNull() else QPixmap()


class ThemedCoverLabel(QLabel):
    """Katalog/arayüz kapak placeholder'ını tema değiştiğinde günceller."""
    def __init__(self, book, covers, w, h):
        super().__init__()
        self.book = book
        self.covers_ref = covers
        self.cover_w = w
        self.cover_h = h
        self._is_placeholder = True
        self.setFixedSize(w, h)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Transparan zemin, kapak resminin gerçek boyutu dışında koyu blok bırakmaz.
        self.setStyleSheet('background:transparent; border:0; padding:0;')
        self.refresh_cover_theme()

    def reload_cover_from_disk(self):
        """Refresh a live book card when PDF thumbnails were regenerated."""
        self._is_placeholder=True
        self.refresh_cover_theme()

    def refresh_cover_theme(self):
        # Gerçek kitap kapağı değişmeyeceğinden büyük dosyaları yeniden yükleme.
        if not self._is_placeholder:
            return
        file = self.covers_ref.path(self.book) if self.book and self.covers_ref else None
        if file:
            try:
                image = cached_cover_pixmap(str(file),Path(file).stat().st_mtime_ns,self.cover_w-2,self.cover_h-2)
            except OSError:
                image=QPixmap()
            if not image.isNull():
                self._is_placeholder = False
                self.setPixmap(image)
                return
        self.setPixmap(fallback_cover_pixmap(self.book, self.cover_w, self.cover_h))


def cover_label(book, covers, w=66, h=94):
    return ThemedCoverLabel(book, covers, w, h)


def refresh_cover_placeholders():
    """Ayarlar ekranından tema değişince zaten açık kartların kapaklarını da güncelle."""
    app = QApplication.instance()
    if app is None:
        return
    for widget in app.allWidgets():
        refresh = getattr(widget, 'refresh_cover_theme', None)
        if refresh is not None and callable(refresh):
            refresh()


def refresh_all_cover_labels(codes=None):
    """Reload automatically extracted covers without rebuilding order cards."""
    app=QApplication.instance()
    if app is None:return
    for widget in app.allWidgets():
        reload=getattr(widget,'reload_cover_from_disk',None)
        if callable(reload):
            if codes is not None and str((getattr(widget,'book',None) or {}).get('kod')) not in codes:
                continue
            try:reload()
            except RuntimeError:pass


def vbox(*children, gap=8, margin=0):
    lay=QVBoxLayout();lay.setContentsMargins(margin,margin,margin,margin);lay.setSpacing(gap)
    for child in children:lay.addWidget(child)
    return lay

def hbox(*children,gap=8,margin=0):
    lay=QHBoxLayout();lay.setContentsMargins(margin,margin,margin,margin);lay.setSpacing(gap)
    for child in children:lay.addWidget(child)
    return lay

def text(value, role='Muted',wrap=False):
    lbl=QLabel(str(value));lbl.setObjectName(role);lbl.setWordWrap(wrap);return lbl

def button(value,kind=None):
    b=QPushButton(value);b.setCursor(Qt.CursorShape.PointingHandCursor)
    if kind:b.setObjectName(kind)
    return b

def panel():
    frame=QFrame();frame.setObjectName('Panel');return frame

def scrollable(widget):
    area=QScrollArea();area.setWidgetResizable(True);area.setWidget(widget);area.setFrameShape(QFrame.Shape.NoFrame)
    return area

def clear_layout(layout):
    while layout.count():
        item=layout.takeAt(0)
        if item.widget():item.widget().deleteLater()
        if item.layout():clear_layout(item.layout())

def error(parent, reason):QMessageBox.warning(parent,'ALFA ERP',str(reason))
def confirm(parent,question):return QMessageBox.question(parent,'ALFA ERP',question,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes


# Shared by the two order editors only. Unlike a QSpinBox, the count
# has no nested editor/subcontrol that can be clipped by global QSS.
EDIT_CARD_WIDTH = 180
EDIT_CARD_HEIGHT = 350


class OrderQuantityField(QLabel):
    """A fixed-size catalog counter with its own rendered digit image.

    The visible number does not depend on native text subcontrols or inherited
    stylesheet padding. The same integer drives display, buttons and saving.
    """
    valueChanged = Signal(int)

    def __init__(self, value=0, parent=None):
        super().__init__(parent)
        self.setObjectName('EditQuantityField')
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(76, 30)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip('Adet: −/+ veya çift tıklayarak sayı girin.')
        self.setStyleSheet('QLabel {background:transparent;border:0;padding:0;margin:0;}')
        self._value = 0
        self.setValue(value)

    def value(self):
        return self._value

    def text(self):
        return str(self._value)

    # Font-independent 5 x 7 digits. Every stroke is an opaque rectangle;
    # this also works on headless Windows runners and high-DPI displays.
    _DIGITS = (
        ('01110','11011','11011','11011','11011','11011','01110'),
        ('00100','01100','00100','00100','00100','00100','01110'),
        ('01110','10001','00001','00110','01000','10000','11111'),
        ('11110','00001','00001','01110','00001','00001','11110'),
        ('00010','00110','01010','10010','11111','00010','00010'),
        ('11111','10000','10000','11110','00001','00001','11110'),
        ('01110','10000','10000','11110','10001','10001','01110'),
        ('11111','00001','00010','00100','01000','01000','01000'),
        ('01110','10001','10001','01110','10001','10001','01110'),
        ('01110','10001','10001','01111','00001','00001','01110'),
    )

    def _refresh_number(self):
        from PySide6.QtGui import QImage
        # Build an owned image with explicit pixels, then let Qt scale it.
        # Avoid QPainter font layout and temporary QImage buffer lifetimes.
        app = QApplication.instance()
        light = bool(app and app.property('alfa_theme') == 'acik')
        background = QColor('#fffaf3' if light else '#122237')
        foreground = QColor('#23384f' if light else '#ffffff')
        border = QColor('#7d9bb1' if light else '#7387a3')
        image = QImage(76, 30, QImage.Format.Format_RGB32)
        image.fill(background)
        for x in range(76):
            image.setPixelColor(x, 0, border)
            image.setPixelColor(x, 29, border)
        for y in range(30):
            image.setPixelColor(0, y, border)
            image.setPixelColor(75, y, border)
        digits = self.text()
        start = (76 - (len(digits)*12 - 2)) // 2
        for index, digit in enumerate(digits):
            for row, pattern in enumerate(self._DIGITS[int(digit)]):
                for column, bit in enumerate(pattern):
                    if bit == '1':
                        for dy in range(2):
                            for dx in range(2):
                                image.setPixelColor(start+12*index+2*column+dx,
                                                    8+2*row+dy, foreground)
        self._number_image = image
        self.setPixmap(QPixmap.fromImage(image))
        self.update()
        self.setAccessibleDescription(digits + ' adet')

    def paintEvent(self, event):
        if not hasattr(self, '_number_image'):
            return super().paintEvent(event)
        painter = QPainter(self)
        painter.drawImage(self.rect(), self._number_image)
        painter.end()

    def setValue(self, value):
        value = max(0, min(100000, int(value)))
        changed = value != self._value
        self._value = value
        self._refresh_number()
        if changed:
            self.valueChanged.emit(value)

    def changeEvent(self, event):
        super().changeEvent(event)
        from PySide6.QtCore import QEvent
        if hasattr(self, '_value') and event.type() in (
                QEvent.Type.StyleChange, QEvent.Type.PaletteChange):
            self._refresh_number()

    def stepUp(self):
        self.setValue(self.value()+1)

    def stepDown(self):
        self.setValue(self.value()-1)

    def edit_value(self):
        if not self.isEnabled():
            return
        value, ok = QInputDialog.getInt(self, 'Baskı adedi', 'Adet:', self.value(), 0, 100000)
        if ok:
            self.setValue(value)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.edit_value()
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event):
        if self.isEnabled():
            if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
                self.stepUp() if event.key() == Qt.Key.Key_Up else self.stepDown()
                event.accept()
                return
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
                self.edit_value()
                event.accept()
                return
        super().keyPressEvent(event)


def order_edit_card(book, covers, variants, *, editable=True, external=False, remove=None):
    """Catalog-style portrait: equal height, cover above two aligned count rows."""
    card = QFrame()
    card.setObjectName('EditPortraitCard')
    card.setFixedSize(EDIT_CARD_WIDTH, EDIT_CARD_HEIGHT)
    root = QVBoxLayout(card)
    root.setContentsMargins(5, 5, 5, 5)
    root.setSpacing(3)
    name = text(book.get('isim', ''), 'EditPortraitName', True)
    name.setTextFormat(Qt.TextFormat.PlainText)
    name.setAlignment(Qt.AlignmentFlag.AlignCenter)
    name.setFixedHeight(34)
    name.setToolTip(str(book.get('isim', '')))
    root.addWidget(name)
    source = 'Dış PDF' if external else '#' + str(book.get('kod',''))
    pages = text(f"{source} · {book.get('sayfa', 0)} sayfa", 'EditPortraitPages')
    pages.setAlignment(Qt.AlignmentFlag.AlignCenter)
    pages.setFixedHeight(18)
    root.addWidget(pages)
    if external:
        media = text('PDF', 'EditPortraitPdf')
        media.setAlignment(Qt.AlignmentFlag.AlignCenter)
        media.setFixedSize(132, 184)
    else:
        media = cover_label(book, covers, 132, 184)
    root.addWidget(media, 0, Qt.AlignmentFlag.AlignHCenter)
    inputs = {}
    for kind in ('SB', 'RNK'):
        if kind not in variants:
            # Keep all cover bottoms and controls at the same y coordinate.
            root.addSpacing(30)
            continue
        pill = QFrame()
        pill.setObjectName('EditCountSB' if kind == 'SB' else 'EditCountRNK')
        pill.setFixedSize(168, 30)
        line = QHBoxLayout(pill)
        line.setContentsMargins(3, 0, 3, 0)
        line.setSpacing(2)
        tag = text(kind, 'EditCountTag')
        tag.setFixedWidth(26)
        tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        field = OrderQuantityField(variants[kind], pill)
        code = str(book.get('kod',''))
        field.setAccessibleName(f'#{code} {kind} baskı adedi')
        field.setEnabled(editable)
        minus, plus = button('−', 'OrderEditQtyStep'), button('+', 'OrderEditQtyStep')
        for control, action in ((minus, 'azalt'), (plus, 'artır')):
            control.setFixedSize(25,30)
            control.setAutoDefault(False)
            control.setEnabled(editable)
            control.setAccessibleName(f'#{code} {kind} {action}')
        minus.clicked.connect(field.stepDown)
        plus.clicked.connect(field.stepUp)
        for widget in (tag,minus,field,plus):
            line.addWidget(widget, 1 if widget is field else 0)
        root.addWidget(pill,0,Qt.AlignmentFlag.AlignHCenter)
        inputs[kind] = field
    if remove is not None:
        remove_btn = button('Kaldır', 'EditPortraitRemove')
        remove_btn.setFixedHeight(24)
        remove_btn.setAutoDefault(False)
        remove_btn.clicked.connect(remove)
        root.addWidget(remove_btn)
    else:
        root.addSpacing(24)
    return card, inputs


class OrderCardGrid(QWidget):
    """Responsive fixed-card grid; reflow reuses live fields and their values."""
    def __init__(self, parent=None, *, card_width=EDIT_CARD_WIDTH, card_height=EDIT_CARD_HEIGHT):
        super().__init__(parent)
        self.card_width, self.card_height = card_width, card_height
        self.cards = []
        self.columns = 0
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.grid = QGridLayout(self)
        self.grid.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self.grid.setContentsMargins(3,3,3,3)
        self.grid.setSpacing(8)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

    def reflow(self):
        columns = max(1, (self.width() - 6 + 8) // (self.card_width + 8))
        if columns == self.columns and self.grid.count() == len(self.cards):
            return
        self.columns = columns
        rows = (len(self.cards) + columns - 1) // columns
        self.setMinimumHeight(6 + rows * self.card_height + max(0, rows-1)*8)
        while self.grid.count():
            self.grid.takeAt(0)
        for index, card in enumerate(self.cards):
            self.grid.addWidget(card,index//columns,index%columns,
                                Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            card.show()

    def add_card(self, card):
        self.cards.append(card)
        self.reflow()

    def remove_card(self, card):
        self.cards.remove(card)
        self.grid.removeWidget(card)
        card.hide()
        card.deleteLater()
        self.columns = 0
        self.reflow()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()
