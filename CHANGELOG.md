# Changelog

All notable changes to Wanger Architect are documented here.

## [0.1.0-beta.1] — 2026-12-24

### Added
- Bilingual public preview landing and privacy pages.
- Structured public bug-report and feature-request intake.
- Bilingual user documentation for feedback and analytics controls.
- Consent-first page-category analytics with daily aggregate Redis counters and an admin-only summary endpoint.
- Public preview publishing workflow.

### Security and privacy
- Analytics is disabled by default and requires explicit opt-in.
- Only a fixed event vocabulary is accepted; unknown fields are rejected.
- Daily ingestion is globally bounded and aggregate counters expire after 90 days.
- No per-user event histories or user-content collection is implemented.

### Release status
This is a public source preview, not a generally available production application. Live sign-in, durable document storage, external backup recovery, monitoring and provider-backed acceptance remain release gates.
