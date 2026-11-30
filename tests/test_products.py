"""Unit and API integration tests for product validation and endpoints."""

import pytest

import models
from routes.api_products import _validate_product_data


def _valid_product_data(**overrides):
    data = {
        "category": "Ноутбук",
        "name": "Тестовий ноутбук",
        "description": "Товар для тестування API.",
        "specifications": "16 ГБ RAM, SSD 1 ТБ",
        "price": 25000,
        "image_url": "https://example.com/laptop.jpg",
    }
    data.update(overrides)
    return data


def _create_product(client, **overrides):
    return client.post(
        "/api/v1/products",
        json=_valid_product_data(**overrides),
    )


# Unit tests for product input validation

def test_validate_product_data_rejects_non_object_json():
    parsed, errors = _validate_product_data([{"name": "Товар"}])

    assert parsed is None
    assert errors == {"body": "Надішліть JSON-об’єкт."}


def test_validate_product_data_trims_text_and_normalizes_price():
    parsed, errors = _validate_product_data(
        _valid_product_data(
            category="  Ноутбук  ",
            name="  Тестовий ноутбук  ",
            description="  Опис товару  ",
            specifications="  16 ГБ RAM  ",
            image_url="  https://example.com/item.jpg  ",
            price=12500,
        )
    )

    assert errors is None
    assert parsed == {
        "category": "Ноутбук",
        "name": "Тестовий ноутбук",
        "description": "Опис товару",
        "specifications": "16 ГБ RAM",
        "image_url": "https://example.com/item.jpg",
        "price": 12500.0,
    }


def test_validate_product_data_requires_name_and_known_category():
    parsed, errors = _validate_product_data(
        _valid_product_data(category="Інше", name="   ")
    )

    assert parsed is None
    assert set(errors) == {"category", "name"}
    assert "Ноутбук" in errors["category"]


def test_validate_product_data_requires_optional_fields_to_be_text():
    parsed, errors = _validate_product_data(
        _valid_product_data(
            description=None,
            specifications=16,
            image_url=False,
        )
    )

    assert parsed is None
    assert set(errors) == {"description", "specifications", "image_url"}


@pytest.mark.parametrize(
    "price",
    [True, "25000", -1, float("inf"), float("nan")],
    ids=["boolean", "text", "negative", "infinity", "nan"],
)
def test_validate_product_data_rejects_invalid_prices(price):
    parsed, errors = _validate_product_data(_valid_product_data(price=price))

    assert parsed is None
    assert set(errors) == {"price"}


@pytest.mark.parametrize(
    ("price", "expected_price"),
    [(0, 0.0), (9.99, 9.99), (10**12, float(10**12))],
    ids=["zero", "fraction", "large-finite"],
)
def test_validate_product_data_accepts_boundary_prices(price, expected_price):
    parsed, errors = _validate_product_data(_valid_product_data(price=price))

    assert errors is None
    assert parsed["price"] == expected_price


# Integration tests for product REST API endpoints

def test_create_product_v1_and_get_product_returns_saved_data(client):
    invalid = client.post(
        "/api/v1/products",
        json=_valid_product_data(price=-1),
    )
    assert invalid.status_code == 400
    assert invalid.get_json()["details"]["price"]

    created = _create_product(client, name="AVANGARD API Laptop")
    assert created.status_code == 201
    created_product = created.get_json()
    assert created_product["name"] == "AVANGARD API Laptop"
    assert created_product["is_available"] is True

    fetched = client.get(f"/api/v1/products/{created_product['id']}")
    assert fetched.status_code == 200
    assert fetched.get_json()["id"] == created_product["id"]
    assert fetched.get_json()["price"] == pytest.approx(25000)


def test_list_products_v2_filters_and_rejects_unknown_category(client):
    created = _create_product(client, name="Unique API Laptop")
    assert created.status_code == 201
    product_id = created.get_json()["id"]

    filtered = client.get(
        "/api/v2/products",
        query_string={"q": "Unique API", "category": "Ноутбук"},
    )

    assert filtered.status_code == 200
    body = filtered.get_json()
    assert body["version"] == "v2"
    assert [product["id"] for product in body["data"]] == [product_id]

    invalid = client.get(
        "/api/v2/products",
        query_string={"category": "Невідома категорія"},
    )
    assert invalid.status_code == 400
    assert invalid.get_json()["version"] == "v2"
    assert invalid.get_json()["error"]["message"] == "Невідома категорія товару."
    assert invalid.get_json()["error"]["details"]["allowed_categories"] == list(
        models.PRODUCT_CATEGORIES
    )


def test_replace_and_delete_product_v2(client):
    created = _create_product(client, name="Product before update")
    assert created.status_code == 201
    product_id = created.get_json()["id"]

    updated = client.put(
        f"/api/v2/products/{product_id}",
        json=_valid_product_data(
            category="Стаціонарний ПК",
            name="Product after update",
            price=49999.99,
        ),
    )

    assert updated.status_code == 200
    updated_body = updated.get_json()
    assert updated_body["version"] == "v2"
    assert updated_body["data"]["name"] == "Product after update"
    assert updated_body["data"]["category"] == "Стаціонарний ПК"
    assert updated_body["data"]["price"] == pytest.approx(49999.99)

    deleted = client.delete(f"/api/v2/products/{product_id}")
    assert deleted.status_code == 200
    assert deleted.get_json()["version"] == "v2"
    assert deleted.get_json()["data"] == {"deleted": True}
    assert deleted.get_json()["message"] == "Товар видалено."

    missing = client.get(f"/api/v2/products/{product_id}")
    assert missing.status_code == 404
    assert missing.get_json()["error"]["message"] == "Товар не знайдено."
