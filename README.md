# Property Listings API (LYP 2.0)

> One FastAPI service replacing 44+ legacy PHP endpoints for hotel and rental property management.

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.124-009688?logo=fastapi&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-validation-E92063?logo=pydantic&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-database-4479A1?logo=mysql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-cache-DC382D?logo=redis&logoColor=white)
![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-observability-425CC7?logo=opentelemetry&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![CircleCI](https://img.shields.io/badge/CircleCI-CI-343434?logo=circleci&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-tests-0A9EDC?logo=pytest&logoColor=white)

## Overview

Property Listings API is a FastAPI backend that consolidates more than 44 legacy PHP endpoints into a small set of REST APIs for managing hotels, vacation rentals and multi-unit properties. A single section-based interface saves, updates and fetches every part of a listing: property types, bed types, location, facilities, rules, amenities, images, description, pricing and the availability calendar.

The service uses a layered design (routes, services, MySQL repository). Write requests are protected by Redis-backed idempotency. Payloads are validated against cached bootstrap reference data, and requests are authenticated with per-environment API keys. The repo also ships with a code-quality toolchain, pytest tests and a CircleCI pipeline.

## Features

- **Section-based property save.** `POST /v1/properties` creates or updates a listing one section at a time: property types, bed types, location, facilities, rules, amenities, images, description, pricing and availability calendar.
- **Fetch and patch.** `GET` and `PATCH` on `/v1/properties/{product_id}` retrieve a listing and apply operations such as publish/unpublish.
- **Idempotent writes.** The `Idempotency-Key` header, backed by Redis, stops repeated write requests from creating duplicates.
- **API-key authentication.** The `x-api-key` header is checked against per-environment keys.
- **Bootstrap-driven validation.** Reference data is loaded and cached, then used to validate incoming payloads. Setup and refresh endpoints manage the cache.
- **MySQL repository layer.** Parameterized SQL, a database manager and a SQL script module, plus an `init.sql` for local setup.
- **Observability.** Health and metrics endpoints, structured logging, request middleware and OpenTelemetry dependencies.
- **Core utilities.** Custom exceptions, standardized responses and validation helpers.
- **Multi-environment configuration.** Local, staging and production settings are selected with `ENV` or `DB_ENV`. A fake in-memory repository (`USE_FAKE_REPO`) is available for testing.
- **Quality tooling.** A custom quality-check CLI, Makefile targets, pre-commit hooks (flake8, pylint, isort) and a CircleCI pipeline.

## Architecture

A layered monolithic REST API with Redis as a cache sidecar. The FastAPI app and its middleware handle authentication and idempotency, then pass validated requests to a service layer. The service layer reads and writes through a MySQL repository.

```mermaid
flowchart LR
    subgraph sg1["Client"]
        n_client["API Client"]
    end
    subgraph sg2["Backend"]
        n_api["FastAPI app and middleware"]
        n_auth["API key auth"]
        n_svc["Listings and bootstrap services"]
        n_repo["MySQL repository"]
    end
    subgraph sg3["Data"]
        n_mysql[("MySQL")]
        n_redis[/"Redis"/]
    end
    n_client -->|HTTP with x-api-key and Idempote| n_api
    n_api -->|verify key| n_auth
    n_api -->|idempotency check| n_redis
    n_api -->|validated request| n_svc
    n_svc -->|read/write listing| n_repo
    n_repo -->|parameterized SQL| n_mysql
    n_svc -->|bootstrap cache| n_redis
```

**How it works**

1. A client sends an HTTP request with `x-api-key` and, for writes, an `Idempotency-Key` header.
2. The app verifies the API key. Middleware handles logging and error formatting.
3. For write requests, Redis is checked so a repeated key does not create a duplicate.
4. The listings service validates the payload against cached bootstrap data.
5. The MySQL repository runs parameterized SQL to read or write the listing.

Docker Compose runs the API alongside Redis. MySQL is external.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python |
| Framework | FastAPI, Starlette, Pydantic |
| Database | MySQL (mysql-connector-python) |
| Cache / idempotency | Redis |
| Observability | OpenTelemetry, structured logging |
| Infrastructure | Docker, Docker Compose |
| CI | CircleCI |
| Testing | pytest |
| Tooling | flake8, pylint, isort, pre-commit |

## Project Structure

```
.
├── app/
│   ├── main.py              # FastAPI app and routes
│   ├── config.py            # Environment-based settings
│   ├── constants.py         # Endpoint paths and constants
│   ├── cache_service.py
│   ├── bootstrap_constants.py
│   ├── api/
│   │   ├── auth.py
│   │   ├── redis_idempotency.py
│   │   ├── schemas.py
│   │   ├── validators.py
│   │   ├── services/        # listings_service, bootstrap_service
│   │   └── repos/           # mysql_repo
│   ├── core/                # logging, middleware, exceptions, response
│   └── db/                  # db_manager, sql_scripts
├── environments/
├── scripts/quality_check.py
├── tests/
├── Dockerfile
├── docker-compose.yml
├── init.sql
├── Makefile
└── .circleci/config.yml
```

## Getting Started

### Prerequisites

- Python 3.x
- Docker and Docker Compose
- A MySQL database (external; Compose does not start one)
- Redis

### Installation

```bash
git clone https://github.com/zain-mirza-1060/property-listings-api.git
cd property-listings-api
pip install -r requirements.txt
cp .env.example .env
```

### Environment Variables

| Variable | Description | Required |
| --- | --- | --- |
| `ENV` | Environment name (local, test, staging, production) | Yes |
| `DB_ENV` | Selects the database environment | No |
| `MYSQL_DB_HOST` | MySQL host | Yes |
| `MYSQL_DB_PORT` | MySQL port | No |
| `MYSQL_DB_NAME` | MySQL database name | Yes |
| `MYSQL_DB_USERNAME` | MySQL user | Yes |
| `MYSQL_DB_PASSWORD` | MySQL password | Yes |
| `REDIS_URL` | Redis connection URL | Yes |
| `DEV_API_KEY` | API key for the dev environment | Yes |
| `STAGING_API_KEY` | API key for staging | No |
| `PRODUCTION_API_KEY` | API key for production | No |
| `USE_FAKE_REPO` | Use an in-memory fake repository instead of MySQL | No |
| `LOG_LEVEL` | Logging level | No |
| `CACHE_TTL` | Cache TTL in seconds | No |
| `DB_POOL_SIZE` | DB connection pool size | No |
| `CN_API_TOKEN` | Docker build arg passed from Compose | No |

### Running locally

With Docker Compose:

```bash
docker-compose up -d
```

Or run the app directly (check the Dockerfile for the exact entrypoint):

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Point the MySQL variables at an external instance, or load `init.sql` into a local one. Then open:

- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health
- Metrics: http://localhost:8000/metrics

### Running tests

```bash
make test
make test-coverage
```

### Building

```bash
docker-compose build
```

## Usage

Save a section of a property (writes should include an idempotency key):

```bash
curl -X POST http://localhost:8000/v1/properties \
  -H "x-api-key: $DEV_API_KEY" \
  -H "Idempotency-Key: unique-request-id" \
  -H "Content-Type: application/json" \
  -d '{"section": "property_types", "product_id": 12345, "payload": {}}'
```

Publish a listing:

```bash
curl -X PATCH http://localhost:8000/v1/properties/12345 \
  -H "x-api-key: $DEV_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"op": "publish_unpublish", "payload": {"status": "Publish"}}'
```

Fetch a listing:

```bash
curl http://localhost:8000/v1/properties/12345 -H "x-api-key: $DEV_API_KEY"
```

Other endpoints: `GET /property_bootstrap`, `POST /lyp_cache/setup` and `POST /lyp_cache/refresh`. The `payload` shape for each section is defined in `app/api/schemas.py`.

## License

Released under the MIT License, see [LICENSE](LICENSE).
