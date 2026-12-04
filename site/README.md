# Reports site

Static HTML reports published to GitHub Pages from this folder.

- Live site: https://autodotes.github.io/zjleblanc.reporting/
- Source: mirrored from [reports.autodotes.com](https://reports.autodotes.com), then maintained here

This tree is excluded from the Ansible Galaxy collection build (`galaxy.yml` `build_ignore`).

## Organization

Top-level directories group reports by theme. Keep new files in the matching folder; add a new top-level directory only when none of these fit.

| Path | Contents |
| --- | --- |
| `butler/` | Dependency / graph demos |
| `cloud/` | Cloud-related reports (e.g. snapshot management) |
| `linux/` | Linux patch and package reports |
| `misc/` | One-off reports (e.g. AAP health check) |
| `networking/` | Network compliance, toolkit, and interactive reports, plus shared `assets/`, `css/`, `js/`, `csv/`, `demo/` |
| `roles/` | Example outputs from `zjleblanc.reporting` roles |
| `windows/` | Windows patch reports |
| `workflows/` | Workflow run reports (e.g. patching change records under `workflows/patching/`) |
| `zjleblanc.utils/` | Sample JSON from related utils work |

Also at the root:

- `favicon.ico` — site favicon
- `generate_index.py` — builds directory listings (not published to Pages)

HTML reports use a `.html` suffix so GitHub Pages serves them as pages. Supporting assets (`.css`, `.js`, `.csv`, `.json`, `.yml`, images) keep their normal names. Prefer **relative** links for local assets so paths work under the repo Pages base URL.

## Build process

Directory indexes are generated; they are not committed.

1. `generate_index.py` walks every directory under `site/` and writes an `index.html` in each one (Red Hat Display / Text / Mono styling).
2. It skips `generate_index.py` and existing `index.html` files when listing entries.
3. CI copies `site/` into a Pages artifact and drops `generate_index.py` / `README.md`.
4. CI minifies the artifact only (committed sources stay readable):
   - `.html` — whitespace/comments collapsed; inline CSS minified; inline JS left alone (avoids breaking report scripts)
   - `.css` / `.js` — minified with clean-css and terser
5. The artifact is uploaded and deployed to GitHub Pages.

Workflow: [`.github/workflows/pages.yml`](../.github/workflows/pages.yml)

| Trigger | Behavior |
| --- | --- |
| Push to `main` that touches `site/**` or `.github/workflows/pages.yml` | Generate indexes, minify, and deploy |
| Other paths | Workflow does not run |

Generated `index.html` files are gitignored (`site/**/index.html`). Edit the generator, not the HTML.

### Preview locally

```bash
python3 site/generate_index.py
python3 -m http.server --directory site 8000
```

Open http://127.0.0.1:8000/. Re-run the generator after adding or moving files.

## Adding a new report

1. Place the report under the right category directory (create subfolders if needed).
2. Use a `.html` extension for HTML reports.
3. Put any CSS, JS, CSV, or images next to the report (or in a shared sibling folder like `js/` / `assets/`) and link them relatively.
4. Commit and push to `main`. The Pages workflow regenerates indexes and publishes.

Example:

```text
site/linux/my_patch_report.html
site/networking/assets/logo.png   # if the report references assets/logo.png
```

To change how listings look, edit `generate_index.py` and push; that path is under `site/**`, so Pages redeploys.

## What not to commit

- Generated `index.html` files
- `__pycache__/` or other local Python artifacts

Do not rewrite scraped or hand-authored report bodies for style. Only `generate_index.py` owns the directory listing chrome.
