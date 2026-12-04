#!/usr/bin/env python3
"""Generate Red Hat-styled knowledge-base indexes under site/."""

from __future__ import annotations

import html
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import yaml

SITE_ROOT = Path(__file__).resolve().parent
CATALOG_PATH = SITE_ROOT / "catalog.yml"
LEGACY_ROUTES_PATH = SITE_ROOT / "legacy-routes.yml"
MAX_TOP_LEVEL = 5
VISIBLE_FILE_SUFFIXES = frozenset({".html", ".json"})
SKIP_NAMES = frozenset(
    {
        "generate_index.py",
        "preview.py",
        "README.md",
        "CHANGELOG.md",
        "catalog.yml",
        "legacy-routes.yml",
        "404.html",
        "index.html",
    }
)

THEME_BOOT_JS = """\
(function () {
  try {
    var saved = localStorage.getItem("reports-theme");
    if (saved === "light" || saved === "dark" || saved === "system") {
      document.documentElement.setAttribute("data-theme", saved);
    } else {
      document.documentElement.setAttribute("data-theme", "system");
    }
  } catch (e) {
    document.documentElement.setAttribute("data-theme", "system");
  }
})();
"""

CSS = """\
:root, [data-theme="light"] {
  color-scheme: light;
  --page-bg: #ffffff;
  --sidebar-bg: #f2f2f2;
  --card-bg: #ffffff;
  --text: #151515;
  --muted: #4d4d4d;
  --border: #e0e0e0;
  --hover: #f2f2f2;
  --active: #daf2f2;
  --accent: #ee0000;
  --accent-teal: #37a3a3;
  --accent-purple: #5e40be;
  --link: #0066cc;
  --badge-html-bg: #daf2f2;
  --badge-html-fg: #004d4d;
  --badge-json-bg: #ece6ff;
  --badge-json-fg: #3d2785;
  --input-bg: #ffffff;
  --shadow: 0 1px 2px rgba(21, 21, 21, 0.08);
}
[data-theme="dark"] {
  color-scheme: dark;
  --page-bg: #151515;
  --sidebar-bg: #212427;
  --card-bg: #212427;
  --text: #e0e0e0;
  --muted: #b8bbbe;
  --border: #6a6e73;
  --hover: #2a2e33;
  --active: #003333;
  --accent: #ee0000;
  --accent-teal: #63bdbd;
  --accent-purple: #b6a6e9;
  --link: #73bcf7;
  --badge-html-bg: #003333;
  --badge-html-fg: #b9e5e5;
  --badge-json-bg: #1b0d33;
  --badge-json-fg: #d0c5f4;
  --input-bg: #151515;
  --shadow: 0 1px 2px rgba(0, 0, 0, 0.35);
}
@media (prefers-color-scheme: dark) {
  [data-theme="system"] {
    color-scheme: dark;
    --page-bg: #151515;
    --sidebar-bg: #212427;
    --card-bg: #212427;
    --text: #e0e0e0;
    --muted: #b8bbbe;
    --border: #6a6e73;
    --hover: #2a2e33;
    --active: #003333;
    --accent: #ee0000;
    --accent-teal: #63bdbd;
    --accent-purple: #b6a6e9;
    --link: #73bcf7;
    --badge-html-bg: #003333;
    --badge-html-fg: #b9e5e5;
    --badge-json-bg: #1b0d33;
    --badge-json-fg: #d0c5f4;
    --input-bg: #151515;
    --shadow: 0 1px 2px rgba(0, 0, 0, 0.35);
  }
}
@media (prefers-color-scheme: light) {
  [data-theme="system"] {
    color-scheme: light;
  }
}
* { box-sizing: border-box; }
html, body { height: 100%; }
body {
  margin: 0;
  background: var(--page-bg);
  color: var(--text);
  font-family: "Red Hat Text", "Helvetica Neue", Arial, sans-serif;
  font-size: 1rem;
  line-height: 1.5;
}
a {
  color: var(--link);
  text-decoration: none;
}
a:hover { text-decoration: underline; }
.shell {
  display: grid;
  grid-template-columns: 18rem minmax(0, 1fr);
  min-height: 100vh;
}
.sidebar {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.25rem 1rem;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--border);
  min-height: 100vh;
}
.brand {
  font-family: "Red Hat Display", "Helvetica Neue", Arial, sans-serif;
  font-size: 1.125rem;
  font-weight: 700;
}
.brand-accent {
  display: block;
  width: 2rem;
  height: 0.2rem;
  margin-top: 0.4rem;
  background: var(--accent);
}
.search {
  width: 100%;
  padding: 0.55rem 0.75rem;
  border: 1px solid var(--border);
  border-radius: 0.375rem;
  background: var(--input-bg);
  color: var(--text);
  font: inherit;
}
.search:focus {
  outline: 2px solid var(--link);
  outline-offset: 1px;
}
.tree {
  flex: 1;
  overflow: auto;
  margin: 0;
  padding: 0;
  list-style: none;
}
.tree ul {
  margin: 0;
  padding: 0 0 0 0.85rem;
  list-style: none;
}
.tree-item {
  margin: 0.1rem 0;
}
.tree-row {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  width: 100%;
  padding: 0.3rem 0.4rem;
  border-radius: 0.375rem;
  color: var(--text);
  text-decoration: none;
  border: 0;
  background: transparent;
  font: inherit;
  text-align: left;
  cursor: pointer;
}
.tree-row:hover {
  background: var(--hover);
  text-decoration: none;
}
.tree-row.is-selected {
  background: var(--active);
  font-weight: 700;
}
.tree-row.is-file {
  color: var(--link);
  padding-left: 1.65rem;
}
.chevron {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.1rem;
  height: 1.1rem;
  flex: 0 0 auto;
  color: var(--muted);
  font-size: 0.7rem;
}
.tree-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tree-empty {
  margin: 0.5rem 0.4rem;
  color: var(--muted);
  font-size: 0.875rem;
}
.theme-control {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.25rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border);
}
.theme-control button {
  padding: 0.4rem 0.25rem;
  border: 1px solid var(--border);
  border-radius: 0.375rem;
  background: var(--input-bg);
  color: var(--text);
  font: inherit;
  font-size: 0.75rem;
  cursor: pointer;
}
.theme-control button[aria-pressed="true"] {
  border-color: var(--link);
  background: var(--active);
  font-weight: 700;
}
.main {
  padding: 1.75rem 2rem 3rem;
  min-width: 0;
}
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1rem;
}
.menu-toggle {
  display: none;
  padding: 0.4rem 0.7rem;
  border: 1px solid var(--border);
  border-radius: 0.375rem;
  background: var(--card-bg);
  color: var(--text);
  font: inherit;
  cursor: pointer;
}
.breadcrumb {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  align-items: center;
  margin: 0 0 0.75rem;
  color: var(--muted);
  font-size: 0.875rem;
}
.breadcrumb a {
  color: var(--link);
}
.breadcrumb span.sep { color: var(--muted); }
.page-title {
  margin: 0 0 0.5rem;
  font-family: "Red Hat Display", "Helvetica Neue", Arial, sans-serif;
  font-size: 2rem;
  font-weight: 700;
  line-height: 1.2;
}
.accent-row {
  display: flex;
  gap: 0.35rem;
  align-items: center;
  margin: 0 0 1rem;
}
.accent {
  width: 3rem;
  height: 0.25rem;
  background: var(--accent);
  border: 0;
}
.accent-secondary {
  width: 0.75rem;
  height: 0.25rem;
  background: var(--accent-teal);
}
.accent-secondary.purple {
  background: var(--accent-purple);
}
.folder-desc {
  margin: 0 0 1.75rem;
  max-width: 48rem;
  color: var(--muted);
}
.section-title {
  margin: 0 0 0.75rem;
  font-family: "Red Hat Display", "Helvetica Neue", Arial, sans-serif;
  font-size: 1rem;
  font-weight: 700;
}
.folder-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr));
  gap: 0.75rem;
  margin: 0 0 2rem;
}
.folder-card {
  display: block;
  padding: 1rem;
  border: 1px solid var(--border);
  border-top: 3px solid var(--accent-teal);
  border-radius: 0.5rem;
  background: var(--card-bg);
  box-shadow: var(--shadow);
  color: inherit;
  text-decoration: none;
}
.folder-card:hover {
  border-color: var(--accent-purple);
  border-top-color: var(--accent-purple);
  text-decoration: none;
}
.folder-card-name {
  display: block;
  margin-bottom: 0.35rem;
  font-family: "Red Hat Display", "Helvetica Neue", Arial, sans-serif;
  font-weight: 700;
}
.folder-card-desc {
  display: block;
  margin-bottom: 0.5rem;
  color: var(--muted);
  font-size: 0.875rem;
}
.folder-card-meta {
  color: var(--muted);
  font-size: 0.8125rem;
  font-family: "Red Hat Mono", ui-monospace, monospace;
}
.files-table {
  width: 100%;
  border-collapse: collapse;
}
.files-table th, .files-table td {
  text-align: left;
  padding: 0.625rem 0.75rem;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
.files-table th {
  font-family: "Red Hat Display", "Helvetica Neue", Arial, sans-serif;
  font-weight: 700;
  font-size: 0.875rem;
}
.files-table tbody tr {
  border-left: 3px solid transparent;
}
.files-table tbody tr:hover {
  background: var(--hover);
  border-left-color: var(--accent-purple);
}
.files-table tbody tr.has-meta {
  border-left-color: var(--accent-teal);
}
.files-table tbody tr.has-meta:hover {
  border-left-color: var(--accent-purple);
}
.col-name { width: 46%; }
.col-type { width: 12%; }
.col-size, .col-date {
  width: 21%;
  color: var(--muted);
  font-family: "Red Hat Mono", ui-monospace, monospace;
  font-size: 0.875rem;
  white-space: nowrap;
}
.file-title {
  display: block;
  font-weight: 700;
}
.file-desc {
  display: block;
  margin-top: 0.2rem;
  color: var(--muted);
  font-size: 0.875rem;
}
.file-filename {
  display: block;
  margin-top: 0.15rem;
  color: var(--muted);
  font-family: "Red Hat Mono", ui-monospace, monospace;
  font-size: 0.75rem;
}
.badge {
  display: inline-block;
  padding: 0.15rem 0.45rem;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}
.badge-html {
  background: var(--badge-html-bg);
  color: var(--badge-html-fg);
}
.badge-json {
  background: var(--badge-json-bg);
  color: var(--badge-json-fg);
}
.empty-note {
  margin: 0 0 1.5rem;
  color: var(--muted);
}
.simple-page {
  padding: 3rem 4rem;
  max-width: 48rem;
}
.not-found-status {
  margin: 0 0 1.25rem;
  max-width: 40rem;
  color: var(--muted);
}
.not-found-status strong {
  color: var(--text);
  font-variant-numeric: tabular-nums;
}
.route-map {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.65rem 0.85rem;
  margin: 0 0 1.5rem;
  padding: 0.85rem 1rem;
  border: 1px solid var(--border);
  border-left: 3px solid var(--accent-teal);
  border-radius: 0.5rem;
  background: var(--card-bg);
  box-shadow: var(--shadow);
  font-family: "Red Hat Mono", ui-monospace, monospace;
  font-size: 0.875rem;
}
.route-map .route-from,
.route-map .route-to {
  word-break: break-all;
}
.route-map .route-to {
  color: var(--link);
  font-weight: 700;
}
.route-map .route-arrow {
  color: var(--accent);
  font-weight: 700;
}
.ansible-run {
  margin: 0 0 1.75rem;
  padding: 1rem 1.1rem;
  max-width: 36rem;
  border: 1px solid var(--border);
  border-radius: 0.5rem;
  background: var(--sidebar-bg);
  font-family: "Red Hat Mono", ui-monospace, monospace;
  font-size: 0.8125rem;
  line-height: 1.55;
  color: var(--muted);
  overflow: hidden;
}
.ansible-run[hidden],
.route-map[hidden],
.not-found-fallback[hidden] {
  display: none;
}
.ansible-run .play-header {
  color: var(--text);
  font-weight: 700;
  margin-bottom: 0.55rem;
}
.ansible-run .task-line {
  display: flex;
  gap: 0.5rem;
  align-items: baseline;
}
.ansible-run .task-label {
  color: var(--accent-teal);
  font-weight: 700;
  flex: 0 0 auto;
}
.ansible-run .ok-line {
  color: var(--accent-teal);
}
.ansible-run .host-pulse {
  display: inline-block;
  width: 0.55rem;
  height: 0.55rem;
  margin-right: 0.35rem;
  border-radius: 50%;
  background: var(--accent);
  animation: ansible-pulse 1s ease-in-out infinite;
  vertical-align: middle;
}
.ansible-run .spinner {
  display: inline-block;
  min-width: 1.25rem;
  color: var(--accent);
  font-weight: 700;
}
.ansible-run.is-done .spinner {
  color: var(--accent-teal);
}
.ansible-run.is-done .host-pulse {
  background: var(--accent-teal);
  animation: none;
}
.ansible-run.is-miss .spinner {
  color: var(--accent);
}
.ansible-run.is-miss .host-pulse {
  animation: none;
  background: var(--accent);
}
.not-found-fallback {
  margin: 0;
  color: var(--muted);
}
@keyframes ansible-pulse {
  0%, 100% { opacity: 0.35; transform: scale(0.85); }
  50% { opacity: 1; transform: scale(1.15); }
}
@media (max-width: 52rem) {
  .shell { grid-template-columns: 1fr; }
  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: min(18rem, 88vw);
    z-index: 20;
    transform: translateX(-105%);
    transition: transform 0.2s ease;
    box-shadow: var(--shadow);
  }
  .sidebar.is-open { transform: translateX(0); }
  .menu-toggle { display: inline-flex; }
  .main { padding: 1.25rem; }
  .col-size, .col-date { display: none; }
  .simple-page { padding: 1.5rem; }
}
"""

