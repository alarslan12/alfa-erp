"""Havuz / Aktif / Tamamlanan için kompakt, hizalı sipariş kartları."""
from utils import siparis_numarasi
from datetime import datetime
from functools import lru_cache
from pathlib import Path
import math
from PySide6.QtCore import Qt, QRect, QTimer
from PySide6.QtGui import QColor, QPainter, QAction, QFont, QPen, QPixmap
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, QWidget, QProgressBar,
    QCheckBox, QApplication, QToolButton, QMenu, QGridLayout, QSizePolicy
)
from widgets import text, cover_label, button, fallback_cover_pixmap, cached_cover_pixmap
from siparis_uyari import pending_notice, initial_note_notice
from ayar_yonetimi import colorblind_enabled
from siparis_arsivi import shipping_fee_entered, is_returned


def readable_date(value):
    try:
        return datetime.fromisoformat(value).strftime('%d.%m.%Y  %H:%M')
    except (TypeError, ValueError):
        return str(value or '')[:16]


def _scaled_cover(path, stamp, w, h):
    return cached_cover_pixmap(path,stamp,w,h)


def fully_boxed(group, active=True):
    """All copies (SB + RNK), not merely prepared or order completed."""
    total = int(group.get('adet', 0) or 0)
    return bool(active and total > 0 and int(group.get('koli', 0) or 0) >= total)


def pool_cover_group(row):
    return {'adet': int(row.get('sb', 0)) + int(row.get('rnk', 0)),
            'hazir': int(row.get('sb_ready', 0)) + int(row.get('rnk_ready', 0)),
            'koli': int(row.get('sb_boxed', 0)) + int(row.get('rnk_boxed', 0))}


def _track_progress_style(card,group,active):
    """Give tracking cards a stable status outline independent of cover colors."""
    total=max(0,int(group.get('adet',0) or 0))
    boxed=min(total,max(0,int(group.get('koli',0) or 0))) if active else 0
    # A boxed copy is necessarily prepared; older summaries may omit hazir.
    ready=max(boxed,min(total,max(0,int(group.get('hazir',0) or 0)))) if active else 0
    card._track_progress_group={'adet':total,'hazir':ready,'koli':boxed}
    card._track_progress_active=active
    accessible=colorblind_enabled()
    app=QApplication.instance()
    light=bool(app and app.property('alfa_theme')=='acik')
    stage='boxed' if total and boxed==total else 'partial_boxed' if boxed else 'ready' if total and ready==total else 'partial_ready' if ready else 'none'
    key=f'track:{stage}:{accessible}:{light}'
    if card.property('packedStyleKey')==key:return
    card.setProperty('packedStyleKey',key)
    card.setProperty('bookFullyBoxed',stage=='boxed')
    card.setProperty('trackProgressStage',stage)
    if stage=='none':
        card.setStyleSheet('')
    else:
        packing=stage in ('boxed','partial_boxed')
        if accessible:
            edge=('#005b8c' if light else '#00dfff') if packing else ('#755000' if light else '#ffde2f')
            tint='rgba(0,185,220,28)' if packing else 'rgba(255,205,35,24)'
        else:
            edge=('#137c49' if light else '#36a86e') if packing else ('#206bc3' if light else '#69b8ff')
            tint='rgba(35,195,112,27)' if packing else 'rgba(65,145,230,25)'
        hover=QColor(edge).darker(120).name() if light else QColor(edge).lighter(130).name()
        style='solid' if stage in ('boxed','ready') else 'dashed'
        base='QFrame#TrackBookCard'
        card.setStyleSheet(
            base+f' {{border:3px {style} {edge};border-radius:9px;background:{tint};}}'
            +base+f':hover {{border:3px {style} {hover};background:{tint};}}'
            +base+f'[trackSelected="true"] {{border:3px {style} {edge};background:rgba(150,115,210,44);}}'
            +base+f'[trackSelected="true"]:hover {{border:3px {style} {hover};}}'
            +base+f'[trackRecent="true"] {{border:3px {style} {edge};}}'
            +base+f'[trackRecent="true"]:hover {{border:3px {style} {hover};}}'
        )
    card.style().unpolish(card)
    card.style().polish(card)
    card.update()


