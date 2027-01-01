const messages = {
  INVALID_IMAGE:
    "تصویر معتبر با فرمت PNG، JPEG یا WebP و حداکثر ۱۶ مگاپیکسل انتخاب کن.",
  IMAGE_TOO_LARGE: "حجم تصویر باید حداکثر ۵ مگابایت باشد.",
  INVALID_CREDENTIALS: "نام کاربری یا رمز عبور درست نیست.",
  INVALID_PASSWORD: "رمز عبور درست نیست.",
  INSUFFICIENT_BALANCE: "موجودی کیسهٔ زر کافی نیست. کیف پولت را شارژ کن.",
  INSUFFICIENT_STOCK: "موجودی این کالا کافی نیست.",
  PRODUCT_UNAVAILABLE: "این کالا دیگر در دسترس نیست.",
  USER_ALREADY_EXISTS: "این نام کاربری یا ایمیل قبلاً ثبت شده است.",
  SELF_RATING_NOT_ALLOWED: "به کالای خودت نمی‌توانی امتیاز بدهی.",
  VENDOR_SLUG_TAKEN: "این شناسه را حجره‌دار دیگری انتخاب کرده است.",
  INVALID_PRICE_RANGE: "حداقل قیمت باید از حداکثر قیمت کمتر باشد.",
  DUPLICATE_ORDER: "این سفارش قبلاً ثبت شده. دفتر خریدها را ببین.",
  DUPLICATE_TRANSACTION: "این تراکنش قبلاً ثبت شده. گردش کیف پول را ببین.",
};
export function sessionToken() {
  try {
    return sessionStorage.token;
  } catch {
    return null;
  }
}

export async function api(path, method = "GET", body) {
  const token = sessionToken();
  const login = path === "auth/login";
  const headers = {};
  if (token) headers.Authorization = "Bearer " + token;
  const upload = body instanceof FormData;
  if (body && !login && !upload) headers["Content-Type"] = "application/json";
  const res = await fetch(path === "health" ? "/health" : "/api/v1/" + path, {
    method,
    headers,
    body: upload
      ? body
      : login
        ? new URLSearchParams(body)
        : JSON.stringify(body),
    cache: "no-store",
  });
  const data = await res.json().catch(() => null);
  if (!res.ok || data === null) {
    const message =
      messages[data?.error] ||
      (res.status === 422
        ? "مقدار واردشده را بررسی کنید. " +
          (data?.detail?.[0]?.loc?.at(-1) || "")
        : data?.message || `خطای سرویس بازارچه (${res.status})`);
    throw Object.assign(new Error(message), {
      status: res.status,
      code: data?.error,
    });
  }
  return data;
}
export const num = (n) => Number(n).toLocaleString("fa-IR");
export const money = (n) => num(n) + " تومان";
export const date = (s) => new Date(s).toLocaleDateString("fa-IR");