DASHBOARD_JS = r"""
(function () {
  var THEME_KEY = "reports-theme";
  var tree = window.REPORTS_TREE;
  var currentPath = window.REPORTS_CURRENT_PATH || "";
  var siteBase = window.REPORTS_SITE_BASE || "./";
  var siteRootPath = captureSiteRootPath();

  var sidebar = document.getElementById("sidebar");
  var treeRoot = document.getElementById("tree-root");
  var searchInput = document.getElementById("sidebar-search");
  var main = document.getElementById("main-panel");
  var menuToggle = document.getElementById("menu-toggle");
  var themeButtons = document.querySelectorAll("[data-theme-choice]");

  function captureSiteRootPath() {
    var path = location.pathname;
    if (path.endsWith("/index.html")) {
      path = path.slice(0, -10);
    }
    if (currentPath) {
      var needle = "/" + currentPath;
      var idx = path.lastIndexOf(needle);
      if (idx !== -1) {
        path = path.slice(0, idx + 1);
      }
    } else if (!path.endsWith("/")) {
      path = path.replace(/\/[^/]*$/, "/");
    }
    if (!path.endsWith("/")) {
      path += "/";
    }
    return path;
  }

  function folderHref(path) {
    if (!path) {
      return siteRootPath;
    }
    return siteRootPath + path + "/";
  }

  function fileHref(path) {
    return siteRootPath + path;
  }

  function relativeHref(path, isDir) {
    if (!path) {
      return siteBase;
    }
    return siteBase + path + (isDir ? "/" : "");
  }

  function findNode(path) {
    if (!path) {
      return tree;
    }
    var parts = path.split("/");
    var node = tree;
    for (var i = 0; i < parts.length; i++) {
      if (!node || !node.children) {
        return null;
      }
      var match = null;
      for (var j = 0; j < node.children.length; j++) {
        if (node.children[j].name === parts[i]) {
          match = node.children[j];
          break;
        }
      }
      if (!match) {
        return null;
      }
      node = match;
    }
    return node;
  }

  function resolveNode(path) {
    var node = findNode(path);
    if (node) {
      return node;
    }
    return {
      name: path ? path.split("/").pop() : "Reports",
      type: "dir",
      path: path || "",
      description: "",
      children: [],
    };
  }

  function childFolders(node) {
    return (node.children || []).filter(function (child) {
      return child.type === "dir";
    });
  }

  function childFiles(node) {
    return (node.children || []).filter(function (child) {
      return child.type !== "dir";
    });
  }

  function countDescendantFiles(node) {
    var total = childFiles(node).length;
    childFolders(node).forEach(function (folder) {
      total += countDescendantFiles(folder);
    });
    return total;
  }

  function normalize(text) {
    return String(text || "")
      .toLowerCase()
      .replace(/[._\-+@/]+/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function tokenize(text) {
    var cleaned = normalize(text);
    return cleaned ? cleaned.split(" ") : [];
  }

  function subsequenceMatch(needle, haystack) {
    var ni = 0;
    for (var i = 0; i < haystack.length && ni < needle.length; i++) {
      if (haystack.charAt(i) === needle.charAt(ni)) {
        ni++;
      }
    }
    return ni === needle.length;
  }

  function editDistance(a, b) {
    if (Math.abs(a.length - b.length) > 2) {
      return 99;
    }
    var prev = [];
    var i;
    var j;
    for (j = 0; j <= b.length; j++) {
      prev[j] = j;
    }
    for (i = 1; i <= a.length; i++) {
      var cur = [i];
      for (j = 1; j <= b.length; j++) {
        var cost = a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1;
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
      }
      prev = cur;
    }
    return prev[b.length];
  }

  function wordMatches(word, fields) {
    if (!word) {
      return true;
    }
    var tokens = [];
    var i;
    for (i = 0; i < fields.length; i++) {
      var field = normalize(fields[i]);
      if (!field) {
        continue;
      }
      if (field.indexOf(word) !== -1) {
        return true;
      }
      var parts = field.split(" ");
      for (var j = 0; j < parts.length; j++) {
        tokens.push(parts[j]);
      }
    }
    for (i = 0; i < tokens.length; i++) {
      if (word.length >= 3 && subsequenceMatch(word, tokens[i])) {
        return true;
      }
    }
    var maxEdits = word.length >= 8 ? 2 : word.length >= 4 ? 1 : 0;
    if (!maxEdits) {
      return false;
    }
    for (i = 0; i < tokens.length; i++) {
      if (editDistance(word, tokens[i]) <= maxEdits) {
        return true;
      }
    }
    return false;
  }

  function queryMatches(queryWords, fields) {
    for (var i = 0; i < queryWords.length; i++) {
      if (!wordMatches(queryWords[i], fields)) {
        return false;
      }
    }
    return true;
  }

  function folderFields(node) {
    return [node.name || "Reports", node.description || ""];
  }

  function fileFields(fileNode, parentNode) {
    return [
      fileNode.name || "",
      fileNode.title || "",
      fileNode.description || "",
      parentNode.name || "",
      parentNode.description || "",
    ];
  }

  function setTheme(choice) {
    var value = choice === "light" || choice === "dark" ? choice : "system";
    document.documentElement.setAttribute("data-theme", value);
    try {
      localStorage.setItem(THEME_KEY, value);
    } catch (e) {}
    themeButtons.forEach(function (button) {
      button.setAttribute(
        "aria-pressed",
        button.getAttribute("data-theme-choice") === value ? "true" : "false"
      );
    });
  }

  function initTheme() {
    var saved = "system";
    try {
      saved = localStorage.getItem(THEME_KEY) || "system";
    } catch (e) {}
    setTheme(saved);
    themeButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        setTheme(button.getAttribute("data-theme-choice"));
      });
    });
  }

  function titleFor(path) {
    return path ? "Index of /" + path + "/" : "Index of /";
  }

  function renderBreadcrumb(path) {
    var parts = path ? path.split("/") : [];
    var html = '<nav class="breadcrumb" aria-label="Breadcrumb">';
    html +=
      '<a href="' +
      folderHref("") +
      '" data-folder-path="">Reports</a>';
    var accum = [];
    for (var i = 0; i < parts.length; i++) {
      accum.push(parts[i]);
      var crumbPath = accum.join("/");
      html += '<span class="sep" aria-hidden="true">/</span>';
      if (i === parts.length - 1) {
        html += "<span>" + escapeHtml(parts[i]) + "</span>";
      } else {
        html +=
          '<a href="' +
          folderHref(crumbPath) +
          '" data-folder-path="' +
          escapeAttr(crumbPath) +
          '">' +
          escapeHtml(parts[i]) +
          "</a>";
      }
    }
    html += "</nav>";
    return html;
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function escapeAttr(value) {
    return escapeHtml(value).replace(/'/g, "&#39;");
  }

  function displayFileName(name) {
    return name.replace(/\.(html|json)$/i, "");
  }

  function renderMain(path) {
    var node = resolveNode(path);
    var folders = childFolders(node);
    var files = childFiles(node);
    var title = path ? path.split("/").pop() : "Reports";
    var html = renderBreadcrumb(path);
    html += "<h1 class=\"page-title\">" + escapeHtml(title) + "</h1>";
    html +=
      '<div class="accent-row" aria-hidden="true"><div class="accent"></div><div class="accent-secondary"></div><div class="accent-secondary purple"></div></div>';
    if (node.description) {
      html +=
        '<p class="folder-desc">' + escapeHtml(node.description) + "</p>";
    }
    if (folders.length) {
      html += '<h2 class="section-title">Folders</h2><div class="folder-grid">';
      folders.forEach(function (folder) {
        var fileCount = countDescendantFiles(folder);
        var folderCount = childFolders(folder).length;
        var meta =
          fileCount +
          (fileCount === 1 ? " file" : " files") +
          " · " +
          folderCount +
          (folderCount === 1 ? " folder" : " folders");
        html +=
          '<a class="folder-card" href="' +
          folderHref(folder.path) +
          '" data-folder-path="' +
          escapeAttr(folder.path) +
          '">';
        html +=
          '<span class="folder-card-name">' +
          escapeHtml(folder.name) +
          "</span>";
        if (folder.description) {
          html +=
            '<span class="folder-card-desc">' +
            escapeHtml(folder.description) +
            "</span>";
        }
        html +=
          '<span class="folder-card-meta">' + escapeHtml(meta) + "</span></a>";
      });
      html += "</div>";
    }
    html += '<h2 class="section-title">Files</h2>';
    if (!files.length) {
      html += '<p class="empty-note">No HTML or JSON files in this folder.</p>';
    } else {
      html +=
        '<table class="files-table"><thead><tr>' +
        '<th class="col-name">Name</th>' +
        '<th class="col-type">Type</th>' +
        '<th class="col-size">Size</th>' +
        '<th class="col-date">Modified</th>' +
        "</tr></thead><tbody>";
      files.forEach(function (file) {
        var kind = file.type === "json" ? "JSON" : "HTML";
        var badge = file.type === "json" ? "badge-json" : "badge-html";
        var label = file.title || displayFileName(file.name);
        var hasMeta = !!(file.title || file.description);
        html +=
          '<tr class="' +
          (hasMeta ? "has-meta" : "") +
          '"><td class="col-name"><a href="' +
          fileHref(file.path) +
          '"><span class="file-title">' +
          escapeHtml(label) +
          "</span></a>";
        if (file.description) {
          html +=
            '<span class="file-desc">' +
            escapeHtml(file.description) +
            "</span>";
        }
        if (file.title) {
          html +=
            '<span class="file-filename">' +
            escapeHtml(file.name) +
            "</span>";
        }
        html += "</td>";
        html +=
          '<td class="col-type"><span class="badge ' +
          badge +
          '">' +
          kind +
          "</span></td>";
        html +=
          '<td class="col-size">' +
          escapeHtml(file.size || "") +
          "</td>";
        html +=
          '<td class="col-date">' +
          escapeHtml(file.mtime || "") +
          "</td></tr>";
      });
      html += "</tbody></table>";
    }
    main.innerHTML = html;
    document.title = titleFor(path);
  }

  function ancestorsOf(path) {
    if (!path) {
      return {};
    }
    var parts = path.split("/");
    var map = {};
    var accum = [];
    for (var i = 0; i < parts.length; i++) {
      accum.push(parts[i]);
      map[accum.join("/")] = true;
    }
    return map;
  }

  function collectSearchHits(queryWords) {
    var folderHits = {};
    var fileHits = {};

    function walk(node, parent) {
      if (node.type === "dir") {
        if (queryMatches(queryWords, folderFields(node))) {
          folderHits[node.path || ""] = true;
        }
        (node.children || []).forEach(function (child) {
          walk(child, node);
        });
        return;
      }
      if (queryMatches(queryWords, fileFields(node, parent || tree))) {
        fileHits[node.path] = true;
        if (parent) {
          folderHits[parent.path || ""] = true;
        }
      }
    }

    walk(tree, null);
    Object.keys(fileHits).forEach(function (filePath) {
      var parentPath = filePath.split("/").slice(0, -1).join("/");
      var parts = parentPath ? parentPath.split("/") : [];
      var accum = [];
      for (var i = 0; i < parts.length; i++) {
        accum.push(parts[i]);
        folderHits[accum.join("/")] = true;
      }
      folderHits[""] = true;
    });
    Object.keys(folderHits).forEach(function (folderPath) {
      var parts = folderPath ? folderPath.split("/") : [];
      var accum = [];
      for (var i = 0; i < parts.length - 1; i++) {
        accum.push(parts[i]);
        folderHits[accum.join("/")] = true;
      }
      folderHits[""] = true;
    });
    return { folders: folderHits, files: fileHits };
  }

  function renderTree(query) {
    var queryWords = tokenize(query);
    var searching = queryWords.length > 0;
    var hits = searching ? collectSearchHits(queryWords) : null;
    var highlightPath = findNode(currentPath) ? currentPath : "";
    var openPaths = ancestorsOf(highlightPath);
    openPaths[highlightPath || ""] = true;

    function shouldShowFolder(node) {
      if (!searching) {
        return true;
      }
      return !!hits.folders[node.path || ""];
    }

    function filesUnder(node) {
      if (!searching) {
        return [];
      }
      return childFiles(node).filter(function (file) {
        return !!hits.files[file.path];
      });
    }

    function renderFolder(node, depth) {
      if (!shouldShowFolder(node)) {
        return "";
      }
      var path = node.path || "";
      var folders = childFolders(node).filter(shouldShowFolder);
      var files = filesUnder(node);
      var hasChildren = folders.length > 0 || files.length > 0;
      var expanded =
        searching ||
        !!openPaths[path] ||
        folders.some(function (folder) {
          return openPaths[folder.path];
        });
      var selected = path === highlightPath;
      var label = path ? node.name : "Reports";
      var html = '<li class="tree-item">';
      html +=
        '<a class="tree-row' +
        (selected ? " is-selected" : "") +
        '" href="' +
        folderHref(path) +
        '" data-folder-path="' +
        escapeAttr(path) +
        '">';
      html +=
        '<span class="chevron" aria-hidden="true">' +
        (hasChildren ? (expanded ? "▾" : "▸") : "·") +
        "</span>";
      html +=
        '<span class="tree-label">' + escapeHtml(label) + "</span></a>";
      if (hasChildren && expanded) {
        html += "<ul>";
        folders.forEach(function (folder) {
          html += renderFolder(folder, depth + 1);
        });
        files.forEach(function (file) {
          html +=
            '<li class="tree-item"><a class="tree-row is-file" href="' +
            fileHref(file.path) +
            '"><span class="tree-label">' +
            escapeHtml(displayFileName(file.name)) +
            "</span></a></li>";
        });
        html += "</ul>";
      }
      html += "</li>";
      return html;
    }

    var body = "";
    childFolders(tree).forEach(function (folder) {
      body += renderFolder(folder, 0);
    });
    if (searching) {
      var rootFiles = filesUnder(tree);
      rootFiles.forEach(function (file) {
        body +=
          '<li class="tree-item"><a class="tree-row is-file" href="' +
          fileHref(file.path) +
          '"><span class="tree-label">' +
          escapeHtml(displayFileName(file.name)) +
          "</span></a></li>";
      });
      if (!body) {
        body = '<li class="tree-empty">No matches</li>';
      }
    }
    treeRoot.innerHTML = body;
  }

  function selectFolder(path, push) {
    currentPath = path || "";
    renderMain(currentPath);
    renderTree(searchInput.value || "");
    if (push) {
      history.pushState({ path: currentPath }, "", folderHref(currentPath));
    }
    if (sidebar) {
      sidebar.classList.remove("is-open");
    }
  }

  function onClick(event) {
    var target = event.target.closest("[data-folder-path]");
    if (!target) {
      return;
    }
    event.preventDefault();
    selectFolder(target.getAttribute("data-folder-path") || "", true);
  }

  document.addEventListener("click", onClick);
  window.addEventListener("popstate", function (event) {
    var path =
      event.state && typeof event.state.path === "string"
        ? event.state.path
        : currentPathFromLocation();
    selectFolder(path, false);
  });

  function currentPathFromLocation() {
    var path = location.pathname;
    if (path.indexOf(siteRootPath) === 0) {
      path = path.slice(siteRootPath.length);
    }
    path = path.replace(/\/index\.html$/, "").replace(/\/$/, "");
    return path;
  }

  if (searchInput) {
    searchInput.addEventListener("input", function () {
      renderTree(searchInput.value || "");
    });
  }
  if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", function () {
      sidebar.classList.toggle("is-open");
    });
  }

  initTheme();
  history.replaceState({ path: currentPath }, "", folderHref(currentPath));
  renderMain(currentPath);
  renderTree("");
})();
"""


