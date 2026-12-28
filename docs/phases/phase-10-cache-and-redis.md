# پیاده‌سازی لایه کش Redis (الگوی Cache-Aside)

## هدف
کاهش فشار کوئری‌های خواندنی و صف انتظار روی استخر اتصال PostgreSQL در اندپوینت‌های عمومی پروژه **Bazarche**، با استفاده از معماری **Cache-Aside** روی Redis و رفتار **Fail-Open** (در صورت قطع بودن یا خطای Redis، API کرش نمی‌کند و مستقیم به دیتابیس می‌رود).

## فایل‌های ایجاد و ویرایش‌شده

| فایل | نقش و تغییر اصلی |
| --- | --- |
| `docker-compose.yml` | افزودن سرویس `bazarche_redis` با ایمیج `redis:7-alpine` و `healthcheck` |
| `app/core/config.py` | افزودن تنظیمات Redis، کلید `CACHE_ENABLED`، property `redis_url` و اندازه استخر PostgreSQL |
| `app/db/session.py` | اتصال `min_size` و `max_size` استخر `asyncpg` به `settings` |
| `app/core/redis_client.py` | کلاس `RedisClient` (بر پایه `redis.asyncio`) و فکتوری `get_redis_client()` با `@lru_cache` |
| `app/core/cache.py` | کلاس `CacheService` و فکتوری `get_cache()` برای مدیریت کش، نسخه‌بندی لیست، کش منفی و قفل ضد Stampede |
| `app/main.py` | اتصال/قطع Redis در `lifespan` و گزارش وضعیت Redis (`ok` / `down` / `disabled`) در `GET /health` |
| `app/services/product_service.py` | کلاس `ProductCachePolicy`، کش کردن لیست و جزئیات عمومی محصول و پاک‌سازی در عملیات نوشتن |
| `app/services/vendor_service.py` | کلاس `VendorCachePolicy`، کش کردن لیست و جزئیات عمومی غرفه و پاک‌سازی در عملیات نوشتن |
| `app/services/order_service.py` | پاک‌سازی کلید `product:detail:{id}` محصولات خریداری‌شده پس از commit شدن تراکنش `checkout` |
| `app/api/v1/product.py` | حذف `Depends(get_db)` از `GET /products` و `GET /products/{product_id}` |
| `app/api/v1/vendor.py` | حذف `Depends(get_db)` از `GET /vendors` و `GET /vendors/{slug}` |

## معماری و تصمیم‌های کلیدی

* **ساختار یکدست با سبک پروژه:** تمام منطق زیرساختی داخل کلاس (`RedisClient`، `CacheService`، `ProductCachePolicy`، `VendorCachePolicy`) پیاده شده و دسترسی به نمونه‌ها با `@lru_cache` انجام می‌شود؛ بدون پیشوند `_` و بدون متغیر سراسری پراکنده.
* **گرفتن اتصال دیتابیس به‌صورت Lazy:** در ۴ اندپوینت عمومی، `Depends(get_db)` از روتر برداشته شده و `async with db.get_pool().acquire() as conn` فقط داخل `load_from_db()` روی **Cache Miss** اجرا می‌شود تا درخواست‌های **Cache Hit** استخر اتصال پستگرس را اشغال نکنند.
* **رفتار Fail-Open:** با `REDIS_SOCKET_TIMEOUT=0.2` و `retry_on_timeout=False`، در صورت خطا یا در دسترس نبودن Redis، خواندن مستقیم از دیتابیس انجام می‌شود و عملیات نوشتن متوقف نمی‌گردد.
* **نسخه‌بندی لیست‌ها به‌جای `KEYS`/`SCAN`:** کلید لیست‌ها بر اساس شمارنده `cache:ver:{namespace}` ساخته می‌شود؛ برای باطل کردن کل کش لیست یک بخش فقط دستور `INCR` اجرا می‌شود.
* **نرمال‌سازی و هش کلید لیست:** متد `build_list_key` مقادیر `None` و رشته‌های خالی را حذف، رشته‌ها را `strip().lower()` و دیکشنری پارامترها را مرتب می‌کند و با ۲۰ کاراکتر اول SHA-256 کلیدی با فرمت `{namespace}:v{version}:{digest}` می‌سازد.
* **محافظت در برابر Cache Stampede:** روی صفحه اول لیست‌ها (`offset == 0`) قفل کوتاه‌مدت `lock:{key}` با `nx=True` و `ex=3s` گرفته می‌شود. فقط درخواست اول دیتابیس را می‌خواند و بقیه تا ۴ بار (هر بار `25ms`) منتظر کش می‌مانند؛ آزادسازی قفل با اسکریپت اتمیک Lua و بررسی `token` مالک قفل انجام می‌شود.
* **کش منفی (Negative Caching):** پاسخ‌های ناموجود (`404`) در جزئیات محصول و غرفه با برچسب `MISSING_SENTINEL` به مدت `15s` کش می‌شوند تا درخواست‌های تکراری برای شناسه ناموجود به دیتابیس فشار نیاورند.
* **دور زدن کش در صفحه‌بندی عمیق:** درخواست‌های لیست با `limit > 50` یا `offset > 40` کش نمی‌شوند تا فضای `256mb` ردیس برای صفحات داغ محفوظ بماند.
* **پاک‌سازی بعد از تراکنش:** در `rate_product` و `checkout`، حذف کلید فقط پس از خروج موفق از بلوک `conn.transaction()` اجرا می‌شود تا در صورت rollback، کش بی‌دلیل پاک نشود و قفل دیتابیس معطل Redis نماند.

