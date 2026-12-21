from wanger_architect.users.service import hash_session_token


def test_session_token_hash_is_stable_and_not_plaintext() -> None:
    token = "opaque-random-session-token"
    token_hash = hash_session_token(token)
    assert token_hash != token
    assert len(token_hash) == 64
    assert hash_session_token(token) == token_hash
