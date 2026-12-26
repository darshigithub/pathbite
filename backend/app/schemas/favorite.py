from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.restaurant import RestaurantDetailsResponse


class FavoriteCreateRequest(BaseModel):
    place_id: str = Field(..., min_length=1, max_length=256)


class FavoriteItem(BaseModel):
    place_id: str
    created_at: datetime
    restaurant: RestaurantDetailsResponse | None = None


class FavoriteCreateResponse(BaseModel):
    place_id: str
    already_favorited: bool
    created_at: datetime


class FavoritesListResponse(BaseModel):
    total: int
    favorites: list[FavoriteItem]
