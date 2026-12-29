"""Banner Studio performance regressions: no redundant cover/archive work."""
import json
import threading
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "banner_studio"))

import studio_cover_index
import studio_library


class CoverIndexCacheTests(unittest.TestCase):
    def test_excel_refresh_reuses_names_but_not_added_files(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "Kapaklar"
            folder.mkdir()
            (folder / "001 Anatomi.png").write_bytes(b"old")
            seen = []
            def scan(value):
                seen.append(value)
                return tuple(sorted(p.name for p in Path(value).glob("*.png")))
            cache = studio_cover_index.CoverIndexCache()
            self.assertEqual(cache.index(folder, scan), ("001 Anatomi.png",))
            self.assertEqual(cache.index(folder, scan), ("001 Anatomi.png",))
            self.assertEqual(len(seen), 1, "Unchanged Excel must not rebuild cover filenames")
            (folder / "002 Farmakoloji.png").write_bytes(b"new")
            self.assertEqual(cache.index(folder, scan),
                             ("001 Anatomi.png", "002 Farmakoloji.png"))
            self.assertEqual(len(seen), 2)
            (folder / "002 Farmakoloji.png").write_bytes(b"replaced")
            self.assertEqual(cache.index(folder, scan),
                             ("001 Anatomi.png", "002 Farmakoloji.png"))
            self.assertEqual(len(seen), 2, "Image replacement keeps same file path")
            (folder / "002 Farmakoloji.png").unlink()
            self.assertEqual(cache.index(folder, scan), ("001 Anatomi.png",))
            self.assertEqual(len(seen), 3)

    def test_nested_folder_addition_reindexes_and_explicit_invalidation(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "Kapaklar"
            folder.mkdir()
            counts = [0]
            def scan(value):
                counts[0] += 1
                return tuple(x.relative_to(value).as_posix() for x in Path(value).rglob("*.png"))
            cache = studio_cover_index.CoverIndexCache()
            self.assertEqual(cache.index(folder, scan), ())
            nested = folder / "Klinik"
            nested.mkdir()
            (nested / "Kapak.png").write_bytes(b"x")
            self.assertEqual(cache.index(folder, scan), ("Klinik/Kapak.png",))
            self.assertEqual(counts[0], 2)
            cache.invalidate(folder)
            cache.index(folder, scan)
            self.assertEqual(counts[0], 3)


class ArchiveIndexCacheTests(unittest.TestCase):
    def test_metadata_is_read_lazily_and_invalidated_on_rename(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "Kayitlar"
            archive.mkdir()
            identifier = "a" * 32
            folder = archive / identifier
            folder.mkdir()
            path = folder / "kayit.json"
            path.write_text(json.dumps({"id": identifier, "title": "Başlangıç"}),
                            encoding="utf-8")
            fresh = {"folder": None, "stamp": None, "at": 0.0, "items": None}
            with patch.object(studio_library, "ARCHIVE", archive), patch.object(
                studio_library, "_LIST_CACHE", fresh
            ):
                first = studio_library.list_designs(limit=5000)
                self.assertEqual(first[0]["title"], "Başlangıç")
                path.unlink()
                self.assertEqual(studio_library.list_designs(limit=5000)[0]["title"],
                                 "Başlangıç", "Repeated list call must reuse cache")
                path.write_text(json.dumps({"id": identifier, "title": "Başlangıç"}),
                                encoding="utf-8")
                updated = studio_library.rename_design(identifier, "Güncel")
                self.assertEqual(updated["title"], "Güncel")
                self.assertEqual(studio_library.list_designs()[0]["title"], "Güncel")
                self.assertEqual(studio_library.design_info(identifier)["id"], identifier)
                studio_library.delete_design(identifier)
                self.assertEqual(studio_library.list_designs(), [])

    def test_new_archive_record_is_detected_even_before_cache_ttl(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "Kayitlar"
            archive.mkdir()
            fresh = {"folder": None, "stamp": None, "at": 0.0, "items": None}
            with patch.object(studio_library, "ARCHIVE", archive), patch.object(
                studio_library, "_LIST_CACHE", fresh
            ):
                self.assertEqual(studio_library.list_designs(), [])
                identifier = "b" * 32
                folder = archive / identifier
                folder.mkdir()
                (folder / "kayit.json").write_text(
                    json.dumps({"id": identifier, "title": "Yeni"}),encoding="utf-8")
                self.assertEqual(studio_library.list_designs()[0]["id"], identifier)


class CoverStatusCacheTests(unittest.TestCase):
    def test_matches_are_cached_until_catalog_or_index_changes(self):
        source = (ROOT / "banner_studio" / "studio_server.py").read_text(
            encoding="utf-8")
        block = source[source.index("def _cover_status():"):
                       source.index("\ndef _safe_filename(", source.index("def _cover_status():"))]
        calls = []
        def resolve(book, index):
            calls.append(book["code"])
            return book["code"] == "1"
        catalog = [{"code": "1", "name": "Anatomi"},
                   {"code": "2", "name": "Farmakoloji"}]
        index = ({}, {})
        namespace = {
            "threading": threading, "CATALOG": catalog, "COVER_IDX": index,
            "get_cover": resolve, "_COVER_STATUS_LOCK": threading.RLock(),
            "_COVER_STATUS_CACHE": {"catalog": None,"index": None,"result": None},
        }
        exec(block, namespace)
        result = namespace["_cover_status"]()
        self.assertEqual((result["matched"], result["missing"]), (1, ["2 · Farmakoloji"]))
        self.assertEqual(len(calls), 2)
        namespace["_cover_status"]()
        self.assertEqual(len(calls), 2)
        namespace["CATALOG"] = list(catalog)
        namespace["_cover_status"]()
        self.assertEqual(len(calls), 4)
        namespace["COVER_IDX"] = ({}, {})
        namespace["_cover_status"]()
        self.assertEqual(len(calls), 6)


if __name__ == "__main__":
    unittest.main()
