/** Spark plan (no Blaze): set `false` — text & quiz only; no Storage uploads. */
/** Soft sync: Firestore blocks + pageAnnotations. Optional hard export: toolbar “Export my edits”. */
const STORAGE_ENABLED = false;
const FB = "https://www.gstatic.com/firebasejs/11.2.0";

function isStorageEnabled(cfg) {
  if (!STORAGE_ENABLED) return false;
  const bucket = cfg && cfg.storageBucket;
  return !!(bucket && bucket !== "YOUR_PROJECT.appspot.com");
}

let firebaseConfig = null;
let configured = false;
let fb = null;
let storageMod = null;
let app, auth, db, storage, uid = null;
let blocks = [];
let saving = false;
let annotSaving = false;
let annotTimer = null;
let ui = null;

const classSlug = (document.body.getAttribute("data-class-slug") || "").replace(/\//g, "__");
const listEl = document.getElementById("user-additions-list");
const hintEl = document.querySelector("#user-additions .uo-hint");

async function loadFirebaseSdk() {
  if (fb) return fb;
  const [appMod, authMod, fsMod] = await Promise.all([
    import(`${FB}/firebase-app.js`),
    import(`${FB}/firebase-auth.js`),
    import(`${FB}/firebase-firestore.js`),
  ]);
  fb = { ...appMod, ...authMod, ...fsMod };
  return fb;
}

function uuid() {
  return crypto.randomUUID
    ? crypto.randomUUID()
    : "b" + Date.now().toString(36) + Math.random().toString(36).slice(2);
}

function docRef() {
  return fb.doc(db, "users", uid, "classes", classSlug);
}

function pickPageAnnotations(local, cloud) {
  if (!cloud) return local;
  if (!local) return cloud;
  const lt = local.updatedAt || 0;
  const ct = cloud.updatedAt || 0;
  return ct >= lt ? cloud : local;
}

function applyPageAnnotationsFromCloud(pa) {
  const U = window.CA27PageAnnotations;
  if (!U || !pa) return;
  window.__ca27AnnotApplying = true;
  try {
    U.applyPageAnnotations(pa, { merge: false });
    if (window.__ca27AnchoredBuildIndex) window.__ca27AnchoredBuildIndex();
  } finally {
    window.__ca27AnnotApplying = false;
  }
}

async function persistPageAnnotations() {
  const U = window.CA27PageAnnotations;
  if (!U) return;
  U.persistLocal();
  if (!uid || !classSlug || annotSaving || !fb) return;
  const pa = U.collectPageAnnotations();
  pa.updatedAt = Date.now();
  annotSaving = true;
  try {
    await fb.setDoc(
      docRef(),
      { pageAnnotations: pa, updatedAt: fb.serverTimestamp() },
      { merge: true }
    );
    if (window.__ca27ToolbarMarkSynced) window.__ca27ToolbarMarkSynced("Annotations synced");
    setStatus("Synced", "#0f766e");
  } catch (err) {
    console.error(err);
    setStatus("Annotation sync failed", "#993c1d");
  } finally {
    annotSaving = false;
  }
}

function schedulePageAnnotationsPersist() {
  clearTimeout(annotTimer);
  annotTimer = setTimeout(() => {
    persistPageAnnotations();
  }, 800);
}

async function loadBlocks() {
  if (!uid || !classSlug || !fb) return;
  const snap = await fb.getDoc(docRef());
  const data = snap.exists() ? snap.data() : {};
  blocks = Array.isArray(data.blocks) ? data.blocks : [];
  renderBlocks();
  const U = window.CA27PageAnnotations;
  if (U) {
    const local = U.loadLocal();
    const cloud = data.pageAnnotations || null;
    const merged = pickPageAnnotations(local, cloud);
    if (merged) {
      applyPageAnnotationsFromCloud(merged);
      if (local && merged === local && cloud && (local.updatedAt || 0) > (cloud.updatedAt || 0)) {
        await persistPageAnnotations();
      }
    }
  }
}

async function persistBlocks() {
  if (!uid || !classSlug || saving || !fb) return;
  saving = true;
  try {
    await fb.setDoc(
      docRef(),
      { blocks, updatedAt: fb.serverTimestamp() },
      { merge: true }
    );
    setStatus("Synced", "#0f766e");
  } catch (err) {
    console.error(err);
    setStatus("Sync failed", "#993c1d");
  } finally {
    saving = false;
  }
}

function setStatus(msg, color) {
  const el = document.getElementById("uo-status");
  if (el) {
    el.textContent = msg;
    el.style.color = color || "#57606a";
  }
}

function toast(msg) {
  const t = document.createElement("div");
  t.textContent = msg;
  t.setAttribute("role", "status");
  Object.assign(t.style, {
    position: "fixed",
    bottom: "72px",
    right: "16px",
    zIndex: "10001",
    background: "#24292f",
    color: "#fff",
    padding: "10px 14px",
    borderRadius: "8px",
    fontSize: "13px",
    maxWidth: "280px",
    boxShadow: "0 4px 12px rgba(0,0,0,.2)",
  });
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3200);
}