def load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def listing_path(directory: Path) -> str:
    rel = directory.relative_to(SITE_ROOT)
    if rel == Path("."):
        return "/"
    return f"/{rel.as_posix()}/"


def site_path(directory: Path) -> str:
    rel = directory.relative_to(SITE_ROOT)
    if rel == Path("."):
        return ""
    return rel.as_posix()


def site_base_href(directory: Path) -> str:
    depth = len(directory.relative_to(SITE_ROOT).parts)
    if depth == 0:
        return "./"
    return "../" * depth


def should_skip(path: Path) -> bool:
    return (
        path.name in SKIP_NAMES
        or path.name.startswith(".")
        or path.name == "__pycache__"
    )


def is_visible_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in VISIBLE_FILE_SUFFIXES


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


class _HeadMetaParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.description = ""
        self._in_title = False
        self._title_parts: list[str] = []
        self._done = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._done:
            return
        attr_map = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "title":
            self._in_title = True
            self._title_parts = []
            return
        if tag.lower() != "meta" or self.description:
            return
        name = (attr_map.get("name") or attr_map.get("property") or "").lower()
        if name in {"description", "og:description"}:
            self.description = attr_map.get("content", "").strip()

    def handle_endtag(self, tag: str) -> None:
        lower = tag.lower()
        if lower == "title" and self._in_title:
            self._in_title = False
            if not self.title:
                self.title = "".join(self._title_parts).strip()
        elif lower == "head":
            self._done = True

    def handle_data(self, data: str) -> None:
        if self._in_title and not self._done:
            self._title_parts.append(data)


