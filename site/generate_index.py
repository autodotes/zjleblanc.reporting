#!/usr/bin/env python3
"""Generate Red Hat-styled directory index.html files under site/."""

from __future__ import annotations

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

SITE_ROOT = Path(__file__).resolve().parent
CATALOG_PATH = SITE_ROOT / "catalog.yml"
LEGACY_ROUTES_PATH = SITE_ROOT / "legacy-routes.yml"
MAX_TOP_LEVEL = 5
SKIP_NAMES = frozenset(
    {
        "generate_index.py",
        "preview.py",
        "README.md",
        "catalog.yml",
        "legacy-routes.yml",
        "404.html",
        "index.html",
    }
)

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
  margin: 0 0 1.25rem;
  background: var(--rh-red-50);
  border: 0;
}
.folder-desc {
  margin: 0 0 2rem;
  max-width: 48rem;
  color: var(--rh-gray-60);
}
table {
  width: min(56rem, 100%);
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
.name { width: 32%; }
.desc { width: 36%; color: var(--rh-gray-60); }
.size, .date {
  width: 16%;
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
.toggle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.5rem;
  height: 1.5rem;
  margin-right: 0.35rem;
  padding: 0;
  border: 1px solid var(--rh-gray-20);
  border-radius: 0.25rem;
  background: var(--rh-white);
  color: var(--rh-ux-black);
  cursor: pointer;
  font-size: 0.75rem;
  line-height: 1;
  vertical-align: middle;
}
.toggle:hover { background: var(--rh-gray-10); }
.nested td {
  background: var(--rh-gray-10);
  border-bottom-color: var(--rh-gray-20);
}
.nested-inner {
  width: 100%;
  margin: 0;
}
.nested-inner th, .nested-inner td {
  padding: 0.5rem 0.75rem;
}
.nested[hidden] { display: none; }
@media (max-width: 40rem) {
  body { padding: 1.5rem; }
  .size, .date, .desc { display: none; }
}
"""

ACCORDION_JS = """\
document.querySelectorAll("[data-toggle]").forEach(function (button) {
  button.addEventListener("click", function () {
    var target = document.getElementById(button.getAttribute("aria-controls"));
    if (!target) return;
    var expanded = button.getAttribute("aria-expanded") === "true";
    button.setAttribute("aria-expanded", expanded ? "false" : "true");
    button.textContent = expanded ? "+" : "\\u2212";
    if (expanded) {
      target.setAttribute("hidden", "");
    } else {
      target.removeAttribute("hidden");
    }
  });
});
"""


def load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def listing_path(directory: Path) -> str:
    rel = directory.relative_to(SITE_ROOT)
    if rel == Path("."):
        return "/"
    return f"/{rel.as_posix()}/"


def should_skip(path: Path) -> bool:
    return path.name in SKIP_NAMES or path.name.startswith(".")


def entries_for(directory: Path) -> list[Path]:
    items = [child for child in directory.iterdir() if not should_skip(child)]
    items.sort(key=lambda p: (not p.is_dir(), p.name.lower()))
    return items


def content_top_level_dirs() -> list[Path]:
    return sorted(
        (p for p in SITE_ROOT.iterdir() if p.is_dir() and not should_skip(p)),
        key=lambda p: p.name.lower(),
    )


def catalog_node_for(directory: Path, catalog: dict[str, Any]) -> dict[str, Any] | None:
    if directory == SITE_ROOT:
        return catalog
    node: dict[str, Any] | None = catalog
    for part in directory.relative_to(SITE_ROOT).parts:
        if not node:
            return None
        entries = node.get("entries") or {}
        node = entries.get(part)
    return node


def child_description(directory: Path, child: Path, catalog: dict[str, Any]) -> str:
    if not child.is_dir():
        return ""
    node = catalog_node_for(child, catalog)
    if not node:
        return ""
    return str(node.get("description") or "")


def directory_size(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    total = 0
    for child in path.iterdir():
        if should_skip(child):
            continue
        if child.is_dir():
            total += directory_size(child)
        elif child.is_file():
            total += child.stat().st_size
    return total


def format_size(num_bytes: int) -> str:
    kb = num_bytes / 1024
    if kb < 1024:
        value = kb
        unit = "KB"
    else:
        value = kb / 1024
        unit = "MB"
    if value < 10:
        text = f"{value:.1f}"
    else:
        text = str(round(value))
    if text.endswith(".0"):
        text = text[:-2]
    return f"{text} {unit}"


def format_mtime(path: Path) -> str:
    mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return mtime.strftime("%Y-%m-%d %H:%M")


def display_name(path: Path) -> str:
    return f"{path.name}/" if path.is_dir() else path.name


def page_shell(title: str, body: str, extra_script: str = "") -> str:
    script_block = ""
    if extra_script:
        script_block = f"\n    <script>\n{extra_script}\n    </script>"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Red+Hat+Display:wght@700&family=Red+Hat+Mono&family=Red+Hat+Text:wght@400;700&display=swap" rel="stylesheet">
    <style>
{CSS}
    </style>
</head>
<body>
{body}
{script_block}
</body>
</html>
"""


def table_header() -> str:
    return """        <thead>
            <tr>
                <th class="name">Name</th>
                <th class="desc">Description</th>
                <th class="size">Size</th>
                <th class="date">Last modified</th>
            </tr>
        </thead>"""


def entry_cells(entry: Path, description: str, href_prefix: str = "") -> str:
    href = html.escape(
        href_prefix + entry.name + ("/" if entry.is_dir() else ""),
        quote=True,
    )
    name = html.escape(display_name(entry))
    desc = html.escape(description)
    size = html.escape(format_size(directory_size(entry)))
    date = html.escape(format_mtime(entry))
    return (
        f'                <td class="name"><a href="{href}">{name}</a></td>\n'
        f'                <td class="desc">{desc}</td>\n'
        f'                <td class="size">{size}</td>\n'
        f'                <td class="date">{date}</td>'
    )


def render_flat_rows(directory: Path, catalog: dict[str, Any]) -> list[str]:
    rows: list[str] = []
    if directory != SITE_ROOT:
        rows.append(
            "            <tr>\n"
            '                <td class="name"><a href="../">../</a></td>\n'
            '                <td class="desc"></td>\n'
            '                <td class="size">-</td>\n'
            '                <td class="date">-</td>\n'
            "            </tr>"
        )
    for entry in entries_for(directory):
        desc = child_description(directory, entry, catalog)
        rows.append(
            "            <tr>\n"
            f"{entry_cells(entry, desc)}\n"
            "            </tr>"
        )
    return rows


def render_root_rows(catalog: dict[str, Any]) -> list[str]:
    rows: list[str] = []
    for index, entry in enumerate(entries_for(SITE_ROOT)):
        desc = child_description(SITE_ROOT, entry, catalog)
        if entry.is_dir():
            panel_id = f"panel-{index}"
            rows.append(
                "            <tr>\n"
                '                <td class="name">'
                f'<button type="button" class="toggle" data-toggle '
                f'aria-expanded="false" aria-controls="{panel_id}">+</button>'
                f'<a href="{html.escape(entry.name + "/", quote=True)}">'
                f"{html.escape(display_name(entry))}</a></td>\n"
                f'                <td class="desc">{html.escape(desc)}</td>\n'
                f'                <td class="size">{html.escape(format_size(directory_size(entry)))}</td>\n'
                f'                <td class="date">{html.escape(format_mtime(entry))}</td>\n'
                "            </tr>"
            )
            nested_rows: list[str] = []
            for child in entries_for(entry):
                child_desc = child_description(entry, child, catalog)
                nested_rows.append(
                    "                    <tr>\n"
                    f"{entry_cells(child, child_desc, href_prefix=entry.name + '/')}\n"
                    "                    </tr>"
                )
            nested_body = "\n".join(nested_rows) if nested_rows else (
                "                    <tr>"
                '<td class="name" colspan="4">No entries</td></tr>'
            )
            rows.append(
                f'            <tr class="nested" id="{panel_id}" hidden>\n'
                '                <td colspan="4">\n'
                '                    <table class="nested-inner">\n'
                f"{table_header()}\n"
                "                    <tbody>\n"
                f"{nested_body}\n"
                "                    </tbody>\n"
                "                    </table>\n"
                "                </td>\n"
                "            </tr>"
            )
        else:
            rows.append(
                "            <tr>\n"
                f"{entry_cells(entry, desc)}\n"
                "            </tr>"
            )
    return rows


def render_index(directory: Path, catalog: dict[str, Any]) -> str:
    node = catalog_node_for(directory, catalog)
    folder_desc = str((node or {}).get("description") or "")
    title = f"Index of {listing_path(directory)}"
    if directory == SITE_ROOT:
        rows = render_root_rows(catalog)
        extra_script = ACCORDION_JS
    else:
        rows = render_flat_rows(directory, catalog)
        extra_script = ""

    desc_html = ""
    if folder_desc:
        desc_html = f'    <p class="folder-desc">{html.escape(folder_desc)}</p>\n'

    body = (
        f"    <h1>{html.escape(title)}</h1>\n"
        '    <div class="accent" aria-hidden="true"></div>\n'
        f"{desc_html}"
        "    <table>\n"
        f"{table_header()}\n"
        "        <tbody>\n"
        + "\n".join(rows)
        + "\n        </tbody>\n"
        "    </table>"
    )
    return page_shell(title, body, extra_script)


def validate_catalog(catalog: dict[str, Any]) -> None:
    top = content_top_level_dirs()
    if len(top) > MAX_TOP_LEVEL:
        names = ", ".join(p.name for p in top)
        raise SystemExit(
            f"Found {len(top)} top-level content directories ({names}); "
            f"maximum is {MAX_TOP_LEVEL}."
        )

    missing: list[str] = []
    for directory in [SITE_ROOT, *sorted(p for p in SITE_ROOT.rglob("*") if p.is_dir())]:
        if should_skip(directory) or any(
            part.startswith(".") for part in directory.relative_to(SITE_ROOT).parts
        ):
            continue
        if catalog_node_for(directory, catalog) is None:
            missing.append(listing_path(directory))
    if missing:
        raise SystemExit(
            "Missing catalog.yml entries for:\n  " + "\n  ".join(missing)
        )


def normalize_legacy_key(path: str) -> str:
    return path.strip("/")


def render_404(routes: dict[str, str]) -> str:
    mapping = {
        normalize_legacy_key(key): value.strip("/")
        for key, value in routes.items()
    }
    # Prefer directory keys without trailing slash; also accept trailing slash.
    expanded: dict[str, str] = {}
    for key, value in mapping.items():
        expanded[key] = value
        if not key.endswith((".html", ".css", ".js", ".csv", ".json", ".yml", ".yaml", ".svg", ".png", ".ico")):
            expanded[f"{key}/"] = value if value.endswith("/") or "." in Path(value).name else f"{value}/"
            if not value.endswith("/") and "." not in Path(value).name:
                expanded[key] = f"{value}/"
                expanded[f"{key}/"] = f"{value}/"

    routes_json = json.dumps(expanded, indent=2, sort_keys=True)
    body = f"""    <h1>Page not found</h1>
    <div class="accent" aria-hidden="true"></div>
    <p class="folder-desc">
      This path may have moved. If a known previous location matches, you will be redirected.
      Otherwise return to the <a href="./">reports home</a>.
    </p>
    <script>
const ROUTES = {routes_json};
(function () {{
  const path = location.pathname;
  const parts = path.split("/").filter(Boolean);
  let prefix = "";
  let rest = parts.slice();
  // Strip common GitHub Pages project prefix when present.
  if (parts.length && parts[0] === "zjleblanc.reporting") {{
    prefix = "/zjleblanc.reporting";
    rest = parts.slice(1);
  }}
  const candidates = [];
  if (rest.length) {{
    candidates.push(rest.join("/"));
    if (path.endsWith("/")) {{
      candidates.push(rest.join("/") + "/");
    }}
  }} else {{
    candidates.push("");
  }}
  for (const key of candidates) {{
    if (Object.prototype.hasOwnProperty.call(ROUTES, key)) {{
      const target = ROUTES[key];
      const dest = prefix + "/" + target.replace(/^\\/+/, "");
      location.replace(dest + location.search + location.hash);
      return;
    }}
  }}
}})();
    </script>"""
    return page_shell("Page not found", body)


def validate_legacy_routes(routes: dict[str, str]) -> None:
    missing: list[str] = []
    for old, new in routes.items():
        target = SITE_ROOT / new.strip("/")
        # Directory targets may be written with or without trailing slash semantics.
        if new.endswith("/") or (
            "." not in Path(new.strip("/")).name and target.is_dir()
        ):
            if not target.is_dir():
                missing.append(f"{old} -> {new}")
        elif not target.exists():
            missing.append(f"{old} -> {new}")
    if missing:
        raise SystemExit(
            "legacy-routes.yml targets missing:\n  " + "\n  ".join(missing)
        )


def main() -> None:
    if not CATALOG_PATH.is_file():
        raise SystemExit(f"Missing {CATALOG_PATH.name}")
    catalog = load_yaml(CATALOG_PATH)
    if not isinstance(catalog, dict):
        raise SystemExit("catalog.yml must be a mapping")
    validate_catalog(catalog)

    directories = [SITE_ROOT, *sorted(p for p in SITE_ROOT.rglob("*") if p.is_dir())]
    for directory in directories:
        if any(part.startswith(".") for part in directory.relative_to(SITE_ROOT).parts):
            continue
        (directory / "index.html").write_text(
            render_index(directory, catalog), encoding="utf-8"
        )
        print(f"wrote {directory.relative_to(SITE_ROOT) / 'index.html'}")

    if LEGACY_ROUTES_PATH.is_file():
        routes = load_yaml(LEGACY_ROUTES_PATH) or {}
        if not isinstance(routes, dict):
            raise SystemExit("legacy-routes.yml must be a mapping")
        validate_legacy_routes(routes)
        (SITE_ROOT / "404.html").write_text(render_404(routes), encoding="utf-8")
        print("wrote 404.html")
    else:
        print("skipping 404.html (no legacy-routes.yml)", file=sys.stderr)


if __name__ == "__main__":
    main()
