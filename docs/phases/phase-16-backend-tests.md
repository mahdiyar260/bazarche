# Phase 16: Backend regression suite

**Objective:** Exercise each FastAPI route and each function under app/ with the actual SQL schema and Redis client.

## 1. Files modified and added
tests/conftest.py starts dedicated PostgreSQL 16 and Redis 7 containers on ephemeral loopback ports. It uses a temporary upload folder and separate credentials. Test modules group assertions by domain. The vendor deletion test exposed an incorrect hash_password lookup in vendor_service.py, corrected to password_hash.

## 2. Run from repository root
Use Python 3.12 with a running Docker daemon.

```sh
python -m pip install -r requirements-test.txt
python -m pytest tests --cov=app --cov-report=term-missing
python -m coverage json -o /tmp/bazarche-coverage.json
```

## 3. Verification
The first complete passing run exercised 38 API operations and health, including two buyers competing for one remaining item, failed checkout, duplicate keys, access controls, image validation, independent favorites, cache contention and simulated Redis failure. Coverage recorded 94% of statements. Function execution includes indirect coverage through the service and repository layers. Unexecuted statements include exception handlers. This suite excludes the browser and deployment scripts.
