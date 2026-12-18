// Separate private Apps Script project with the advanced YouTube v3 service.
// Preview first. The sync never deletes, publishes, or changes an existing upload.
function previewVideos() { return checkVideos_(false); }
function syncVideos() { return checkVideos_(true); }

// Studio drafts are not guaranteed to appear in the channel playlist.
// These public catalogue IDs were uploaded manually. Never resubmit them.
const manualClips_ = new Set([
  'v1f55b5c7aeb071',
  'v0eb9c0239fff42',
  'v1a903fe9f2b2bc',
  'v2a13d0c8111b61',
  'v06cea9cae82f4f',
  'v20f7db500e4187',
  'v28d94ad04ec6a2',
  'v0569f5469ae95e',
  'v0814e99f414370',
  'v1166b1f559b3c4'
]);

function channelIndex_(expected) {
  const channels = YouTube.Channels.list('contentDetails', {mine:true}).items || [];
  if (channels.length !== 1 || channels[0].id !== expected) throw Error('Wrong YouTube channel');
  const playlistId = channels[0].contentDetails.relatedPlaylists.uploads;
  const index = new Map(), pages = new Set();
  let pageToken;
  do {
    if (pages.has(pageToken) || pages.size >= 100) throw Error('Incomplete YouTube listing');
    pages.add(pageToken);
    const opts = {playlistId, maxResults:50};
    if (pageToken) opts.pageToken = pageToken;
    const result = YouTube.PlaylistItems.list('snippet',opts);
    if (!Array.isArray(result.items)) throw Error('Missing YouTube playlist data');
    for (const entry of result.items) {
      const s = entry.snippet;
      const match = (s.title + '\n' + s.description).match(/\bMadni Wooden Legacy[\s|-]+(v[a-f0-9]{14})\b/i);
      if (!match) continue;
      const id = match[1].toLowerCase();
      if (index.has(id)) console.warn('Multiple copies to review: ' + id);
      index.set(id,s.resourceId.videoId);
    }
    pageToken = result.nextPageToken;
  } while (pageToken);
  return index;
}

function published_(url) {
  const res = UrlFetchApp.fetch(url,{followRedirects:false,muteHttpExceptions:true});
  if (res.getResponseCode() !== 200) throw Error('Production site unavailable');
  return res;
}

function checkVideos_(write) {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    const props = PropertiesService.getScriptProperties();
    const settings = props.getProperties();
    const base = settings.PAGES_ORIGIN;
    if (!/^https:\/\/[a-z0-9][a-z0-9-]*\.pages\.dev$/.test(base) ||
        !/^UC[\w-]{22}$/.test(settings.MADNI_CHANNEL_ID)) throw Error('Set production origin and channel ID');
    if (write && settings.YOUTUBE_MODE !== 'private') throw Error('Private uploads are disabled');
    const videos = JSON.parse(published_(base + '/videos.json').getContentText());
    const ids = new Set(), hashes = new Set();
    if (!Array.isArray(videos) || !videos.length) throw Error('Empty release');
    for (const v of videos) {
      if (!/^v[a-f0-9]{14}$/.test(v.id) || !/^[a-f0-9]{64}$/.test(v.sha256) ||
          !/^[a-zA-Z &-]{1,45}$/.test(v.title) || ids.has(v.id) || hashes.has(v.sha256))
        throw Error('Invalid or duplicate release video');
      ids.add(v.id);
      hashes.add(v.sha256);
    }
    const existing = channelIndex_(settings.MADNI_CHANNEL_ID);
    let queued = 0, sent = 0, review = [], manual = 0;
    const recent = JSON.parse(settings.uploadTimes || '[]').filter(t=>Date.now()-t < 86400000);
    for (const v of videos) {
      const key = 'clip_' + v.id;
      const record = settings[key] && JSON.parse(settings[key]);
      const found = existing.get(v.id);
      if (record && (record.sha !== v.sha256 || (record.youtube && record.youtube !== found))) {
        review.push(v.id);
        continue;
      }
      if (found) {
        if (write && (!record || !record.youtube))
          props.setProperty(key,JSON.stringify({sha:v.sha256,youtube:found}));
        continue;
      }
      if (record) { review.push(v.id); continue; }
      if (manualClips_.has(v.id)) { manual++; continue; }
      queued++;
      if (!write || sent >= 2 || recent.length >= 8 || Number(settings.pauseUntil) > Date.now()) continue;
      const bytes = published_(base + '/media/' + v.id + '.mp4').getContent();
      const digest = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,bytes)
        .map(b => ('0' + (b & 255).toString(16)).slice(-2)).join('');
      if (digest !== v.sha256 || !bytes.length || bytes.length > 25*1024*1024)
        throw Error('Release changed or video damaged: ' + v.id);
      const blob = Utilities.newBlob(bytes,'video/mp4',v.id + '.mp4');
      const snippet = {title:v.title + ' | Madni Wooden Legacy',
        description:'Muhammad Abbas · 03004339143\nMadni Wooden Legacy ' + v.id};
      // Persist the intent before contacting YouTube. Network timeouts can follow a successful upload.
      props.setProperty(key,JSON.stringify({sha:v.sha256}));
      recent.push(Date.now());
      props.setProperty('uploadTimes',JSON.stringify(recent));
      let res;
      try {
        res = YouTube.Videos.insert({snippet,status:{privacyStatus:'private',selfDeclaredMadeForKids:false}},
          'snippet,status',blob,{notifySubscribers:false});
      } catch (err) {
        props.setProperty('pauseUntil',String(Date.now()+86400000));
        throw Error('Uploads paused for 24 hours. Check Studio for ' + v.id + ' before retrying.');
      }
      if (!res.id) throw Error('Check Studio for ' + v.id);
      props.setProperty(key,JSON.stringify({sha:v.sha256,youtube:res.id}));
      sent++;
    }
    console.log(JSON.stringify({total:videos.length,queued:queued-sent,sent,manual,review}));
    if (review.length) throw Error('Inspect Studio and clip records before retrying flagged items.');
    return {queued:queued-sent,sent};
  } finally { lock.releaseLock(); }
}