def read_html_meta(path: Path) -> tuple[str, str]:
    """Return (title, description) from an HTML file's head tags."""
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "", ""
    head_match = re.search(r"<head\b[^>]*>(.*?)</head>", raw, flags=re.I | re.S)
    chunk = head_match.group(0) if head_match else raw[:65536]
    parser = _HeadMetaParser()
    try:
        parser.feed(chunk)
        parser.close()
    except Exception:
        return "", ""
    return parser.title, parser.description


def file_tree_entry(path: Path) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "name": path.name,
        "type": path.suffix.lower().lstrip("."),
        "path": site_path(path),
        "size": format_size(directory_size(path)),
        "mtime": format_mtime(path),
    }
    if path.suffix.lower() == ".html":
        title, description = read_html_meta(path)
        if title:
            entry["title"] = title
        if description:
            entry["description"] = description
    return entry


def build_tree_node(directory: Path, catalog: dict[str, Any]) -> dict[str, Any] | None:
    children: list[dict[str, Any]] = []
    entries = sorted(
        (child for child in directory.iterdir() if not should_skip(child)),
        key=lambda p: (not p.is_dir(), p.name.lower()),
    )
    for child in entries:
        if child.is_dir():
            nested = build_tree_node(child, catalog)
            if nested is not None:
                children.append(nested)
        elif is_visible_file(child):
            children.append(file_tree_entry(child))

    if directory != SITE_ROOT and not children:
        return None

    node = catalog_node_for(directory, catalog) or {}
    return {
        "name": directory.name if directory != SITE_ROOT else "",
        "type": "dir",
        "path": site_path(directory),
        "description": str(node.get("description") or ""),
        "size": format_size(directory_size(directory)),
        "mtime": format_mtime(directory),
        "children": children,
    }


