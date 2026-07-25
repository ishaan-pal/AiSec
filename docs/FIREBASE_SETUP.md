# Firebase Authentication setup

## 1. Create a Firebase project

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Create a project → enable **Authentication**
3. Sign-in methods: enable **Email/Password** and **Google**

## 2. Web app config (frontend)

Project settings → Your apps → Web app → copy config into `frontend/.env.local`:

Also check **Authentication → Settings → Authorized domains** and add every origin you use for the frontend, including:
- `localhost`
- `127.0.0.1`
- your deployed frontend domain
- any preview/staging domains used in CI or hosting previews

```bash
VITE_FIREBASE_API_KEY=...
VITE_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your-project-id
VITE_FIREBASE_STORAGE_BUCKET=your-project.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=...
VITE_FIREBASE_APP_ID=...
VITE_API_BASE=/api/v1
```

Restart `npm run dev` after changing env files.

If you see `auth/unauthorized-domain`, the frontend code is working correctly but Firebase is rejecting the current browser origin. Fix it in the Firebase console by adding the exact domain under **Authorized domains**.

## 3. Service account (backend)

Project settings → Service accounts → **Generate new private key**

On the server:

```bash
export AISEC_FIREBASE_PROJECT_ID=your-project-id
export GOOGLE_APPLICATION_CREDENTIALS=/secure/path/serviceAccountKey.json
```

For Docker, mount the JSON file or set `AISEC_FIREBASE_CREDENTIALS_JSON` to the file contents.

## 4. Dev without Firebase

If Firebase env vars are **not** set:

- Frontend: “Continue without sign-in” in the login dialog
- Backend: API is open (no token required)

Use this only on localhost.

## 5. Production

- Always set Firebase on both frontend and backend
- Users sign in → browser sends `Authorization: Bearer <ID token>`
- Uploads and jobs are tied to `user_id` in the database
