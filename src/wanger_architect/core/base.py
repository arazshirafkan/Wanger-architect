from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""


# Import feature models so Alembic can discover their metadata.
from wanger_architect.ai import models as ai_models  # noqa: E402,F401
from wanger_architect.calculations import models as calculation_models  # noqa: E402,F401
from wanger_architect.documents import models as document_models  # noqa: E402,F401
from wanger_architect.projects import models as project_models  # noqa: E402,F401
from wanger_architect.subscriptions import models as subscription_models  # noqa: E402,F401
from wanger_architect.users import models as user_models  # noqa: E402,F401
from wanger_architect.workers import models as worker_models  # noqa: E402,F401
