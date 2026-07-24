from afip_padron_ms.routes.arca_generic import router as arca_generic_router
from afip_padron_ms.routes.comprobantes import router as comprobantes_router
from afip_padron_ms.routes.constataciones import router as constataciones_router
from afip_padron_ms.routes.contribuyente import router as contribuyente_router
from afip_padron_ms.routes.exportacion import router as exportacion_router
from afip_padron_ms.routes.qr import router as qr_router
from afip_padron_ms.routes.verticales import router as verticales_router

__all__ = [
    "arca_generic_router",
    "comprobantes_router",
    "constataciones_router",
    "contribuyente_router",
    "exportacion_router",
    "qr_router",
    "verticales_router",
]
