import logging
import re

_SECRET_PATTERNS = [
    re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer\s+)?)[^\s,;]+"),
    re.compile(
        r"(?i)((?:x-telegram-bot-api-secret-token|(?:access|refresh|id)_token|"
        r"(?:telegram_)?bot_token|bottoken|init_?data|google_credential|credential|"
        r"password|secret|set-cookie|cookie|(?:api|proxy)[_-]key)\s*[:=]\s*)[^\s,;]+"
    ),
    re.compile(r"(?i)([?&](?:access_token|refresh_token|token|init_?data)=)[^&\s]+"),
]


class RedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern in _SECRET_PATTERNS:
            message = pattern.sub(r"\1[REDACTED]", message)
        record.msg = message
        record.args = ()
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
