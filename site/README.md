# Reports site

Static HTML reports published to GitHub Pages from this folder.

- Live site: https://autodotes.github.io/zjleblanc.reporting/
- Source: mirrored from [reports.autodotes.com](https://reports.autodotes.com), then maintained here

This tree is excluded from the Ansible Galaxy collection build (`galaxy.yml` `build_ignore`).

## Organization

At most five top-level content folders. New reports go under one of these; do not add a sixth top-level content directory.

| Path | Contents |
| --- | --- |
| `domains/` | Technology domains: `cloud/`, `linux/`, `networking/`, `windows/` |
| `platforms/` | Platform reports (e.g. `aap/` health checks) |
| `roles/` | Collection and tool examples: `zjleblanc.reporting/`, `zjleblanc.utils/`, `butler/` |
| `use-cases/` | End-to-end workflows (e.g. `config-mgmt/`, `security/`) |

Folder descriptions live in `catalog.yml` and are rendered into every generated index. Update that file whenever directories are added, renamed, or removed.

Also at the root:

- `favicon.ico` — site favicon
- `CHANGELOG.md` — site-specific changelog (not published to Pages)
- `catalog.yml` — folder descriptions (not published to Pages)
- `legacy-routes.yml` — frozen map of pre-reorganization URLs (not published)
- `generate_index.py` — builds directory listings and `404.html` (not published)
- `preview.py` — local server that serves `404.html` for unknown paths (not published)

HTML reports use a `.html` suffix so GitHub Pages serves them as pages. Supporting assets (`.css`, `.js`, `.csv`, `.json`, `.yml`, images) keep their normal names. Prefer **relative** links for local assets so paths work under the repo Pages base URL.

## Build process

Directory indexes are generated; they are not committed.

1. `generate_index.py` loads `catalog.yml`, walks every directory under `site/`, and writes an `index.html` in each one (Red Hat Display / Text / Mono styling).
2. Every index is a knowledge-base browser: sidebar folder tree, folder cards, and a files table. Folder clicks update the dashboard in place; only HTML and JSON entries navigate to a document.
3. The dashboard lists folders plus `.html` and `.json` files. Asset-only files and folders (CSS, JS, CSV, images, YAML, and directories that contain none of the visible types) stay on disk but are omitted from the UI.
4. Sidebar search loosely matches folder and file names, folder descriptions from `catalog.yml`, and HTML `<title>` / meta description values when present (substring, letter-order, and small typo tolerance).
5. File rows show HTML meta title and description when available (filename under the title). Dashboard accents use Red Hat red plus teal/purple secondary swatches; HTML badges use teal and JSON badges use purple.
6. Light, dark, and system color modes are available from the sidebar; the choice is stored in `localStorage` under `reports-theme`. Individual report pages keep their own styling.
7. Folder sizes are the sum of child contents, shown as KB or MB.
8. Listings skip generator/metadata files (`generate_index.py`, `preview.py`, `README.md`, `CHANGELOG.md`, `catalog.yml`, `legacy-routes.yml`, `404.html`, `index.html`), `__pycache__/`, and dotfiles.
9. `legacy-routes.yml` is validated and baked into a generated `404.html` so previous report URLs still resolve. Matched legacy paths show the old path → new report with a 3-second countdown before redirect; unmatched paths offer a return to the dashboard.
10. CI copies `site/` into a Pages artifact and drops generator/metadata files (`generate_index.py`, `preview.py`, `README.md`, `CHANGELOG.md`, `catalog.yml`, `legacy-routes.yml`).
11. CI minifies the artifact only (committed sources stay readable):
   - `.html` — whitespace/comments collapsed; inline CSS minified; inline JS left alone (avoids breaking report scripts)
   - `.css` / `.js` — minified with clean-css and terser
12. The artifact is uploaded and deployed to GitHub Pages.

Workflow: [`.github/workflows/pages.yml`](../.github/workflows/pages.yml)

| Trigger | Behavior |
| --- | --- |
| Push to `main` that touches `site/**` or `.github/workflows/pages.yml` | Generate indexes, minify, and deploy |
| Other paths | Workflow does not run |

Generated `index.html` and `404.html` files are gitignored. Edit the generator and YAML metadata, not the generated HTML.

### Preview locally

```bash
python3 site/generate_index.py
python3 site/preview.py
```

Open http://127.0.0.1:8000/. Re-run the generator after adding or moving files. Use `preview.py` (not `python -m http.server`) when checking legacy URL redirects.

## Adding a new report

1. Place the report under the right top-level area (`domains/`, `platforms/`, `roles/`, or `use-cases/`). Create a subdirectory only when it fits the existing nesting.
2. Add or update the matching entry in `catalog.yml`.
3. Use a `.html` extension for HTML reports.
4. Include a populated `<title>` and `<meta name="description" content="...">` in the report `<head>` (shown in the gallery file table and used by search).
5. Put any CSS, JS, CSV, or images next to the report (or in a shared sibling folder like `js/` / `assets/`) and link them relatively.
6. Do not add new entries to `legacy-routes.yml`.
7. Commit and push to `main`. The Pages workflow regenerates indexes and publishes.

Example:

```text
site/domains/linux/my_patch_report.html
site/domains/networking/assets/logo.png   # if the report references assets/logo.png
```

To change how listings look, edit `generate_index.py` and push; that path is under `site/**`, so Pages redeploys.

## What not to commit

- Generated `index.html` and `404.html` files
- `__pycache__/` or other local Python artifacts

Do not rewrite scraped or hand-authored report bodies for style. Only `generate_index.py` owns the directory listing chrome.
