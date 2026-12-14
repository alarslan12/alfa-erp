import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from database import ERPDatabase

class StaffConflictArchiveTests(unittest.TestCase):
    def test_migrate_and_review_without_losing_batches(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            entries=[{'at':str(i),'reason':'conflict','batch':{'kind':'progress','events':[{'op_id':str(i)}]}} for i in range(125)]
            outbox=root/'alfa_outbox.json'
            outbox.write_text(json.dumps({'conflicts':entries,'revision':10}),encoding='utf-8')
            db=ERPDatabase(data_dir=root,staff_mode=True)
            self.assertEqual(len(db.unreviewed_cloud_conflicts),100)
            self.assertEqual(db.unreviewed_cloud_conflicts[0]['at'],'25')
            def archived():
                return [e for p in db.conflict_archive_dir.glob('*.json') for e in json.loads(p.read_text(encoding='utf-8'))['conflicts']]
            self.assertEqual(len(archived()),25)
            seen=db.unreviewed_cloud_conflicts[:10]
            self.assertEqual(db.mark_cloud_conflicts_reviewed(seen),10)
            self.assertEqual(len(db.unreviewed_cloud_conflicts),90)
            self.assertEqual(len(archived()),35)
            reopened=ERPDatabase(data_dir=root,staff_mode=True)
            self.assertEqual(len(reopened.unreviewed_cloud_conflicts),90)
            self.assertEqual({e['at'] for e in archived()+reopened.unreviewed_cloud_conflicts},{str(i) for i in range(125)})
            self.assertEqual(reopened.pending_count,0)

    def test_archive_failure_keeps_original_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            db=ERPDatabase(data_dir=directory,staff_mode=True)
            db._conflicts=[{'at':str(i),'batch':{}} for i in range(101)]
            with patch.object(db,'_atomik_json_yaz',side_effect=OSError('disk full')):
                self.assertFalse(db._compact_staff_conflicts())
            self.assertTrue(db.conflict_archive_error)
            self.assertEqual(len(db._conflicts),101)

    def test_owner_keeps_existing_conflict_behavior(self):
        with tempfile.TemporaryDirectory() as directory:
            db=ERPDatabase(data_dir=directory)
            db._conflicts=[{'at':str(i),'batch':{}} for i in range(101)]
            self.assertFalse(db._compact_staff_conflicts())
            self.assertEqual(len(db._conflicts),101)
