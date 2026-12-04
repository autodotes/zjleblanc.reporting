# Changelog format reference (this repo)

Both `CHANGELOG.md` and `site/CHANGELOG.md` follow [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) with an `[Unreleased]` section at the top.

## Categories

Use only headings that have bullets:

| Heading | Use for |
| --- | --- |
| `### Added` | New capabilities, files, workflows, docs that add surface area |
| `### Changed` | Behavior or structure changes to something that already existed |
| `### Fixed` | Bug fixes |
| `### Removed` | Removals |
| `### Deprecated` | Soon-to-be-removed surfaces |
| `### Security` | Vulnerability fixes |

## Bullet style

- Start with the outcome or user-visible change.
- Mention paths when they disambiguate (`site/catalog.yml`, `galaxy.yml`), not as the whole bullet.
- Keep one idea per bullet; split compound changes.

## Cutting a collection release

When releasing the Galaxy collection:

1. Move items from root `## [Unreleased]` into a new `## [x.y.z]` section (newest release first, above older releases).
2. Leave an empty `## [Unreleased]` skeleton (with no empty `###` headings, or with headings only once new bullets exist — match whatever the file already does after a cut).
3. Leave `site/CHANGELOG.md` alone unless the release also ships site work the user wants recorded under a dated/versioned site section.

## Site vs collection examples

**Site** (`site/CHANGELOG.md`):

```markdown
### Added
- Sidebar fuzzy search matches `catalog.yml` folder descriptions as well as names.
```

**Collection** (root `CHANGELOG.md`):

```markdown
### Changed
- `galaxy.yml` `build_ignore` excludes `site/` from the Galaxy artifact.
```

**Split batch** — feature that adds a role report template (collection) and drops a sample HTML under `site/roles/` (site): one bullet in each file, not both in one.
