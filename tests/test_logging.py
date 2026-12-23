import logging
import sys

from wanger_architect.core.logging import RedactionFilter


def test_redacts_bearer_tokens_and_common_secret_fields() -> None:
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname=__file__, lineno=1,
        msg=(
            "Authorization: Bearer abc123 api_key=secret-value "
            "X-Wanger-Proxy-Key=proxy-secret X-Wanger-File-Maintenance-Key=maintenance-secret "
            "X-Wanger-AI-Maintenance-Key=ai-maintenance-secret "
            "telegram_bot_token=bot-secret init_data=raw-init-data "
            "X-Telegram-Bot-Api-Secret-Token=webhook-secret "
            "cookie=refresh-cookie ?access_token=query-secret "
            "initData=camel-init-data botToken=camel-bot-token "
            "credential=google-id-token set-cookie=refresh-cookie-2"
        ),
        args=(),
        exc_info=None,
    )
    assert RedactionFilter().filter(record)
    assert "abc123" not in record.getMessage()
    assert "secret-value" not in record.getMessage()
    assert "proxy-secret" not in record.getMessage()
    assert "maintenance-secret" not in record.getMessage()
    assert "ai-maintenance-secret" not in record.getMessage()
    assert "bot-secret" not in record.getMessage()
    assert "raw-init-data" not in record.getMessage()
    assert "webhook-secret" not in record.getMessage()
    assert "refresh-cookie" not in record.getMessage()
    assert "query-secret" not in record.getMessage()
    assert "camel-init-data" not in record.getMessage()
    assert "camel-bot-token" not in record.getMessage()
    assert "google-id-token" not in record.getMessage()
    assert "refresh-cookie-2" not in record.getMessage()
    assert "[REDACTED]" in record.getMessage()



def test_redacts_secrets_from_exception_tracebacks() -> None:
    try:
        raise RuntimeError("provider failed api_key=exception-secret")
    except RuntimeError:
        exception_info = sys.exc_info()

    record = logging.LogRecord(
        name="test",
        level=logging.ERROR,
        pathname=__file__,
        lineno=1,
        msg="request failed",
        args=(),
        exc_info=exception_info,
    )
    assert RedactionFilter().filter(record)
    assert record.exc_text is not None
    assert "exception-secret" not in record.exc_text
    assert "[REDACTED]" in record.exc_text
    assert record.exc_info is None
