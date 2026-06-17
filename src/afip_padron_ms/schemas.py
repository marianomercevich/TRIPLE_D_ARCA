from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"


class ErrorResponse(BaseModel):
    error: str
    message: str
    details: dict[str, Any] | None = None


class FiscalResponse(BaseModel):
    condicion_iva: str = Field(description="Condicion frente al IVA inferida desde la constancia")
    impuestos: list[dict[str, Any]] = Field(description="Impuestos registrados en ARCA")
    categoria_monotributo: dict[str, Any] | None = Field(
        default=None, description="Categoria de monotributo si aplica"
    )
    data: dict[str, Any] = Field(description="Respuesta completa de constancia de inscripcion")


class ContribuyenteResponse(BaseModel):
    cuit: str = Field(description="CUIT consultado (11 digitos)")
    data: dict[str, Any] = Field(description="Datos del padron ARCA (alcance 13)")
    fiscal: FiscalResponse = Field(description="Datos fiscales de constancia de inscripcion")
