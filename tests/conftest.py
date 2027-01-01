import subprocess
import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    containers = []

    def start(image, port, probe, *options):
        container = subprocess.check_output(
            [
                "docker",
                "run",
                "-d",
                "--rm",
                "-p",
                f"127.0.0.1::{port}",
                *options,
                image,
            ],
            text=True,
        ).strip()
        containers.append(container)
        for _ in range(100):
            if (
                subprocess.run(
                    ["docker", "exec", container, *probe], capture_output=True
                ).returncode
                == 0
            ):
                break
            time.sleep(0.2)
        else:
            pytest.fail(f"{image} not ready")
        return (
            subprocess.check_output(["docker", "port", container, str(port)], text=True)
            .strip()
            .split(":")[-1]
        )

    password = uuid4().hex
    try:
        pg = start(
            "postgres:16-alpine",
            5432,
            ["pg_isready", "-h", "127.0.0.1", "-U", "postgres"],
            "-e",
            "POSTGRES_PASSWORD=" + password,
        )
        redis = start("redis:7-alpine", 6379, ["redis-cli", "ping"])
        with pytest.MonkeyPatch.context() as patch:
            for key, value in dict(
                POSTGRES_HOST="127.0.0.1",
                POSTGRES_PORT=pg,
                POSTGRES_DB="postgres",
                POSTGRES_USER="postgres",
                POSTGRES_PASSWORD=password,
                JWT_SECRET_KEY=uuid4().hex,
                JWT_ALGORITHM="HS256",
                REDIS_HOST="127.0.0.1",
                REDIS_PORT=redis,
                REDIS_DB="0",
                REDIS_PASSWORD="",
                CACHE_ENABLED="true",
                UPLOAD_DIR=str(tmp_path_factory.mktemp("uploads")),
            ).items():
                patch.setenv(key, value)
            from app.core.config import get_settings

            get_settings.cache_clear()
            from app.main import app

            with TestClient(app) as http:
                yield http
            get_settings.cache_clear()
    finally:
        if containers:
            subprocess.run(["docker", "stop", *containers], check=True)


@pytest.fixture
def api(client):
    def request(method, path, user=None, body=None, status=200, **kwargs):
        headers = {"Authorization": "Bearer " + user["token"]} if user else {}
        response = client.request(
            method, "/api/v1/" + path, headers=headers, json=body, **kwargs
        )
        assert response.status_code == status, response.text
        return response.json()

    return request


@pytest.fixture
def account(api):
    def register():
        name = "user" + uuid4().hex[:12]
        credentials = dict(username=name, password="market-test")
        user = api(
            "POST",
            "auth/register",
            body=dict(**credentials, email=name + "@example.com"),
            status=201,
        )
        user["token"] = api("POST", "auth/login", data=credentials)["access_token"]
        return user

    return register


@pytest.fixture
def user(account):
    return account()


@pytest.fixture
def shop(api, account):
    seller = account()
    vendor = api(
        "POST", "vendors", seller, dict(title="سفال لالجین", slug=uuid4().hex), 201
    )
    return seller, vendor


@pytest.fixture
def product(api, shop):
    seller, vendor = shop
    return api("POST", "products", seller, dict(title="کوزه", price=100, stock=3), 201)
