
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import argparse
import asyncpg
import asyncio
import random
import time


from app.core.security import hash_password
from app.core.config import get_settings

NUM_VENDORS = 5_000
NUM_BUYERS = 1_000
NUM_PRODUCTS = 50_000

CITIES = [
    "Tehran", "Mashhad", "Isfahan", "Shiraz", "Tabriz",
    "Karaj", "Qom", "Ahvaz", "Rasht", "Yazd",
]

CATEGORIES = [
    {
        "key": "electronics",
        "store_prefix": "Digital Store",
        "brands": ["Samsung", "Sony", "Apple", "Asus", "Xiaomi", "Logitech", "Anker", "Lenovo", "JBL", "Dell"],
        "items": ["Wireless Headphones", "Mechanical Keyboard", "Gaming Mouse", "Power Bank", "Smart Watch",
                  "Laptop Stand", "USB-C Hub", "Bluetooth Speaker", "Webcam", "Monitor"],
        "attrs": ["Pro", "Ultra", "Mini", "Slim", "RGB", "2026 Edition", "Fast Charge", "Noise Cancelling",
                  "Ergonomic", "Compact"],
        "price_range": (500_000, 45_000_000),
    },
    {
        "key": "kitchen",
        "store_prefix": "Kitchen House",
        "brands": ["Philips", "Bosch", "Tefal", "Moulinex", "Kenwood", "DeLonghi", "Smeg", "Panasonic", "LG", "Braun"],
        "items": ["Air Fryer", "Espresso Machine", "Blender", "Toaster", "Electric Kettle",
                  "Food Processor", "Coffee Grinder", "Hand Mixer", "Rice Cooker", "Microwave"],
        "attrs": ["Digital", "Stainless Steel", "6L", "Compact", "Touch", "Heavy Duty", "Eco", "Turbo", "Silent", "Plus"],
        "price_range": (800_000, 35_000_000),
    },
    {
        "key": "fashion",
        "store_prefix": "Fashion Gallery",
        "brands": ["Zara", "Nike", "Adidas", "Puma", "Mango", "LC Waikiki", "H&M", "Reebok", "New Balance", "Vans"],
        "items": ["Running Shoes", "Cotton Hoodie", "Denim Jacket", "Leather Backpack", "Polo Shirt",
                  "Sneakers", "Winter Coat", "Chino Pants", "Baseball Cap", "Crossbody Bag"],
        "attrs": ["Classic", "Oversized", "Slim Fit", "Waterproof", "Sport", "Casual", "Limited", "Breathable", "Lite", "Core"],
        "price_range": (300_000, 12_000_000),
    },
    {
        "key": "books",
        "store_prefix": "Book Corner",
        "brands": ["O'Reilly", "Penguin", "Oxford", "MIT Press", "Manning", "Packt", "Harper", "Springer", "Apress", "Wiley"],
        "items": ["Python Guide", "System Design", "Database Internals", "Clean Architecture", "Algorithms Handbook",
                  "World History", "Modern Philosophy", "Startup Playbook", "Data Engineering", "AI Fundamentals"],
        "attrs": ["Hardcover", "Paperback", "2nd Edition", "3rd Edition", "Illustrated", "Pocket", "Revised", "Complete", "Pro", "Essentials"],
        "price_range": (120_000, 2_500_000),
    },
    {
        "key": "sports",
        "store_prefix": "Sport Club",
        "brands": ["Decathlon", "Under Armour", "Wilson", "Speedo", "Yonex", "Spalding", "Salomon", "Asics", "Garmin", "Coleman"],
        "items": ["Yoga Mat", "Dumbbell Set", "Camping Tent", "Football", "Tennis Racket",
                  "Hiking Backpack", "Resistance Bands", "Cycling Helmet", "Fitness Tracker", "Water Bottle"],
        "attrs": ["Pro", "Lightweight", "All-Weather", "Heavy Duty", "Non-Slip", "Foldable", "Endurance", "Outdoor", "Max", "Flex"],
        "price_range": (200_000, 18_000_000),
    },
    {
        "key": "beauty",
        "store_prefix": "Beauty Studio",
        "brands": ["L'Oreal", "Nivea", "CeraVe", "Neutrogena", "Bioderma", "Clinique", "Garnier", "La Roche", "Dove", "Maybelline"],
        "items": ["Moisturizer Cream", "Sunscreen SPF50", "Face Cleanser", "Vitamin C Serum", "Hair Mask",
                  "Lip Balm", "Micellar Water", "Eye Cream", "Body Lotion", "Shampoo"],
        "attrs": ["Hydrating", "Sensitive Skin", "Oil-Free", "Organic", "Daily Care", "Repair", "Matte", "Gentle", "200ml", "50ml"],
        "price_range": (150_000, 4_500_000),
    },
    {
        "key": "home",
        "store_prefix": "Home Decor",
        "brands": ["IKEA", "Kave Home", "Zara Home", "Muji", "Philips Hue", "Xiaomi Home", "Joseph", "Brabantia", "Umbra", "Levoit"],
        "items": ["Desk Lamp", "Ergonomic Chair", "Air Purifier", "Throw Blanket", "Wall Clock",
                  "Storage Organizer", "Bookshelf", "Floor Rug", "Curtain Set", "Aroma Diffuser"],
        "attrs": ["Minimal", "Nordic", "Wooden", "LED", "Smart", "Modern", "Foldable", "Soft", "Large", "Compact"],
        "price_range": (250_000, 25_000_000),
    },
    {
        "key": "toys",
        "store_prefix": "Toy Land",
        "brands": ["LEGO", "Hasbro", "Mattel", "Ravensburger", "Bandai", "Playmobil", "Hot Wheels", "Nerf", "Fisher-Price", "Catan"],
        "items": ["Building Set", "Board Game", "1000pc Puzzle", "RC Car", "Action Figure",
                  "Card Game", "Chess Set", "Science Kit", "Plush Bear", "Track Set"],
        "attrs": ["Deluxe", "Family", "Collector", "Educational", "Mini", "Classic", "Junior", "Turbo", "Creator", "Special"],
        "price_range": (180_000, 8_000_000),
    },
    {
        "key": "auto",
        "store_prefix": "Auto Parts",
        "brands": ["Bosch Auto", "Michelin", "Castrol", "3M", "Baseus", "70mai", "Meguiar's", "Philips Auto", "Thule", "Osram"],
        "items": ["Dash Cam", "Tire Inflator", "Car Charger", "Phone Mount", "Jump Starter",
                  "Wiper Blades", "Vacuum Cleaner", "Wax Polish", "LED Headlight", "Seat Cover"],
        "attrs": ["4K", "Wireless", "Heavy Duty", "Universal", "Fast", "Magnetic", "Waterproof", "Compact", "Pro", "Night Vision"],
        "price_range": (200_000, 15_000_000),
    },
    {
        "key": "stationery",
        "store_prefix": "Office Supply",
        "brands": ["Faber-Castell", "Staedtler", "Moleskine", "Pilot", "Parker", "Casio", "Lamy", "Sharpie", "Leuchtturm", "Pentel"],
        "items": ["Hardcover Notebook", "Fountain Pen", "Scientific Calculator", "Marker Set", "Sketchbook",
                  "Mechanical Pencil", "Desk Organizer", "Planner 2026", "Highlighter Pack", "Sticky Notes"],
        "attrs": ["A5", "Dotted", "Fine Tip", "Matte", "Refillable", "Professional", "12-Pack", "Classic", "Archival", "Slim"],
        "price_range": (80_000, 3_500_000),
    },
]

