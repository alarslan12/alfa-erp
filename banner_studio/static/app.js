'use strict';
const $ = id => document.getElementById(id);
const qs = s => [...document.querySelectorAll(s)];
let state={settings:{},books:[],catalog:[],palettes:{},styles:[],layouts:[],covers:0};
let renderTimer=null,selectedCover=null,cropMode=false,customTarget=null;
let renderDirty=false,previewEpoch=0,lastRenderedSignature='';
let draftTimer=null,draftReady=false,selectedArchiveIds=new Set(),libraryEntries=[];
let draftSavedPayload='',draftSaveBusy=false,draftSavePending=false;
let libraryVisibleCount=48,libraryLoaded=false,libraryLoading=false;
let libraryScrollTop=0,libraryAnchor=null;
const archiveDateFormatter=new Intl.DateTimeFormat('tr-TR',{
 timeZone:'Europe/Istanbul',day:'2-digit',month:'2-digit',year:'numeric',
 hour:'2-digit',minute:'2-digit',hour12:false
});
let currentArchive=null,archiveSaveBusy=false;
const studioClientId=(globalThis.crypto?.randomUUID?.() ||
 'studio-'+Math.random().toString(36).slice(2)+'-'+Date.now().toString(36));
function studioPresence(action){
 if(!studioNonce)return;
 const body=JSON.stringify({nonce:studioNonce,client_id:studioClientId,action});
 if(action==='closed'){
  try{navigator.sendBeacon('/api/studio/presence',new Blob([body],{type:'application/json'}))}
  catch(_err){}
  return;
 }
 fetch('/api/studio/presence',{method:'POST',headers:{'Content-Type':'application/json'},
   body,keepalive:true}).catch(()=>{});
}
setInterval(()=>studioPresence('heartbeat'),20000);
window.addEventListener('pageshow',()=>studioPresence('open'));
window.addEventListener('visibilitychange',()=>{if(!document.hidden)studioPresence('open')});

