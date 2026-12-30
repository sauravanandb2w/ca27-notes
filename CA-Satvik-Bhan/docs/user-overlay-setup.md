# Personal note overlay (Firebase)

**Satvik Bhan** (`CA-Satvik-Bhan/<folder>/notes.html`) and **Dipin Sir** (`CA-Mains-2027/<folder>/notes.html`) both load the same scripts from `CA-Satvik-Bhan/static/`. You can attach **text, images, voice, PDFs, quizzes, and comics** per lecture. One Firebase project holds all teachers; `data-class-slug` on `<body>` namespaces storage so lectures do not collide.

## 1. Create the Firebase project

1. Open [Firebase Console](https://console.firebase.google.com/) → **Add project** (e.g. `ca27-personal-notes`).
2. **Build → Authentication** → **Get started** → enable **Google** sign-in. Set a support email.
3. **Build → Firestore Database** → **Create database** → start in **production mode** (you will paste rules below).
4. **Build → Storage** → **Get started** → use default bucket.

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

**Storage** (`Rules` tab):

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

- **Firestore:** document `users/{uid}/classes/{classSlug}` with field `blocks` (array).
- **Storage:** `users/{uid}/classes/{classSlug}/{uuid}.{ext}` for uploads.

**Class slug** (`data-class-slug` on `<body>`) must be a single Firestore document id (no `/`):

| Teacher | Slug pattern | Example |
|---------|--------------|---------|
| Dipin (CA-Mains-2027) | `dipin__<folder>` | `dipin__2026-08-10_class01-strait-of-hormuz` |
| Satvik (legacy, class ≤37) | `<folder>` only | `2026-09-09_class29-sco` |
| Satvik (class 38+, pipe default) | `<folder>` only | `2026-10-21_class38-judiciary` |

Optional future Satvik slugs: `satvik__<folder>`. Do not rename existing Satvik slugs if you already have cloud data for those lectures.

**Dipin injection:** from repo root, `python3 scripts/inject_dipin_overlay.py` patches any `CA-Mains-2027/*/notes.html` that lacks `user-overlay.js` (static path `../../CA-Satvik-Bhan/static/`).

Block `type` values: `text`, `image`, `audio`, `pdf`, `quiz` (`question`, `options[]`, `correctIndex`), `comic` (`imageUrl`, `caption`).

## 6. Local / GitHub Pages

- Serve the repo over **HTTPS or `http://localhost`** (`python3 -m http.server` from repo root is enough).
- Satvik: regenerate with `CA-Satvik-Bhan/tools/pipe.py` `build_notes()` so each page includes overlay CSS/JS and `#user-additions`.
- Dipin: run `python3 scripts/inject_dipin_overlay.py` after adding or regenerating `CA-Mains-2027` notes (or ensure `<!--ANCH-SEC-->` plus overlay injection manually).

Anchored inline notes (`<!--ANCH-JS-->`) keep using `localStorage` / optional `my-notes.json`; cloud blocks are independent but the note index shows a link to **My additions** when you have cloud blocks.

## 7. Costs

Firebase free tier is usually enough for personal study notes; monitor usage in the console if you upload large PDFs or many recordings.