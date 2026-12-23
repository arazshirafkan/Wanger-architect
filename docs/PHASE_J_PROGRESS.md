# Phase J — Public launch and growth

**Status: public preview published on Render Free; Phase J beta-preview scope complete. General-availability release remains conditional on live Phase I provider acceptance.**

## Delivered in the repository

- Bilingual public product landing pages at `/launch/` and `/launch/index.fa.html`, with capabilities, honest preview limitations, user-guide and feedback links.
- English and Persian privacy notices.
- Consent-first, privacy-minimized analytics in the authenticated app: only allowlisted page-category events; daily aggregate Redis counters with 90-day expiry; no account IDs, raw IP addresses, full URLs, query strings, search text or user content in the analytics event schema.
- Analytics is off by default, can be enabled or disabled from the sign-in view and workspace footer, and failures never interrupt product workflows.
- An administrator-only summary endpoint returns daily aggregate counts for up to 90 days; it never exposes event-level or identity data.
- Public GitHub issue forms for bug reports and feature requests, with explicit warnings against posting credentials or confidential project data.
- Existing bilingual user guide linked from the public landing page.
- A GitHub Pages deployment workflow for the static public preview.
- The public preview is deployed and Live on Render Static Site: https://wanger-architect-public-preview.onrender.com/ (deploy `dep-dcm462s9v7es73ea0bag`, commit `a969fcea5b22049224d366406fc4a23d1e2757dc`). The deployment provider reports `live`; direct external HTTP verification was unavailable from this execution environment.

## Privacy analytics

The browser requires explicit opt-in. The event vocabulary is fixed in code and the API rejects unknown event names and extra fields. Events are aggregated by UTC day in Redis and expire after 90 days. The browser sends no account identifier and does not send an event until consent is granted. The staging Redis has persistence disabled, so aggregate counters are best-effort and may be lost on restart. Hosting providers may still process network metadata under their own policies; the application does not claim to suppress provider logs.

## Early-user support

The issue templates collect product area, interface language, reproducible steps and environment only. They explicitly prohibit credentials and sensitive project content. Initial user reports should be triaged publicly with severity, affected version, reproduction status and a fix/release reference. Do not request private project files in public issues.

## Release and versioning

- Public preview version: `0.1.0-beta.1`.
- Stable versioning follows SemVer after real-provider acceptance, user-reported issue triage, migration/backup validation and a release checklist.
- The release workflow publishes the static public landing site separately from the authenticated workspace; publishing the landing page does not mean the application is production-ready.


## Phase J closure

The Phase J beta-preview deliverables are complete and merged to `main` via PR #41. The bilingual landing/privacy pages, public feedback intake, user documentation, privacy-first aggregate analytics and a live public static preview are available. This closes the preview/growth foundation, not general availability of the authenticated application. First-user onboarding and stable release remain explicitly gated on Phase I live infrastructure acceptance.
