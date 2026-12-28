import itertools
import random
import uuid

from locust import HttpUser, between, task

# ==============================================================================
# Configuration (adjust if your auth or product query param names differ)
# ==============================================================================
API_PREFIX = "/api/v1"
LOGIN_PATH = f"{API_PREFIX}/auth/login"
# Set to True if your login endpoint expects OAuth2 form data (application/x-www-form-urlencoded)
# Set to False if it expects JSON {"username": ..., "password": ...}
LOGIN_USE_FORM = True

# Query parameter name used in GET /api/v1/products and GET /api/v1/vendors for text search
SEARCH_PARAM = "q"

SEED_PASSWORD = "SeedPass123!"
TOTAL_PRODUCTS = 50_000
TOTAL_VENDORS = 5_000
TOTAL_BUYERS = 1_000

# Hot keywords (80% of searches) -> simulates real Pareto traffic for Redis caching
HOT_SEARCH_KEYWORDS = [
    "Samsung",
    "Sony",
    "Apple",
    "Air Fryer",
    "Running Shoes",
    "Python",
    "Headphones",
    "Keyboard",
    "Pro",
    "Smart Watch",
]

# Cold/more specific keywords (20% of searches) -> forces DB index scans
COLD_SEARCH_KEYWORDS = [
    "Ergonomic",
    "Noise Cancelling",
    "Stainless Steel",
    "Hardcover",
    "Waterproof",
    "Vitamin C",
    "Dash Cam",
    "Fountain Pen",
    "Camping Tent",
    "Board Game",
]

# Adjust to match words used in your seeded vendor titles
VENDOR_SEARCH_KEYWORDS = [
    "Electronics",
    "Kitchen",
    "Fashion",
    "Books",
    "Sports",
    "Home",
    "Beauty",
    "Store",
    "Shop",
    "Tech",
]

HOT_VENDOR_SLUGS = [
    f"seed-electronics-{i:05d}" for i in range(1, 51, 10)
] + [
    f"seed-kitchen-{i:05d}" for i in range(2, 52, 10)
]

# Round-robin counter so each BuyerUser picks a distinct seeded buyer account
_buyer_counter = itertools.cycle(range(1, TOTAL_BUYERS + 1))


class BrowsingUser(HttpUser):
    """Simulates public marketplace visitors (80% of traffic)."""

    weight = 8
    wait_time = between(0.5, 2.0)

    @task(5)
    def list_products_first_page(self) -> None:
        self.client.get(
            f"{API_PREFIX}/products",
            params={"limit": 20, "offset": 0},
            name="GET /products (page 1)",
        )

    @task(4)
    def search_products_hot(self) -> None:
        keyword = random.choice(HOT_SEARCH_KEYWORDS)
        self.client.get(
            f"{API_PREFIX}/products",
            params={SEARCH_PARAM: keyword, "limit": 20, "offset": 0},
            name="GET /products (hot search)",
        )

    @task(2)
    def search_products_cold(self) -> None:
        keyword = random.choice(COLD_SEARCH_KEYWORDS)
        offset = random.choice([0, 20, 40])
        self.client.get(
            f"{API_PREFIX}/products",
            params={SEARCH_PARAM: keyword, "limit": 20, "offset": offset},
            name="GET /products (cold search)",
        )

    @task(3)
    def filter_products_by_vendor(self) -> None:
        vendor_id = random.randint(1, 200) if random.random() < 0.8 else random.randint(1, TOTAL_VENDORS)
        self.client.get(
            f"{API_PREFIX}/products",
            params={"vendor_id": vendor_id, "limit": 20, "offset": 0},
            name="GET /products (by vendor_id)",
        )

    @task(3)
    def get_product_detail_hot(self) -> None:
        # 80/20 rule: top 200 products get most detail views
        product_id = random.randint(1, 200)
        with self.client.get(
            f"{API_PREFIX}/products/{product_id}",
            name="GET /products/{id} (hot)",
            catch_response=True,
        ) as resp:
            # 5% of seeded products are inactive -> 404 is expected business behavior
            if resp.status_code in (200, 404):
                resp.success()

    @task(1)
    def get_product_detail_random(self) -> None:
        product_id = random.randint(1, TOTAL_PRODUCTS)
        with self.client.get(
            f"{API_PREFIX}/products/{product_id}",
            name="GET /products/{id} (random)",
            catch_response=True,
        ) as resp:
            if resp.status_code in (200, 404):
                resp.success()

    @task(2)
    def list_vendors(self) -> None:
        offset = 0 if random.random() < 0.8 else random.randint(1, 20) * 20
        self.client.get(
            f"{API_PREFIX}/vendors",
            params={"limit": 20, "offset": offset},
            name="GET /vendors",
        )

    @task(2)
    def search_vendors(self) -> None:
        keyword = random.choice(VENDOR_SEARCH_KEYWORDS)
        offset = random.choice([0, 20])
        self.client.get(
            f"{API_PREFIX}/vendors",
            params={SEARCH_PARAM: keyword, "limit": 20, "offset": offset},
            name="GET /vendors (search)",
        )

    @task(2)
    def get_vendor_by_slug(self) -> None:
        slug = random.choice(HOT_VENDOR_SLUGS)
        with self.client.get(
            f"{API_PREFIX}/vendors/{slug}",
            name="GET /vendors/{slug}",
            catch_response=True,
        ) as resp:
            if resp.status_code in (200, 404):
                resp.success()


