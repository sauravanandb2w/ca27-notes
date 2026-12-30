(function () {
  var U = window.CA27PageAnnotations;
  var root = document.getElementById("content-root");
  if (!root || !U) return;

  var BLOCK = U.BLOCK;
  var statusEl = document.getElementById("status-text");

  function dirty() {
    if (window.__ca27AnnotApplying) return;
    if (statusEl && !window.__ca27AnnotCloudEnabled) {
      statusEl.textContent = "Saved in this browser (highlights & anchored notes)";
      statusEl.style.color = "#0f766e";
    }
    U.notifyChange("anchored");
  }

  function blocks() {
    return U.blocks();
  }
  function textNodes(b) {
    return U.textNodes(b);
  }
  function fullText(b) {
    return U.fullText(b);
  }
  function offsetIn(b, c, o) {
    return U.offsetIn(b, c, o);
  }

  function captureSel() {
    var sel = window.getSelection();
    if (!sel || sel.isCollapsed || !sel.rangeCount) return null;
    var r = sel.getRangeAt(0);
    if (!root.contains(r.commonAncestorContainer)) return null;
    var sc = r.startContainer.nodeType === 1 ? r.startContainer : r.startContainer.parentElement;
    if (!sc || sc.closest(".user-note,#note-index,.toolbar,.toc")) return null;
    var b = sc.closest(BLOCK);
    if (!b || !root.contains(b)) return null;
    var bi = blocks().indexOf(b);
    if (bi < 0) return null;
    var end = r.endContainer,
      eo = r.endOffset;
    if (!b.contains(end)) {
      var tn = textNodes(b);
      if (!tn.length) return null;
      end = tn[tn.length - 1];
      eo = end.length;
    }
    var s = offsetIn(b, r.startContainer, r.startOffset),
      e = offsetIn(b, end, eo);
    if (e <= s) return null;
    var t = fullText(b).slice(s, e);
    if (!t.trim()) return null;
    return { bi: bi, s: s, e: e, t: t };
  }

  function wrap(b, s, e, id, note) {
    U.wrapAnchor(b, s, e, id, note);
  }

  function short(t) {
    t = t.replace(/\s+/g, " ").trim();
    return t.length > 70 ? t.slice(0, 67) + "…" : t;
  }

  function makeNote(id, t, note, bi, s, e) {
    var d = document.createElement("div");
    d.className = "user-note anchored-note";
    d.id = "note-" + id;
    d.setAttribute("data-nid", id);
    d.setAttribute("data-b", bi);
    d.setAttribute("data-s", s);
    d.setAttribute("data-e", e);
    d.setAttribute("data-t", t);
    d.innerHTML =
      '<span class="anch-btns"><button class="anch-up" title="Go to the text">↑ text</button><button class="anch-edit" title="Edit note">✎</button><button class="anch-del" title="Delete note">×</button></span><span class="note-label"></span><span class="note-body"></span>';
    d.querySelector(".note-label").textContent = 'Note on “' + short(t) + "”";
    d.querySelector(".note-body").textContent = note;
    return d;
  }

  function place(b, d) {
    if (/^(P|H2|H3|H4|FIGCAPTION)$/.test(b.tagName)) {
      var ref = b.nextSibling;
      while (ref && ref.classList && ref.classList.contains("anchored-note")) ref = ref.nextSibling;
      b.parentNode.insertBefore(d, ref);
    } else b.appendChild(d);
  }

  window.__ca27AnchoredPlaceNote = function (b, it, s, e) {
    place(b, makeNote(it.id, it.t, it.n, it.b, s, e));
  };

  function restore(side, merge) {
    var st = [];
    if (merge) {
      var local = U.loadLocal();
      if (local && local.anchored) st = local.anchored.slice();
    } else {
      try {
        st = JSON.parse(localStorage.getItem("anchnotes:" + location.pathname) || "[]");
      } catch (x) {}
    }
    var seen = {};
    st.forEach(function (i) {
      seen[i.id] = 1;
    });
    (side || []).forEach(function (i) {
      if (!seen[i.id]) st.push(i);
    });
    st.forEach(function (it) {
      if (root.querySelector('.anchored-note[data-nid="' + it.id + '"]')) return;
      var b = blocks()[it.b];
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
      wrap(b, s, e, it.id, it.n);
      place(b, makeNote(it.id, it.t, it.n, it.b, s, e));
    });
  }

  function anchorsOf(id) {
    return root.querySelectorAll('.note-anchor[data-nid="' + id + '"]');
  }
  function flash(els) {
    Array.prototype.forEach.call(els.length !== undefined ? els : [els], function (el) {
      el.classList.remove("anch-flash");
      void el.offsetWidth;
      el.classList.add("anch-flash");
    });
  }
  function jumpNote(id) {
    var n = document.getElementById("note-" + id);
    if (!n) return;
    n.scrollIntoView({ block: "center", behavior: "smooth" });
    flash(n);
  }
  function jumpText(id) {
    var a = anchorsOf(id);
    if (!a.length) return;
    a[0].scrollIntoView({ block: "center", behavior: "smooth" });
    flash(a);
  }
  function unwrap(id) {
    var sel = id ? anchorsOf(id) : root.querySelectorAll(".note-anchor");
    Array.prototype.forEach.call(sel, function (sp) {
      var p = sp.parentNode;
      while (sp.firstChild) p.insertBefore(sp.firstChild, sp);
      p.removeChild(sp);
      p.normalize();
    });
  }

  function buildIndex() {
    var box = document.getElementById("note-index-list");
    if (!box) return;
    var notes = root.querySelectorAll(".anchored-note");
    box.innerHTML = "";
    if (!notes.length) {
      var p = document.createElement("p");
      p.className = "ni-empty";
      p.textContent =
        'No notes yet. Select any text above, click “Add note”. Click the highlighted text any time to jump to its note.';
      box.appendChild(p);
      return;
    }
    Array.prototype.forEach.call(notes, function (d, i) {
      var it = document.createElement("div");
      it.className = "ni-item";
      var a = document.createElement("a");
      a.href = "#";
      a.className = "ni-link";
      a.setAttribute("data-nid", d.getAttribute("data-nid"));
      a.textContent = i + 1 + '. “' + short(d.getAttribute("data-t")) + "”";
      var sp = document.createElement("span");
      sp.className = "ni-note";
      sp.textContent = " — " + d.querySelector(".note-body").textContent;
      it.appendChild(a);
      it.appendChild(sp);
      box.appendChild(it);
    });
  }

  root.addEventListener("click", function (ev) {
    var t = ev.target,
      a;
    if ((a = t.closest(".ni-link"))) {
      ev.preventDefault();
      jumpText(a.getAttribute("data-nid"));
      return;
    }
    if ((a = t.closest(".anch-up"))) {
      jumpText(a.closest(".anchored-note").getAttribute("data-nid"));
      return;
    }
    if ((a = t.closest(".anch-del"))) {
      var d = a.closest(".anchored-note");
      if (!confirm("Delete this note?")) return;
      unwrap(d.getAttribute("data-nid"));
      d.remove();
      buildIndex();
      dirty();
      return;
    }
    if ((a = t.closest(".anch-edit"))) {
      var n = a.closest(".anchored-note"),
        body = n.querySelector(".note-body"),
        v = prompt("Edit note", body.textContent);
      if (v === null || !v.trim()) return;
      body.textContent = v.trim();
      Array.prototype.forEach.call(anchorsOf(n.getAttribute("data-nid")), function (sp) {
        sp.title = v.trim();
      });
      buildIndex();
      dirty();
      return;
    }
    if ((a = t.closest(".note-anchor"))) {
      var s = window.getSelection();
      if (s && !s.isCollapsed) return;
      jumpNote(a.getAttribute("data-nid"));
    }
  });

  var clr = document.getElementById("btn-clear");
  if (clr) {
    clr.addEventListener("click", function () {
      setTimeout(function () {
        if (root.querySelector(".anchored-note")) return;
        var ids = {};
        Array.prototype.forEach.call(root.querySelectorAll(".note-anchor"), function (sp) {
          ids[sp.getAttribute("data-nid")] = 1;
        });
        Object.keys(ids).forEach(unwrap);
        buildIndex();
        dirty();
      }, 60);
    });
  }

  var btn = document.getElementById("anch-btn"),
    pop = document.getElementById("anch-pop");
  if (!btn) {
    btn = document.createElement("button");
    btn.id = "anch-btn";
    btn.type = "button";
    btn.textContent = "📝 Add note";
    document.body.appendChild(btn);
  }
  if (!pop) {
    pop = document.createElement("div");
    pop.id = "anch-pop";
    pop.innerHTML =
      '<div class="ap-quote"></div><textarea placeholder="Type your note…"></textarea><div class="ap-actions"><button type="button" class="ap-cancel">Cancel</button><button type="button" class="ap-add">Add</button></div>';
    document.body.appendChild(pop);
  }
  btn.style.display = "none";
  pop.style.display = "none";
  var cur = null,
    tm = null,
    popOpen = false;

  function update() {
    if (popOpen) return;
    var h = document.getElementById("btn-highlight"),
      u = document.getElementById("btn-underline");
    if (
      (h && h.classList.contains("active")) ||
      (u && u.classList.contains("active"))
    ) {
      btn.style.display = "none";
      return;
    }
    var c = captureSel();
    if (!c) {
      btn.style.display = "none";
      return;
    }
    cur = c;
    var r = window.getSelection().getRangeAt(0).getBoundingClientRect();
    btn.style.left =
      Math.max(8, Math.min(window.scrollX + r.left, window.scrollX + window.innerWidth - 130)) +
      "px";
    btn.style.top = window.scrollY + r.bottom + 6 + "px";
    btn.style.display = "block";
  }

  document.addEventListener("selectionchange", function () {
    clearTimeout(tm);
    tm = setTimeout(update, 180);
  });
  btn.addEventListener("mousedown", function (e) {
    e.preventDefault();
  });
  btn.addEventListener("click", function () {
    if (!cur) return;
    popOpen = true;
    pop.querySelector(".ap-quote").textContent = "“" + short(cur.t) + "”";
    pop.style.left = btn.style.left;
    pop.style.top = btn.style.top;
    pop.style.display = "block";
    btn.style.display = "none";
    var ta = pop.querySelector("textarea");
    ta.value = "";
    setTimeout(function () {
      ta.focus();
    }, 0);
  });

  function closePop() {
    popOpen = false;
    pop.style.display = "none";
    cur = null;
  }
  pop.querySelector(".ap-cancel").addEventListener("click", closePop);
  pop.querySelector(".ap-add").addEventListener("click", function () {
    var v = pop.querySelector("textarea").value.trim();
    if (v && cur) {
      var b = blocks()[cur.bi];
      if (b) {
        var id = "n" + Date.now().toString(36) + Math.random().toString(36).slice(2, 5);
        wrap(b, cur.s, cur.e, id, v);
        place(b, makeNote(id, cur.t, v, cur.bi, cur.s, cur.e));
        buildIndex();
        dirty();
      }
    }
    var s = window.getSelection();
    if (s) s.removeAllRanges();
    closePop();
  });

  window.__ca27AnchoredBuildIndex = buildIndex;

  function bootLocal() {
    var local = U.loadLocal();
    if (local) {
      window.__ca27AnnotApplying = true;
      U.applyPageAnnotations(local, { merge: true });
      window.__ca27AnnotApplying = false;
      buildIndex();
      return;
    }
    fetch("my-notes.json", { cache: "no-store" })
      .then(function (r) {
        return r.ok ? r.json() : [];
      })
      .catch(function () {
        return [];
      })
      .then(function (side) {
        restore(Array.isArray(side) ? side : [], false);
        buildIndex();
      });
  }

  if (window.__ca27DeferLocalAnnotBoot) {
    window.__ca27RunLocalAnnotBoot = bootLocal;
  } else {
    bootLocal();
  }

  window.addEventListener("ca27-page-annotations-applied", function () {
    buildIndex();
  });
})();