function mergeAnchoredIntoIndex() {
  const box = document.getElementById("note-index-list");
  if (!box || !blocks.length) return;
  const hdr = document.createElement("p");
  hdr.className = "ni-empty";
  hdr.style.marginTop = "12px";
  hdr.innerHTML =
    '<strong>Cloud additions</strong> — see <a href="#user-additions">My additions</a> section below.';
  if (!box.querySelector("[data-uo-merge-hdr]")) {
    hdr.setAttribute("data-uo-merge-hdr", "1");
    box.appendChild(hdr);
  }
}

function renderBlocks() {
  if (!listEl) return;
  listEl.innerHTML = "";
  if (!blocks.length) {
    const p = document.createElement("p");
    p.className = "uo-hint";
    p.textContent = uid
      ? storage
        ? "No cloud blocks yet. Use the toolbar to add text, media, quizzes, or comics."
        : "No cloud blocks yet. Use the toolbar to add text or quizzes."
      : "Sign in to add and sync personal blocks.";
    listEl.appendChild(p);
    return;
  }
  blocks
    .slice()
    .sort((a, b) => (a.createdAt || 0) - (b.createdAt || 0))
    .forEach((b) => listEl.appendChild(renderBlock(b)));
  mergeAnchoredIntoIndex();
}

function renderBlock(b) {
  const wrap = document.createElement("div");
  wrap.className = "uo-block";
  wrap.dataset.blockId = b.id;
  const del = document.createElement("button");
  del.type = "button";
  del.className = "uo-del";
  del.title = "Delete";
  del.textContent = "×";
  del.addEventListener("click", () => removeBlock(b.id));

  const title = document.createElement("strong");
  if (b.type === "text") {
    title.textContent = "Text";
    const p = document.createElement("p");
    p.textContent = b.text || "";
    wrap.append(title, p, del);
  } else if (b.type === "image") {
    title.textContent = "Image";
    if (b.url) {
      const img = document.createElement("img");
      img.src = b.url;
      img.alt = "User image";
      wrap.append(title, img, del);
    } else {
      const miss = document.createElement("p");
      miss.className = "uo-hint";
      miss.textContent = "Media unavailable";
      wrap.append(title, miss, del);
    }
  } else if (b.type === "audio") {
    title.textContent = "Audio";
    if (b.url) {
      const aud = document.createElement("audio");
      aud.controls = true;
      aud.src = b.url;
      wrap.append(title, aud, del);
    } else {
      const miss = document.createElement("p");
      miss.className = "uo-hint";
      miss.textContent = "Media unavailable";
      wrap.append(title, miss, del);
    }
  } else if (b.type === "pdf") {
    title.textContent = "PDF";
    if (b.url) {
      const a = document.createElement("a");
      a.className = "uo-pdf-link";
      a.href = b.url;
      a.target = "_blank";
      a.rel = "noopener";
      a.textContent = "Open PDF";
      wrap.append(title, a, del);
    } else {
      const miss = document.createElement("p");
      miss.className = "uo-hint";
      miss.textContent = "Media unavailable";
      wrap.append(title, miss, del);
    }
  } else if (b.type === "quiz") {
    wrap.classList.add("uo-quiz");
    title.textContent = "Quiz";
    const pq = document.createElement("p");
    pq.textContent = b.question || "";
    wrap.append(title, pq);
    (b.options || []).forEach((opt, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "uo-opt";
      btn.textContent = String.fromCharCode(65 + i) + ". " + opt;
      btn.addEventListener("click", () => {
        wrap.querySelectorAll(".uo-opt").forEach((x) => x.classList.remove("correct", "wrong"));
        if (i === b.correctIndex) btn.classList.add("correct");
        else {
          btn.classList.add("wrong");
          const c = wrap.querySelectorAll(".uo-opt")[b.correctIndex];
          if (c) c.classList.add("correct");
        }
      });
      wrap.appendChild(btn);
    });
    wrap.appendChild(del);
  } else if (b.type === "comic") {
    wrap.classList.add("uo-comic");
    title.textContent = "Comic";
    const fig = document.createElement("figure");
    if (b.imageUrl) {
      const img = document.createElement("img");
      img.src = b.imageUrl;
      img.alt = b.caption || "Comic";
      fig.appendChild(img);
    } else {
      const miss = document.createElement("p");
      miss.className = "uo-hint";
      miss.textContent = "Media unavailable";
      fig.appendChild(miss);
    }
    if (b.caption) {
      const cap = document.createElement("figcaption");
      cap.textContent = b.caption;
      fig.appendChild(cap);
    }
    wrap.append(title, fig, del);
  } else {
    wrap.textContent = "Unsupported block";
    wrap.appendChild(del);
  }
  return wrap;
}

