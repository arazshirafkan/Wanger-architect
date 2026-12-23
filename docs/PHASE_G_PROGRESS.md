# Phase G — User Experience and Brand Progress

**Status: implementation and automated acceptance merged to `main` via PR #37; exact-head and post-merge CI passed. Live provider and manual assistive-technology acceptance remain operational gates.**

## Delivered
- Replaced the minimal landing page with an account-aware workspace dashboard backed by project, task, document and calculation-history APIs.
- Added real summary cards, upcoming task list, recent project/document/calculation panels and quick actions. Failed summary endpoints are surfaced as a partial-data notice; no fabricated figures are shown.
- Added a persistent first-steps onboarding checklist with links into the main workflows. Completion is stored locally in the current browser profile and is not represented as an account-wide preference.
- Added a bilingual help center and a detailed `docs/USER_GUIDE.md`.
- Improved product shell hierarchy, visual consistency, focus states, skip navigation, semantic navigation landmarks, active-page semantics, alert announcements, reduced-motion handling, high-contrast and forced-colors treatment.
- Reworked mobile navigation into a touch-friendly horizontal scroll strip and added responsive layouts for 320px through desktop widths.
- Removed the runtime dependency on externally fetched Google Fonts; system font fallbacks are used so the interface remains usable when font CDNs are blocked.
- Kept the shared React frontend used by browser and Telegram Mini App; no separate forked UI was introduced.

## Automated acceptance
- Playwright coverage added for dashboard data, onboarding persistence, help guide, current-page navigation semantics, skip link, 320px mobile overflow, Persian RTL reflow, keyboard focus and a representative WCAG AA text-contrast check.
- Existing browser and Telegram Mini App flows remain in the suite.
- CI is the source of truth for exact-head typecheck, production build and browser E2E.

## Boundaries
- Dashboard data is fetched from the authenticated backend; a failed endpoint produces an unavailable/partial state, never invented business data.
- Onboarding checklist state is local to the browser profile. It is not synchronized across devices.
- Automated accessibility checks cover semantics, focus, responsive overflow and representative contrast only. They do not replace a full screen-reader, keyboard-only, zoom/reflow and manual WCAG 2.2 AA audit.
- Google, Telegram, cloud storage, live AI provider and real device/browser combinations remain separate staging gates.


## Final CI evidence

- Exact PR head: `8d66d894317d8b45da37fbe46b006b243efec026` — backend 211 passed (3 non-blocking warnings); frontend Playwright 21 passed; typecheck, production build, proxy tests and dependency audit passed.
- Post-merge main: `967f8ae824afdb994bafdf83505e8fd83c656dd1` — backend and frontend jobs both passed, including Docker build, migration checks and the complete 21-test browser suite.
- Dependency audit on the PR head passed with no reported vulnerabilities.
- PR #37 was squash-merged. No provider secrets, live OAuth credentials or production deployment were changed.
