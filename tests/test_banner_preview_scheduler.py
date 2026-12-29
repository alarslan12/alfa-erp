"""Execute the actual preview scheduler in Node: no parallel/stale renders."""
from pathlib import Path
import shutil
import subprocess
import unittest


class BannerPreviewSchedulerTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_one_active_render_and_latest_state_wins(self):
        source = (Path(__file__).resolve().parents[1] /
                  "banner_studio/static/app.js").read_text(encoding="utf-8")
        scheduler = source[source.index("let renderInFlight=false;"):
                           source.index("function renderCoverOverlay(")]
        harness = r"""
const assert=require('node:assert/strict');
let callbacks={},later=0,running=0,maxRunning=0,requests=[],alerts=[];
const $=id=>boxes[id]||=(id==='previewMeta'?{textContent:''}:{src:''});
const boxes={};
const document={hidden:false,addEventListener(event,callback){callbacks[event]=callback}};
const state={books:[{code:'1'}],settings:{theme:'A',layout:'Akıllı'}};
const cropMode=false;
let renderDirty=false,previewEpoch=0,lastRenderedSignature='';
const saveDraftSoon=()=>{};
const renderCoverOverlay=()=>{};
const toast=value=>alerts.push(value);
let renderTimer=null;
const setTimeout=()=>++later;
const clearTimeout=()=>{};
const api=(_url,_opts)=>{
 running++;maxRunning=Math.max(maxRunning,running);
 return new Promise(resolve=>requests.push(data=>{running--;resolve(data)}));
};
"""
        checks = r"""
(async()=>{
 scheduleRender();
 const first=renderPoster();
 assert.equal(requests.length,1);
 state.settings.theme='B';
 scheduleRender();
 await renderPoster();
 assert.equal(requests.length,1,'must not run concurrent renders');
 requests[0]({image:'stale',positions:[]});
 await first;
 assert.notEqual($('poster').src,'stale','stale result must not paint');
 const second=renderPoster();
 assert.equal(requests.length,2);
 requests[1]({image:'latest',positions:[]});
 await second;
 assert.equal($('poster').src,'latest');
 assert.equal(maxRunning,1);
 scheduleRender();
 await renderPoster();
 assert.equal(requests.length,2,'same state must not render again');
 document.hidden=true;
 state.settings.theme='C';
 scheduleRender();
 await renderPoster();
 assert.equal(requests.length,2,'hidden tab must not render');
 document.hidden=false;
 callbacks.visibilitychange();
 const third=renderPoster();
 assert.equal(requests.length,3);
 requests[2]({image:'resumed',positions:[]});
 await third;
 assert.equal($('poster').src,'resumed');
 assert.deepEqual(alerts,[]);
})().catch(error=>{console.error(error);process.exitCode=1});
"""
        result = subprocess.run(
            ["node", "-e", "\n".join((harness, scheduler, checks))],
            capture_output=True,text=True,encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
