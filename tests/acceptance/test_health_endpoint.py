from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from inventory.app import create_app

OK_BODY = {"status": "ok"}


def test_health_with_configured_key_returns_200_and_ok_body() -> None:
    # Criterion 1: app from create_app(api_key="some-key")
    client = TestClient(create_app(api_key="some-key"))

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == OK_BODY


def test_health_without_api_key_header_returns_200_and_ok_body() -> None:
    # Criterion 2: no X-API-Key header on the request
    client = TestClient(create_app(api_key="some-key"))

    response = client.get("/health")

    assert "x-api-key" not in {name.lower() for name in response.request.headers}
    assert response.status_code == 200
    assert response.json() == OK_BODY


def test_health_with_no_key_configured_returns_200_and_ok_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Criterion 3: create_app() with INVENTORY_API_KEY unset
    monkeypatch.delenv("INVENTORY_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == OK_BODY


def test_health_content_type_is_json() -> None:
    # Criterion 4: Content-Type is application/json
    client = TestClient(create_app(api_key="some-key"))

    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0].strip() == "application/json"


def test_post_items_without_api_key_still_returns_401() -> None:
    # Criterion 5: existing endpoints behave as before
    client = TestClient(create_app(api_key="some-key"))
    new_item = {"sku": "HEALTH-01", "name": "Guarded", "unit_price_pence": 1}

    assert client.post("/items", json=new_item).status_code == 401