def set_boxed_card_style(card, group, active=True):
    """Local QSS takes precedence over theme hover/recent/selection colors.
    Only fully boxed book cards get the tint; other cards keep their style.
    """
    if card.objectName()=='TrackBookCard':
        _track_progress_style(card,group,active)
        return
    packed = fully_boxed(group, active)
    accessible=colorblind_enabled()
    app=QApplication.instance()
    light=bool(app and app.property('alfa_theme')=='acik')
    key=f'{packed}:{accessible}:{light}'
    if card.property('packedStyleKey') == key:
        return
    card.setProperty('packedStyleKey', key)
    card.setProperty('bookFullyBoxed', packed)
    if packed and accessible:
        selector='QFrame#'+card.objectName()
        bg='rgba(0,205,255,78)' if light else 'rgba(0,213,255,76)'
        hover='rgba(0,205,255,135)' if light else 'rgba(0,213,255,130)'
        if card.objectName()=='OrderArchiveCard':hover=bg
        edge='#005b8c' if light else '#00dfff'
        card.setStyleSheet(
            selector+f' {{background:{bg};border:3px solid {edge};border-radius:9px;}}'+
            selector+f':hover {{background:{hover};border:3px solid {edge if card.objectName()=="OrderArchiveCard" or light else "#00dfff"};}}'+
            selector+f'[trackSelected="true"] {{border:3px solid {edge};}}'+
            selector+f'[trackSelected="true"]:hover {{border:3px dashed {edge};}}'+
            selector+' QFrame#TrackVariantSB,'+selector+' QFrame#TrackVariantRNK,'+
            selector+' QFrame#PoolVariantSB,'+selector+' QFrame#PoolVariantRNK,'+
            selector+f' QFrame#PoolOrderLinks {{background:rgba(0,213,255,32);border-color:{edge};}}'
        )
    elif packed:
        selector = 'QFrame#' + card.objectName()
        card.setStyleSheet(
            selector + ' {background:rgba(36,181,111,36);border:1px solid #36a86e;border-radius:9px;}' +
            selector + (':hover {background:rgba(36,181,111,36);border:1px solid #36a86e;}' if card.objectName()=='OrderArchiveCard' else ':hover {background:rgba(36,181,111,61);border:2px solid #51d68b;}') +
            selector + '[trackSelected="true"] {border:2px solid #68cd96;}' +
            selector + '[trackSelected="true"]:hover {border:2px solid #8be8b2;}' +
            selector + ' QFrame#TrackVariantSB,' + selector + ' QFrame#TrackVariantRNK,' +
            selector + ' QFrame#PoolVariantSB,' + selector + ' QFrame#PoolVariantRNK,' +
            selector + ' QFrame#PoolOrderLinks {background:rgba(36,181,111,22);border-color:#42996c;}'
        )
    else:
        card.setStyleSheet('')
    card.style().unpolish(card)
    card.style().polish(card)
    card.update()


