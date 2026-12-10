"""Offline Banner Studio cloud contract: no Firebase, Hosting or network calls."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "banner_studio"))
import studio_cloud as cloud


class CloudArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "PC1" / "Tasarim_Arsivi"
        self.record_id = "a" * 32
        self.record = self.root / "Kayitlar" / self.record_id
        self.record.mkdir(parents=True)
        self.assets = self.root / "Gorseller"
        self.assets.mkdir()
        self.work = self.root.parent / "Calisma"
        self.work.mkdir()
        self.digested = "b" * 64 + ".png"
        image = Image.new("RGB", (35, 46), (40, 120, 170))
        image.save(self.assets / self.digested)
        image.save(self.record / "afis.png")
        image.save(self.record / "onizleme.jpg")
        self.original = {
            "id": self.record_id, "title": "Klinik Afiş",
            "format": "png", "created_at": "2026-12-01T12:00:00+00:00"
        }
        (self.record / "kayit.json").write_text(
            json.dumps(self.original), encoding="utf-8")
        project = {"schema": 4, "settings": {"theme": "Vintage Koleksiyon"},
                   "books": [{"code": "51",
                              "cover_override": str(self.assets / self.digested)}]}
        (self.record / "proje.json").write_text(
            json.dumps(project), encoding="utf-8")
        (self.work / "Kitaplar.xlsx").write_bytes(b"EXCEL")
        (self.work / "banner_running.json").write_bytes(b"PRIVATE SESSION")

    def test_backup_deduplicates_and_never_copies_session(self):
        first = cloud.build_manifest(self.root)
        self.assertEqual(len(first["designs"]), 1)
        self.assertNotIn("Calisma/banner_running.json",
                         [row["path"] for row in first["files"]])
        zip_path = self.base / "backup.zip"
        saved = cloud.make_backup(self.root, zip_path)
        valid = cloud.verify_backup(zip_path)
        self.assertEqual(saved["uniqueBlobs"], valid["uniqueBlobs"])
        self.assertEqual(valid["designs"][self.record_id],
                         first["designs"][self.record_id])
        with zipfile.ZipFile(zip_path) as z:
            self.assertEqual(len(z.namelist()),
                             valid["uniqueBlobs"] + 1)

    def test_restore_to_new_pc_keeps_uuid_and_does_not_overwrite(self):
        archive = self.base / "copy.zip"
        cloud.make_backup(self.root, archive)
        dest = self.base / "PC2" / "Tasarim_Arsivi"
        result = cloud.restore_backup(archive, dest)
        self.assertFalse(result["blocked"])
        self.assertEqual(result["designs"], 1)
        self.assertEqual((dest / "Kayitlar" / self.record_id / "kayit.json")
                         .read_bytes(), (self.record / "kayit.json").read_bytes())
        self.assertEqual(cloud.restore_backup(archive, dest)["restored"], 0)
        # Conflict blocks the full restore; never clobbers local data.
        changed = dest / "Kayitlar" / self.record_id / "proje.json"
        changed.write_text('{"local":"modified"}', encoding="utf-8")
        outcome = cloud.restore_backup(archive, dest)
        self.assertTrue(outcome["blocked"])
        self.assertEqual(outcome["restored"], 0)
        self.assertEqual(changed.read_text(encoding="utf-8"),
                         '{"local":"modified"}')

    def test_mutated_blob_rejected_before_restore(self):
        archive = self.base / "source.zip"
        cloud.make_backup(self.root, archive)
        with zipfile.ZipFile(archive) as z:
            content = {name: z.read(name) for name in z.namelist()}
        name = next(key for key in content if key.startswith("blobs/"))
        content[name] = b"tampered"
        broken = self.base / "broken.zip"
        with zipfile.ZipFile(broken, "w") as out:
            for key, value in content.items():
                out.writestr(key, value)
        with self.assertRaises(cloud.ArchiveError):
            cloud.restore_backup(broken, self.base / "PC3" / "Tasarim_Arsivi")

    def test_reject_path_traversal_and_invalid_revision(self):
        with self.assertRaises(cloud.ArchiveError):
            cloud._safe_path("Calisma/../../secret.txt")
        with self.assertRaises(cloud.ArchiveError):
            cloud._safe_path("Tasarim_Arsivi/Kayitlar/invalid/proje.json")
        with self.assertRaises(cloud.ArchiveError):
            cloud.plan_revisions({"bad": "a"*64}, {}, {})

    def test_three_way_revisions_reject_divergent_updates(self):
        ident, local, remote, base = self.record_id, "a"*64, "b"*64, "c"*64
        self.assertEqual(cloud.plan_revisions({ident: local},
                        {ident: remote}, {ident: base})["conflict"], [ident])
        self.assertEqual(cloud.plan_revisions({ident: local},
                        {ident: base}, {ident: base})["upload"], [ident])
        self.assertEqual(cloud.plan_revisions({ident: base},
                        {ident: remote}, {ident: base})["download"], [ident])
        self.assertEqual(cloud.plan_revisions({ident: local},
                        {ident: local}, {})["skip"], [ident])

    def test_approval_is_opt_in_and_revision_specific(self):
        self.assertEqual(cloud.eligible_publications(self.root), [])
        cloud.approve_publish(self.root, self.record_id, "tus-001")
        items = cloud.eligible_publications(self.root)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["groupId"], "tus-001")
        public = cloud.publication_payload(self.root, self.record_id)
        self.assertTrue(public["full"].startswith(b"RIFF"))
        self.assertNotIn("books", public["metadata"])
        self.assertNotIn("settings", public["metadata"])
        # Editing the banner invalidates the previous explicit approval.
        (self.record / "proje.json").write_text(
            '{"schema":4,"books":[],"settings":{"changed":true}}',
            encoding="utf-8")
        self.assertEqual(cloud.eligible_publications(self.root), [])
        with self.assertRaises(cloud.ArchiveError):
            cloud.publication_payload(self.root, self.record_id)


if __name__ == "__main__":
    unittest.main()
