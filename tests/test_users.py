def test_profile(api, user):
    assert api("GET", "users/me", user)["id"] == user["id"]
    assert api("PATCH", "users/me", user, {"city": "یزد"})["city"] == "یزد"
    assert not api("DELETE", "users/me", user, {"password": "market-test"})["is_active"]
    api("GET", "users/me", user, status=401)
