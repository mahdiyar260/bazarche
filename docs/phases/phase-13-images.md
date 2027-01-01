# Phase 13: Product gallery

**Objective:** Manage several images per product without trusting client filenames.

## 1. Files modified and added
Migration 006 adds product_images. Follow api/v1/product.py → image_service.py → product_repo.py. Gallery.jsx handles selection and management after creation.

## 2. API and storage
POST /api/v1/products/{id}/images accepts one multipart file per request (field file). PUT .../images/{uuid}/primary and DELETE .../images/{uuid} return the ordered paths, cover first. Product row locking serializes gallery writes. Only owners and administrators can change them.

JPEG, PNG and WebP are decoded and encoded again (5 MiB, 16 MP, longest edge 1800). UUID names never use the incoming filename. Files are public. Soft deletion preserves the gallery for reactivation. Disk and SQL are separate resources, so a crash can leave orphan files.

## 3. Verification
Create a product, upload two images, change the cover and delete it. The other image becomes primary. Compose mounts /srv/uploads. Attach a persistent disk there on Render or files disappear on redeploy. Back up uploads along with PostgreSQL.
