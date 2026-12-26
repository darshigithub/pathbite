"""create route_searches table with PostGIS geometry

Revision ID: 0001_route_searches
Revises:
Create Date: 2026-12-26
"""
from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_route_searches"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.create_table(
        "route_searches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("origin_latitude", sa.Float(), nullable=False),
        sa.Column("origin_longitude", sa.Float(), nullable=False),
        sa.Column("destination_latitude", sa.Float(), nullable=False),
        sa.Column("destination_longitude", sa.Float(), nullable=False),
        sa.Column("travel_mode", sa.String(length=16), nullable=False, server_default="DRIVE"),
        sa.Column("distance_meters", sa.Integer(), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("encoded_polyline", sa.Text(), nullable=False),
        sa.Column(
            "route_geom",
            geoalchemy2.Geometry(geometry_type="LINESTRING", srid=4326, from_text="ST_GeomFromEWKT", name="geometry"),
            nullable=True,
        ),
        sa.Column("data_source", sa.String(length=16), nullable=False, server_default="mock"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "idx_route_searches_route_geom",
        "route_searches",
        ["route_geom"],
        postgresql_using="gist",
    )


def downgrade() -> None:
    op.drop_index("idx_route_searches_route_geom", table_name="route_searches")
    op.drop_table("route_searches")