COLORS = ["Black", "White", "Silver", "Gray", "Navy"]


def random_past_time(now: datetime, max_days: int = 365) -> datetime:
    return now - timedelta(seconds=random.randint(0, max_days * 86_400))


def pareto_sales_count() -> int:
    # Realistic long-tail distribution: most items have low sales, a few are bestsellers
    val = int((random.paretovariate(1.6) - 1) * 15)
    return min(val, 20_000)


async def seed(reset: bool = False) -> None:
    random.seed(42)
    t0 = time.perf_counter()
    now = datetime.now(timezone.utc)

    conn = await asyncpg.connect(get_settings().postgres_dsn)
    try:
        if reset:
            print("Resetting tables...")
            await conn.execute(
                """
                TRUNCATE TABLE
                    wallet_transactions,
                    order_items,
                    orders,
                    cart_items,
                    products,
                    vendors,
                    users
                RESTART IDENTITY CASCADE
                """
            )
        else:
            existing = await conn.fetchval(
                "SELECT COUNT(*) FROM users WHERE username LIKE 'seed_%'"
            )
            if existing and existing > 0:
                print(
                    f"Seed data already exists ({existing} seed users found). "
                    "Run with --reset to recreate."
                )
                return

        # Hash password once to avoid 6,000 expensive hash computations
        password_hash = hash_password("SeedPass123!")

        # 1. Generate and COPY users (5,000 vendor owners + 1,000 buyers)
        print(f"Inserting {NUM_VENDORS + NUM_BUYERS:,} users...")
        user_records = []
        for i in range(1, NUM_VENDORS + 1):
            created = random_past_time(now, 365)
            user_records.append((
                f"seed_vendor_{i:05d}",
                f"seed_vendor_{i:05d}@example.com",
                password_hash,
                random.choice(CITIES),
                0,
                "user",
                True,
                created,
                created,
            ))

        for i in range(1, NUM_BUYERS + 1):
            created = random_past_time(now, 180)
            user_records.append((
                f"seed_buyer_{i:05d}",
                f"seed_buyer_{i:05d}@example.com",
                password_hash,
                random.choice(CITIES),
                500_000_000,  # Ready for checkout load testing
                "user",
                True,
                created,
                created,
            ))

        await conn.copy_records_to_table(
            "users",
            columns=[
                "username", "email", "password_hash", "city",
                "wallet_balance", "role", "is_active", "created_at", "updated_at",
            ],
            records=user_records,
        )

        # Fetch owner IDs for vendor accounts
        owner_rows = await conn.fetch(
            """
            SELECT id
            FROM users
            WHERE username LIKE 'seed_vendor_%'
            ORDER BY id ASC
            """
        )

        # 2. Generate and COPY 5,000 vendors
        print(f"Inserting {NUM_VENDORS:,} vendors...")
        vendor_records = []
        vendor_cat_map: dict[str, dict] = {}
        for idx, row in enumerate(owner_rows, start=1):
            cat = CATEGORIES[(idx - 1) % len(CATEGORIES)]
            city = random.choice(CITIES)
            slug = f"seed-{cat['key']}-{idx:05d}"
            title = f"{city} {cat['store_prefix']} #{idx}"
            description = f"Official {cat['key']} marketplace store in {city}."
            is_active = random.random() > 0.05  # 95% active
            created = random_past_time(now, 300)

            vendor_records.append((
                row["id"],
                title,
                slug,
                description,
                is_active,
                created,
                created,
            ))
            vendor_cat_map[slug] = cat

        await conn.copy_records_to_table(
            "vendors",
            columns=[
                "owner_id", "title", "slug", "description",
                "is_active", "created_at", "updated_at",
            ],
            records=vendor_records,
        )

        vendor_rows = await conn.fetch(
            """
            SELECT id, slug
            FROM vendors
            WHERE slug LIKE 'seed-%'
            ORDER BY id ASC
            """
        )

        # 3. Generate and COPY 50,000 products (10 per vendor)
        print(f"Inserting {NUM_PRODUCTS:,} products...")
        products_per_vendor = NUM_PRODUCTS // len(vendor_rows)
        product_records = []
        model_counter = 1

        for v_row in vendor_rows:
            cat = vendor_cat_map[v_row["slug"]]
            min_p, max_p = cat["price_range"]

            for _ in range(products_per_vendor):
                brand = random.choice(cat["brands"])
                item = random.choice(cat["items"])
                attr = random.choice(cat["attrs"])
                color = random.choice(COLORS)

                title = f"{brand} {item} {attr} {color} (M-{model_counter})"
                description = f"{brand} {item} ({attr}, {color}) - high quality {cat['key']} product."
                price = random.randint(min_p // 10_000, max_p // 10_000) * 10_000
                stock = 0 if random.random() < 0.05 else random.randint(1, 200)
                rating = Decimal(str(round(random.uniform(2.5, 5.0), 1)))
                sales_count = pareto_sales_count()
                is_active = random.random() > 0.05  # 95% active
                created = random_past_time(now, 180)

                product_records.append((
                    v_row["id"],
                    title,
                    description,
                    price,
                    stock,
                    rating,
                    sales_count,
                    is_active,
                    created,
                    created,
                ))
                model_counter += 1

        await conn.copy_records_to_table(
            "products",
            columns=[
                "vendor_id", "title", "description", "price", "stock",
                "rating", "sales_count", "is_active", "created_at", "updated_at",
            ],
            records=product_records,
        )

        # Update PostgreSQL planner statistics for accurate EXPLAIN ANALYZE
        print("Running ANALYZE...")
        await conn.execute("ANALYZE;")

        elapsed = time.perf_counter() - t0
        print(
            f"Done in {elapsed:.2f}s! "
            f"Inserted {len(user_records):,} users, "
            f"{len(vendor_records):,} vendors, "
            f"{len(product_records):,} products."
        )
    finally:
        await conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed marketplace database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Truncate all tables before seeding.",
    )
    args = parser.parse_args()
    asyncio.run(seed(reset=args.reset))