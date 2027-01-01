def test_catalog(api, product, shop, user):
    owner, vendor = shop
    path = f"products/{product['id']}"
    assert api("GET", path)["stock"] == 3
    api("PATCH", path, user, {"stock": 1}, 403)
    assert api("PATCH", path, owner, {"price": 120})["price"] == 120
    assert api("GET", "products/me", owner)[0]["price"] == 120
    for sort in ("price_asc", "price_desc", "newest", "best_selling", "top_rated"):
        query = f"products?vendor_id={vendor['id']}&q=کوزه&min_price=100&max_price=120&in_stock=true&sort_by={sort}"
        assert [p["id"] for p in api("GET", query)] == [product["id"]]
    api("GET", "products?sort_by=bad", status=422)
    api("PUT", path + "/rating", owner, {"score": 5}, 403)
    for score in (5, 3):
        result = api("PUT", path + "/rating", user, {"score": score})
        assert result["rating"] == score and result["rating_count"] == 1
    api("DELETE", path, owner)
    api("GET", path, status=404)
    api("GET", path + "/vendor", status=404)
