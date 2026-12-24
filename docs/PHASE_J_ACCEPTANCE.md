# Phase J — Acceptance

## Source and workflow acceptance

- [x] English and Persian public product landing pages.
- [x] Capability overview and explicit preview limitations.
- [x] Bilingual privacy notices.
- [x] Consent-first analytics with an allowlisted event schema.
- [x] Daily aggregate counters with 90-day expiry and no user-level event records.
- [x] Administrator-only 1–90 day aggregate summary endpoint; no raw events or identity data are exposed.
- [x] Analytics disabled by default; failures do not interrupt the application.
- [x] Public bug-report and feature-request issue forms.
- [x] User guide linked from the public launch pages.
- [x] Public preview version and stable-release gates documented.
- [x] GitHub Pages workflow for the static preview.
- [x] Backend tests cover accepted event vocabulary, rejection of unknown events and rejection of extra identity fields.

## Provider and public release gates

- [x] Publish the public landing pages to a public HTTPS static host (Render Static Site reports deployment `live`; see Phase J progress for URL and deployment ID).
- [ ] Independently verify the public URL, TLS certificate chain, redirects, headers, mobile and keyboard behavior from an external browser. The deployment provider reports `live`, but direct HTTP probing was unavailable from this environment.
- [x] Deploy the staging API and confirm readiness responses in Render application logs; readiness probes the configured PostgreSQL and Redis dependencies. This is staging evidence only, not public application acceptance.
- [ ] Run consent-on/off and aggregate-counter tests against the deployed host.
- [ ] Verify the feedback issue forms from a logged-out browser.
- [ ] Invite a small first-user cohort only after Phase I provider acceptance.
- [ ] Triage real first-user reports and ship at least one evidence-backed patch release.
- [ ] Cut a stable release only after live sign-in, document storage, backup restore, monitoring and security acceptance.

## Release decision

**Phase J beta-preview scope is complete and published. General availability is not accepted.** The static preview is deployed, and the staging API is Live with readiness responses in provider logs. The authenticated application still lacks independently verified external API/TLS behavior, provider-backed identity, durable document storage and a tested external recovery path. Do not announce a generally available product or collect real user project data until these gates pass.
