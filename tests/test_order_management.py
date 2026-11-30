import models
from routes.api_common import api_error, api_response


def _product_id(app):
    """Return the ID of a seeded, available product."""
    with app.app_context():
        return models.get_products()[0]["id"]


def _create_order(client, product_id, customer_name, email):
    return client.post(
        "/api/v1/orders",
        json={
            "customer_name": customer_name,
            "email": email,
            "address": "Київ, вул. Тестова, 1",
            "items": [{"product_id": product_id, "quantity": 1}],
        },
    )


# Unit tests for shared API response helpers

def test_api_response_v1_returns_data_directly(app):
    with app.test_request_context("/api/v1/orders"):
        response, status = api_response({"items": [1, 2]}, 202)

    assert status == 202
    assert response.get_json() == {"items": [1, 2]}


def test_api_response_v1_returns_message_when_data_is_missing(app):
    with app.test_request_context("/api/v1/orders"):
        response, status = api_response(message="Замовлення прийнято.")

    assert status == 200
    assert response.get_json() == {"message": "Замовлення прийнято."}


def test_api_response_v2_wraps_data_and_optional_message(app):
    with app.test_request_context("/api/v2/orders"):
        response, status = api_response(
            {"id": 12}, 201, message="Замовлення створено."
        )

    assert status == 201
    assert response.get_json() == {
        "version": "v2",
        "data": {"id": 12},
        "message": "Замовлення створено.",
    }


def test_api_error_v1_returns_message_and_details(app):
    details = {"allowed_statuses": list(models.ORDER_STATUSES)}
    with app.test_request_context("/api/v1/orders"):
        response, status = api_error(
            "Невідомий статус замовлення.", 400, details
        )

    assert status == 400
    assert response.get_json() == {
        "error": "Невідомий статус замовлення.",
        "details": details,
    }


def test_api_error_v2_wraps_message_and_details(app):
    details = {"field": "status"}
    with app.test_request_context("/api/v2/orders"):
        response, status = api_error("Некоректний статус.", 422, details)

    assert status == 422
    assert response.get_json() == {
        "version": "v2",
        "error": {
            "message": "Некоректний статус.",
            "details": details,
        },
    }


# Integration tests for listing orders and changing their status

def test_list_orders_v1_returns_newest_order_first(client, app):
    product_id = _product_id(app)
    older = _create_order(
        client, product_id, "Перший покупець", "first@example.com"
    )
    newer = _create_order(
        client, product_id, "Другий покупець", "second@example.com"
    )
    assert older.status_code == 201
    assert newer.status_code == 201

    response = client.get("/api/v1/orders")

    assert response.status_code == 200
    orders = response.get_json()
    assert [order["id"] for order in orders[:2]] == [
        newer.get_json()["id"],
        older.get_json()["id"],
    ]


def test_list_orders_v2_filters_by_status_and_rejects_unknown_filter(client, app):
    product_id = _product_id(app)
    first = _create_order(
        client, product_id, "Покупець один", "one@example.com"
    )
    second = _create_order(
        client, product_id, "Покупець два", "two@example.com"
    )
    first_id = first.get_json()["id"]
    second_id = second.get_json()["id"]

    changed = client.patch(
        f"/api/v1/orders/{first_id}",
        json={"status": "Відправлено"},
    )
    assert changed.status_code == 200

    filtered = client.get("/api/v2/orders?status=Відправлено")
    assert filtered.status_code == 200
    body = filtered.get_json()
    assert body["version"] == "v2"
    assert [order["id"] for order in body["data"]] == [first_id]
    assert body["data"][0]["status"] == "Відправлено"
    assert second_id not in [order["id"] for order in body["data"]]

    invalid = client.get("/api/v2/orders?status=Невідомий")
    assert invalid.status_code == 400
    assert invalid.get_json()["version"] == "v2"
    assert invalid.get_json()["error"]["message"] == "Невідомий статус замовлення."


def test_update_order_status_persists_valid_status_and_rejects_invalid_one(client, app):
    created = _create_order(
        client, _product_id(app), "Тестовий покупець", "status@example.com"
    )
    assert created.status_code == 201
    order_id = created.get_json()["id"]

    updated = client.patch(
        f"/api/v1/orders/{order_id}",
        json={"status": "В обробці"},
    )

    assert updated.status_code == 200
    assert updated.get_json()["status"] == "В обробці"
    assert updated.get_json()["items"]

    invalid = client.patch(
        f"/api/v1/orders/{order_id}",
        json={"status": "Невідомий статус"},
    )
    assert invalid.status_code == 400
    assert invalid.get_json()["error"] == "Невідомий статус замовлення."

    fetched = client.get(f"/api/v1/orders/{order_id}")
    assert fetched.status_code == 200
    assert fetched.get_json()["status"] == "В обробці"