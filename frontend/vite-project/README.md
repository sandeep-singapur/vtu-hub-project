# React + Vite

## Google sign-in setup

1. In [Google Cloud Console](https://console.cloud.google.com/), create or select a project and configure its OAuth consent screen.
2. Create an OAuth client ID with application type **Web application**.
3. Add the frontend’s exact origins under **Authorized JavaScript origins**. For local Vite development, add `http://localhost:5173` and, if you use it, `http://127.0.0.1:5173`. Add the production site origin when deploying.
4. Copy the client ID into `frontend/vite-project/.env.local` as `VITE_GOOGLE_CLIENT_ID` and into `backend/backend/.env` as `GOOGLE_CLIENT_ID`. The frontend and backend example files show the expected format. Use the same client ID on both sides, then restart both servers.

This app uses Google Identity Services in popup mode: the browser callback sends the returned ID token to the Django API. A Google redirect URI and client secret are not needed for this flow. The backend verifies the token and its audience before using any account claims. Do not put a client secret in the frontend.

For production, use HTTPS and configure the production frontend origin in Google Cloud Console. Vercel forwards `/api/*` requests to the Render backend, so browser API requests stay same-origin and do not depend on cross-origin CORS headers.

## Vercel production environment

In Vercel, open **Project Settings → Environment Variables** and add this for Production, then redeploy:

| Key | Value |
| --- | --- |
| `VITE_GOOGLE_CLIENT_ID` | The same Google Web Client ID configured as `GOOGLE_CLIENT_ID` on Render |

The Vercel rewrite proxies `/api/*` to `https://vtuhub-backend.onrender.com/api/*`. Production frontend requests always use the relative `/api` path; local development uses `/api` through the Vite proxy to Django at `127.0.0.1:8000`.

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and Oxlint's TypeScript related rules in your project.
