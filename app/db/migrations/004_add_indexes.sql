-- Enable pg_trgm extension to support indexed ILIKE '%...%' substring searches
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ============================================================================
-- Products
-- ============================================================================

-- Speeds up case-insensitive substring search (title ILIKE '%q%') on active products
CREATE INDEX IF NOT EXISTS idx_products_title_trgm_active
    ON products USING GIN (title gin_trgm_ops)
    WHERE is_active = TRUE;

-- Speeds up vendor product listing (WHERE vendor_id = $1 ORDER BY created_at DESC)
CREATE INDEX IF NOT EXISTS idx_products_vendor_created_at
    ON products (vendor_id, created_at DESC);

-- Speeds up default catalog pagination sorted by newest active products
CREATE INDEX IF NOT EXISTS idx_products_active_created_at
    ON products (created_at DESC)
    WHERE is_active = TRUE;

-- Speeds up min_price/max_price range filters and price_asc / price_desc sorting
CREATE INDEX IF NOT EXISTS idx_products_active_price_created_at
    ON products (price ASC, created_at DESC)
    WHERE is_active = TRUE;

-- Speeds up best_selling sorting on active products without in-memory Sort
CREATE INDEX IF NOT EXISTS idx_products_active_sales_created_at
    ON products (sales_count DESC, created_at DESC)
    WHERE is_active = TRUE;

-- Speeds up top_rated sorting on active products without in-memory Sort
CREATE INDEX IF NOT EXISTS idx_products_active_rating_created_at
    ON products (rating DESC, created_at DESC)
    WHERE is_active = TRUE;

-- ============================================================================
-- Vendors
-- ============================================================================

-- Speeds up public active vendor listing sorted by newest
CREATE INDEX IF NOT EXISTS idx_vendors_active_created_at
    ON vendors (created_at DESC)
    WHERE is_active = TRUE;

-- Speeds up case-insensitive substring search on active vendor titles
CREATE INDEX IF NOT EXISTS idx_vendors_title_trgm_active
    ON vendors USING GIN (title gin_trgm_ops)
    WHERE is_active = TRUE;

-- ============================================================================
-- Orders & Wallet
-- ============================================================================

-- Speeds up user order history (WHERE user_id = $1 ORDER BY created_at DESC)
CREATE INDEX IF NOT EXISTS idx_orders_user_created_at
    ON orders (user_id, created_at DESC);

-- Speeds up fetching line items for an order in insertion order (ORDER BY id ASC)
CREATE INDEX IF NOT EXISTS idx_order_items_order_id_id
    ON order_items (order_id, id ASC);

-- Speeds up user wallet transaction history (WHERE user_id = $1 ORDER BY created_at DESC)
CREATE INDEX IF NOT EXISTS idx_wallet_transactions_user_created_at
    ON wallet_transactions (user_id, created_at DESC);