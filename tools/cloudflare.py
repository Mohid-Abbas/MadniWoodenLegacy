# Cloudflare Pages build entry point. Only public/ goes to the public web.
from pathlib import Path
import os
from release import build
from check_pages import check


def main():
    # For a base build, leave both secrets unset. Incomplete configuration must fail.
    credentials = bool(os.getenv('DRIVE_READER_JSON'))
    folder = bool(os.getenv('DRIVE_UPLOAD_FOLDER'))
    if credentials != folder:
        raise ValueError('Both Drive secrets must be configured together')
    if credentials and os.getenv('CF_PAGES_BRANCH', 'main') != 'main':
        raise ValueError('Drive access is only intended for the production branch')
    site = Path('public')
    build(site,drive=credentials)
    check(site)


if __name__ == '__main__':
    main()
