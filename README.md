# Bazaarche — High-Concurrency Multi-Vendor Marketplace Backend

**Bazaarche** is a high-performance, asynchronous REST API backend for a multi-vendor marketplace, built with **FastAPI**, **PostgreSQL (`asyncpg`)**, and **Redis**. It follows a decoupled **Repository → Service → Router** architecture with raw parameterized SQL for full control over indexing, query plans, caching, and transactional concurrency.

---

## Key Features

* **Security & Auth:** Memory-hard **Argon2id** password hashing, stateless **JWT** (`PyJWT`) authentication, OAuth2 Password Bearer flow, and role/owner authorization guards.
* **Multi-Vendor Catalog:** Full CRUD for vendor stores and products with unique slugs, soft deletes, dynamic parameterized filtering, whitelisted sorting, and `pg_trgm` substring search.
* **Atomic Wallet & Checkout:** Immutable signed transaction ledger (`wallet_transactions`), pessimistic row-level locking (`SELECT ... FOR UPDATE`), deterministic ascending lock ordering to prevent deadlocks, and two-layer idempotency (`idempotency_key`).
* **Shopping Cart & Ratings:** Persistent cart with PostgreSQL `UPSERT` and live stock validation, plus atomic, idempotent 1–5 product ratings with automatic aggregate recalculation.
* **Redis Cache-Aside Layer:** Versioned list keys (zero `KEYS`/`SCAN` invalidation), negative caching for `404` responses, fail-open timeouts, and distributed locking (`use_lock=True`) against cache stampedes.
* **High-Concurrency Resilience:** Multi-worker execution (`--workers 4`), `asyncio.to_thread` offloading for CPU-bound password operations, and fail-fast DB pool timeouts (`pool.acquire(timeout=2.0)`).

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Framework** | FastAPI (Python 3.x), Uvicorn |
| **Database** | PostgreSQL (`asyncpg` connection pool, raw SQL migrations, `pg_trgm`) |
| **Caching** | Redis (`redis.asyncio`, `redis:7-alpine`) |
| **Validation & Settings** | Pydantic v2, Pydantic Settings |
| **Auth & Security** | Argon2id (`argon2-cffi`), JWT (`PyJWT`), OAuth2 Bearer |
| **Load Testing** | Locust |
| **Infrastructure** | Docker & Docker Compose |

---

## Architecture & Project Structure

```text
bazaarche/
├── app/
│   ├── api/
│   │   ├── dependencies.py      # DB pool acquisition (fail-fast) & JWT auth guards
│   │   └── v1/                  # Versioned REST routers (auth, users, vendors, products, cart, wallet, orders)
│   ├── core/
│   │   ├── cache.py             # Redis CacheService (versioning, negative cache, lock)
│   │   ├── config.py            # Environment & pool settings
│   │   ├── exceptions.py        # AppException hierarchy & uniform error payloads
│   │   ├── permissions.py       # ensure_owner_or_admin authorization guard
│   │   ├── redis_client.py      # Async Redis client lifecycle
│   │   └── security.py          # Argon2id & JWT helpers
│   ├── db/
│   │   ├── migrations/          # Sequential raw SQL schema & index migrations (001–005)
│   │   └── session.py           # asyncpg connection pool management
│   ├── repositories/            # Raw parameterized SQL data access layer
│   ├── schemas/                 # Pydantic v2 request/response DTOs
│   ├── services/                # Business logic, transactions & cache policies
│   └── main.py                  # FastAPI entrypoint, lifespan hooks & health check
├── load_tests/
│   └── locustfile.py            # 80/20 read-write load test profile (BrowsingUser / BuyerUser)
├── docs/
│   ├── performans/              # 4-stage Locust charts, stats & benchmark reports
│   └── phases/                  # Detailed engineering logs (Phase 1 to Phase 12)
└── docker-compose.yml           # PostgreSQL & Redis services
```

---

## API Overview (`/api/v1`)

