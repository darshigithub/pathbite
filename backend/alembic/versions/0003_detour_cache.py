"""create detour_cache table

Revision ID: 0003_detour_cache
Revises: 0002_restaurant_cache
Create Date: 2026-12-26
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_detour_cache"
down_revision: str | None = "0002_restaurant_cache"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "detour_cache",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "route_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("route_searches.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("google_place_id", sa.String(length=256), nullable=False),
        sa.Column("detour_distance_meters", sa.Integer(), nullable=True),
        sa.Column("detour_duration_seconds", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="unavailable"),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("route_id", "google_place_id", name="uq_detour_cache_route_place"),
    )
    op.create_index("ix_detour_cache_route_id", "detour_cache", ["route_id"])
    op.create_index("ix_detour_cache_google_place_id", "detour_cache", ["google_place_id"])
    op.create_index("ix_detour_cache_expires_at", "detour_cache", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_detour_cache_expires_at", table_name="detour_cache")
    op.drop_index("ix_detour_cache_google_place_id", table_name="detour_cache")
    op.drop_index("ix_detour_cache_route_id", table_name="detour_cache")
    op.drop_table("detour_cache")