async function storagePath(ext) {
  return "users/" + uid + "/classes/" + classSlug + "/" + uuid() + "." + ext;
}

async function uploadFile(file, ext) {
  if (!storage || !storageMod) {
    toast("Storage disabled — text & quiz only");
    throw new Error("storage disabled");
  }
  const path = await storagePath(ext);
  const r = storageMod.ref(storage, path);
  await storageMod.uploadBytes(r, file);
  const url = await storageMod.getDownloadURL(r);
  return { path, url };
}

async function addBlock(block) {
  block.id = block.id || uuid();
  block.createdAt = block.createdAt || Date.now();
  blocks.push(block);
  renderBlocks();
  await persistBlocks();
}

async function removeBlock(id) {
  const b = blocks.find((x) => x.id === id);
  if (b && b.storagePath && storage && storageMod) {
    try {
      await storageMod.deleteObject(storageMod.ref(storage, b.storagePath));
    } catch (e) {
      /* ponytail: orphan storage ok */
    }
  }
  blocks = blocks.filter((x) => x.id !== id);
  renderBlocks();
  await persistBlocks();
}

const dialog = document.createElement("div");
dialog.id = "u-overlay-dialog";
dialog.innerHTML =
  '<div class="uo-panel"><h3 id="uo-dlg-title" style="margin:0 0 8px;color:#1d5b8b;"></h3><div id="uo-dlg-body"></div><div class="uo-actions"><button type="button" id="uo-dlg-cancel">Cancel</button><button type="button" id="uo-dlg-save" class="uo-primary">Save</button></div></div>';
document.body.appendChild(dialog);
const dlgTitle = dialog.querySelector("#uo-dlg-title");
const dlgBody = dialog.querySelector("#uo-dlg-body");
let dlgMode = null;

function openDialog(title, bodyHtml, mode) {
  dlgMode = mode;
  dlgTitle.textContent = title;
  dlgBody.innerHTML = bodyHtml;
  dialog.classList.add("open");
}
function closeDialog() {
  dialog.classList.remove("open");
  dialog.querySelector("#uo-dlg-save").style.display = "";
  dlgMode = null;
  if (mediaRec && mediaRec.state !== "inactive") {
    try {
      mediaRec.stop();
    } catch (e) {
      /* ignore */
    }
  }
}
dialog.querySelector("#uo-dlg-cancel").addEventListener("click", closeDialog);

dialog.querySelector("#uo-dlg-save").addEventListener("click", async () => {
  const saveBtn = dialog.querySelector("#uo-dlg-save");
  saveBtn.disabled = true;
  try {
    if (dlgMode === "text") {
      const t = dlgBody.querySelector("textarea").value.trim();
      if (t) await addBlock({ type: "text", text: t });
    } else if (dlgMode === "quiz") {
      const q = dlgBody.querySelector('[data-f="q"]').value.trim();
      const opts = [0, 1, 2, 3]
        .map((i) => dlgBody.querySelector('[data-f="o' + i + '"]').value.trim())
        .filter(Boolean);
      const ci = parseInt(dlgBody.querySelector('[data-f="correct"]').value, 10) || 0;
      if (q && opts.length >= 2)
        await addBlock({
          type: "quiz",
          question: q,
          options: opts,
          correctIndex: Math.min(ci, opts.length - 1),
        });
    } else if (dlgMode === "comic") {
      const cap = dlgBody.querySelector('[data-f="caption"]').value.trim();
      const finp = dlgBody.querySelector("#uo-comic-file");
      const file = finp && finp.files && finp.files[0];
      if (file) {
        const ext = (file.name.split(".").pop() || "png").toLowerCase();
        const up = await uploadFile(file, ext);
        await addBlock({ type: "comic", imageUrl: up.url, storagePath: up.path, caption: cap });
      }
    }
    closeDialog();
  } finally {
    saveBtn.disabled = false;
  }
});

