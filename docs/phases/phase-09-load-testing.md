# Load Testing & Baseline Performance Report

This document records the load testing methodology, baseline performance metrics (before custom indexing and caching), and database query analysis for the **Bazaarche** marketplace backend.

---

## 1. Test Environment & Dataset

* **Hardware:** Intel Core i5 (10th Gen, 4 Cores), 16 GB RAM (Local Development)
* **Stack:** FastAPI (`uvicorn`, single worker, no `--reload`), PostgreSQL (Docker, `asyncpg` pool), Locust
* **Seeded Dataset:**
  * `users`: 6,000 (1,000 buyers, 5,000 sellers)
  * `vendors`: 5,000
  * `products`: 50,000

---

## 2. Traffic Simulation Profile (`load_tests/locustfile.py`)

To simulate realistic multi-vendor marketplace traffic, Locust was configured with two user personas following an 80/20 read-write split:

* **`BrowsingUser` (80% weight):** Public catalog browsing (page 1), Pareto-distributed text searches (`q` parameter: hot vs. cold keywords), vendor filtering (`vendor_id`), product detail views, and vendor profile lookups.
* **`BuyerUser` (20% weight):** Authenticated flow including OAuth2 login, browsing in-stock products, adding items to cart, executing atomic checkout with unique `idempotency_key`, and viewing order history.

### Load Parameters
* **Peak Concurrent Users:** `1,000`
* **Spawn Rate:** `5 users/sec`
* **Duration:** `~4 minutes`

---

## 3. Phase 0: Baseline Results (No Custom Indexes, No Cache)

| Metric | Value |
| :--- | :--- |
| **Total Requests** | 10,448 |
| **Failures** | **0 (0.00%)** |
| **Throughput (RPS)** | ~65 – 70 RPS (final: `69.6`) |
| **Median (P50)** | 10,000 ms |
| **95th Percentile (P95)** | 26,000 ms |
| **99th Percentile (P99)** | 30,000 ms |
| **Average Response Time** | 9,629 ms |

### Notable Endpoint Latencies (Min vs. Median / P95)
* `GET /products (hot search)`: Min `72 ms` | Median `11,000 ms` | P95 `25,000 ms`
* `GET /products (cold search)`: Min `77 ms` | Median `11,000 ms` | P95 `27,000 ms`
* `GET /products (page 1)`: Min `40 ms` | Median `11,000 ms` | P95 `25,000 ms`
* `GET /products/{id} (hot)`: Min `5 ms` | Median `10,000 ms` | P95 `26,000 ms`
* `GET /vendors/{slug}`: Min `6 ms` | Median `11,000 ms` | P95 `27,000 ms`
* `POST /orders/checkout`: Min `32 ms` | Median `7,600 ms` | P95 `24,000 ms`

---

## 4. Database Bottleneck Analysis (`EXPLAIN ANALYZE`)

Running `EXPLAIN ANALYZE` on the primary catalog queries confirmed full table scans (`Seq Scan`) on the `products` table:

| Query Pattern | Execution Plan Bottleneck | Execution Time |
| :--- | :--- | :--- |
| Text Search (`title ILIKE '%Samsung%'`) | `Seq Scan` on `products` (49,545 rows discarded) + `top-N heapsort` | **63.20 ms** |
| First Page (`ORDER BY created_at DESC`) | `Seq Scan` on `products` + `Hash Join` + `top-N heapsort` | **30.17 ms** |
| Vendor Filter (`vendor_id = 42`) | `Seq Scan` on `products` (49,992 rows discarded) | **8.79 ms** |

### Key Findings
1. **High Stability Under Load:** The system handled 1,000 concurrent users and 555 concurrent checkouts with **0% failure rate**, confirming proper async handling, transaction isolation, and deadlock-free locking.
2. **Connection Pool Starvation:** Because unindexed catalog queries (`30–63 ms` each) accounted for over 55% of total traffic, they saturated PostgreSQL CPU and the `asyncpg` connection pool. As a result, even fast primary-key lookups (`4–6 ms` in isolation) queued for `10–26 seconds` waiting for a free connection.

---

## 5. Optimization Roadmap

* [ ] **Phase 1 (PostgreSQL Indexing):** Add `pg_trgm` GIN index for `ILIKE` search and partial/composite B-Tree indexes (`004_add_indexes.sql`), then re-run `EXPLAIN ANALYZE` and Locust.
* [ ] **Phase 2 (Redis Caching):** Cache hot catalog reads with proper invalidation on product updates and checkouts.
* [ ] **Phase 3 (Deployment & Testing):** Multi-worker Docker setup and automated concurrency/race-condition tests with `pytest`.