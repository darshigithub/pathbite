from fastapi import APIRouter, Depends, Query

from app.integrations.factory import get_places_provider
from app.integrations.providers import PlacesProvider
from app.schemas.location import (
    LocationAutocompleteResponse,
    LocationDetailsResponse,
    LocationSuggestion,
)

router = APIRouter(prefix="/locations", tags=["locations"])


@router.get("/autocomplete", response_model=LocationAutocompleteResponse)
def autocomplete_locations(
    q: str = Query(..., min_length=2, max_length=200, description="Search query for a location"),
    session_token: str | None = Query(default=None, max_length=128),
    places_provider: PlacesProvider = Depends(get_places_provider),
) -> LocationAutocompleteResponse:
    suggestions, data_source = places_provider.autocomplete(query=q, session_token=session_token)
    return LocationAutocompleteResponse(
        suggestions=[
            LocationSuggestion(
                place_id=s.place_id,
                main_text=s.main_text,
                secondary_text=s.secondary_text,
                description=s.description,
            )
            for s in suggestions
        ],
        data_source=data_source,
    )


@router.get("/details/{place_id}", response_model=LocationDetailsResponse)
def get_location_details(
    place_id: str,
    session_token: str | None = Query(default=None, max_length=128),
    places_provider: PlacesProvider = Depends(get_places_provider),
) -> LocationDetailsResponse:
    location = places_provider.get_location_details(place_id=place_id, session_token=session_token)
    return LocationDetailsResponse(
        place_id=location.place_id,
        name=location.name,
        address=location.address,
        latitude=location.latitude,
        longitude=location.longitude,
        data_source=location.data_source,
    )
