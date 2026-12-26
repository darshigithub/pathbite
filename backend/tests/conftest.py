import pytest
from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import create_app
from app.services.detour_service import clear_fallback_detour_cache
from app.services.favorite_service import clear_fallback_favorites
from app.services.route_service import clear_fallback_routes


@pytest.fixture(autouse=True)
def _reset_fallback_state():
    clear_fallback_routes()
    clear_fallback_detour_cache()
    clear_fallback_favorites()
    yield
    clear_fallback_routes()
    clear_fallback_detour_cache()
    clear_fallback_favorites()


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: None
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
