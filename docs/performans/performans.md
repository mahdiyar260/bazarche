# Performance Optimization Report (1,000 Concurrent Users)

This document outlines the iterative performance engineering process performed on the FastAPI backend under a simulated high-concurrency load of **1,000 concurrent users** using **Locust**.

> **Test Environment Note:** All load tests were executed on a single local development machine running Docker Desktop (PostgreSQL + Redis), the FastAPI server, and the Locust load generator simultaneously. Therefore, final throughput and latency ceilings reflect local hardware and OS socket constraints rather than dedicated production infrastructure.

---

## Executive Summary

Over four distinct phases, the system evolved from a clean, well-structured single-worker baseline into a highly predictable, concurrent architecture capable of handling 1,000 concurrent users with **sub-3-second 95th percentile latency (`2,900ms`)**.

| Stage | Average (ms) | Median / P50 (ms) | P95 (ms) | P99 (ms) | Throughput (RPS) | Errors |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Initial Baseline** | `9,629` | `10,000` | `26,000` | `30,000` | `~69.6` | `0` |
| **2. Database Indexing** | `4,569` | `4,400` | `15,000` | `24,000` | `~133.8` | `0` |
| **3. Redis Caching** | `3,414` | `480` | `19,000` | `48,000` | `~163.5` | `0` |
| **4. Final Architecture** | **`1,746`** | **`1,100`** | **`2,900`** | **`20,000`** | **`~161.9`** *(peak ~245)* | **`288`** *(~0.80%)* |

**Key Outcomes (Initial → Final):**
- **P95 Latency:** Reduced by **~88.8%** (`26,000ms` → `2,900ms`).
- **Median Latency (P50):** Reduced by **~89.0%** (`10,000ms` → `1,100ms`).
- **Average Latency:** Reduced by **~81.9%** (`9,629ms` → `1,746ms`).
- **Throughput (RPS):** More than **2.3× increase** (`~69.6` → `~161.9` aggregated, peaking around `245` RPS).

---

## Stage 1: Initial Baseline (Clean Async, Unoptimized Scale)

The initial baseline was **not** a naive or poorly written prototype. It was already built with modern asynchronous Python practices:
- Fully asynchronous **FastAPI** endpoints.
- Non-blocking database access using **`asyncpg`** with a connection pool.
- Properly parameterized SQL queries with clean separation of concerns.
- Zero runtime errors (`0 Fails`) even when pushed to 1,000 concurrent users.

### Why Latency Was High Under Load
While the architecture was functionally solid and handled light-to-moderate traffic smoothly, pushing it to **1,000 concurrent users** exposed classic scaling bottlenecks:
- Every read request hit PostgreSQL directly and triggered full table scans on filtering/search queries.
- The application ran in a single worker process, limiting CPU utilization.
- CPU-bound password verification (`bcrypt`/`argon2`) ran on the event loop, periodically blocking concurrent I/O.

### Metrics
- **Aggregated:** `10,448` requests | `0` failures
- **Median:** `10,000ms` | **P95:** `26,000ms` | **P99:** `30,000ms` | **Average:** `9,629.19ms`
- **RPS:** `69.6`

![Initial Baseline Chart](benchmarks/initial-chart.png)
![Initial Baseline Stats](benchmarks/initial-static.png)

---

## Stage 2: Database Indexing

### What Changed
Targeted database indexes were added to PostgreSQL based on the actual query patterns exercised by the application (product browsing, vendor filtering, ordering, and search queries).

### Impact
Adding proper indexes eliminated expensive full table scans and immediately relieved PostgreSQL CPU/I-O pressure:
- **Throughput nearly doubled**, jumping from `~69.6` RPS to **`~133.8` RPS**.
- **Median latency dropped by 56%** (`10,000ms` → `4,400ms`).
- **P95 latency dropped by 42%** (`26,000ms` → `15,000ms`).
- Zero errors (`0 Fails`) across `40,382` requests.

![Database Indexing Chart](benchmarks/indexing-chart.png)
![Database Indexing Stats](benchmarks/indexing-static.png)

---

## Stage 3: Redis Caching (The Tail Latency Trade-off)

### What Changed
A **Redis caching layer** was introduced for hot read paths (product listings, product details, vendor lists, and search results), with cache invalidation on write operations (`checkout`, `rating`).

