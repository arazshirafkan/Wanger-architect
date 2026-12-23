# First-user feedback and triage

## Intake

Use the repository's public issue forms for reproducible bugs and feature requests. Issues are public by default. Never ask a user to post a password, OAuth token, Telegram token, private drawing, personal data or confidential project document.

## Triage protocol

For each report, record:
1. Product area and affected preview version.
2. Severity: critical (data exposure/loss or security issue), high (core workflow blocked), normal (degraded workflow), low (cosmetic or suggestion).
3. Reproduction status using synthetic data.
4. Root cause and regression test.
5. Fix commit and release note.

## First cohort

Invite only a small cohort after Phase I provider acceptance. Ask users to test with synthetic or non-confidential sample projects first. Do not promise uptime or recovery objectives on free-tier infrastructure.

## Stable release gate

A stable release requires no open critical/high issues, a green exact-head CI run, verified backup restore, tested sign-in and storage providers, public privacy/support links and a rollback plan.
