"""ALFA ERP Desktop - Qt/PySide6 yerel Windows masaüstü uygulaması."""
import sys, traceback, os, json
from pathlib import Path
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QStackedWidget,
 QLabel,QFrame,QGridLayout,QPushButton,QMessageBox,QInputDialog,QLineEdit,QSystemTrayIcon,QDialog,QTextEdit)
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, QUrl
from PySide6.QtGui import QIcon,QPixmap,QPainter,QFont,QColor,QPen,QPalette,QPainterPath,QDesktopServices
from database import ERPDatabase
from ekran_katalog import KatalogView
from ekran_siparis import SiparisView
from ekran_kitap_havuzu import SiparisKitapHavuzu
from tema import QSS
from ekran_analitik import AnalitikView
from ekran_envanter import EnvanterView
from urun_katalogu import GeneralProductCatalog
from ekran_ayarlar import SettingsPage
from alfa_rtdb import Workstation
from bulut_canli import Sync
from siparis_cakisma_uyarisi import ConflictNotice
from ayar_yonetimi import UserSettings, theme_styles, apply_visual_preferences, colorblind_enabled
from widgets import text,button,panel,Covers,show_popup,configure_popup_window
from alfa_hatalar import install_reporter,record_error,connect_device
from guncelleme_arayuzu import CheckWorker,should_check_today,mark_checked
from duyuru_merkezi import AnnouncementsDialog,ManualReportDialog

ROOT=Path(__file__).resolve().parent
VERSION='2.6.4'
OWNER_EDITION=(ROOT/'YONETICI_SURUMU.flag').exists()


