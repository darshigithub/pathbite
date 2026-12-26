from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import favorites, health, locations, restaurants, routes
from app.core.config import get_settings
from app.core.errors import register_exception_handlers


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        debug=settings.debug,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health.router, prefix=settings.api_v1_prefix)
    app.include_router(locations.router, prefix=settings.api_v1_prefix)
    app.include_router(routes.router, prefix=settings.api_v1_prefix)
    app.include_router(restaurants.router, prefix=settings.api_v1_prefix)
    app.include_router(favorites.router, prefix=settings.api_v1_prefix)

    @app.get("/health", include_in_schema=False)
    def root_health():
        return health.health_check()

    return app


app = create_app()