def child_folders(node: dict[str, Any]) -> list[dict[str, Any]]:
    return [child for child in node.get("children") or [] if child.get("type") == "dir"]


def child_files(node: dict[str, Any]) -> list[dict[str, Any]]:
    return [child for child in node.get("children") or [] if child.get("type") != "dir"]


def count_descendant_files(node: dict[str, Any]) -> int:
    total = len(child_files(node))
    for folder in child_folders(node):
        total += count_descendant_files(folder)
    return total


def find_node(tree: dict[str, Any], path: str) -> dict[str, Any] | None:
    if not path:
        return tree
    node: dict[str, Any] | None = tree
    for part in path.split("/"):
        if not node:
            return None
        match = None
        for child in node.get("children") or []:
            if child.get("name") == part:
                match = child
                break
        node = match
    return node


def display_file_name(name: str) -> str:
    lower = name.lower()
    if lower.endswith(".html"):
        return name[:-5]
    if lower.endswith(".json"):
        return name[:-5]
    return name


def render_ssr_main(node: dict[str, Any], path: str, site_base: str) -> str:
    folders = child_folders(node)
    files = child_files(node)
    title = path.split("/")[-1] if path else "Reports"
    parts = path.split("/") if path else []
    crumbs = [
        f'<a href="{html.escape(site_base, quote=True)}" data-folder-path="">Reports</a>'
    ]
    accum: list[str] = []
    for index, part in enumerate(parts):
        accum.append(part)
        crumb_path = "/".join(accum)
        crumbs.append('<span class="sep" aria-hidden="true">/</span>')
        if index == len(parts) - 1:
            crumbs.append(f"<span>{html.escape(part)}</span>")
        else:
            href = html.escape(site_base + crumb_path + "/", quote=True)
            crumbs.append(
                f'<a href="{href}" data-folder-path="{html.escape(crumb_path, quote=True)}">'
                f"{html.escape(part)}</a>"
            )

    sections: list[str] = [
        f'        <nav class="breadcrumb" aria-label="Breadcrumb">{"".join(crumbs)}</nav>',
        f'        <h1 class="page-title">{html.escape(title)}</h1>',
        '        <div class="accent-row" aria-hidden="true">'
        '<div class="accent"></div>'
        '<div class="accent-secondary"></div>'
        '<div class="accent-secondary purple"></div></div>',
    ]
    if node.get("description"):
        sections.append(
            f'        <p class="folder-desc">{html.escape(str(node["description"]))}</p>'
        )

    if folders:
        cards: list[str] = []
        for folder in folders:
            file_count = count_descendant_files(folder)
            folder_count = len(child_folders(folder))
            meta = (
                f"{file_count} {'file' if file_count == 1 else 'files'} · "
                f"{folder_count} {'folder' if folder_count == 1 else 'folders'}"
            )
            href = html.escape(site_base + folder["path"] + "/", quote=True)
            desc = ""
            if folder.get("description"):
                desc = (
                    f'<span class="folder-card-desc">'
                    f"{html.escape(str(folder['description']))}</span>"
                )
            cards.append(
                f'          <a class="folder-card" href="{href}" '
                f'data-folder-path="{html.escape(folder["path"], quote=True)}">'
                f'<span class="folder-card-name">{html.escape(folder["name"])}</span>'
                f"{desc}"
                f'<span class="folder-card-meta">{html.escape(meta)}</span></a>'
            )
        sections.append('        <h2 class="section-title">Folders</h2>')
        sections.append('        <div class="folder-grid">')
        sections.extend(cards)
        sections.append("        </div>")

    sections.append('        <h2 class="section-title">Files</h2>')
    if not files:
        sections.append(
            '        <p class="empty-note">No HTML or JSON files in this folder.</p>'
        )
    else:
        rows: list[str] = []
        for file_node in files:
            kind = "JSON" if file_node.get("type") == "json" else "HTML"
            badge = "badge-json" if kind == "JSON" else "badge-html"
            href = html.escape(site_base + file_node["path"], quote=True)
            label = str(file_node.get("title") or display_file_name(file_node["name"]))
            has_meta = bool(file_node.get("title") or file_node.get("description"))
            name_cell = (
                f'<a href="{href}"><span class="file-title">'
                f"{html.escape(label)}</span></a>"
            )
            if file_node.get("description"):
                name_cell += (
                    f'<span class="file-desc">'
                    f"{html.escape(str(file_node['description']))}</span>"
                )
            if file_node.get("title"):
                name_cell += (
                    f'<span class="file-filename">'
                    f"{html.escape(file_node['name'])}</span>"
                )
            row_class = ' class="has-meta"' if has_meta else ""
            rows.append(
                f"            <tr{row_class}>\n"
                f'              <td class="col-name">{name_cell}</td>\n'
                f'              <td class="col-type"><span class="badge {badge}">'
                f"{kind}</span></td>\n"
                f'              <td class="col-size">'
                f"{html.escape(str(file_node.get('size') or ''))}</td>\n"
                f'              <td class="col-date">'
                f"{html.escape(str(file_node.get('mtime') or ''))}</td>\n"
                "            </tr>"
            )
        sections.append('        <table class="files-table">')
        sections.append(
            "          <thead><tr>"
            '<th class="col-name">Name</th>'
            '<th class="col-type">Type</th>'
            '<th class="col-size">Size</th>'
            '<th class="col-date">Modified</th>'
            "</tr></thead>"
        )
        sections.append("          <tbody>")
        sections.extend(rows)
        sections.append("          </tbody>")
        sections.append("        </table>")

    return "\n".join(sections)


