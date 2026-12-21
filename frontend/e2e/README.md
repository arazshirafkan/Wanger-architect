# Phase 4 browser E2E tests

The Playwright suite runs the frontend against a local Vite server and mocks the Google Identity Services boundary and backend HTTP responses. It verifies the browser UI gate, nonce-based login request contract, authenticated calculator request and Persian RTL shell.

Run locally:

```bash
npm install
npx playwright install chromium
npm run test:e2e
```

These tests do **not** validate Google's token signatures, real OAuth consent, production cookies/CORS, Telegram initData, BotFather configuration, deployed backend behavior or mobile Telegram clients. Those require the staging acceptance runbook and real provider credentials.
