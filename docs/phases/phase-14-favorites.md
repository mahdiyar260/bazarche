# Phase 14: Favorites

**Objective:** Keep private collections and show public counts separately from ratings.

## 1. Files modified and added
Migration 007 creates a composite user/product key. See favorite.py, favorite_service.py, favorite_repo.py and web/app/page.jsx.

## 2. API and verification
GET /api/v1/favorites supports limit and offset. GET, PUT and DELETE /api/v1/favorites/{product_id} return likes and liked for the authenticated user. GET /api/v1/products/{product_id}/likes counts public likes. An inner join checks the shop and a left join preserves products with zero likes.

Repeat PUT twice, check that the count increases once and verify a second account cannot remove the first user's entry. Personal state is kept out of shared catalog caches.
