# Phase G — User Experience and Brand Acceptance

## Source acceptance
- [x] A dedicated data-backed workspace dashboard replaces the static tool-card landing page.
- [x] Dashboard shows project/task metrics, completion, overdue work, upcoming tasks, recent projects, files and saved calculations.
- [x] Dashboard handles partial API failure without inventing values.
- [x] First-run onboarding checklist links to the primary workflows and persists its state in the browser profile.
- [x] Bilingual help center and a complete user guide are available.
- [x] Responsive navigation and layouts cover narrow mobile, tablet and desktop breakpoints.
- [x] Persian RTL and English LTR are supported in the shared browser/Mini App frontend.
- [x] Skip navigation, semantic landmarks, active navigation state, keyboard focus indicators, announced errors and progress semantics are implemented.
- [x] Reduced-motion, high-contrast and forced-colors preferences are addressed.
- [x] Remote font-CDN dependency removed from the frontend runtime.

## Automated checks
- [x] Playwright tests added for dashboard summaries, onboarding persistence, help, navigation semantics, mobile width, RTL, keyboard focus and representative contrast.
- [x] Exact-head CI typecheck/build/E2E passed: backend 211 tests (3 non-blocking warnings), frontend 21 Playwright tests, TypeScript, Vite production build, Pages proxy tests and dependency audit.
- [x] Post-merge main CI passed on commit `967f8ae824afdb994bafdf83505e8fd83c656dd1` (backend and frontend jobs).

## Manual / operational gates not claimed
- [ ] Manual screen-reader testing with NVDA/VoiceOver/TalkBack.
- [ ] Full keyboard-only journey across all project, document and AI workflows.
- [ ] Manual WCAG 2.2 AA audit for all states, charts, dialogs, dynamic errors and content.
- [ ] Real-device testing on iOS Safari and Android Chrome.
- [ ] Live Google and Telegram provider acceptance.
- [ ] Production Cloudflare Pages runtime, cookie/CSRF and responsive visual QA.

Automated tests and simulated providers are not evidence of live provider or full accessibility certification.
