# Community Based Rental Platform – Sprint 1

Flask + SQLite + SQLAlchemy. Users can register, list items, browse/search, and chat with item owners.

## Setup

```bash
cd rental_platform
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Open http://127.0.0.1:5000

## Sprint 1 features

- **US1** – Register (email + password), login, logout, secure session
- **US2** – List item (name, category, price, photos, availability duration); appears in search; no role change
- **US3** – Browse items (list/grid), filter by category and location, item detail with price and availability
- **US4** – Chat with owner on item detail page (logged-in users only, item-specific messages)
