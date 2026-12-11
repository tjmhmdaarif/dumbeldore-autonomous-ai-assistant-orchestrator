"""Response schemas for the Dumbeldore core service (Day 3)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class RootResponse(BaseModel):
    service: str
    version: str
    environment: str


class HealthResponse(BaseModel):
    status: str = Field(pattern="^(ok|ready)$")
    app: str
    version: str
    environment: str
    time: datetime
