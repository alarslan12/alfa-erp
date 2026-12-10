"""Two-device cloud sync simulation: fake CAS blob transport, zero network."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"banner_studio"))
import studio_cloud as cloud
import studio_cloud_sync as sync


class MemoryPrivateBackend:
    def __init__(self):
        self.manifest = None
        self.version = 0
        self.blobs = {}
        self.fail_next_cas = False
        self.total_uploads = 0

    def get_manifest(self):
        return copy.deepcopy(self.manifest), self.version

    def has_blob(self, digest):
        return digest in self.blobs

    def put_blob(self, digest, raw):
        if cloud._sha(raw) != digest:
            raise cloud.ArchiveError("Bad upload")
        self.blobs[digest] = bytes(raw)
        self.total_uploads += 1

    def get_blob(self, digest):
        return self.blobs[digest]

    def put_manifest_if_match(self, manifest, etag):
        if self.fail_next_cas:
            self.fail_next_cas = False
            self.version += 1
        if etag != self.version:
            return False
        self.manifest = copy.deepcopy(manifest)
        self.version += 1
        return True


def seed(root, identity, title="TTS"):
    folder = root/"Kayitlar"/identity
    folder.mkdir(parents=True,exist_ok=True)
    Image.new("RGB",(30,40),(100,80,30)).save(folder/"afis.png")
    (folder/"proje.json").write_text(
        json.dumps({"schema":4,"settings":{"style":"Vintage Koleksiyon"},
                    "books":[]}),encoding="utf-8")
    (folder/"kayit.json").write_text(json.dumps(
        {"id":identity,"title":title,"format":"png",
         "created_at":"2026-12-01T00:00:00+00:00"}),encoding="utf-8")
    work = root.parent/"Calisma"
    work.mkdir(exist_ok=True)
    (work/"Kitaplar.xlsx").write_bytes(b"WORKBOOK-CONTENT")


class TwoComputerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base=Path(self.tmp.name)
        self.pc1=base/"PC1"/"Tasarim_Arsivi"
        self.pc2=base/"PC2"/"Tasarim_Arsivi"
        self.id="1"*32
        seed(self.pc1,self.id)
        self.remote=MemoryPrivateBackend()

    def test_dedupe_restore_and_concurrent_conflict(self):
        first=sync.push_if_unchanged(self.pc1,self.remote,{})
        self.assertFalse(first["blocked"])
        self.assertTrue(first["manifestChanged"])
        uploaded=self.remote.total_uploads
        repeat=sync.push_if_unchanged(self.pc1,self.remote,first["lastSynced"])
        self.assertFalse(repeat["manifestChanged"])
        self.assertEqual(self.remote.total_uploads,uploaded)
        pull=sync.pull_missing_only(self.pc2,self.remote,{})
        self.assertFalse(pull["blocked"])
        self.assertEqual((self.pc2/"Kayitlar"/self.id/"kayit.json").read_bytes(),
                         (self.pc1/"Kayitlar"/self.id/"kayit.json").read_bytes())
        checkpoint=pull["lastSynced"]
        p1=self.pc1/"Kayitlar"/self.id/"proje.json"
        p2=self.pc2/"Kayitlar"/self.id/"proje.json"
        p1.write_text('{"edited":"device-A"}',encoding="utf-8")
        p2.write_text('{"edited":"device-B"}',encoding="utf-8")
        a=sync.push_if_unchanged(self.pc1,self.remote,first["lastSynced"])
        self.assertFalse(a["blocked"])
        before=copy.deepcopy(self.remote.manifest)
        b=sync.push_if_unchanged(self.pc2,self.remote,checkpoint)
        self.assertTrue(b["blocked"])
        self.assertIn(self.id,b["plan"]["conflict"])
        self.assertEqual(before,self.remote.manifest)

    def test_remote_cas_race_never_overwrites(self):
        self.remote.fail_next_cas=True
        with self.assertRaises(cloud.ConflictError):
            sync.push_if_unchanged(self.pc1,self.remote,{})
        self.assertIsNone(self.remote.manifest)

    def test_shared_excel_conflict_is_not_overwritten(self):
        first=sync.push_if_unchanged(self.pc1,self.remote,{})
        sync.pull_missing_only(self.pc2,self.remote,{})
        (self.pc2.parent/"Calisma"/"Kitaplar.xlsx").write_bytes(b"DIFFERENT-EXCEL")
        with self.assertRaises(cloud.ConflictError):
            sync.push_if_unchanged(self.pc2,self.remote,first["lastSynced"])
        self.assertEqual(self.remote.manifest["designs"],
                         first["lastSynced"])

    def test_remote_tamper_fails_before_local_restore(self):
        sync.push_if_unchanged(self.pc1,self.remote,{})
        target=next(iter(self.remote.blobs))
        self.remote.blobs[target]=b"TAMPERED"
        with self.assertRaises(cloud.ArchiveError):
            sync.pull_missing_only(self.pc2,self.remote,{})
        self.assertFalse(self.pc2.exists())


if __name__=="__main__":
    unittest.main()
