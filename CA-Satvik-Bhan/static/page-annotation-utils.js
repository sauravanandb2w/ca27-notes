/** Block-relative serialization for page annotations (highlights, anchors, etc.). */
(function (global) {
  var BLOCK = "p,li,td,th,h2,h3,h4,dd,figcaption";

  function root() {
    return document.getElementById("content-root");
  }

  function blocks() {
    var r = root();
    if (!r) return [];
    return Array.prototype.filter.call(r.querySelectorAll(BLOCK), function (b) {
      return !b.closest(".user-note,#note-index,.toc");
    });
  }

  function textNodes(b) {
    var w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        return n.parentElement && n.parentElement.closest(".user-note")
          ? NodeFilter.FILTER_REJECT
          : NodeFilter.FILTER_ACCEPT;
      },
    });
    var a = [],
      n;
    while ((n = w.nextNode())) a.push(n);
    return a;
  }

  function fullText(b) {
    return textNodes(b)
      .map(function (n) {
        return n.data;
      })
      .join("");
  }

  function offsetIn(b, c, o) {
    var r = document.createRange();
    r.setStart(b, 0);
    r.setEnd(c, o);
    var tot = 0,
      tn = textNodes(b);
    for (var i = 0; i < tn.length; i++) {
      var t = tn[i];
      if (r.comparePoint(t, t.length) <= 0) {
        tot += t.length;
        continue;
      }
      if (r.comparePoint(t, 0) > 0) break;
      if (t === c) tot += o;
      break;
    }
    return tot;
  }

  function wrapText(b, s, e, tag, className) {
    var pos = 0,
      tn = textNodes(b);
    tn.forEach(function (t) {
      var len = t.length,
        a = Math.max(s - pos, 0),
        z = Math.min(e - pos, len);
      pos += len;
      if (z <= a) return;
      var mid = t;
      if (a > 0) mid = t.splitText(a);
      if (z - a < mid.length) mid.splitText(z - a);
      var el = document.createElement(tag);
      if (className) el.className = className;
      mid.parentNode.insertBefore(el, mid);
      el.appendChild(mid);
    });
  }

  function wrapAnchor(b, s, e, id, title) {
    var pos = 0,
      tn = textNodes(b);
    tn.forEach(function (t) {
      var len = t.length,
        a = Math.max(s - pos, 0),
        z = Math.min(e - pos, len);
      pos += len;
      if (z <= a) return;
      var mid = t;
      if (a > 0) mid = t.splitText(a);
      if (z - a < mid.length) mid.splitText(z - a);
      var sp = document.createElement("span");
      sp.className = "note-anchor";
      sp.setAttribute("data-nid", id);
      sp.title = title;
      mid.parentNode.insertBefore(sp, mid);
      sp.appendChild(mid);
    });
  }

  function rangeForEl(el, b) {
    var r = document.createRange();
    try {
      r.selectNodeContents(el);
    } catch (e) {
      return null;
    }
    var s = offsetIn(b, r.startContainer, r.startOffset);
    var e = offsetIn(b, r.endContainer, r.endOffset);
    var t = el.textContent;
    if (e <= s || !t) return null;
    return { s: s, e: e, t: t };
  }

  function storageKey() {
    var slug = (document.body.getAttribute("data-class-slug") || "").replace(/\//g, "__");
    if (slug) return "ca27-pageAnnotations:" + slug;
    return "ca27-pageAnnotations:" + location.pathname;
  }

  function collectMarks(selector, type) {
    var r = root();
    if (!r) return [];
    var out = [],
      bl = blocks();
    r.querySelectorAll(selector).forEach(function (el) {
      if (el.closest(".anchored-note")) return;
      var b = el.closest(BLOCK);
      if (!b || !r.contains(b)) return;
      var bi = bl.indexOf(b);
      if (bi < 0) return;
      var rng = rangeForEl(el, b);
      if (!rng) return;
      out.push({ type: type, bi: bi, s: rng.s, e: rng.e, t: rng.t });
    });
    return out;
  }

  function collectBoxNotes() {
    var r = root();
    if (!r) return [];
    var bl = blocks(),
      out = [];
    r.querySelectorAll(".user-note:not(.anchored-note)").forEach(function (d) {
      var prev = d.previousElementSibling;
      var afterBi = -1;
      while (prev) {
        if (bl.indexOf(prev) >= 0) {
          afterBi = bl.indexOf(prev);
          break;
        }
        prev = prev.previousElementSibling;
      }
      if (afterBi < 0) {
        var p = d.parentElement;
        if (p && p !== r) {
          var sib = p.previousElementSibling;
          if (sib && bl.indexOf(sib) >= 0) afterBi = bl.indexOf(sib);
        }
      }
      var body = d.querySelector(".note-body");
      out.push({
        id: d.getAttribute("data-note-id") || d.id || "b" + out.length,
        afterBi: afterBi,
        body: body ? body.textContent : "",
      });
    });
    return out;
  }

  function collectAnchored() {
    var r = root();
    if (!r) return [];
    return Array.prototype.map.call(r.querySelectorAll(".anchored-note"), function (d) {
      return {
        id: d.getAttribute("data-nid"),
        b: +d.getAttribute("data-b"),
        s: +d.getAttribute("data-s"),
        e: +d.getAttribute("data-e"),
        t: d.getAttribute("data-t"),
        n: d.querySelector(".note-body").textContent,
      };
    });
  }

  function collectSpacingChecks() {
    var r = root();
    if (!r) return [];
    var out = [];
    r.querySelectorAll('.spacing-tracker input[type="checkbox"]').forEach(function (cb, i) {
      var id = cb.id || cb.getAttribute("data-spacing-id");
      if (!id) id = "spacing-" + i;
      out.push({ id: id, checked: !!cb.checked });
    });
    return out;
  }

  function collectPageAnnotations() {
    return {
      version: 1,
      updatedAt: Date.now(),
      highlights: collectMarks("mark.user-highlight", "highlight"),
      underlines: collectMarks("u.user-underline", "underline"),
      boxNotes: collectBoxNotes(),
      anchored: collectAnchored(),
      spacingChecks: collectSpacingChecks(),
    };
  }

  function unwrapHighlights() {
    var r = root();
    if (!r) return;
    r.querySelectorAll("mark.user-highlight").forEach(function (m) {
      var parent = m.parentNode;
      while (m.firstChild) parent.insertBefore(m.firstChild, m);
      parent.removeChild(m);
    });
    r.querySelectorAll("u.user-underline").forEach(function (u) {
      var parent = u.parentNode;
      while (u.firstChild) parent.insertBefore(u.firstChild, u);
      parent.removeChild(u);
    });
  }

  function unwrapAnchors(id) {
    var r = root();
    if (!r) return;
    var sel = id
      ? '.note-anchor[data-nid="' + id.replace(/"/g, "") + '"]'
      : ".note-anchor";
    r.querySelectorAll(sel).forEach(function (sp) {
      var p = sp.parentNode;
      while (sp.firstChild) p.insertBefore(sp.firstChild, sp);
      p.removeChild(sp);
      p.normalize();
    });
  }

  function stripUserAnnotations() {
    var r = root();
    if (!r) return;
    r.querySelectorAll(".user-note").forEach(function (n) {
      n.remove();
    });
    unwrapAnchors();
    unwrapHighlights();
    r.querySelectorAll('.spacing-tracker input[type="checkbox"]').forEach(function (cb) {
      cb.checked = false;
      cb.removeAttribute("checked");
    });
  }

  function applySpacingChecks(list) {
    if (!list || !list.length) return;
    var r = root();
    if (!r) return;
    list.forEach(function (item, i) {
      var cb = null;
      if (item.id) {
        try {
          cb = r.querySelector("#" + CSS.escape(item.id));
        } catch (e) {
          cb = r.querySelector("#" + item.id.replace(/[^a-zA-Z0-9_-]/g, ""));
        }
      }
      if (!cb) cb = r.querySelectorAll('.spacing-tracker input[type="checkbox"]')[i];
      if (!cb) return;
      cb.checked = !!item.checked;
      if (cb.checked) cb.setAttribute("checked", "checked");
      else cb.removeAttribute("checked");
    });
  }

  function applyPageAnnotations(data, opts) {
    opts = opts || {};
    if (!data || data.version !== 1) return;
    var r = root();
    if (!r) return;
    if (!opts.merge) stripUserAnnotations();
    var bl = blocks();

    (data.highlights || []).forEach(function (m) {
      var b = bl[m.bi];
      if (!b) return;
      var full = fullText(b),
        s = m.s,
        e = m.e;
      if (full.slice(s, e) !== m.t) {
        var k = full.indexOf(m.t);
        if (k < 0) return;
        s = k;
        e = k + m.t.length;
      }
      wrapText(b, s, e, "mark", "user-highlight");
    });

    (data.underlines || []).forEach(function (m) {
      var b = bl[m.bi];
      if (!b) return;
      var full = fullText(b),
        s = m.s,
        e = m.e;
      if (full.slice(s, e) !== m.t) {
        var k = full.indexOf(m.t);
        if (k < 0) return;
        s = k;
        e = k + m.t.length;
      }
      wrapText(b, s, e, "u", "user-underline");
    });

    (data.boxNotes || []).forEach(function (it) {
      if (r.querySelector('.user-note[data-note-id="' + it.id + '"]')) return;
      var noteDiv = document.createElement("div");
      noteDiv.className = "user-note";
      noteDiv.setAttribute("data-note-id", it.id);
      noteDiv.innerHTML =
        '<span class="note-label">Your note</span>' +
        '<button class="del-note" title="Remove note">&times;</button>' +
        '<span class="note-body"></span>';
      noteDiv.querySelector(".note-body").textContent = it.body || "";
      var b = bl[it.afterBi];
      if (b && b.parentNode) b.parentNode.insertBefore(noteDiv, b.nextSibling);
      else r.appendChild(noteDiv);
    });

    var seen = {};
  (opts.merge ? r.querySelectorAll(".anchored-note") : []).forEach(function (d) {
      seen[d.getAttribute("data-nid")] = 1;
    });
    (data.anchored || []).forEach(function (it) {
      if (seen[it.id] || r.querySelector('.anchored-note[data-nid="' + it.id + '"]')) return;
      var b = bl[it.b];
      if (!b) return;
      var full = fullText(b),
        s = it.s,
        e = it.e;
      if (full.slice(s, e) !== it.t) {
        var k = full.indexOf(it.t);
        if (k < 0) return;
        s = k;
        e = k + it.t.length;
      }
      wrapAnchor(b, s, e, it.id, it.n);
      if (global.__ca27AnchoredPlaceNote) {
        global.__ca27AnchoredPlaceNote(b, it, s, e);
      }
    });

    applySpacingChecks(data.spacingChecks);
    global.dispatchEvent(
      new CustomEvent("ca27-page-annotations-applied", { detail: data })
    );
  }

  function persistLocal() {
    try {
      localStorage.setItem(storageKey(), JSON.stringify(collectPageAnnotations()));
    } catch (e) {}
  }

  function loadLocal() {
    try {
      var raw = localStorage.getItem(storageKey());
      if (!raw) return null;
      return JSON.parse(raw);
    } catch (e) {
      return null;
    }
  }

  function notifyChange(source) {
    persistLocal();
    global.dispatchEvent(
      new CustomEvent("ca27-page-annotations-change", { detail: { source: source || "user" } })
    );
  }

  global.__ca27DeferLocalAnnotBoot = true;

  global.CA27PageAnnotations = {
    BLOCK: BLOCK,
    root: root,
    blocks: blocks,
    textNodes: textNodes,
    fullText: fullText,
    offsetIn: offsetIn,
    wrapText: wrapText,
    wrapAnchor: wrapAnchor,
    storageKey: storageKey,
    collectPageAnnotations: collectPageAnnotations,
    applyPageAnnotations: applyPageAnnotations,
    stripUserAnnotations: stripUserAnnotations,
    persistLocal: persistLocal,
    loadLocal: loadLocal,
    notifyChange: notifyChange,
  };
})(window);