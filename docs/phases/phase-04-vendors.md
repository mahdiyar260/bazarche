# Phase 4: Vendors Module & Ownership Authorization

**Status:** Completed

**Objective:** Implement the full lifecycle for marketplace vendor stores (`vendors`), enforcing one-store-per-user constraints, unique URL slugs, public vs. owner DTO separation, owner/admin authorization guards, password-confirmed soft deletion, and bounded pagination.

## 1. Architecture & Files Added

Following the decoupled **Repository -> Service -> Router** pattern established in previous phases, the `vendors` domain was added as a self-contained module:

```text
bazaarche/
├── app/
│   ├── api/v1/
│   │   └── vendor.py              # Versioned REST endpoints (/api/v1/vendors)
│   ├── repositories/
│   │   └── vendor_repo.py         # Parameterized asyncpg SQL queries for vendors
│   ├── schemas/
│   │   └── vendor_schema.py       # Public & owner Pydantic DTOs
│   └── services/
│       └── vendor_service.py      # Business rules, ownership & password checks
└── docs/
    └── phases/
        └── phase-04-vendors.md    # Phase 4 engineering log
```

## 2. Key Technical Decisions

### 2.1 Public vs. Owner Response DTOs

* **`VendorResponse`** exposes only public storefront fields (`id`, `title`, `slug`, `description`, `is_active`, `created_at`, `updated_at`), deliberately omitting `owner_id` on public listing and lookup endpoints.
* **`VendorOwnerResponse`** extends `VendorResponse` with `owner_id` and is returned exclusively on authenticated owner-scoped routes (`POST /`, `GET /me`, `PATCH /{vendor_id}`, `DELETE /{vendor_id}`).

### 2.2 Ownership & Admin Authorization Guards

* **`ensure_owner_or_admin`** is enforced in both `update_vendor` and `delete_vendor`, rejecting unauthorized actors with `VENDOR_PERMISSION_DENIED` (`403`).
* Store creation checks both `owner_id` uniqueness (`VENDOR_ALREADY_EXISTS`) and `slug` uniqueness (`VENDOR_SLUG_TAKEN`) before inserting.

### 2.3 Soft Delete with Password Confirmation

* Vendors are never hard-deleted; `deactivate_vendor` sets `is_active = FALSE` and updates `updated_at = NOW()`.
* Deletion requires the acting user's current password (`VendorDeleteRequest`), verified via `verify_password` against `user_repo.get_user_by_id` before deactivation.
* `update_vendor` intentionally omits the `is_active = TRUE` filter in SQL so owners or admins can reactivate a deactivated store via `PATCH`.

### 2.4 Route Ordering & Pagination

* Static route `GET /api/v1/vendors/me` is declared **before** the dynamic route `GET /api/v1/vendors/{slug}` to prevent FastAPI from capturing `"me"` as a slug parameter.
* `GET /api/v1/vendors` enforces bounded pagination (`limit`: `1..100`, default `20`; `offset`: `>= 0`, default `0`) and returns only active stores ordered by `created_at DESC`.

## 3. API Endpoints (`/api/v1/vendors`)

| Method | Path | Auth | Response Model | Status | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/vendors` | Required | `VendorOwnerResponse` | `201` | Create a new vendor store (one per user, unique slug) |
| `GET` | `/api/v1/vendors` | Public | `list[VendorResponse]` | `200` | List active vendor stores with pagination |
| `GET` | `/api/v1/vendors/me` | Required | `VendorOwnerResponse` | `200` | Retrieve the authenticated user's own store |
| `GET` | `/api/v1/vendors/{slug}` | Public | `VendorResponse` | `200` | Retrieve an active vendor store by URL slug |
| `PATCH` | `/api/v1/vendors/{vendor_id}` | Owner / Admin | `VendorOwnerResponse` | `200` | Partially update title, description, or `is_active` |
| `DELETE` | `/api/v1/vendors/{vendor_id}` | Owner / Admin | `VendorOwnerResponse` | `200` | Soft-delete a vendor store (requires password confirmation) |

## 4. Verification Checklist

* [x] One vendor store per `owner_id` enforced (`VENDOR_ALREADY_EXISTS`).
* [x] Unique URL `slug` validated with regex `^[a-z0-9-]+$` and uniqueness check (`VENDOR_SLUG_TAKEN`).
* [x] `GET /me` registered before `GET /{slug}` to avoid route shadowing.
* [x] Public endpoints omit `owner_id` via `VendorResponse`.
* [x] `PATCH` supports partial updates via SQL `COALESCE` and updates `updated_at = NOW()`.
* [x] `DELETE` verifies ownership/admin role and current password before soft-deleting (`is_active = FALSE`).
* [x] Router registered under `/api/v1` in `app/main.py`.