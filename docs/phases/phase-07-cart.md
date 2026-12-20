# Phase 7: Shopping Cart Module

**Status:** Completed  
**Objective:** Implement the persistent shopping cart (`cart_items`) following the Repository -> Service -> Router architecture, supporting quantity increments via PostgreSQL `UPSERT`, real-time stock and visibility validation, and live subtotal/total calculations.

---

## 1. Architecture & Files Changed

The `Cart` domain was added across all four layers, operating on the `cart_items` table and integrating with `product_repo` for live inventory and active-vendor checks:

```text
bazaarche/
├── app/
│   ├── api/v1/
│   │   └── cart.py                   # New /api/v1/cart router
│   ├── repositories/
│   │   └── cart_repo.py              # Upsert, JOIN cart hydration, update, delete, clear
│   ├── schemas/
│   │   └── cart_schema.py            # CartItemAddRequest, CartItemUpdateRequest, CartResponse, etc.
│   ├── services/
│   │   └── cart_service.py           # Stock/visibility validation, cart totals aggregation
│   └── main.py                       # Registered cart_router under /api/v1
└── docs/
    └── phases/
        └── phase-07-cart.md          # Phase 7 engineering report
```

---

## 2. Key Technical Decisions

### 2.1 Atomic Upsert (`ON CONFLICT DO UPDATE`)
- `cart_repo.upsert_cart_item` leverages the `UNIQUE (user_id, product_id)` constraint on `cart_items`.
- When a user adds a product that is already in their cart, PostgreSQL atomically increments the existing `quantity` (`cart_items.quantity + EXCLUDED.quantity`) in a single query instead of requiring separate insert/update branches.

### 2.2 Live Cart Hydration & Availability (`INNER JOIN`)
- `cart_repo.list_cart_items` joins `cart_items` with `products` and `vendors` to always reflect current prices, stock levels, and store status rather than stale snapshots.
- Each item computes `subtotal` (`ci.quantity * p.price`) and an `is_available` flag (`p.is_active AND v.is_active AND p.stock >= ci.quantity`), while `cart_service.get_my_cart` aggregates `total_items` and `total_amount`.

### 2.3 Pre-Mutation Stock & Visibility Enforcement
- Both `add_to_cart` and `update_cart_item` verify via `product_repo.get_product_by_id` that the target product and its vendor store are active (`is_active` and `vendor_is_active`).
- `add_to_cart` checks the cumulative quantity (`existing + requested`) against `product["stock"]`, rejecting excess quantities with `400 Bad Request` (`INSUFFICIENT_STOCK`).

### 2.4 Explicit Item Removal & Full Cart Clear
- Users can remove individual items by `product_id` (`DELETE /cart/items/{product_id}`) or clear their entire cart in one call (`DELETE /cart`), which returns the number of removed rows (`cleared_items`).

---

## 3. API Endpoints Added (`/api/v1/cart`)

| Method | Path | Auth | Response Model | Status | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/cart/items` | Required | `CartItemResponse` | `201` | Add a product to the cart or increment its quantity via `UPSERT` |
| `GET` | `/api/v1/cart` | Required | `CartResponse` | `200` | Retrieve hydrated cart items with `subtotal`, `is_available`, `total_items`, and `total_amount` |
| `PATCH` | `/api/v1/cart/items/{product_id}` | Required | `CartItemResponse` | `200` | Update the quantity of an existing cart item after stock validation |
| `DELETE` | `/api/v1/cart/items/{product_id}` | Required | `CartItemResponse` | `200` | Remove a single product from the authenticated user's cart |
| `DELETE` | `/api/v1/cart` | Required | `CartClearResponse` | `200` | Clear all items from the authenticated user's cart |

---

## 4. Verification Checklist
- [x] `cart_schema.py`, `cart_repo.py`, `cart_service.py`, and `cart.py` implemented and registered in `app/main.py`.
- [x] `POST /cart/items` inserts new items or increments existing quantities via `ON CONFLICT DO UPDATE`.
- [x] Inactive products/vendors (`404`) and quantities exceeding stock (`400`) are rejected on add and update.
- [x] `GET /cart` returns live product details, subtotals, availability flags, and cart totals.
- [x] `DELETE /cart/items/{product_id}` and `DELETE /cart` remove items cleanly and return `404` for missing items.