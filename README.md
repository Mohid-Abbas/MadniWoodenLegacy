# Madni Wooden Legacy

Open **index.html** to view the site locally. **START HERE.txt** is the short family guide. **Add Photos and Videos.cmd** opens the local editor. The old PowerShell shortcut also opens it.

## Gallery publisher 1.1

The website includes the approved base collection. No Drive upload is required for those files. The prepared **Madni - Ready for Drive** folder is a copy of that collection at website quality. Keep your high-resolution originals separately. The ZIP contains the public site only. Automatic updates need the source project and the one-time setup below.

Read the [automation review and test results](AUTOMATION_AUDIT.md) for limits and troubleshooting.

## Publishing

**Make Website ZIP.cmd** writes a site-only ZIP next to the project folder. Each successful build replaces that ZIP. Publish the extracted contents with index.html at the site root. Keep the source repository, editor, review sheets, Drive metadata and any credentials out of the public web directory.

The public pages load a compact generated catalogue, local WebP previews and on-demand MP4s. Each full-size photo and video has a visible tag. The site does not accept writes from visitors. A quote opens a WhatsApp draft for the customer to send.

## One-time Google Drive setup for phone uploads

The online build is optional and disabled by default. The old Apps Script project lives separately in Google's account. Disable its installed triggers before using this version. In particular, the old updateWebsiteData function can rename files, upload to YouTube and write js/data.js. The new site ignores that file. Do not copy the retired scripts back into the website.

1. Use a **Cloudflare Pages Free** Direct Upload project with production branch `main` and the included `pages.dev` address. Use the existing public GitHub repository for the build. Keep billing disabled. Skip trials, Workers Paid, Stream, R2 and domain purchases. Leave GitHub Pages off. [Cloudflare Pages deployment guide](https://developers.cloudflare.com/pages/how-to/use-direct-upload-with-continuous-integration/)
2. In Google Drive upload **Madni - Ready for Drive** as a private folder, or start with an empty private **Approved website uploads** folder. Select the parent that directly contains Doors, Kitchens and the other collections. If starting fresh, create folders using the exact collection names below. Only create folders you need. Do not point the importer at the old archive or at the downloaded review folder. Every accepted file here is intended to be public.
3. Use the Google Drive API on its [no-cost Standard tier](https://developers.google.com/workspace/drive/api/guides/quotas) in a project without linked billing. Create a dedicated service account without project roles. Share only the approved folder with that account as **Viewer**. Keep the JSON key private. [Google service account guidance](https://cloud.google.com/iam/docs/best-practices-for-managing-service-account-keys)
4. In **Settings → Secrets and variables → Actions**, create repository secrets `DRIVE_READER_JSON` with the service account JSON and `DRIVE_UPLOAD_FOLDER` with the folder ID from its URL. Never paste a key in this repository. Restrict write access to the repository and the approved Drive folder.
5. In Actions secrets, add `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN`. Restrict the token to Pages Edit on the dedicated hosting account. Set the Actions variable `CLOUDFLARE_PAGES_PROJECT` to the project name. Set `ENABLE_DRIVE` and `PUBLISH_MADNI` to `yes`. Enable **Actions → Publish approved gallery** and run from main. Check the resulting Pages URL and one test design. If using only the base gallery, leave ENABLE_DRIVE unset.
6. Upload clean originals from a phone to the matching folder. The scheduled workflow checks every six hours. Pushes to main and manual builds also run. Drive files are tagged and added to the deployed copy during each build. Originals stay in Drive. Removing a Drive-only upload removes it on the next successful build. A local ZIP only contains the local catalogue.

The Drive build reads one level of [folder listings](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/list) and [downloads binary files](https://developers.google.com/workspace/drive/api/guides/manage-downloads). Use JPG, PNG, WebP, MP4, M4V, MOV or WebM. Allow up to 100 MB per file and 750 MB of downloads per build. An unsupported file, unknown category, partial listing, failed download or failed conversion stops that release before deployment. Keep files directly inside a collection. Loose files in the parent, nested folders, duplicate collection names and an empty parent also block publishing. There is no automatic detection of third-party logos or moving text. Check uploads before putting them in this folder. Do not upload both an original and its tagged copy.

The publisher compares the original and tagged copies of the reviewed collection by SHA-256. Renaming a file does not defeat the comparison. It checks new media for the six desktop corner templates and the Minimal phone layout. It adds the default tag when it cannot recognize a match. Use clean originals for the website and reserve the phone’s custom designs for sharing. Artwork from other apps, other phone templates, crops and low-resolution copies can get a second tag.

### Free hosting limits

The workflow runs on a [standard GitHub-hosted runner in a public repository](https://docs.github.com/en/billing/concepts/product-billing/github-actions) and skips private repositories. It publishes only static files, with no Pages Functions or GitHub artifact storage. Cloudflare's browser uploader accepts 1,000 files, so use the workflow for this larger site. The preflight rejects more than 20,000 files, any individual file over 25 MiB, and unexpected files. Reduce oversized clips or remove them from the approved inbox and retry. Never upgrade automatically. [Cloudflare limits](https://developers.cloudflare.com/pages/platform/limits/) and [static hosting prices](https://developers.cloudflare.com/pages/functions/pricing/)

### Collection names

Doors, Kitchens, Beds, Wardrobes, Sofas & armchairs, Chairs & tables, TV walls, Room dividers, Wall panels, Staircases, Mirrors, Display shelves, Cabinets & chests, Laundry rooms, Bathrooms, Entrance pillars, Reception desks, Shop interiors.

## Local maintenance

Use Python 3.11 or newer. This PC has a local FFmpeg engine under tools/runtime, excluded from Git and the ZIP. On another Windows PC install Python and run `python -m pip install -r tools/requirements.txt`. The editor can use FFmpeg from PATH or imageio-ffmpeg. The three lines are configured in tools/media_tools.py. Use clean originals to retag. A repeated file with the same settings is skipped. The editor adds to one collection per batch. Use one editor window at a time. The local editor accepts files up to 500 MB.

Run `python -m unittest discover -s tools -v` for catalogue validation, image, video and simulated Drive import tests. Run `python tools/release.py public` for a fresh static directory or give a .zip output path. The Drive test uses a mock session and requires no secrets.


To make a fresh Drive folder, run `python tools/export_drive.py "C:\Users\mohid\Downloads\Madni Gallery Copy"` from this directory. Choose a new destination each time. The export leaves the originals alone and excludes previews and internal files.
