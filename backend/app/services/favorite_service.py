from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.favorite import Favorite
from app.schemas.favorite import (
    FavoriteCreateResponse,
    FavoriteItem,
    FavoritesListResponse,
)
from app.services.restaurant_service import RestaurantService

# Process-local fallback store used when PostgreSQL is unavailable.
_FALLBACK_FAVORITES: dict[str, dict[str, datetime]] = {}


def clear_fallback_favorites() -> None:
    _FALLBACK_FAVORITES.clear()


class FavoriteService:
    def __init__(
        self,
        restaurant_service: RestaurantService,
        db: Session | None = None,
    ) -> None:
        self._restaurant_service = restaurant_service
        self._db = db

    def add_favorite(self, session_id: str, place_id: str) -> FavoriteCreateResponse:
        now = datetime.now(timezone.utc)

        if self._db is not None:
            try:
                existing = self._db.execute(
                    select(Favorite).where(
                        Favorite.anonymous_session_id == session_id,
                        Favorite.google_place_id == place_id,
                    )
                ).scalar_one_or_none()
                if existing is not None:
                    return FavoriteCreateResponse(
                        place_id=existing.google_place_id,
                        already_favorited=True,
                        created_at=existing.created_at,
                    )
                fav = Favorite(
                    anonymous_session_id=session_id,
                    google_place_id=place_id,
                    created_at=now,
                )
                self._db.add(fav)
                self._db.commit()
                return FavoriteCreateResponse(
                    place_id=place_id,
                    already_favorited=False,
                    created_at=now,
                )
            except SQLAlchemyError:
                self._db.rollback()

        bucket = _FALLBACK_FAVORITES.setdefault(session_id, {})
        if place_id in bucket:
            return FavoriteCreateResponse(
                place_id=place_id,
                already_favorited=True,
                created_at=bucket[place_id],
            )
        bucket[place_id] = now
        return FavoriteCreateResponse(
            place_id=place_id,
            already_favorited=False,
            created_at=now,
        )

    def list_favorites(self, session_id: str) -> FavoritesListResponse:
        rows: list[tuple[str, datetime]] = []

        if self._db is not None:
            try:
                entities = self._db.execute(
                    select(Favorite)
                    .where(Favorite.anonymous_session_id == session_id)
                    .order_by(Favorite.created_at.desc())
                ).scalars().all()
                rows = [(e.google_place_id, e.created_at) for e in entities]
            except SQLAlchemyError:
                self._db.rollback()
                bucket = _FALLBACK_FAVORITES.get(session_id, {})
                rows = sorted(bucket.items(), key=lambda pair: pair[1], reverse=True)
        else:
            bucket = _FALLBACK_FAVORITES.get(session_id, {})
            rows = sorted(bucket.items(), key=lambda pair: pair[1], reverse=True)

        items: list[FavoriteItem] = []
        for place_id, created_at in rows:
            restaurant = None
            try:
                restaurant = self._restaurant_service.get_details(place_id)
            except AppError:
                restaurant = None
            items.append(FavoriteItem(place_id=place_id, created_at=created_at, restaurant=restaurant))

        return FavoritesListResponse(total=len(items), favorites=items)

    def remove_favorite(self, session_id: str, place_id: str) -> None:
        removed = False
        if self._db is not None:
            try:
                existing = self._db.execute(
                    select(Favorite).where(
                        Favorite.anonymous_session_id == session_id,
                        Favorite.google_place_id == place_id,
                    )
                ).scalar_one_or_none()
                if existing is not None:
                    self._db.delete(existing)
                    self._db.commit()
                    removed = True
                else:
                    raise AppError(
                        code="FAVORITE_NOT_FOUND",
                        message=f"Favorite '{place_id}' was not found.",
                        status_code=404,
                    )
            except SQLAlchemyError:
                self._db.rollback()

        if not removed:
            bucket = _FALLBACK_FAVORITES.get(session_id, {})
            if place_id not in bucket:
                raise AppError(
                    code="FAVORITE_NOT_FOUND",
                    message=f"Favorite '{place_id}' was not found.",
                    status_code=404,
                )
            del bucket[place_id]
