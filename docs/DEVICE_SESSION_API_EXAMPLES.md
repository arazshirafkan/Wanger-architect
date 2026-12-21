# Device Session API Examples

All routes require an active Wanger bearer access token.

List the 50 most recently created session families:

```http
GET /api/v1/auth/sessions
Authorization: Bearer <access-token>
```

Revoke one session family owned by the account:

```http
DELETE /api/v1/auth/sessions/<family-uuid>
Authorization: Bearer <access-token>
```

Revoke every session family on the account:

```http
DELETE /api/v1/auth/sessions
Authorization: Bearer <access-token>
```

Log out only the current device family:

```http
POST /api/v1/auth/logout
Authorization: Bearer <access-token>
```

Account deletion remains a separate operation and revokes every access session and refresh-token family. Browser clients must continue to follow the existing cookie and CSRF requirements for refresh; these device-session routes use bearer authentication.
