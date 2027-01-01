# Phase 15: Vendor lookup on demand

**Objective:** Navigate from products to the seller's public shop only when requested.

## 1. Files modified and added
Follow product.py → vendor_service.get_product_vendor → vendor_repo.get_vendor_by_product_id. The join uses products.vendor_id and excludes inactive shops and products. VendorResponse excludes private owner data.

## 2. Verification
Open a product, then click the shop link. Only that click should request GET /api/v1/products/{id}/vendor and load the vendor-filtered catalog. Repeat from favorites, cart and order details. Expect 404 for unavailable products.
