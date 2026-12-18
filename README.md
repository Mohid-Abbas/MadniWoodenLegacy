# Madni Wooden Legacy

Open **index.html** to view the site locally. **START HERE.txt** is the short family guide. **Add Photos and Videos.cmd** opens the local editor. The old PowerShell shortcut also opens it.

## Gallery publisher 1.3

The website includes the approved base collection. No Drive upload is required for those files. The prepared **Madni - Ready for Drive** folder is a copy of that collection at website quality. Keep your high-resolution originals separately. The ZIP contains the public site only. Automatic updates need the source project and the one-time setup below.

Read the [automation review and test results](AUTOMATION_AUDIT.md) for limits and troubleshooting.

## Publishing

**Make Website ZIP.cmd** writes a site-only ZIP next to the project folder. Each successful build replaces that ZIP. Publish the extracted contents with index.html at the site root. Keep the source repository, editor, review sheets, Drive metadata and any credentials out of the public web directory.

The public pages load a compact generated catalogue, local WebP previews and on-demand MP4s. Each full-size photo and video has a visible tag. The site does not accept writes from visitors. A quote opens a WhatsApp draft for the customer to send.

## Editing and publication

Edit **Mohid-Abbas/MadniWoodenLegacy** on main. The intended destination is **madni-wooden-legacy/madni-wooden-legacy** on main. Cloudflare Pages builds the organization copy. The earlier cloudflare-pages branch is a standalone backup from the first migration. Do not edit the destination independently. A normal Git push will reject an incompatible history instead of overwriting it.

### Synchronization

- On the maintenance PC the existing origin can have two push URLs. Check with `git remote get-url --push --all origin`. An ordinary push uses both addresses, including any branch you choose to push. Fetch still reads the personal repository. Never force-push or delete refs through a remote with two destinations. If one push fails, check both branches before retrying.
- To synchronize edits made in GitHub's browser or from another computer, enable **Sync website to Madni organization** on the public personal repository. Configure its Actions secret **ORG_SYNC_TOKEN** with write access to the madni-wooden-legacy repository only. Add Actions variable **SYNC_MADNI_ORG** set to **yes**. Use a fine-grained credential with Contents write, and Workflows write only if syncing workflow changes. Keep it in the source repository's encrypted settings. The job uses a standard public runner, never pushes with force and skips the private organization. Manual runs retry the newest main branch.
- The organization needs no scheduled GitHub Actions workflow. Keep the legacy Google Apps Script rename and YouTube upload trigger off.

### Cloudflare Pages Free

