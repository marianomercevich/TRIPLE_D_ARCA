def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_missing_files(client, monkeypatch, tmp_path):
    from afip_padron_ms.config import get_settings

    monkeypatch.setenv("AFIP_CERT_PATH", str(tmp_path / "missing.crt"))
    monkeypatch.setenv("AFIP_KEY_PATH", str(tmp_path / "missing.key"))
    get_settings.cache_clear()

    response = client.get("/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["certificate"] is False
    assert body["checks"]["private_key"] is False


def test_ready_success(client, monkeypatch, tmp_path):
    from afip_padron_ms.config import get_settings

    cert = tmp_path / "cert.crt"
    key = tmp_path / "key.key"
    cert.write_text("certificate", encoding="utf-8")
    key.write_text("private-key", encoding="utf-8")

    monkeypatch.setenv("AFIP_CERT_PATH", str(cert))
    monkeypatch.setenv("AFIP_KEY_PATH", str(key))
    monkeypatch.setenv("APP_ENVIRONMENT", "staging")
    get_settings.cache_clear()

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "environment": "staging",
        "checks": {
            "api_key": True,
            "afip_cuit": True,
            "certificate": True,
            "private_key": True,
        },
    }
