"""Exercise the actual Banner Studio search functions in Node."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path


class BannerSearchTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js required')
    def test_search(self):
        source = (Path(__file__).resolve().parents[1] /
                  'banner_studio/static/app.js').read_text(encoding='utf-8')
        normalize = next(x for x in source.splitlines() if x.startswith('const normalize ='))
        code = source[source.index('function normalizeCode('):source.index('function identityName(')]
        search = source[source.index('function searchTokens('):source.index('function filteredBooks(')]
        checks = """
const assert = require('node:assert/strict');
const rows = [
 {code:'312', name:'TIPAK Konu Farmakoloji', group:'TIPAK Konu Temel'},
 {code:'313', name:'TIPAK Konu Fizyoloji', group:'TIPAK Konu Temel'},
 {code:'33', name:'DUSDATA 33 Protetik', group:'DUSDATA 33'},
 {code:'133', name:'DUSDATA 133 Protetik', group:'DUSDATA 133'},
 {code:'60', name:'TUSDATA YDUS Dahiliye', group:'TUSDATA Konu'},
 {code:'61', name:'YDUS Pediatri', group:'YDUS'},
 {code:'62', name:'DUSDATA 1+2 Anatomi', group:'DUSDATA 1+2'},
 {code:'63', name:'DUSDATA 1+20 Anatomi', group:'DUSDATA 1+20'}
];
const ids=(q,g='')=>searchCatalog(rows,g,q).map(b=>b.code);
for(const q of ['farma','Farmakoloji','TIPAK farma','farma tıpak','TIPAK Konu Farmakoloji'])
 assert.deepEqual(ids(q),['312'],q);
assert.deepEqual(ids('TIPAK Konu Temel'),['312','313']);
assert.deepEqual(ids('farma','YDUS'),[]);
assert.deepEqual(ids('33'),['33']);
assert.deepEqual(ids('DUSDATA 33'),['33']);
assert.deepEqual(ids('YDUS'),['61']);
assert.deepEqual(ids('DUSDATA 1+2'),['62']);
assert.deepEqual(ids('0312'),['312']);
assert.deepEqual(ids(''),rows.map(b=>b.code));
"""
        result = subprocess.run(['node', '-e', '\n'.join((normalize, code, search, checks))],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)
