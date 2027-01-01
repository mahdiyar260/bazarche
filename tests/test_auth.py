def test_credentials(api, user):
    data = dict(username=user["username"], password="invalid")
    assert (
        api("POST", "auth/login", data=data, status=401)["error"]
        == "INVALID_CREDENTIALS"
    )
    api("POST", "auth/register", body=dict(**data, email=user["email"]), status=409)
    api("GET", "users/me", status=401)
    api("GET", "users/me", {"token": "invalid"}, status=401)
