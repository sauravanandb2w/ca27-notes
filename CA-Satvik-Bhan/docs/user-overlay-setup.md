# Personal note overlay (Firebase)

**Satvik Bhan** (`CA-Satvik-Bhan/<folder>/notes.html`) and **Dipin Sir** (`CA-Mains-2027/<folder>/notes.html`) both load the same scripts from `CA-Satvik-Bhan/static/`. You can attach **text, images, voice, PDFs, quizzes, and comics** per lecture (media uploads need Firebase **Storage**). One Firebase project holds all teachers; `data-class-slug` on `<body>` namespaces data so lectures do not collide.

## Spark-only mode (no Blaze / no Storage)

Firebase **Cloud Storage** requires the **Blaze** plan in many projects. If you stay on **Spark**, the overlay still works with **Google Auth + Firestore only**:

1. **Skip step 1.4** (do not enable Storage in the console).
2. In `firebase-config.js`, either leave `storageBucket` as the placeholder `YOUR_PROJECT.appspot.com`, or remove/omit `storageBucket` from the object you paste.
3. This repo ships with `const STORAGE_ENABLED = false;` in `static/user-overlay.js` (text & quiz only; media upload buttons hidden even if a bucket is configured).

On Spark you can **add and sync** `text` and `quiz` blocks. Toolbar shows **Text & quiz only** (no Image / Audio / PDF / Comic). Existing media blocks in Firestore still **display read-only** when their URLs work; otherwise you see **Media unavailable**. Voice recording is disabled without Storage.

## 1. Create the Firebase project

