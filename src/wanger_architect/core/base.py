from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""


# Import feature models so Alembic can discover their metadata.
from wanger_architect.users import models as user_models  # noqa: E402,F401
