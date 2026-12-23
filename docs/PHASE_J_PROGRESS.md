# Phase J — Public launch and growth

**Status: public-preview source package and feedback workflow implemented; public production launch remains conditional on live Phase I provider acceptance.**

## Delivered in the repository

- Bilingual public product landing pages at `/launch/` and `/launch/index.fa.html`, with capabilities, honest preview limitations, user-guide and feedback links.
- English and Persian privacy notices.
- Consent-first, privacy-minimized analytics in the authenticated app: only allowlisted page-category events; daily aggregate Redis counters with 90-day expiry; no account IDs, raw IP addresses, full URLs, query strings, search text or user content in the analytics event schema.
- Analytics is off by default, can be enabled or disabled from the sign-in view and workspace footer, and failures never interrupt product workflows.
- An administrator-only summary endpoint returns daily aggregate counts for up to 90 days; it never exposes event-level or identity data.
- Public GitHub issue forms for bug reports and feature requests, with explicit warnings against posting credentials or confidential project data.
- Existing bilingual user guide linked from the public landing page.
- A GitHub Pages deployment workflow for the static public preview.

## Privacy analytics

The browser requires explicit opt-in. The event vocabulary is fixed in code and the API rejects unknown event names and extra fields. Events are aggregated by UTC day in Redis and expire after 90 days. The browser sends no account identifier and does not send an event until consent is granted. The staging Redis has persistence disabled, so aggregate counters are best-effort and may be lost on restart. Hosting providers may still process network metadata under their own policies; the application does not claim to suppress provider logs.

## Early-user support

The issue templates collect product area, interface language, reproducible steps and environment only. They explicitly prohibit credentials and sensitive project content. Initial user reports should be triaged publicly with severity, affected version, reproduction status and a fix/release reference. Do not request private project files in public issues.

## Release and versioning

- Public preview version: `0.1.0-beta.1`.
- Stable versioning follows SemVer after real-provider acceptance, user-reported issue triage, migration/backup validation and a release checklist.
- The release workflow publishes the static public landing site separately from the authenticated workspace; publishing the landing page does not mean the application is production-ready.
