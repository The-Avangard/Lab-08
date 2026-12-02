# Лабораторна робота №8 — індивідуальний звіт 

## Загальна інформація

- **ПІБ:** Шульга Андрій Сергійович
- **Група:** ІПЗ-22
- **Роль у команді:** Teamlead
- **GitHub:** [shulgaaa294-stack](https://github.com/shulgaaa294-stack)
- **Репозиторій:** [The-Avangard/Lab-08](https://github.com/The-Avangard/Lab-08)
- **Команда:** Грицюк Назар Олександрович (Developer), Смоляр Орест Миколайович (QA), Шульга Андрій Сергійович (Teamlead).

## Мета роботи

Налаштувати запуск Flask-магазину AVANGARD SHOP у Docker Compose: об’єднати застосунок і Nginx, забезпечити збереження SQLite, перевірку готовності та окремі конфігурації для production і development.

## Особистий внесок

- Створив `compose.yaml` із сервісами `web` і `nginx`. Застосунок працює в Compose-мережі на порту 5000, а зовнішні запити приймає Nginx.
- Підключив named volume `sqlite_data` до `/app/data`, щоб SQLite-база не зникала після пересоздання контейнера.
- Налаштував передачу `DATABASE` і `FLASK_DEBUG`, читання `.env` та змінний зовнішній порт `HTTP_PORT`.
- Додав healthcheck для `web` і залежність `nginx` від стану `service_healthy`. Налаштував `restart: unless-stopped` та ротацію логів `json-file`: три файли по 10 MB.
- Створив `nginx.conf`: проксування запитів до `web:5000` і пряме обслуговування статичних файлів `/static/`.
- Створив `compose.dev.yaml` із Flask development server, bind mount коду й окремим volume `sqlite_data_dev`.
- Додав до репозиторію чотири скриншоти контейнерів, образів, volumes та відповіді `/health`.
- Опублікував доповнений `README.md` з командами від клонування до запуску, описом архітектури, виміряним розміром образу, результатами перевірки й висновком.

### Мої коміти в Lab‑08

| Коміт | Дата | Що додано |
|---|---|---|
| [751d5df](https://github.com/The-Avangard/Lab-08/commit/751d5df) | 30.11.2026 | Production/development Compose-конфігурації та Nginx |
| [3be1556](https://github.com/The-Avangard/Lab-08/commit/3be1556) | 02.12.2026 | Чотири скриншоти результатів Docker |
| [46ff07e](https://github.com/The-Avangard/Lab-08/commit/46ff07e) | 02.12.2026 | README за структурою методички з вимірюванням і доказами роботи |

## Як працює контейнерне середовище

У production браузер звертається до Nginx на порту 8080. Nginx віддає `/static/` напряму та передає інші запити до `web:5000`. Усередині `web` Flask працює через Gunicorn. `expose` робить порт 5000 доступним іншим сервісам Compose без публікації на комп’ютері; `ports` у `nginx` відкриває зовнішній доступ.

Файл SQLite лежить у `/app/data/database.db` в named volume `sqlite_data`. Контейнери можна видалити командою `docker compose down` без втрати бази. Команда `down -v` видаляє також volume. У development використовується окремий `sqlite_data_dev`, тому тестові дані не змішуються з production.

## Перевірка результату

Спільну перевірку виконано 02.12.2026. Контейнери `web` і `nginx` запущені, `web` має стан `healthy`. Через Nginx відкриваються головна сторінка, каталог, демо API та статичний CSS. Маршрут `/health` повертає HTTP 200 і `{"database":"connected","status":"healthy"}`. Docker Desktop показує образ `lab-08-web:latest` розміром **261,35 MB**, volume `lab-08_sqlite_data` і логи запитів.

На окремій тестовій копії перевірено збереження запису після пересоздання development-контейнера без видалення volume. Для повторення основної production-перевірки:

~~~powershell
docker compose up --build -d
docker compose ps
docker compose logs --tail 50 web nginx
Invoke-RestMethod http://localhost:8080/health
~~~

### Скриншоти

| Контейнери й логи | Розмір образу |
|---|---|
| ![Запущені web і nginx та логи](screenshots/Docker-report/docker-containers-logs.png) | ![Образ lab-08-web у Docker Desktop](screenshots/Docker-report/docker-images.png) |

| SQLite volume | Перевірка бази |
|---|---|
| ![Named volume SQLite](screenshots/Docker-report/docker-volumes.png) | ![Відповідь health](screenshots/Docker-report/health-check.png) |

## Труднощі та їх вирішення

Nginx може повернути 502, якщо Flask ще не готовий. Залежність `condition: service_healthy` затримує запуск Nginx до успішного healthcheck сервісу `web`. Для запобігання росту логів без обмеження задано `max-size: 10m` і `max-file: 3`. Окремі volumes для development і production захищають робочу базу від тестових змін.

## Висновок

Моя частина роботи забезпечила відтворюваний запуск двох сервісів через Compose, доступ до сайту через Nginx, збереження SQLite та контроль стану й логів контейнерів. На захисті можу пояснити різницю між `expose` і `ports`, bind mount і named volume, а також роль healthcheck та політики перезапуску.