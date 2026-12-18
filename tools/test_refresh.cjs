const vm = require('node:vm'), fs = require('node:fs'), assert = require('node:assert/strict');
const jobs = [], props = {};
let calls = 0;
const ctx = {
  PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k]})},
  LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})},
  ScriptApp:{
    EventType:{CLOCK:'time'},getProjectTriggers:()=>jobs,
    newTrigger:handler=>({timeBased:()=>({everyHours:hours=>({create:()=>jobs.push({
      hours,getHandlerFunction:()=>handler,getEventType:()=>'time'
    })})})}),deleteTrigger:t=>jobs.splice(jobs.indexOf(t),1)
  },
  previewVideos:()=>({queued:1}),
  UrlFetchApp:{fetch:(url,opts)=>{
    calls++; assert.equal(opts.followRedirects,false);assert.equal(opts.method,'post');
    return {getResponseCode:()=>ctx.status};
  }}
};
vm.runInNewContext(fs.readFileSync(__dirname+'/refresh.gs','utf8'),ctx);
assert.throws(ctx.startGallery,/private/);
props.PAGES_DEPLOY_HOOK='https://bad.example/deploy_hooks/name';
assert.throws(ctx.refreshGallery,/private/);assert.equal(calls,0);
props.PAGES_DEPLOY_HOOK='https://api.cloudflare.com/client/v4/pages/webhooks/deploy_hooks/test-only';
ctx.status=302;assert.throws(ctx.refreshGallery,/302/);
ctx.status=200;ctx.refreshGallery();assert.equal(calls,2);
ctx.ScriptApp.newTrigger('unrelated').timeBased().everyHours(12).create();
ctx.startGallery();ctx.startGallery();
assert.throws(ctx.startPrivateVideos,/private/);
props.YOUTUBE_MODE='private';ctx.startPrivateVideos();ctx.startPrivateVideos();
assert.deepEqual(jobs.map(t=>t.hours),[12,6,1]);
ctx.pausePrivateVideos();ctx.pausePrivateVideos();
assert.deepEqual(jobs.map(t=>t.hours),[12,6]);
ctx.pauseGallery();
assert.deepEqual(jobs.map(t=>t.hours),[12]);
console.log('Schedule and webhook checks passed');
