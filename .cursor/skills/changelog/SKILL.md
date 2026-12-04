---
name: changelog
description: Add Keep a Changelog entries to the correct file in this repo—root CHANGELOG.md for the Ansible collection, or site/CHANGELOG.md for the reports gallery and GitHub Pages. Use when the user asks for a changelog entry, release note, commit message, or to document pending changes before committing.
---

# Changelog and Commit Message

Document pending work in the right changelog and give a ready-to-use commit message. Do not commit unless the user explicitly asks.

## Which file

| Scope | File | Owns |
| --- | --- | --- |
| **Collection** | `CHANGELOG.md` (repo root) | Roles, plugins, `galaxy.yml`, Galaxy publish workflow, pre-commit/lint for collection content, `meta/`, collection README |
| **Site** | `site/CHANGELOG.md` | `site/**` reports and gallery UX, `generate_index.py`, `preview.py`, `catalog.yml`, `legacy-routes.yml`, Pages workflow (`.github/workflows/pages.yml`), site Cursor rules/docs |

**Routing rules**

1. Inspect `git status` / `git diff`. Prefer the path of the change over conversation wording.
2. Collection-only → root. Site-only → `site/CHANGELOG.md`.
3. **Both** in one batch → update **both** files; put each bullet only in the file it belongs to. Do not duplicate the same bullet in both.
4. Packaging that only excludes or ignores `site/` (e.g. `build_ignore`, ansible-lint skips) is **collection**. Gallery behavior and Pages deploy steps are **site**.
5. Never put gallery/Pages notes in the root file or collection/Galaxy notes in `site/CHANGELOG.md`.

## Shared format

Both files use the same Keep a Changelog shape. Mirror the file you are editing; do not invent a second style.

```markdown
## [Unreleased]

### Added
- ...

### Changed
- ...

### Fixed
- ...
```

- Intro blurb already cross-links the sibling changelog — leave it alone unless the user asks to edit it.
- Append bullets under the matching `###` section inside `[Unreleased]`. Create the section heading if missing.
- Prefer outcome-focused bullets, not raw path dumps.
- Newest bullets first within a section when order matters.
- On a **collection release**, move root `[Unreleased]` items into `## [x.y.z] — …` (or the version heading style already in that file). Do not invent site version tags unless the user asks; site stays on `[Unreleased]` until then.
- Do **not** switch these files to dated `## YYYY-MM-DD — …` headers unless the user explicitly requests a format change.

See [format.md](format.md) for category guidance and release cut notes.

## Workflow

1. **Gather changes** — `git status`, `git diff` (staged + unstaged), `git log -8 --oneline`, plus conversation intent.
2. **Choose file(s)** — table and routing rules above.
3. **Read the target file(s)** — match existing bullet tone and category names (`Added` / `Changed` / `Fixed` / `Removed` / `Deprecated` / `Security` as needed).
4. **Draft entry** — one logical batch; split across the two files when scope spans both. Prefer a single bullet per distinct user-visible outcome.
5. **Commit message** — one plain-text line (no markdown). Match `git log` style (conventional commits when the repo uses them). Outcome-focused; align with the changelog bullets. Do not commit unless asked.
6. **Deliver** — confirm which file(s) were updated; print the commit message alone on its own line.

## Checklist

- [ ] Diff reviewed; bullets cover meaningful changes
- [ ] Correct file(s): collection → root, site → `site/CHANGELOG.md`
- [ ] Same Keep a Changelog / `[Unreleased]` format in each file touched
- [ ] No cross-contamination between collection and site changelogs
- [ ] Commit message is plain text, one line
- [ ] Did not run `git commit` unless explicitly requested
