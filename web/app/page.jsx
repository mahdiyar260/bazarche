"use client";
import Gallery from "./Gallery";
import Opening, { Wordmark } from "./Opening";
import { useEffect, useRef, useState } from "react";
import {
  Store,
  Heart,
  Search,
  UserRound,
  ArrowLeft,
  SlidersHorizontal,
  ArrowDownUp,
  Check,
  Star,
  Package,
  Wallet,
  Trash2,
  X,
  ChevronLeft,
  Plus,
  ShoppingBasket,
  ReceiptText,
  LogOut,
} from "lucide-react";
import { api, sessionToken, num, money, date } from "./api";

const sorts = {
  newest: "تازه‌رسیده‌ها",
  best_selling: "پُررونق‌ترین‌ها",
  top_rated: "دل‌پسندترین‌ها",
  price_asc: "کم‌بهاترین‌ها",
  price_desc: "پُربهاترین‌ها",
};
const fields = {
  username: "نام کاربری",
  password: "رمز عبور",
  email: "ایمیل",
  city: "شهر",
  title: "عنوان",
  description: "توضیحات",
  price: "قیمت (تومان)",
  stock: "موجودی",
  slug: "شناسه انگلیسی حجره",
  amount: "مبلغ (تومان)",
  min_price: "حداقل قیمت",
  max_price: "حداکثر قیمت",
};
const empty = { q: "", sort_by: "newest" };
function Form({ names, initial = {}, submit, label, children }) {
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        const body = Object.fromEntries(new FormData(e.currentTarget));
        for (const key in body) {
          if (body[key] === "") {
            delete body[key];
            continue;
          }
          if (
            ["amount", "price", "stock", "min_price", "max_price"].includes(key)
          )
            body[key] = Number(body[key]);
        }
        if ("is_active" in body) body.is_active = body.is_active === "true";
        submit(body);
      }}
    >
      {names.split(" ").map((k) => (
        <label key={k}>
          {fields[k]}
          <input
            name={k}
            defaultValue={initial[k] ?? ""}
            required={
              !["description", "city", "min_price", "max_price"].includes(k)
            }
            type={
              ["email", "password"].includes(k)
                ? k
                : [
                      "price",
                      "stock",
                      "amount",
                      "min_price",
                      "max_price",
                    ].includes(k)
                  ? "number"
                  : "text"
            }
            min={k === "amount" ? 1 : 0}
            minLength={k === "password" ? 6 : k === "username" ? 3 : undefined}
            pattern={k === "slug" ? "[a-z0-9\\-]+" : undefined}
          />
        </label>
      ))}
      {children}
      <button className="primary">{label}</button>
    </form>
  );
}
// Decorative vignettes from the marketplace artwork, separate from product data.
const frames = {
  potter: "0 0",
  painter: "627 0",
  metal: "0 627",
  box: "627 627",
};
function Figure({ name }) {
  return (
    <svg
      className={"figure " + name}
      aria-hidden="true"
      viewBox={frames[name] + " 627 627"}
    >
      <image href="/people.webp" width="1254" height="1254" />
    </svg>
  );
}

const headings = {
  ورود: "خوش آمدی، رفیق بازار",
  ثبت‌نام: "نامت را در دفتر بازار بنویس",
  "حساب من": "سرای من",
  "ساخت حجره": "برپایی حجره",
  "کیف پول": "کیسهٔ زر",
  فیلترها: "گزینش کالا",
  "افزودن محصول": "آوردن کالا به حجره",
  "زنبیل • سبد خرید": "زنبیل",
};
function Modal({ children, title, close }) {
  const ref = useRef();
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      className="parchment"
      aria-label={headings[title] || title}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <section>
        <div className="row">
          <Figure
            name={
              title.includes("حجره")
                ? "potter"
                : title === "کیف پول"
                  ? "metal"
                  : title.includes("سفارش")
                    ? "painter"
                    : "box"
            }
          />
          <h2>{headings[title] || title}</h2>
          <button aria-label="بستن" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </section>
    </dialog>
  );
}