| Module | Base Path | Key Endpoints |
| :--- | :--- | :--- |
| **Auth** | `/api/v1/auth` | `POST /register`, `POST /login` |
| **Users** | `/api/v1/users` | `GET /me`, `PATCH /me`, `DELETE /me` |
| **Vendors** | `/api/v1/vendors` | `POST /`, `GET /` (with `?q=`), `GET /me`, `GET /{slug}`, `PATCH /{vendor_id}`, `DELETE /{vendor_id}` |
| **Products** | `/api/v1/products` | `POST /`, `GET /` (search/filter/sort), `GET /me`, `GET /{product_id}`, `PATCH /{product_id}`, `DELETE /{product_id}`, `PUT /{product_id}/rating` |
| **Cart** | `/api/v1/cart` | `POST /items`, `GET /`, `PATCH /items/{product_id}`, `DELETE /items/{product_id}`, `DELETE /` |
| **Wallet** | `/api/v1/wallet` | `POST /topup`, `GET /balance`, `GET /transactions` |
| **Orders** | `/api/v1/orders` | `POST /checkout`, `GET /`, `GET /{order_id}` |
| **Health** | `/health` | `GET /health` (reports API & Redis status) |

Interactive API documentation is available at `/docs` (Swagger UI) when the server is running.

---

## Performance Benchmarks (1,000 Concurrent Users, Local)

All benchmarks were executed locally using Locust (80% browsing / 20% authenticated checkout & rating) against a seeded dataset of **6,000 users**, **5,000 vendors**, and **50,000 products**.

| Stage | Average | Median (P50) | P95 | P99 | RPS | Failures |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Initial Baseline** | `9,629ms` | `10,000ms` | `26,000ms` | `30,000ms` | `~69.6` | `0` |
| **2. DB Indexing** | `4,569ms` | `4,400ms` | `15,000ms` | `24,000ms` | `~133.8` | `0` |
| **3. Redis Caching** | `3,414ms` | `480ms` | `19,000ms` | `48,000ms` | `~163.5` | `0` |
| **4. Final Tuning** | **`1,746ms`** | **`1,100ms`** | **`2,900ms`** | **`20,000ms`** | **`~161.9`** (peak `~245`) | **`288`** (`~0.80%`) |

* `POST /orders/checkout` processed **1,306 requests with 0 failures** (`P50: 1,300ms`, `P95: 2,600ms`).
* Under **500 concurrent users**, the system consistently responds in **under 1 second**.
* For charts and deep-dive analysis, see [`docs/performans/performans.md`](docs/performans/performans.md).

---

## Getting Started (Local Development)

### 1. Start Infrastructure (PostgreSQL & Redis)
```bash
docker compose up -d
```

### 2. Configure Environment & Install Dependencies
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file matching the settings defined in `app/core/config.py` (database host/port `127.0.0.1:5439`, credentials, JWT secret, and Redis settings).

### 3. Apply Database Migrations
Run the sequential SQL files inside `app/db/migrations/` (`001` through `005`) against your PostgreSQL database.

### 4. Run the Server
```bash
# Development
uvicorn app.main:app --reload

# Multi-worker benchmark mode
uvicorn app.main:app --workers 4
```

Verify health: `GET http://127.0.0.1:8000/health`.

---

## Engineering Documentation (Phase-by-Phase)

Detailed architectural decisions, trade-offs, SQL strategies, and verification checklists are documented per phase:

* [Phase 1: Infrastructure, Database & Project Foundation](docs/phases/phase-01-infra.md)
* [Phase 2: Security & Stateless JWT Authentication](docs/phases/phase-02-auth.md)
* [Phase 3: Users/Auth Separation, Core Exceptions & Schema Migrations](docs/phases/phase-03-users-auth-refactor.md)
* [Phase 4: Vendors Module & Ownership Authorization](docs/phases/phase-04-vendors.md)
* [Phase 5: Products Module, Dynamic Search & Core Hardening](docs/phases/phase-05-products.md)
* [Phase 6: Wallet & Transaction Ledger Module](docs/phases/phase-06-wallet.md)
* [Phase 7: Shopping Cart Module](docs/phases/phase-07-cart.md)
* [Phase 8: Orders Module & Atomic Checkout](docs/phases/phase-08-order.md)
* [Phase 9: Load Testing & Baseline Performance Report](docs/phases/phase-09-load-testing.md)
* [Phase 10: Database Indexing, Product Ratings & Vendor Search](docs/phases/phase-10-db-indexing-and-product-rating.md)
* [Phase 11: Redis Cache-Aside Layer](docs/phases/phase-11-cache-and-redis.md)
* [Phase 12: Final Performance Tuning & High-Concurrency Stabilization](docs/phases/phase-12-performance-tuning.md)