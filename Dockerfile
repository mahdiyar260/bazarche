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
COPY requirements.txt .
# The Windows export is UTF-16 and ends with a stray "booktype" line.
RUN python -c "from pathlib import Path; p=Path('requirements.txt'); b=p.read_bytes(); s=b.decode('utf-16' if b.startswith(b'\\xff\\xfe') else 'utf-8-sig'); p.write_text(s.removesuffix('booktype').rstrip()+'\\n')" \
    && pip install --no-cache-dir -r requirements.txt redis==8.2.1 email-validator==2.4.0 python-multipart==0.0.37 argon2-cffi==25.1.0
COPY --chown=10001:10001 app ./app
COPY --from=storefront --chown=10001:10001 /web/out ./out
COPY --chown=10001:10001 web/serve.py .
COPY --chown=10001:10001 web/demo/seed.sql ./demo/
USER 10001
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn serve:app --host 0.0.0.0 --port $PORT"]
