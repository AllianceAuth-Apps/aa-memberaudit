# Screenshots for the documentation

These scripts take all screenshots used in the documentation (`docs/_static/img/`) from a running Alliance Auth dev site, so they can be refreshed after UI changes and always look the same.

## Prerequisites

- An Alliance Auth dev site with Member Audit installed in editable mode (`pip install -e`), and a character with data in all sections
- Playwright with Chromium, installed into the dev venv from the repo root:

  ```sh
  pip install --group screenshots
  playwright install chromium
  ```

  Installing dependency groups needs pip 25.1 or newer. With an older pip, run `pip install playwright` instead.

## Procedure

Commands with `manage.py` run in the folder of your dev site, all other commands in the repo root. Replace `<repo>` with the path of your clone of this repo.

1. Start the dev site:

   ```sh
   python manage.py runserver
   ```

2. Optional: if the bio or titles of the character are empty, fill them with fake data:

   ```sh
   CHARACTER_ID=<character ID> python manage.py shell < <repo>/tools/screenshots/test_data.py
   ```

3. Create a login session for the owner of the character:

   ```sh
   CHARACTER_ID=<character ID> python manage.py shell < <repo>/tools/screenshots/make_session.py
   ```

   This writes the session key to `.temp/screenshots/session.json`, which is gitignored.

4. Take the screenshots, either all or only some:

   ```sh
   python tools/screenshots/shoot.py
   python tools/screenshots/shoot.py launcher viewer_bio
   python tools/screenshots/shoot.py --list
   ```

   They are saved in `.temp/screenshots/`, together with `_contact_sheet.png`, an overview of all screenshots taken.

5. Check the screenshots and copy the ones you want to `docs/_static/img/`. Build the docs to make sure all images are found.

6. Delete the login session:

   ```sh
   DELETE_SESSION=1 python manage.py shell < <repo>/tools/screenshots/make_session.py
   ```

## Conventions

- **Look**: dark theme, sidebar collapsed, window 1536 pixels wide at 1.25 scale, which gives images 1920 pixels wide. This matches a 1080p screen with 125% scaling. Use `--width` and `--scale` to change it.
- **Viewer tabs** (`viewer_*`): only the tab content, as each tab starts with its own heading.
- **Detail modals** (`viewer_assets_container`, `viewer_contracts_details`, `viewer_mails_mail`, `viewer_skill_sets_details`): only the modal, opened from the row named in `VIEWER_MODALS`.
- **Whole pages** (launcher, finder, reports, data export): with the menu bar, cut off below the page content.
- **`viewer`**: exactly one screen with the menu bar and the Assets tab. It is also the image in the README, which loads it from the master branch.
- **Admin pages** (`skill_set_*` except the report): dark admin, cut off below the content. They need a skill set with "Tristan" in its name.
- **Names**: the file name of each screenshot is the name used with `shoot.py`, e.g. `viewer_bio` becomes `viewer_bio.png`.

To add a screenshot, add it to `VIEWER_TABS`, `VIEWER_MODALS` or `PAGES` in `shoot.py`, or as a new method for other kinds of pages.
