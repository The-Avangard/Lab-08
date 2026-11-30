import pytest

import models
from routes.api_orders import MAX_ORDER_ITEMS, _read_order_data
from routes.shop import MAX_QUANTITY


def _valid_order_data(**overrides):
    data = {
        "customer_name": "Тестовий Покупець",
        "email": "buyer@example.com",
        "address": "Київ, вул. Хрещатик, 1",
        "items": [{"product_id": 1, "quantity": 1}],
    }
    data.update(overrides)
    return data


def _available_product(app):
    """Return the first seeded available product for API integration tests."""
    with app.app_context():
        product = models.get_products()[0]
        return {
            "id": product["id"],
            "name": product["name"],
            "price": product["price"],
        }


def _api_order_payload(product_id, quantity=1, **overrides):
    payload = _valid_order_data(
        items=[{"product_id": product_id, "quantity": quantity}]
    )
    payload.update(overrides)
    return payload


# Unit tests for order input parsing

def test_read_order_data_rejects_non_object_json():
    parsed, errors = _read_order_data([{"product_id": 1, "quantity": 1}])

    assert parsed is None
    assert errors == {"body": "Тіло запиту має бути JSON-об’єктом."}


def test_read_order_data_normalizes_fields_and_combines_duplicate_products():
    parsed, errors = _read_order_data(
        {
            "customer_name": "  Назар Тест  ",
            "email": " Buyer@Example.com ",
            "address": " Київ, вул. Тестова, 5 ",
            "items": [
                {"product_id": 7, "quantity": 2},
                {"product_id": 3, "quantity": 1},
                {"product_id": 7, "quantity": 4},
            ],
            "promo_code": " WELCOME10 ",
        }
    )

    assert errors is None
    assert parsed == {
        "customer_name": "Назар Тест",
        "email": "Buyer@Example.com",
        "address": "Київ, вул. Тестова, 5",
        "cart": {7: 6, 3: 1},
        "promo_code": "WELCOME10",
    }


def test_read_order_data_reports_missing_or_invalid_customer_fields():
    parsed, errors = _read_order_data(
        _valid_order_data(
            customer_name="   ",
            email="not-an-email",
            address=" ",
            items=[],
        )
    )

    assert parsed is None
    assert set(errors) == {"customer_name", "email", "address", "items"}


def test_read_order_data_rejects_malformed_items_and_boolean_numbers():
    parsed, errors = _read_order_data(
        _valid_order_data(
            items=[
                None,
                {"product_id": True, "quantity": 1},
                {"product_id": 2, "quantity": False},
                {"product_id": 3, "quantity": 0},
            ]
        )
    )

    assert parsed is None
    assert set(errors) == {
        "items[0]",
        "items[1].product_id",
        "items[2].quantity",
        "items[3].quantity",
    }


def test_read_order_data_enforces_item_and_quantity_limits_and_promo_type():
    too_many_items, item_count_errors = _read_order_data(
        _valid_order_data(
            items=[{"product_id": index + 1, "quantity": 1}
                   for index in range(MAX_ORDER_ITEMS + 1)]
        )
    )
    assert too_many_items is None
    assert set(item_count_errors) == {"items"}

    excessive_quantity, quantity_errors = _read_order_data(
        _valid_order_data(
            items=[
                {"product_id": 1, "quantity": MAX_QUANTITY},
                {"product_id": 1, "quantity": 1},
            ]
        )
    )
    assert excessive_quantity is None
    assert set(quantity_errors) == {"items[1].quantity"}

    invalid_promo, promo_errors = _read_order_data(
        _valid_order_data(promo_code=10)
    )
    assert invalid_promo is None
    assert set(promo_errors) == {"promo_code"}


# Integration tests for the orders REST API

def test_create_order_v1_returns_created_order_and_location(client, app):
    product = _available_product(app)
    response = client.post(
        "/api/v1/orders",
        json=_api_order_payload(product["id"], quantity=2),
    )

    assert response.status_code == 201
    order = response.get_json()
    assert order["customer_name"] == "Тестовий Покупець"
    assert order["email"] == "buyer@example.com"
    assert order["status"] == models.ORDER_STATUSES[0]
    assert order["total_price"] == pytest.approx(product["price"] * 2)
    assert order["items"] == [
        {
            "name": product["name"],
            "quantity": 2,
            "unit_price": product["price"],
            "subtotal": pytest.approx(product["price"] * 2),
        }
    ]
    assert response.headers["Location"] == f"/api/v1/orders/{order['id']}"


def test_get_order_v1_returns_order_details(client, app):
    product = _available_product(app)
    created = client.post(
        "/api/v1/orders",
        json=_api_order_payload(product["id"], quantity=3),
    )
    assert created.status_code == 201
    order_id = created.get_json()["id"]

    response = client.get(f"/api/v1/orders/{order_id}")

    assert response.status_code == 200
    order = response.get_json()
    assert order["id"] == order_id
    assert order["total_price"] == pytest.approx(product["price"] * 3)
    assert order["items"][0]["name"] == product["name"]
    assert order["items"][0]["quantity"] == 3


def test_create_order_v2_wraps_response_and_applies_promo_code(client, app):
    product = _available_product(app)
    response = client.post(
        "/api/v2/orders",
        json=_api_order_payload(
            product["id"], quantity=1, promo_code=" avangard10 "
        ),
    )

    assert response.status_code == 201
    body = response.get_json()
    order = body["data"]
    subtotal = round(product["price"], 2)
    discount = round(subtotal * 0.10, 2)

    assert body["version"] == "v2"
    assert order["promo_code"] == "AVANGARD10"
    assert order["discount_amount"] == pytest.approx(discount)
    assert order["total_price"] == pytest.approx(subtotal - discount)
    assert response.headers["Location"] == f"/api/v2/orders/{order['id']}"