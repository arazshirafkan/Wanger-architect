"""Create initial empty application schema baseline.

Revision ID: 0001_initial
Revises:
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Feature-owned tables are introduced in their approved implementation phases.
    pass


def downgrade() -> None:
    pass
