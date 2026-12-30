#!/usr/bin/env python3
"""Patch inline page-edit toolbar: hard export as my-notes-<slug>.html (not master notes.html)."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDITOR_JS = (ROOT / "CA-Satvik-Bhan/tools/build/script_check_0.js").read_text(encoding="utf-8")

TOOLBAR_STATUS_OLD = (
    'Not connected to file — click Save once to connect'
)
TOOLBAR_STATUS_NEW = (
    "Page edits stay in this browser — Export my edits saves a git-friendly overlay file"
)
BTN_OLD = '<button class="save-btn" id="btn-save">Save</button>'
BTN_NEW = (
    '<button class="save-btn" id="btn-save" '
    'title="Hard save: download overlay HTML for git (not notes.html). Cloud +Text/+Quiz syncs separately.">'
    "Export my edits</button>"
)
ANCH_HELP_OLD = "use Save (toolbar) to write into the file"
ANCH_HELP_NEW = "use <strong>Export my edits</strong> (toolbar) to save an overlay HTML file for git"
FALLBACK_SNIP_OLD = "overwrite this file manually after editing"
FALLBACK_SNIP_NEW = "download via Export my edits, or Save Page As with a new name (my-notes-*.html)"

INDEX_SAVE_BAR_STATUS_OLD = '<span id="save-status">Not connected to file — click Save once to connect</span>'
INDEX_SAVE_BAR_STATUS_NEW = (
    '<span id="save-status">Tracker edits stay in this browser — export overlay for git</span>'
)
INDEX_BTN_OLD = '<button id="btn-save">Save</button>'
INDEX_BTN_NEW = (
    '<button id="btn-save" title="Export tracker checkbox state as my-notes-ca27-index.html (not index.html)">'
    "Export my edits</button>"
)

EDITOR_MARK = "(function() {\n  var mode = null;"
ANCH_MARK = "<!--ANCH-JS-->"


def patch_notes_editor(html: str) -> str:
    if EDITOR_MARK not in html:
        return html
    start = html.index("<script>\n" + EDITOR_MARK)
    if ANCH_MARK in html:
        end = html.index(ANCH_MARK)
    else:
        end = html.index("</script>", start) + len("</script>")
    new_block = "<script>\n" + EDITOR_JS.strip() + "\n</script>\n"
    html = html[:start] + new_block + html[end:]
    html = html.replace(TOOLBAR_STATUS_OLD, TOOLBAR_STATUS_NEW)
    html = html.replace(BTN_OLD, BTN_NEW)
    html = html.replace(ANCH_HELP_OLD, ANCH_HELP_NEW)
    if FALLBACK_SNIP_OLD in html:
        html = html.replace(FALLBACK_SNIP_OLD, FALLBACK_SNIP_NEW)
    return html


INDEX_EXPORT_JS = r"""
  // Hard export: local overlay for git. (No Firestore on this page.)
  var fileHandle = null;
  var fsaSupported = 'showSaveFilePicker' in window;
  var MASTER_PAGE_NAMES = { 'notes.html': 1, 'index.html': 1, 'one-pager.html': 1 };
  var statusText = document.getElementById('save-status');
  var btnSave = document.getElementById('btn-save');
  var fallbackHelp = document.getElementById('fallback-help');

  function exportBasename() {
    return 'my-notes-ca27-index.html';
  }

  function isMasterHtmlFilename(name) {
    if (!name) return false;
    var base = String(name).split(/[/\\]/).pop().toLowerCase();
    return !!MASTER_PAGE_NAMES[base];
  }

  function buildExportHtml() {
    return '<!DOCTYPE html>\n' + document.documentElement.cloneNode(true).outerHTML;
  }

  function downloadExport() {
    var name = exportBasename();
    var blob = new Blob([buildExportHtml()], { type: 'text/html;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url; a.download = name; a.rel = 'noopener';
    document.body.appendChild(a); a.click(); a.remove();
    URL.revokeObjectURL(url);
    return name;
  }

  async function writeToFile() {
    var writable = await fileHandle.createWritable();
    await writable.write(buildExportHtml());
    await writable.close();
  }

  btnSave.addEventListener('click', async function() {
    var suggested = exportBasename();
    statusText.textContent = 'Exporting…';
    statusText.style.color = '#57606a';
    if (!fsaSupported) {
      var dl = downloadExport();
      statusText.textContent = 'Downloaded ' + dl;
      statusText.style.color = '#3b6d11';
      return;
    }
    try {
      if (!fileHandle) {
        fileHandle = await window.showSaveFilePicker({
          suggestedName: suggested,
          types: [{ description: 'Personal tracker overlay (HTML)', accept: { 'text/html': ['.html'] } }]
        });
        if (isMasterHtmlFilename(fileHandle.name)) {
          alert('Use ' + suggested + ', not index.html.');
          fileHandle = null;
          statusText.textContent = 'Pick ' + suggested + ' — not index.html';
          statusText.style.color = '#993c1d';
          return;
        }
      }
      var perm = await fileHandle.queryPermission({ mode: 'readwrite' });
      if (perm !== 'granted') perm = await fileHandle.requestPermission({ mode: 'readwrite' });
      if (perm !== 'granted') {
        statusText.textContent = 'Permission denied — click Export my edits to retry';
        statusText.style.color = '#993c1d';
        fileHandle = null;
        return;
      }
      await writeToFile();
      statusText.textContent = 'Exported to ' + (fileHandle.name || suggested);
      statusText.style.color = '#3b6d11';
    } catch (err) {
      if (err.name === 'AbortError') {
        statusText.textContent = 'Export cancelled';
        statusText.style.color = '#57606a';
      } else {
        statusText.textContent = 'Export failed — downloaded copy instead';
        statusText.style.color = '#993c1d';
        fileHandle = null;
        try { downloadExport(); } catch (e2) {}
      }
    }
  });
"""


def patch_index(html: str) -> str:
    html = html.replace(INDEX_SAVE_BAR_STATUS_OLD, INDEX_SAVE_BAR_STATUS_NEW)
    html = html.replace(INDEX_BTN_OLD, INDEX_BTN_NEW)
    pat = re.compile(
        r"  var fileHandle = null;\s*"
        r"var fsaSupported = 'showSaveFilePicker' in window;\s*"
        r"var THIS_FILENAME = 'index\.html';[\s\S]*?"
        r"  \}\);\s*"
        r"\}\)\(\);",
        re.M,
    )
    replacement = INDEX_EXPORT_JS.strip() + "\n})();"
    if not pat.search(html):
        return html
    return pat.sub(replacement, html, count=1)


def main() -> int:
    paths = list(ROOT.glob("**/notes.html"))
    paths += [ROOT / "data-points.html", ROOT / "gs-datapoints.html"]
    paths.append(ROOT / "index.html")
    patched = 0
    for path in sorted(set(paths)):
        if not path.is_file():
            continue
        html = path.read_text(encoding="utf-8")
        if "THIS_FILENAME" not in html and EDITOR_MARK not in html:
            continue
        if path.name == "index.html" and path.parent == ROOT:
            new_html = patch_index(html)
        else:
            new_html = patch_notes_editor(html)
        if new_html != html:
            path.write_text(new_html, encoding="utf-8")
            patched += 1
            print("patched", path.relative_to(ROOT))
    print("done patched=%d" % patched)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())