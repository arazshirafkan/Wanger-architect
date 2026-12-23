import logging
import re
import traceback

_SECRET_PATTERNS = [
    re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer\s+)?)[^\s,;]+"),
    re.compile(
        r"(?i)((?:x-telegram-bot-api-secret-token|(?:access|refresh|id)_token|"
        r"(?:telegram_)?bot_token|bottoken|init_?data|google_credential|credential|"
        r"password|secret|set-cookie|cookie|file-maintenance-key|ai-maintenance-key|ai_maintenance_token|file_maintenance_secret|(?:api|proxy)[_-]key)\s*[:=]\s*)[^\s,;]+"
    ),
    re.compile(r"(?i)([?&](?:access_token|refresh_token|token|init_?data)=)[^&\s]+"),
]


def _redact_text(value: str) -> str:
    for pattern in _SECRET_PATTERNS:
        value = pattern.sub(r"\1[REDACTED]", value)
    return value


class RedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = _redact_text(record.getMessage())
        record.args = ()
        if record.exc_info:
            record.exc_text = _redact_text(
                "".join(traceback.format_exception(*record.exc_info))
            )
            record.exc_info = None
        return True


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.addFilter(RedactionFilter())
    logging.basicConfig(
        level=level.upper(),
        handlers=[handler],
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        force=True,
    )