def render_ssr_tree(tree: dict[str, Any], current_path: str, site_base: str) -> str:
    open_paths = set()
    if current_path:
        parts = current_path.split("/")
        for index in range(len(parts)):
            open_paths.add("/".join(parts[: index + 1]))
    open_paths.add(current_path)

    items: list[str] = []

    def render_folder(node: dict[str, Any]) -> None:
        path = str(node.get("path") or "")
        folders = child_folders(node)
        selected = " is-selected" if path == current_path else ""
        expanded = path in open_paths or any(
            folder["path"] in open_paths for folder in folders
        )
        has_children = bool(folders)
        chevron = "▾" if expanded and has_children else "▸" if has_children else "·"
        label = node["name"] if path else "Reports"
        href = html.escape(site_base + (path + "/" if path else ""), quote=True)
        items.append('          <li class="tree-item">')
        items.append(
            f'            <a class="tree-row{selected}" href="{href}" '
            f'data-folder-path="{html.escape(path, quote=True)}">'
            f'<span class="chevron" aria-hidden="true">{chevron}</span>'
            f'<span class="tree-label">{html.escape(label)}</span></a>'
        )
        if folders and expanded:
            items.append("            <ul>")
            nested_start = len(items)
            for folder in folders:
                before = len(items)
                render_folder(folder)
                if len(items) == before:
                    continue
            # Close only if nested content was added; always close since folders exist.
            if len(items) >= nested_start:
                items.append("            </ul>")
        items.append("          </li>")

    for folder in child_folders(tree):
        render_folder(folder)
    return "\n".join(items)


