from pathlib import Path

from afip_padron_ms.arca.urls import SERVICES


def test_api_md_documents_every_openapi_path(client):
    documented = Path("API.md").read_text(encoding="utf-8")
    openapi = client.get("/openapi.json").json()

    missing = [path for path in openapi["paths"] if path not in documented]

    assert missing == [], f"Endpoints sin documentar en API.md: {missing}"


def test_api_md_documents_interactive_docs():
    documented = Path("API.md").read_text(encoding="utf-8")

    for path in ("/docs", "/redoc", "/openapi.json"):
        assert path in documented


def test_enablement_manual_covers_every_business_service():
    documented = Path("HABILITACION_SERVICIOS_ARCA.md").read_text(encoding="utf-8")

    missing = [
        service.wsid
        for service in SERVICES.values()
        if service.key != "wsaa" and service.wsid not in documented
    ]

    assert missing == [], f"Servicios sin manual de habilitación: {missing}"
