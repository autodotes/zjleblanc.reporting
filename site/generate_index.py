#!/usr/bin/env python3
"""Generate Red Hat-styled directory index.html files under site/."""

from __future__ import annotations

import html
from datetime import datetime, timezone
from pathlib import Path

SITE_ROOT = Path(__file__).resolve().parent
SKIP_NAMES = frozenset({"generate_index.py", "index.html"})

CSS = """\
:root {
  --rh-white: #ffffff;
  --rh-ux-black: #151515;
  --rh-gray-10: #f2f2f2;
  --rh-gray-20: #e0e0e0;
  --rh-gray-60: #4d4d4d;
  --rh-red-50: #ee0000;
  --rh-interaction-blue: #0066cc;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 3rem 4rem;
  background: var(--rh-white);
  color: var(--rh-ux-black);
  font-family: "Red Hat Text", "Helvetica Neue", Arial, sans-serif;
  font-size: 1rem;
  line-height: 1.5;
}
h1 {
  margin: 0 0 0.75rem;
  font-family: "Red Hat Display", "Helvetica Neue", Arial, sans-serif;
  font-size: 2rem;
  font-weight: 700;
  line-height: 1.2;
}
.accent {
  width: 3rem;
  height: 0.25rem;
  margin: 0 0 2rem;
  background: var(--rh-red-50);
  border: 0;
}
table {
  width: min(48rem, 100%);
  border-collapse: collapse;
}
th, td {
  text-align: left;
  padding: 0.625rem 1rem;
  border-bottom: 1px solid var(--rh-gray-20);
  vertical-align: top;
}
th {
  font-family: "Red Hat Display", "Helvetica Neue", Arial, sans-serif;
  font-weight: 700;
  font-size: 0.875rem;
}
tbody tr:hover { background: var(--rh-gray-10); }
.name { width: 60%; }
.size, .date {
  width: 20%;
  color: var(--rh-gray-60);
  font-family: "Red Hat Mono", ui-monospace, monospace;
  font-size: 0.875rem;
  white-space: nowrap;
}
a {
  color: var(--rh-interaction-blue);
  text-decoration: none;
}
a:hover { text-decoration: underline; }
@media (max-width: 40rem) {
  body { padding: 1.5rem; }
  .size, .date { display: none; }
}
"""


def format_size(path: Path) -> str:
    if path.is_dir():
        return "-"
    return f"{path.stat().st_size} bytes"


def format_mtime(path: Path) -> str:
    mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return mtime.strftime("%Y-%m-%d %H:%M")


def display_name(path: Path) -> str:
    name = path.name
    if path.is_dir():
        return f"{name}/"
    return name


def listing_path(directory: Path) -> str:
    rel = directory.relative_to(SITE_ROOT)
    if rel == Path("."):
        return "/"
    return f"/{rel.as_posix()}/"


def entries_for(directory: Path) -> list[Path]:
    items: list[Path] = []
    for child in directory.iterdir():
        if child.name in SKIP_NAMES or child.name.startswith("."):
            continue
        items.append(child)
    items.sort(key=lambda p: (not p.is_dir(), p.name.lower()))
    return items


def render_index(directory: Path) -> str:
    rows: list[str] = []
    if directory != SITE_ROOT:
        rows.append(
            '            <tr>\n'
            '                <td class="name"><a href="../">../</a></td>\n'
            '                <td class="size">-</td>\n'
            '                <td class="date">-</td>\n'
            "            </tr>"
        )

    for entry in entries_for(directory):
        href = html.escape(entry.name + ("/" if entry.is_dir() else ""), quote=True)
        name = html.escape(display_name(entry))
        size = html.escape(format_size(entry))
        date = html.escape(format_mtime(entry))
        rows.append(
            "            <tr>\n"
            f'                <td class="name"><a href="{href}">{name}</a></td>\n'
            f'                <td class="size">{size}</td>\n'
            f'                <td class="date">{date}</td>\n'
            "            </tr>"
        )

    title = html.escape(f"Index of {listing_path(directory)}")
    body_rows = "\n".join(rows)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Red+Hat+Display:wght@700&family=Red+Hat+Mono&family=Red+Hat+Text:wght@400;700&display=swap" rel="stylesheet">
    <style>
{CSS}
    </style>
</head>
<body>
    <h1>{title}</h1>
    <div class="accent" aria-hidden="true"></div>
    <table>
        <thead>
            <tr>
                <th class="name">Name</th>
                <th class="size">Size</th>
                <th class="date">Last modified</th>
            </tr>
        </thead>
        <tbody>
{body_rows}
        </tbody>
    </table>
</body>
</html>
"""


def main() -> None:
    directories = [SITE_ROOT, *sorted(p for p in SITE_ROOT.rglob("*") if p.is_dir())]
    for directory in directories:
        (directory / "index.html").write_text(render_index(directory), encoding="utf-8")
        print(f"wrote {directory.relative_to(SITE_ROOT) / 'index.html'}")


if __name__ == "__main__":
    main()
