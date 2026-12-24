# Wanger Architect release checklist

## Current evidence snapshot — 24 December 2026

- The bilingual static landing/preview site is deployed at https://wanger-architect-public-preview.onrender.com/. It is not the authenticated application.
- The Render staging API is reported Live at https://wanger-architect-staging-api.onrender.com; provider logs show repeated successful readiness responses.
- The staging Free PostgreSQL expires 22 January 2027 and has no managed backups; the Free Key Value cache is volatile. Neither is approved for real user data.
- Real Google/Telegram provider acceptance, durable object storage, external encrypted backup/restore, live alert delivery, independent external TLS/API verification and real-host security/load acceptance remain open.

This snapshot is evidence of a limited staging deployment, not a release approval. The checklists below are still mandatory; do not mark a gate complete based only on a provider's deployment status or mocked CI.

## Before a public preview
- [ ] Exact-head CI, CodeQL, dependency audit and secret scan pass.
- [ ] Public landing page is deployed over HTTPS.
- [ ] English/Persian pages, privacy links and issue forms work on mobile and desktop.
- [ ] No credentials or private project data are present in public issue templates or release artifacts.
- [ ] Public preview banner and limitations are visible.

## Before inviting first users
- [ ] Phase I live staging acceptance is complete.
- [ ] Google sign-in and Telegram linking are tested with dedicated test identities.
- [ ] Document storage is durable and isolated by account.
- [ ] Backup and restore have been tested against the actual provider environment.
- [ ] Monitoring and alert delivery have been verified.
- [ ] Analytics consent on/off is tested; daily aggregate data is visible only to administrators.
- [ ] Support triage owner and response process are assigned.

## Before a stable release
- [ ] No open critical/high security or data-loss issues.
- [ ] Migrations and rollback have been tested.
- [ ] A release candidate has passed end-to-end testing on the real deployment.
- [ ] Public privacy notice and user guide match actual data processing.
- [ ] Release notes, version tag and rollback procedure are prepared.
- [ ] Product owner explicitly approves the stable release after reviewing evidence.