const slogans=['Güncel kaynaklar · Özenli baskı','Kitap seçimiyle hızlı sipariş','Temel · Klinik · Tam Set','Set seçenekleri için mesaj atın','Sınav hazırlığında pratik seçim','Baskı seçeneklerini birlikte belirleyelim','Güncel katalog · Düzenli kitap setleri'];
const escapeHTML = s => String(s??'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const normalize = s => String(s||'').toLocaleLowerCase('tr-TR').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/ı/g,'i').replace(/ğ/g,'g').replace(/ş/g,'s').replace(/ç/g,'c').replace(/ö/g,'o').replace(/ü/g,'u');
function toast(message){const n=$('toast');n.textContent=message;n.classList.add('show');clearTimeout(n._timer);n._timer=setTimeout(()=>n.classList.remove('show'),3400)}
function busy(message='',on=true){$('busy').classList.toggle('show',on);if(message)$('busyTitle').textContent=message}
async function api(url,options={}){const resp=await fetch(url,options);const type=resp.headers.get('Content-Type')||'';const val=type.includes('application/json')?await resp.json():await resp.blob();if(!resp.ok)throw new Error(val.error||`İstek başarısız: ${resp.status}`);return val}
function draftPayload(){return JSON.stringify({settings:state.settings,books:state.books,archive_id:currentArchive?.id||null})}
async function saveDraft(){
 if(!draftReady)return;
 if(draftSaveBusy){draftSavePending=true;return}
 const payload=draftPayload();
 if(payload===draftSavedPayload)return;
 draftSaveBusy=true;
 try{
  await api('/api/draft/save',{method:'POST',headers:{'Content-Type':'application/json'},body:payload});
  draftSavedPayload=payload;
 }catch(e){console.warn('Yerel taslak kaydedilemedi:',e.message)}
 finally{
  draftSaveBusy=false;
  if(draftSavePending){
   draftSavePending=false;
   if(draftPayload()!==draftSavedPayload)saveDraftSoon();
  }
 }
}
function saveDraftSoon(){
 if(!draftReady)return;
 clearTimeout(draftTimer);
 draftTimer=setTimeout(()=>void saveDraft(),450);
}
function showCoverStatus(result){
 const info=result?.cover_status||result||{};
 if(info.matched===undefined)return;
 const count=info.covers??state.covers;
 $('dataStatus').textContent=`${state.catalog.length} kitap · ${count} kodlu kapak · ${info.matched}/${info.total} eşleşti`;
 $('dataStatus').title=(info.missing||[]).length?
   'Eşleşmeyen ilk kitaplar: '+info.missing.join(' | '):'Tüm kitapların kapakları eşleşti';
 if(info.total&&info.matched===0){toast('Kapaklar eşleşmedi: kodu veya kitap adı dosya adıyla kontrol et. Eksikler için veri alanının üzerine gel.')}
}
window.addEventListener('pagehide',()=>{
 studioPresence('closed');
 if(!draftReady)return;
 clearTimeout(draftTimer);
 const payload=draftPayload();
 if(payload!==draftSavedPayload)
  navigator.sendBeacon('/api/draft/save',new Blob([payload],{type:'application/json'}));
});

function updateControls(){
 const s=state.settings;
 s.style=state.styles.includes(s.style)?s.style:(s.style==='Modern Vitrin'?'Minimal Premium':'Vintage Koleksiyon');
 s.layout=state.layouts.includes(s.layout)?s.layout:'Akıllı';
 s.cover_zoom=Math.max(65,Math.min(100,Number(s.cover_zoom)||100));
 s.show_codes=false;s.badge_enabled=false;
 qs('[data-setting]').forEach(el=>{
  const key=el.dataset.setting;if(!(key in s))return;
  if(el.type==='checkbox')el.checked=!!s[key];else el.value=s[key]||'';
 });
 qs('[data-offer]').forEach(el=>el.classList.toggle('active',el.dataset.offer===s.offer));
 for(const id of ['colorPriceRow','colorSingleRow']){
  const row=$(id);if(!row)continue;
  row.style.opacity=s.offer==='SB + RENKLİ'?'1':'.42';
  row.querySelector('input').disabled=s.offer!=='SB + RENKLİ';
 }
 $('coverZoom').value=s.cover_zoom||100;$('zoomValue').textContent='%'+(s.cover_zoom||100);
 $('coverSpacing').value=s.cover_spacing??12;$('spacingValue').textContent=(s.cover_spacing??12)+' px';
 qs('.palette-card').forEach(el=>el.classList.toggle('active',el.dataset.theme===s.theme));
 $('styleSelect').value=s.style;
 $('layoutSelect').value=s.layout||'Akıllı';
 const sliders=[['editionSize','edition_font_size',' pt'],['coverEditionSize','cover_edition_font_size',' pt'],['coverBadgeSize','cover_badge_font_size',' pt']];
 sliders.forEach(([id,key,suffix])=>{const el=$(id);if(!el)return;el.value=s[key]??20;$(id+'Value').textContent=el.value+suffix});
 // Dışa aktarma kalitesi artık kaydetme penceresinde seçilir.
}
function generatePresets(){
 const p=$('paletteGrid');p.innerHTML='';
 Object.entries(state.palettes).forEach(([name,c])=>{
  let el=document.createElement('button');el.className='palette-card';el.dataset.theme=name;
  el.innerHTML=`<div class="palette-demo" style="background:linear-gradient(140deg,${c.base},${c.end});color:${c.ink};border-bottom:5px solid ${c.accent}">Aa</div><span class="palette-title">${escapeHTML(name)}</span>`;
  el.onclick=()=>{state.settings.theme=name;updateControls();scheduleRender()};p.append(el)
 });
 const st=$('styleSelect');
 st.innerHTML=state.styles.map(name=>`<option value="${escapeHTML(name)}">${escapeHTML(name)}</option>`).join('');
 const sel=$('layoutSelect');sel.innerHTML=state.layouts.map(s=>`<option value="${escapeHTML(s)}">${escapeHTML(s)}</option>`).join('');
}
function normalizeCode(value){
 const raw=String(value??'').trim();
 if(/^\d+(?:[.,]0+)?$/.test(raw))return String(Number(raw.replace(',','.')));
 return raw.toUpperCase();
}
function identityName(value){
 return normalize(value).replace(/[^a-z0-9]+/g,' ').trim();
}
function reconcileSelectedBooks(){
 const byIdentity=new Map(),byName=new Map();
 const add=(map,key,book)=>{if(!key)return;const list=map.get(key)||[];list.push(book);map.set(key,list)};
 for(const book of state.catalog){add(byIdentity,book.book_id,book);add(byName,identityName(book.name),book)}
 let refreshed=0,removed=0,unresolved=0;
 state.books=state.books.map(old=>{
  if(String(old.id||'').startsWith('EXTRA-')||old.group==='Harici kapak'||old.group==='Harici / Özel Kapak')return old;
  const ids=old.book_id?byIdentity.get(old.book_id)||[]:[];
  const names=byName.get(identityName(old.name))||[];
  const book=ids.length===1?ids[0]:names.length===1?names[0]:null;
  // Code reuse is not proof of identity. Preserve historical rows, artwork
  // and overrides instead of silently replacing or dropping a book.
  if(!book){unresolved++;return old}
  if(normalizeCode(old.code)!==normalizeCode(book.code)||old.name!==book.name)refreshed++;
  return {...old,...book,cover_override:old.cover_override||'',
   badge_override:old.badge_override||'',edition_override:old.edition_override||''};
 });
 return {refreshed,removed,unresolved};
}
function renderGroups(){
 // Preserve the workbook's first-appearance order instead of alphabetizing.
 const groups=[...new Set(state.catalog.map(b=>b.group).filter(Boolean))];
 const current=$('groupFilter').value;
 $('groupFilter').innerHTML='<option value="">Tüm gruplar</option>'+groups.map(x=>`<option value="${escapeHTML(x)}">${escapeHTML(x)}</option>`).join('');
 if(groups.includes(current))$('groupFilter').value=current;
 const quick=$('quickGroup'),prior=quick.value;
 quick.innerHTML='<option value="">Bir grup seçiniz</option>'+groups.map(x=>`<option value="${escapeHTML(x)}">${escapeHTML(x)}</option>`).join('');
 if(groups.includes(prior))quick.value=prior;
}
function searchTokens(value){
 // Preserve set identities such as "1+2" as one token. No fuzzy matches,
 // substring aliases or accidental matches in an unrelated group/title.
 return (normalize(value).replace(/\s*\+\s*/g,'+').match(/[a-z0-9]+(?:\+[a-z0-9]+)*/g)||[]);
}
function containsTokenSequence(haystack,needle){
 if(!needle.length)return false;
 const tokens=searchTokens(haystack);
 let offset=0;
 for(const word of needle){
  while(offset<tokens.length&&tokens[offset]!==word)offset++;
  if(offset>=tokens.length)return false;
  offset++;
 }
 return true;
}
function filteredBooks(){
 const g=$('groupFilter').value;
 const q=$('bookSearch').value.trim();
 const base=state.catalog.filter(b=>!g||b.group===g);
 if(!q)return base;
 const terms=searchTokens(q);
 if(!terms.length)return [];
 const uniqueGroups=[...new Set(base.map(b=>b.group).filter(Boolean))];
 // A recognized group/series query gets ONLY the matching Excel groups.
 // "YDUS" must never match a book belonging to a different group just
 // because YDUS appears in its title. Same for "DUSDATA 1+2".
 const matchingGroups=new Set(uniqueGroups.filter(name=>containsTokenSequence(name,terms)));
 if(matchingGroups.size)return base.filter(b=>matchingGroups.has(b.group));
 // Otherwise search strictly by book code/title, never by group substring.
 return base.filter(b=>containsTokenSequence(b.code,terms)||containsTokenSequence(b.name,terms));
}
function renderCatalog(){
 const results=filteredBooks();$('catalogCount').textContent=results.length+' kayıt';
 const panel=$('catalogList');panel.innerHTML='';
 for(const book of results){
  const el=document.createElement('button');el.className='catalog-item';
  el.innerHTML=`<span class="name">${escapeHTML(book.name)}<small style="display:block;color:#9db4bc;font-size:10px;margin-top:3px">Grup: ${escapeHTML(book.group||"Tanımsız")}</small></span><span class="plus">+</span>`;
  el.title='Excel alt grubu: '+book.group;
  el.onclick=()=>addBook(book);panel.append(el)
 }

 if(!results.length)panel.innerHTML='<div class="empty">Bu aramaya uygun kitap bulunamadı.</div>';
}
function addBook(book){
 if(state.books.length>=30){toast('Bir afişte en fazla 30 kitap olabilir.');return}
 if(state.books.some(x=>x.id===book.id && x.cover_override===book.cover_override)){
  toast('Bu kitap afişte zaten bulunuyor.');return
 }
 state.books.push({...book});afterBooksChanged()
}
function afterBooksChanged(){selectedCover=null;renderSelected();scheduleRender()}
function renderSelected(){
 const el=$('selectedList');el.innerHTML='';$('selectedCount').textContent=state.books.length+' / 30';
 if(!state.books.length){el.innerHTML='<div class="empty">Sol katalogdan kitap seçin veya + harici JPG ekleyin.</div>';return}
 state.books.forEach((book,i)=>{
  const row=document.createElement('div');row.className='selected-item';row.draggable=true;row.dataset.index=i;
  const coverName=book.cover_override?book.cover_override.split(/[\\/]/).pop():'';
  const fromArchive=/^[a-f0-9]{64}\.(jpe?g|png|webp)$/i.test(coverName);
  let img=book.cover_override?`<img src="${fromArchive?'/api/library/asset-thumb':'/api/custom-cover'}?name=${encodeURIComponent(coverName)}" alt="kapak">`:`<img src="/api/cover?code=${encodeURIComponent(book.code)}&name=${encodeURIComponent(book.name||'')}" alt="kapak">`;
  row.innerHTML=`<span class="grip" title="Sürükleyerek sırala">⠿</span>${img}
   <span class="name">${escapeHTML(book.name||'Özel Kapak')}<small>${escapeHTML(book.group||'Harici')}</small></span>
   <button class="icon-btn" title="Kapak görselini değiştir" data-action="cover">▧</button>
   <button class="icon-btn" title="Baskı / fiyat düzenle (sağ tık)" data-action="edit">⋯</button>
   <button class="icon-btn" title="Listeden çıkar" data-action="remove">×</button>`;
  row.querySelector('[data-action=remove]').onclick=()=>{state.books.splice(i,1);afterBooksChanged()};
  row.querySelector('[data-action=cover]').onclick=()=>{customTarget=i;$('fileCustom').click()};
  row.querySelector('[data-action=edit]').onclick=e=>showCoverMenu(e.clientX,e.clientY,i);
  row.addEventListener('contextmenu',e=>{e.preventDefault();showCoverMenu(e.clientX,e.clientY,i)});
  row.addEventListener('dragstart',ev=>{row.classList.add('dragging');ev.dataTransfer.setData('text/plain',String(i));ev.dataTransfer.effectAllowed='move'});
  row.addEventListener('dragend',()=>row.classList.remove('dragging'));
  row.addEventListener('dragover',ev=>{ev.preventDefault();ev.dataTransfer.dropEffect='move'});
  row.addEventListener('drop',ev=>{ev.preventDefault();const from=Number(ev.dataTransfer.getData('text/plain'));if(!Number.isInteger(from)||from<0||from>=state.books.length||from===i)return;const [book]=state.books.splice(from,1);state.books.splice(i,0,book);afterBooksChanged()});
  el.append(row)

 })
}
let renderInFlight=false;
function previewPayload(){
 return JSON.stringify({settings:state.settings,books:state.books,square:cropMode});
}
// One active preview request, with only the latest change retained.
// Hidden tabs and unchanged editor states never start background renders.
function scheduleRender(invalidateCovers=false){
 saveDraftSoon();
 if(invalidateCovers)previewEpoch++;
 renderDirty=true;
 clearTimeout(renderTimer);
 if(!document.hidden)renderTimer=setTimeout(()=>void renderPoster(),420);
}
document.addEventListener('visibilitychange',()=>{
 if(!document.hidden&&renderDirty){
  clearTimeout(renderTimer);
  renderTimer=setTimeout(()=>void renderPoster(),110);
 }
});
async function renderPoster(){
 if(!renderDirty||renderInFlight||document.hidden)return;
 renderDirty=false;
 const body=previewPayload(),signature=previewEpoch+':'+body;
 if(signature===lastRenderedSignature)return;
 renderInFlight=true;
 $('previewMeta').textContent=`${state.books.length} kitap · ${state.settings.theme} · ${state.settings.layout}`;
 try{
  const data=await api('/api/render',{method:'POST',
   headers:{'Content-Type':'application/json'},body});
  // The user might have edited another banner while the server was rendering.
  if(signature!==previewEpoch+':'+previewPayload()){
   renderDirty=true;
   return;
  }
  $('poster').src=data.image;
  renderCoverOverlay(data.positions||[],cropMode);
  lastRenderedSignature=signature;
 }catch(e){
  if(signature===previewEpoch+':'+previewPayload())
   toast('Önizleme hatası: '+e.message);
 }finally{
  renderInFlight=false;
  if(renderDirty&&!document.hidden){
   clearTimeout(renderTimer);
   renderTimer=setTimeout(()=>void renderPoster(),100);
  }
 }
}
function renderCoverOverlay(pos,isSquare){
 const root=$('coverOverlay');root.innerHTML='';
 const croppedTop=isSquare?200:0;
 const sizeHeight=isSquare?1200:1600;
 pos.forEach(([x1,y1,x2,y2,i])=>{
  if(y2<croppedTop||y1>croppedTop+sizeHeight)return;
  const item=document.createElement('button');item.className='cover-hit';item.title=`${i+1}. kitap · swap için iki kapağa sırayla tıkla`;
  item.style.left=x1/12+'%';item.style.width=(x2-x1)/12+'%';
  item.style.top=(Math.max(y1,croppedTop)-croppedTop)/sizeHeight*100+'%';
  item.style.height=(Math.min(y2,croppedTop+sizeHeight)-Math.max(y1,croppedTop))/sizeHeight*100+'%';
  item.addEventListener('contextmenu',e=>{e.preventDefault();showCoverMenu(e.clientX,e.clientY,i)});
  item.onclick=()=>{
   if(selectedCover===null){selectedCover=i;item.classList.add('marked');toast(`${i+1}. kapak seçildi. Yer değiştirmek için ikinci kapağa tıkla.`);return}
   if(selectedCover===i){selectedCover=null;renderCoverOverlay(pos,isSquare);return}
   [state.books[selectedCover],state.books[i]]=[state.books[i],state.books[selectedCover]];
   selectedCover=null;afterBooksChanged();toast('Kapakların yeri değiştirildi.')
  };
  root.append(item)
 })
}
function hideCoverMenu(){const menu=$('coverContext');if(menu)menu.classList.remove('show')}
function showCoverMenu(clientX,clientY,index){
 hideCoverMenu();
 const book=state.books[index];if(!book)return;
 const menu=$('coverContext');
 menu.innerHTML=`<div class="context-title">${escapeHTML(book.name)}</div>
  <button data-act="edition">✎ Kitaba özel baskı numarası</button>
  <button data-act="badge">₺ Kitaba özel ekstra fiyat</button>
  <button data-act="clear">⊘ Özel etiketleri kaldır</button>
  <button data-act="remove">× Kitabı afişten kaldır</button>`;
 menu.querySelector('[data-act=edition]').onclick=()=>{
  const result=prompt('Bu kitabın kapağının alt ortasına gelecek baskı numarası (örn. 37. Baskı). Boş = kaldır:',book.edition_override||'');
  if(result!==null){book.edition_override=result.replace(/\s+/g,' ').trim().slice(0,40);afterBooksChanged()}
  hideCoverMenu();
 };
 menu.querySelector('[data-act=badge]').onclick=()=>{
  const result=prompt('Bu kitabın kapağının sağ üstüne gelecek ekstra maliyet (örn. +150 TL). Boş = kaldır:',book.badge_override||'');
  if(result!==null){book.badge_override=result.replace(/\s+/g,' ').trim().slice(0,35);afterBooksChanged()}
  hideCoverMenu();
 };
 menu.querySelector('[data-act=clear]').onclick=()=>{delete book.edition_override;delete book.badge_override;hideCoverMenu();afterBooksChanged()};
 menu.querySelector('[data-act=remove]').onclick=()=>{state.books.splice(index,1);hideCoverMenu();afterBooksChanged()};
 menu.style.left='0px';menu.style.top='0px';menu.classList.add('show');
 const width=menu.offsetWidth||275,height=menu.offsetHeight||175;
 menu.style.left=Math.min(clientX,innerWidth-width-8)+'px';
 menu.style.top=Math.min(clientY,innerHeight-height-8)+'px';
}
document.addEventListener('click',e=>{if(!e.target.closest('#coverContext')&&!e.target.closest('.cover-hit'))hideCoverMenu()});
document.addEventListener('keydown',e=>{if(e.key==='Escape')hideCoverMenu()});

function addSelectedGroup(){
 const name=$('quickGroup').value;
 if(!name){toast('Önce grup seçiniz.');return}
 const books=state.catalog.filter(b=>b.group===name);
 if(!books.length){toast('Grup boş.');return}
 let added=0;
 for(const book of books){
  if(state.books.length>=30)break;
  if(state.books.some(b=>b.id===book.id))continue;
  state.books.push({...book});added++;
 }
 // Existing headlines and prices are not changed by group selection.
 afterBooksChanged();
 toast(added+' kitap eklendi'+(books.length>30?' · 30 kapak sınırı geçerli':''));
}
let studioRelease=null;
let studioNonce='';
let studioUpdateInProgress=false;
async function studioCheckUpdate(){
 if(studioUpdateInProgress)return;
 studioUpdateInProgress=true;
 $('studioCheckUpdate').disabled=true;
 $('studioInstallUpdate').disabled=true;
 $('studioUpdateStatus').textContent='GitHub kararlı sürümü kontrol ediliyor…';
 try{
  const result=await api('/api/update/check');
  studioRelease=result.release;
  if(result.release.available){
   $('studioUpdateStatus').textContent='Yeni Suite sürümü: '+result.release.latest+' · Kurulu: '+result.current;
   $('studioReleaseNotes').textContent=result.release.notes||'Sürüm notları belirtilmedi.';
   $('studioInstallUpdate').disabled=false;
  }else{
   $('studioUpdateStatus').textContent='Güncel sürümdesin. Suite '+result.current;
   $('studioReleaseNotes').textContent='Yeni güncelleme bulunmadı.';
  }
 }catch(e){
  studioRelease=null;
  $('studioUpdateStatus').textContent='Sürüm kontrolüne erişilemedi: '+e.message;
  $('studioReleaseNotes').textContent='Ağ bağlantısını ve GitHub erişimini kontrol et.';
 }finally{
  studioUpdateInProgress=false;
  $('studioCheckUpdate').disabled=false;
 }
}
async function studioInstallUpdate(){
 if(studioUpdateInProgress||!studioRelease?.available||!studioNonce)return;
 const approved=confirm(
  'Suite '+studioRelease.latest+' yüklensin mi?\n\n'+
  'Yeni kurulum GitHub’dan indirilecek ve SHA-256 ile doğrulanacak. '+
  'Banner Studio kapanacak, Windows kurulum sihirbazı açılacak ve '+
  'kurulum tamamlandığında yeniden başlatılacak.\n\nDevam edilsin mi?');
 if(!approved)return;
 studioUpdateInProgress=true;
 $('studioInstallUpdate').disabled=true;
 $('studioCheckUpdate').disabled=true;
 try{
  $('studioUpdateStatus').textContent='Suite kurulumu indiriliyor ve SHA-256 ile doğrulanıyor…';
  await api('/api/update/download',{
   method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({nonce:studioNonce})
  });
  $('studioUpdateStatus').textContent='Kurulum doğrulandı. Banner Studio kapatılıp kurulum başlatılıyor…';
  await api('/api/update/install',{
   method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({nonce:studioNonce})
  });
  $('studioUpdateStatus').textContent='Kurulum başlatılıyor. Stüdyo penceresi kapanabilir; Windows kurulum sihirbazını tamamla.';
 }catch(e){
  $('studioUpdateStatus').textContent='Güncelleme başarısız: '+e.message;
  $('studioInstallUpdate').disabled=false;
  $('studioCheckUpdate').disabled=false;
 }finally{studioUpdateInProgress=false}
}
function cleanExportName(parts,ext){
 const stem=parts.map(x=>String(x||'').trim()).filter(Boolean).join(' - ')
  .replace(/[<>:"/\\|?*\x00-\x1f]/g,'_').replace(/\s+/g,' ').trim().slice(0,160);
 return (stem||'ALFA_Tasarim')+'.'+ext;
}
function currentExportName(square,format){
 const s=state.settings;
 const subtitle=(s.show_subtitle&&String(s.subtitle||'').trim())?s.subtitle:state.books.length+' Kitap';
 return cleanExportName([s.title_series,s.title_set,subtitle,square?'Kare':''],format==='JPEG'?'jpg':'png');
}
async function archiveExportName(entry){
 const result=await api('/api/library/filename?id='+encodeURIComponent(entry.id)+'&format=PNG');
 return result.filename;
}
async function chooseSaveFile(name,mime){
 if(!window.showSaveFilePicker)return {fallback:true};
 try{
  const ext=mime==='image/png'?'.png':mime==='application/zip'?'.zip':mime==='application/pdf'?'.pdf':'.jpg';
  return {handle:await showSaveFilePicker({suggestedName:name,
   startIn:'desktop',types:[{description:'ALFA dışa aktarım',accept:{[mime]:[ext]}}]})};
 }catch(e){if(e.name==='AbortError')return {cancelled:true};throw e}
}
async function saveImageBlob(blob,name,chosen){
 if(chosen.cancelled)return false;
 if(chosen.handle){
  const writer=await chosen.handle.createWritable();
  try{await writer.write(blob);await writer.close()}catch(e){await writer.abort().catch(()=>{});throw e}
 }else{
  const url=URL.createObjectURL(blob),link=document.createElement('a');
  link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),10000);
  toast('Tarayıcı indirme klasörü kullanıldı. Edge/Chrome ile kayıt yeri seçilebilir.');
 }
 return true;
}
// Remember which archive record is being edited; preserve its ID across saves.
function setCurrentArchive(entry){
 currentArchive=entry?{id:entry.id,title:entry.title}:null;
 $('saveLibrary').textContent=currentArchive?'✓ Değişiklikleri Kaydet':'♡ Arşive Kaydet';
 $('saveLibrary').title=currentArchive?'“'+currentArchive.title+'” kaydını güncelle':'Yeni arşiv kaydı oluştur';
 $('saveLibraryAs').style.display=currentArchive?'':'none';
}
const archiveTitleKey=s=>normalize(s).replace(/[·\/\\]+/g,' ').replace(/\s+/g,' ').trim();
async function resolveArchiveTarget(title){
 const result=await api('/api/library/list');
 const matches=(result.items||[]).filter(entry=>archiveTitleKey(entry.title)===archiveTitleKey(title));
 if(!matches.length)return {id:null,title};
 matches.sort((a,b)=>String(a.created_at||'').localeCompare(String(b.created_at||'')));
 const entry=matches[0];
 const explanation=matches.length>1
  ?'\n\nBu isimle '+matches.length+' kayıt var; en eski kayıt güncellenecek.'
  :'';
 if(!confirm('“'+entry.title+'” adıyla arşivde kayıt var.\n\nMevcut tasarımın üzerine yazılsın mı?'+explanation))
  return {cancelled:true};
 return {id:entry.id,title:entry.title};
}
let exportBusy=false,exportPreviewSequence=0;
function designArchiveTitle(){
 return currentArchive?.title||
  ([state.settings.title_series,state.settings.title_set].filter(x=>String(x||'').trim()).join(' · ')||'İsimsiz afiş');
}
function exportExtension(format){return format==='JPEG'?'jpg':format==='PDF'?'pdf':'png'}
function exportMime(format){return format==='JPEG'?'image/jpeg':format==='PDF'?'application/pdf':'image/png'}
async function suggestedExportName(title,format,archiveId=null){
 const params=new URLSearchParams({name:title,format});
 if(archiveId)params.set('id',archiveId);
 const result=await api('/api/library/filename?'+params.toString());
 return result.filename;
}
function closeExportDialog(){$('exportModal').classList.remove('show')}
async function refreshExportName(){
 const n=++exportPreviewSequence;
 try{
  const format=$('exportFormat').value;
  const filename=await suggestedExportName(designArchiveTitle(),format,currentArchive?.id);
  if(n===exportPreviewSequence)$('exportNamePreview').textContent=filename;
 }catch(e){if(n===exportPreviewSequence)$('exportNamePreview').textContent='Dosya adı alınamadı: '+e.message}
}
function openExportDialog(){
 if(!state.books.length){toast('Kaydetmeden önce afişe kitap ekle.');return}
 $('exportQuality').value=String(state.settings.export_scale||2);
 $('exportDestination').value='desktop';
 $('exportModal').classList.add('show');
 void refreshExportName();
}
async function confirmExport(){
 if(exportBusy)return;
 if(!state.books.length){toast('Önce afişe kitap ekle.');return}
 exportBusy=true;
 $('confirmExport').disabled=true;
 let processing=false;
 try{
  const format=$('exportFormat').value;
  const quality=Number($('exportQuality').value);
  const destination=$('exportDestination').value;
  let title=designArchiveTitle(),archiveId=currentArchive?.id||null;
  if(!archiveId){
   const target=await resolveArchiveTarget(title);
   if(target.cancelled)return;
   if(target.id){archiveId=target.id;title=target.title}
  }
  const filename=await suggestedExportName(title,format,archiveId);
  let selection=null;
  if(destination==='choose'){
   if(!window.showSaveFilePicker)throw new Error('Tarayıcıda klasör seçimi desteklenmiyor. Masaüstüne kaydet seçeneğini kullan.');
   selection=await chooseSaveFile(filename,exportMime(format));
   if(selection.cancelled)return;
  }
  const settings={...state.settings,export_scale:quality};
  const request={settings,books:state.books,name:title,format,archive:true,
                 archive_id:archiveId,nonce:studioNonce};
  busy('Afiş '+format+' olarak hazırlanıyor…',true);processing=true;
  let saved=null;
  if(destination==='desktop'){
   const post=async overwrite=>{
    const response=await fetch('/api/export/desktop',{
     method:'POST',headers:{'Content-Type':'application/json'},
     body:JSON.stringify({...request,overwrite})
    });
    const result=await response.json();
    return {response,result};
   };
   let {response,result}=await post(false);
   if(response.status===409&&result.exists){
    if(!confirm('Masaüstünde “'+filename+'” dosyası var.\n\nÜzerine yazılsın mı?'))return;
    ({response,result}=await post(true));
   }
   if(!response.ok)throw new Error(result.error||'Masaüstüne kaydedilemedi.');
   saved=result.saved;
   toast('Masaüstüne kaydedildi: '+result.filename);
  }else{
   const response=await fetch('/api/export',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(request)
   });
   if(!response.ok){
    const result=await response.json().catch(()=>({}));
    throw new Error(result.error||'Dışa aktarma başarısız.');
   }
   const blob=await response.blob();
   if(!await saveImageBlob(blob,filename,selection))return;
   const recordId=response.headers.get('X-ALFA-Archive-ID');
   saved={id:recordId||archiveId,title};
   if(saved.id){
    try{saved=(await api('/api/library/info?id='+encodeURIComponent(saved.id))).record||saved}
    catch(_err){/* the archive list will refresh on next open */}
   }
   toast('Dosya kaydedildi: '+filename);
  }
  if(saved?.id){setCurrentArchive(saved);if(saved.preview_revision)updateCachedArchive(saved)}
  state.settings.export_scale=quality;
  saveDraftSoon();
  closeExportDialog();
 }catch(e){toast('Kaydetme hatası: '+e.message)}
 finally{
  if(processing)busy('',false);
  $('confirmExport').disabled=false;exportBusy=false;
 }
}
async function saveToLibrary(forceNew=false){
 if(archiveSaveBusy)return;
 if(!state.books.length){toast('Arşive kaydetmek için kitap ekle.');return}
 const editing=!!currentArchive&&!forceNew;
 let name=editing?currentArchive.title:
  prompt('Bu tasarım arşivde hangi adla görünsün?',String(state.settings.title_series||'')+' · '+String(state.settings.title_set||''));
 if(name===null)return;
 name=String(name).trim();
 if(!name){toast('Tasarım adı boş olamaz.');return}
 archiveSaveBusy=true;
 try{
  let recordId=editing?currentArchive.id:null;
  if(!recordId){
   const target=await resolveArchiveTarget(name);
   if(target.cancelled)return;
   recordId=target.id;
   if(recordId)name=target.title;
  }
  busy(editing||recordId?'Mevcut arşiv kaydı güncelleniyor…':'Afiş kalıcı arşive kaydediliyor…',true);
  const result=await api('/api/library/save',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({settings:state.settings,books:state.books,name,format:'PNG',archive_id:recordId})});
  setCurrentArchive(result.saved);
  updateCachedArchive(result.saved);
  saveDraftSoon();
  toast((editing||recordId?'Değişiklikler kaydedildi: ':'Tasarım arşive kaydedildi: ')+result.saved.title);
 }catch(e){toast('Arşive kaydedilemedi: '+e.message)}
 finally{busy('',false);archiveSaveBusy=false}
}
function updateCachedArchive(saved){
 const index=libraryEntries.findIndex(entry=>entry.id===saved.id);
 if(index>=0)libraryEntries[index]=saved;
}
function rememberLibraryPosition(card=null){
 const list=$('libraryList');
 libraryScrollTop=list.scrollTop;
 if(!card?.dataset?.id){
  const top=list.getBoundingClientRect().top;
  card=[...list.querySelectorAll('.library-card')].find(el=>el.getBoundingClientRect().bottom>top);
 }
 libraryAnchor=card?{id:card.dataset.id,offset:card.getBoundingClientRect().top-list.getBoundingClientRect().top}:null;
}
function closeLibrary(card=null){
 if($('libraryModal').classList.contains('show'))rememberLibraryPosition(card);
 $('libraryModal').classList.remove('show');
}
function archiveDateTR(timestamp){
 if(!timestamp)return 'Tarih yok';
 const raw=String(timestamp).trim();
 // Existing archive data is ISO-8601 UTC (+00:00); render without rewriting it.
 if(!/[zZ]$|[+-]\d{2}:?\d{2}$/.test(raw))
  return raw.replace('T',' ').slice(0,16);
 const date=new Date(raw);
 if(Number.isNaN(date.getTime()))return raw.replace('T',' ').slice(0,16);
 return archiveDateFormatter.format(date);
}
function libraryMatches(entry){
 const query=normalize($('archiveSearch').value).trim();
 return !query||normalize([entry.title,entry.created_at,entry.format,entry.books_count].join(' ')).includes(query);
}
function renderLibraryEntries(position=null,anchor=null){
 const list=$('libraryList'),offset=position===null?list.scrollTop:position;
 const entries=libraryEntries.filter(libraryMatches);
 if(anchor){
  const index=entries.findIndex(entry=>entry.id===anchor.id);
  if(index>=0)libraryVisibleCount=Math.max(libraryVisibleCount,Math.ceil((index+1)/48)*48);
 }
 $('archiveVisibleCount').textContent=entries.length+' / '+libraryEntries.length+' tasarım';
 if(!entries.length){
  list.innerHTML='<div class="empty">'+(libraryEntries.length?'Aramanızla eşleşen tasarım bulunamadı.':'Henüz kayıt yok. Arşive Kaydet ile tasarım ekleyebilirsiniz.')+'</div>';
  return;
 }
  const previous=new Map([...list.querySelectorAll('.library-card')].map(card=>[card.dataset.id,card]));
  const wanted=[];
  entries.slice(0,libraryVisibleCount).forEach(entry=>{
   const signature=JSON.stringify(entry);
   const existing=previous.get(entry.id);
   if(existing&&existing.dataset.signature===signature){
    existing.querySelector('[data-op=pick]').checked=selectedArchiveIds.has(entry.id);
    wanted.push(existing);
    return;
   }
   const card=document.createElement('article');card.className='library-card';
   card.dataset.id=entry.id;card.dataset.signature=signature;
   const img='/api/library/preview?id='+encodeURIComponent(entry.id)+'&v='+encodeURIComponent(entry.preview_revision||entry.updated_at||entry.created_at||'');
   card.innerHTML=`<label class="library-pick" title="Toplu ZIP için seç"><input type="checkbox" data-op="pick" ${selectedArchiveIds.has(entry.id)?'checked':''}><span>Seç</span></label><img loading="lazy" decoding="async" src="${img}" alt="${escapeHTML(entry.title)}">
    <div class="library-card-body"><strong>${escapeHTML(entry.title)}</strong>
    <small>${escapeHTML(entry.updated_at&&entry.updated_at!==entry.created_at?'Güncellendi: '+archiveDateTR(entry.updated_at):archiveDateTR(entry.created_at))} · ${entry.books_count} kitap · ${escapeHTML(entry.format.toUpperCase())}</small>
    <div class="library-actions"><button data-op="open" class="btn compact gold" ${entry.reason==='import'?'disabled':''}>Düzenle</button>
    <button data-op="download" class="btn compact">Görseli indir</button>
    <button data-op="rename" class="btn compact ghost">Ad</button>
    <button data-op="delete" class="btn compact danger">Sil</button></div></div>`;
   card.querySelector('[data-op=pick]').onchange=e=>{if(e.target.checked)selectedArchiveIds.add(entry.id);else selectedArchiveIds.delete(entry.id);updateLibrarySelection()};
   card.querySelector('[data-op=open]').onclick=async()=>{
    try{const project=await api('/api/library/open?id='+encodeURIComponent(entry.id));
     if(project.editable===false)throw new Error('Bu kayıt dışarıdan eklenmiş bir JPG/PNG. Görüntülenebilir fakat katmanlı proje değildir.');
     state.books=project.books;state.settings={...state.settings,...project.settings};const restored=reconcileSelectedBooks();
     setCurrentArchive(entry);updateControls();renderSelected();scheduleRender();closeLibrary(card);toast(restored.unresolved?'Tasarım açıldı. '+restored.unresolved+' eski kitap korunuyor; eşleşmeleri kontrol edin.':'Tasarım açıldı. Değişiklikleri Kaydet ile aynı kayıt güncellenir.');
    }catch(e){toast(e.message)}
   };
   card.querySelector('[data-op=download]').onclick=async()=>{
    let name,chosen;
    try{
     name=await archiveExportName(entry);
     chosen=await chooseSaveFile(name,'image/png');
    }catch(e){toast('Kayıt yeri: '+e.message);return}
    if(chosen.cancelled)return;
    busy('PNG arşiv görseli hazırlanıyor…',true);
    try{
     const blob=await api('/api/library/png?id='+encodeURIComponent(entry.id));
     await saveImageBlob(blob,name,chosen);
    }catch(e){toast('PNG indirme: '+e.message)}finally{busy('',false)}
   };
   card.querySelector('[data-op=rename]').onclick=async()=>{
    const title=prompt('Tasarımın yeni adı:',entry.title);if(!title?.trim())return;
    try{const result=await api('/api/library/rename',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:entry.id,title})});if(currentArchive?.id===entry.id){setCurrentArchive(result.saved);saveDraftSoon()}await openLibrary()}
    catch(e){toast(e.message)}
   };
   card.querySelector('[data-op=delete]').onclick=async()=>{
    if(!confirm('“'+entry.title+'” arşiv kaydı silinsin mi? Bu işlem geri alınamaz.'))return;
    try{await api('/api/library/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:entry.id})});if(currentArchive?.id===entry.id){setCurrentArchive(null);saveDraftSoon()}await openLibrary();toast('Kayıt arşivden silindi.')}
    catch(e){toast(e.message)}
   };
   wanted.push(card);
  });
 const keep=new Set(wanted);
 for(const child of [...list.children])if(!keep.has(child))child.remove();
 // Keep unchanged DOM/image elements in place; only insert new/changed cards.
 wanted.forEach((card,index)=>{if(list.children[index]!==card)list.insertBefore(card,list.children[index]||null)});
 if(entries.length>libraryVisibleCount){
  const more=document.createElement('button');
  more.className='btn compact ghost';
  more.type='button';
  more.textContent='Daha fazla tasarım göster ('+libraryVisibleCount+' / '+entries.length+')';
  more.onclick=()=>{
   const currentTop=list.scrollTop;
   libraryVisibleCount+=48;
   renderLibraryEntries(currentTop);
  };
  list.append(more);
 }
 if(anchor){
  const card=wanted.find(el=>el.dataset.id===anchor.id);
  if(card){
   list.scrollTop+=card.getBoundingClientRect().top-list.getBoundingClientRect().top-anchor.offset;
   return;
  }
 }
 list.scrollTop=Math.max(0,Math.min(offset,list.scrollHeight-list.clientHeight));
}
async function openLibrary(){
 const modal=$('libraryModal'),list=$('libraryList');
 const alreadyOpen=modal.classList.contains('show');
 if(alreadyOpen)rememberLibraryPosition();
 modal.classList.add('show');
 if(libraryLoaded)renderLibraryEntries(libraryScrollTop,libraryAnchor);
 else list.innerHTML='<div class="empty">Kayıtlar açılıyor…</div>';
 if(libraryLoading)return;
 libraryLoading=true;
 try{
  const result=await api('/api/library/list');
  // If the user scrolled during the fetch, retain their most recent position.
  if(libraryLoaded&&modal.classList.contains('show'))rememberLibraryPosition();
  $('libraryLocation').textContent='Bu bilgisayarda · '+result.folder;
  libraryEntries=result.items||[];
  libraryLoaded=true;
  const ids=new Set(libraryEntries.map(x=>x.id));
  selectedArchiveIds=new Set([...selectedArchiveIds].filter(id=>ids.has(id)));
  updateLibrarySelection();
  if(modal.classList.contains('show'))renderLibraryEntries(libraryScrollTop,libraryAnchor);
 }catch(e){
  if(!libraryLoaded)list.innerHTML='<div class="empty">Arşiv okunamadı: '+escapeHTML(e.message)+'</div>';
  else toast('Arşiv yenilenemedi: '+e.message);
 }finally{libraryLoading=false}
}

