# Changelog

All notable changes to this collection will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

### Added

- Reports gallery under `site/`, mirrored from [reports.autodotes.com](https://reports.autodotes.com), with `generate_index.py` for Red Hat-styled directory listings and a `site/README.md` for layout and contribution steps.
- GitHub Pages workflow (`.github/workflows/pages.yml`) that builds indexes, minifies HTML/CSS/JS in the deploy artifact, and publishes on `site/**` or workflow changes.
- `site/catalog.yml` for folder-level descriptions rendered into generated indexes.
- Frozen `site/legacy-routes.yml` plus generated `404.html` so previous report URLs still resolve after the gallery reorganization.
- `site/preview.py` local server that serves `404.html` for unknown paths when checking redirects.
- Cursor rule (`.cursor/rules/site-metadata.mdc`) to keep `catalog.yml` in sync when `site/` changes.

- pre-commit checks aligned with [zjleblanc.utils](https://github.com/autodotes/zjleblanc.utils/blob/main/.pre-commit-config.yaml), covering whitespace, yamllint, ruff, shellcheck, gitleaks, and ansible-lint.

### Changed

- Reports gallery indexes are a knowledge-base browser: sidebar folder tree with fuzzy search over names and `catalog.yml` descriptions, folder cards, and an HTML/JSON file table. Folder selection stays on the dashboard; only HTML and JSON links open a document. Asset-only files and folders are hidden from the UI. Light, dark, and system themes are available. The site-metadata Cursor rule and `site/README.md` document the same conventions.
- Reports gallery reorganized into at most five top-level folders (`domains/`, `platforms/`, `roles/`, `use-cases/`). Folder sizes are summed child totals shown as KB/MB.
- Pages workflow installs PyYAML for the index generator and omits catalog, legacy-route, and preview sources from the deploy artifact. Generated `404.html` is gitignored with the indexes.
- Collection content now lives at the repository root. The publish workflow builds from `.` and writes the release version into `galaxy.yml`.
- `galaxy.yml` uses `0.0.0-semantic-version` so the version is valid semantic versioning. The publish workflow replaces that full placeholder.
- The publish workflow publishes only to Ansible Galaxy. It no longer injects a Private Automation Hub token or uploads the collection there.
- `requires_ansible` is `>=2.15.0`.
- Collection README role links are relative paths and include `cve`, `dnf`, and `table_per_host`.
- `galaxy.yml` `build_ignore` excludes repository tooling so it is not packaged in the collection artifact.
- `site/` is excluded from the Galaxy artifact, ansible-lint, and rewriting pre-commit hooks; generated `index.html` files are gitignored.

### Fixed

- CVE, table, and per-host table templates escape cell text, and the published CVE and process reports escape raw `<`, so GitHub Pages HTML minification can parse them.

## [1.5.1] and earlier

Releases prior to this file being introduced were tracked only via [GitHub tags](https://github.com/autodotes/zjleblanc.reporting/tags) and commit history.
