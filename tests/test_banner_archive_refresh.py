"""Regression tests for archive preview revision and bounded image caches."""
import os
import json
from io import BytesIO
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "banner_studio"))
import banner_engine as engine
import studio_library as library


class ArchiveRefreshTests(unittest.TestCase):
    def test_same_id_save_replaces_preview_and_keeps_frozen_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pool = root / "assets"
            cover = root / "cover.png"
            Image.new("RGB", (100, 150), "red").save(cover)
            settings = engine.Settings()
            with patch.object(library, "ARCHIVE", root / "records"), patch.object(
                library, "ASSET_POOL", pool
            ), patch.object(library, "_LIST_CACHE", {"folder": None, "stamp": None, "at": 0, "items": None}):
                books = [{"name": "Kitap", "cover_override": str(cover)}]
                first = library.save_design(settings, books, Image.new("RGB", (1200, 1600), "red"),
                                            ({}, {}), engine.get_cover, name="Test")
                previous = library.image_path(first["id"]).read_bytes()
                frozen = library.get_design(first["id"])["books"]
                library.list_designs()
                # Resaving content-addressed assets must not hash them again.
                with patch.object(library.hashlib, "file_digest", side_effect=AssertionError("frozen rehash")):
                    second = library.save_design(settings, frozen, Image.new("RGB", (1200, 1600), "blue"),
                                                 ({}, {}), engine.get_cover, record_id=first["id"])
                self.assertEqual(second["id"], first["id"])
                self.assertEqual(second["created_at"], first["created_at"])
                self.assertNotEqual(second["preview_revision"], first["preview_revision"])
                self.assertNotEqual(previous, library.image_path(first["id"]).read_bytes())
                self.assertEqual(library.list_designs()[0]["preview_revision"], second["preview_revision"])
                self.assertEqual(library.get_design(first["id"])["books"], frozen)
                self.assertEqual(len(list(pool.iterdir())), 1)
                with Image.open(library.image_path(first["id"], "original")) as original:
                    self.assertEqual(original.size, (1200, 1600))
                    self.assertEqual(original.getpixel((0, 0)), (0, 0, 255))

    def test_manifest_refresh_reads_only_mutated_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ids = [f"{i:032x}" for i in range(120)]
            for ident in ids:
                folder = root / ident
                folder.mkdir()
                (folder / "kayit.json").write_text(json.dumps({"id": ident, "title": ident}), encoding="utf-8")
            cache = {"folder": None, "stamp": None, "at": 0, "items": None}
            with patch.object(library, "ARCHIVE", root), patch.object(library, "_LIST_CACHE", cache):
                self.assertEqual(len(library.list_designs()), 120)
                library.rename_design(ids[50], "New title")
                reads = []
                real_read = Path.read_text
                def tracked(path, *args, **kwargs):
                    reads.append(path)
                    return real_read(path, *args, **kwargs)
                with patch.object(Path, "read_text", tracked):
                    rows = library.list_designs()
                self.assertEqual(reads, [root / ids[50] / "kayit.json"])
                self.assertEqual(next(row["title"] for row in rows if row["id"] == ids[50]), "New title")

    def test_preview_http_cache_revalidates_unchanged_and_replaced_file(self):
        source = (ROOT / "banner_studio/studio_server.py").read_text(encoding="utf-8")
        block = source[source.index("    def _cached_image("):source.index("    def do_GET(")]
        namespace = {"cover_fingerprint": engine.cover_fingerprint}
        exec("class Handler:\n" + block, namespace)
        handler = namespace["Handler"]()
        handler.send_response = lambda status: setattr(handler, "status", status)
        handler.send_header = lambda key, value: handler.response_headers.update({key: value})
        handler.end_headers = lambda: None
        def get(path, etag=None):
            handler.headers = {"If-None-Match": etag}
            handler.response_headers = {}
            handler.wfile = BytesIO()
            handler._cached_image(path)
            return handler.status, handler.response_headers["ETag"], handler.wfile.getvalue()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "onizleme.jpg"
            path.write_bytes(b"old")
            status, etag, body = get(path)
            self.assertEqual((status, body), (200, b"old"))
            self.assertEqual(get(path, etag), (304, etag, b""))
            replacement = path.with_name("replacement.jpg")
            replacement.write_bytes(b"new")
            os.replace(replacement, path)
            status, new_etag, body = get(path, etag)
            self.assertEqual((status, body), (200, b"new"))
            self.assertNotEqual(new_etag, etag)

    def test_sized_cover_cache_reuses_decode_and_detects_replacement(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "cover.png"
            Image.new("RGB", (600, 900), "red").save(path)
            engine._cached_cover.cache_clear()
            try:
                with patch.object(engine, "_decode_cover", wraps=engine._decode_cover) as decode:
                    first = engine.sized_cover(path, (100, 150))
                    second = engine.sized_cover(path, (100, 150))
                    self.assertIs(first, second)
                    self.assertEqual(decode.call_count, 1)
                    replacement = path.with_name("replacement.png")
                    Image.new("RGB", (600, 900), "blue").save(replacement)
                    os.replace(replacement, path)
                    updated = engine.sized_cover(path, (100, 150))
                    self.assertEqual(updated.getpixel((0, 0)), (0, 0, 255, 255))
                    self.assertEqual(decode.call_count, 2)
                    engine.sized_cover(path, (800, 1200), cache=False)
                    self.assertEqual(engine._cached_cover.cache_info().currsize, 2)
                    self.assertEqual(engine._cached_cover.cache_info().maxsize, 64)
            finally:
                engine._cached_cover.cache_clear()


if __name__ == "__main__":
    unittest.main()
