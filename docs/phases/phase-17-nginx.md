# Phase 17: Single-container Nginx gateway

**Objective:** Keep one Dockerfile and one public Render port.

## 1. Files modified and added
Dockerfile installs Nginx alongside Uvicorn. deploy/start.sh renders deploy/nginx.conf, checks the configuration and starts both processes as UID 10001. It traps shutdown signals and stops the sibling if a process exits. Compose keeps its existing host ports.

## 2. Routing
Nginx serves the static Next export from /srv/out. API, health, docs, OpenAPI and product uploads go to the loopback-only Uvicorn port. The 6 MiB request cap allows multipart overhead around a 5 MiB image. Use /health as the readiness probe while migrations run.

## 3. Verification
Run docker compose up --build. Check /, /health, /docs, /openapi.json, /api/v1/products, and a gallery upload. Verify /demo/seed.sql is inaccessible. See DOCKER.md for persistent storage.
