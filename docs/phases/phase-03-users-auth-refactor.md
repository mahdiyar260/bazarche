# Phase 3: Users/Auth Separation, Core Exceptions & Schema Migrations

**Status:** Completed  
**Objective:** Decouple user profile management from authentication, introduce a centralized exception hierarchy and reusable authorization guards, and extend the database schema to support roles, soft deletes, and audit timestamps.

---

## 1. Architecture & Files Changed

Following the **Repository -> Service -> Router** pattern, user management was extracted into its own dedicated module while `auth` remained focused solely on registration and login, reusing `user_repo` to avoid duplicating queries:

```text
bazaarche/
├── app/
│   ├── api/v1/
│   │   ├── auth.py              # Focused on /register and /login
│   │   └── user.py              # New /api/v1/users (/me CRUD)
│   ├── core/
│   │   ├── exceptions.py        # Centralized AppException hierarchy
│   │   └── permissions.py       # Reusable ensure_owner_or_admin guard
│   ├── db/migrations/
│   │   └── 002_add_updated_at_role_and_soft_delete.sql
│   ├── repositories/
│   │   └── user_repo.py         # Extended with update_user & deactivate_user
│   ├── schemas/
│   │   ├── auth_schema.py       # Renamed from auth.py; auth DTOs only
│   │   └── user_schema.py       # UserUpdateRequest, UserDeleteRequest, UserResponse
│   ├── services/
│   │   ├── auth_service.py      # Uses user_repo & checks is_active on login
│   │   └── user_service.py      # User lookup, update, and password-confirmed soft delete
│   └── main.py                  # Global AppException handler & user_router registration
```

---

## 2. Key Technical Decisions

### 2.1 Separating `Users` from `Auth` (Without `auth_repo`)
- **`auth`** handles only authentication workflows (`POST /register`, `POST /login`) and delegates database reads/writes to `user_repo`.
- No `auth_repo.py` is created yet since authentication has no dedicated database tables (e.g., refresh tokens or password resets); reusing `user_repo` keeps the codebase DRY.
- **`users`** owns authenticated user profile operations (`GET`, `PATCH`, `DELETE /me`).

### 2.2 Centralized Error Handling (`AppException`)
- Added `AppException` and semantic subclasses in `app/core/exceptions.py`:
  - `NotFoundError` (`404`)
  - `ConflictError` (`409`)
  - `PermissionDeniedError` (`403`)
  - `UnauthorizedError` (`401`)
- Registered a global exception handler in `app/main.py` that returns a uniform JSON payload (`error`, `message`, `path`).

### 2.3 Authorization Guards & Password-Confirmed Soft Delete
- Added `ensure_owner_or_admin` in `app/core/permissions.py` to centralize ownership checks across services.
- User deletion is implemented as a soft delete (`is_active = FALSE`, `updated_at = NOW()`) and requires current password verification via `verify_password`.
- `login_user` checks `user["is_active"]` to prevent deactivated accounts from authenticating.

---

## 3. API Endpoints Affected

| Method | Path | Auth | Response Model | Status | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | `UserResponse` | `201` | Register a new user account |
| `POST` | `/api/v1/auth/login` | Public | `TokenResponse` | `200` | Authenticate active user and issue JWT |
| `GET` | `/api/v1/users/me` | Required | `UserResponse` | `200` | Retrieve the authenticated user's profile |
| `PATCH` | `/api/v1/users/me` | Required | `UserResponse` | `200` | Update username, email, or city (checks uniqueness) |
| `DELETE` | `/api/v1/users/me` | Required | `UserResponse` | `200` | Soft-delete account (requires password confirmation) |

---

## 4. Database Schema Updates (`002_add_updated_at_role_and_soft_delete.sql`)

| Table | Column Added | Type & Default | Purpose |
| :--- | :--- | :--- | :--- |
| `users` | `role` | `VARCHAR(20) NOT NULL DEFAULT 'user'` | Role-based access (`admin` override support) |
| `users` | `is_active` | `BOOLEAN NOT NULL DEFAULT TRUE` | Soft-delete flag checked on login and mutations |
| `users` | `updated_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Last profile modification timestamp |
| `vendors` | `updated_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Audit timestamp for vendor updates |
| `products` | `is_active` | `BOOLEAN NOT NULL DEFAULT TRUE` | Soft-delete flag prepared for products module |
| `products` | `updated_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Audit timestamp prepared for products module |

---

## 5. Verification Checklist
- [x] `auth` module limited to `/register` and `/login`, reusing `user_repo`.
- [x] `user` router registered under `/api/v1/users` with `GET`, `PATCH`, and `DELETE /me`.
- [x] Global `AppException` handler returns standardized `{error, message, path}` JSON.
- [x] `ensure_owner_or_admin` guard added in `app/core/permissions.py`.
- [x] Soft delete (`is_active = FALSE`) enforced on user deletion and verified on login.
- [x] Migration `002` adds `role`, `is_active`, and `updated_at` columns across tables.