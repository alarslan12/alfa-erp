"""Only Banner Studio allows preparing books before their page counts exist."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import Workbook
from PIL import Image

from banner_studio.banner_engine import (
    CANVAS, Renderer, Settings, cover_files, get_cover, read_excel, with_cover_aliases,
)
from banner_studio import studio_library


class BannerPageVisibilityTests(unittest.TestCase):
    def test_blank_pages_import_cover_render_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workbook = Workbook()
            sheet = workbook.active
            sheet.append(['Kitap Kodu', 'Kitap Adı', 'Grup', 'Sayfa'])
            sheet.append([1, 'TIPAK Konu Anatomi', 'TIPAK Konu', 240])
            sheet.append([2, 'TIPAK Konu Fizyoloji', 'TIPAK Konu', None])
            sheet.append([3, 'TIPAK Konu Patoloji', 'TIPAK Konu', 0])
            sheet.append([4, None, 'TIPAK Konu', None])
            excel = root / 'Kitaplar.xlsx'
            workbook.save(excel)
            workbook.close()
            before = excel.read_bytes()
            books = read_excel(excel)
            self.assertEqual([(b['code'], b['pages']) for b in books],
                             [('1', 240), ('2', None), ('3', None)])
            cover = root / '2 TIPAK Konu Fizyoloji.png'
            color = (17, 103, 199)
            Image.new('RGB', (180, 270), color).save(cover)
            index = with_cover_aliases(cover_files(str(root)), books, {})
            pending = books[1]
            self.assertEqual(get_cover(pending, index), str(cover))
            settings = Settings()
            renderer = Renderer(settings, [pending], index)
            image = renderer.render()
            self.assertEqual(image.size, CANVAS)
            x1, y1, x2, y2, _ = renderer.positions[0]
            self.assertEqual(image.convert('RGB').getpixel(
                (int((x1+x2)/2), int((y1+y2)/2))), color)
            archive = root / 'archive'
            with patch.multiple(studio_library, ROOT=archive,
                                ARCHIVE=archive / 'Kayitlar',
                                ASSET_POOL=archive / 'Gorseller'):
                studio_library.save_design(settings, [pending], image, index,
                                           get_cover, name='Taslak afiş')
                project_path = next(archive.glob('Kayitlar/*/proje.json'))
                project = json.loads(project_path.read_text(encoding='utf-8'))
                self.assertIsNone(project['books'][0]['pages'])
                self.assertTrue(Path(project['books'][0]['cover_override']).is_file())
            self.assertEqual(excel.read_bytes(), before)

    @unittest.skipUnless(shutil.which('node'), 'Node.js is required for browser JS checks')
    def test_browser_filters_search_and_bulk_add(self):
        script = Path(__file__).resolve().parents[1] / 'banner_studio/static/app.js'
        js = r"""
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const controls = {};
const element = id => controls[id] ||= {value:'', children:[], listeners:{},
  addEventListener(name, fn){this.listeners[name]=fn},
  append(child){this.children.push(child)}};
const ctx = vm.createContext({
  assert, console, setInterval(){}, window:{addEventListener(){}},
  document:{getElementById:element, querySelectorAll(){return []},
    addEventListener(){}, createElement(){return element('new' + Math.random())}}
});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
vm.runInContext(`
state.catalog=[
 {id:'1',code:'1',name:'TIPAK Konu Anatomi',group:'TIPAK Konu',pages:240},
 {id:'2',code:'2',name:'TIPAK Konu Fizyoloji',group:'TIPAK Konu',pages:null},
 {id:'3',code:'3',name:'DUSDATA Konu TIPAK',group:'DUSDATA Konu',pages:null},
 {id:'4',code:'4',name:'TIPAK Soru Anatomi',group:'TIPAK Soru',pages:0}
];
const ids = rows => rows.map(b=>b.id).join(',');
afterBooksChanged=()=>{};
toast=()=>{};
bindUI();
$('pageVisibility').value='all';
assert.equal(ids(filteredBooks()),'1,2,3,4');
$('pageVisibility').value='ready';
assert.equal(ids(filteredBooks()),'1');
$('pageVisibility').value='missing';
assert.equal(ids(filteredBooks()),'2,3,4');
$('pageVisibility').listeners.change();
assert.equal($('catalogCount').textContent,'3 kayıt');
$('groupFilter').value='TIPAK Konu';
assert.equal(ids(filteredBooks()),'2');
$('bookSearch').value='fizyoloji';
assert.equal(ids(filteredBooks()),'2');
$('bookSearch').value='1';
assert.equal(ids(filteredBooks()),'');
$('bookSearch').value='2';
assert.equal(ids(filteredBooks()),'2');
$('addFiltered').onclick();
assert.equal(ids(state.books),'2');
$('pageVisibility').value='ready';
$('quickGroup').value='TIPAK Konu';
$('addQuickGroup').onclick();
assert.equal(ids(state.books),'2,1');
$('pageVisibility').value='missing';
$('addQuickGroup').onclick();
assert.equal(ids(state.books),'2,1');
$('groupFilter').value='';
$('bookSearch').value='TIPAK Konu';
assert.equal(ids(filteredBooks()),'2');
$('pageVisibility').value='all';
assert.equal(ids(filteredBooks()),'1,2');
assert.equal(ids(state.books),'2,1');
assert.equal(state.catalog.length,4);
`, ctx);
"""
        result = subprocess.run([shutil.which('node'), '-e', js, str(script)],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