## نقشه کلیدها، TTLها و استراتژی پاک‌سازی

| الگوی کلید | TTL | قفل / کش منفی | پاک‌سازی (Invalidation) |
| --- | --- | --- | --- |
| `products:list:v{ver}:{hash}` | داغ بدون فیلتر: `60s`، فیلتردار: `45s`، سرچ (`q`): `30s` | قفل روی `offset == 0` | `bump` توسط `create_product`، `update_product`، `delete_product`، `delete_vendor` و `update_vendor` (در صورت تغییر `is_active` یا `title`) |
| `product:detail:{product_id}` | `45s` | کش منفی `15s` | `delete` توسط `create_product`، `update_product`، `delete_product`، `rate_product` و `order_service.checkout` |
| `vendors:list:v{ver}:{hash}` | داغ: `120s`، سرچ (`q`): `60s` | قفل روی `offset == 0` | `bump` توسط `create_vendor`، `update_vendor`، `delete_vendor` |
| `vendor:slug:{slug}` | `180s` | کش منفی `15s` | `delete` توسط `create_vendor`، `update_vendor`، `delete_vendor` |
| `cache:ver:{namespace}` | بدون انقضا (یا LRU) | — | افزایش با `INCR` هنگام تغییر داده |
| `lock:{key}` | `3s` | — | حذف اتمیک با Lua پس از پایان بارگذاری |

## تصمیم‌های آگاهانه (Trade-offs)
* **عدم `bump` لیست محصولات در `rate_product` و `checkout`:** برای جلوگیری از افت نرخ Cache Hit زیر بار نوشتن هم‌زمان، در این دو عملیات فقط کلید `product:detail:{id}` حذف می‌شود و تغییرات امتیاز یا موجودی در لیست پس از انقضای `30–60s` منعکس می‌گردند.
* **جزئیات محصول هنگام تغییر غرفه:** در `update_vendor` و `delete_vendor`، کش `products:list` باطل می‌شود اما کلیدهای `product:detail:{id}` مربوط به محصولات آن غرفه با همان انقضای `45s` تازه می‌شوند.
* **حساسیت به حروف در `vendor:slug:{slug}`:** برای تطابق با جست‌وجوی دیتابیس، فقط `strip()` اعمال شده و از `.lower()` استفاده نشده است.

## تنظیمات زیرساخت و متغیرهای محیطی

**تنظیمات Redis در `docker-compose.yml`:**
* ایمیج: `redis:7-alpine` (نام کانتینر: `bazarche_redis`)
* حافظه: `--maxmemory 256mb` با سیاست `--maxmemory-policy allkeys-lru`
* بدون persistence: `--save ""` و `--appendonly no`
* پورت: `127.0.0.1:${REDIS_PORT:-6379}:6379` (دسترسی محدود به لوکال)

**متغیرهای `app/core/config.py`:**
* `POSTGRES_POOL_MIN_SIZE=5` و `POSTGRES_POOL_MAX_SIZE=20`
* `REDIS_HOST=127.0.0.1`، `REDIS_PORT=6379`، `REDIS_DB=0`
* `REDIS_PASSWORD=None` *(در صورت فعال‌سازی پسورد، فرمت `redis://:password@...` در `redis_url` و فلگ `--requirepass` در `docker-compose.yml` باید تنظیم باشند)*
* `REDIS_SOCKET_TIMEOUT=0.2` و `CACHE_ENABLED=True`

## چک‌لیست تست و راستی‌آزمایی (پس از روشن شدن سرور/Docker)

1. بررسی نبود خطای ایمپورت (حتی با Docker خاموش):
   ```bash
   python -c "import app.main; print('OK')"
   ```
2. بالا آوردن Redis و تست اتصال:
   ```bash
   docker compose up -d redis
   docker exec -it bazarche_redis redis-cli ping
   ```
   خروجی مورد انتظار: `PONG`
3. بررسی `GET http://127.0.0.1:8000/health` (انتظار `{"status":"ok","redis":"ok"}`).
4. زدن درخواست به `GET /api/v1/products` و `GET /api/v1/products/{id}` و مشاهده کلیدها:
   ```bash
   docker exec -it bazarche_redis redis-cli keys "*"
   ```
5. انجام یک `PATCH` یا `checkout` روی محصول تست و تأیید پاک شدن `product:detail:{id}`.
6. اجرای مجدد Locust و مقایسه RPS و تأخیر با بنچمارک قبلی (در صورت باقی ماندن گلوگاه روی تأخیر، قدم بعدی تنظیم تعداد ورکرهای `uvicorn` و `POSTGRES_POOL_MAX_SIZE` است).