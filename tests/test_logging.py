import logging

from wanger_architect.core.logging import RedactionFilter


def test_redacts_bearer_tokens_and_common_secret_fields() -> None:
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname=__file__, lineno=1,
        msg=(
            "Authorization: Bearer abc123 api_key=secret-value "
            "X-Wanger-Proxy-Key=proxy-secret"
        ),
        args=(),
        exc_info=None,
    )
    assert RedactionFilter().filter(record)
    assert "abc123" not in record.getMessage()
    assert "secret-value" not in record.getMessage()
    assert "proxy-secret" not in record.getMessage()
    assert "[REDACTED]" in record.getMessage()
