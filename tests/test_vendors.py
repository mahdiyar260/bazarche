def test_store(api, shop, user, product):
    owner, vendor = shop
    path = f"vendors/{vendor['id']}"
    assert api("GET", "vendors/me", owner)["slug"] == vendor["slug"]
    assert api("GET", "vendors/" + vendor["slug"])["id"] == vendor["id"]
    assert vendor["id"] in [v["id"] for v in api("GET", "vendors?q=سفال")]
    api("PATCH", path, user, {"title": "other"}, 403)
    assert api("PATCH", path, owner, {"title": "کارگاه"})["title"] == "کارگاه"
    lookup = f"products/{product['id']}/vendor"
    store = api("GET", lookup)
    assert store["id"] == vendor["id"] and "owner_id" not in store
    api("DELETE", path, owner, {"password": "wrong-password"}, 401)
    api("DELETE", path, owner, {"password": "market-test"})
    api("GET", lookup, status=404)
