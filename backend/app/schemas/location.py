from pydantic import BaseModel, Field


class LocationSuggestion(BaseModel):
    place_id: str
    main_text: str
    secondary_text: str | None = None
    description: str


class LocationAutocompleteResponse(BaseModel):
    suggestions: list[LocationSuggestion]
    data_source: str


class LocationDetailsResponse(BaseModel):
    place_id: str
    name: str
    address: str | None = None
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    data_source: str
