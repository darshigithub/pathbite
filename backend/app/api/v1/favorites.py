from fastapi import APIRouter, Depends, Header, Response, status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.database.session import get_db
from app.integrations.factory import get_places_provider
from app.integrations.providers import PlacesProvider
from app.schemas.favorite import (
    FavoriteCreateRequest,
    FavoriteCreateResponse,
    FavoritesListResponse,
)
from app.services.favorite_service import FavoriteService
from app.services.restaurant_service import RestaurantService

router = APIRouter(prefix="/favorites", tags=["favorites"])


def _require_session_id(x_session_id: str | None = Header(default=None, alias="X-Session-Id")) -> str:
    if not x_session_id or not x_session_id.strip():
        raise AppError(
            code="MISSING_SESSION_ID",
            message="The X-Session-Id header is required for favorites.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return x_session_id.strip()[:128]


@router.post("", response_model=FavoriteCreateResponse, status_code=status.HTTP_200_OK)
def add_favorite(
    payload: FavoriteCreateRequest,
    session_id: str = Depends(_require_session_id),
    db: Session = Depends(get_db),
    places_provider: PlacesProvider = Depends(get_places_provider),
) -> FavoriteCreateResponse:
    restaurant_service = RestaurantService(places_provider=places_provider, db=db)
    service = FavoriteService(restaurant_service=restaurant_service, db=db)
    return service.add_favorite(session_id=session_id, place_id=payload.place_id)


@router.get("", response_model=FavoritesListResponse)
def list_favorites(
    session_id: str = Depends(_require_session_id),
    db: Session = Depends(get_db),
    places_provider: PlacesProvider = Depends(get_places_provider),
) -> FavoritesListResponse:
    restaurant_service = RestaurantService(places_provider=places_provider, db=db)
    service = FavoriteService(restaurant_service=restaurant_service, db=db)
    return service.list_favorites(session_id=session_id)


@router.delete("/{place_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_favorite(
    place_id: str,
    session_id: str = Depends(_require_session_id),
    db: Session = Depends(get_db),
    places_provider: PlacesProvider = Depends(get_places_provider),
) -> Response:
    restaurant_service = RestaurantService(places_provider=places_provider, db=db)
    service = FavoriteService(restaurant_service=restaurant_service, db=db)
    service.remove_favorite(session_id=session_id, place_id=place_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
