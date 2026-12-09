"""Acceptance tests for the GET /health endpoint."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from inventory.app import create_app

KEY = "acceptance-key"
AUTH = {"X-API-Key": KEY}
OK = {"status": "ok"}


@pytest.fixture
def keyed_client() -> TestClient:
    return TestClient(create_app(api_key=KEY))


def test_health_with_api_key_app_returns_200_and_exact_body(keyed_client: TestClient) -> None:
    # Criterion 1: 200 and exactly {"status": "ok"}, no other keys
    response = keyed_client.get("/health", headers=AUTH)

    assert response.status_code == 200
    assert response.json() == OK
    assert list(response.json().keys()) == ["status"]


def test_health_needs_no_authentication(keyed_client: TestClient) -> None:
    # Criterion 2: no X-API-Key header, still 200
    response = keyed_client.get("/health")

    assert response.status_code == 200
    assert response.json() == OK


def test_health_with_wrong_key_still_ok(keyed_client: TestClient) -> None:
    # Criterion 2 (no authentication needed at all)
    response = keyed_client.get("/health", headers={"X-API-Key": "wrong"})

    assert response.status_code == 200
    assert response.json() == OK


def test_health_works_when_no_api_key_is_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    # Criterion 3: create_app() with INVENTORY_API_KEY unset
    monkeypatch.delenv("INVENTORY_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == OK


def test_health_content_type_is_json(keyed_client: TestClient) -> None:
    # Criterion 4: Content-Type application/json
    response = keyed_client.get("/health")

    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0].strip() == "application/json"


def test_health_does_not_touch_items(keyed_client: TestClient) -> None:
    # Criterion 5: after items are created, health is still exactly ok and
    # GET /items is the same before and after the health call
    for sku in ("HLT-001", "HLT-002"):
        created = keyed_client.post(
            "/items",
            json={"sku": sku, "name": sku, "quantity": 4, "unit_price_pence": 10},
            headers=AUTH,
        )
        assert created.status_code == 201

    before = keyed_client.get("/items").json()
    health = keyed_client.get("/health")
    after = keyed_client.get("/items").json()

    assert health.status_code == 200
    assert health.json() == OK
    assert len(before) == 2
    assert before == after


def test_post_health_is_method_not_allowed(keyed_client: TestClient) -> None:
    # Criterion 6: POST /health answers 405
    response = keyed_client.post("/health", headers=AUTH)

    assert response.status_code == 405