class ProgressCover(QLabel):
    """İlerlemeyi doğrudan kapağın görünen alanı üstünde gösterir."""
    def __init__(self, book, covers, group, w=80, h=110, active=False, show_partial=True):
        super().__init__()
        self.book = book
        self.covers_ref = covers
        self._target_w = w
        self._target_h = h
        self._fallback = None
        self._path = covers.path(book) if covers else None
        self.setObjectName('OrderPreviewCover')
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet('QLabel#OrderPreviewCover { background:transparent; border:0; padding:0; }')
        self.ready = 0
        self.boxed = 0
        self.fully_boxed = False
        self.show_partial = bool(show_partial)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.set_thumb_size(w, h)
        self.set_progress(group, active)

    def set_thumb_size(self, w, h, force=False):
        w = max(18, int(w))
        h = max(26, int(h))
        # Qt 6 may return a non-None *null* QPixmap for an empty QLabel.
        # Checking only "is not None" made all first-render tracking covers blank.
        old_pix = self.pixmap()
        if not force and (w, h) == (self._target_w, self._target_h) and old_pix is not None and not old_pix.isNull():
            self.setFixedSize(w, h)
            return
        self._target_w, self._target_h = w, h
        self.setFixedSize(w, h)
        pix = QPixmap()
        if self._path:
            path = Path(self._path)
            try:
                pix = _scaled_cover(str(path), path.stat().st_mtime_ns, w, h)
            except OSError:
                pass
        self._showing_placeholder = pix.isNull()
        if self._showing_placeholder:
            pix = fallback_cover_pixmap(self.book, w, h)
        self.setPixmap(pix)
        self.update()

    def reload_cover_from_disk(self):
        self._path = self.covers_ref.path(self.book) if self.covers_ref else None
        self.set_thumb_size(self._target_w,self._target_h,force=True)

    def refresh_cover_theme(self):
        # Gerçek kapakları önbellekten kullan; yalnızca çizilmiş placeholder
        # tema değişikliğinde yeniden üretilsin.
        if getattr(self, '_showing_placeholder', False):
            self.set_thumb_size(self._target_w, self._target_h, force=True)

    def content_rect(self):
        pix = self.pixmap()
        if pix is None or pix.isNull():
            return self.rect().adjusted(0, 0, -1, -1)
        rect = pix.rect()
        rect.moveCenter(self.rect().center())
        return rect

    def set_progress(self, group, active=True):
        count = max(1, int(group.get('adet', 0)))
        self._progress_counts=(int(group.get('hazir',0) or 0),int(group.get('koli',0) or 0),count) if active else (0,0,count)
        self.setAccessibleName(f'Hazır: {self._progress_counts[0]}/{count}; Kolilendi: {self._progress_counts[1]}/{count}')
        self.ready = min(1, max(0, int(group.get('hazir', 0)) / count)) if active else 0
        self.boxed = min(1, max(0, int(group.get('koli', 0)) / count)) if active else 0
        self.fully_boxed = fully_boxed(group, active)
        self.setToolTip(
            f"Hazır: {group.get('hazir',0)}/{group.get('adet',0)}\n"
            f"Kolilendi: {group.get('koli',0)}/{group.get('adet',0)}"
        )
        self.update()

    def enterEvent(self, event):
        super().enterEvent(event)
        if self.fully_boxed:self.update()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        if self.fully_boxed:self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.fully_boxed and (not self.show_partial or (not self.ready and not self.boxed)):
            return
        painter = QPainter(self)
        accessible=colorblind_enabled()
        rect = self.content_rect()
        x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
        if self.fully_boxed:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            hover = self.underMouse() and getattr(self,'allow_cover_hover',True)
            # Keep the original cover readable, tint the entire thumbnail.
            area = self.rect().adjusted(1, 1, -1, -1)
            painter.setBrush(QColor(0, 213, 255, 150 if hover else 100) if accessible
                             else QColor(35, 195, 112, 100 if hover else 66))
            painter.setPen(QPen(QColor(('#86f5ff' if hover else '#00dfff') if accessible
                                       else ('#83f0ad' if hover else '#40b978')), 3 if accessible else 2))
            painter.drawRoundedRect(area, 4, 4)
        elif self.ready:
            ready_h = round(h * self.ready)
            painter.fillRect(QRect(x, y + h - ready_h, w, ready_h), QColor(255, 222, 47, 74) if accessible else QColor(47, 137, 230, 32))
            painter.fillRect(x, y + h - 3, round(w * self.ready), 3, QColor('#ffde2f') if accessible else QColor(78, 156, 233, 150))
        if self.boxed and not self.fully_boxed:
            boxed_h = round(h * self.boxed)
            painter.fillRect(QRect(x, y + h - boxed_h, w, boxed_h), QColor(0, 213, 255, 76) if accessible else QColor(56, 210, 143, 46))
            painter.fillRect(x, y + h - 3, round(w * self.boxed), 3, QColor('#00dfff') if accessible else QColor(95, 209, 160, 175))
        if self.fully_boxed and w >= 34 and h >= 44:
            tick = QRect(rect.center().x() - 13, rect.center().y() - 13, 26, 26)
            painter.setPen(QPen(QColor('#ffffff' if accessible else '#b8f5d7'), 2 if accessible else 1.4))
            painter.setBrush(QColor('#005477') if accessible else QColor(19, 94, 65, 205))
            painter.drawRoundedRect(tick, 13, 13)
            painter.setFont(QFont('Segoe UI', 16, QFont.Weight.Bold))
            painter.setPen(QColor('#ffffff'))
            painter.drawText(tick, Qt.AlignmentFlag.AlignCenter, '✓')
        if accessible and not self.fully_boxed and self.show_partial and (self.ready or self.boxed):
            ready,boxed,total=self._progress_counts
            # An opaque backing keeps the label legible over any actual cover.
            caption=f'H {ready}/{total}  K {boxed}/{total}'
            if self.width()<75:caption=f'H{ready} K{boxed}'
            if self.width()<42:caption='K' if boxed else 'H'
            font=QFont('Segoe UI');font.setPixelSize(10);font.setBold(True)
            painter.setFont(font)
            band=QRect(1,max(1,self.height()-17),max(1,self.width()-2),16)
            painter.fillRect(band,QColor('#101c2c'))
            painter.setPen(QColor('#ffffff'))
            painter.drawText(band,Qt.AlignmentFlag.AlignCenter,caption)
        painter.end()


def order_cover_badges(group):
    """Show only nonzero print-variant quantities."""
    badges = []
    for kind, key in (('SB', 'sb'), ('RNK', 'rnk')):
        qty = int(group.get(key, 0))
        if qty > 0:
            badges.append((key, f'{kind} {qty}'))
    return badges


