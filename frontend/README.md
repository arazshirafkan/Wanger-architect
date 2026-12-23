# Wanger Architect frontend

React + TypeScript + Vite shared browser and Telegram Mini App frontend.

## Local development

1. Install Node.js 20 or newer.
2. Copy `.env.example` to `.env.local`.
3. For local direct-API development, set `VITE_API_BASE_URL` to the backend origin. For Cloudflare Pages staging, leave it empty so browser requests use the same-origin `/api/*` Pages Function proxy. Set `VITE_GOOGLE_CLIENT_ID` to the Google OAuth Web client ID.
4. Register the exact browser origin in Google Cloud OAuth authorized JavaScript origins and configure the same origin in backend `CORS_ORIGINS`.
5. Run `npm install`, `npm run dev`, then open the Vite URL.

## Authentication and storage

- Browser login obtains a one-time nonce from the backend, then sends the Google ID token to the backend for verification.
- Browser refresh uses the backend HttpOnly cookie and CSRF double-submit cookie/header. Access tokens remain in memory and are not written to localStorage or sessionStorage.
- Telegram Mini App login sends Google ID token and Telegram raw initData together. Telegram initData is never a replacement for Google login.
- The Mini App refresh token is held in memory only. Reloading requires signing in again, avoiding persistent bearer credentials in browser storage.
- The frontend never trusts email as an identity key and never merges accounts.

## Cloudflare Pages same-origin API proxy

The Pages Function at `functions/api/[[path]].js` proxies only `/api/*` requests to the HTTPS origin configured in the server-side `API_ORIGIN` environment variable. The routing manifest in `public/_routes.json` keeps static assets out of the Function quota. For a Pages deployment, set `API_ORIGIN` in the Pages Function environment settings and leave `VITE_API_BASE_URL` empty. Never expose the upstream API origin through a `VITE_*` variable. The proxy preserves multiple `Set-Cookie` headers separately and forwards the browser Cookie, CSRF and Authorization headers. It also requires the same high-entropy secret in the Pages Function `API_PROXY_SECRET` and backend `PAGES_PROXY_SECRET` settings; the backend rejects direct staging API calls without it. It is unit-tested with Node's built-in test runner, but still requires acceptance in the actual Cloudflare Pages runtime before provider login or staging is considered verified.

## Static hosting

Build output is `dist/`. The app can be hosted on GitHub Pages or another static host, but API, PostgreSQL, Redis and object storage remain separately hosted. For browser refresh-cookie authentication on Cloudflare Pages, use the same Pages hostname for the frontend and `/api/*` requests through the Pages Function proxy. The API upstream remains server-side. Do not use separate unrelated `pages.dev` and `onrender.com` origins for browser cookie refresh. The default `*.github.io` hostname is cross-site from a separately hosted API and is not a supported cookie-refresh topology. Telegram Mini App requires an HTTPS public URL configured in BotFather and the backend.

## Public configuration

Every `VITE_*` value is embedded in the public bundle. Only public API origins and the Google OAuth Web client ID belong here. Never place client secrets, bot tokens, database URLs or server API keys in frontend environment variables.

## Current limitations

Provider credentials, public staging domains, BotFather configuration, final cookie topology, visual QA, accessibility audit and browser/Telegram end-to-end acceptance remain outstanding. The first UI slice does not claim production readiness. Account deletion UI is intentionally not exposed pending complete deletion orchestration for future project/file data.

## Phase G user experience

The signed-in landing page is a data-backed dashboard. It includes a first-steps checklist and a Help & guide section. The shared UI supports English LTR and Persian RTL, with a horizontally scrollable mobile navigation strip. Accessibility foundations include skip navigation, semantic navigation landmarks, active-page state, visible keyboard focus, reduced-motion handling and high-contrast/forced-colors treatment. See `../docs/USER_GUIDE.md`.
