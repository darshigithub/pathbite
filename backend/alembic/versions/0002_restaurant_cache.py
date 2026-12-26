"""create restaurant_cache table with PostGIS point geometry

Revision ID: 0002_restaurant_cache
Revises: 0001_route_searches
Create Date: 2026-12-26
"""
from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_restaurant_cache"
down_revision: str | None = "0001_route_searches"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "restaurant_cache",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("google_place_id", sa.String(length=256), nullable=False, unique=True),
        sa.Column("name", sa.String(length=256), nullable=False),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column(
            "location_geom",
            geoalchemy2.Geometry(geometry_type="POINT", srid=4326, from_text="ST_GeomFromEWKT", name="geometry"),
            nullable=True,
        ),
        sa.Column("rating", sa.Float(), nullable=True),
        sa.Column("review_count", sa.Integer(), nullable=True),
        sa.Column("price_level", sa.SmallInteger(), nullable=True),
        sa.Column("cuisines", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("food_preference", sa.String(length=32), nullable=False, server_default="unknown"),
        sa.Column("phone_number", sa.String(length=64), nullable=True),
        sa.Column("opening_hours", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("photo_refs", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("google_maps_uri", sa.Text(), nullable=True),
        sa.Column("attribution", sa.Text(), nullable=True),
        sa.Column("data_source", sa.String(length=16), nullable=False, server_default="mock"),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_restaurant_cache_google_place_id", "restaurant_cache", ["google_place_id"], unique=True)
    op.create_index("ix_restaurant_cache_expires_at", "restaurant_cache", ["expires_at"])
    op.create_index(
        "idx_restaurant_cache_location_geom",
        "restaurant_cache",
        ["location_geom"],
        postgresql_using="gist",
    )


def downgrade() -> None:
    op.drop_index("idx_restaurant_cache_location_geom", table_name="restaurant_cache")
    op.drop_index("ix_restaurant_cache_expires_at", table_name="restaurant_cache")
    op.drop_index("ix_restaurant_cache_google_place_id", table_name="restaurant_cache")
    op.drop_table("restaurant_cache")