Connect **madni-wooden-legacy/madni-wooden-legacy** using the [Cloudflare Pages Git integration](https://developers.cloudflare.com/pages/configuration/git-integration/github-integration/). Allow only this repository. Choose **main** for production and disable preview builds. Use no framework preset. Keep the repository root, build with `python -m pip install -r tools/requirements.txt && python tools/cloudflare.py` and serve only **public**. Python 3.11 is pinned in .python-version. Keep billing disabled. Use the included pages.dev address and skip trials, paid storage and streaming.

Leave both Drive settings empty for a base-only build. For new phone uploads use the Google Drive API on the no-cost Standard tier without billing. Give the dedicated reader Viewer access to the approved media folder alone. Define two encrypted Cloudflare **production** secrets, **DRIVE_READER_JSON** with its service credential and **DRIVE_UPLOAD_FOLDER** with the approved parent folder ID. Never put those values in source files, build commands or preview branches. Run a production build and check the new entry.

A new [Pages deploy hook](https://developers.cloudflare.com/pages/configuration/deploy-hooks/) for main can start a fresh build with no Git changes. Keep its URL private. Use a separate Apps Script project with tools/refresh.gs, set the script property PAGES_DEPLOY_HOOK to the hook URL and run **startGallery** after a successful manual **refreshGallery**. Use **pauseGallery** to stop the six-hour schedule.

### From your phone

Upload clean originals directly to the correct collection inside **Madni - Ready for Drive**. The public website uses new copies. Your originals stay in Drive. Removing a Drive-only item removes it on the next successful build. Removing a base item from Drive leaves it in the local catalogue.

The importer recognizes recorded originals and approved exports by content. For unfamiliar uploads it checks for the current artwork and uses a local PP-OCRv4 text detector to find possible older labels. It trims up to 18 percent from any edge and keeps at least 80 percent of the original area. It checks the first and last video frames and samples twice a second, applying one fixed trim throughout. It holds deep or central text, inconsistent tags and clips beyond about three minutes. Check the build log for **Review needed**, the collection and the first 12 characters of the file's SHA-256. Replace a held file with a clean original. Other valid uploads still publish.

This cannot reliably identify every graphic logo, faint mark, changed phone number or brief moving overlay. It can confuse printed product text with advertising. Check the preview and only upload material you are authorized to edit and publish. The mobile editor's manual crop remains available.

The Drive build reads one level of [folder listings](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/list) and [downloads binary files](https://developers.google.com/workspace/drive/api/guides/manage-downloads). Use JPG, PNG, WebP, MP4, M4V, MOV or WebM. Allow up to 100 MB per file and 750 MB of downloads per build. An unsupported file, unknown category, partial listing, failed download or failed conversion stops that release before deployment. Keep files directly inside a collection. Loose files in the parent, nested folders, duplicate collection names and an empty parent also block publishing. Review third-party logos and moving text manually. Check uploads before putting them in this folder. Do not upload both an original and its tagged copy.

The publisher compares the original and tagged copies of the reviewed collection by SHA-256. Renaming a file does not defeat the comparison. It checks new media for the six desktop corner templates and the Minimal phone layout. It adds the default tag when it cannot recognize a match. Use clean originals for the website and reserve the phone’s custom designs for sharing. Artwork from other apps, other phone templates, crops and low-resolution copies can get a second tag.

### Optional private YouTube copies

The website plays its own tagged MP4s. YouTube delays, removals and visibility settings do not affect the website. The site publishes only after a successful build. A six-hour refresh can take up to six hours plus build time. Repeated builds reprocess Drive-only originals, so monitor runtime and the free build budget as the inbox grows.

1. Confirm the production site serves its own **videos.json** and **media** files. The manifest lists only public video identifiers, collections and final SHA-256 checksums. Review footage, audio rights and the audience before adding anything to Drive. This workflow is intended for furniture showcases for general customers.
2. Use the same new private business Apps Script project as the website refresh, owned by the business channel. Add **tools/youtube.gs** alongside **tools/refresh.gs** and enable the [advanced YouTube service](https://developers.google.com/apps-script/advanced/youtube). Set script properties **PAGES_ORIGIN** to the production HTTPS pages.dev origin without a trailing slash and **MADNI_CHANNEL_ID** to the exact channel ID from Studio. Leave **YOUTUBE_MODE** unset while testing.
3. Run **previewVideos** and verify the count. Finish or account for manual drafts before enabling sync. Studio drafts may be missing from the channel uploads playlist. Keep the Madni Wooden Legacy name and video identifier in each title or description. To hold a manual draft out of the queue, add a property named **clip_** followed by its full website ID with a JSON value containing its **sha** from videos.json. It will be flagged for review until the playlist lists it. Never clear all properties to retry.
4. Set **YOUTUBE_MODE** to **private** and run **syncVideos** once. Confirm the correct channel, tag, sound, audience and visibility in Studio. Only then run **startPrivateVideos** to schedule hourly checks. Use **pausePrivateVideos** to stop. The initial ten manual uploads are reserved by ID even if Studio hides drafts. It attempts up to eight clips per rolling 24 hours and two clips per run with subscriber notifications off and the general audience setting. It never changes an existing video. Check Studio for copyright claims, processing failures and channel limits. Disable the trigger or remove the mode to pause uploads.
5. Check Apps Script execution failures. A changed file under the same ID, a missing upload or an uncertain response triggers review. An upload exception pauses attempts for 24 hours. For a timeout, check Studio for that exact identifier before retrying. Only remove its individual clip property after confirming there is no upload. A later run can recover a matching upload. Re-encoding or changing the original may create a new ID. Manual edits removing identifiers can prevent matching. Old videos require a separate decision and are never automatically deleted.

Run **node tools/test_refresh.cjs** to check the timer setup and **node tools/test_youtube.cjs** to simulate the queue offline. It checks private uploads, locks, failures, retries, the channel, the production address, duplicate IDs and download integrity. The actual account still needs authorization and a live test.

### Free hosting limits

The optional mirror runs on a [standard GitHub-hosted runner in a public repository](https://docs.github.com/en/billing/concepts/product-billing/github-actions). Cloudflare builds only static files with no Pages Functions. Cloudflare's browser uploader accepts 1,000 files, so use Git integration for this larger site. The preflight rejects more than 20,000 files, any individual file over 25 MiB, and unexpected files. Reduce oversized clips or remove them from the approved inbox and retry. Never upgrade automatically. [Cloudflare limits](https://developers.cloudflare.com/pages/platform/limits/) and [static hosting prices](https://developers.cloudflare.com/pages/functions/pricing/)

### Collection names

Doors, Kitchens, Beds, Wardrobes, Sofas & armchairs, Chairs & tables, TV walls, Room dividers, Wall panels, Staircases, Mirrors, Display shelves, Cabinets & chests, Laundry rooms, Bathrooms, Entrance pillars, Reception desks, Shop interiors.

## Local maintenance

Use Python 3.11. This PC has a local FFmpeg engine under tools/runtime, excluded from Git and the ZIP. On another Windows PC install Python and run `python -m pip install -r tools/requirements.txt`. The editor can use FFmpeg from PATH or imageio-ffmpeg. The three lines are configured in tools/media_tools.py. Use clean originals to retag. A repeated file with the same settings is skipped. The editor adds to one collection per batch. Use one editor window at a time. The local editor accepts files up to 500 MB.

Run `python -m unittest discover -s tools -v` for catalogue validation, image, video and simulated Drive import tests. Run `python tools/release.py public` for a fresh static directory or give a .zip output path. The Drive test uses a mock session and requires no secrets.


To make a fresh Drive folder, run `python tools/export_drive.py "C:\Users\mohid\Downloads\Madni Gallery Copy"` from this directory. Choose a new destination each time. The export leaves the originals alone and excludes previews and internal files.
