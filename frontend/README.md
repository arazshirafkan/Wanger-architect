# Wanger Architect frontend

React + TypeScript + Vite shared browser and Telegram Mini App frontend.

## Local development

1. Install Node.js 20 or newer.
2. Copy `.env.example` to `.env.local`.
3. Set `VITE_API_BASE_URL` to the backend origin and `VITE_GOOGLE_CLIENT_ID` to the Google OAuth Web client ID.
4. Register the exact browser origin in Google Cloud OAuth authorized JavaScript origins and configure the same origin in backend `CORS_ORIGINS`.
5. Run `npm install`, `npm run dev`, then open the Vite URL.

## Authentication and storage

- Browser login obtains a one-time nonce from the backend, then sends the Google ID token to the backend for verification.
- Browser refresh uses the backend HttpOnly cookie and CSRF double-submit cookie/header. Access tokens remain in memory and are not written to localStorage or sessionStorage.
- Telegram Mini App login sends Google ID token and Telegram raw initData together. Telegram initData is never a replacement for Google login.
- The Mini App refresh token is held in memory only. Reloading requires signing in again, avoiding persistent bearer credentials in browser storage.
- The frontend never trusts email as an identity key and never merges accounts.

## Static hosting

Build output is `dist/`. The app can be hosted on GitHub Pages or another static host, but API, PostgreSQL, Redis and object storage remain separately hosted. For browser refresh-cookie authentication, use a custom frontend domain and API hostname under the same registrable site (for example, `app.example.com` and `api.example.com`) and configure backend CORS and Google OAuth authorized origins. The default `*.github.io` hostname is cross-site from a separately hosted API and is not a supported cookie-refresh topology. Telegram Mini App requires an HTTPS public URL configured in BotFather and the backend.

## Public configuration

Every `VITE_*` value is embedded in the public bundle. Only public API origins and the Google OAuth Web client ID belong here. Never place client secrets, bot tokens, database URLs or server API keys in frontend environment variables.

## Current limitations

Provider credentials, public staging domains, BotFather configuration, final cookie topology, visual QA, accessibility audit and browser/Telegram end-to-end acceptance remain outstanding. The first UI slice does not claim production readiness. Account deletion UI is intentionally not exposed pending complete deletion orchestration for future project/file data.