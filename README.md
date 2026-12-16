# BookStore & Warehouse

**English** | [Українська](README.uk.md)

A Python backend portfolio project consisting of an online bookstore and a separate inventory management service. Developed as part of the Hillel training program.

## Features

- Book catalog, search and category filtering
- User registration, authentication and staff-only catalog management
- Shopping cart, orders, Stripe Checkout and email notifications
- REST API with JWT authentication and Swagger documentation
- Separate warehouse service with stock management and role-based permissions
- HTTP client for querying warehouse stock
- Redis caching, Celery background tasks and scheduled jobs
- English and Ukrainian bookstore interface
- Automated tests and GitHub Actions

## Architecture

```mermaid
flowchart TD
    Browser --> Nginx
    Nginx --> BookStore
    BookStore --> PostgreSQL
    BookStore --> Redis
    Redis --> Celery
    BookStore -->|HTTP client / JWT| Warehouse
    Warehouse --> WarehouseDB[(Warehouse PostgreSQL)]
```

The services have separate databases. The warehouse API allows authenticated users to read stock and administrators to manage it.

## Tech stack

Python 3.12, Django, Django REST Framework, PostgreSQL, Redis, Celery, JWT, Stripe, Docker Compose, Gunicorn, Nginx, pytest, Factory Boy and GitHub Actions.

## Local setup

Requirements: Git, Docker and Docker Compose.

```bash
git clone https://github.com/Shun2710/BookStore.git
cd BookStore
cp .env.example .env
```

On Windows PowerShell, use `Copy-Item .env.example .env` instead of `cp`.

Edit `.env` and replace the placeholder secrets and database passwords with your own local values. Stripe test credentials are optional unless testing payments. Never commit real credentials.

```bash
docker compose up -d --build
docker compose ps
docker compose exec web python manage.py createsuperuser
docker compose exec warehouse python manage.py createsuperuser
```

## Local endpoints

| Service | URL |
|---|---|
| BookStore | http://localhost:8000/ |
| BookStore Swagger | http://localhost:8000/api/docs/ |
| BookStore health check | http://localhost:8000/health/ |
| Warehouse Swagger | http://localhost:8001/api/docs/ |
| Warehouse stock API | http://localhost:8001/api/stocks/ |

These are intended local endpoints, not a hosted demo.

## Testing

```bash
docker compose exec web pytest books accounts --cov=books --cov=accounts --cov-report=term-missing -q
docker compose exec warehouse python manage.py test inventory
```

Verified locally: **66 BookStore tests and 5 Warehouse tests passed**. Coverage for `books` and `accounts` was 96%, including test files. [GitHub Actions: successful lint, tests and Docker build](https://github.com/Shun2710/BookStore/actions/runs/49683923912). Live Stripe payment flow was not verified.

Stop the services with `docker compose down`.

## Development notes

This is an educational portfolio project, not a production-ready commerce system. AI was used as a development assistant for code review, tests and documentation. The original development records are available in [AI_REVIEW.md](AI_REVIEW.md) and [AI_PROMPTS.md](AI_PROMPTS.md).

## Screenshots

### Book catalog
![Book catalog](docs/screenshots/catalog.png)

### Shopping cart
![Shopping cart](docs/screenshots/cart.png)

### Swagger API
![Swagger API](docs/screenshots/swagger.png)
