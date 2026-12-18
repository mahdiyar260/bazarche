# Phase 1: Infrastructure, Database & Project Foundation

**Status:** Completed  
**Objective:** Establish a clean, production-oriented layered backend foundation using FastAPI, containerized PostgreSQL, asynchronous connection pooling (`asyncpg`), and centralized configuration management.

---

## 1. Architecture & Directory Structure

The project follows a decoupled **Repository -> Service -> Router** architecture to maintain strict separation of concerns, keep business logic independent of the HTTP transport layer, and make future testing and scaling straightforward:

```text
bazaarche/
├── app/
│   ├── api/
│   │   ├── dependencies.py    # Dependency injection (DB pool connections, Auth guards)
│   │   └── v1/                # Versioned API routers (e.g., auth.py)
│   ├── core/
│   │   └── config.py          # Environment variables & Pydantic settings
│   ├── db/
│   │   ├── migrations/        # Versioned raw SQL schema scripts
│   │   └── session.py         # asyncpg connection pool lifecycle management
│   ├── repositories/          # Raw parameterized SQL data access layer
│   ├── schemas/               # Pydantic request/response DTOs
│   ├── services/              # Core domain & business logic layer
│   └── main.py                # FastAPI application entrypoint & lifespan hooks
├── docs/
│   └── phases/                # Phase-by-phase engineering logs & technical reports
├── docker-compose.yml         # Local containerized PostgreSQL service
├── requirements.txt           # Python dependencies
└── .gitignore                 # Excluded virtualenvs, secrets, caches, and IDE files
```

---

## 2. Key Technical Decisions

### 2.1 Why `asyncpg` Instead of an ORM?
- **Full SQL Control:** Enables precise control over query plans, indexing strategies, complex `JOIN`s, and pessimistic row-level locking (`SELECT ... FOR UPDATE`) needed for marketplace inventory and wallet concurrency.
- **High Throughput:** Eliminates ORM object-hydration overhead, delivering lower latency and higher concurrency under heavy load.
- **Security by Design:** Enforces explicit positional parameterized queries (`$1, $2, ...`), neutralizing SQL injection vulnerabilities at the driver level.

### 2.2 Asynchronous Connection Pooling & Lifespan
- Managed centrally inside FastAPI's `lifespan` async context manager in `app/main.py`.
- The `asyncpg.Pool` is initialized once at application startup and closed gracefully upon shutdown.
- Each incoming request receives an isolated connection via the `get_db()` generator dependency (`async with pool.acquire() as conn: yield conn`), guaranteeing connections are always returned to the pool even if an exception occurs.

### 2.3 Containerized Database Setup
- PostgreSQL runs as a managed service in `docker-compose.yml` backed by a named persistent volume so schema and data survive container restarts.
- Exposed on `127.0.0.1:5439` on the host machine to avoid conflicts with any existing local PostgreSQL instances on the default port `5432`.

### 2.4 Configuration & Secret Hygiene
- Runtime settings (database host, port, credentials, JWT secrets) are loaded via Pydantic Settings in `app/core/config.py`.
- Local secrets (`.env`), virtual environments (`venv/`), bytecode caches (`__pycache__/`, `*.py[cod]`), and IDE directories (`.idea/`, `.vscode/`) are strictly excluded via `.gitignore`.

---

## 3. Initial Database Schema (`users`)

The first migration establishes the core `users` table, designed from the start to support downstream marketplace features (regional filtering via `city` and internal ledger operations via `wallet_balance`):

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `SERIAL / BIGSERIAL` | `PRIMARY KEY` | Unique internal user identifier |
| `username` | `VARCHAR` | `UNIQUE, NOT NULL` | Login handle and public display identifier |
| `email` | `VARCHAR` | `UNIQUE, NOT NULL` | Contact address and unique account key |
| `password_hash` | `TEXT` | `NOT NULL` | Argon2id password hash (never exposed in API responses) |
| `city` | `VARCHAR` | `NOT NULL` | City field for location-based filtering |
| `wallet_balance` | `BIGINT / NUMERIC` | `DEFAULT 0` | Current cached wallet balance for marketplace purchases |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT NOW()` | Timezone-aware UTC account creation timestamp |

---

## 4. Issues Resolved During Phase 1
1. **PostgreSQL Socket / Connection Errors:** Standardized host binding to `127.0.0.1` and explicit port `5439` to eliminate local socket ambiguity and port conflicts.
2. **Authentication Failures:** Aligned Docker Compose environment credentials with the application's `.env` configuration.
3. **Repository Hygiene:** Cleaned up tracked/ignored files and standardized `.gitignore` rules prior to committing Phase 1.

---

## 5. Verification Checklist
- [x] PostgreSQL container runs cleanly via Docker Compose with persistent volume storage.
- [x] Environment variables are validated at startup via `app/core/config.py`.
- [x] `asyncpg` connection pool opens during FastAPI startup and closes cleanly on shutdown.
- [x] Initial `users` table migration applies cleanly without errors.
- [x] `.env`, `venv/`, and cache artifacts are excluded from Git tracking.