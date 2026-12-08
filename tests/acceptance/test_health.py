"""Acceptance tests for GET /health."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from inventory.app import create_app
from tests.support import API_KEY, AUTH


@pytest.fixture
def health_client() -> TestClient:
    return TestClient(create_app(api_key=API_KEY))


def test_health_answers_200(health_client: TestClient) -> None:
    # Criterion: GET /health answers with status code 200.
    assert health_client.get("/health").status_code == 200


def test_health_body_is_exactly_status_ok(health_client: TestClient) -> None:
    # Criterion: body is {"status": "ok"} and nothing else.
    response = health_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_content_type_is_json(health_client: TestClient) -> None:
    # Criterion: Content-Type starts with application/json.
    response = health_client.get("/health")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")


def test_health_needs_no_api_key(health_client: TestClient) -> None:
    # Criterion: with no X-API-Key header, 200 and not 401.
    response = health_client.get("/health")
    assert response.status_code != 401
    assert response.status_code == 200


def test_health_with_no_key_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    # Criterion: create_app(api_key=None) with INVENTORY_API_KEY unset -> 200 {"status": "ok"}.
    monkeypatch.delenv("INVENTORY_API_KEY", raising=False)
    client = TestClient(create_app(api_key=None))

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_unaffected_by_items(health_client: TestClient) -> None:
    # Criterion: after POST /items, /health still 200 {"status": "ok"} and GET /items lists the item.
    created = health_client.post(
        "/items",
        json={"sku": "HLTH-01", "name": "Health widget", "unit_price_pence": 5},
        headers=AUTH,
    )
    assert created.status_code == 201

    health = health_client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    listed = health_client.get("/items")
    assert listed.status_code == 200
    assert "HLTH-01" in [item["sku"] for item in listed.json()]