1. Open [Firebase Console](https://console.firebase.google.com/) → **Add project** (e.g. `ca27-personal-notes`).
2. **Build → Authentication** → **Get started** → enable **Google** sign-in. Set a support email.
3. **Build → Firestore Database** → **Create database** → start in **production mode** (you will paste rules below).
4. *(Optional, Blaze)* **Build → Storage** → **Get started** → use default bucket. Skip this if you use [Spark-only mode](#spark-only-mode-no-blaze--no-storage).

## 2. Web app config (no secrets in git)

1. **Project settings** (gear) → **Your apps** → **Web** (`</>`) → register app.
2. Copy the `firebaseConfig` object.
3. In this repo:

   ```bash
   cp CA-Satvik-Bhan/static/firebase-config.example.js CA-Satvik-Bhan/static/firebase-config.js
   ```

4. Paste your values into `firebase-config.js`. That file is **gitignored**; never commit it.

## 3. Authorized domains (required for Google sign-in)

**Authentication → Settings → Authorized domains** must include wherever you open notes:

- `localhost` (local dev server)
- Your **GitHub Pages** host (e.g. `youruser.github.io`) if you host CA27 there

Do **not** include `file://` — opening `notes.html` directly from disk will **not** work for Google Auth.

## 4. Security rules

**Firestore** (`rules` tab):

```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /users/{userId}/classes/{classSlug} {
      allow read, write: if request.auth != null && request.auth.uid == userId;
    }
  }
}
```

**Storage** (`Rules` tab) — only if you enabled Storage (step 1.4):

```
rules_version = '2';
service firebase.storage {
  match /b/{bucket}/o {
    match /users/{userId}/classes/{classSlug}/{fileName} {
      allow read, write: if request.auth != null && request.auth.uid == userId;
    }
  }
}
```

## 5. Data layout

- **Firestore:** document `users/{uid}/classes/{classSlug}` with fields:
  - `blocks` (array) — text/quiz/media blocks in **My additions**
  - `pageAnnotations` (object, optional) — highlights, underlines, toolbar notes, anchored notes, spacing checkboxes (see below)
- **Storage** *(optional):* `users/{uid}/classes/{classSlug}/{uuid}.{ext}` for uploads.

**Class slug** (`data-class-slug` on `<body>`) must be a single Firestore document id (no `/`):

| Teacher | Slug pattern | Example |
|---------|--------------|---------|
| Dipin (CA-Mains-2027) | `dipin__<folder>` | `dipin__2026-08-10_class01-strait-of-hormuz` |
| Satvik (legacy, class ≤37) | `<folder>` only | `2026-09-09_class29-sco` |
| Satvik (class 38+, pipe default) | `<folder>` only | `2026-10-21_class38-judiciary` |

Optional future Satvik slugs: `satvik__<folder>`. Do not rename existing Satvik slugs if you already have cloud data for those lectures.

**Dipin injection:** from repo root, `python3 scripts/inject_dipin_overlay.py` patches any `CA-Mains-2027/*/notes.html` that lacks `user-overlay.js` (static path `../../CA-Satvik-Bhan/static/`).

**Satvik (existing classes):** `python3 scripts/inject_satvik_overlay.py` patches `CA-Satvik-Bhan/*/notes.html` that lack the overlay (`../static/`).

**Mains 2026 + Budget ES:** `python3 scripts/inject_mains2026_overlay.py` for `CA-Mains-2026/*/notes.html` and `Budget-and-Economic-Survey/FY2025-26_economic-survey/notes.html` (slug `mains2026__<folder>`).

**Backfill everything (idempotent):** `python3 scripts/inject_all_overlays.py`. New YouTube/Satvik lectures: run `gen_sbN.py` — `build_notes()` injects overlay automatically; use the batch script only after hand-edited Dipin/Mains notes or to repair older HTML.

Block `type` values: `text`, `image`, `audio`, `pdf`, `quiz` (`question`, `options[]`, `correctIndex`), `comic` (`imageUrl`, `caption`).

**`pageAnnotations` (v1)** — block-relative overlays; repo `notes.html` body is never overwritten:

```json
{
  "version": 1,
  "updatedAt": 1735570000000,
  "highlights": [{ "bi": 12, "s": 4, "e": 28, "t": "selected phrase" }],
  "underlines": [],
  "boxNotes": [{ "id": "3", "afterBi": 12, "body": "your margin note" }],
  "anchored": [{ "id": "nabc", "b": 12, "s": 4, "e": 28, "t": "phrase", "n": "anchor note text" }],
  "spacingChecks": [{ "id": "spacing-0", "checked": true }]
}
```

Loaded from `static/page-annotation-utils.js`, `page-annotations-toolbar.js`, `anchored-notes.js` (injected by `pipe.py` / `scripts/patch_central_page_annotations.py`). Signed-in edits debounce to Firestore (~800ms); unsigned uses `localStorage` key `ca27-pageAnnotations:{classSlug}`.

## 6. Local / GitHub Pages

- Serve the repo over **HTTPS or `http://localhost`** (`python3 -m http.server` from repo root is enough). Opening `notes.html` as **file://** cannot load ES-module cloud scripts; `user-overlay-boot.js` shows a short warning plus greyed **+ Text / + Quiz** buttons until you use GitHub Pages or a local server.
- On GitHub Pages, confirm **Authentication → Authorized domains** includes `sauravanandb2w.github.io` (see §3).
- `firebase-config.js` is tracked in this repo for Pages deploy; keep real API keys out of public forks if you prefer — use `firebase-config.example.js` locally and gitignore per §2.
- Satvik: regenerate with `CA-Satvik-Bhan/tools/pipe.py` `build_notes()` so each page includes overlay CSS/JS and `#user-additions`.
- Dipin: run `python3 scripts/inject_dipin_overlay.py` after adding or regenerating `CA-Mains-2027` notes (or ensure `<!--ANCH-SEC-->` plus overlay injection manually).

**Page toolbar** (highlight / underline / note / clear): when signed in, status shows **Annotations synced** after Firestore write. **Export my edits** remains optional for a baked HTML file in git. Unsigned: annotations stay in this browser only.

**Backfill** central scripts on older HTML: `python3 scripts/patch_central_page_annotations.py`.

## 7. Costs

Firestore + Auth fit Spark’s free tier for personal study notes. Storage uploads (images, audio, PDFs) need Blaze for Storage billing; without Storage, only text and quiz data in Firestore counts toward Firestore limits.