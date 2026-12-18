import copy
import unittest
from siparis_cakisma_uyarisi import ConflictNotice


class ConflictNoticeTests(unittest.TestCase):
    def test_archived_entries_never_restart_banner(self):
        now = [0.]
        old = {'at': 'yesterday', 'batch': {'kind': 'progress'}, 'reason': '409'}
        notice = ConflictNotice([old], clock=lambda: now[0])
        self.assertEqual(notice.observe([copy.deepcopy(old)]), (False, [], 0.0))
        new = {'at': 'today', 'batch': {'kind': 'progress'}, 'reason': '409'}
        self.assertEqual(notice.observe([old, new]), (True, [new], 14.0))
        now[0] = 9
        self.assertEqual(notice.observe(copy.deepcopy([old,new])), (False, [new], 5.0))
        now[0] = 14
        self.assertEqual(notice.observe([old,new]), (False, [], 0.0))
        now[0] = 100
        self.assertEqual(notice.observe([old]), (False, [], 0.0))

    def test_review_and_later_new_conflict(self):
        now = [0.]
        notice = ConflictNotice(clock=lambda: now[0])
        first = {'at': '1', 'reason': '409'}
        second = {'at': '2', 'reason': '409'}
        self.assertTrue(notice.observe([first])[0])
        now[0] = 5
        self.assertEqual(notice.observe([first,second]), (True,[first,second],14.0))
        self.assertEqual(notice.observe([]), (False,[],0.0))
        self.assertEqual(notice.observe([]), (False,[],0.0))

    def test_staff_badge_restores_actual_connection_and_keeps_archive(self):
        import os
        import tempfile
        from unittest.mock import patch
        from PySide6.QtWidgets import QApplication
        from main import AlfaMain
        class OfflineWorkstation:
            paired=False
            token=None
            uid=None
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        app=QApplication.instance() or QApplication(['alfa-staff-conflict-ci'])
        now=[0.]
        old={'at':'old','reason':'409','batch':{}}
        new={'at':'new','reason':'409','batch':{}}
        original=app.styleSheet()
        theme=app.property('alfa_theme');mode=app.property('alfa_colorblind')
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ,{'ALFA_ERP_DATA_DIR':directory}), \
                patch('main.OWNER_EDITION',False),patch('main.Workstation',OfflineWorkstation),patch('main.connect_device'):
            win=AlfaMain()
            try:
                win.db._conflicts=[old]
                win._conflict_notice=ConflictNotice(win.db.unreviewed_cloud_conflicts,clock=lambda:now[0])
                win._cloud_status(True,'1 incelenmemiş çakışma · 0 işlem bekliyor')
                self.assertEqual(win.cloud_badge.property('connectionState'),'online')
                self.assertFalse(win._conflict_notice_timer.isActive())
                win.db._conflicts.append(new)
                win._cloud_status(True,'2 incelenmemiş çakışma · 0 işlem bekliyor')
                self.assertEqual(win.cloud_badge.property('connectionState'),'warning')
                self.assertIn('1 çakışma',win.cloud_badge.text())
                self.assertTrue(win._conflict_notice_timer.isActive())
                now[0]=8
                win.db._conflicts=copy.deepcopy(win.db._conflicts)
                win._cloud_status(True,'Bulut bağlı')
                self.assertEqual(win.cloud_badge.property('connectionState'),'warning')
                now[0]=14
                win._refresh_cloud_badge()
                self.assertEqual(win.cloud_badge.property('connectionState'),'online')
                self.assertFalse(win._conflict_notice_timer.isActive())
                self.assertEqual(len(win.db.unreviewed_cloud_conflicts),2)
                win._cloud_status(False,'Bağlantı kesildi')
                self.assertEqual(win.cloud_badge.property('connectionState'),'offline')
                win._cloud_status(True,'Bulut bağlı')
                self.assertEqual(win.cloud_badge.property('connectionState'),'online')
            finally:
                win.close();win.deleteLater();app.processEvents()
                app.setProperty('alfa_theme',theme);app.setProperty('alfa_colorblind',mode)
                app.setStyleSheet(original)
