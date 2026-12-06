"""Pydantic models: FastAPI uses these to validate incoming JSON automatically."""
from pydantic import BaseModel, Field, HttpUrl


class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    url: HttpUrl
    expected_status: int = Field(default=200, ge=100, le=599)
