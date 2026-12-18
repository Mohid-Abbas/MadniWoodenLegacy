// Apps Script time trigger for the dedicated Pages production hook.
function refreshGallery() {
  const url = PropertiesService.getScriptProperties().getProperty('PAGES_DEPLOY_HOOK');
  if (!url || !/^https:\/\/api\.cloudflare\.com\/client\/v4\/pages\/webhooks\/deploy_hooks\/[a-zA-Z0-9_-]+$/.test(url)) {
    throw new Error('Set the private Cloudflare Pages deploy hook in script properties.');
  }
  let response;
  try {
    response = UrlFetchApp.fetch(url, {method:'post', followRedirects:false, muteHttpExceptions:true});
  } catch (err) {
    throw new Error('Unable to contact Cloudflare Pages.');
  }
  const status = response.getResponseCode();
  if (status < 200 || status > 299) throw new Error('Cloudflare rejected refresh with status ' + status);
}
