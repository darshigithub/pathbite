from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.integrations.factory import get_routes_provider
from app.integrations.providers import RoutesProvider
from app.schemas.route import RouteRequest, RouteResponse
from app.services.route_service import RouteService

router = APIRouter(prefix="/routes", tags=["routes"])


@router.post("", response_model=RouteResponse)
def calculate_route(
    payload: RouteRequest,
    db: Session = Depends(get_db),
    routes_provider: RoutesProvider = Depends(get_routes_provider),
) -> RouteResponse:
    service = RouteService(routes_provider=routes_provider, db=db)
    return service.calculate_and_store_route(payload)


@router.get("/{route_id}", response_model=RouteResponse)
def get_route(
    route_id: str,
    db: Session = Depends(get_db),
    routes_provider: RoutesProvider = Depends(get_routes_provider),
) -> RouteResponse:
    service = RouteService(routes_provider=routes_provider, db=db)
    return service.get_route_response(route_id)
