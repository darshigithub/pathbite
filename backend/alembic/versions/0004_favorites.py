"""create favorites table

Revision ID: 0004_favorites
Revises: 0003_detour_cache
Create Date: 2026-12-26
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_favorites"
down_revision: str | None = "0003_detour_cache"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "favorites",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("anonymous_session_id", sa.String(length=128), nullable=False),
        sa.Column("google_place_id", sa.String(length=256), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("anonymous_session_id", "google_place_id", name="uq_favorites_session_place"),
    )
    op.create_index("ix_favorites_anonymous_session_id", "favorites", ["anonymous_session_id"])
    op.create_index("ix_favorites_google_place_id", "favorites", ["google_place_id"])


def downgrade() -> None:
    op.drop_index("ix_favorites_google_place_id", table_name="favorites")
    op.drop_index("ix_favorites_anonymous_session_id", table_name="favorites")
    op.drop_table("favorites")
