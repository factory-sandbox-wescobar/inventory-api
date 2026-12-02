from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_needs_no_api_key(client: TestClient) -> None:
    assert "X-API-Key" not in client.headers
    assert client.get("/health").status_code == 200
