"""Excel reimport must preserve active Banner Studio designs and frozen covers."""
from pathlib import Path
import shutil
import subprocess
import unittest


class BannerExcelPreserveTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_identity_reconciliation_keeps_active_design(self):
        source = (Path(__file__).resolve().parents[1] /
                  "banner_studio/static/app.js").read_text(encoding="utf-8")
        algorithm = source[source.index("function normalizeCode("):
                           source.index("function renderGroups(")]
        harness = r"""
const assert=require('node:assert/strict');
const normalize=value=>String(value||'').toLowerCase();
const state={
 catalog:[
  {book_id:'verified-1',code:'110',name:'Anatomi yeni baskı',group:'Klinik'},
  {book_id:'verified-other',code:'400',name:'Başka kitap',group:'Klinik'}
 ],
 books:[
  {id:'selected-1',book_id:'verified-1',code:'100',name:'Anatomi eski baskı',
   cover_override:'frozen-cover.png',badge_override:'5 TL',edition_override:'7. baskı'},
  {id:'selected-2',book_id:'legacy-2',code:'400',name:'Orijinal tarihi kitap',
   cover_override:'archived-image.png'},
  {id:'EXTRA-custom',code:'ÖZEL',name:'Özel kapak',group:'Harici kapak',
   cover_override:'customer.png'}
 ]};
"""
        checks = r"""
const result=reconcileSelectedBooks();
assert.equal(result.refreshed,1);
assert.equal(result.unresolved,1);
assert.equal(state.books.length,3,'Excel import must not clear banner');
assert.equal(state.books[0].code,'110');
assert.equal(state.books[0].cover_override,'frozen-cover.png');
assert.equal(state.books[0].badge_override,'5 TL');
assert.equal(state.books[0].edition_override,'7. baskı');
assert.equal(state.books[1].name,'Orijinal tarihi kitap',
 'reused code must not silently replace unrelated book');
assert.equal(state.books[2].cover_override,'customer.png');
"""
        result = subprocess.run(
            ["node", "-e", "\n".join((harness, algorithm, checks))],
            text=True,capture_output=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)


if __name__ == "__main__":
    unittest.main()
