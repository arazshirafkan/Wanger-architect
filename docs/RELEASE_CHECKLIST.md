# Wanger Architect release checklist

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
