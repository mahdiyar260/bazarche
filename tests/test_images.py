from io import BytesIO
from uuid import UUID
from PIL import Image


def test_gallery(client, api, shop, product, user):
    owner, _ = shop
    path = f"products/{product['id']}"
    image = BytesIO()
    Image.new("RGB", (24, 24), "red").save(image, "PNG")

    def send(who, data, status):
        return api(
            "POST",
            path + "/images",
            who,
            status=status,
            files={"file": ("original.png", data, "image/png")},
        )

    send(user, image.getvalue(), 403)
    send(owner, b"invalid", 422)
    send(owner, b"x" * (5 * 1024 * 1024 + 1), 413)
    (first,) = send(owner, image.getvalue(), 201)
    assert api("GET", path)["images"] == [first]
    a, b = send(owner, image.getvalue(), 201)
    assert a == first and b != a
    assert Image.open(BytesIO(client.get(b).content)).format == "WEBP"
    target = path + "/images/" + str(UUID(b.split("/")[-1].split(".")[0]))
    api("DELETE", target, user, status=403)
    assert api("PUT", target + "/primary", owner) == [b, a]
    assert api("GET", "products/me", owner)[0]["images"] == [b, a]
    assert api("DELETE", target, owner) == [a]
    assert client.get(b).status_code == 404
    api("DELETE", target, owner, status=404)