function pickFile(accept, onPick) {
  const inp = document.createElement("input");
  inp.type = "file";
  inp.accept = accept;
  inp.addEventListener("change", () => {
    if (inp.files && inp.files[0]) onPick(inp.files[0]);
  });
  inp.click();
}

async function addImageFile(file) {
  const ext = (file.name.split(".").pop() || "jpg").toLowerCase();
  const up = await uploadFile(file, ext);
  await addBlock({ type: "image", url: up.url, storagePath: up.path });
}

async function addPdfFile(file) {
  const up = await uploadFile(file, "pdf");
  await addBlock({ type: "pdf", url: up.url, storagePath: up.path });
}

let mediaRec = null;
let mediaChunks = [];

function startAudioDialog() {
  openDialog(
    "Record audio",
    '<p class="uo-rec" id="uo-rec-status">Click Record, then Stop.</p><div class="uo-actions" style="text-align:left"><button type="button" id="uo-rec-start">Record</button><button type="button" id="uo-rec-stop" disabled>Stop</button></div>',
    "audio"
  );
  const st = dlgBody.querySelector("#uo-rec-status");
  dlgBody.querySelector("#uo-rec-start").addEventListener("click", async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaChunks = [];
      mediaRec = new MediaRecorder(stream);
      mediaRec.ondataavailable = (e) => mediaChunks.push(e.data);
      mediaRec.start();
      st.textContent = "Recording…";
      dlgBody.querySelector("#uo-rec-stop").disabled = false;
    } catch (e) {
      st.textContent = "Microphone denied or unavailable.";
    }
  });
  dlgBody.querySelector("#uo-rec-stop").addEventListener("click", async () => {
    if (!mediaRec) return;
    mediaRec.onstop = async () => {
      const blob = new Blob(mediaChunks, { type: "audio/webm" });
      mediaRec.stream.getTracks().forEach((t) => t.stop());
      const file = new File([blob], "voice.webm", { type: blob.type });
      const up = await uploadFile(file, "webm");
      await addBlock({ type: "audio", url: up.url, storagePath: up.path });
      closeDialog();
    };
    mediaRec.stop();
    st.textContent = "Uploading…";
  });
  dialog.querySelector("#uo-dlg-save").style.display = "none";
}

function mountToolbar(bar) {
  const tb = document.querySelector(".toolbar");
  if (tb) {
    tb.appendChild(bar);
    return;
  }
  bar.style.position = "sticky";
  bar.style.top = "0";
  bar.style.zIndex = "55";
  bar.style.background = "#fff";
  bar.style.padding = "10px 20px";
  bar.style.borderBottom = "2px solid #1d5b8b";
  document.body.insertBefore(bar, document.body.firstChild);
}

function buildToolbar(storageOn) {
  document.querySelectorAll(".user-overlay-bar").forEach((el) => el.remove());
  const bar = document.createElement("div");
  bar.className = "user-overlay-bar";
  const mediaBtns = storageOn
    ? '<button type="button" class="uo-add" data-t="image" disabled>+ Image</button>' +
      '<button type="button" class="uo-add" data-t="audio" disabled>+ Audio</button>' +
      '<button type="button" class="uo-add" data-t="pdf" disabled>+ PDF</button>' +
      '<button type="button" class="uo-add" data-t="comic" disabled>+ Comic</button>'
    : '<span class="uo-label" title="Enable Firebase Storage (Blaze) for uploads">Text &amp; quiz only</span>';
  bar.innerHTML =
    '<span class="uo-label">Cloud</span>' +
    '<button type="button" id="uo-signin" class="uo-primary">Sign in</button>' +
    '<button type="button" id="uo-my" disabled>My additions</button>' +
    '<button type="button" class="uo-add" data-t="text" disabled>+ Text</button>' +
    mediaBtns +
    '<button type="button" class="uo-add" data-t="quiz" disabled>+ Quiz</button>' +
    '<span class="uo-user" id="uo-user"></span>' +
    '<span id="uo-status" style="font-size:11px;color:#57606a;"></span>';
  mountToolbar(bar);

  const signIn = bar.querySelector("#uo-signin");
  const myBtn = bar.querySelector("#uo-my");

  signIn.addEventListener("click", async () => {
    if (!auth || !fb) {
      toast(
        configured
          ? "Firebase SDK failed to load — check network / ad blockers"
          : "Add static/firebase-config.js to enable cloud sync"
      );
      return;
    }
    if (uid) {
      await fb.signOut(auth);
      return;
    }
    try {
      await fb.signInWithPopup(auth, new fb.GoogleAuthProvider());
    } catch (e) {
      setStatus(e.code || "Sign-in failed", "#993c1d");
    }
  });

  myBtn.addEventListener("click", () => {
    const sec = document.getElementById("user-additions");
    if (sec) sec.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  bar.querySelectorAll(".uo-add").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!uid) return;
      const t = btn.getAttribute("data-t");
      dialog.querySelector("#uo-dlg-save").style.display = "";
      if (t === "text") {
        openDialog("Add text", '<textarea rows="5" placeholder="Your note…"></textarea>', "text");
      } else if (t === "quiz") {
        openDialog(
          "Add quiz",
          '<label>Question</label><input type="text" data-f="q">' +
            '<label>Option A</label><input type="text" data-f="o0">' +
            '<label>Option B</label><input type="text" data-f="o1">' +
            '<label>Option C (optional)</label><input type="text" data-f="o2">' +
            '<label>Option D (optional)</label><input type="text" data-f="o3">' +
            '<label>Correct index (0=A, 1=B…)</label><input type="text" data-f="correct" value="0">',
          "quiz"
        );
      } else if (t === "image" || t === "pdf" || t === "audio" || t === "comic") {
        if (!storage) {
          toast("Storage disabled — text & quiz only");
          return;
        }
        if (t === "image") pickFile("image/*", (f) => addImageFile(f));
        else if (t === "pdf") pickFile("application/pdf,.pdf", (f) => addPdfFile(f));
        else if (t === "audio") startAudioDialog();
        else
          openDialog(
            "Add comic",
            '<label>Image</label><input type="file" accept="image/*" id="uo-comic-file">' +
              '<label>Caption</label><input type="text" data-f="caption" placeholder="Optional caption">',
            "comic"
          );
      }
    });
  });

  return { signIn, myBtn, bar };
}

