"""Enforce append-only audit events with identity anonymization exception.

Revision ID: 0004_audit_immutability
Revises: 0003_refresh_tokens
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004_audit_immutability"
down_revision: str | None = "0003_refresh_tokens"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION guard_audit_event_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION 'audit_events are append-only';
            END IF;

            IF NEW.id IS DISTINCT FROM OLD.id
               OR NEW.event_type IS DISTINCT FROM OLD.event_type
               OR NEW.metadata_json IS DISTINCT FROM OLD.metadata_json
               OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
                RAISE EXCEPTION 'audit event content is immutable';
            END IF;

            IF (NEW.actor_user_id IS NOT NULL
                AND NEW.actor_user_id IS DISTINCT FROM OLD.actor_user_id)
               OR (NEW.target_user_id IS NOT NULL
                AND NEW.target_user_id IS DISTINCT FROM OLD.target_user_id) THEN
                RAISE EXCEPTION 'audit identity references may only be anonymized';
            END IF;

            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_events_immutable
        BEFORE UPDATE OR DELETE ON audit_events
        FOR EACH ROW EXECUTE FUNCTION guard_audit_event_mutation();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_audit_events_immutable ON audit_events")
    op.execute("DROP FUNCTION IF EXISTS guard_audit_event_mutation()")
