"""Exercise the painted controls with the production stylesheet applied."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel

from ayar_yonetimi import apply_visual_preferences
from ekran_derleme_havuzu import DerlemeHavuzuView, ExternalOrderDialog, TariffDialog
from siparis_derleme_havuzu import DerlemeHavuzu, DEFAULT_RATES


class VendorControls(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.addCleanup(self.app.setStyleSheet, self.app.styleSheet())
        for name in ('alfa_theme', 'alfa_colorblind'):
            self.addCleanup(self.app.setProperty, name, self.app.property(name))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = DerlemeHavuzu(tmp.name)
        self.root = tmp.name
        apply_visual_preferences({})

    def show_widget(self, widget):
        self.addCleanup(widget.deleteLater)
        self.addCleanup(widget.close)
        widget.show()
        self.app.processEvents()
        return widget

    def check_editor(self, spin):
        spin.setFocus()
        self.app.processEvents()
        editor = spin.lineEdit()
        self.assertTrue(editor.isVisible())
        self.assertGreaterEqual(editor.width(), editor.fontMetrics().horizontalAdvance(spin.text()) + 4)
        self.assertGreaterEqual(editor.height(), editor.fontMetrics().height())

    def test_typing_and_new_rows(self):
        d = self.show_widget(TariffDialog(self.store))
        upper = d.rows[0][1]
        upper.setFocus()
        upper.selectAll()
        QTest.keyClicks(upper, '101')
        QTest.keyClick(upper, Qt.Key.Key_Tab)
        d.add_btn.click()
        self.assertEqual(d.rows[1][0].value(), 102)
        for theme in ('koyu', 'acik', 'kontrast'):
            for mode in (False, True):
                apply_visual_preferences(dict(tema=theme, colorblind_mode=mode))
                for spin in d.costs + [s for row in d.rows for s in row[:3]]:
                    self.check_editor(spin)

    def test_import_cell_insets(self):
        d = self.show_widget(ExternalOrderDialog(self.store))
        with patch('ekran_derleme_havuzu.pdf_page_count', return_value=101):
            d.add_paths(['test.pdf'])
        entry = d.files[0]
        entry['qty'].setValue(100000)
        self.check_editor(entry['qty'])
        self.check_editor(d.price)
        self.assertGreaterEqual(entry['kind'].height(), entry['kind'].sizeHint().height())

    def test_tab_hover_and_zip_lifecycle(self):
        self.store.save_vendor('Örnek', DEFAULT_RATES)
        items = [dict(kod='1', tur='SB', adet=1)]
        catalog = {'1':dict(isim='Kitap', sayfa=100)}
        sid = self.store.add(dict(kod='REF', ciro=150), items, catalog)
        view = self.show_widget(DerlemeHavuzuView(self.store, self.root, catalog=lambda:catalog))
        tabs = view.vendor_tabs
        for index in range(tabs.count()):
            rect = tabs.tabRect(index)
            QTest.mouseMove(tabs, tabs.tabRect((index+1) % tabs.count()).center())
            before = tabs.grab(rect).toImage()
            QTest.mouseMove(tabs, rect.center())
            self.app.processEvents()
            self.assertNotEqual(before, tabs.grab(rect).toImage())
            self.assertEqual(rect, tabs.tabRect(index))
            self.assertEqual(tabs.tabAt(rect.center()), index)

        def status():
            view.refresh()
            self.app.processEvents()
            badge = view.table.cellWidget(0, 4).findChild(QLabel, 'VendorZipStatus')
            self.assertGreaterEqual(badge.width(), badge.sizeHint().width())
            return badge.text()

        self.assertIn('bekliyor', status())
        self.store.record_zip(sid, 'test.zip')
        self.assertIn('oluşturuldu', status())
        self.store.assign([sid], 'Örnek')
        self.assertIn('bekliyor', status())
        self.store.record_zip(sid, 'test2.zip')
        self.store.set_completed(sid, True)
        view.set_completed(True)
        self.assertIn('oluşturuldu', status())

    def test_checked_hover_does_not_move_or_cover_text(self):
        from PySide6.QtGui import QPainter, QPixmap
        from PySide6.QtWidgets import QPushButton, QWidget, QGridLayout, QStyle, QStyleOptionButton

        def render(button, hovered):
            option = QStyleOptionButton()
            button.initStyleOption(option)
            option.state &= ~QStyle.StateFlag.State_MouseOver
            if hovered:
                option.state |= QStyle.StateFlag.State_MouseOver
            pixmap = QPixmap(button.size())
            pixmap.fill(Qt.GlobalColor.transparent)
            with QPainter(pixmap) as painter:
                button.style().drawControl(QStyle.ControlElement.CE_PushButton, option, painter, button)
            return pixmap.toImage()

        host = QWidget()
        layout = QGridLayout(host)
        buttons = []
        for name in ('Nav', 'OrdersSubnav', 'InventoryModeTab', 'SettingsNav',
                     'SettingsThemeOption', 'OrderType', 'TrackPrintFilter',
                     'TrackUnpreparedToggle', 'TrackUnboxedToggle'):
            b = QPushButton('Tümü')
            b.setObjectName(name)
            b.setCheckable(True)
            b.setChecked(True)
            layout.addWidget(b, len(buttons) // 3, len(buttons) % 3)
            buttons.append(b)
        self.show_widget(host)
        for theme in ('koyu', 'kontrast', 'acik'):
            for mode in (True, False):
                apply_visual_preferences(dict(tema=theme, colorblind_mode=mode))
                self.app.processEvents()
                for b in buttons:
                    rect = b.geometry()
                    self.assertNotEqual(render(b, False), render(b, True), (b.objectName(), theme, mode))
                    self.assertEqual(rect, b.geometry())
                    self.assertIs(host.childAt(rect.center()), b)

    def test_tariff_hit_targets_split_and_persistence(self):
        from PySide6.QtWidgets import QLineEdit, QPushButton
        d = self.show_widget(TariffDialog(self.store))
        d.field.setText('Deneme')
        def click(control):
            if d.body.isAncestorOf(control):
                d.scroll.ensureWidgetVisible(control, 0, 6)
            self.app.processEvents()
            center = control.rect().center()
            target = control.window().childAt(control.mapTo(control.window(), center))
            self.assertIs(target, control)
            QTest.mouseClick(control, Qt.MouseButton.LeftButton)
            self.app.processEvents()

        for spin in d.costs + list(d.rows[0][:3]):
            self.check_editor(spin)
            minus, plus = spin.parentWidget().findChildren(QPushButton)
            initial = spin.value()
            self.assertLess(minus.geometry().right(),spin.x())
            self.assertGreater(plus.x(),spin.geometry().right())
            click(plus)
            self.assertAlmostEqual(spin.value(),initial+spin.singleStep())
            click(minus)
            self.assertAlmostEqual(spin.value(),initial)
        click(d.add_btn)
        menu = self.app.activePopupWidget()
        field = menu.findChild(QLineEdit,'SplitEnd')
        QTest.keyClicks(field,'101')
        click(menu.findChild(QPushButton))
        self.assertEqual(d.rows[1][0].value(),102)
        groups = [spin.parentWidget() for row in d.rows for spin in row[:3]]
        for i, group in enumerate(groups):
            for other in groups[i+1:]:
                self.assertFalse(group.geometry().intersects(other.geometry()))
        click(d.rows[1][3])
        self.assertEqual(len(d.rows),1)
        click(d.add_btn)
        click(d.save_btn)
        self.assertEqual(self.store.vendors()['Deneme'],[45,55,[[1,101,3000],[102,0,3000]]])
