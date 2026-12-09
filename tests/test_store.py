from __future__ import annotations

import pytest

from inventory.store import DuplicateSku, InsufficientStock, InventoryStore, Item, NotFound


def make_item(sku: str = "WID-001", quantity: int = 10) -> Item:
    return Item(
        sku=sku,
        name="Widget",
        category="parts",
        quantity=quantity,
        reorder_level=0,
        unit_price_pence=100,
    )


def test_create_then_get() -> None:
    store = InventoryStore()
    store.create(make_item())

    assert store.get("WID-001") == make_item()


def test_create_refuses_a_duplicate_sku() -> None:
    store = InventoryStore()
    store.create(make_item())

    with pytest.raises(DuplicateSku):
        store.create(make_item())


def test_adjust_refuses_to_go_below_zero() -> None:
    store = InventoryStore()
    store.create(make_item(quantity=2))

    with pytest.raises(InsufficientStock):
        store.adjust("WID-001", -3)
    assert store.get("WID-001").quantity == 2


def test_missing_items_raise_not_found() -> None:
    store = InventoryStore()

    for call in (
        lambda: store.get("NOPE"),
        lambda: store.update("NOPE", name="x"),
        lambda: store.delete("NOPE"),
        lambda: store.adjust("NOPE", 1),
    ):
        with pytest.raises(NotFound):
            call()


def test_list_filters_by_low_stock_alone_and_with_category() -> None:
    store = InventoryStore()
    for sku, category, quantity in [
        ("C-300", "tools", 10),
        ("B-200", "parts", 1),
        ("A-100", "tools", 1),
    ]:
        store.create(
            Item(
                sku=sku,
                name=sku,
                category=category,
                quantity=quantity,
                reorder_level=5,
                unit_price_pence=100,
            )
        )

    def skus(**kwargs: object) -> list[str]:
        return [item.sku for item in store.list(**kwargs)]

    assert skus() == ["A-100", "B-200", "C-300"]
    assert skus(low_stock=True) == ["A-100", "B-200"]
    assert skus(low_stock=False) == ["C-300"]
    assert skus(category="tools", low_stock=True) == ["A-100"]
    assert skus(category="tools", low_stock=False) == ["C-300"]