### Impact & New Bottleneck Discovered
Caching dramatically accelerated the *typical* request:
- **Median latency (P50) plummeted from `4,400ms` to `480ms`** (~9× faster than Stage 2, ~20× faster than Stage 1).
- Throughput climbed further to **`~163.5` RPS**.

However, examining the chart revealed a critical **tail latency regression**:
- **P95 jumped from `15,000ms` to `19,000ms`**.
- **P99 doubled from `24,000ms` to `48,000ms`**.
- The gap between P50 (`480ms`) and P95 (`19,000ms`) widened severely due to:
  1. **Cache Stampede:** When hot cache keys expired under 1,000 concurrent users, dozens of requests simultaneously missed the cache and hammered PostgreSQL.
  2. **Event Loop Blocking:** Synchronous CPU-bound password hashing during login/auth stalled the single worker's event loop.
  3. **Infinite Queueing:** Database pool exhaustion forced requests to wait indefinitely in queue rather than failing fast.

![Redis Caching Chart](benchmarks/cache-chart.png)
![Redis Caching Stats](benchmarks/cache-static.png)

---

## Stage 4: Final Architecture (Concurrency, Stability & Predictability)

### What Changed
To eliminate head-of-line blocking and flatten tail latency, four targeted architectural improvements were implemented:

1. **Multi-Worker Execution (`--workers 4`):** Scaled FastAPI across 4 worker processes to utilize multiple CPU cores and isolate workloads.
2. **Non-Blocking CPU-Bound Tasks (`asyncio.to_thread`):** Offloaded password hashing/verification (`bcrypt`/`argon2`) to worker threads so authentication requests can no longer stall the async event loop.
3. **Cache Stampede Protection (`use_lock=True`):** Added a Redis locking mechanism so that when a hot key expires, only one request recomputes the value from PostgreSQL while concurrent requests wait briefly for the populated cache.
4. **Fail-Fast Database Pool (`pool.acquire(timeout=2.0)`):** Replaced infinite queueing on exhausted database connections with a controlled 2-second timeout to protect system responsiveness under extreme bursts.

### Impact
The result was a **dramatically more stable and predictable system**:
- **P95 Latency dropped from `19,000ms` to `2,900ms`** (an **~84.7%** improvement over Stage 3 and **~88.8%** over Stage 1).
- **Average Latency fell to `1,746.38ms`**.
- **P50 (`1,100ms`) and P95 (`2,900ms`) converged tightly** and moved in parallel throughout the test, with the entire chart vertical axis capped at just `3,500ms`.
- **Checkout Reliability:** `POST /orders/checkout` processed `1,306` requests with **`0` failures** (`P50: 1,300ms`, `P95: 2,600ms`).

> **Note on Median (P50) & Error Rate (~0.80%):**
> - **Why P50 moved from `480ms` to `1,100ms`:** On local hardware, running 4 Python workers + thread pools + Docker (PostgreSQL & Redis) + Locust on the same machine introduces CPU contention and context switching. Instead of letting 80% of requests run fast while 20% stall for 30–50 seconds, the system now delivers fair, predictable sub-3-second latency across 95% of traffic.
> - **Why `288` failures (`~0.80%`) appeared:** Failure analysis confirmed that the vast majority of errors were OS-level Windows TCP socket limits (`ConnectionAbortedError 10053` / `ConnectionResetError 10054`) triggered on `localhost` at peak 1,000-user load, alongside a small number of deliberate fail-fast `timeout=2.0` responses during initial ramp-up. No logical bugs occurred under load.

![Final Architecture Chart](benchmarks/final-chart.png)
![Final Architecture Stats](benchmarks/final-static.png)

---

## Conclusion & Next Steps

At the local development scale, the application has reached its hardware/OS ceiling (comfortably serving up to **500 concurrent users in under 1 second**, and **1,000 concurrent users with P95 at `2.9s`**). Future performance gains will come primarily from production deployment rather than micro-optimizations:
- Running the application on a **dedicated Linux server** behind a reverse proxy (Nginx / Caddy) to eliminate Windows localhost TCP socket bottlenecks.
- Running the **load generator on a separate machine** to measure true server capacity without competing for CPU.
- Optionally adding **TTL Jitter** and **Stale-While-Revalidate** caching patterns to further smooth micro-oscillations during key expiration.