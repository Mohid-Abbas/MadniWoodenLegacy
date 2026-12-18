// Offline tests only. No credentials, requests or uploads.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const hash = require('node:crypto').createHash;
const channel = 'UC' + 'a'.repeat(22), key = n => 'v'+String(n).padStart(14,'0');
function setup() {
  const cfg = {MADNI_CHANNEL_ID:channel,PAGES_ORIGIN:'https://demo.pages.dev',YOUTUBE_MODE:'private'};
  const files = [1,2,3,4].map(n=>({id:key(n),title:'Kitchens',sha256:hash('sha256').update(key(n)).digest('hex')}));
  const messages = [], received = [], published = [key(1)];
  const state = {cfg,files,received,published,locked:false,throws:false};
  const lock = {tryLock:()=>!state.locked,releaseLock:()=>{state.released=true}};
  const ctx = {
    LockService:{getScriptLock:()=>lock},
    PropertiesService:{getScriptProperties:()=>({getProperties:()=>({...cfg}),setProperty:(k,v)=>cfg[k]=v})},
    UrlFetchApp:{fetch:(url,opts)=>{
      assert.equal(opts.followRedirects,false);
      assert.ok(url.startsWith('https://demo.pages.dev/'));
      return {getResponseCode:()=>200,getContentText:()=>JSON.stringify(files),
        getContent:()=>Buffer.from(state.bad?'wrong':url.split('/').pop().split('.')[0])};
    }},
    Utilities:{DigestAlgorithm:{SHA_256:'sha256'},computeDigest:(type,bytes)=>[...hash(type).update(bytes).digest()],
      newBlob:(bytes,mime,name)=>({bytes,mime,name})},
    YouTube:{
      Channels:{list:()=>({items:[{id:channel,contentDetails:{relatedPlaylists:{uploads:'test'}}}]})},
      PlaylistItems:{list:(_,o)=>o.pageToken?{items:published.map(id=>({snippet:{title:'Kitchens Madni Wooden Legacy '+id,resourceId:{videoId:id}}}))}:{items:[],nextPageToken:'2'}},
      Videos:{insert:({snippet,status},parts,blob,opts)=>{
        assert.equal(status.privacyStatus,'private');
        assert.equal(status.selfDeclaredMadeForKids,false);
        assert.equal(opts.notifySubscribers,false);
        assert.equal(blob.mime,'video/mp4');
        const id=blob.bytes.toString();
        assert.ok(snippet.description.endsWith(id));
        received.push(id);
        if (state.throws) throw Error('timeout');
        published.push(id);return {id};
      }}
    },console:{log:s=>messages.push(s),warn:()=>{}}
  };
  vm.runInNewContext(fs.readFileSync(__dirname+'/youtube.gs','utf8'),ctx);
  return Object.assign(state,ctx);
}
const a=setup();
assert.equal(a.previewVideos().queued,3);
assert.equal(a.received.length,0);
assert.equal(a.syncVideos().sent,2);
assert.equal(a.syncVideos().sent,1);
assert.equal(a.syncVideos().sent,0);
assert.deepEqual(a.received,[key(2),key(3),key(4)]);
a.published.pop();
assert.throws(a.syncVideos,/Inspect Studio/);
assert.equal(a.received.length,3);
const b=setup();
b.throws=true;
assert.throws(b.syncVideos,/paused/);
assert.ok(b.released);
b.throws=false;
assert.throws(b.syncVideos,/Inspect Studio/);
assert.deepEqual(b.received,[key(2)]);
b.cfg.pauseUntil='0';
assert.throws(b.syncVideos,/Inspect Studio/);
assert.deepEqual(b.received,[key(2),key(3),key(4)]);
b.published.push(key(2));
assert.equal(b.syncVideos().sent,0);
for (const [modify,err] of [
  [t=>t.cfg.MADNI_CHANNEL_ID='UC'+'z'.repeat(22),/Wrong/],
  [t=>t.cfg.PAGES_ORIGIN='https://demo.pages.dev.bad.example',/Set production/],
  [t=>t.cfg.YOUTUBE_MODE='public',/disabled/],
  [t=>t.bad=true,/damaged/],
  [t=>t.files.push(t.files[0]),/duplicate/],
  [t=>t.files[1].id='../private',/Invalid/]
]) {
  const t=setup();modify(t);assert.throws(t.syncVideos,err);
  assert.equal(t.received.length,0);assert.ok(t.released);
}
const busy=setup();busy.locked=true;busy.syncVideos();assert.equal(busy.received.length,0);
const drafts=setup();drafts.files[1].id='v1f55b5c7aeb071';
assert.equal(drafts.previewVideos().queued,2);
const capped=setup();capped.cfg.uploadTimes=JSON.stringify(Array(8).fill(Date.now()));
assert.equal(capped.syncVideos().sent,0);
console.log('YouTube offline checks passed');
