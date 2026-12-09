"""Acceptance tests for the low_stock query parameter of GET /items."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from inventory.app import create_app

KEY = "acceptance-key"
AUTH = {"X-API-Key": KEY}


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(api_key=KEY))


def add(
    client: TestClient,
    sku: str,
    quantity: int,
    reorder_level: int,
    category: str = "general",
) -> None:
    response = client.post(
        "/items",
        json={
            "sku": sku,
            "name": sku,
            "category": category,
            "quantity": quantity,
            "reorder_level": reorder_level,
            "unit_price_pence": 100,
        },
        headers=AUTH,
    )
    assert response.status_code == 201


@pytest.fixture
def three_items(client: TestClient) -> TestClient:
    add(client, "C-300", quantity=0, reorder_level=2)  # inserted out of order on purpose
    add(client, "A-100", quantity=1, reorder_level=5)
    add(client, "B-200", quantity=10, reorder_level=5)
    return client


def skus(response) -> list[str]:
    return [item["sku"] for item in response.json()]


def test_low_stock_true_returns_only_low_items_in_sku_order(three_items: TestClient) -> None:
    # Criterion 1
    response = three_items.get("/items", params={"low_stock": "true"})

    assert response.status_code == 200
    assert skus(response) == ["A-100", "C-300"]


def test_low_stock_false_returns_only_the_other_items(three_items: TestClient) -> None:
    # Criterion 2
    response = three_items.get("/items", params={"low_stock": "false"})

    assert response.status_code == 200
    assert skus(response) == ["B-200"]


def test_no_low_stock_parameter_returns_all_items_sorted(three_items: TestClient) -> None:
    # Criterion 3 (unfiltered list is still everything, and the filter really narrows it)
    everything = three_items.get("/items")
    filtered = three_items.get("/items", params={"low_stock": "true"})

    assert everything.status_code == 200
    assert skus(everything) == ["A-100", "B-200", "C-300"]
    assert skus(filtered) == ["A-100", "C-300"]


def test_returned_items_carry_a_matching_low_stock_field(three_items: TestClient) -> None:
    # Criterion 4
    low = three_items.get("/items", params={"low_stock": "true"})
    not_low = three_items.get("/items", params={"low_stock": "false"})

    assert low.status_code == 200
    assert not_low.status_code == 200
    assert len(low.json()) == 2
    assert len(not_low.json()) == 1
    assert all(item["low_stock"] is True for item in low.json())
    assert all(item["low_stock"] is False for item in not_low.json())


def test_low_stock_combines_with_category(client: TestClient) -> None:
    # Criterion 5
    add(client, "A-100", quantity=1, reorder_level=5, category="tools")
    add(client, "B-200", quantity=1, reorder_level=5, category="parts")
    add(client, "C-300", quantity=10, reorder_level=5, category="tools")

    low = client.get("/items", params={"category": "tools", "low_stock": "true"})
    not_low = client.get("/items", params={"category": "tools", "low_stock": "false"})

    assert low.status_code == 200
    assert skus(low) == ["A-100"]
    assert not_low.status_code == 200
    assert skus(not_low) == ["C-300"]


def test_invalid_low_stock_value_is_422(three_items: TestClient) -> None:
    # Criterion 6
    response = three_items.get("/items", params={"low_stock": "maybe"})

    assert response.status_code == 422


def test_item_lowered_by_adjustment_moves_into_low_stock_list(client: TestClient) -> None:
    # Criterion 7
    add(client, "ADJ-001", quantity=10, reorder_level=3)
    assert skus(client.get("/items", params={"low_stock": "false"})) == ["ADJ-001"]
    assert skus(client.get("/items", params={"low_stock": "true"})) == []

    adjusted = client.post(
        "/items/ADJ-001/adjust",
        json={"delta": -9, "reason": "order"},
        headers=AUTH,
    )
    assert adjusted.status_code == 200
    assert adjusted.json()["quantity"] == 1

    low = client.get("/items", params={"low_stock": "true"})
    not_low = client.get("/items", params={"low_stock": "false"})
    assert low.status_code == 200
    assert skus(low) == ["ADJ-001"]
    assert skus(not_low) == []
