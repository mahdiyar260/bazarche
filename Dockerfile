FROM node:22-bookworm-slim AS storefront
WORKDIR /web
ENV NEXT_TELEMETRY_DISABLED=1
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY web/app ./app
COPY web/public ./public
COPY web/next.config.mjs .
RUN STATIC_EXPORT=1 npm run build

FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000
RUN apt-get update && apt-get install -y --no-install-recommends nginx && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN mkdir -p uploads/products && chown -R 10001:10001 uploads
COPY --chown=10001:10001 app ./app
COPY --from=storefront --chown=10001:10001 /web/out ./out
COPY --chown=10001:10001 web/serve.py .
COPY --chown=10001:10001 web/demo/seed.sql ./demo/
COPY --chown=10001:10001 deploy/nginx.conf deploy/start.sh ./
USER 10001
EXPOSE 8000
CMD ["bash", "/srv/start.sh"]