function updateLibrarySelection(){
 if($('archiveSelectedCount'))$('archiveSelectedCount').textContent=`${selectedArchiveIds.size} tasarım seçili`;
}
async function downloadArchiveSelection(){
 if(!selectedArchiveIds.size){toast('Toplu indirmek için tasarım seç.');return}
 const ids=[...selectedArchiveIds];let folder=null,chosen=null;
 try{
  if(window.showDirectoryPicker)folder=await window.showDirectoryPicker({mode:'readwrite'});
  else chosen=await chooseSaveFile('ALFA_Tasarim_Arsivi_PNG.zip','application/zip');
 }catch(e){if(e.name==='AbortError')return;toast('Klasör seçilemedi: '+e.message);return}
 if(chosen&&chosen.cancelled)return;
 busy('PNG dosyaları hazırlanıyor…',true);
 try{
  if(folder){
   const manifest=await api('/api/library/export-names',{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids})
   });
   if(!Array.isArray(manifest.files)||manifest.files.length!==ids.length)
    throw new Error('Seçilen dosya listesi eksik.');
   let done=0;
   for(const item of manifest.files){
    $('busyTitle').textContent='PNG kaydediliyor: '+(++done)+' / '+manifest.files.length;
    const blob=await api('/api/library/png?id='+encodeURIComponent(item.id));
    const handle=await folder.getFileHandle(item.name,{create:true});
    const writer=await handle.createWritable();
    try{await writer.write(blob);await writer.close()}
    catch(e){await writer.abort().catch(()=>{});throw e}
   }
   toast('Seçilen klasöre '+done+' PNG kaydedildi. JSON dosyası yok.');
  }else{
   const name='ALFA_Tasarim_Arsivi_PNG.zip';
   const blob=await api('/api/library/bulk-download',{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids})
   });
   await saveImageBlob(blob,name,chosen);
   toast(ids.length+' PNG dosyası arşivlendi. JSON yok.');
  }
 }catch(e){toast('Toplu PNG indirme: '+e.message)}finally{busy('',false)}
}
async function uploadBinary(url,file){return api(url,{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file})}
function bindUI(){
 $('bookSearch').addEventListener('input',renderCatalog);$('groupFilter').addEventListener('change',renderCatalog);
 $('addFiltered').onclick=()=>{let n=0;for(const item of filteredBooks()){if(state.books.length>=30)break;if(!state.books.some(x=>x.id===item.id)){state.books.push({...item});n++}}afterBooksChanged();toast(n+' kitap eklendi.')};
 $('addQuickGroup').onclick=addSelectedGroup;
 $('studioCheckUpdate').onclick=studioCheckUpdate;
 $('studioInstallUpdate').onclick=studioInstallUpdate;
 $('clearSelection').onclick=()=>{state.books=[];afterBooksChanged()};


 qs('[data-tab]').forEach(el=>el.onclick=()=>{qs('[data-tab]').forEach(x=>x.classList.toggle('active',x===el));qs('.tabpane').forEach(x=>x.classList.toggle('active',x.id==='tab-'+el.dataset.tab))});
 qs('[data-setting]').forEach(el=>{
  const key=el.dataset.setting;const event=el.tagName==='SELECT'||el.type==='checkbox'?'change':'input';
  el.addEventListener(event,()=>{state.settings[key]=el.type==='checkbox'?el.checked:el.value;scheduleRender()})
 });
 qs('[data-offer]').forEach(el=>el.onclick=()=>{state.settings.offer=el.dataset.offer;updateControls();scheduleRender()});
 $('styleSelect').onchange=()=>{state.settings.style=$('styleSelect').value;scheduleRender()};
 $('layoutSelect').onchange=()=>{state.settings.layout=$('layoutSelect').value;scheduleRender()};
 $('coverZoom').oninput=()=>{state.settings.cover_zoom=Number($('coverZoom').value);$('zoomValue').textContent='%'+state.settings.cover_zoom;scheduleRender()};
 $('coverSpacing').oninput=()=>{state.settings.cover_spacing=Number($('coverSpacing').value);$('spacingValue').textContent=state.settings.cover_spacing+' px';scheduleRender()};
 [['editionSize','edition_font_size'],['coverEditionSize','cover_edition_font_size'],['coverBadgeSize','cover_badge_font_size']].forEach(([id,key])=>{
  $(id).oninput=()=>{state.settings[key]=Number($(id).value);$(id+'Value').textContent=$(id).value+' pt';scheduleRender()}
 });

 $('randomSlogan').onclick=()=>{state.settings.slogan=slogans[Math.floor(Math.random()*slogans.length)];updateControls();scheduleRender()};
 $('restoreNotes').onclick=()=>{state.settings.note1='İlan fiyatı yalnız tek kitap içindir; set için mesaj atınız.';state.settings.note2='Lütfen bu ilanı doğrudan satın almayınız.';state.settings.note3='Kitap kodu, set ve baskı türünü mesajla belirtiniz.';updateControls();scheduleRender()};
 $('openExport').onclick=()=>openExportDialog();
 $('closeExport').onclick=closeExportDialog;
 $('exportFormat').onchange=()=>refreshExportName();
 $('confirmExport').onclick=()=>confirmExport();
 $('exportModal').addEventListener('click',e=>{if(e.target.id==='exportModal')closeExportDialog()});
 $('openLibrary').onclick=()=>openLibrary();
 $('archiveSelectAll').onclick=()=>{for(const entry of libraryEntries.filter(libraryMatches))selectedArchiveIds.add(entry.id);renderLibraryEntries();updateLibrarySelection()};
 $('archiveClear').onclick=()=>{selectedArchiveIds.clear();renderLibraryEntries();updateLibrarySelection()};
 $('archiveDownload').onclick=()=>downloadArchiveSelection();
 $('archiveSearch').addEventListener('input',()=>{
  libraryVisibleCount=48;
  renderLibraryEntries(0);
 });
 $('saveLibrary').onclick=()=>saveToLibrary();
 $('saveLibraryAs').onclick=()=>saveToLibrary(true);
 $('closeLibrary').onclick=()=>closeLibrary();
 $('importLibraryImage').onclick=()=>$('fileImportArtwork').click();
 $('pickExcel').onclick=()=>$('fileExcel').click();$('pickCovers').onclick=()=>$('fileCovers').click();$('pickCoverZip').onclick=()=>$('fileCoverZip').click();
 $('addCustom').onclick=()=>{customTarget=null;$('fileCustom').click()};
 $('fileExcel').onchange=async ev=>{
  const file=ev.target.files[0];if(!file)return;
  busy('Excel kodları ve başlıkları doğrulanıyor…',true);
  try{
   const result=await uploadBinary('/api/upload/excel',file);
   // An accepted workbook REPLACES the entire working Excel catalog.
   // Refresh only verified book identities; keep the current design, UUID,
   // manually selected frozen covers, and unsaved edits intact.
   state.catalog=result.catalog;
   const updated=reconcileSelectedBooks();
   selectedCover=null;
   renderGroups();renderCatalog();renderSelected();showCoverStatus(result);scheduleRender(true);
   await saveDraft();
   toast('Excel güncellendi: '+result.total+' kitap. Kapak klasörü yeniden kontrol edildi.'+
     (updated.refreshed?' '+updated.refreshed+' seçili kitap eşleştirildi.':'')+
     (updated.unresolved?' '+updated.unresolved+' eski kitap korunarak manuel kontrol bekliyor.':''));
  }catch(e){
   toast('Excel değişmedi: '+e.message);
   alert('Excel içe aktarılamadı; önceki katalog korundu.\n\n'+e.message);
  }finally{busy('',false);ev.target.value=''}
 };
 $('fileCoverZip').onchange=async ev=>{
  const file=ev.target.files[0];if(!file)return;
  busy('Kapak ZIP arşivi açılıyor (birkaç dakika sürebilir)…',true);
  try{
   const result=await uploadBinary('/api/upload/cover-zip',file);
   state.covers=result.covers;showCoverStatus(result);renderSelected();scheduleRender(true);
   toast(`${result.uploaded} kapak eklendi · ${result.matched}/${result.total} Excel kaydı eşleşti`);
  }catch(e){toast('Kapak ZIP yüklenemedi: '+e.message)}
  finally{busy('',false);ev.target.value=''}
 };
 $('fileCovers').onchange=async ev=>{
  const files=[...ev.target.files].filter(f=>/\.(png|jpe?g|webp)$/i.test(f.name));if(!files.length){toast('Seçilen klasörde JPG/PNG bulunamadı.');return}
  busy('Kapaklar aktarılıyor: 0 / '+files.length,true);
  let done=0,failed=0;const concurrency=4;let cursor=0;
  async function worker(){while(cursor<files.length){let f=files[cursor++];try{await uploadBinary('/api/upload/cover?name='+encodeURIComponent(f.name),f)}catch(e){failed++}done++;$('busyTitle').textContent=`Kapaklar aktarılıyor: ${done} / ${files.length}`}}
  try{await Promise.all(Array.from({length:Math.min(concurrency,files.length)},worker));let result=await api('/api/upload/commit',{method:'POST'});state.covers=result.covers;showCoverStatus(result);renderSelected();scheduleRender(true);toast(done-failed+' kapak yüklendi; '+result.matched+' kitapla eşleşti'+(failed?`, ${failed} dosya atlandı`:''))}catch(e){toast(e.message)}finally{busy('',false);ev.target.value=''}
 };
 $('fileCustom').onchange=async ev=>{const file=ev.target.files[0];if(!file)return;busy('Kapak ekleniyor…',true);try{const result=await uploadBinary('/api/upload/custom?name='+encodeURIComponent(file.name),file);if(customTarget!==null&&state.books[customTarget]){state.books[customTarget].cover_override=result.cover_path}else if(state.books.length<30){state.books.push({id:'EXTRA-'+Date.now(),code:'ÖZEL',name:file.name.replace(/\.[^.]+$/,''),group:'Harici kapak',pages:null,color:false,cover_override:result.cover_path,badge_override:'',edition_override:''})}else{toast('30 kapak sınırı dolu.');return}afterBooksChanged();previewEpoch++;toast('Harici kapak eklendi')}catch(e){toast(e.message)}finally{busy('',false);ev.target.value=''}};
 $('saveProject').onclick=()=>{const data={schema:3,settings:state.settings,books:state.books};const file=new Blob([JSON.stringify(data,null,2)],{type:'application/json'});const url=URL.createObjectURL(file);let a=document.createElement('a');a.href=url;a.download='ALFA_Banner_Proje.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);toast('Proje JSON indirildi.')};

 $('fileImportArtwork').onchange=async e=>{const f=e.target.files[0];if(!f)return;busy('Eski afiş arşive alınıyor…',true);try{await uploadBinary('/api/library/import?name='+encodeURIComponent(f.name),f);await openLibrary();toast('Önceden indirilmiş JPG/PNG arşive eklendi.')}catch(err){toast(err.message)}finally{busy('',false);e.target.value=''}};
 $('libraryModal').addEventListener('click',e=>{if(e.target.id==='libraryModal')closeLibrary()});
}
async function boot(){try{const result=await api('/api/bootstrap');state={...state,...result};
  studioNonce=result.update_nonce||'';
  studioPresence('open');
  $('studioVersion').textContent='Banner Studio v3.17 · Suite '+(result.suite_version||'bilinmiyor');
 const previous=await api('/api/draft').catch(()=>({draft:null}));
 if(previous.draft){
  state.books=previous.draft.books||[];
  state.settings={...state.settings,...previous.draft.settings};
  const reconciled=reconcileSelectedBooks();
  if(reconciled.unresolved||reconciled.refreshed)
   toast('Taslak güncel Excel kodlarıyla eşleştirildi.'+
    (reconciled.unresolved?' '+reconciled.unresolved+' eşleşmeyen eski kayıt korundu.':''));
 }
 generatePresets();renderGroups();bindUI();updateControls();renderCatalog();renderSelected();showCoverStatus(result);
 if(previous.draft?.archive_id){
  try{
   const saved=await api('/api/library/info?id='+encodeURIComponent(previous.draft.archive_id));
   const entry=saved.record;
   if(entry&&entry.reason!=='import')setCurrentArchive(entry);
  }catch(e){console.warn('Arşiv düzenleme bağlantısı yüklenemedi:',e.message)}
 }
 if(result.catalog_error){
  toast('Katalog yüklenemedi: '+result.catalog_error);
  $('catalogList').innerHTML='<div class="empty">'+escapeHTML(result.catalog_error)+
   '<br>Excel katalog düğmesiyle geçerli kitap listesini yeniden yükle.</div>';
 }
 draftReady=true;scheduleRender();
 if(previous.draft)toast('Son çalışman otomatik geri yüklendi.');
 }catch(e){toast('Uygulama başlatılamadı: '+e.message)}}
window.addEventListener('DOMContentLoaded',boot);