export default function Page() {
  const [user, U] = useState(null),
    [cart, C] = useState({ items: [] }),
    [modal, M] = useState(null),
    [error, E] = useState(""),
    [busy, B] = useState(false);
  const [query, Q] = useState(empty),
    [keyword, K] = useState(""),
    [vendors, V] = useState(false),
    [items, I] = useState([]),
    [page, P] = useState(0),
    [revision, R] = useState(0),
    [loading, L] = useState(true),
    [failure, F] = useState("");
  const [shop, S] = useState(null);
  const pending = useRef(false),
    intent = useRef({});
  const refresh = () => R((x) => x + 1);
  function show(title, data = {}) {
    E("");
    M(title ? { title, ...data } : null);
  }
  function logout() {
    sessionStorage.removeItem("token");
    U(null);
    C({ items: [] });
    intent.current = {};
    show();
  }
  async function run(fn) {
    if (pending.current) return;
    pending.current = true;
    B(true);
    E("");
    try {
      await fn();
    } catch (e) {
      if (
        e.status === 401 &&
        !["INVALID_PASSWORD", "INVALID_CREDENTIALS"].includes(e.code)
      ) {
        logout();
        show("ورود");
      }
      E(e.message);
    } finally {
      pending.current = false;
      B(false);
    }
  }
  async function session() {
    const me = await api("users/me");
    U(me);
    C(await api("cart"));
  }
  useEffect(() => {
    if (sessionToken()) run(session);
  }, []);
  useEffect(() => {
    let live = true;
    L(true);
    F("");
    const params = new URLSearchParams({
      ...query,
      offset: page * 12,
      limit: 12,
    });
    if (!query.q) params.delete("q");
    if (vendors) params.delete("sort_by");
    const path = (vendors ? "vendors" : "products") + "?" + params;
    // Retry only public reads after a temporary network or gateway failure.
    api(path)
      .catch(async (err) => {
        if (!live || (err.status && ![502, 503, 504].includes(err.status)))
          throw err;
        const health = await api("health").catch(() => null);
        if (!live || health?.status !== "ok") throw err;
        return api(path);
      })
      .then((rows) => {
        if (live) I((old) => (page ? [...old, ...rows] : rows));
      })
      .catch((err) => {
        if (live) {
          F(err.status ? err.message : "دسترسی به بازارچه ممکن نشد");
          I([]);
        }
      })
      .finally(() => {
        if (live) L(false);
      });
    return () => {
      live = false;
    };
  }, [query, page, vendors, revision]);
  function catalog(q = empty, v = false, s = null) {
    I([]);
    L(true);
    Q({ ...q });
    K(q.q || "");
    P(0);
    V(v);
    S(s);
    show();
  }

  function auth(fn) {
    if (!user) return show("ورود", { resume: fn });
    run(fn);
  }
  function vendorLink(id) {
    return (
      <button
        className="vendor-link"
        onClick={() =>
          run(async () => {
            const store = await api("products/" + id + "/vendor");
            catalog({ ...empty, vendor_id: store.id }, false, store);
            document.getElementById("catalog")?.scrollIntoView();
          })
        }
      >
        <Store size={16} /> دیدن حجره
      </button>
    );
  }
  async function favorites(offset = 0) {
    show("دل‌پسندها", {
      rows: await api("favorites?offset=" + offset),
      offset,
    });
  }
  async function detail(p) {
    show("جزئیات محصول", {
      product: await api("products/" + p.id),
      favorite: await api(
        sessionToken() ? "favorites/" + p.id : "products/" + p.id + "/likes",
      ),
    });
  }
  async function changeCart(path = "", method = "GET", body) {
    const result = await api("cart" + path, method, body);
    C(method === "GET" ? result : await api("cart"));
    show("زنبیل • سبد خرید");
  }
  async function wallet(offset = 0) {
    show("کیف پول", {
      balance: (await api("wallet/balance")).wallet_balance,
      rows: await api("wallet/transactions?offset=" + offset),
      offset,
    });
  }
  async function orders(offset = 0) {
    show("سفارش‌های من", {
      rows: await api("orders?offset=" + offset),
      offset,
    });
  }
  async function pay(path, body = {}) {
    const key =
      path +
      JSON.stringify(body) +
      JSON.stringify(cart.items.map((x) => [x.product_id, x.quantity]));
    intent.current[key] ??=
      crypto.randomUUID?.() ??
      Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) =>
        b.toString(16).padStart(2, "0"),
      ).join("");
    const result = await api(path, "POST", {
      ...body,
      idempotency_key: intent.current[key],
    });
    delete intent.current[key];
    if (body.amount) await wallet();
    else {
      show("جزئیات سفارش", { order: result });
      C({ items: [] });
      P(0);
      refresh();
    }
  }
  async function manage(offset = 0) {
    let vendor;
    try {
      vendor = await api("vendors/me");
    } catch (e) {
      if (e.status !== 404) throw e;
      return show("ساخت حجره");
    }
    show("حجره من", {
      vendor,
      rows: await api("products/me?offset=" + offset),
      offset,
    });
  }
  function edit(path, method, body) {
    run(async () => {
      const saved = await api(path, method, body);
      P(0);
      refresh();
      if (path === "products" && method === "POST")
        return show("ویرایش محصول", { product: saved });
      await manage();
    });
  }
  const filtered =
    query.in_stock || query.min_price != null || query.max_price != null;
  const rows = items;
  const shortcuts = [
    ["potter", "حجرهٔ من", "مدیریت محصولات", () => manage()],
    ["painter", "دفتر خریدها", "سفارش‌های من", () => orders()],
    ["metal", "کیسهٔ زر", "کیف پول", () => wallet()],
    ["box", "زنبیل", "سبد خرید", () => changeCart()],
  ];

  const { title, product: p, vendor: v, order, offset } = modal || {};
  const pager = (fn) => (
    <div className="row">
      {offset > 0 && (
        <button onClick={() => run(() => fn(offset - 20))}>قبلی</button>
      )}
      {modal.rows.length === 20 && (
        <button onClick={() => run(() => fn(offset + 20))}>بعدی</button>
      )}
    </div>
  );
  const [opening, setOpening] = useState(null);
  useEffect(() => {
    let play = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    try {
      play = play && !sessionStorage.marketSeen;
      if (play) sessionStorage.marketSeen = "1";
    } catch {
      // Storage may be unavailable in private browsing.
    }
    setOpening(play);
  }, []);
  const remove = (name, path) => show("حذف " + name, { path });

  return (
    <>
      {opening === null && <div className="opening-cover" aria-hidden="true" />}
      {opening && <Opening close={() => setOpening(false)} />}
      <section className={"marketSky" + (shop || query.q ? " compact" : "")}>
        <button
          className="signature"
          onClick={() => catalog()}
          aria-label="بازگشت به میدان بازار"
        >
          <Wordmark />
        </button>
        <h1>هر حجره، یک قصه</h1>
        <header>
          <div className="wrap bar">
            <nav>
              <button
                className={!vendors ? "active" : ""}
                onClick={() => catalog()}
              >
                محصولات
              </button>
              <button
                className={vendors ? "active" : ""}
                onClick={() => catalog(empty, true)}
              >
                حجره‌ها
              </button>
            </nav>
            <div className="actions">
              <button
                aria-label="سبد خرید"
                onClick={() => auth(() => changeCart())}
              >
                <ShoppingBasket />
                <span>زنبیل</span>
                {cart.total_items > 0 && <i>{num(cart.total_items)}</i>}
              </button>
              <button
                className="account"
                onClick={() => show(user ? "حساب من" : "ورود")}
              >
                <UserRound />
                {user ? user.username : "به بازار بپیوند"}
              </button>
            </div>
          </div>
        </header>
        <form
          className="search"
          onSubmit={(e) => {
            e.preventDefault();
            catalog({ ...empty, q: keyword.trim() }, vendors);
          }}
        >
          <button aria-label="جستجو">
            <Search />
          </button>
          <input
            type="search"
            aria-label={vendors ? "جستجوی حجره" : "جستجوی محصول"}
            maxLength={100}
            value={keyword}
            onChange={(e) => K(e.target.value)}
            placeholder={vendors ? "نام حجره را بنویس…" : "در پی چه می‌گردی؟"}
          />
        </form>
      </section>
      <main className="wrap">
        {!query.q && !shop && (
          <div className="shortcuts">
            {shortcuts.map(([name, label, hint, fn]) => (
              <button key={name} onClick={() => auth(fn)}>
                <Figure name={name} />
                <span>
                  <b>{label}</b>
                  <small>{hint}</small>
                </span>
                <ChevronLeft size={17} />
              </button>
            ))}
          </div>
        )}
        <div className="row heading" id="catalog">
          <h2>
            {shop?.title ||
              (vendors
                ? "حجره‌های بازارچه"
                : query.q
                  ? "نتایج جستجو برای «" + query.q + "»"
                  : "راستهٔ بازار")}
          </h2>
          {shop && (
            <button onClick={() => catalog(empty, true)}>همه حجره‌ها</button>
          )}
          {!vendors && (
            <div className="row catalog-tools">
              <button className="outline" onClick={() => show("فیلترها")}>
                <SlidersHorizontal />
                گزینش کالا
                {(query.in_stock ||
                  query.max_price != null ||
                  query.min_price != null) &&
                  " •"}
              </button>
              <button className="outline" onClick={() => show("چینش راسته")}>
                <ArrowDownUp />
                چینش راسته
                {query.sort_by !== "newest" && " •"}
              </button>
            </div>
          )}
        </div>
        {shop && <p>{shop.description}</p>}
        {failure && (
          <button
            onClick={() => {
              P(0);
              refresh();
            }}
          >
            {failure} • تلاش دوباره
          </button>
        )}
        <div className="grid">
          {rows.map((x) => (
            <article key={x.id}>
              {vendors ? (
                <button
                  className="card"
                  onClick={() =>
                    run(async () => {
                      const store = await api("vendors/" + x.slug);
                      catalog({ ...empty, vendor_id: store.id }, false, store);
                    })
                  }
                >
                  <Figure
                    name={["box", "potter", "metal", "painter"][x.id % 4]}
                  />
                  <h3>{x.title}</h3>
                  <span>{x.description}</span>
                </button>
              ) : (
                <>
                  <button className="card" onClick={() => run(() => detail(x))}>
                    {x.images?.length ? (
                      <img className="cover" src={x.images[0]} alt="" />
                    ) : (
                      <div className="row niche">
                        <Package />
                        <small>مشاهده محصول ‹</small>
                      </div>
                    )}
                    <h3>{x.title}</h3>
                    <div className="row">
                      <span>امتیاز</span>

                      <span>
                        <Star size={15} />
                        {num(x.rating)}
                      </span>
                    </div>
                    <b>{x.stock === 0 ? "ناموجود" : money(x.price)}</b>
                  </button>
                  {vendorLink(x.id)}
                </>
              )}
            </article>
          ))}
        </div>
        {loading ? (
          <p>در حال دریافت…</p>
        ) : !rows.length ? (
          !failure && (
            <div className="vacant">
              <Figure name={query.q ? "painter" : "potter"} />
              <div>
                <h3>
                  {query.q || filtered
                    ? "با این نشانی چیزی پیدا نکردیم"
                    : vendors
                      ? "هنوز حجره‌ای برپا نشده"
                      : "هنوز کالایی در این راسته نیست"}
                </h3>
                {query.q || filtered ? (
                  <button onClick={() => catalog(empty, vendors)}>
                    پاک کردن جستجو و فیلترها
                  </button>
                ) : shop ? (
                  <button onClick={() => catalog(empty, true)}>
                    دیدن دیگر حجره‌ها
                  </button>
                ) : (
                  <button onClick={() => auth(() => manage())}>
                    به حجرهٔ من برو <ArrowLeft size={17} />
                  </button>
                )}
              </div>
            </div>
          )
        ) : (
          items.length === (page + 1) * 12 && (
            <button className="outline more" onClick={() => P(page + 1)}>
              نمایش بیشتر
            </button>
          )
        )}
      </main>
      {error && !modal && (
        <button className="toast" onClick={() => E("")}>
          {error} ×
        </button>
      )}
      {modal && (
        <Modal key={title} title={title} close={() => !busy && show()}>
          <fieldset disabled={busy} className="stack">
            {["ورود", "ثبت‌نام"].includes(title) && (
              <>
                <Form
                  names={
                    title === "ورود"
                      ? "username password"
                      : "username email city password"
                  }
                  label={
                    title === "ورود" ? "بازگشت به بازار" : "نام‌نویسی در بازار"
                  }
                  submit={(data) =>
                    run(async () => {
                      if (title === "ثبت‌نام")
                        await api("auth/register", "POST", data);
                      sessionStorage.token = (
                        await api("auth/login", "POST", {
                          username: data.username,
                          password: data.password,
                        })
                      ).access_token;
                      await session();
                      if (modal.resume) await modal.resume();
                      else show("حساب من");
                    })
                  }
                />
                <button
                  onClick={() =>
                    show(title === "ورود" ? "ثبت‌نام" : "ورود", {
                      resume: modal.resume,
                    })
                  }
                >
                  {title === "ورود" ? "نام‌نویسی در بازار" : "بازگشت به بازار"}
                </button>
              </>
            )}
            {title === "حساب من" && user && (
              <>
                <button className="line" onClick={() => show("ویرایش حساب")}>
                  <UserRound />
                  {user.username} • ویرایش حساب
                </button>
                <button className="line" onClick={() => run(() => wallet())}>
                  <Wallet />
                  کیف پول
                </button>
                <button className="line" onClick={() => run(() => orders())}>
                  <ReceiptText />
                  سفارش‌های من
                </button>
                <button className="line" onClick={() => run(() => manage())}>
                  <Store />
                  حجره من
                </button>
                <button className="line" onClick={() => run(() => favorites())}>
                  <Heart />
                  دل‌پسندها
                </button>
                <button onClick={logout}>
                  <LogOut />
                  بدرود بازار
                </button>
              </>
            )}
            {title === "ویرایش حساب" && (
              <>
                <Form
                  names="username email city"
                  initial={user}
                  label="ذخیره"
                  submit={(data) =>
                    run(async () => {
                      U(await api("users/me", "PATCH", data));
                      show("حساب من");
                    })
                  }
                />
                <button onClick={() => remove("حساب", "users/me")}>
                  حذف حساب
                </button>
              </>
            )}
            {title === "چینش راسته" && (
              <div className="sort-options">
                {Object.entries(sorts).map(([key, label]) => (
                  <button
                    key={key}
                    className="row"
                    aria-pressed={query.sort_by === key}
                    onClick={() =>
                      catalog({ ...query, sort_by: key }, false, shop)
                    }
                  >
                    {label}
                    {query.sort_by === key && <Check size={18} />}
                  </button>
                ))}
              </div>
            )}
            {title === "فیلترها" && (
              <>
                <Form
                  names="min_price max_price"
                  initial={query}
                  label="اعمال فیلتر"
                  submit={(data) =>
                    catalog(
                      {
                        ...empty,
                        q: query.q,
                        sort_by: query.sort_by,
                        ...(shop && { vendor_id: shop.id }),
                        ...data,
                      },
                      false,
                      shop,
                    )
                  }
                >
                  <label>
                    <input
                      type="checkbox"
                      name="in_stock"
                      value="true"
                      defaultChecked={!!query.in_stock}
                    />{" "}
                    فقط کالاهای موجود
                  </label>
                </Form>
                <button
                  onClick={() =>
                    catalog(
                      {
                        ...empty,
                        q: query.q,
                        ...(shop && { vendor_id: shop.id }),
                      },
                      false,
                      shop,
                    )
                  }
                >
                  پاک کردن فیلترها
                </button>
              </>
            )}
            {title === "دل‌پسندها" && (
              <>
                {!modal.rows.length && <p>در این صفحه کالایی نیست.</p>}
                {modal.rows.map((item) => (
                  <div key={item.id}>
                    <button
                      className="line"
                      key={item.id}
                      onClick={() => run(() => detail(item))}
                    >
                      <Heart fill="currentColor" />
                      {item.title} · {money(item.price)}
                    </button>
                    {vendorLink(item.id)}
                  </div>
                ))}
                {pager(favorites)}
              </>
            )}
            {title === "جزئیات محصول" && (
              <>
                <h3>{p.title}</h3>
                <Gallery product={p} />
                {vendorLink(p.id)}
                <button
                  className="line"
                  aria-pressed={modal.favorite.liked}
                  onClick={() =>
                    auth(async () => {
                      const favorite = await api(
                        "favorites/" + p.id,
                        modal.favorite.liked ? "DELETE" : "PUT",
                      );
                      show(title, { ...modal, favorite });
                    })
                  }
                >
                  <Heart
                    color="#983d28"
                    fill={modal.favorite.liked ? "#983d28" : "none"}
                  />
                  {modal.favorite.liked
                    ? "برداشتن از دل‌پسندها"
                    : "افزودن به دل‌پسندها"}{" "}
                  · {num(modal.favorite.likes)}
                </button>
                <p>{p.description}</p>
                <b>{money(p.price)}</b>

                <>
                  <div>
                    امتیاز {num(p.rating)} • موجودی {num(p.stock)}
                  </div>
                  <div>امتیاز شما</div>
                  <div className="stars">
                    {[1, 2, 3, 4, 5].map((score) => (
                      <button
                        key={score}
                        aria-label={num(score) + " ستاره"}
                        onClick={() =>
                          auth(async () => {
                            const r = await api(
                              "products/" + p.id + "/rating",
                              "PUT",
                              { score },
                            );
                            show(title, {
                              favorite: modal.favorite,
                              product: { ...p, rating: r.rating },
                              score,
                            });
                            P(0);
                            refresh();
                          })
                        }
                      >
                        <Star fill={score <= modal.score ? "gold" : "none"} />
                      </button>
                    ))}
                  </div>
                  {modal.score && "امتیاز شما ثبت شد"}
                  <button
                    className="primary"
                    disabled={!p.stock}
                    onClick={() =>
                      auth(() =>
                        changeCart("/items", "POST", {
                          product_id: p.id,
                          quantity: 1,
                        }),
                      )
                    }
                  >
                    افزودن به زنبیل خرید
                  </button>
                </>
              </>
            )}
            {title === "زنبیل • سبد خرید" &&
              (cart.items.length ? (
                <>
                  {cart.items.map((x) => (
                    <div key={x.id}>
                      <b>{x.title}</b>
                      {vendorLink(x.product_id)}
                      <div className="row">
                        <button
                          aria-label="افزایش تعداد"
                          disabled={x.quantity >= Math.min(100, x.stock)}
                          onClick={() =>
                            run(() =>
                              changeCart("/items/" + x.product_id, "PATCH", {
                                quantity: x.quantity + 1,
                              }),
                            )
                          }
                        >
                          +
                        </button>
                        {num(x.quantity)}
                        <button
                          aria-label={
                            x.quantity === 1 ? "حذف کالا" : "کاهش تعداد"
                          }
                          onClick={() =>
                            run(() =>
                              changeCart(
                                "/items/" + x.product_id,
                                x.quantity === 1 ? "DELETE" : "PATCH",
                                x.quantity === 1
                                  ? undefined
                                  : { quantity: x.quantity - 1 },
                              ),
                            )
                          }
                        >
                          {x.quantity === 1 ? <Trash2 /> : "−"}
                        </button>
                        {x.is_available ? money(x.subtotal) : "ناموجود"}
                      </div>
                    </div>
                  ))}
                  <button
                    onClick={() =>
                      confirm("سبد خالی شود؟") &&
                      run(() => changeCart("", "DELETE"))
                    }
                  >
                    خالی کردن سبد
                  </button>
                  <button onClick={() => run(() => wallet())}>
                    افزودن زر به کیسه
                  </button>
                  <button
                    className="primary"
                    disabled={cart.items.some((x) => !x.is_available)}
                    onClick={() => run(() => pay("orders/checkout"))}
                  >
                    مهر تأیید و پرداخت • {money(cart.total_amount)}
                  </button>
                </>
              ) : (
                <div className="vacant">
                  <Figure name="box" />
                  <div>
                    <h3>هنوز چیزی در زنبیلت نگذاشته‌ای</h3>
                    <button onClick={() => catalog()}>
                      گشتی در بازار <ArrowLeft />
                    </button>
                  </div>
                </div>
              ))}
            {title === "کیف پول" && (
              <>
                <b>موجودی {money(modal.balance)}</b>
                <Form
                  names="amount"
                  label="افزودن زر به کیسه"
                  submit={(data) => run(() => pay("wallet/topup", data))}
                />
                <h3>تراکنش‌ها</h3>
                {!modal.rows.length && "تراکنشی در این صفحه نیست."}
                {modal.rows.map((x) => (
                  <div className="row" key={x.id}>
                    {date(x.created_at)} •{" "}
                    {x.tx_type === "topup" ? "شارژ" : "خرید"}{" "}
                    <b>{money(x.amount)}</b>
                  </div>
                ))}
                {pager(wallet)}
              </>
            )}
            {title === "سفارش‌های من" && (
              <>
                {!modal.rows.length && "هنوز خریدی در دفترت ثبت نشده."}
                {modal.rows.map((x) => (
                  <button
                    className="line"
                    key={x.id}
                    onClick={() =>
                      run(async () =>
                        show("جزئیات سفارش", {
                          order: await api("orders/" + x.id),
                        }),
                      )
                    }
                  >
                    {date(x.created_at)} • {money(x.total_amount)}
                    <ChevronLeft />
                  </button>
                ))}
                {pager(orders)}
              </>
            )}
            {order && (
              <>
                <b>
                  سفارش {num(order.id)} •{" "}
                  {order.status === "paid" ? "پرداخت شد" : order.status}
                </b>
                {order.items.map((x) => (
                  <div key={x.id}>
                    {x.title} × {num(x.quantity)} • {money(x.subtotal)}
                    {vendorLink(x.product_id)}
                  </div>
                ))}
                <b>جمع {money(order.total_amount)}</b>
              </>
            )}
            {title === "حجره من" && (
              <>
                <button
                  className="line"
                  onClick={() => show("ویرایش حجره", { vendor: v })}
                >
                  {v.title} • ویرایش حجره
                </button>
                <button
                  className="primary"
                  onClick={() => show("افزودن محصول")}
                >
                  <Plus />
                  آوردن کالا به حجره
                </button>
                {modal.rows.map((x) => (
                  <button
                    className="line"
                    key={x.id}
                    onClick={() => show("ویرایش محصول", { product: x })}
                  >
                    {x.title}
                    <ChevronLeft />
                  </button>
                ))}
                {pager(manage)}
              </>
            )}
            {[
              "ساخت حجره",
              "ویرایش حجره",
              "ویرایش محصول",
              "افزودن محصول",
            ].includes(title) &&
              (() => {
                const store = title.includes("حجره"),
                  obj = v || p,
                  path =
                    (store ? "vendors" : "products") +
                    (obj ? "/" + obj.id : "");
                return (
                  <>
                    {p && (
                      <Gallery
                        product={p}
                        change={(action) =>
                          run(async () => {
                            const update = (images) => {
                              M((previous) => ({
                                ...previous,
                                product: { ...previous.product, images },
                              }));
                              refresh();
                            };
                            const result = await action(update);
                            if (result) update(result);
                          })
                        }
                      />
                    )}
                    <Form
                      names={
                        store
                          ? "title description" + (obj ? "" : " slug")
                          : "title description price stock"
                      }
                      initial={obj}
                      label={store || obj ? "ذخیره" : "ثبت و افزودن تصویر"}
                      submit={(data) =>
                        edit(path, obj ? "PATCH" : "POST", data)
                      }
                    >
                      {obj && (
                        <select
                          aria-label="وضعیت"
                          name="is_active"
                          defaultValue={String(obj.is_active)}
                        >
                          <option value="true">فعال</option>
                          <option value="false">غیرفعال</option>
                        </select>
                      )}
                    </Form>
                    {obj && (
                      <button
                        onClick={() =>
                          store
                            ? remove("حجره", path)
                            : confirm("محصول حذف شود؟") && edit(path, "DELETE")
                        }
                      >
                        حذف
                      </button>
                    )}
                  </>
                );
              })()}
            {modal.path && (
              <Form
                names="password"
                label={title + " برای همیشه"}
                submit={(data) =>
                  run(async () => {
                    await api(modal.path, "DELETE", data);
                    if (modal.path === "users/me") logout();
                    catalog();
                    refresh();
                  })
                }
              />
            )}
          </fieldset>
          {busy && <small>در حال انجام…</small>}
          {error && <p role="alert">{error}</p>}
        </Modal>
      )}
    </>
  );
}
