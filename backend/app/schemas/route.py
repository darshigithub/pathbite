from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Coordinates(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class RouteRequest(BaseModel):
    origin: Coordinates
    destination: Coordinates
    travel_mode: Literal["DRIVE"] = "DRIVE"

    @model_validator(mode="after")
    def validate_distinct_points(self) -> "RouteRequest":
        if (
            abs(self.origin.latitude - self.destination.latitude) < 1e-6
            and abs(self.origin.longitude - self.destination.longitude) < 1e-6
        ):
            raise ValueError("Origin and destination must be different locations.")
        return self


class RouteResponse(BaseModel):
    route_id: str
    origin: Coordinates
    destination: Coordinates
    travel_mode: Literal["DRIVE"] = "DRIVE"
    distance_meters: int = Field(..., ge=0)
    duration_seconds: int = Field(..., ge=0)
    encoded_polyline: str
    data_source: str