class HudActionButton(QPushButton):
    """Paint monochrome vector icons at the actual center, independent of emoji fonts."""
    def __init__(self, glyph):
        super().__init__()
        self.glyph = glyph
        self.setObjectName('HudAction')
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(48, 48)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.width()/2, self.height()/2)
        palette = self.palette()
        group = QPalette.ColorGroup.Active if self.isEnabled() else QPalette.ColorGroup.Disabled
        pen = QPen(palette.color(group, QPalette.ColorRole.ButtonText), 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        def line(x1, y1, x2, y2):
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        if self.glyph == 'settings':
            from math import sin, cos, pi
            painter.drawEllipse(QPointF(0, 0), 6.5, 6.5)
            painter.drawEllipse(QPointF(0, 0), 2.5, 2.5)
            for i in range(8):
                angle = i*pi/4
                line(6.5*cos(angle), 6.5*sin(angle), 10*cos(angle), 10*sin(angle))
        elif self.glyph == 'shield':
            shape = QPainterPath(QPointF(0, -10))
            shape.lineTo(8, -6); shape.lineTo(8, 0)
            shape.quadTo(8, 5, 0, 10)
            shape.quadTo(-8, 5, -8, 0)
            shape.lineTo(-8, -6); shape.closeSubpath()
            painter.drawPath(shape)
            line(-3, 0, -1, 3); line(-1, 3, 4, -3)
        elif self.glyph == 'update':
            painter.drawArc(QRectF(-8, -8, 16, 16), 40*16, 300*16)
            line(6, -9, 6, -4); line(6, -4, 1, -4)
        elif self.glyph == 'report':
            shape = QPainterPath(QPointF(0, -10))
            shape.lineTo(10, 8); shape.lineTo(-10, 8); shape.closeSubpath()
            painter.drawPath(shape)
            line(0, -4, 0, 2); painter.drawPoint(QPointF(0, 5))
        painter.end()


class AlfaMain(QMainWindow):
    def __init__(self,admin_cloud=None):
        super().__init__()
        self.admin_cloud=admin_cloud
        user_root = (os.environ.get('ALFA_ERP_DATA_DIR') or
                     str(Path(os.environ.get('LOCALAPPDATA') or (Path.home()/'.local'/'share'))/'AlfaERP'))
        self.config=UserSettings(user_root)
        custom=self.config.get('ozel_katalog')
        chosen=Path(custom) if custom and Path(custom).is_file() else ROOT/'KİTAPS.xlsx'
        self.db=ERPDatabase(chosen, data_dir=user_root,staff_mode=not OWNER_EDITION)
        self.device=Workstation()
        if self.device.paired and getattr(self.device,'uid',None):
            self.db.restore_catalog_cache(self.device.uid)
        apply_visual_preferences(self.config)
        if not self.db.katalog:
            raise RuntimeError('Katalog okunamadı; KİTAPS.xlsx dosyasını kontrol edin.')
        self.covers=Covers(self.db,ROOT)
        self.setWindowTitle('ALFA ERP · Desktop')
        self.setMinimumSize(860,620)
        self.resize(1480,900)
        self.setWindowIcon(self.make_icon())
        self._last_orders_tab='havuz'
        self._analytics_unlocked=False
        self.bookpool=None
        self._derleme_store=None
        self._derleme_view=None

        holder=QWidget();holder.setObjectName('AppRoot')
        self.setCentralWidget(holder)
        root=QVBoxLayout(holder);root.setContentsMargins(0,0,0,0);root.setSpacing(0)

        # Ana ERP gezintisi: katalog, sipariş, analitik ve envanter.
        header=QFrame();header.setObjectName('ErpHudHeader')
        main_bar=QGridLayout(header)
        main_bar.setContentsMargins(12,4,12,4)
        main_bar.setHorizontalSpacing(8);main_bar.setVerticalSpacing(4)
        main_bar.setColumnStretch(0,0)
        main_bar.setColumnStretch(1,1)
        main_bar.setColumnStretch(2,0)
        self.brand=QLabel('ALFA ERP · '+('YÖNETİCİ' if OWNER_EDITION else 'PERSONEL')+'  v'+VERSION)
        self.brand.setObjectName('AlfaEditionBrand')
        self.brand.setStyleSheet('font-size:12px;font-weight:900;padding:0 3px;')
        self.brand.setToolTip('Bu bilgisayarda kurulu ALFA ERP sürümü: v'+VERSION)
        main_bar.addWidget(self.brand,0,0,Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        nav_box=QWidget();nav_row=QHBoxLayout(nav_box)
        nav_row.setContentsMargins(0,0,0,0);nav_row.setSpacing(8)
        self.nav={}
        for index,label in enumerate(('▦  Katalog','▤  Siparişler','◈  Analitik','▥  Envanter')):
            action=button(label,'Nav')
            action.setCheckable(True)
            action.setAccessibleName(label.strip())
            if index==0:
                action.clicked.connect(lambda checked=False:self.navigate(0))
            elif index==1:
                action.clicked.connect(lambda checked=False:self.open_last_orders())
            elif index==2:
                action.clicked.connect(lambda checked=False:self.navigate(2))
            else:
                action.clicked.connect(lambda checked=False:self.navigate(3))
            self.nav[index]=action
            nav_row.addWidget(action)
        main_bar.addWidget(nav_box,0,1,Qt.AlignmentFlag.AlignCenter)
        right_box=QFrame();right_box.setObjectName('HudShell');right_row=QHBoxLayout(right_box)
        right_row.setContentsMargins(7,5,7,5);right_row.setSpacing(7)
        def hud_action(symbol,label,callback,checkable=False):
            action=HudActionButton(symbol)
            action.setToolTip(label);action.setAccessibleName(label)
            action.setCheckable(checkable)
            action.clicked.connect(lambda _=False:callback())
            return action
        self.settings_btn=hud_action('settings','Ayarlar',lambda:self.navigate(4),True)
        if OWNER_EDITION:
            self.cloud_badge=text('◌ Bağlanıyor…','HudCloud')
            self.cloud_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        else:
            self.cloud_badge=QPushButton('◌ Bağlanıyor…')
            self.cloud_badge.setObjectName('HudCloud')
            self.cloud_badge.setAccessibleName('Bulut durumu ve yerel işlem çakışmaları')
            self.cloud_badge.clicked.connect(self.review_staff_conflicts)
        self.cloud_badge.setFixedSize(110,48)
        self.cloud_badge.setProperty('connectionState','pending')
        self.cloud_badge.setToolTip('Siparişler yalnızca eşleştirilmiş cihazlarda buluta aktarılır.')
        right_row.addWidget(self.cloud_badge)
        if not OWNER_EDITION:
            self.report_button=hud_action('report','Hata bildir',self.open_manual_report)
            right_row.addWidget(self.report_button)
        self.cloud_connect=hud_action('shield','Cihaz yetkisi',self.connect_cloud)
        right_row.addWidget(self.cloud_connect)
        self.update_button=hud_action('update','Duyurular ve Güncelleme Merkezi',
                                      self.open_announcements)
        right_row.addWidget(self.update_button)
        right_row.addWidget(self.settings_btn)
        main_bar.addWidget(right_box,0,2,Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        header.setFixedHeight(72)
        self._hud_header=header
        self._hud_grid=main_bar
        self._hud_nav=nav_box
        self._hud_compact=None
        root.addWidget(header)
        self._arrange_header()

        # Siparişler'e tıklanınca hemen ALTINDA, sabit yatay ikinci menü.
        self.orders_subbar=QFrame();self.orders_subbar.setObjectName('OrdersSubbar')
        subrow=QHBoxLayout(self.orders_subbar)
        subrow.setContentsMargins(12,0,12,0);subrow.setSpacing(3)
        subrow.addStretch()
        self.subnav={}
        sub_entries=(('havuz','Sipariş Havuzu'),('aktif','Aktif Siparişler'),
                     ('tamamlandi','Tamamlanan'))
        if OWNER_EDITION:
            sub_entries += (('derleme','Yerel Derlemeler'),)
        for key,label in sub_entries:
            tab=button(label,'OrdersSubnav')
            tab.setCheckable(True)
            tab.setProperty('orderStage', key)
            tab.setToolTip(f'{label} ekranını aç')
            tab.clicked.connect(lambda checked=False,k=key:
                                self.open_book_pool() if k=='pool' else self.open_order_status(k))
            subrow.addWidget(tab)
            self.subnav[key]=tab
        subrow.addStretch()
        self.orders_subbar.setFixedHeight(32)
        self.orders_subbar.setVisible(False)
        root.addWidget(self.orders_subbar)

        content=QWidget();content.setObjectName('AppBody')
        self.body=QVBoxLayout(content)
        self.body.setContentsMargins(13,5,13,8)
        self.body.setSpacing(7)

        # Katalog özel başlığı korunur; siparişlerde tekrar eden büyük başlık yok.
        self.title_widget=QWidget()
        self.title_line=QHBoxLayout(self.title_widget)
        self.title_line.setContentsMargins(0,0,0,0)
        self.title_line.setSpacing(12)
        self.page_title=text('Kitap kataloğu','PageTitle')
        self.title_line.addWidget(self.page_title)
        self.title_line.addStretch()
        self.body.addWidget(self.title_widget)

        self.stack=QStackedWidget()
        self.body.addWidget(self.stack,1)
        root.addWidget(content,1)
        # Katalog: exclusively printed books and checkout.
        self.catalog=KatalogView(self.db,self.covers,config=self.config,
                                 local_order_sink=self.add_local_derleme if OWNER_EDITION else None)
        self.title_line.insertWidget(1,self.catalog.toolbar,1)
        self.orders=SiparisView(self.db,self.covers,self.open_book_pool,admin_mode=OWNER_EDITION)
        self.analytics=AnalitikView(self.db,self.open_accounting_order,
                                     owner_edition=OWNER_EDITION)
        self.inventory=EnvanterView(self.db)
        # General products belong to INVENTORY, not the book catalog.
        self.general_catalog=GeneralProductCatalog(self.db)
        self.inventory_host=QWidget()
        self.inventory_host.setObjectName('InventoryHost')
        inv_layout=QVBoxLayout(self.inventory_host)
        inv_layout.setContentsMargins(0,0,0,0)
        inv_layout.setSpacing(9)
        inv_nav=QHBoxLayout()
        inv_nav.setContentsMargins(8,5,8,0)
        inv_nav.setSpacing(8)
        self.inventory_tabs=[]
        for index,label in enumerate(('▦  Stok ve Envanter','▤  Genel Ürünler')):
            tab=button(label,'InventoryModeTab')
            tab.setCheckable(True)
            tab.clicked.connect(lambda checked=False,n=index:self.select_inventory(n))
            self.inventory_tabs.append(tab)
            inv_nav.addWidget(tab)
        inv_nav.addStretch()
        inv_layout.addLayout(inv_nav)
        self.inventory_view=QStackedWidget()
        self.inventory_view.addWidget(self.inventory)
        self.inventory_view.addWidget(self.general_catalog)
        inv_layout.addWidget(self.inventory_view,1)
        self.inventory_tabs[0].setChecked(True)
        if OWNER_EDITION:
            from yonetici_kompakt import OwnerSettingsPage
            self.settings_page=OwnerSettingsPage(self.db,self.config,self.admin_cloud)
        else:
            self.settings_page=SettingsPage(self.db,self.config)
        for page in (self.catalog,self.orders,self.analytics,self.inventory_host,self.settings_page):self.stack.addWidget(page)
        # Reuse the existing Workstation for event-only exception reports.
        # Never send credentials, order content or stack locals to Firebase.
        connect_device(lambda:self.device)
        if OWNER_EDITION:
            self.settings_page.enable_error_stream(self.device)
            self._error_tray=QSystemTrayIcon(self.make_icon(),self)
            self._error_tray.setToolTip("ALFA ERP · Yönetici hata bildirimleri")
            if QSystemTrayIcon.isSystemTrayAvailable():
                self._error_tray.show()
        if OWNER_EDITION:
            from rtdb_owner_admin import admin_request
            # Owner role verified with RTDB Security Rules on every write.
            self.db.owner_admin_request=lambda action,**kw:admin_request(self.device,action,**kw)
            self.analytics.cloud_admin_request=self.db.owner_admin_request
        if not OWNER_EDITION:
            # Çalışan bilgisayarına işlem günlüğünün yerel kopyasını yazma.
            class NoStaffAudit:
                def record_diff(self,*_a,**_k):return 0
                def record_action(self,*_a,**_k):return None
            self.db.audit=NoStaffAudit()
        self.db.cloud_required=True
        self.live=Sync(self.device,self.db,parent=self)
        if not self.device.paired:
            self.cloud_badge.setText('◌ Bağlı değil')
            self._hud_cloud_state('offline')
            self.cloud_badge.setToolTip(
                'Uygulama girişsiz açıldı. Katalog yerelde kullanılabilir. '
                'Bulut siparişlerini görmek ve değiştirmek için cihazı bir kez eşleştir.')
        self.cloud_connect.setToolTip('Cihaz yetkisi · '+('Bağlı cihaz' if self.device.paired else 'Cihazı eşleştir'))
        # Merge rapid cloud signals and never repaint hidden order cards.
        self._cloud_changed_ids=set()
        self._cloud_orders_dirty=False
        self._cloud_catalog_dirty=False
        self._cloud_refresh_timer=QTimer(self)
        self._cloud_refresh_timer.setSingleShot(True)
        self._cloud_refresh_timer.setInterval(300)
        self._cloud_refresh_timer.timeout.connect(self._apply_cloud_changes)
        self._conflict_notice=ConflictNotice(self.db.unreviewed_cloud_conflicts)
        self._conflict_notice_timer=QTimer(self)
        self._conflict_notice_timer.setSingleShot(True)
        self._conflict_notice_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._conflict_notice_timer.timeout.connect(self._refresh_cloud_badge)
        self.live.changed.connect(self._cloud_orders_changed)
        self.live.status.connect(self._cloud_status)
        self.catalog.order_created.connect(self.order_created)
        if OWNER_EDITION:self.catalog.local_order_created.connect(self.local_derleme_created)
        self.navigate(0)
        # One local daily timer; only a due check makes one GitHub API GET.
        # No Firebase reads or dedicated polling service are added.
        self._update_job=None
        self._update_available=None
        self._announcements_dialog=None
        self._update_daily=QTimer(self)
        self._update_daily.setInterval(24*60*60*1000)
        self._update_daily.timeout.connect(self.check_background_updates)
        self._update_daily.start()
        # Announcements and update checks start after the splash closes.
        QApplication.instance().aboutToQuit.connect(self._stop_update_job)
        # Firebase pairing is explicit and remembered; legacy ticket timers
        # were intentionally removed (no idle work, no repeat login).

    def showEvent(self,event):
        super().showEvent(event)
        if not getattr(self,'_screen_linked',False):
            handle=self.windowHandle()
            if handle:
                handle.screenChanged.connect(self._attach_screen)
                self._screen_linked=True
                self._attach_screen(handle.screen())

    def _attach_screen(self,screen):
        if screen is None:
            return
        if getattr(self,'_attached_screen',None) is not screen:
            old=getattr(self,'_attached_screen',None)
            if old is not None:
                try: old.availableGeometryChanged.disconnect(self._screen_geometry_changed)
                except (RuntimeError,TypeError): pass
            screen.availableGeometryChanged.connect(self._screen_geometry_changed)
            self._attached_screen=screen
        self._screen_changed(screen)

    def _screen_geometry_changed(self,_geometry):
        self._screen_changed(getattr(self,'_attached_screen',None))

    def _screen_changed(self,screen):
        # Qt 6 automatically handles screen DPI. Keep the current window within
        # the newly selected monitor and let its layouts recalculate in place.
        if screen is None:
            return
        area=screen.availableGeometry()
        new_w=min(self.width(),max(760,area.width()-24))
        new_h=min(self.height(),max(540,area.height()-24))
        self.setMinimumSize(min(760,new_w),min(540,new_h))
        if self.width()!=new_w or self.height()!=new_h:
            self.resize(new_w,new_h)
        frame=self.frameGeometry()
        if not area.intersects(frame):
            frame.moveCenter(area.center())
            self.move(frame.topLeft())

    def _arrange_header(self):
        if not hasattr(self,'_hud_grid'):
            return
        compact=self.width()<max(1180,self._hud_nav.minimumSizeHint().width()+610)
        if compact==self._hud_compact:
            return
        self._hud_compact=compact
        grid=self._hud_grid
        grid.removeWidget(self._hud_nav)
        if compact:
            grid.addWidget(self._hud_nav,1,0,1,3,Qt.AlignmentFlag.AlignCenter)
            self._hud_header.setFixedHeight(118)
        else:
            grid.addWidget(self._hud_nav,0,1,Qt.AlignmentFlag.AlignCenter)
            self._hud_header.setFixedHeight(72)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self._arrange_header()
        if hasattr(self,'body'):
            narrow=self.width()<1120
            self.body.setContentsMargins(7 if narrow else 13,4 if narrow else 5,7 if narrow else 13,6 if narrow else 8)

    def make_icon(self):
        # Use the same branded icon as the native EXE, taskbar and installer.
        logo=ROOT/'assets'/'icons'/('alfa_yonetici.ico' if OWNER_EDITION else 'alfa_personel.ico')
        if logo.is_file():
            return QIcon(str(logo))
        pix=QPixmap(64,64);pix.fill(QColor('#f1b46f'))
        paint=QPainter(pix)
        paint.setPen(QColor('#151c28'))
        font=QFont('Segoe UI',35);font.setBold(True)
        paint.setFont(font)
        paint.drawText(pix.rect(),Qt.AlignmentFlag.AlignCenter,'A')
        paint.end()
        return QIcon(pix)

    def open_manual_report(self):
        if not OWNER_EDITION:
            ManualReportDialog(self).exec()

    def open_announcements(self,release=None):
        edition='owner' if OWNER_EDITION else 'staff'
        dialog=AnnouncementsDialog(VERSION,edition,self.config.data_dir,
                                    release or self._update_available,self)
        self._announcements_dialog=dialog
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def _show_whats_new_once(self):
        # The in-app changelog is bundled; no network request for this popup.
        file=Path(self.config.data_dir)/'alfa_whats_new.json'
        try:
            before=json.loads(file.read_text(encoding='utf-8'))
        except (OSError,ValueError,TypeError):
            before={}
        if before.get('version')==VERSION:return
        # Show release history once for each new Suite install/upgrade.
        try:
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_text(json.dumps({'version':VERSION}),encoding='utf-8')
        except OSError:
            pass
        self.open_announcements()

    def check_background_updates(self):
        if self._update_job is not None:return
        edition='owner' if OWNER_EDITION else 'staff'
        if not should_check_today(self.config.data_dir,edition):return
        try:mark_checked(self.config.data_dir,edition)
        except (OSError,ValueError):return
        job=CheckWorker(VERSION,edition,self)
        self._update_job=job
        outcome={'release':None}
        job.done.connect(lambda data:outcome.update(release=data))
        def completed():
            job.wait()
            self._update_job=None
            data=outcome['release']
            if data and data.get('available'):
                self._update_available=data
                tag=str(data.get('version') or '')
                self.update_button.setProperty('updateAvailable',True)
                self.update_button.setToolTip('Yeni sürüm v'+tag+' · Duyurular ve Güncelleme Merkezi')
                self.update_button.style().unpolish(self.update_button)
                self.update_button.style().polish(self.update_button)
                self.update_button.update()
                notice=Path(self.config.data_dir)/('alfa_last_update_popup_'+edition+'.json')
                try:
                    saved=json.loads(notice.read_text(encoding='utf-8'))
                except (OSError,ValueError,TypeError):
                    saved={}
                if saved.get('version')!=tag:
                    try:notice.write_text(json.dumps({'version':tag}),encoding='utf-8')
                    except OSError:pass
                    self.statusBar().showMessage('Yeni kararlı sürüm: v'+tag,22000)
                    QTimer.singleShot(250,lambda:self.open_announcements(data))
        job.finished.connect(completed)
        job.finished.connect(job.deleteLater)
        job.start()

    def _stop_update_job(self):
        job=self._update_job
        if job is not None and job.isRunning():
            job.requestInterruption()
            job.wait()

    def open_last_orders(self):
        if self._last_orders_tab=='pool':
            self.open_book_pool()
        else:
            self.open_order_status(self._last_orders_tab)

    def _mark_navigation(self,index,sub=None):
        self.nav[0].setChecked(index==0)
        self.nav[1].setChecked(index==1)
        self.nav[2].setChecked(index==2)
        self.nav[3].setChecked(index==3)
        self.settings_btn.setChecked(index==4)
        self.orders_subbar.setVisible(index==1)
        self.title_widget.setVisible(index==0)
        self.catalog.toolbar.setVisible(index==0)
        for key,tab in self.subnav.items():
            tab.setChecked(index==1 and key==sub)

    def select_inventory(self,index):
        """Inventory owns the shared general-product master and stock view."""
        self.inventory_view.setCurrentIndex(index)
        for n,tab in enumerate(self.inventory_tabs):
            tab.setChecked(n==index)
        if index==0:
            self.inventory.refresh()
        else:
            self.general_catalog.refresh()

    def connect_cloud(self):
        """One-time anonymous Firebase identity plus owner device approval."""
        from firebase_pair_ui import PairDialog
        dialog=PairDialog(client=self.device,owner=OWNER_EDITION,parent=self)
        if dialog.exec()!=dialog.DialogCode.Accepted:
            return
        # PairDialog shares self.device: identity was already persisted by the
        # registration worker. reload() here can race concurrent Firebase
        # refresh/SSE threads and reset a working token unnecessarily.
        if not self.device.paired:
            QMessageBox.warning(self,'Firebase bağlantısı',
                'Cihaz oturumu kaydedilemedi. Veriler yerelde korunuyor.')
            return
        self.cloud_connect.setEnabled(False)
        QTimer.singleShot(150, self._activate_cloud_after_pairing)

    def _activate_cloud_after_pairing(self):
        try:
            if not self.device.paired:
                raise RuntimeError("Firebase cihaz kimliği kaydedilemedi.")
            # An already-paired machine started Sync at application launch.
            # Refresh it in place instead of starting its timers/watchers again.
            if self.live.timer.isActive():
                self.live.force_pull=True
                self.live._pull_retry_after=0
                self.live.pull()
            else:
                self.live.activate()
            connect_device(lambda:self.device)
            if OWNER_EDITION:
                self.settings_page.enable_error_stream(self.device)
            self.cloud_badge.setToolTip('Firebase Realtime Database eşitlemesi kontrol ediliyor.')
        except Exception as exc:
            self.cloud_badge.setText('◌ Bağlantı bekliyor')
            self._hud_cloud_state('offline')
            QMessageBox.warning(self,'Firebase eşitleme başlatılamadı',
                str(exc) + '\\nCihaz kaydı korunuyor; yeniden yetkilendirme gerekmez.')
        finally:
            self.cloud_connect.setEnabled(True)

    def navigate(self,index):
        if index==2 and not self._analytics_unlocked:
            from analytics_access import AnalyticsGate
            pin=AnalyticsGate(owner=OWNER_EDITION,parent=self)
            if pin.exec()!=pin.DialogCode.Accepted:
                return
            self._analytics_unlocked=True
        if index==1:
            self.open_last_orders()
            return
        self.stack.setCurrentIndex(index)
        self._mark_navigation(index)
        if index==0 and self._cloud_catalog_dirty:
            self._cloud_catalog_dirty=False
            self.catalog.refresh_grid()
            self.catalog.update_cart()
        if index==2:
            self.analytics.refresh()
        elif index==3:
            self.select_inventory(self.inventory_view.currentIndex())
        elif index==4:
            self.settings_page.show_tab(self.settings_page.current_tab)

    def _cloud_orders_changed(self,ids):
        """Coalesce cloud signals; hidden pages can refresh on navigation."""
        if not ids:return
        self._cloud_changed_ids.update(str(item) for item in ids)
        if not self._cloud_refresh_timer.isActive():
            self._cloud_refresh_timer.start()

    def _apply_cloud_changes(self):
        ids=set(self._cloud_changed_ids)
        self._cloud_changed_ids.clear()
        if not ids:return
        page=self.stack.currentWidget()
        catalog_changed='__katalog__' in ids
        if catalog_changed:
            self.covers.refresh()
            self.settings_page.schedule_cover_check()
            if page is self.catalog:
                self.catalog.refresh_grid()
                self.catalog.update_cart()
                self._cloud_catalog_dirty=False
            else:
                self._cloud_catalog_dirty=True
        if '__envanter__' in ids and page is self.inventory_host:
            self.select_inventory(self.inventory_view.currentIndex())
        order_changed=catalog_changed or any(
            key not in ('__katalog__','__muhasebe__','__envanter__') for key in ids)
        if order_changed:
            if page is self.orders:
                self.orders.refresh()
                self._cloud_orders_dirty=False
            else:
                self._cloud_orders_dirty=True
                self.orders.refresh_open_track_progress()
            if self.bookpool and self.bookpool.isVisible():
                self.bookpool.refresh()
        if page is self.analytics and (order_changed or '__muhasebe__' in ids):
            self.analytics.refresh()

    def _hud_cloud_state(self,state):
        if self.cloud_badge.property('connectionState')!=state:
            self.cloud_badge.setProperty('connectionState',state)
            self.cloud_badge.style().unpolish(self.cloud_badge)
            self.cloud_badge.style().polish(self.cloud_badge)

    def _refresh_cloud_badge(self):
        state=getattr(self,'_last_cloud_state',None)
        if state is not None:self._cloud_status(*state)

    def review_staff_conflicts(self):
        if OWNER_EDITION:return
        entries=self.db.unreviewed_cloud_conflicts
        dialog=QDialog(self)
        configure_popup_window(dialog)
        dialog.setWindowTitle('Personel · Yerel bulut işlem hataları')
        dialog.resize(680,480)
        root=QVBoxLayout(dialog)
        heading=QLabel(f'{len(entries)} incelenmemiş son işlem reddi')
        heading.setWordWrap(True)
        root.addWidget(heading)
        details=QTextEdit()
        details.setReadOnly(True)
        lines=[]
        for entry in reversed(entries):
            batch=entry.get('batch') or {}
            events=batch.get('events') or batch.get('edits') or []
            numbers=', '.join('#'+str(e.get('local_id')) for e in events[:6] if e.get('local_id') is not None)
            lines.append(str(entry.get('at','—'))+' · '+numbers+' · '+str(batch.get('kind',''))+'\n'+str(entry.get('reason','')))
        details.setPlainText('\n\n'.join(lines) if lines else 'İncelenmeyi bekleyen güncel kayıt yok.')
        root.addWidget(details,1)
        note=QLabel('Reddedilen işlemler tekrar gönderilmez. Güncel siparişi kontrol edin. '
                    'İncelenen ve son 100 kayıt dışındaki eski hatalar yerel arşivde saklanır; '
                    'bekleyen gerçek işlemler silinmez.')
        note.setWordWrap(True);root.addWidget(note)
        if self.db.conflict_archive_error:
            root.addWidget(QLabel('Yerel arşive yazılamadı; kayıtlar korunuyor. Disk alanını kontrol edin.'))
        actions=QHBoxLayout()
        archive=QPushButton('Yerel arşivi aç')
        def open_archive():
            try:
                self.db.conflict_archive_dir.mkdir(parents=True,exist_ok=True)
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.db.conflict_archive_dir)))
            except OSError:
                QMessageBox.warning(dialog,'Yerel arşiv','Arşiv klasörü açılamadı.')
        archive.clicked.connect(open_archive);actions.addWidget(archive)
        actions.addStretch()
        close=QPushButton('Kapat');close.clicked.connect(dialog.reject);actions.addWidget(close)
        reviewed=QPushButton('İnceledim · arşivle')
        reviewed.setEnabled(bool(entries))
        def mark():
            try:self.db.mark_cloud_conflicts_reviewed(entries)
            except OSError:
                QMessageBox.warning(dialog,'Yerel arşiv','Kayıt durumu diske yazılamadı.')
                return
            self._refresh_cloud_badge()
            dialog.accept()
        reviewed.clicked.connect(mark);actions.addWidget(reviewed)
        root.addLayout(actions)
        try:dialog.exec()
        finally:dialog.deleteLater()

    def _cloud_status(self,online,message):
        # Pending crash reports retry ONLY on an actual connectivity transition,
        # not from a polling timer or on every ordinary sync status string.
        previous=getattr(self,"_error_was_online",False)
        self._error_was_online=bool(online)
        if online and not previous:
            connect_device(lambda:self.device)
        title='ALFA ERP '+('Yönetici' if OWNER_EDITION else 'Personel')+' v'+VERSION+' · '+('Bulut bağlı' if online else 'Bağlantı bekleniyor')
        if self.windowTitle()!=title:self.setWindowTitle(title)
        # Do not assign network status to the top-level window:
        # QWidget tooltips inherit to the entire analytics canvas and
        # shadow hover tooltips for graphs. The cloud badge below owns it.
        conflicts=self.db.unreviewed_cloud_conflicts
        new_conflict,active,remaining=self._conflict_notice.observe(conflicts)
        self._last_cloud_state=(online,message)
        if remaining:
            # Reschedule from the actual deadline; polling or a copied archive
            # cannot extend it. A timer firing early still gets another wakeup.
            import math
            self._conflict_notice_timer.start(max(1,math.ceil(remaining*1000)))
            count=len(active)
            reason=str(active[-1].get('reason') or 'Bilinmeyen işlem çakışması')
            self._hud_cloud_state('warning')
            self.cloud_badge.setText(f'⚠ {count} çakışma' if online
                else f'⚠ Eşitleme · {count}')
            self.cloud_badge.setToolTip(
                ('Bulut bağlı.\n' if online else 'Güncel eşitleme hatası: '+message[:190]+'\n')
                +'Bu oturumda yeni reddedilen işlemler kaydedildi; '
                'şu anda bekleyen kuyruk sayısı değildir.\n'
                +('Ayarlar → Hata Merkezi → Eski bulut hatalarını incele.\n'
                  if OWNER_EDITION else 'Bu rozete tıklayarak yerel çakışmaları incele.\n')
                +reason[:220])
            if new_conflict:
                self.statusBar().showMessage('Bulut işlemi reddedildi: '+reason[:170],14000)
            return
        self._conflict_notice_timer.stop()
        self._hud_cloud_state('pending' if online and self.db.pending_count else
                              'online' if online else 'offline')
        marker='● ' if online else '◌ '
        self.cloud_badge.setText(marker + ('Bulut bağlı' if online and not self.db.pending_count
            else f'{self.db.pending_count} sırada' if online else 'Çevrimdışı'))
        if online and 'incelenmemiş çakışma' in str(message).lower():
            message='Bulut bağlı · eski çakışmalar arşivde'
        if not OWNER_EDITION:
            message+='\nYerel işlem hatalarını incelemek için tıklayın.'
            if self.db.conflict_archive_error:message+='\nArşiv yazılamadı; kayıtlar korunuyor.'
        self.cloud_badge.setToolTip(message)

    def _local_derleme_store(self):
        if not OWNER_EDITION:
            raise PermissionError('Derleme havuzu yalnız Yönetici uygulamasında kullanılabilir.')
        if self._derleme_store is None:
            from siparis_derleme_havuzu import DerlemeHavuzu
            self._derleme_store=DerlemeHavuzu(self.config.data_dir)
        return self._derleme_store

    def add_local_derleme(self,info,items):
        store=self._local_derleme_store()
        sid=store.add(info,items,self.db.katalog)
        return store.get(sid)['id']

    def local_derleme_created(self,sid):
        if self._derleme_view is not None:
            self._derleme_view.show_new_orders()
        self.statusBar().showMessage(f'✓ D{sid:03d} yerel derleme havuzuna kaydedildi.',6000)

    def open_derleme_status(self,status):
        if not OWNER_EDITION:
            return
        try:
            if self._derleme_view is None:
                from ekran_derleme_havuzu import DerlemeHavuzuView
                self._derleme_view=DerlemeHavuzuView(self._local_derleme_store(),
                                                     Path(self.db.sepet_dosyasi).parent,self,
                                                     catalog=lambda:self.db.katalog, covers=self.covers)
                self.stack.addWidget(self._derleme_view)
            self._derleme_view.refresh()
        except Exception as exc:
            QMessageBox.warning(self,'Yerel derleme havuzu',str(exc))
            return
        self._last_orders_tab='derleme'
        self.stack.setCurrentWidget(self._derleme_view)
        self._mark_navigation(1,'derleme')

    def open_order_status(self,status):
        if status == 'derleme':
            self.open_derleme_status(status)
            return
        if status not in ('havuz','aktif','tamamlandi'):
            return
        self._last_orders_tab=status
        self.stack.setCurrentWidget(self.orders)
        self._mark_navigation(1,status)
        self.orders.change_status(status)
        self._cloud_orders_dirty=False
        self.live.boost()
        if status=='havuz':
            self.live.pull()

    def open_book_pool(self):
        """Genel bakış, ana ekranı değiştirmeden bağımsız popup olarak açılır."""
        if self.bookpool is None:
            self.bookpool = SiparisKitapHavuzu(self.db, self.covers,
                                               self.navigate_to_order, self)
        else:
            self.bookpool.refresh()
        show_popup(self.bookpool)
        self.bookpool.raise_()
        self.bookpool.activateWindow()

    def open_accounting_order(self,sid):
        order=next((o for o in self.db.siparisler if str(o.get('id'))==str(sid)),None)
        if not order:
            QMessageBox.warning(self,'Sipariş bulunamadı',f'#{sid} numaralı sipariş artık mevcut değil.')
            return
        self.open_order_status(self.db.siparis_durumu(order))
        self.orders.focus_order(sid)

    def navigate_to_order(self,sid):
        order=next((o for o in self.db.siparisler
                    if str(o.get('id'))==str(sid)),None)
        if not order:
            QMessageBox.warning(self,'Sipariş bulunamadı',
                                f'#{sid} numaralı sipariş artık mevcut değil.')
            self.bookpool.refresh()
            return
        # Kitap havuzu yerinde kalsın; ilgili sipariş detayını ikinci popup'ta aç.
        self.orders.open_editor(sid, 'track')

    def backup(self):
        try:
            path=self.db.yedek_al()
            QMessageBox.information(self,'Yedek oluşturuldu',
                                    f'Siparişlerin kopyası kaydedildi:\n{path}')
        except Exception as exc:
            QMessageBox.warning(self,'Yedekleme hatası',str(exc))

    def notify_admin_error(self,count):
        """One user-visible notification per real incoming cloud event."""
        msg=f"⚠ {count} yeni bilgisayar hata raporu · Ayarlar → Hata Merkezi"
        self.statusBar().showMessage(msg,14000)
        tray=getattr(self,"_error_tray",None)
        if tray and tray.isVisible():
            tray.showMessage("ALFA ERP · Yeni hata raporu",msg,
                             QSystemTrayIcon.MessageIcon.Warning,12000)

    def order_created(self):
        """Do not interrupt repeat order entry with automatic navigation."""
        if not hasattr(self,'_order_saved_toast'):
            toast=QLabel(self.centralWidget())
            toast.setObjectName('OrderSavedToast')
            toast.setAlignment(Qt.AlignmentFlag.AlignCenter)
            toast.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self._order_saved_toast=toast
            self._order_saved_timer=QTimer(self)
            self._order_saved_timer.setSingleShot(True)
            self._order_saved_timer.timeout.connect(toast.hide)
        toast=self._order_saved_toast
        bg,fg,edge,border=('#005477','#ffffff','#9be7ff',2) if colorblind_enabled() else ('#155740','#f4fff9','#55d6a7',1)
        toast.setStyleSheet(f'QLabel#OrderSavedToast {{background:{bg};color:{fg};border:{border}px solid {edge};border-radius:10px;font-size:14px;font-weight:800;padding:13px 21px;}}')
        toast.setText('Sipariş kaydedildi · Bulut eşitlemesi bekleniyor' if self.db.pending_count else '✓  Siparişiniz oluşturuldu.')
        toast.adjustSize()
        host=self.centralWidget()
        toast.move(max(12,host.width()-toast.width()-24),
                   max(12,host.height()-toast.height()-24))
        toast.show()
        toast.raise_()
        self._order_saved_timer.start(3500)