class BuyerUser(HttpUser):
    """Simulates authenticated buyers performing cart, checkout & rating flows (20% of traffic)."""

    weight = 2
    wait_time = between(1.0, 3.0)

    def on_start(self) -> None:
        buyer_idx = next(_buyer_counter)
        self.username = f"seed_buyer_{buyer_idx:05d}"
        self.headers: dict[str, str] = {}

        payload = {"username": self.username, "password": SEED_PASSWORD}
        req_kwargs = {"data": payload} if LOGIN_USE_FORM else {"json": payload}

        with self.client.post(
            LOGIN_PATH,
            name="POST /auth/login",
            catch_response=True,
            **req_kwargs,
        ) as resp:
            if resp.status_code == 200:
                token = resp.json().get("access_token")
                if token:
                    self.headers = {"Authorization": f"Bearer {token}"}
                    resp.success()
                else:
                    resp.failure("access_token missing in login response")
            else:
                resp.failure(f"Login failed with status {resp.status_code}")

    @task(3)
    def browse_and_checkout(self) -> None:
        if not self.headers:
            return

        # 1. Pick an active, in-stock product from a real listing page
        offset = random.randint(0, 50) * 20
        list_resp = self.client.get(
            f"{API_PREFIX}/products",
            params={"limit": 20, "offset": offset},
            name="GET /products (buyer browse)",
        )
        if list_resp.status_code != 200:
            return

        products = list_resp.json()
        in_stock = [p for p in products if p.get("stock", 0) > 0]
        if not in_stock:
            return

        chosen = random.choice(in_stock)

        # 2. Add to cart
        with self.client.post(
            f"{API_PREFIX}/cart/items",
            json={"product_id": chosen["id"], "quantity": 1},
            headers=self.headers,
            name="POST /cart/items",
            catch_response=True,
        ) as add_resp:
            if add_resp.status_code not in (200, 201):
                # Concurrent buyers may deplete stock between browse and add
                if add_resp.status_code == 400:
                    add_resp.success()
                else:
                    add_resp.failure(f"Add to cart failed: {add_resp.status_code}")
                return

        # 3. Checkout with unique idempotency_key
        idempotency_key = f"locust-{uuid.uuid4().hex}"
        with self.client.post(
            f"{API_PREFIX}/orders/checkout",
            json={"idempotency_key": idempotency_key},
            headers=self.headers,
            name="POST /orders/checkout",
            catch_response=True,
        ) as co_resp:
            if co_resp.status_code == 201:
                co_resp.success()
            elif co_resp.status_code == 400:
                # Expected under high concurrency (stock depleted or balance exhausted)
                co_resp.success()
            else:
                co_resp.failure(f"Checkout failed: {co_resp.status_code}")

    @task(2)
    def rate_product(self) -> None:
        if not self.headers:
            return

        # 80/20 rule: concentrate ratings on hot products to exercise FOR UPDATE row locks
        product_id = (
            random.randint(1, 200)
            if random.random() < 0.8
            else random.randint(1, TOTAL_PRODUCTS)
        )
        score = random.randint(1, 5)

        with self.client.put(
            f"{API_PREFIX}/products/{product_id}/rating",
            json={"score": score},
            headers=self.headers,
            name="PUT /products/{id}/rating",
            catch_response=True,
        ) as resp:
            # 404 is expected for inactive seeded products; add 403 if seeded buyers own vendors
            if resp.status_code in (200, 404):
                resp.success()
            else:
                resp.failure(f"Rating failed with status {resp.status_code}")

    @task(2)
    def list_my_orders(self) -> None:
        if not self.headers:
            return
        self.client.get(
            f"{API_PREFIX}/orders",
            params={"limit": 20, "offset": 0},
            headers=self.headers,
            name="GET /orders",
        )