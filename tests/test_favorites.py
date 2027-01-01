def test_private_favorites(api, product, user, shop):
    path = f"favorites/{product['id']}"
    count = f"products/{product['id']}/likes"
    assert api("GET", count)["likes"] == 0
    api("PUT", path, status=401)
    for _ in range(2):
        assert api("PUT", path, user) == {"liked": True, "likes": 1}
    assert api("GET", "favorites", user)[0]["id"] == product["id"]
    assert api("GET", "favorites", shop[0]) == []
    api("DELETE", path, shop[0])
    assert api("GET", path, user)["liked"]
    assert api("DELETE", path, user)["likes"] == 0
    assert api("GET", "favorites", user) == []
