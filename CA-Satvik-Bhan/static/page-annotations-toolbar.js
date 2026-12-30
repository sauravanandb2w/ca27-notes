(function () {
  var mode = null;
  var noteCounter = 0;

  var btnHighlight = document.getElementById("btn-highlight");
  var btnUnderline = document.getElementById("btn-underline");
  var btnNote = document.getElementById("btn-note");
  var btnClear = document.getElementById("btn-clear");
  var btnSave = document.getElementById("btn-save");
  var statusText = document.getElementById("status-text");
  var contentRoot = document.getElementById("content-root");
  var noteBox = document.getElementById("note-input-box");
  var noteText = document.getElementById("note-text");
  var pendingNoteTarget = null;

  if (!contentRoot || !btnHighlight) return;

  function setMode(newMode) {
    mode = mode === newMode ? null : newMode;
    btnHighlight.classList.toggle("active", mode === "highlight");
    btnUnderline.classList.toggle("active", mode === "underline");
    btnNote.classList.toggle("active", mode === "note");
  }

  btnHighlight.addEventListener("click", function () {
    setMode("highlight");
  });
  btnUnderline.addEventListener("click", function () {
    setMode("underline");
  });
  btnNote.addEventListener("click", function () {
    setMode("note");
  });

  function cloudHint() {
    return window.__ca27AnnotCloudEnabled
      ? " (sign in to sync across devices)"
      : " (saved in this browser)";
  }

  function markDirty() {
    if (window.__ca27AnnotApplying) return;
    if (statusText) {
      if (window.__ca27AnnotCloudEnabled) {
        statusText.textContent = "Annotations pending sync…";
        statusText.style.color = "#57606a";
      } else {
        statusText.textContent = "Saved in this browser" + cloudHint();
        statusText.style.color = "#0f766e";
      }
    }
    if (window.CA27PageAnnotations) window.CA27PageAnnotations.notifyChange("toolbar");
  }

  window.__ca27ToolbarMarkSynced = function (msg) {
    if (!statusText) return;
    statusText.textContent = msg || "Annotations synced";
    statusText.style.color = "#0f766e";
  };

  document.addEventListener("mouseup", function () {
    if (mode !== "highlight" && mode !== "underline") return;
    var sel = window.getSelection();
    if (!sel || sel.isCollapsed || sel.rangeCount === 0) return;
    var range = sel.getRangeAt(0);
    if (!contentRoot.contains(range.commonAncestorContainer)) return;

    var wrapper = document.createElement(mode === "highlight" ? "mark" : "u");
    wrapper.className = mode === "highlight" ? "user-highlight" : "user-underline";
    try {
      range.surroundContents(wrapper);
    } catch (err) {
      var frag = range.extractContents();
      wrapper.appendChild(frag);
      range.insertNode(wrapper);
    }
    sel.removeAllRanges();
    markDirty();
  });

  contentRoot.addEventListener("click", function (e) {
    if (e.target.closest(".del-note")) {
      e.target.closest(".user-note").remove();
      markDirty();
      return;
    }
    if (mode !== "note") return;
    if (e.target.closest(".user-note")) return;
    pendingNoteTarget = e.target;
    noteBox.style.display = "block";
    var x = Math.min(e.clientX, window.innerWidth - 280);
    var y = Math.min(e.clientY, window.innerHeight - 140);
    noteBox.style.left = x + "px";
    noteBox.style.top = y + "px";
    noteText.value = "";
    noteText.focus();
  });

  document.getElementById("note-cancel").addEventListener("click", function () {
    noteBox.style.display = "none";
    pendingNoteTarget = null;
  });

  document.getElementById("note-add").addEventListener("click", function () {
    var text = noteText.value.trim();
    if (!text || !pendingNoteTarget) {
      noteBox.style.display = "none";
      return;
    }
    noteCounter++;
    var noteDiv = document.createElement("div");
    noteDiv.className = "user-note";
    noteDiv.setAttribute("data-note-id", String(noteCounter));
    noteDiv.innerHTML =
      '<span class="note-label">Your note</span>' +
      '<button class="del-note" title="Remove note">&times;</button>' +
      '<span class="note-body"></span>';
    noteDiv.querySelector(".note-body").textContent = text;

    var target = pendingNoteTarget.closest("li, p, td, div.quote-card, section") || contentRoot;
    target.parentNode.insertBefore(noteDiv, target.nextSibling);

    noteBox.style.display = "none";
    pendingNoteTarget = null;
    markDirty();
    setMode("note");
  });

  if (btnClear) {
    btnClear.addEventListener("click", function () {
      if (!confirm("Remove all your highlights, underlines, and notes on this page?")) return;
      contentRoot.querySelectorAll(".user-note:not(.anchored-note)").forEach(function (n) {
        n.remove();
      });
      contentRoot.querySelectorAll("mark.user-highlight").forEach(function (m) {
        var parent = m.parentNode;
        while (m.firstChild) parent.insertBefore(m.firstChild, m);
        parent.removeChild(m);
      });
      contentRoot.querySelectorAll("u.user-underline").forEach(function (u) {
        var parent = u.parentNode;
        while (u.firstChild) parent.insertBefore(u.firstChild, u);
        parent.removeChild(u);
      });
      markDirty();
    });
  }

  var fallbackHelp = document.getElementById("fallback-help");
  var fallbackClose = document.getElementById("fallback-close");
  if (fallbackHelp && fallbackClose) {
    fallbackClose.addEventListener("click", function () {
      fallbackHelp.style.display = "none";
    });
  }

  var fileHandle = null;
  var fsaSupported = "showSaveFilePicker" in window;
  var MASTER_PAGE_NAMES = { "notes.html": 1, "index.html": 1, "one-pager.html": 1 };

  function exportBasename() {
    var slug = (document.body.getAttribute("data-class-slug") || "").replace(/\//g, "__");
    if (slug) return "my-notes-" + slug + ".html";
    var parts = location.pathname.split("/").filter(Boolean);
    var folder = parts.length >= 2 ? parts[parts.length - 2] : "";
    if (folder && !/\.html$/i.test(folder)) return "my-notes-" + folder + ".html";
    var page = parts.length ? parts[parts.length - 1].replace(/\.html$/i, "") : "overlay";
    return "my-notes-" + page + ".html";
  }

  function isMasterHtmlFilename(name) {
    if (!name) return false;
    var base = String(name).split(/[/\\]/).pop().toLowerCase();
    return !!MASTER_PAGE_NAMES[base];
  }

  function buildExportHtml() {
    var doc = document.documentElement.cloneNode(true);
    var liveContentRoot = doc.querySelector("#content-root");
    if (liveContentRoot) liveContentRoot.innerHTML = contentRoot.innerHTML;
    return "<!DOCTYPE html>\n" + doc.outerHTML;
  }

  function downloadExport() {
    var name = exportBasename();
    var blob = new Blob([buildExportHtml()], { type: "text/html;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.rel = "noopener";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    return name;
  }

  async function writeToFile() {
    var writable = await fileHandle.createWritable();
    await writable.write(buildExportHtml());
    await writable.close();
  }

  if (btnSave) {
    btnSave.addEventListener("click", async function () {
      var suggested = exportBasename();
      statusText.textContent = "Exporting…";
      statusText.style.color = "#57606a";
      if (!fsaSupported) {
        var dl = downloadExport();
        statusText.textContent =
          "Downloaded " + dl + " (optional git commit — cloud sync is automatic when signed in)";
        statusText.style.color = "#3b6d11";
        return;
      }
      try {
        if (!fileHandle) {
          fileHandle = await window.showSaveFilePicker({
            suggestedName: suggested,
            types: [
              {
                description: "Personal notes overlay (HTML)",
                accept: { "text/html": [".html"] },
              },
            ],
          });
          if (isMasterHtmlFilename(fileHandle.name)) {
            alert(
              "Choose a separate overlay file (suggested: " +
                suggested +
                "), not the master notes.html / index.html."
            );
            fileHandle = null;
            statusText.textContent = "Pick " + suggested + " in the lecture folder — not notes.html";
            statusText.style.color = "#993c1d";
            return;
          }
        }
        var perm = await fileHandle.queryPermission({ mode: "readwrite" });
        if (perm !== "granted") {
          perm = await fileHandle.requestPermission({ mode: "readwrite" });
        }
        if (perm !== "granted") {
          statusText.textContent = "File permission denied — click Export my edits to retry";
          statusText.style.color = "#993c1d";
          fileHandle = null;
          return;
        }
        await writeToFile();
        statusText.textContent = "Exported to " + (fileHandle.name || suggested);
        statusText.style.color = "#3b6d11";
      } catch (err) {
        console.error("EXPORT_ERROR", err.name, err.message, err);
        if (err.name === "AbortError") {
          statusText.textContent = "Export cancelled";
          statusText.style.color = "#57606a";
        } else {
          statusText.textContent = "Export failed: " + err.name + " — try again or use download";
          statusText.style.color = "#993c1d";
          fileHandle = null;
          try {
            downloadExport();
          } catch (e2) {}
        }
      }
    });
  }

  contentRoot.querySelectorAll('.spacing-tracker input[type="checkbox"]').forEach(function (cb) {
    cb.addEventListener("change", function () {
      if (cb.checked) cb.setAttribute("checked", "checked");
      else cb.removeAttribute("checked");
      markDirty();
    });
  });

  contentRoot.querySelectorAll(".user-note[data-note-id]").forEach(function (d) {
    var id = parseInt(d.getAttribute("data-note-id"), 10);
    if (!isNaN(id) && id > noteCounter) noteCounter = id;
  });
})();