def _install_error_diagnostics():
    """Persist sanitized callback failures; no customer rows or tokens logged."""
    import datetime
    from pathlib import Path as _Path
    root=_Path(os.environ.get('ALFA_ERP_DATA_DIR') or
               _Path(os.environ.get('LOCALAPPDATA') or _Path.home())/'AlfaERP')
    errors=root/'logs'
    errors.mkdir(parents=True,exist_ok=True)
    outfile=errors/'last_error.txt'
    # Capture native Qt/PySide fatal aborts, which bypass sys.excepthook.
    # Only technical Python stack frames are written, not credentials or rows.
    try:
        import faulthandler
        native_log=(errors/'fatal_error.log').open('a',encoding='utf-8')
        faulthandler.enable(file=native_log,all_threads=True)
        globals()['_alfa_native_log_handle']=native_log
    except (OSError,RuntimeError,ValueError):
        pass
    def report(error_type,error,tb):
        record_error(error_type,error,tb,source="gui")
        try:
            trace=traceback.extract_tb(tb)
            lines=[datetime.datetime.now().isoformat(timespec='seconds'),
                   'Exception: '+error_type.__name__,
                   *('  '+_Path(frame.filename).name+':'+str(frame.lineno)+
                     ' in '+frame.name for frame in trace[-20:])]
            outfile.write_text('\n'.join(lines)+'\n',encoding='utf-8')
        except Exception:pass
        try:
            QMessageBox.critical(None,'ALFA ERP beklenmedik hata',
                 'Uygulamada beklenmedik bir hata oluştu.\n'
                 'Hata türü: '+error_type.__name__+'\n'
                 'Kayıt: '+str(outfile)+'\n'
                 'Cihazı yeniden yetkilendirmene gerek yok.')
        except Exception:pass
        # Do not allow the default PySide6 exception hook to abort the process.
    sys.excepthook=report
    # Background worker exceptions are caught as sanitized crashes too.
    import threading
    def background_exception(args):
        record_error(args.exc_type,args.exc_value,args.exc_traceback,source="thread")
    threading.excepthook=background_exception


