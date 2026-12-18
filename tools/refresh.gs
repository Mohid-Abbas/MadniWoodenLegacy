// Apps Script time trigger for the dedicated Pages production hook.
function galleryHook_() {
  const url = PropertiesService.getScriptProperties().getProperty('PAGES_DEPLOY_HOOK');
  if (!url || !/^https:\/\/api\.cloudflare\.com\/client\/v4\/pages\/webhooks\/deploy_hooks\/[a-zA-Z0-9_-]+$/.test(url)) {
    throw new Error('Set the private Cloudflare Pages deploy hook in script properties.');
  }
  return url;
}

function refreshGallery() {
  const url = galleryHook_();
  let response;
  try {
    response = UrlFetchApp.fetch(url, {method:'post', followRedirects:false, muteHttpExceptions:true});
  } catch (err) {
    throw new Error('Unable to contact Cloudflare Pages.');
  }
  const status = response.getResponseCode();
  if (status < 200 || status > 299) throw new Error('Cloudflare rejected refresh with status ' + status);
}

// Run these only from the private business-owned Apps Script project.
function startGallery() {
  galleryHook_();
  setSchedule_('refreshGallery',6);
}
function startPrivateVideos() {
  if (PropertiesService.getScriptProperties().getProperty('YOUTUBE_MODE') !== 'private')
    throw Error('Enable private mode only after checking the website and channel.');
  if (!previewVideos()) throw Error('A video sync is already running.');
  setSchedule_('syncVideos',1);
}
function pauseGallery() { setSchedule_('refreshGallery',0); }
function pausePrivateVideos() { setSchedule_('syncVideos',0); }

function setSchedule_(handler,hours) {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) throw Error('Busy. Try again when the current job ends.');
  try {
    const jobs = ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === handler &&
      t.getEventType() === ScriptApp.EventType.CLOCK);
    if (hours && !jobs.length)
      ScriptApp.newTrigger(handler).timeBased().everyHours(hours).create();
    for (const job of jobs.slice(hours ? 1 : 0)) ScriptApp.deleteTrigger(job);
  } finally { lock.releaseLock(); }
}
