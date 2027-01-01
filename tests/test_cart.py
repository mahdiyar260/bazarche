def test_cart(api, product, user):
    path = f"cart/items/{product['id']}"
    item = dict(product_id=product["id"])
    api("POST", "cart/items", user, item, 201)
    assert api("PATCH", path, user, {"quantity": 2})["quantity"] == 2
    assert api("GET", "cart", user)["total_amount"] == 200
    api("PATCH", path, user, {"quantity": 0}, 422)
    api("DELETE", path, user)
    api("DELETE", path, user, status=404)
    api("POST", "cart/items", user, item, 201)
    assert api("DELETE", "cart", user)["cleared_items"] == 1
    assert api("GET", "cart", user)["items"] == []
