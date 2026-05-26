# Free hosting (no domain purchase)

You **cannot** run the full platform on Vercel or Netlify alone — they only host static sites and short serverless functions. **GPU jobs, Celery, Redis, and PyTorch must stay on your PC** (as you wanted).

The free pattern:

| Part | Where | Cost |
|------|--------|------|
| **React UI** | [Vercel](https://vercel.com) or [Netlify](https://netlify.com) | Free `*.vercel.app` / `*.netlify.app` URL |
| **API + GPU worker** | Your machine | Free (your hardware) |
| **Public link to API** | [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/) | Free HTTPS URL (no domain) |

You do **not** need `aizen.dev`, `/etc/hosts`, Caddy, or port forwarding for this setup.

---

## Step 1 — Backend on your machine

```bash
cd ~/ai-red-team
bash scripts/backend-only.sh
```

API runs at `http://127.0.0.1:8000`.

---

## Step 2 — Free public API URL (tunnel)

In another terminal:

```bash
bash scripts/tunnel-api.sh
```

Copy the `https://….trycloudflare.com` URL it prints.  
(It changes when you restart the tunnel; update Vercel env if it changes.)

Add that origin to `.env`:

```bash
AISEC_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,https://YOUR-SUBDOMAIN.vercel.app,https://xxxx.trycloudflare.com
```

Restart `backend-only.sh` after editing CORS.

---

## Step 3 — Deploy UI to Vercel (free)

1. Push the repo to GitHub (if not already).
2. [vercel.com](https://vercel.com) → **Add New Project** → import repo.
3. **Root Directory**: `frontend`
4. **Environment variables** (Production):

   | Name | Value |
   |------|--------|
   | `VITE_API_BASE` | `https://YOUR-TUNNEL.trycloudflare.com/api/v1` |
   | `VITE_FIREBASE_*` | Same as `frontend/.env.local` |

   See `frontend/.env.vercel.example`.

5. Deploy → you get e.g. `https://ai-red-team.vercel.app`

### Netlify instead

- Connect repo, base directory `frontend`, build `npm run build`, publish `dist`
- Same env vars as above

---

## Step 4 — Firebase

[Firebase Console](https://console.firebase.google.com) → **Authentication** → **Authorized domains**:

- Your Vercel URL, e.g. `ai-red-team.vercel.app` (exact hostname from the dashboard)

---

## Local dev (unchanged)

```bash
aisec   # http://localhost:3000 + local API
```

---

## What does not work on Vercel/Netlify

- Celery / GPU training
- Large model uploads through serverless limits (API on your machine handles uploads via tunnel)
- Redis

---

## Optional: all-in-one free URL (no Vercel)

Expose Caddy on your machine with a tunnel to port 443/80 instead of splitting UI/API. More setup; Vercel + tunnel is simpler for the UI.

---

## `aizen.dev` / Caddy

Only needed if you self-host **both** UI and API with a custom hostname. For free hosting, ignore `AISEC_DOMAIN` and use Vercel + tunnel instead.