def start():
    local=os.environ.get('ALFA_ERP_DATA_DIR') or str(
        Path(os.environ.get('LOCALAPPDATA') or Path.home())/'AlfaERP')
    install_reporter(VERSION,"owner" if OWNER_EDITION else "staff",data_dir=local)
    _install_error_diagnostics()
    app=QApplication(sys.argv)
    app.setApplicationName('ALFA ERP')
    app.setApplicationVersion(VERSION)
    app.setProperty('alfa_edition',"owner" if OWNER_EDITION else "staff")
    app.setStyle('Fusion')
    app.setStyleSheet(QSS)
    from ekran_baslangic import launch_with_splash
    return launch_with_splash(app,lambda:AlfaMain(admin_cloud=None),
                              version=VERSION,owner=OWNER_EDITION,
                              on_error=record_error)


def release_smoke_test():
    """Packaged EXE startup probe; never connects to production Firebase."""
    import tempfile
    from ekran_baslangic import StartupSplash
    class OfflineDevice:
        paired=False
        token=None
        uid=None
    original=globals()['Workstation']
    original_data=os.environ.get('ALFA_ERP_DATA_DIR')
    globals()['Workstation']=OfflineDevice
    os.environ['QT_QPA_PLATFORM']='offscreen'
    report={}
    window=None
    try:
        with tempfile.TemporaryDirectory(prefix='alfa_firebase_smoke_') as folder:
            os.environ['ALFA_ERP_DATA_DIR']=folder
            app=QApplication.instance() or QApplication(['alfa-firebase-smoke'])
            app.setStyle('Fusion')
            app.setStyleSheet(QSS)
            splash=StartupSplash(owner=OWNER_EDITION,version=VERSION)
            splash.show()
            splash.update_step('storage','Doğrulandı.')
            app.processEvents()
            if splash.progress.value()!=1:
                raise RuntimeError('Startup indicator failed')
            splash.close()
            window=AlfaMain(admin_cloud=None)
            app.processEvents()
            if window.stack.count()!=5 or not window.db.katalog:
                raise RuntimeError('ERP pages or book catalog unavailable')
            report={'ok':True,'version':VERSION,'pages':5,
                    'books':len(window.db.katalog),
                    'edition':'owner' if OWNER_EDITION else 'staff'}
            code=0
    except Exception as exc:
        report={'ok':False,'error':str(exc)[:320]}
        code=2
    finally:
        if window is not None:
            window.close()
        globals()['Workstation']=original
        if original_data is None:os.environ.pop('ALFA_ERP_DATA_DIR',None)
        else:os.environ['ALFA_ERP_DATA_DIR']=original_data
    output=os.environ.get('ALFA_SMOKE_RESULT_PATH')
    if output:
        Path(output).write_text(json.dumps(report,ensure_ascii=False),encoding='utf-8')
    return code


if __name__=='__main__':
    sys.exit(release_smoke_test() if '--self-test' in sys.argv else start())
