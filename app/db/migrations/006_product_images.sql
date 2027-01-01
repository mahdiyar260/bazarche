CREATE TABLE product_images (
    id BIGSERIAL PRIMARY KEY,
    product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    path TEXT UNIQUE NOT NULL,
    is_primary BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX product_gallery ON product_images(product_id, is_primary DESC, id);
CREATE UNIQUE INDEX product_cover ON product_images(product_id) WHERE is_primary;