class OrderMiniCover(ProgressCover):
    """Kitap kapağında yalnızca SB/RNK miktarları."""
    def __init__(self, book, covers, group, w, h, active=False):
        self.book_name = book.get('isim', '')
        self.book_code = book.get('kod', '')
        self.group = group
        super().__init__(book, covers, group, w, h, active)

    def set_progress(self, group, active=True):
        self.group = group
        super().set_progress(group, active)
        self.setToolTip(
            f"#{self.book_code} · {self.book_name}\n"
            f"Toplam {group.get('adet',0)} kitap · SB {group.get('sb',0)} / RNK {group.get('rnk',0)}\n"
            f"Hazır {group.get('hazir',0)} · Kolilendi {group.get('koli',0)}"
        )

    def paintEvent(self, event):
        super().paintEvent(event)
        # Use the entire thumbnail's bounds; a narrow portrait image in a
        # wider label must not cause quantity badges to disappear.
        rect = self.rect().adjusted(1, 1, -1, -1)
        if rect.width() <= 0 or rect.height() <= 0:
            return
        badges = order_cover_badges(self.group)
        if not badges:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        colors = {
            'sb': (QColor(30, 34, 41, 245), QColor('#ffffff')),
            'rnk': (QColor(153, 80, 53, 245), QColor('#fff2e9')),
        }
        if colorblind_enabled():
            colors['rnk']=(QColor('#005477'),QColor('#ffffff'))
        font = QFont('Segoe UI')
        font.setWeight(QFont.Weight.Bold)
        gap = 1
        # Fit only existing print variants, stacked at the top right.
        font_px = min(12, max(5, (rect.height() - gap) // len(badges) - 2))
        while True:
            font.setPixelSize(font_px)
            painter.setFont(font)
            metrics = painter.fontMetrics()
            padding = 4 if font_px >= 9 else 2
            widths = [metrics.horizontalAdvance(label) + padding
                      for _, label in badges]
            height = metrics.height() + 2
            if (max(widths) <= rect.width() and
                    len(badges) * height + (len(badges) - 1) * gap <= rect.height()) or font_px <= 3:
                break
            font_px -= 1

        for index, ((key, label), width) in enumerate(zip(badges, widths)):
            width = min(width, rect.width())
            x = rect.right() - width + 1
            y = rect.y() + index * (height + gap)
            area = QRect(x, y, width, height)
            bg, fg = colors[key]
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(area, 3, 3)
            painter.setPen(fg)
            painter.drawText(area, Qt.AlignmentFlag.AlignCenter, label)
        painter.end()


class OrderCoversArea(QWidget):
    """Geometry-driven cover layout: no child grid's minimum width can overflow the row.

    Children are repositioned only when the available width actually changes.
    One row is filled before beginning the next; no horizontal scrollbar.
    """
    def __init__(self, db, order, covers, status, parent=None):
        super().__init__(parent)
        self.setObjectName('OrderCovers')
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(90)
        self._active = status in ('aktif', 'tamamlandi')
        self._cards = []
        self.thumbs = {}
        self._layout_key = None
        self._pending_reflow = QTimer(self)
        self._pending_reflow.setSingleShot(True)
        self._pending_reflow.setInterval(35)
        self._pending_reflow.timeout.connect(self.reflow)
        for group in db.siparis_gruplari(order):
            code = str(group['kod'])
            book = group['kitap']
            thumb = OrderMiniCover(book,covers,group,64,91,active=self._active)
            thumb.allow_cover_hover=status!='tamamlandi'
            thumb.setParent(self)
            thumb.show()
            self._cards.append(thumb)
            self.thumbs[code] = thumb
        self._pending_reflow.start(0)

    def showEvent(self, event):
        super().showEvent(event)
        self._pending_reflow.start(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self._pending_reflow.start()

    def reflow(self):
        n = len(self._cards)
        if not n:
            return
        available = max(1, self.contentsRect().width() - 4)
        gap = 5
        # Choose the largest readable thumbnails that fit both actual width
        # and height. Grid children have no minimum-width constraint on the card.
        best = None
        for columns in range(1, n+1):
            rows = math.ceil(n/columns)
            if rows > 7:
                continue
            width_fit = (available-(columns-1)*gap)//columns
            height_fit = (max(50,self.height()-6)-(rows-1)*gap)//rows
            thumb_w = min(125, width_fit, int(height_fit/1.42))
            if thumb_w < 18:
                continue
            score = (thumb_w + (8 if rows == 1 else 3 if rows == 2 else 0), -rows, -columns)
            if best is None or score > best[0]:
                best = (score, columns, rows, thumb_w)
        if best is None:
            columns, rows, thumb_w = max(1,math.ceil(n/7)),7,18
        else:
            _,columns,rows,thumb_w = best
        thumb_h = max(25, int(thumb_w*1.42))
        key = (available,self.height(),columns,rows,thumb_w,thumb_h)
        if key == self._layout_key:
            return
        self._layout_key = key
        # Always anchor covers to the left edge so the strip starts flush
        # beside the order information regardless of resolution.
        offset_x = 0
        offset_y = max(0,(self.height()-(rows*thumb_h+(rows-1)*gap))//2)
        for index, thumb in enumerate(self._cards):
            col, row = index % columns, index//columns
            thumb.set_thumb_size(thumb_w, thumb_h)
            thumb.setGeometry(2+offset_x+col*(thumb_w+gap),offset_y+row*(thumb_h+gap),thumb_w,thumb_h)
            thumb.show()

    def update_groups(self, db, order):
        groups = {str(g['kod']):g for g in db.siparis_gruplari(order)}
        active = db.siparis_durumu(order) in ('aktif','tamamlandi')
        for code, thumb in self.thumbs.items():
            if code in groups:
                thumb.set_progress(groups[code], active=active)
        # This path doesn't rebuild geometry, so counters cannot jump around.

class SiparisKarti(QFrame):
    def __init__(self, db, siparis, covers, on_open, on_status, on_check=None,
                 selected=False, on_delete=None, allow_edit=True, allow_order_edit=None):
        if allow_order_edit is None:allow_order_edit=allow_edit
        super().__init__()
        self.setObjectName('OrderRow')
        self.setMinimumHeight(174)
        status = db.siparis_durumu(siparis)
        self._status = status
        self._notice_pending = status!='tamamlandi' and pending_notice(siparis)
        self._pulse_on = True
        returned = status=='tamamlandi' and is_returned(siparis)
        self._returned=returned
        self.setFixedHeight((202 if status == 'tamamlandi' else 186)+(43 if self._notice_pending else 0)+(48 if returned else 0))
        self.setProperty('orderStatus', status)
        if returned:self.setProperty('orderReturned', True)
        if returned:
            outer = QVBoxLayout(self)
            outer.setContentsMargins(10,8,10,8)
            outer.setSpacing(4)
            root = QHBoxLayout()
            root.setContentsMargins(0,0,0,0)
            root.setSpacing(10)
            outer.addLayout(root,1)
        else:
            root = QHBoxLayout(self)
            root.setContentsMargins(10, 8, 10, 8)
            root.setSpacing(10)
        summary = db.siparis_ozeti(siparis)
        self._selected_checkbox = None
        self._selected_tag = None
        self._progress = {}

        left = QVBoxLayout(); left.setContentsMargins(0, 0, 0, 0); left.setSpacing(5)
        head = QHBoxLayout(); head.setContentsMargins(0, 0, 0, 0); head.setSpacing(6)
        if status == 'aktif' and on_check:
            cb = QCheckBox()
            cb.setAccessibleName(f"Sipariş {siparis['id']} seçimi")
            cb.setToolTip('Kargo fişi için bu siparişi seç')
            cb.setChecked(selected)
            cb.stateChanged.connect(lambda state: on_check(str(siparis['id']), bool(state)))
            self._selected_checkbox = cb
            head.addWidget(cb)
        head.addWidget(text('#' + siparis_numarasi(siparis), 'OrderID'))
        role = 'OrderPlatformDone' if status == 'tamamlandi' else 'OrderPlatform'
        head.addWidget(text(str(siparis.get('platform') or 'Manuel'), role))
        selected_tag = text('✓ Seçili', 'OrderSelectedTag')
        selected_tag.setVisible(selected)
        self._selected_tag = selected_tag
        head.addWidget(selected_tag)
        head.addStretch()
        left.addLayout(head)
        ship = button(str(siparis.get('kod') or 'Kargo kodu yok') + '   ⧉', 'CopyCode')
        ship.setToolTip('Kargo kodunu veya adresi panoya kopyala')
        ship.setFixedHeight(32)
        ship.setMinimumWidth(0)
        ship.setToolTip(f"{siparis.get('kod') or 'Kargo kodu yok'}\nKopyalamak için tıklayın.")
        ship.clicked.connect(lambda: QApplication.clipboard().setText(str(siparis.get('kod', ''))))
        left.addWidget(ship)
        left.addWidget(text(readable_date(siparis.get('tarih', '')), 'OrderMeta'))
        if status == 'tamamlandi' and siparis.get('tamamlanma_tarihi'):
            left.addWidget(text(('İade · ' + readable_date(siparis['iade_tarihi'])) if returned else ('Tamamlandı · ' + readable_date(siparis['tamamlanma_tarihi'])), 'OrderReturnedDate' if returned else 'OrderDoneDate'))
        category=db.kargo_kategorisi(siparis)
        if status in ('aktif','tamamlandi') and category in ('telafi','acik_adres') and (status=='tamamlandi' or siparis.get('kargo_ucreti') is not None):
            label = 'Telafi kargosu' if category == 'telafi' else 'Açık adres kargosu'
            value=siparis.get('kargo_ucreti')
            if allow_edit and status=='tamamlandi':
                entered=shipping_fee_entered(siparis)
                cost=button(f"Kargo: {float(value):,.2f} TL · Düzenle" if entered else 'Kargo ücreti girilmedi · Gir',
                            'OrderShippingRecorded' if entered else 'OrderShippingPending')
                cost.clicked.connect(lambda:on_open(siparis['id'],'shipping_fee'))
                cost.setToolTip('Gerçek kargo giderini ekle veya düzenle')
            else:
                cost = text(f"{label}: {float(value):,.2f} TL" if value is not None else f"{label}: girilmedi", 'OrderShippingCost')
            left.addWidget(cost)
        highlight = QHBoxLayout()
        highlight.setSpacing(6)
        qty_role = 'OrderPoolQty' if status == 'havuz' else 'OrderActiveQty'
        pages_role = 'OrderPoolPages' if status == 'havuz' else 'OrderActivePages'
        highlight.addWidget(text(f"{summary['adet']} kitap", qty_role))
        highlight.addWidget(text(f"{summary['sayfa']:,} sayfa", pages_role))
        highlight.addStretch()
        left.addLayout(highlight)
        finance = QHBoxLayout(); finance.setContentsMargins(0, 0, 0, 0); finance.setSpacing(5)
        ciro = float(siparis.get('ciro', 0) or 0)
        # Very large sales values get a compact badge; exact amount remains on hover.
        short_ciro = f'{ciro/1_000_000:,.2f} Mn ₺' if ciro >= 1_000_000 else f'{ciro:,.2f} ₺'
        is_telafi = category == 'telafi'
        revenue = text('İADE' if returned else ('TELAFİ SİPARİŞ' if is_telafi else short_ciro),
                       'OrderReturnedTag' if returned else ('OrderTelafiPill' if is_telafi else 'OrderRevenuePill'))
        revenue.setToolTip('Telafi siparişi · Satış cirosu 0 TL; kargo gideri ayrı kaydedilir.'
                           if is_telafi else f'Kesin ciro: {ciro:,.2f} ₺')
        if returned:revenue.setToolTip('İade edilen satış: '+('0,00 TL' if is_telafi else short_ciro))
        revenue.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if is_telafi:
            revenue.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)
            revenue.setMinimumWidth(max(88, revenue.sizeHint().width(),
                                        revenue.fontMetrics().horizontalAdvance('TELAFİ SİPARİŞ') + 16))
        else:
            revenue.setMinimumWidth(88)
            revenue.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        finance.addWidget(revenue, 1)
        sb_badge = text(f"SB {summary['sb']}", 'BadgeSB')
        rnk_badge = text(f"RNK {summary['rnk']}", 'BadgeRNK')
        for badge in (sb_badge, rnk_badge):
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        finance.addWidget(sb_badge)
        finance.addWidget(rnk_badge)
        left.addLayout(finance)
        left.addStretch()
        left_box = QWidget(); left_box.setLayout(left); left_box.setFixedWidth(278 if status == 'tamamlandi' else 264)
        root.addWidget(left_box)
        self._left_box = left_box

        self.covers_area = OrderCoversArea(db, siparis, covers, status)
        root.addWidget(self.covers_area, 1)

        right = QVBoxLayout()
        right.setContentsMargins(5, 5, 5, 5)
        right.setSpacing(8)
        if status in ('aktif', 'tamamlandi'):
            progress_group = QFrame()
            progress_group.setObjectName('OrderProgressGroup')
            progress_lay = QVBoxLayout(progress_group)
            progress_lay.setContentsMargins(6, 3, 6, 5)
            progress_lay.setSpacing(3)
            for name, key, kind in (('Hazır', 'hazir', 'ReadyProgress'), ('Koli', 'koli', 'BoxProgress')):
                line = QHBoxLayout()
                line.setContentsMargins(0, 0, 0, 0)
                line.setSpacing(6)
                line.addWidget(text(name, 'OrderProgressCaption'))
                line.addStretch(1)
                number = text(f"{summary[key]}/{summary['adet']}", 'OrderProgressNumber')
                number.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                line.addWidget(number)
                progress_lay.addLayout(line)
                progress = QProgressBar()
                progress.setObjectName(kind)
                progress.setTextVisible(False)
                progress.setFixedHeight(7)
                progress.setRange(0, max(1, summary['adet']))
                progress.setValue(summary[key])
                progress.setToolTip('Hazırlanan kitapların oranı' if key == 'hazir'
                                    else 'Kolilenen kitapların oranı')
                progress_lay.addWidget(progress)
                self._progress[key] = (number, progress)
            right.addWidget(progress_group)
        else:
            pool_info = text('SİPARİŞ HAVUZU', 'OrderPoolInfo')
            pool_info.setToolTip('Sipariş henüz aktife alınmadı')
            right.addWidget(pool_info)
        if self._notice_pending:
            self._notice_btn=button('⚠ Siparişin notunu\nincele' if initial_note_notice(siparis)
                                    else '⚠ Siparişle ilgili\ngüncelleme var')
            self._notice_btn.setFixedHeight(38)
            self._notice_btn.setToolTip('Değişiklikleri okumak ve onaylamak için tıklayın')
            self._notice_btn.clicked.connect(lambda:on_open(siparis['id'],'notice'))
            right.addWidget(self._notice_btn)
            self._notice_timer=QTimer(self)
            self._notice_timer.setInterval(700)
            self._notice_timer.timeout.connect(self._pulse_notice)
            self._pulse_notice()
        detail = button('Sipariş detayı', 'DetailAction')
        detail.setToolTip('Hazırlama, kolileme ve kitap PDF ekranını aç')
        detail.clicked.connect(lambda: on_open(siparis['id'], 'track'))
        detail.setFixedHeight(40 if status == 'havuz' else 36)
        right.addWidget(detail)
        row = QHBoxLayout(); row.setSpacing(7)
        if status == 'havuz':
            primary = button('Aktife al', 'Success')
            primary.clicked.connect(lambda: on_status(siparis, 'aktif'))
            primary.setFixedHeight(40)
            primary.setEnabled(not self._notice_pending)
            if self._notice_pending:primary.setToolTip('Önce sipariş güncellemesini okuyun')
            primary.setMinimumWidth(0)
            row.addWidget(primary, 1)
            if on_delete:
                delete_direct=button('Sil', 'PoolDeleteAction')
                delete_direct.setFixedHeight(40)
                delete_direct.setMinimumWidth(70)
                delete_direct.setToolTip('Siparişi onay alarak kalıcı sil')
                delete_direct.clicked.connect(lambda: on_delete(siparis))
                row.addWidget(delete_direct, 0)
        elif status == 'aktif':
            self._complete_btn = button('Tamamla', 'Success')
            self._complete_btn.setEnabled(db.kolileme_tamam(siparis) and not self._notice_pending)
            self._complete_btn.setToolTip('Bütün kitaplar kolilendiğinde kullanılabilir')
            self._complete_btn.clicked.connect(lambda: on_status(siparis, 'tamamlandi'))
            self._complete_btn.setFixedHeight(36)
            self._complete_btn.setMinimumWidth(0)
            row.addWidget(self._complete_btn, 1)
        else:
            done = text('↩ İade edildi' if returned else '✓ Tamamlandı', 'OrderReturnedTag' if returned else 'OrderDoneTag')
            done.setAlignment(Qt.AlignmentFlag.AlignCenter)
            done.setFixedHeight(36)
            row.addWidget(done, 1)
        more = QToolButton(); more.setObjectName('MoreActions'); more.setText('▾')
        more.setFixedSize(38, 36)
        more.setToolTip('Diğer sipariş işlemleri')
        more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(more); menu.setObjectName('OrderActionsMenu')
        if status != 'tamamlandi' and allow_order_edit:
            edit = QAction('Siparişi düzenle', menu)
            edit.triggered.connect(lambda: on_open(siparis['id'], 'edit'))
            menu.addAction(edit)
        if allow_edit and ((category=='acik_adres' and status in ('aktif','tamamlandi')) or (category=='telafi' and status=='tamamlandi')):
            fee=QAction('Kargo ücreti ekle / düzenle',menu)
            fee.triggered.connect(lambda:on_open(siparis['id'],'shipping_fee'))
            menu.addAction(fee)
        if status == 'aktif':
            pool = QAction('Havuza geri al', menu)
            pool.triggered.connect(lambda: on_status(siparis, 'havuz'))
            menu.addAction(pool)
            if on_delete:
                delete = QAction('Siparişi kalıcı olarak sil', menu)
                delete.triggered.connect(lambda: on_delete(siparis))
                menu.addSeparator()
                menu.addAction(delete)
        elif status == 'havuz' and on_delete:
            delete = QAction('Siparişi sil', menu)
            delete.triggered.connect(lambda: on_delete(siparis))
            menu.addSeparator(); menu.addAction(delete)
        elif status == 'tamamlandi':
            if allow_edit:
                refund=QAction('İadeyi geri al' if returned else 'İade edildi olarak işaretle',menu)
                refund.triggered.connect(lambda:on_open(siparis['id'],'return_state'))
                menu.addAction(refund)
                if returned:
                    edit_reason=QAction('İade sebebini düzenle',menu)
                    edit_reason.triggered.connect(lambda:on_open(siparis['id'],'return_reason'))
                    menu.addAction(edit_reason)
            reopen = QAction('Aktife geri al', menu)
            reopen.setEnabled(not returned)
            reopen.triggered.connect(lambda: on_status(siparis, 'aktif'))
            menu.addAction(reopen)
            if on_delete and not returned:
                delete = QAction('Siparişi sil', menu)
                delete.triggered.connect(lambda: on_delete(siparis))
                menu.addSeparator(); menu.addAction(delete)
        more.setMenu(menu)
        if status != 'havuz' or allow_order_edit or allow_edit:
            row.addWidget(more)
        right.addLayout(row)
        if status == 'havuz':
            right.addStretch(1)
        box = QFrame()
        box.setObjectName('OrderRightPanel')
        box.setLayout(right)
        box.setFixedWidth(216 if status == 'havuz' else 205)
        root.addWidget(box)
        self._right_box = box
        if returned:
            full_reason=' '.join(str(siparis.get('iade_sebebi') or '').split()) or 'Belirtilmedi'
            short_reason=full_reason if len(full_reason)<=180 else full_reason[:177]+'…'
            reason_label=text('İade sebebi: '+short_reason,'OrderReturnReason')
            reason_label.setWordWrap(True)
            reason_label.setMaximumHeight(44)
            reason_label.setToolTip('İade sebebi: '+full_reason)
            outer.addWidget(reason_label)
        self.set_selected(selected)

    def showEvent(self,event):
        super().showEvent(event)
        if self._notice_pending:
            self._notice_timer.start()

    def hideEvent(self,event):
        if self._notice_pending:
            self._notice_timer.stop()
        super().hideEvent(event)

    def _pulse_notice(self):
        if not self._notice_pending:
            return
        self._pulse_on=not self._pulse_on
        accessible=colorblind_enabled()
        if accessible:
            bg,fg=('#ffed00','#241c00') if self._pulse_on else ('#ffff8a','#241c00')
        else:
            bg,fg=('#ffcb40','#362000') if self._pulse_on else ('#a74a00','#ffffff')
        border='#ffed00' if accessible else '#ffaa17'
        self._notice_btn.setStyleSheet(f'QPushButton {{background:{bg};color:{fg};font-size:11px;font-weight:900;border:2px solid {border};border-radius:6px;padding:1px;}}')
        if self.isVisible():
            self.update()

    def paintEvent(self,event):
        super().paintEvent(event)
        if not self._notice_pending:
            return
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        accessible=colorblind_enabled()
        color=QColor(('#ffed00' if self._pulse_on else '#fff48a') if accessible
                     else ('#ffc328' if self._pulse_on else '#ff8b21'))
        strokes=((10,90,6),(6,180,4),(3,255,2)) if accessible else ((7,65,4),(4,140,3),(2,255,2))
        for width,alpha,inset in strokes:
            color.setAlpha(alpha)
            pen=QPen(color,width)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(self.rect().adjusted(inset,inset,-inset,-inset),11,11)
        painter.end()

    def set_compact_mode(self, compact):
        compact = bool(compact)
        if getattr(self, '_compact', None) == compact:
            return
        self._compact = compact
        self._left_box.setFixedWidth((248 if compact else 278) if self._status=='tamamlandi' else (232 if compact else 264))
        self._right_box.setFixedWidth((194 if compact else 216) if self._status=='havuz' else (170 if compact else 205))
        # Dense orders need a third row on smaller screens; only the affected
        # row grows, not the whole application's font/theme.
        total = len(self.covers_area._cards)
        self.setFixedHeight((226 if compact and total >= 18 else (202 if self._status=='tamamlandi' else 186))+(43 if self._notice_pending else 0)+(48 if self._returned else 0))
        self.covers_area._pending_reflow.start(0)

    def set_selected(self, selected):
        selected = bool(selected)
        if self._selected_checkbox is not None:
            self._selected_checkbox.blockSignals(True)
            self._selected_checkbox.setChecked(selected)
            self._selected_checkbox.blockSignals(False)
        if self._selected_tag is not None:
            self._selected_tag.setVisible(selected)
        if self.property('orderSelected') != selected:
            self.setProperty('orderSelected', selected)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()

    def refresh_progress(self, db, order):
        summary = db.siparis_ozeti(order)
        for key, (value, bar) in self._progress.items():
            value.setText(f"{summary[key]}/{summary['adet']}")
            bar.setRange(0, max(1, summary['adet']))
            bar.setValue(summary[key])
        self.covers_area.update_groups(db, order)
        if hasattr(self, '_complete_btn'):
            self._complete_btn.setEnabled(db.kolileme_tamam(order) and not pending_notice(order))


def refresh_accessible_order_widgets():
    app=QApplication.instance()
    if not app:return
    from siparis_ilerleme_gostergesi import TrackProgressPills
    # Change existing cards in-place; don't rebuild the orders or lose scroll.
    for widget in app.allWidgets():
        if isinstance(widget,(ProgressCover,TrackProgressPills)):
            widget.update()
        elif isinstance(widget,SiparisKarti):
            if widget._notice_pending:widget._pulse_notice()
            widget.update()
        elif isinstance(widget,QFrame) and hasattr(widget,'_track_progress_group'):
            set_boxed_card_style(widget,widget._track_progress_group,widget._track_progress_active)
        elif isinstance(widget,QFrame) and widget.property('bookFullyBoxed') is not None:
            packed=bool(widget.property('bookFullyBoxed'))
            set_boxed_card_style(widget,{'adet':1,'koli':int(packed)})
