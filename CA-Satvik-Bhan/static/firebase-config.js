/** Copy to firebase-config.js (gitignored) and fill from Firebase Console → Project settings. */
export const firebaseConfig = {
  apiKey: "AIzaSyDDOZQUeec1Cjum0jI2f8PZAUWPKgL8V0o",
  authDomain: "ca27-personal-notes.firebaseapp.com",
  projectId: "ca27-personal-notes",
  storageBucket: "ca27-personal-notes.firebasestorage.app",
  messagingSenderId: "618704331649",
  appId: "1:618704331649:web:98a7a22391a078f2827e80"
};

export function isFirebaseConfigured() {
  return (
    firebaseConfig.apiKey &&
    firebaseConfig.apiKey !== "YOUR_API_KEY" &&
    firebaseConfig.projectId &&
    firebaseConfig.projectId !== "YOUR_PROJECT_ID"
  );
}