def page_shell(
    title: str,
    body: str,
    *,
    description: str = "",
    extra_head: str = "",
    extra_script: str = "",
    body_class: str = "",
) -> str:
    script_block = ""
    if extra_script:
        script_block = f"\n    <script>\n{extra_script}\n    </script>"
    class_attr = f' class="{html.escape(body_class)}"' if body_class else ""
    meta_description = (
        description.strip()
        or "Browse example Ansible reports from the zjleblanc.reporting gallery."
    )
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="system">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)}</title>
    <meta name="description" content="{html.escape(meta_description, quote=True)}">
    <script>
{THEME_BOOT_JS}
    </script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Red+Hat+Display:wght@700&family=Red+Hat+Mono&family=Red+Hat+Text:wght@400;700&display=swap" rel="stylesheet">
    <style>
{CSS}
    </style>
{extra_head}</head>
<body{class_attr}>
{body}
{script_block}
</body>
</html>
"""


def empty_folder_node(directory: Path, catalog: dict[str, Any]) -> dict[str, Any]:
    node = catalog_node_for(directory, catalog) or {}
    return {
        "name": directory.name if directory != SITE_ROOT else "",
        "type": "dir",
        "path": site_path(directory),
        "description": str(node.get("description") or ""),
        "size": format_size(directory_size(directory)),
        "mtime": format_mtime(directory),
        "children": [],
    }


def render_index(
    directory: Path, catalog: dict[str, Any], tree: dict[str, Any]
) -> str:
    path = site_path(directory)
    site_base = site_base_href(directory)
    node = find_node(tree, path) or empty_folder_node(directory, catalog)
    title = f"Index of {listing_path(directory)}"
    description = str(node.get("description") or "")
    selected_path = path if find_node(tree, path) is not None else ""
    tree_html = render_ssr_tree(tree, selected_path, site_base)
    main_html = render_ssr_main(node, path, site_base)
    tree_json = json.dumps(tree, separators=(",", ":"), ensure_ascii=True)
    # Keep the real directory path for URL math even when it is hidden from the tree.
    current_json = json.dumps(path, ensure_ascii=True)
    base_json = json.dumps(site_base, ensure_ascii=True)

    body = f"""    <div class="shell">
      <aside class="sidebar" id="sidebar">
        <div class="brand">Reports<div class="brand-accent" aria-hidden="true"></div></div>
        <label class="visually-hidden" for="sidebar-search" style="position:absolute;left:-10000px;">Search</label>
        <input class="search" id="sidebar-search" type="search" placeholder="Search reports" autocomplete="off">
        <ul class="tree" id="tree-root">
{tree_html}
        </ul>
        <div class="theme-control" role="group" aria-label="Color theme">
          <button type="button" data-theme-choice="light" aria-pressed="false">Light</button>
          <button type="button" data-theme-choice="dark" aria-pressed="false">Dark</button>
          <button type="button" data-theme-choice="system" aria-pressed="true">System</button>
        </div>
      </aside>
      <div class="main">
        <div class="topbar">
          <button type="button" class="menu-toggle" id="menu-toggle" aria-controls="sidebar">Menu</button>
        </div>
        <div id="main-panel">
{main_html}
        </div>
      </div>
    </div>"""

    boot = (
        f"window.REPORTS_TREE = {tree_json};\n"
        f"window.REPORTS_CURRENT_PATH = {current_json};\n"
        f"window.REPORTS_SITE_BASE = {base_json};\n"
        f"{DASHBOARD_JS}"
    )
    return page_shell(title, body, description=description, extra_script=boot)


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
    expanded: dict[str, str] = {}
    for key, value in mapping.items():
        expanded[key] = value
        if not key.endswith(
            (".html", ".css", ".js", ".csv", ".json", ".yml", ".yaml", ".svg", ".png", ".ico")
        ):
            expanded[f"{key}/"] = (
                value
                if value.endswith("/") or "." in Path(value).name
                else f"{value}/"
            )
            if not value.endswith("/") and "." not in Path(value).name:
                expanded[key] = f"{value}/"
                expanded[f"{key}/"] = f"{value}/"

    routes_json = json.dumps(expanded, indent=2, sort_keys=True)
    body = f"""    <div class="simple-page">
      <h1 class="page-title" id="not-found-title">Checking report location</h1>
      <div class="accent-row" aria-hidden="true"><div class="accent"></div><div class="accent-secondary"></div><div class="accent-secondary purple"></div></div>
      <p class="not-found-status" id="not-found-status" aria-live="polite">
        Checking for new report location... you will be taken there in <strong id="countdown">3</strong> seconds
      </p>
      <div class="route-map" id="route-map" hidden>
        <span class="route-from" id="route-from"></span>
        <span class="route-arrow" aria-hidden="true">→</span>
        <span class="route-to" id="route-to"></span>
      </div>
      <div class="ansible-run" id="ansible-run">
        <div class="play-header">PLAY [Locate moved report] *****</div>
        <div class="task-line"><span class="task-label">TASK</span> [Resolve legacy path] ***</div>
        <div class="ok-line"><span class="host-pulse" aria-hidden="true"></span><span class="spinner" id="ansible-spinner">|</span> : [reports]</div>
        <div class="task-line" id="ansible-task-2"><span class="task-label">TASK</span> [Follow redirect] ***</div>
        <div class="ok-line" id="ansible-result-2"><span class="host-pulse" aria-hidden="true"></span>waiting...</div>
      </div>
      <p class="not-found-fallback" id="not-found-fallback" hidden>
        No matching report location was found for this path.
        <a id="dashboard-link" href="/">Return to dashboard</a>
      </p>
    </div>
    <script>
