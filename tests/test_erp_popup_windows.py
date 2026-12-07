"""Popup controls preserve modal state, embedded tabs and window geometry."""
import os
import unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import Qt, QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QDialog, QWidget
from widgets import configure_popup_window, show_popup


class PopupWindowTests(unittest.TestCase):
    def test_maximize_fullscreen_restore_and_reopen(self):
        app=QApplication.instance() or QApplication(['popup-test'])
        dialog=QDialog()
        try:
            dialog.setWindowModality(Qt.WindowModality.ApplicationModal)
            configure_popup_window(dialog)
            shortcut=dialog._alfa_fullscreen_shortcut
            configure_popup_window(dialog)
            self.assertIs(dialog._alfa_fullscreen_shortcut,shortcut)
            self.assertTrue(dialog.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint)
            self.assertEqual(dialog.windowModality(),Qt.WindowModality.ApplicationModal)
            dialog.showMaximized()
            app.processEvents()
            show_popup(dialog)
            self.assertTrue(dialog.isMaximized())
            shortcut.toggle()
            self.assertTrue(dialog.isFullScreen())
            show_popup(dialog)
            self.assertTrue(dialog.isFullScreen())
            shortcut.toggle()
            self.assertTrue(dialog.isMaximized())
            dialog.showNormal()
            shortcut.toggle()
            shortcut.toggle()
            self.assertFalse(dialog.isFullScreen())
            self.assertFalse(dialog.isMaximized())
        finally:
            dialog.close()
            dialog.deleteLater()
            QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
            app.processEvents()

    def test_embedded_dialog_is_not_made_top_level(self):
        app=QApplication.instance() or QApplication(['popup-test'])
        parent=QWidget()
        child=QDialog(parent)
        child.setWindowFlags(Qt.WindowType.Widget)
        try:
            configure_popup_window(child)
            self.assertFalse(child.isWindow())
            self.assertFalse(hasattr(child,'_alfa_fullscreen_shortcut'))
        finally:
            parent.deleteLater()
            QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
            app.processEvents()
