from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4


def test_checkout(api, user, product, shop):
    data = dict(idempotency_key=uuid4().hex)
    api("POST", "cart/items", user, dict(product_id=product["id"]), 201)
    assert (
        api("POST", "orders/checkout", user, data, 400)["error"]
        == "INSUFFICIENT_BALANCE"
    )
    assert api("GET", "cart", user)["total_items"] == 1
    api(
        "POST", "wallet/topup", user, dict(amount=100, idempotency_key=uuid4().hex), 201
    )
    order = api("POST", "orders/checkout", user, data, 201)
    api("POST", "orders/checkout", user, data, 409)
    assert api("GET", "orders", user)[0]["id"] == order["id"]
    path = f"orders/{order['id']}"
    assert api("GET", path, user)["items"][0]["subtotal"] == 100
    api("GET", path, shop[0], status=403)
    assert api("GET", "wallet/balance", user)["wallet_balance"] == 0
    assert not api("GET", "cart", user)["items"]


def test_last_item(client, api, account, product, shop):
    buyers = [account(), account()]
    path = f"products/{product['id']}"
    api("PATCH", path, shop[0], dict(stock=1))
    for buyer in buyers:
        api(
            "POST",
            "wallet/topup",
            buyer,
            dict(amount=100, idempotency_key=uuid4().hex),
            201,
        )
        api("POST", "cart/items", buyer, dict(product_id=product["id"]), 201)
    start = Barrier(2)

    def buy(buyer):
        start.wait(timeout=5)
        return client.post(
            "/api/v1/orders/checkout",
            headers={"Authorization": "Bearer " + buyer["token"]},
            json=dict(idempotency_key=uuid4().hex),
        )

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(buy, buyers))
    assert sorted(r.status_code for r in results) == [201, 400]
    assert (
        next(r.json()["error"] for r in results if r.status_code == 400)
        == "INSUFFICIENT_STOCK"
    )
    assert api("GET", path)["stock"] == 0
    assert sorted(
        api("GET", "wallet/balance", b)["wallet_balance"] for b in buyers
    ) == [0, 100]
