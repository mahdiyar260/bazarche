ALTER TABLE users
    ALTER COLUMN wallet_balance SET DEFAULT 0;
    ADD CONSTRAINT chk_users_role CHECK (role IN ('user', 'admin'));

ALTER TABLE orders
    ALTER COLUMN status SET DEFAULT 'pending';

ALTER TABLE products
    ADD CONSTRAINT chk_products_rating CHECK (rating >= 0 AND rating <= 5),
    ADD CONSTRAINT chk_products_sales_count CHECK (sales_count >= 0);

ALTER TABLE wallet_transactions
    ADD CONSTRAINT chk_wallet_tx_amount_nonzero CHECK (amount <> 0);
