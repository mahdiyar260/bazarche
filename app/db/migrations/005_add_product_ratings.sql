CREATE TABLE IF NOT EXISTS product_ratings (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    score SMALLINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_product_ratings_score CHECK (score BETWEEN 1 AND 5),
    UNIQUE (user_id, product_id)
);

CREATE INDEX IF NOT EXISTS idx_product_ratings_product_id
    ON product_ratings (product_id);