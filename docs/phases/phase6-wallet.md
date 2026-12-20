# Phase 6: Wallet & Transaction Ledger Module

**Status:** Completed  
**Objective:** Implement the user wallet balance and immutable transaction ledger (`wallet_transactions`) following the Repository -> Service -> Router architecture, with atomic database transactions, idempotency protection, and row-level locking prepared for upcoming order checkouts.

---

## 1. Architecture & Files Changed

The `Wallet` domain was added across all four layers, reusing the existing `users.wallet_balance` column and the `wallet_transactions` ledger table:

```text
bazaarche/
├── app/
│   ├── api/v1/
│   │   └── wallet.py                 # New /api/v1/wallet router
│   ├── repositories/
│   │   └── wallet_repo.py            # Balance queries, atomic credit/debit, FOR UPDATE locking, ledger CRUD
│   ├── schemas/
│   │   └── wallet_schema.py          # WalletTopUpRequest, WalletBalanceResponse, WalletTransactionResponse, WalletTopUpResponse
│   ├── services/
│   │   └── wallet_service.py         # Atomic top-up, idempotency checks, balance verification & deduction
│   └── main.py                       # Registered wallet_router under /api/v1
└── docs/
    └── phases/
        └── phase-06-wallet.md        # Phase 6 engineering report
```

---

## 2. Key Technical Decisions

### 2.1 Atomic Balance Updates & Ledger Recording
- Both `top_up_wallet` and `deduct_balance` wrap the `users.wallet_balance` mutation and the `wallet_transactions` insert inside `async with conn.transaction():`.
- If either operation fails, PostgreSQL rolls back the entire transaction so the cached balance on `users` never drifts out of sync with the ledger.
- Credits (`topup`) are stored as positive amounts, while debits (`purchase`) are stored as negative amounts (`-amount`) to maintain a standard signed ledger.

### 2.2 Idempotency Protection Against Duplicate Requests
- Every financial mutation requires a unique `idempotency_key` (`min_length=8, max_length=100`).
- `wallet_service` checks for an existing transaction before opening the write transaction and also catches `asyncpg.UniqueViolationError` to handle concurrent duplicate requests safely, returning `409 Conflict` (`DUPLICATE_TRANSACTION`).

### 2.3 Pessimistic Row-Level Locking (`FOR UPDATE`)
- `wallet_repo.get_wallet_balance` accepts a `for_update: bool = False` flag that appends `FOR UPDATE` to the `SELECT` query.
- `wallet_service.deduct_balance` locks the user's row inside the transaction before checking sufficiency and debiting, preventing concurrent double-spending race conditions during future order checkouts.
- `wallet_repo.debit_wallet` also enforces `wallet_balance >= $2` directly in the SQL `WHERE` clause as a second layer of defense alongside the table `CHECK (wallet_balance >= 0)` constraint.

### 2.4 Reusable Internal Service Helpers for Orders
- `has_sufficient_wallet` and `deduct_balance` were implemented in `wallet_service.py` without exposing public deduction endpoints, keeping direct balance deductions internal to trusted domain workflows (such as `POST /api/v1/orders/checkout`).

---

## 3. API Endpoints Added (`/api/v1/wallet`)

| Method | Path | Auth | Response Model | Status | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/wallet/topup` | Required | `WalletTopUpResponse` | `201` | Credit the authenticated user's wallet atomically with idempotency protection |
| `GET` | `/api/v1/wallet/balance` | Required | `WalletBalanceResponse` | `200` | Retrieve the authenticated user's current wallet balance |
| `GET` | `/api/v1/wallet/transactions` | Required | `list[WalletTransactionResponse]` | `200` | List the authenticated user's wallet ledger entries with bounded pagination |

---

## 4. Verification Checklist
- [x] `wallet_schema.py`, `wallet_repo.py`, `wallet_service.py`, and `wallet.py` implemented and registered in `app/main.py`.
- [x] `POST /wallet/topup` atomically updates `users.wallet_balance` and inserts a `topup` record in `wallet_transactions`.
- [x] Reusing the same `idempotency_key` is rejected with `409 Conflict` (`DUPLICATE_TRANSACTION`).
- [x] `GET /wallet/balance` returns the updated balance for active users.
- [x] `GET /wallet/transactions` returns paginated ledger history ordered by `created_at DESC`.
- [x] `deduct_balance` uses `SELECT ... FOR UPDATE` and negative ledger amounts ready for the `Orders` module.