# BookStore & Warehouse

[English](README.md) | **Українська**

Портфоліо-проєкт Python backend, що складається з інтернет-магазину книг та окремого сервісу складського обліку. Розроблений у межах навчання в Hillel.

## Функціональність

- Каталог книг, пошук і фільтрація за категоріями
- Реєстрація, автентифікація та керування каталогом працівниками
- Кошик, замовлення, Stripe Checkout та email-сповіщення
- REST API з JWT-автентифікацією та документацією Swagger
- Окремий складський сервіс із керуванням залишками та правами доступу
- HTTP-клієнт для отримання складських залишків
- Кешування Redis, фонові та заплановані завдання Celery
- Англійський та український інтерфейс магазину
- Автоматизовані тести та GitHub Actions

## Архітектура

```mermaid
flowchart TD
    Browser --> Nginx
    Nginx --> BookStore
    BookStore --> PostgreSQL
    BookStore --> Redis
    Redis --> Celery
    BookStore -->|HTTP / JWT| Warehouse
    Warehouse --> WarehouseDB[(Warehouse PostgreSQL)]
```

Сервіси мають окремі бази даних. Авторизовані користувачі можуть переглядати залишки, а адміністратори — керувати ними.

## Технології

Python 3.12, Django, Django REST Framework, PostgreSQL, Redis, Celery, JWT, Stripe, Docker Compose, Gunicorn, Nginx, pytest, Factory Boy та GitHub Actions.

## Локальний запуск

Необхідні Git, Docker та Docker Compose.

```bash
git clone https://github.com/Shun2710/BookStore.git
cd BookStore
cp .env.example .env
```

У Windows PowerShell замість `cp` можна використати `Copy-Item .env.example .env`.

Замініть шаблонні секретні ключі та паролі у файлі `.env` власними локальними значеннями. Тестові ключі Stripe потрібні для перевірки платежів. Не додавайте справжні секрети до Git.

```bash
docker compose up -d --build
docker compose ps
docker compose exec web python manage.py createsuperuser
docker compose exec warehouse python manage.py createsuperuser
```

## Локальні адреси

| Сервіс | URL |
|---|---|
| BookStore | http://localhost:8000/ |
| Swagger BookStore | http://localhost:8000/api/docs/ |
| Перевірка стану BookStore | http://localhost:8000/health/ |
| Swagger Warehouse | http://localhost:8001/api/docs/ |
| API залишків | http://localhost:8001/api/stocks/ |

Це локальні адреси, а не опублікована демоверсія.

## Тестування

```bash
docker compose exec web pytest books accounts --cov=books --cov=accounts --cov-report=term-missing -q
docker compose exec warehouse python manage.py test inventory
```

Локально підтверджено: **66 тестів BookStore та 5 тестів Warehouse пройдено успішно**. Покриття `books` та `accounts` — 96%, включно з файлами тестів. [GitHub Actions: успішні перевірки коду, тести та збірка Docker](https://github.com/Shun2710/BookStore/actions/runs/49683923912). Реальний платіжний сценарій Stripe не перевірено.

Для зупинки сервісів використайте `docker compose down`.

## Примітки щодо розробки

Це навчальний портфоліо-проєкт, а не готова до промислової експлуатації система. ШІ використовувався як помічник для аналізу коду, тестів та документації. Початкові матеріали збережено у [AI_REVIEW.md](AI_REVIEW.md) та [AI_PROMPTS.md](AI_PROMPTS.md).

## Скриншоти

### Каталог книг
![Каталог](docs/screenshots/catalog.png)

### Кошик
![Кошик](docs/screenshots/cart.png)

### Swagger API
![Swagger API](docs/screenshots/swagger.png)