function setSignedIn(user, toolbarUi) {
  const enabled = !!user;
  uid = user ? user.uid : null;
  window.__ca27AnnotCloudEnabled = enabled;
  toolbarUi.signIn.textContent = user ? "Sign out" : "Sign in";
  toolbarUi.myBtn.disabled = !enabled;
  toolbarUi.bar.querySelectorAll(".uo-add").forEach((b) => {
    b.disabled = !enabled;
  });
  const uel = document.getElementById("uo-user");
  if (uel) uel.textContent = user ? user.email || user.displayName || user.uid : "";
  if (hintEl) {
    hintEl.textContent = user
      ? "Your blocks and page annotations sync to Firebase when you edit."
      : "Sign in with Google to sync highlights and notes across devices (HTTPS or localhost).";
  }
  if (user) loadBlocks();
  else {
    blocks = [];
    renderBlocks();
    if (window.__ca27RunLocalAnnotBoot) window.__ca27RunLocalAnnotBoot();
    else if (window.CA27PageAnnotations) {
      const local = window.CA27PageAnnotations.loadLocal();
      if (local) applyPageAnnotationsFromCloud(local);
    }
  }
}

function showOfflineHint() {
  if (hintEl) {
    hintEl.textContent =
      "Copy static/firebase-config.example.js → firebase-config.js and configure Firebase to enable cloud sync.";
  }
  setStatus("Firebase not configured", "#57606a");
}

async function boot() {
  window.addEventListener("ca27-page-annotations-change", () => {
    schedulePageAnnotationsPersist();
  });

  ui = buildToolbar(false);

  try {
    const cfg = await import("./firebase-config.js");
    firebaseConfig = cfg.firebaseConfig;
    configured = cfg.isFirebaseConfigured ? cfg.isFirebaseConfigured() : true;
  } catch (e) {
    configured = false;
  }

  const storageOn = configured && firebaseConfig && isStorageEnabled(firebaseConfig);
  if (storageOn && ui.bar.querySelector('[data-t="text"]')) {
    ui = buildToolbar(true);
  }

  if (!configured || !firebaseConfig) {
    showOfflineHint();
    if (window.__ca27RunLocalAnnotBoot) window.__ca27RunLocalAnnotBoot();
    return;
  }

  try {
    await loadFirebaseSdk();
    app = fb.initializeApp(firebaseConfig);
    auth = fb.getAuth(app);
    db = fb.getFirestore(app);
    if (storageOn) {
      storageMod = await import(`${FB}/firebase-storage.js`);
      storage = storageMod.getStorage(app);
    }
    if (!storageOn) setStatus("Text & quiz only (no Storage)", "#57606a");
    fb.onAuthStateChanged(auth, (user) => setSignedIn(user, ui));
  } catch (err) {
    console.error(err);
    setStatus("Firebase failed to load", "#993c1d");
    showOfflineHint();
  }
}

boot();