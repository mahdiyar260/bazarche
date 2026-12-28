# Phase 9: Database Indexing, Product Ratings & Vendor Search

**Status:** Implemented (Pending DB Migration & Benchmark Verification)

**Objective:** Optimize core catalog, vendor, order, and wallet read paths with targeted PostgreSQL indexes (`004_add_indexes.sql`), add case-insensitive substring search to vendor listing using `pg_trgm`, and implement an atomic, idempotent product rating endpoint backed by a dedicated `product_ratings` table (`005_add_product_ratings.sql`).

## 1. Architecture & Files Added / Modified

Following the decoupled **Repository -> Service -> Router** pattern established in previous phases, changes span SQL migrations and the `vendors` and `products` modules:

```text
bazaarche/
├── app/
│   ├── api/v1/
│   │   ├── product.py                       # Added PUT /api/v1/products/{product_id}/rating
│   │   └── vendor.py                        # Added optional query parameter q to GET /api/v1/vendors
│   ├── db/
│   │   └── migrations/
│   │       ├── 004_add_indexes.sql          # pg_trgm extension and 11 targeted indexes
│   │       └── 005_add_product_ratings.sql  # product_ratings table, constraints, and index
│   ├── repositories/
│   │   ├── product_repo.py                  # Added get_product_for_rating, upsert_product_rating, recalculate_product_ratings
│   │   └── vendor_repo.py                   # Updated list_vendors with dynamic ILIKE search
│   ├── schemas/
│   │   └── product_schema.py                # Added ProductRatingRequest & ProductRatingResponse
│   └── services/
│       ├── product_service.py               # Added atomic rate_product transaction & guards
│       └── vendor_service.py                # Forwarded optional q parameter in list_active_vendors
└── docs/
    └── phases/
        └── phase-09-indexing-ratings-vendor-search.md  # Phase 9 engineering log
```

## 2. Key Technical Decisions

### 2.1 Strategic PostgreSQL Indexing (`004_add_indexes.sql`)

* Enabled the `pg_trgm` extension to support indexed case-insensitive substring searches (`ILIKE '%q%'`) with `GIN` (`gin_trgm_ops`).
* **Products (6 indexes):**
  * `idx_products_title_trgm_active`: Partial `GIN` on `(title gin_trgm_ops)` `WHERE is_active = TRUE` for catalog search.
  * `idx_products_vendor_created_at`: Composite B-Tree on `(vendor_id, created_at DESC)` without an `is_active` predicate because `list_products_by_vendor` reads both active and inactive products.
  * `idx_products_active_created_at`: Partial B-Tree on `(created_at DESC)` `WHERE is_active = TRUE` for default `newest` pagination.
  * `idx_products_active_price_created_at`: Partial composite B-Tree on `(price ASC, created_at DESC)` `WHERE is_active = TRUE` for price range filtering and `price_asc` sorting (also supports `price_desc` price order, though tied prices have opposite `created_at` order).
  * `idx_products_active_sales_created_at`: Partial composite B-Tree on `(sales_count DESC, created_at DESC)` `WHERE is_active = TRUE` for `best_selling` sorting.
  * `idx_products_active_rating_created_at`: Partial composite B-Tree on `(rating DESC, created_at DESC)` `WHERE is_active = TRUE` for `top_rated` sorting.
* **Vendors (2 indexes):**
  * `idx_vendors_active_created_at`: Partial B-Tree on `(created_at DESC)` `WHERE is_active = TRUE` for default active vendor pagination.
  * `idx_vendors_title_trgm_active`: Partial `GIN` on `(title gin_trgm_ops)` `WHERE is_active = TRUE` for vendor title search.
* **Orders & Wallet (3 indexes):**
  * `idx_orders_user_created_at`: Composite B-Tree on `(user_id, created_at DESC)` for user order history.
  * `idx_order_items_order_id_id`: Composite B-Tree on `(order_id, id ASC)` for order line items in insertion order.
  * `idx_wallet_transactions_user_created_at`: Composite B-Tree on `(user_id, created_at DESC)` for wallet transaction history.
* Standard `CREATE INDEX IF NOT EXISTS` statements are used for local/Docker setup (in live production tables, `CREATE INDEX CONCURRENTLY` would be preferred to avoid blocking writes).

### 2.2 Vendor Substring Search

