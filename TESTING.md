# Лабораторна робота №7 — звіт про тестування

## Мета

Автоматизувати перевірку Flask-застосунку за допомогою unit- та інтеграційних тестів, перевірити позитивні й негативні сценарії API та виміряти покриття коду.

## Середовище запуску

- Python 3.14.7
- pytest 9.2.0
- pytest-cov 7.1.0
- Flask test client
- SQLite-база для кожного тесту створюється окремо в тимчасовій директорії через fixtures у `tests/conftest.py`. Робоча база `db.sqlite` тестами не змінюється.

## Запуск

Запустити весь набір тестів із кореня проєкту:

`.\.venv\Scripts\python.exe -m pytest -v`

Запустити тести та сформувати таблицю покриття:

`.\.venv\Scripts\python.exe -m pytest -v --cov=app --cov=models --cov=routes --cov-report=term-missing`

Тести структуровані за схемою AAA: підготовка даних (Arrange), виклик функції або API (Act), перевірка результату (Assert). Unit-тести перевіряють функції валідації та формування відповідей; інтеграційні надсилають запити через Flask test client і перевіряють взаємодію маршрутів із SQLite.

## Unit-тести

| Тест | Що перевіряє | Очікуваний результат |
|---|---|---|
| `test_api_response_v1_returns_data_directly` | Успішну відповідь API v1 | Дані повертаються напряму з указаним статусом |
| `test_api_response_v1_returns_message_when_data_is_missing` | Успішну відповідь API v1 без data | Повертається поле `message` |
| `test_api_response_v2_wraps_data_and_optional_message` | Формат успішної відповіді API v2 | Повертаються `version`, `data` і `message` |
| `test_api_error_v1_returns_message_and_details` | Формат помилки API v1 | Повертаються `error` і `details` |
| `test_api_error_v2_wraps_message_and_details` | Формат помилки API v2 | Повертаються `version` та вкладені `error` і `details` |
| `test_read_order_data_rejects_non_object_json` | Тіло замовлення, яке не є JSON-об’єктом | Дані відхиляються з помилкою `body` |
| `test_read_order_data_normalizes_fields_and_combines_duplicate_products` | Обрізання пробілів і повторні ID товарів | Текст очищається, кількість однакових товарів сумується |
| `test_read_order_data_reports_missing_or_invalid_customer_fields` | Ім’я, email, адресу та порожній список позицій | Для некоректних полів повертаються помилки |
| `test_read_order_data_rejects_malformed_items_and_boolean_numbers` | Тип позиції, булеві ID і кількість, нульову кількість | Некоректні позиції та числа відхиляються |
| `test_read_order_data_enforces_item_and_quantity_limits_and_promo_type` | Максимум позицій і кількості товару, тип промокоду | Значення за межами лімітів або неправильного типу відхиляються |
| `test_validate_product_data_rejects_non_object_json` | Тіло товару, яке не є JSON-об’єктом | Дані відхиляються з помилкою `body` |
| `test_validate_product_data_trims_text_and_normalizes_price` | Очищення текстових полів і перетворення ціни | Пробіли обрізаються, ціна стає числом з плаваючою крапкою |
| `test_validate_product_data_requires_name_and_known_category` | Обов’язкову назву й допустиму категорію | Порожня назва та невідома категорія відхиляються |
| `test_validate_product_data_requires_optional_fields_to_be_text` | Типи опису, характеристик і URL зображення | Значення не текстового типу відхиляються |
| `test_validate_product_data_rejects_invalid_prices` | Параметризовані ціни: `bool`, текст, від’ємне число, `infinity`, `NaN` | Усі п’ять некоректних значень відхиляються |
| `test_validate_product_data_accepts_boundary_prices` | Параметризовані ціни: нуль, дробове та велике скінченне число | Усі три коректні значення приймаються |

Разом unit-тести виконують **22 перевірки**, враховуючи окремі випадки параметризованих тестів.

## Інтеграційні тести API

| Тест | Запит або сценарій | Очікуваний результат |
|---|---|---|
| `test_list_orders_v1_returns_newest_order_first` | `GET /api/v1/orders` після створення двох замовлень | Новіше замовлення стоїть першим |
| `test_list_orders_v2_filters_by_status_and_rejects_unknown_filter` | `GET /api/v2/orders` із фільтром статусу та невідомим статусом | Повертається відфільтрований список або помилка `400` у форматі v2 |
| `test_update_order_status_persists_valid_status_and_rejects_invalid_one` | `PATCH /api/v1/orders/{id}` з коректним і некоректним статусом | Коректний статус зберігається; некоректний відхиляється |
| `test_create_order_v1_returns_created_order_and_location` | `POST /api/v1/orders` | Створюється замовлення з позиціями, сумою та заголовком `Location` |
| `test_get_order_v1_returns_order_details` | `GET /api/v1/orders/{id}` | Повертаються дані замовлення та його позиції |
| `test_create_order_v2_wraps_response_and_applies_promo_code` | `POST /api/v2/orders` із промокодом | Відповідь має формат v2, знижка враховується в сумі |
| `test_create_product_v1_and_get_product_returns_saved_data` | Некоректний і коректний `POST /api/v1/products`, потім `GET` за ID | Некоректна ціна дає `400`; створений товар повертається за ID |
| `test_list_products_v2_filters_and_rejects_unknown_category` | `GET /api/v2/products` з пошуком і категорією та з невідомою категорією | Повертаються відповідні товари або помилка `400` у форматі v2 |
| `test_replace_and_delete_product_v2` | `PUT` і `DELETE /api/v2/products/{id}`, потім `GET` видаленого товару | Товар оновлюється й видаляється; повторний `GET` дає `404` |

Разом виконуються **9 інтеграційних сценаріїв**. Загальний результат: **31 тест пройшов успішно**.

## Покриття коду

Покриття виміряне командою pytest-cov. Відсотки показують, скільки виконуваних рядків коду пройшли під час набору тестів.

| Модуль | Покриття |
|---|---:|
| `app.py` | 82% |
| `models.py` | 68% |
| `routes/__init__.py` | 100% |
| `routes/api_common.py` | 100% |
| `routes/api_orders.py` | 92% |
| `routes/api_products.py` | 92% |
| `routes/admin.py` | 20% |
| `routes/feedback.py` | 40% |
| `routes/shop.py` | 22% |
| **Усього** | **63%** |

API-модулі, які є основною ціллю цієї лабораторної, покриті на 92–100%. Загальний відсоток враховує також адміністративні, магазинні й зворотні маршрути, які не входили до основного набору API-сценаріїв.

## Скріншоти запуску

Підсумок виконання 31 тесту:

![Успішний запуск 31 тесту](lab-reports/screenshots/Test-report/lab07-tests-run.png)

Таблиця покриття коду:

![Звіт pytest-cov](lab-reports/screenshots/Test-report/lab07-coverage-report.png)

## Висновок

Створено unit-тести для перевірки функцій валідації та форматування відповідей API, а також інтеграційні тести для операцій із замовленнями й товарами. Перевірено коректні, помилкові та граничні дані; параметризовані сценарії спрощують повторну перевірку кількох значень. Усі 31 тест пройшли, звіт pytest-cov збережений у репозиторії.