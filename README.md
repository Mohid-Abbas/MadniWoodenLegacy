# Madni Wooden Legacy

Open **index.html** to view the site locally. **START HERE.txt** is the short family guide. **Add Photos and Videos.cmd** opens the local editor. The old PowerShell shortcut also opens it.

## Publishing

**Make Website ZIP.cmd** writes a site-only ZIP next to the project folder. Each successful build replaces that ZIP. Publish the extracted contents with index.html at the site root. Keep the source repository, editor, review sheets, Drive metadata and any credentials out of the public web directory.

The public pages load a compact generated catalogue, local WebP previews and on-demand MP4s. Each full-size photo and video has a visible tag. The site does not accept writes from visitors. A quote opens a WhatsApp draft for the customer to send.

## One-time Google Drive setup for phone uploads

The online build is optional and disabled by default. The old Apps Script project lives separately in Google's account. Disable its installed triggers before using this version. In particular, the old updateWebsiteData function can rename files, upload to YouTube and write js/data.js. The new site ignores that file. Do not copy the retired scripts back into the website.

1. Use the repository serving the actual site. The previous workflow attempted to merge an upstream fork. This version builds from main in the configured repository. Check which repository owns your public URL before enabling publication. Set **Settings → Pages → Source** to **GitHub Actions**. [GitHub Pages workflow guide](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
2. In Google Drive make a new private **Approved website uploads** folder. Inside, create folders using the exact collection names below. Only create folders you need. Do not point the importer at the old archive or at the downloaded review folder. Every accepted file here is intended to be public.
3. In a Google Cloud project, enable the Drive API. Create a dedicated service account without broad project roles. Share only the approved folder with that account as **Viewer**. Keep the JSON key private. [Google service account guidance](https://cloud.google.com/iam/docs/best-practices-for-managing-service-account-keys)
4. In **Settings → Secrets and variables → Actions**, create repository secrets `DRIVE_READER_JSON` with the service account JSON and `DRIVE_UPLOAD_FOLDER` with the folder ID from its URL. Never paste a key in this repository. Restrict write access to the repository and the approved Drive folder.
5. In **Variables**, set `ENABLE_DRIVE` and `PUBLISH_MADNI` to `yes`. Run **Actions → Publish approved gallery → Run workflow** from main. Check the resulting Pages URL and one test design. If using only the base gallery, leave ENABLE_DRIVE unset.
6. Upload clean originals from a phone to the matching folder. The scheduled workflow checks every six hours. Pushes to main and manual builds also run. Drive files are tagged and added to the deployed copy during each build. Originals stay in Drive. Removing a Drive-only upload removes it on the next successful build. A local ZIP only contains the local catalogue.

The Drive build reads one level of [folder listings](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/list) and [downloads binary files](https://developers.google.com/workspace/drive/api/guides/manage-downloads). Use JPG, PNG, WebP, MP4, M4V, MOV or WebM. Allow up to 100 MB per file and 750 MB total in this new inbox. An unsupported file, unknown category, partial listing, failed download or failed conversion stops that release before deployment. Files loose in the parent folder are ignored. There is no automatic detection of third-party logos or moving text. Check uploads before putting them in this folder. Do not upload both an original and its tagged copy.

### Collection names

Doors, Kitchens, Beds, Wardrobes, Sofas & armchairs, Chairs & tables, TV walls, Room dividers, Wall panels, Staircases, Mirrors, Display shelves, Cabinets & chests, Laundry rooms, Bathrooms, Entrance pillars, Reception desks, Shop interiors.

## Local maintenance

Use Python 3.11 or newer. This PC has a local FFmpeg engine under tools/runtime, excluded from Git and the ZIP. On another Windows PC install Python and run `python -m pip install -r tools/requirements.txt`. The editor can use FFmpeg from PATH or imageio-ffmpeg. The three lines are configured in tools/media_tools.py. Use clean originals to retag. A repeated file with the same settings is skipped. The editor adds to one collection per batch. Use one editor window at a time. The local editor accepts files up to 500 MB.

Run `python -m unittest discover -s tools -v` for catalogue validation, image, video and simulated Drive import tests. Run `python tools/release.py public` for a fresh static directory or give a .zip output path. The Drive test uses a mock session and requires no secrets.

