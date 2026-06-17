from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"


class ErrorResponse(BaseModel):
    error: str
    message: str
    details: dict[str, Any] | None = None


class ContribuyenteResponse(BaseModel):
    cuit: str = Field(description="CUIT consultado (11 digitos)")
    data: dict[str, Any] = Field(description="Datos del contribuyente segun ARCA")
