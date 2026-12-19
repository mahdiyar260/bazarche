# Phase 5: Products Module, Dynamic Search & Core Hardening

**Status:** Completed  
**Objective:** Implement the full `Products` CRUD, search, filtering, and sorting module following the Repository -> Service -> Router architecture, while hardening JWT authentication dependencies and tightening database defaults and constraints.

---

## 1. Architecture & Files Changed

The `Products` domain was added cleanly across all four layers, alongside security and schema refinements in existing core files:

```text
bazaarche/
├── app/
│   ├── api/
│   │   ├── dependencies.py           # Hardened get_current_user (InvalidTokenError & is_active check)
│   │   └── v1/
│   │       └── product.py            # New /api/v1/products router
│   ├── db/migrations/
│   │   └── 003_fix_defaults_and_constraints.sql
│   ├── repositories/
│   │   └── product_repo.py           # Dynamic search/filter SQL, JOIN ownership lookup, soft delete
│   ├── schemas/
│   │   └── product_schema.py         # ProductCreateRequest, ProductUpdateRequest, ProductResponse
│   ├── services/
│   │   └── product_service.py        # Business rules, vendor checks, owner/admin authorization
│   └── main.py                       # Registered product_router under /api/v1
└── docs/
    └── phases/
        └── phase-05-products.md      # Phase 5 engineering report
```

---

## 2. Key Technical Decisions

### 2.1 Single-Query Ownership Verification (`INNER JOIN`)
- Since `products` references `vendors` via `vendor_id` rather than storing `owner_id` directly, `product_repo.get_product_by_id` performs an `INNER JOIN` with `vendors` to retrieve `v.owner_id` and `v.is_active AS vendor_is_active` in a single database round-trip.
- `product_service.update_product` and `delete_product` pass `product["owner_id"]` directly to `ensure_owner_or_admin` in `app/core/permissions.py`.
- Extra joined fields (`owner_id`, `vendor_is_active`) are automatically stripped from HTTP responses by Pydantic's `ProductResponse` schema.

### 2.2 Dynamic Parameterized Filtering & Whitelisted Sorting
- `product_repo.list_products` dynamically constructs the `WHERE` clause using positional parameters (`$1, $2, ...`) only for filters actually provided by the client (`q`, `vendor_id`, `min_price`, `max_price`, `in_stock`).
- This avoids the PostgreSQL "kitchen-sink `OR IS NULL`" anti-pattern and keeps queries fully compatible with future B-Tree, Partial, and `pg_trgm` GIN indexes.
- Dynamic `ORDER BY` is strictly protected against SQL injection via a static `SORT_CLAUSES` dictionary in the repository paired with a `Literal[...]` query parameter in FastAPI.

### 2.3 Active Vendor Visibility Enforcement
- Public endpoints (`GET /products` and `GET /products/{product_id}`) enforce both `p.is_active = TRUE` and `v.is_active = TRUE` so products belonging to deactivated vendor stores never leak into public listings.
- The vendor management endpoint (`GET /products/me`) returns all products for the authenticated vendor (including inactive ones) and is registered before `/{product_id}` to prevent FastAPI route shadowing.

### 2.4 Authentication Dependency Hardening (`dependencies.py`)
- Updated `get_current_user` to catch `jwt.InvalidTokenError` (instead of only `jwt.ExpiredSignatureError`) so malformed or tampered tokens cleanly return `401 Unauthorized` instead of `500`.
- Added `not user["is_active"]` verification so soft-deleted users cannot continue making authenticated requests with previously issued tokens.

### 2.5 Deferred Indexing Strategy
- Premature indexing was intentionally avoided during API development. Database indexes (B-Tree, Partial, and `pg_trgm` GIN) will be designed and benchmarked with `EXPLAIN (ANALYZE, BUFFERS)` once all query patterns are finalized.

---

## 3. API Endpoints Added (`/api/v1/products`)

| Method | Path | Auth | Response Model | Status | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/products` | Required (Vendor) | `ProductResponse` | `201` | Create a product under the authenticated user's active vendor store |
| `GET` | `/api/v1/products` | Public | `list[ProductResponse]` | `200` | List active products with search (`q`), filters (`vendor_id`, price range, `in_stock`), sorting, and pagination |
| `GET` | `/api/v1/products/me` | Required (Vendor) | `list[ProductResponse]` | `200` | List all products belonging to the authenticated user's vendor store (including inactive) |
| `GET` | `/api/v1/products/{product_id}` | Public | `ProductResponse` | `200` | Retrieve details of a single active product from an active vendor |
| `PATCH` | `/api/v1/products/{product_id}` | Owner / Admin | `ProductResponse` | `200` | Partially update product fields (`COALESCE`) |
| `DELETE` | `/api/v1/products/{product_id}` | Owner / Admin | `ProductResponse` | `200` | Soft-delete product (`is_active = FALSE`) |

---

## 4. Database Schema Updates (`003_fix_defaults_and_constraints.sql`)

| Table | Change | Purpose |
| :--- | :--- | :--- |
| `users` | `ALTER COLUMN wallet_balance SET DEFAULT 0` | Prevent new accounts from starting with a hardcoded test balance |
| `users` | `CHECK (role IN ('user', 'admin'))` | Enforce valid role values at the database level |
| `orders` | `ALTER COLUMN status SET DEFAULT 'pending'` | Prevent orders from defaulting to `'paid'` before payment confirmation |
| `products` | `CHECK (rating >= 0 AND rating <= 5)` | Restrict product ratings to a valid 0–5 scale |
| `products` | `CHECK (sales_count >= 0)` | Prevent negative sales counts |
| `wallet_transactions` | `CHECK (amount <> 0)` | Disallow zero-amount ledger entries |

---

## 5. Verification Checklist
- [x] `product_schema.py`, `product_repo.py`, `product_service.py`, and `product.py` implemented and registered in `app/main.py`.
- [x] `POST /products` rejects users without a vendor (`404`) or with an inactive vendor (`403`).
- [x] `GET /products` supports text search, price bounds validation (`min_price <= max_price`), stock filter, whitelisted sorting, and pagination.
- [x] `PATCH` and `DELETE` enforce ownership or admin role via `ensure_owner_or_admin`.
- [x] `get_current_user` rejects invalid JWTs and deactivated users with `401`.
- [x] Migration `003` applied cleanly to tighten defaults and check constraints.