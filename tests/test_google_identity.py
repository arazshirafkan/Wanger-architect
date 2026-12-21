from unittest.mock import patch

import pytest

from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.google import verify_google_id_token


def test_google_identity_uses_verified_sub_and_verified_email() -> None:
    claims = {
        "sub": "google-stable-subject",
        "email": "user@example.test",
        "email_verified": True,
        "name": "Test User",
        "nonce": "n" * 43,
    }
    with patch("wanger_architect.users.google.get_settings") as settings:
        settings.return_value.google_client_id = "client-id"
        with patch(
            "wanger_architect.users.google.id_token.verify_oauth2_token",
            return_value=claims,
        ):
            identity = verify_google_id_token("a.valid.id.token", "n" * 43)
    assert identity.subject == "google-stable-subject"
    assert identity.email == "user@example.test"
    assert identity.display_name == "Test User"


def test_google_identity_rejects_missing_subject() -> None:
    with patch("wanger_architect.users.google.get_settings") as settings:
        settings.return_value.google_client_id = "client-id"
        with patch(
            "wanger_architect.users.google.id_token.verify_oauth2_token",
            return_value={"nonce": "n" * 43},
        ):
            with pytest.raises(ApplicationError) as error:
                verify_google_id_token("a.valid.id.token", "n" * 43)
    assert error.value.status_code == 401


def test_google_identity_rejects_nonce_mismatch() -> None:
    claims = {"sub": "google-sub", "nonce": "different-nonce"}
    with patch("wanger_architect.users.google.get_settings") as settings:
        settings.return_value.google_client_id = "client-id"
        with patch(
            "wanger_architect.users.google.id_token.verify_oauth2_token",
            return_value=claims,
        ):
            with pytest.raises(ApplicationError) as error:
                verify_google_id_token(
                    "a.valid.id.token",
                    "expected-nonce-value-that-is-long-enough",
                )
    assert error.value.code == "invalid_google_nonce"
