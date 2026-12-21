# Device Session Lifecycle

Each successful login creates a random UUID refresh-token family. The initial access session and refresh token share that family identifier. Refresh rotation creates the next access session and refresh token inside the same family.

The family identifier is opaque and is not a browser fingerprint. The API exposes it only to its authenticated owner. Session inventory is bounded to the 50 most recently created families and reports channel and timestamps; it does not expose tokens, provider identifiers, IP addresses, or raw user-agent strings.

- `GET /api/v1/auth/sessions` lists the account's recent device-session families.
- `DELETE /api/v1/auth/sessions/{family_id}` revokes all access and refresh tokens in one family.
- `DELETE /api/v1/auth/sessions` revokes every family on the account.
- `POST /api/v1/auth/logout` revokes only the family associated with the current access token.
- Account deletion continues to revoke every family.

Migration `0005_device_sessions` invalidates all access sessions that existed before family binding. Their original device association cannot be reconstructed safely. Existing refresh tokens retain their families; if used after migration, newly issued access sessions are bound to those families.

This is session-family management, not strong device identification. Human-readable device names, user-agent parsing, trusted-device recognition, and per-device reauthentication are not implemented.
