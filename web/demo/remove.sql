-- Remove the batch only when no outside cart, rating or order references it.
DO $cleanup$
DECLARE
    ids bigint[];
BEGIN
    PERFORM pg_advisory_xact_lock(260002);
    SELECT accounts INTO ids FROM bazarche_demo.batches
        WHERE batch='safavid-1' AND removed_at IS NULL FOR UPDATE;
    IF ids IS NULL THEN RETURN; END IF;
    PERFORM p.id FROM products p JOIN vendors v ON v.id=p.vendor_id
        WHERE v.owner_id=ANY(ids) FOR UPDATE OF p;
    IF EXISTS (
        SELECT FROM products p JOIN vendors v ON v.id=p.vendor_id
        WHERE v.owner_id=ANY(ids) AND (
          EXISTS (SELECT FROM cart_items c WHERE c.product_id=p.id)
          OR EXISTS (SELECT FROM favorites f WHERE f.product_id=p.id AND NOT f.user_id=ANY(ids))
          OR EXISTS (SELECT FROM product_ratings r WHERE r.product_id=p.id AND NOT r.user_id=ANY(ids))
          OR EXISTS (SELECT FROM order_items i JOIN orders o ON o.id=i.order_id
                     WHERE i.product_id=p.id AND NOT o.user_id=ANY(ids))
        )
    ) THEN RAISE EXCEPTION 'Demo products have external activity. Cleanup cancelled.'; END IF;
    DELETE FROM wallet_transactions WHERE user_id=ANY(ids);
    DELETE FROM orders WHERE user_id=ANY(ids);
    DELETE FROM products WHERE vendor_id IN (SELECT id FROM vendors WHERE owner_id=ANY(ids));
    DELETE FROM vendors WHERE owner_id=ANY(ids);
    DELETE FROM users WHERE id=ANY(ids);
    UPDATE bazarche_demo.batches SET removed_at=now() WHERE batch='safavid-1';
END $cleanup$;
