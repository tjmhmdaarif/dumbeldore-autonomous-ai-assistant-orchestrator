"""FastAPI application for the Dumbeldore core service (Day 3)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator

from fastapi import Depends, FastAPI

from .config import Settings, get_settings
from .logging import setup_logging
from .schemas import HealthResponse, RootResponse


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the application. Tests can pass explicit settings."""
    settings = settings or get_settings()
    logger = setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "core service starting",
            extra={"environment": settings.environment, "version": settings.version},
        )
        logger.info(
            "core service ready",
            extra={"host": settings.host, "port": settings.port},
        )
        yield
        logger.info("core service stopping")

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description="Dumbeldore local AI operating system core service.",
        lifespan=lifespan,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
    )
    app.state.settings = settings

    @app.get("/", response_model=RootResponse)
    def root(current: Settings = Depends(get_settings)) -> RootResponse:
        return RootResponse(
            service=current.app_name,
            version=current.version,
            environment=current.environment,
        )

    @app.get("/health", response_model=HealthResponse)
    def health(current: Settings = Depends(get_settings)) -> HealthResponse:
        return HealthResponse(
            status="ok",
            app=current.app_name,
            version=current.version,
            environment=current.environment,
            time=datetime.now(timezone.utc),
        )

    return app


app = create_app()
