# Phase 2: Security & Stateless JWT Authentication

**Status:** Completed

**Objective:** Implement secure user registration, memory-hard password hashing, stateless JWT authentication, and protected profile retrieval aligned with OAuth2 Bearer standards.

## 1. Security Architecture

| Component | Implementation | Rationale |
| --- | --- | --- |
| **Password Hashing** | **Argon2id** (`argon2-cffi`) | Memory-hard algorithm resistant to GPU/ASIC brute-force and side-channel attacks. |
| **Session Management** | **JWT** (`PyJWT`) | Stateless token-based authentication suited for horizontal scaling and decoupled clients. |
| **Auth Flow** | **OAuth2 Password Bearer** | Native integration with Swagger UI (`/docs`) Authorize modal and standard REST clients. |
| **DTO Validation** | **Pydantic v2** | Strict schema separation; `password_hash` is excluded from all outbound API responses. |

## 2. Authentication Flow

1. **Registration (`POST /api/v1/auth/register`):** Validates input schema, checks username/email uniqueness, hashes the raw password with Argon2id, and persists the user record in PostgreSQL.
2. **Login (`POST /api/v1/auth/login`):** Accepts OAuth2 form data (`username`, `password`), verifies the credential against the stored Argon2id digest, and issues a signed JWT containing `sub` (user ID) and `exp` (expiration) claims.
3. **Authorized Requests (`GET /api/v1/auth/me`):** Extracts the Bearer token via `OAuth2PasswordBearer`, validates the signature and expiration, queries the user by ID from PostgreSQL, and returns the flat `UserResponse`.

## 3. Implemented Endpoints (`/api/v1/auth`)

| Method | Endpoint | Auth Required | Status | Description |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | No | `201 Created` | Validates uniqueness, hashes password with Argon2id, creates user record. |
| `POST` | `/api/v1/auth/login` | No | `200 OK` | Verifies OAuth2 form credentials and returns a signed JWT access token. |
| `GET` | `/api/v1/auth/me` | Yes (`Bearer`) | `200 OK` | Decodes JWT, fetches active user from PostgreSQL, returns `UserResponse`. |

## 4. Core Layer Breakdown

* **`app/core/security.py`:** Encapsulates Argon2id hashing/verification helpers and JWT encoding/decoding with expiration validation.
* **`app/repositories/user_repo.py`:** Raw parameterized SQL queries (`asyncpg`) for creating user records and performing lookups by `id`, `username`, and `email`.
* **`app/schemas/auth.py`:** Pydantic v2 request/response models enforcing input constraints and response filtering.
* **`app/services/auth_service.py`:** Orchestrates conflict checks, credential verification, and access token issuance.
* **`app/api/dependencies.py`:** Configures `oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")` and implements the `get_current_user` dependency, returning `dict(user)` for downstream routers.
* **`app/api/v1/auth.py`:** Thin HTTP router delegating business logic to `auth_service`.

## 5. Issues Resolved During Phase 2

1. **Swagger Authorize 404 Alignment:** Synced the FastAPI router prefix (`/api/v1`) in `app/main.py` with the `tokenUrl` specified in `OAuth2PasswordBearer`.
2. **Profile Response Validation Error (`GET /me`):** `get_current_user` initially returned `dict(user=user)` instead of `dict(user)`, causing a Pydantic `ResponseValidationError` against flat `UserResponse` fields. Resolved by returning the flattened dictionary directly.
3. **Token Error Handling Hardening:** Replaced narrow `(jwt.ExpiredSignatureError, ValueError)` catching with `(jwt.InvalidTokenError, ValueError)` so malformed or tampered tokens cleanly return `401 Unauthorized` instead of unhandled `500` errors.

## 6. Verification Checklist

* [x] User registration persists Argon2id-hashed passwords and rejects duplicate usernames/emails.
* [x] Login endpoint returns a valid signed JWT access token with expiration.
* [x] Swagger UI **Authorize** modal successfully fetches and attaches the `Bearer` token.
* [x] `GET /api/v1/auth/me` returns `200 OK` with user profile fields (excluding `password_hash`).
* [x] Invalid, expired, or tampered tokens return `401 Unauthorized` with `WWW-Authenticate: Bearer`.