# AVANGARD SHOP — лабораторна робота № 8

Навчальний інтернет-магазин техніки на Flask. У цій роботі застосунок контейнеризовано за допомогою Docker: налаштовано production і development середовища, Nginx як reverse proxy, збереження SQLite у named volume, healthcheck, ротацію логів і ручне резервне копіювання.

## Індивідуальні звіти

| Учасник | Звіт |
|---|---|
| Шульга Андрій Сергійович (Teamlead) | [Звіт Андрія](lab-reports/lab-08-report-andrii.md) |
| Грицюк Назар Олександрович (Developer) | [Звіт Назара](lab-reports/lab-08-report-nazar.md) |
| Смоляр Орест Миколайович (QA) | [Звіт Ореста](lab-reports/lab-08-report-orest.md) |

## Архітектура

~~~mermaid
flowchart LR
    Browser[Браузер :8080] --> Nginx[Nginx reverse proxy]
    Nginx -->|HTTP| Flask[Flask + Gunicorn :5000]
    Flask --> SQLite[(SQLite named volume)]
    Dev[Режим розробки :5000] --> FlaskDev[Flask development server]
    FlaskDev --> DevDB[(Окремий SQLite volume)]
~~~

У production браузер звертається до Nginx. Nginx обслуговує статичні файли та передає інші запити Flask-застосунку, запущеному через Gunicorn. SQLite зберігається у named volume. Режим розробки має окрему конфігурацію й окремий volume бази.

## Передумови

- Docker Desktop із запущеним Docker Engine;
- Docker Compose v2, команда docker compose;
- Git для отримання репозиторію.

## Швидкий запуск production

Виконуйте команди в PowerShell. Спершу отримайте проєкт і перейдіть у його теку:

~~~powershell
git clone https://github.com/The-Avangard/Lab-08.git
Set-Location Lab-08
~~~

Якщо репозиторій уже відкритий у VS Code, починайте з наступного кроку в його кореневій теці.

1. Створіть локальний файл змінних середовища:

   ~~~powershell
   Copy-Item .env.example .env
   ~~~

2. Відкрийте .env і задайте власне довге випадкове значення SECRET_KEY. Не додавайте .env до Git.
3. Зберіть образи та запустіть сервіси:

   ~~~powershell
   docker compose up --build -d
   ~~~

