import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class DetourCache(Base):
    __tablename__ = "detour_cache"
    __table_args__ = (
        UniqueConstraint("route_id", "google_place_id", name="uq_detour_cache_route_place"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("route_searches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    google_place_id: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    detour_distance_meters: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detour_duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="unavailable")
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
