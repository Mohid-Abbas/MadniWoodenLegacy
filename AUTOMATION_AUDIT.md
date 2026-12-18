> Historical review of publisher 1.1. See README.md for the current 1.2 organization sync, label cleanup, Cloudflare setup and limitations.

# Madni Wooden Legacy · Gallery publisher 1.1

## What your father needs to do

Once the [one-time setup](README.md#one-time-google-drive-setup-for-phone-uploads) is complete, open Google Drive on the phone, enter the approved collection such as **Kitchens**, tap **+ → Upload** and choose one or more clean photos or short videos. Wait for the upload to finish. Use Madni Studio separately for copies to send by WhatsApp. The website adds the contact details during publication. Keep private or unreviewed files outside this folder.

The site already contains 1,265 photos and 68 videos across 18 collections. Uploading the prepared **Madni - Ready for Drive** folder is optional. If you upload it, point the publisher at the folder that directly contains **Doors**, **Kitchens** and the other collections. Keep the old archive separate. The prepared files are website-quality copies, so keep original camera files for future edits.

## What changed

The old script file is called **GITHUB_AUTO_SYNC_V2.js**, but the header and saved state identify it as **Auto Sync V4**. The new publisher is a separate workflow. The website uses **js/catalog.js**. The earlier **js/data.js** updates do not change this gallery.

| Issue in the old automation | What publisher 1.1 does |
| --- | --- |
| The script first renames files to temporary names. A stopped run can leave them there. The downloaded archive has 397 files starting with TEMP_. | Reads Drive with viewer access and leaves names and descriptions alone. |
| A folder timestamp and immediate counts can miss changes inside subfolders. Timeout handling can commit a partial collection. Two saved versions contained 337 and 167 Doors photos. That difference alone cannot establish the cause. | Reads each collection page by page. An incomplete response, repeated page token, unsupported file or failed conversion stops the release before deployment. |
| IDs can miss copied files. Replacing content under an existing ID can leave stale video links. Random placement can create updates without new designs. | Checks file contents across collections, keeps one identical output and uses predictable gallery placement. The base collection takes precedence. For new copies in multiple collections, the first collection in sorted internal key order wins. |
| The old YouTube path creates unlisted uploads and writes the video ID into the Drive description. A failure between those steps can cause another upload. Older YouTube copies can remain online. | Converts each accepted video to a local H.264 MP4 with the first audio track in AAC when present. Creates a preview and loads the video when opened. No YouTube upload, deletion or account change. |
| Nine recent automatic commits changed the retired data file. | The new workflow ignores pushes that only change that file. Disable the old Apps Script triggers to stop its other actions. |

## Checks completed locally

All 15 automated tests passed. The workflow now runs them before building the website.

| Check | Observed result |
| --- | --- |
| Exact and visual duplicate review | All 1,345 earlier outputs had different file hashes. Visual comparison identified 12 repeated photos. The cleaner copy remains in the catalogue. No matching video pair was flagged by sampling once a second. |
| Repeat import of the actual Downloads folder using simulated Drive responses | 20 listing requests across the root, 18 collections and one extra page. All 1,333 files were skipped, with zero new gallery entries and zero media bytes downloaded. |
| Known sources, outputs and retired duplicates | The simulated import skipped all 2,690 recorded fingerprints, including the 12 excluded designs and their sources. |
| Missing checksum or changed filename | Byte comparison after download caught a renamed copy in another category. New photos received a tag, a preview and the correct category. |
| Tag recognition | Tested six desktop designs, blank dark and light backgrounds, a simulated Android Minimal design and an untagged local replacement. No physical Android device test. |
| Video | MP4, MOV, M4V and WebM samples converted. Silent and sound clips worked. All three lines passed a contrast check in all 25,939 frames of the 68 gallery clips. A test clip with a disappearing tag was rejected. |
| Invalid uploads | Rejected bad checksums, short and oversized downloads, corrupt media, wrong file types, invalid IDs, unknown or duplicate categories, misplaced files, repeated pages and incomplete listings. |
| Gallery | Checked cover references, subgroup membership, unique design IDs, full files, previews, image decoding and missing EXIF metadata on website images. |

## Limits and next improvements

1. **Connect and test once.** The live Google account, old triggers, GitHub secrets and public deployment were not changed or verified. Disable the old trigger first. Run the new workflow manually with one original photo and one short video. Check both on a phone and repeat the build to confirm the counts stay stable. The ZIP is a snapshot and cannot fetch Drive changes by itself.
2. **Keep uploads small.** The current limits are 100 MB per file and 750 MB downloaded per build. Use JPG, PNG, WebP, MP4, MOV, M4V or WebM. Export iPhone HEIC photos as JPG. Drive-only files are processed again on each fresh build. With many long videos the 45-minute job can time out. Cache converted files by content and tag settings as the library grows.
3. **Keep clean originals.** Known files match by content even if renamed. For unknown files the publisher checks the six desktop corner designs and the phone’s Minimal layout. This is a visual estimate. Cropping, resizing, heavy compression, other templates and moving text can produce missed or false matches. The existing-video check compares the tag area on every decoded frame, with a limit of 60,000 frames. It can reject changing backgrounds. It does not read the words on every frame. Use an original if rejected.
4. **Review unusual duplicates.** Different crops, screenshots and re-encoded copies can pass the exact checks. Keep human review for similar designs. If Drive supplies a checksum, the importer can skip a known copy before downloading it. Otherwise the download counts toward the limit. [Drive file fields](https://developers.google.com/workspace/drive/api/reference/rest/v3/files)
5. **Watch for missing files.** Removing a Drive-only file removes it on the next successful build. Removing a prepared base copy from Drive leaves the built-in design on the site. A valid but incomplete view caused by lost permissions could hide Drive-only items. A useful next safeguard is a count comparison with the last successful build and approval for large drops.
6. **Track publication.** A bad upload blocks the whole release and the previous site stays in place. The workflow requests a check every six hours when enabled. Scheduled runs can be delayed. [GitHub schedule documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) Set up failure notifications and check the public gallery after the first upload.

