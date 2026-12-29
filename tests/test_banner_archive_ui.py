"""Exercise the actual JavaScript archive reconciliation using a small DOM double."""
from pathlib import Path
import shutil
import subprocess
import unittest


class BannerArchiveUiTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_reopen_preserves_deep_anchor_and_refreshes_only_changed_card(self):
        source = (Path(__file__).resolve().parents[1] /
                  "banner_studio/static/app.js").read_text(encoding="utf-8")
        archive = source[source.index("function updateCachedArchive("):
                         source.index("async function downloadArchiveSelection(")]
        harness = r"""
const assert=require('node:assert/strict');
class Element {
 constructor(){this.children=[];this.dataset={};this.scrollTop=0;this.clientHeight=500;this._ops={};this._html='';this.className='';this.value='';this.textContent='';this.classes=new Set();
 this.classList={contains:c=>this.classes.has(c),add:c=>this.classes.add(c),remove:c=>this.classes.delete(c)}}
 set innerHTML(v){this._html=v;this.children=[]}get innerHTML(){return this._html}
 append(el){this.insertBefore(el,null)}
 insertBefore(el,before){if(el.parent)el.remove();let i=before?this.children.indexOf(before):this.children.length;this.children.splice(i,0,el);el.parent=this}
 remove(){if(!this.parent)return;const p=this.parent;p.children.splice(p.children.indexOf(this),1);this.parent=null}
 querySelectorAll(s){return this.children.filter(e=>s==='.library-card'&&e.className==='library-card')}
 querySelector(s){return this._ops[s]||=(new Element())}
 get scrollHeight(){return Math.ceil(this.children.length/4)*340}
 getBoundingClientRect(){const top=this.parent?Math.floor(this.parent.children.indexOf(this)/4)*340-this.parent.scrollTop:0;return {top,bottom:top+320}}
}
const document={createElement:()=>new Element()};
const boxes={},$=id=>boxes[id]||=(new Element());
const normalize=s=>String(s).toLowerCase(),escapeHTML=s=>String(s),toast=()=>{};
const archiveDateFormatter=new Intl.DateTimeFormat('tr-TR');
let libraryVisibleCount=48,libraryLoaded=false,libraryLoading=false,libraryScrollTop=0,libraryAnchor=null;
let selectedArchiveIds=new Set(),libraryEntries=[];
const rows=Array.from({length:140},(_,i)=>({id:String(i),title:'Title '+i,created_at:'2026-12-29',format:'png',books_count:1,preview_revision:'initial'}));
const api=async()=>({items:rows.map(x=>({...x})),folder:'test'});
"""
        checks = r"""
(async()=>{
 await openLibrary();
 const list=$('libraryList');
 assert.equal(list.querySelectorAll('.library-card').length,48);
 list.children.at(-1).onclick();
 assert.equal(list.querySelectorAll('.library-card').length,96);
 list.scrollTop=6800;
 const card=list.children[80],unrelated=list.children[81];
 closeLibrary(card);
 assert.equal(libraryAnchor.id,'80');
 rows[80].preview_revision='updated';
 updateCachedArchive({...rows[80]});
 await openLibrary();
 assert.equal(list.querySelectorAll('.library-card').length,96);
 assert.equal(list.scrollTop,6800);
 assert.equal(list.children[80].dataset.id,'80');
 assert.notEqual(list.children[80],card);
 assert.ok(list.children[80].innerHTML.includes('v=updated'));
 assert.equal(list.children[81],unrelated);
 // Rename/reorder above the anchor should keep the selected record visible.
 closeLibrary(list.children[80]);
 rows.unshift({id:'new',title:'New record',created_at:'2026-12-29',format:'png',books_count:1});
 await openLibrary();
 assert.equal(list.children[81].dataset.id,'80');
 assert.equal(list.scrollTop,6800);
 // A new search resets the position deliberately; opening/closing does not.
 $('archiveSearch').value='Title 100';
 libraryVisibleCount=48;renderLibraryEntries(0);
 assert.equal(list.querySelectorAll('.library-card').length,1);
 closeLibrary();await openLibrary();
 assert.equal($('archiveSearch').value,'Title 100');
 assert.equal(list.children[0].dataset.id,'100');
})().catch(err=>{console.error(err);process.exitCode=1});
"""
        result = subprocess.run(["node", "-e", "\n".join((harness, archive, checks))],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
