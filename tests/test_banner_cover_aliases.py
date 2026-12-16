"""Cover matching after catalogue renumbering and subject abbreviations."""
import os
import tempfile
import unittest
from pathlib import Path

from banner_studio.banner_engine import cover_files, get_cover, with_cover_aliases


class BannerCoverAliasesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def make(self, filename, data=b'cover', timestamp=None):
        path = self.root / filename
        path.write_bytes(data)
        if timestamp is not None:
            os.utime(path, (timestamp, timestamp))
        return str(path)

    def index(self, catalog, registry=None):
        return with_cover_aliases(cover_files(str(self.root)), catalog, registry or {})

    def test_subject_abbreviation_preserves_publisher_and_series(self):
        row = {'code': '151', 'name': 'DUSDATA 33 Protetik'}
        correct = self.make('123 DUSDATA 33 Protetik Diş Tedavisi.jpg')
        self.make('151 DUSDATA Konu Protetik Diş Tedavisi.jpg')
        self.assertEqual(get_cover(row, self.index([row])), correct)

    def test_other_verified_registry_alias(self):
        row = {'code': '674', 'name': 'TUSDATA Vaka Kampı 1. Cilt Temel', 'book_id': 'test-id'}
        correct = self.make('510 TUSDATA Vaka 1. Cilt Temel.jpg')
        registry = {'tusdata vaka 1 cilt temel': 'test-id'}
        self.assertEqual(get_cover(row, self.index([row], registry)), correct)

    def test_current_code_jpg_png_uses_newest(self):
        row = {'code': '152', 'name': 'DUSDATA 33 Restoratif'}
        self.make('152 DUSDATA 33 Restoratif.jpg', b'old', 100)
        correct = self.make('152 DUSDATA 33 Restoratif Diş Tedavisi.png', b'new', 200)
        self.assertEqual(get_cover(row, self.index([row])), correct)

    def test_distinct_catalog_entries_do_not_share_alias(self):
        short = {'code': '10', 'name': 'DUSDATA Konu Protetik'}
        long = {'code': '11', 'name': 'DUSDATA Konu Protetik Diş Tedavisi'}
        correct = self.make('11 DUSDATA Konu Protetik Diş Tedavisi.jpg')
        index = self.index([short, long])
        self.assertIsNone(get_cover(short, index))
        self.assertEqual(get_cover(long, index), correct)

    def test_old_duplicates_identical_or_conflicting(self):
        row = {'code': '151', 'name': 'DUSDATA 33 Protetik'}
        self.make('123 DUSDATA 33 Protetik Diş Tedavisi.jpg', b'same')
        self.make('124 DUSDATA 33 Protetik Diş Tedavisi.jpg', b'same')
        self.assertIsNotNone(get_cover(row, self.index([row])))
        self.make('124 DUSDATA 33 Protetik Diş Tedavisi.jpg', b'different')
        self.assertIsNone(get_cover(row, self.index([row])))

    def test_frozen_archive_override_wins(self):
        row = {'code': '151', 'name': 'DUSDATA 33 Protetik'}
        self.make('151 DUSDATA 33 Protetik.jpg')
        row['cover_override'] = self.make('frozen.jpg')
        self.assertEqual(get_cover(row, self.index([row])), row['cover_override'])
