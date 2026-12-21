import hmac
from dataclasses import dataclass

from google.auth.exceptions import TransportError
from google.auth.transport.requests import Request
from google.oauth2 import id_token

from wanger_architect.core.config import get_settings
from wanger_architect.core.errors import ApplicationError


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str
    email: str | None
    display_name: str | None


def verify_google_id_token(raw_token: str, expected_nonce: str) -> GoogleIdentity:
    client_id = get_settings().google_client_id
    if not client_id:
        raise ApplicationError(
            "google_auth_not_configured",
            "Google Sign-In is not configured",
            503,
        )

    try:
        # google-auth currently exposes this verifier without complete type annotations.
        claims = id_token.verify_oauth2_token(  # type: ignore[no-untyped-call]
            raw_token,
            Request(),
            audience=client_id,
        )
    except TransportError as exc:
        raise ApplicationError(
            "google_verification_unavailable",
            "Google authentication is temporarily unavailable",
            503,
        ) from exc
    except Exception as exc:
        raise ApplicationError("invalid_google_token", "Google authentication failed", 401) from exc

    token_nonce = claims.get("nonce")
    if not isinstance(token_nonce, str) or not hmac.compare_digest(
        token_nonce, expected_nonce
    ):
        raise ApplicationError("invalid_google_nonce", "Google authentication failed", 401)

    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject:
        raise ApplicationError("invalid_google_token", "Google identity is invalid", 401)

    email = claims.get("email")
    email_verified = claims.get("email_verified") is True
    if not email_verified:
        email = None
    elif not isinstance(email, str):
        email = None

    name = claims.get("name")
    return GoogleIdentity(
        subject=subject,
        email=email,
        display_name=name if isinstance(name, str) else None,
    )