const ROUTES = {routes_json};
(function () {{
  var COUNTDOWN_SECONDS = 3;
  var SPINNER_FRAMES = ["|", "/", "-", "\\\\"];
  var path = location.pathname;
  var parts = path.split("/").filter(Boolean);
  var prefix = "";
  var rest = parts.slice();
  if (parts.length && parts[0] === "zjleblanc.reporting") {{
    prefix = "/zjleblanc.reporting";
    rest = parts.slice(1);
  }}
  var homeHref = (prefix || "") + "/";
  var dashboardLink = document.getElementById("dashboard-link");
  if (dashboardLink) {{
    dashboardLink.setAttribute("href", homeHref);
  }}

  var candidates = [];
  if (rest.length) {{
    candidates.push(rest.join("/"));
    if (path.endsWith("/")) {{
      candidates.push(rest.join("/") + "/");
    }}
  }} else {{
    candidates.push("");
  }}

  var matchedKey = null;
  var matchedTarget = null;
  for (var i = 0; i < candidates.length; i++) {{
    var key = candidates[i];
    if (Object.prototype.hasOwnProperty.call(ROUTES, key)) {{
      matchedKey = key;
      matchedTarget = ROUTES[key];
      break;
    }}
  }}

  var titleEl = document.getElementById("not-found-title");
  var statusEl = document.getElementById("not-found-status");
  var countdownEl = document.getElementById("countdown");
  var routeMap = document.getElementById("route-map");
  var routeFrom = document.getElementById("route-from");
  var routeTo = document.getElementById("route-to");
  var ansibleRun = document.getElementById("ansible-run");
  var spinnerEl = document.getElementById("ansible-spinner");
  var result2 = document.getElementById("ansible-result-2");
  var fallbackEl = document.getElementById("not-found-fallback");
  var frame = 0;
  var spinnerTimer = window.setInterval(function () {{
    frame = (frame + 1) % SPINNER_FRAMES.length;
    if (spinnerEl && !ansibleRun.classList.contains("is-done") && !ansibleRun.classList.contains("is-miss")) {{
      spinnerEl.textContent = SPINNER_FRAMES[frame];
    }}
  }}, 120);

  function stopSpinner() {{
    window.clearInterval(spinnerTimer);
  }}

  if (matchedTarget) {{
    var dest = prefix + "/" + matchedTarget.replace(/^\\/+/, "");
    var displayFrom = matchedKey || rest.join("/") || "/";
    var displayTo = matchedTarget.replace(/^\\/+/, "");
    if (routeFrom) {{ routeFrom.textContent = displayFrom; }}
    if (routeTo) {{ routeTo.textContent = displayTo; }}
    if (routeMap) {{ routeMap.hidden = false; }}
    if (result2) {{
      result2.innerHTML = '<span class="host-pulse" aria-hidden="true"></span>ok: [reports] => {{"changed": true, "path": "' + displayTo.replace(/"/g, '\\\\"') + '"}}';
    }}

    var remaining = COUNTDOWN_SECONDS;
    function renderCountdown() {{
      var unit = remaining === 1 ? "second" : "seconds";
      if (statusEl) {{
        statusEl.innerHTML = "Checking for new report location... you will be taken there in <strong id=\\"countdown\\">" + remaining + "</strong> " + unit;
        countdownEl = document.getElementById("countdown");
      }}
    }}
    renderCountdown();

    var tick = window.setInterval(function () {{
      remaining -= 1;
      if (remaining <= 0) {{
        window.clearInterval(tick);
        stopSpinner();
        if (ansibleRun) {{ ansibleRun.classList.add("is-done"); }}
        if (spinnerEl) {{ spinnerEl.textContent = "ok"; }}
        location.replace(dest + location.search + location.hash);
        return;
      }}
      renderCountdown();
    }}, 1000);
    return;
  }}

  if (titleEl) {{ titleEl.textContent = "Page not found"; }}
  if (statusEl) {{
    statusEl.textContent = "Checking for new report location... no match found.";
  }}
  if (ansibleRun) {{
    ansibleRun.classList.add("is-miss");
  }}
  if (spinnerEl) {{ spinnerEl.textContent = "!!"; }}
  if (result2) {{
    result2.innerHTML = '<span class="host-pulse" aria-hidden="true"></span>fatal: [reports]: FAILED! => {{"msg": "legacy path not mapped"}}';
  }}
  stopSpinner();
  if (fallbackEl) {{ fallbackEl.hidden = false; }}
}})();
    </script>"""
    return page_shell(
        "Page not found",
        body,
        description=(
            "This reports path was not found. Known legacy URLs redirect after a short "
            "countdown; otherwise return to the gallery dashboard."
        ),
    )


def validate_legacy_routes(routes: dict[str, str]) -> None:
    missing: list[str] = []
    for old, new in routes.items():
        target = SITE_ROOT / new.strip("/")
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

    tree = build_tree_node(SITE_ROOT, catalog)
    if tree is None:
        raise SystemExit("Failed to build site tree")

    directories = [SITE_ROOT, *sorted(p for p in SITE_ROOT.rglob("*") if p.is_dir())]
    for directory in directories:
        if any(part.startswith(".") for part in directory.relative_to(SITE_ROOT).parts):
            continue
        (directory / "index.html").write_text(
            render_index(directory, catalog, tree), encoding="utf-8"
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
