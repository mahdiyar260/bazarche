# Phase 8: Orders Module & Atomic Checkout

**Status:** Completed

**Objective:** Implement the order lifecycle (`orders` and `order_items`) and the atomic `Checkout` transaction across all core domain tables, enforcing deterministic row-level locking, two-layer idempotency, snapshot pricing, inventory integrity, and owner/admin order visibility.

## 1. Architecture & Files Added

Following the decoupled **Repository -> Service -> Router** pattern established in previous phases, the `orders` domain was added as a unified module managing both `orders` and `order_items`:

```text
bazaarche/
├── app/
│   ├── api/v1/
│   │   └── order.py               # Versioned REST endpoints (/api/v1/orders)
│   ├── repositories/
│   │   └── order_repo.py          # Parameterized asyncpg SQL queries & FOR UPDATE locks
│   ├── schemas/
│   │   └── order_schema.py        # Checkout request & order/item response DTOs
│   ├── services/
│   │   └── order_service.py       # Atomic checkout orchestration & ownership guards
│   └── main.py                    # Registered order_router under /api/v1
└── docs/
    └── phases/
        └── phase-08-orders.md     # Phase 8 engineering log
```

## 2. Key Technical Decisions

### 2.1 Multi-Table Atomic Checkout (`conn.transaction()`)

* `order_service.checkout` wraps the entire purchase workflow inside a single PostgreSQL transaction (`async with conn.transaction():`), coordinating `users`, `cart_items`, `products`, `orders`, `order_items`, and `wallet_transactions`.
* Any validation failure (empty cart, inactive product/vendor, insufficient stock, insufficient wallet balance) or database error triggers an automatic `ROLLBACK`, guaranteeing zero partial state.

### 2.2 Deterministic Row-Level Lock Ordering

* **User row locked first:** `wallet_repo.get_wallet_balance(conn, user_id, for_update=True)` serializes concurrent checkout requests from the same user to prevent double-spending.
* **Products locked in ascending ID order:** `order_repo.get_cart_items_for_checkout` executes `ORDER BY p.id ASC FOR UPDATE OF p`, eliminating circular wait conditions (deadlocks) when multiple users purchase overlapping products simultaneously, while avoiding unnecessary locks on `vendors`.

### 2.3 Two-Layer Idempotency & Derived Ledger Keys

* `OrderCheckoutRequest` validates `idempotency_key` (`8..90` chars) so that the derived wallet ledger key (`order:{idempotency_key}`) always fits within the `VARCHAR(100)` database constraint.
* Duplicate requests are rejected with `409 Conflict` (`DUPLICATE_ORDER`) via an upfront lookup (`get_order_by_idempotency_key`) backed by PostgreSQL's `UNIQUE` constraint (`asyncpg.UniqueViolationError`).

### 2.4 Snapshot Pricing, Inventory Guards & Zero-Amount Handling

* Each `order_items` row captures `unit_price` at checkout time so future price changes never mutate historical invoices.
* `order_repo.decrement_product_stock` atomically decrements `stock` and increments `sales_count` with `WHERE id = $1 AND stock >= $2`, paired with `assert updated_product_id is not None` as defense-in-depth.
* Wallet debit and ledger insertion (`tx_type = 'purchase'`, negative `amount`) are executed only when `total_amount > 0`, respecting the `chk_wallet_tx_amount_nonzero` database constraint.

### 2.5 Order History & Ownership Authorization

* `GET /api/v1/orders` returns bounded paginated order history (`limit`: `1..100`, default `20`; `offset`: `>= 0`) ordered by `created_at DESC`.
* `GET /api/v1/orders/{order_id}` enforces `ensure_owner_or_admin` (`ORDER_PERMISSION_DENIED`, `403`) before hydrating `order_items` with product titles and line subtotals.

## 3. API Endpoints (`/api/v1/orders`)

| Method | Path | Auth | Response Model | Status | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/orders/checkout` | Required | `OrderDetailResponse` | `201` | Atomically convert the user's cart into a paid order |
| `GET` | `/api/v1/orders` | Required | `list[OrderResponse]` | `200` | List the authenticated user's orders with pagination |
| `GET` | `/api/v1/orders/{order_id}` | Owner / Admin | `OrderDetailResponse` | `200` | Retrieve full order details and line items |

## 4. Verification Checklist

* [x] `order_schema.py`, `order_repo.py`, `order_service.py`, and `order.py` implemented and registered in `app/main.py`.
* [x] `POST /orders/checkout` atomically decrements stock, increments `sales_count`, debits wallet, records ledger entry, creates `orders`/`order_items`, and clears `cart_items`.
* [x] Duplicate `idempotency_key` submissions are rejected with `409 Conflict` (`DUPLICATE_ORDER`).
* [x] Empty cart, inactive product/vendor, insufficient stock, and insufficient balance all reject with `400` and roll back cleanly.
* [x] `GET /orders` and `GET /orders/{order_id}` enforce authentication and `ensure_owner_or_admin` authorization.