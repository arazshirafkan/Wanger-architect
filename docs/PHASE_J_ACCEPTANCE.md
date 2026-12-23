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

- [ ] Publish the public landing pages to the configured public Pages host.
- [ ] Verify the actual public URL, TLS, redirects, headers, mobile and keyboard behavior.
- [ ] Confirm API deployment and Redis connectivity before enabling telemetry collection.
- [ ] Run consent-on/off and aggregate-counter tests against the deployed host.
- [ ] Verify the feedback issue forms from a logged-out browser.
- [ ] Invite a small first-user cohort only after Phase I provider acceptance.
- [ ] Triage real first-user reports and ship at least one evidence-backed patch release.
- [ ] Cut a stable release only after live sign-in, document storage, backup restore, monitoring and security acceptance.

## Release decision

**Phase J source work is ready for review, but a production launch is not accepted.** The current repository does not yet have a verified public application origin, provider-backed identity, durable document storage or a tested external recovery path. Do not announce a generally available product or collect real user project data until these gates pass.
