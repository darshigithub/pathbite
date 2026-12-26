from app.core.config import Settings, get_settings
from app.integrations.google_places import GooglePlacesProvider
from app.integrations.google_routes import GoogleRoutesProvider
from app.integrations.mock_providers import MockPlacesProvider, MockRoutesProvider
from app.integrations.providers import PlacesProvider, RoutesProvider


def build_routes_provider(settings: Settings) -> RoutesProvider:
    if settings.maps_provider == "google":
        return GoogleRoutesProvider(
            api_key=settings.google_maps_api_key,
            timeout_seconds=settings.google_api_timeout_seconds,
        )
    return MockRoutesProvider()


def build_places_provider(settings: Settings) -> PlacesProvider:
    if settings.maps_provider == "google":
        return GooglePlacesProvider(
            api_key=settings.google_maps_api_key,
            timeout_seconds=settings.google_api_timeout_seconds,
        )
    return MockPlacesProvider()


def get_routes_provider() -> RoutesProvider:
    return build_routes_provider(get_settings())


def get_places_provider() -> PlacesProvider:
    return build_places_provider(get_settings())