4. Відкрийте сайт: [http://localhost:8080](http://localhost:8080).

Сервіс web запускає застосунок через Gunicorn, а nginx приймає зовнішні HTTP-запити. Nginx чекає, поки web пройде перевірку готовності.

## Образ і причини вибору конфігурації

Фінальний образ `lab-08-web:latest` побудовано з `python:3.13-slim` у два етапи: `builder` встановлює production-залежності, `runtime` отримує готове віртуальне середовище та код. У Dockerfile список залежностей копіюється до коду, тому шар встановлення пакетів можна повторно використати при зміні лише файлів застосунку. `.dockerignore` не передає в контекст збірки локальне середовище, базу, кеші й `.env`. Gunicorn працює від непривілейованого користувача.

**Виміряний розмір 02.12.2026:** `261 349 718` байт, або **261,35 MB** у Docker Desktop. Це розмір саме зібраного `lab-08-web:latest`, а не заявлене скорочення відносно іншого образу. Перевірити на своєму комп’ютері:

~~~powershell
docker image inspect lab-08-web:latest --format '{{.Size}}'
docker images lab-08-web
~~~

SQLite розміщено у named volume, бо файл бази має переживати заміну контейнера. Production і development використовують різні volumes, щоб їхні дані не змішувалися. Nginx є єдиною зовнішньою точкою входу production і сам обслуговує статичні файли.

## Режим розробки

Для Flask development server, прямого порту 5000 та монтування файлів проєкту запустіть окрему конфігурацію:

~~~powershell
docker compose -f compose.dev.yaml up --build
~~~

Відкрийте [http://localhost:5000](http://localhost:5000). Development-конфігурація використовує окремий volume sqlite_data_dev, тож її база ізольована від production.

Зупинити development-сервіси: Ctrl+C або команда нижче, якщо вони запущені у фоні:

~~~powershell
docker compose -f compose.dev.yaml down
~~~

## Змінні середовища

| Змінна | Призначення | Значення |
|---|---|---|
| SECRET_KEY | Секретний ключ Flask для підпису сесій | Задайте у .env |
| DATABASE | Шлях до файла SQLite у контейнері | /app/data/database.db |
| FLASK_DEBUG | Режим налагодження Flask | 0 для production, 1 у dev |
| HTTP_PORT | Порт Nginx на комп’ютері | 8080; можна задати HTTP_PORT=8081 у .env |

Compose-файли задають шлях до SQLite та режим Flask для відповідного середовища. Файл [.env.example](.env.example) містить шаблон локальних змінних. Не використовуйте демонстраційний SECRET_KEY у реальному розгортанні.

## Стан сервісів і логи

~~~powershell
docker compose ps
docker compose logs -f web nginx
~~~

Перевірка застосунку доступна за адресою /health і підтверджує доступність застосунку та SQLite. У production для web налаштовано healthcheck і політику перезапуску unless-stopped. Для контейнерів налаштовано ротацію json-file логів з обмеженням розміру й кількості файлів.

### Підтверджені результати запуску

Перевірка 02.12.2026: `web` і `nginx` запущені, `web` має стан `healthy`; головна сторінка, каталог, демо API і статичний CSS відповідають HTTP 200. `/health` повернув `{"database":"connected","status":"healthy"}`. У Docker Desktop видно образ `lab-08-web` і volume `lab-08_sqlite_data`.

Чотири скриншоти цих результатів додано до репозиторію [комітом Андрія 3be1556](https://github.com/The-Avangard/Lab-08/commit/3be1556).

![Сервіси і логи у Docker Desktop](lab-reports/screenshots/Docker-report/docker-containers-logs.png)

| Образи | SQLite volume | Health check |
|---|---|---|
| ![Розмір образу](lab-reports/screenshots/Docker-report/docker-images.png) | ![Named volume](lab-reports/screenshots/Docker-report/docker-volumes.png) | ![Відповідь health](lab-reports/screenshots/Docker-report/health-check.png) |

## SQLite: збереження, резервування та відновлення

Production-база розташована у named volume sqlite_data, а не у файловій системі контейнера. Резервна копія створюється SQLite backup API, перевіряється через PRAGMA integrity_check і за замовчуванням зберігається в /app/data/backups у тому самому volume.

Створити резервну копію під час роботи застосунку:

~~~powershell
docker compose exec web python scripts/manage_database.py backup
~~~

Скрипт виведе шлях і назву файла. Для збереження копії поза Docker volume скопіюйте її у теку на комп’ютері:

~~~powershell
New-Item -ItemType Directory -Force backups
docker compose cp web:/app/data/backups/НАЗВА_ФАЙЛА.sqlite3 ./backups/
~~~

Якщо файл резервної копії збережений на комп’ютері, скопіюйте його назад у volume, поки web працює:

~~~powershell
docker compose exec web mkdir -p /app/data/backups
docker compose cp ./backups/НАЗВА_ФАЙЛА.sqlite3 web:/app/data/backups/
~~~

Потім зупиніть Flask, відновіть копію і запустіть сервіс знову:

~~~powershell
docker compose stop web
docker compose run --rm --no-deps web python scripts/manage_database.py restore /app/data/backups/НАЗВА_ФАЙЛА.sqlite3
docker compose start web
~~~

Перед заміною скрипт автоматично створює копію поточної бази з префіксом pre-restore. Файл відновлюється лише після перевірки цілісності. Зберігайте копії також поза Docker volume: видалення volume знищить і файли всередині нього. Команда docker compose down -v видаляє volumes; для звичайної зупинки використовуйте docker compose down без -v.

## Запуск тестів

Тести з попередньої лабораторної можна запускати локально у віртуальному середовищі. Залежності для розробки встановлюються окремо від production-залежностей:

~~~powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -v
~~~

## Усунення типових проблем

- **Команда docker не розпізнається.** Запустіть Docker Desktop і дочекайтеся готовності Docker Engine. Після встановлення перезапустіть термінал.
- **Порт 8080 зайнятий.** Додайте HTTP_PORT=8081 до .env, перезапустіть Compose і відкрийте http://localhost:8081.
- **Сайт показує 502 Bad Gateway.** Перевірте docker compose ps та docker compose logs web nginx. Переконайтеся, що web має стан healthy.
- **Зміни коду не з’явилися у production.** Перезберіть образ командою docker compose up --build -d. У development файли проєкту монтуються безпосередньо.
- **Застосунок не може відкрити базу.** Перевірте змінну DATABASE і підключення volume sqlite_data до /app/data. Для пошкодженої бази відновіть перевірену резервну копію.

## Основні файли

| Файл або тека | Призначення |
|---|---|
| Dockerfile | Багатоетапна збірка на slim-образі; production запускається непривілейованим користувачем через Gunicorn |
| compose.yaml | Production-сервіси Flask і Nginx, healthcheck, named volume, restart policy та ротація логів |
| compose.dev.yaml | Development-конфігурація з Flask server, монтуванням коду й окремою базою |
| nginx.conf | Reverse proxy до Flask і обслуговування статичних файлів |
| scripts/manage_database.py | Ручне створення та відновлення SQLite backup |
| .env.example | Шаблон локальних змінних середовища |
| requirements.txt | Production-залежності |
| requirements-dev.txt | Інструменти розробки й тестування |
| app.py, models.py, routes/ | Flask-застосунок, моделі та маршрути |
| lab-reports/ | Індивідуальні звіти |

## Розподіл внеску

- **Грицюк Назар Олександрович** — підготовка Flask-застосунку й багатоетапного Docker-образу.
- **Шульга Андрій Сергійович** — Compose-конфігурації, Nginx reverse proxy та коміт зі скриншотами результатів.
- **Смоляр Орест Миколайович** — скрипт резервування/відновлення SQLite та документація.

## Висновок

Команда контейнеризувала Flask-магазин і налаштувала запуск двох production-сервісів однією командою Compose. Перевірка підтвердила роботу Nginx, Gunicorn, SQLite та healthcheck. Багатоетапний slim-образ має виміряний розмір 261,35 MB; named volume зберігає дані після пересоздання контейнера, а backup-скрипт дає змогу створити й відновити перевірену копію. Для надійного зберігання резервні копії слід також виносити за межі Docker volume.