* `GET /api/v1/vendors` now accepts `q: str | None = Query(default=None, max_length=150)`. `min_length=1` is intentionally omitted so an empty `?q=` parameter is ignored instead of returning `422`.
* `vendor_repo.list_vendors` dynamically builds parameterized `conditions` and `params`, appending `title ILIKE $1` (`f"%{q.strip()}%"`) only when `q` is non-empty after stripping whitespace, paired with `idx_vendors_title_trgm_active`.
* Sorting remains `ORDER BY created_at DESC` to match `idx_vendors_active_created_at`, using dynamically computed `limit_idx` and `offset_idx` placeholders.

### 2.3 Dedicated Product Ratings Table (`005_add_product_ratings.sql`)

* Because `products.rating` stores only a denormalized aggregate score, a dedicated `product_ratings` table was added to track individual user votes and enforce one rating per `(user_id, product_id)` via a `UNIQUE` constraint.
* Uses `BIGSERIAL` / `BIGINT` foreign keys (`ON DELETE CASCADE`) and `TIMESTAMPTZ` columns to match the schema conventions established in `001_init.sql` and `002_add_updated_at_role_and_soft_delete.sql`.
* Enforces `chk_product_ratings_score` (`CHECK (score BETWEEN 1 AND 5)`) at the database level alongside Pydantic validation (`Field(ge=1, le=5)`).
* Adds `idx_product_ratings_product_id` on `(product_id)` because the `UNIQUE (user_id, product_id)` index leads with `user_id` and does not efficiently serve `AVG(score)` / `COUNT(*)` lookups filtered by `product_id`.

### 2.4 Separate Atomic Rating Endpoint & Aggregate Recalculation

* Product ratings use a dedicated `PUT /api/v1/products/{product_id}/rating` endpoint rather than extending `PATCH /products/{product_id}`, keeping buyer rating actions isolated from vendor-owner product management and preserving idempotent upsert semantics.
* `product_service.rate_product` executes inside `async with conn.transaction():`:
  1. `product_repo.get_product_for_rating` joins `products` and `vendors` and locks only the product row (`FOR UPDATE OF p`) to prevent lost updates under concurrent ratings.
  2. Rejects missing or inactive products/vendors with `404` (`PRODUCT_NOT_FOUND`) and blocks sellers from rating their own products with `403` (`SELF_RATING_NOT_ALLOWED`).
  3. `product_repo.upsert_product_rating` inserts or updates the user's score via `ON CONFLICT (user_id, product_id) DO UPDATE`.
  4. `product_repo.recalculate_product_ratings` recomputes `COALESCE(ROUND(AVG(score)::numeric, 1), 0.0)`—matching `products.rating` (`NUMERIC(2, 1)`)—and `COUNT(*)::int AS rating_count`, updating `products.rating` and `products.updated_at` in place so catalog `top_rated` reads avoid runtime joins.
* *Deferred trade-off:* Enforcing verified-purchase checks against `orders.status` is deferred until order status transitions are finalized across the orders lifecycle.

## 3. API Endpoints Updated / Added

| Method | Path | Auth | Response Model | Status | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/vendors` | Public | `list[VendorResponse]` | `200` | List active vendors with optional `q` substring search and pagination |
| `PUT` | `/api/v1/products/{product_id}/rating` | Required (non-owner) | `ProductRatingResponse` | `200` | Create or update the authenticated user's 1–5 rating and recalculate product average |

## 4. Verification Checklist

* [x] `004_add_indexes.sql` created with `pg_trgm` and 11 indexes across `products`, `vendors`, `orders`, `order_items`, and `wallet_transactions`.
* [x] `005_add_product_ratings.sql` created with `TIMESTAMPTZ`, `score` check constraint, `UNIQUE (user_id, product_id)`, and `idx_product_ratings_product_id`.
* [x] Vendor search wired across `vendor_repo.py`, `vendor_service.py`, and `vendor.py` with `ORDER BY created_at DESC` aligned to the index.
* [x] Product rating flow wired across `product_schema.py`, `product_repo.py`, `product_service.py`, and `product.py` with atomic transaction and `FOR UPDATE OF p` locking.
* [ ] Apply `004_add_indexes.sql` and `005_add_product_ratings.sql` on PostgreSQL and run `ANALYZE;`.
* [ ] Re-run `EXPLAIN ANALYZE` on catalog search, vendor search, and listing queries to confirm index usage.
* [ ] Verify `PUT /api/v1/products/{product_id}/rating` (initial vote, upsert update, self-rating `403`, inactive/missing `404`, out-of-range `422`) and `GET /api/v1/vendors?q=...`.
* [ ] Re-run Locust load test and compare against baseline report (`docs/load_testing.md`).