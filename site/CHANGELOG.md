# Changelog

All notable changes to the reports gallery site (`site/`) and its GitHub Pages publish path will be documented in this file.

Collection (roles, plugins, Galaxy packaging) changes live in the root [`CHANGELOG.md`](../CHANGELOG.md).

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

### Added

- Post-quantum readiness demo under `use-cases/security/` with Stranger Things–themed host names.
- Cursor rule requiring every `site/**/*.html` file to include a populated `<title>` and meta description; authored reports missing those tags were backfilled.
- Reports gallery under `site/`, mirrored from [reports.autodotes.com](https://reports.autodotes.com), with `generate_index.py` for Red Hat-styled directory listings and a `site/README.md` for layout and contribution steps.
- GitHub Pages workflow (`.github/workflows/pages.yml`) that builds indexes, minifies HTML/CSS/JS in the deploy artifact, and publishes on `site/**` or workflow changes.
- `site/catalog.yml` for folder-level descriptions rendered into generated indexes.
- Frozen `site/legacy-routes.yml` plus generated `404.html` so previous report URLs still resolve after the gallery reorganization.
- `site/preview.py` local server that serves `404.html` for unknown paths when checking redirects.
- Cursor rule (`.cursor/rules/site-metadata.mdc`) to keep `catalog.yml` in sync when `site/` changes.

### Changed

- PQC readiness report hero credits data collection (`pqc.ansible`) and visualization (`pb_pqc_discovery.yml`), with last scan right-aligned beside the title instead of duplicate host/risk counts.
- Patching workflow lives under `use-cases/config-mgmt/` as `patching-workflow.html`, with change-request reports in `change-requests/`; catalog and legacy routes follow the new paths.
- Generated `404.html` shows old path → new report with a 3-second countdown and a playbook-style lookup animation before redirecting; unmatched paths keep the checking message and a return-to-dashboard link, without Light/Dark/System controls.
- Gallery file rows show HTML `<title>` and meta description when present; search also matches those fields.
- Dashboard accents add Red Hat teal and purple secondary swatches (HTML badges teal, JSON badges purple) alongside brand red.
- Reports gallery indexes are a knowledge-base browser: sidebar folder tree with fuzzy search over names and `catalog.yml` descriptions, folder cards, and an HTML/JSON file table. Folder selection stays on the dashboard; only HTML and JSON links open a document. Asset-only files and folders are hidden from the UI. Light, dark, and system themes are available. The site-metadata Cursor rule and `site/README.md` document the same conventions.
- Reports gallery reorganized into at most five top-level folders (`domains/`, `platforms/`, `roles/`, `use-cases/`). Folder sizes are summed child totals shown as KB/MB.
- Pages workflow installs PyYAML for the index generator and omits catalog, legacy-route, and preview sources from the deploy artifact. Generated `404.html` is gitignored with the indexes.

### Fixed

- CVE, table, and per-host table templates escape cell text, and the published CVE and process reports escape raw `<`, so GitHub Pages HTML minification can parse them.
