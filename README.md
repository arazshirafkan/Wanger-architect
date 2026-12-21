# Wanger Architect

Wanger Architect is an early-stage bilingual architecture workspace intended to be accessible through Telegram and an independent web application.

The repository is the single source tree for the product. The intended architecture is a modular monolith with shared application services and data across supported access channels.

## Project status

**Pre-implementation.** Product specification, architecture, security requirements, and phase acceptance criteria must be reviewed before feature development begins.

Do not assume that a feature is implemented merely because it appears in the product plan.

## Development

The authoritative product and engineering specification will live in `docs/PRODUCT_BRIEF.md`. Development instructions for coding agents are in `CLAUDE.md`.

## Security

- Never commit credentials, API keys, OAuth secrets, bot tokens, database URLs, private user data, or production configuration.
- Use `.env.example` for placeholder configuration names only.
- Report security concerns before proceeding with risky changes.

## License

No license has been selected yet. All rights are reserved by default.
