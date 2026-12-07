# Rental Platform – File-by-File Guide

This document explains **every file**: what it does, why it’s there, and what the code does.

---

## Root / config

### `config.py`
**What it does:** Holds all app configuration (database, secrets, paths).  
**Why it’s there:** Keeps settings in one place so you can change DB, keys, or paths without touching route or model code.

**Code:**
- `BASE_DIR` – folder that contains the project (where `config.py` lives).
- `DATABASE_DIR` – `database/` subfolder (for the SQLite file).
- `UPLOAD_DIR` – `static/uploads/item_images/` (where item photos are saved).
- **Config class:**
  - `SECRET_KEY` – used to sign session cookies; set via env or a default for dev.
  - `DATABASE_DIR`, `UPLOAD_DIR` – same paths, used by the app.
  - `SQLALCHEMY_DATABASE_URI` – SQLite URL pointing to `database/rental.db`.
  - `SQLALCHEMY_TRACK_MODIFICATIONS = False` – disables a feature we don’t need.
  - `MAX_CONTENT_LENGTH` – max request size (8 MB) for image uploads.

---

### `extensions.py`
**What it does:** Creates the **shared** Flask-SQLAlchemy and Flask-Login objects (not bound to an app yet).  
**Why it’s there:** So `models` and `routes` can import `db` and `login_manager` without circular imports; the app binds them in `app.py`.

**Code:**
- `db = SQLAlchemy()` – ORM/database interface.
- `login_manager = LoginManager()` – handles login state and `current_user`.

---

### `models.py`
**What it does:** Defines all **database tables** (User, Item, ItemPhoto, Conversation, Message) and how they relate.  
**Why it’s there:** SQLAlchemy uses these classes to create tables and run queries; your routes use them to read/write data.

**Code:**

1. **User**
   - Columns: `id`, `username`, `email`, `password_hash`, `is_active`, `created_at`.
   - Relationships: `items` (items they own), `conversations_as_renter`, `messages`.
   - `is_authenticated`, `is_anonymous`, `get_id()` – required by Flask-Login (no UserMixin).

2. **Item**
   - Columns: `owner_id` (FK to User), `name`, `category`, `description`, `price_per_day`, `location`, `availability_start`, `availability_end`, `created_at`.
   - Relationships: `photos` (ItemPhoto), `conversations`.

3. **ItemPhoto**
   - Columns: `item_id` (FK to Item), `filename`, `created_at`. One row per image.

4. **Conversation**
   - Columns: `item_id`, `renter_id` (user who started the chat), `created_at`.
   - Unique on `(item_id, renter_id)` so one thread per item per renter.
   - Relationship: `messages`.

5. **Message**
   - Columns: `conversation_id`, `sender_id`, `body`, `created_at`.

---

### `app.py`
**What it does:** Builds the Flask app, wires config, DB, login, and blueprints. This is the **entry point**.  
**Why it’s there:** One place that creates the app and applies “login required for whole site” and table creation.

**Code:**
- `create_app(config_class=Config)`:
  - Creates `Flask(__name__)` and loads `Config`.
  - Creates `database/` and `static/uploads/item_images/` if missing.
  - `db.init_app(app)` and `login_manager.init_app(app)` – bind extensions to this app.
  - `login_manager.login_view = 'auth.login'` – where to send users when login is needed.
  - `load_user(user_id)` – Flask-Login calls this to get the User from session; returns `User.query.get(int(user_id))`.
  - **`before_request` (require_login):** On every request, if the user is not logged in and the endpoint is not `auth.login`, `auth.register`, or `static`, redirect to login (and keep `next` URL).
  - `db.create_all()` – creates all tables in the SQLite DB.
  - `register_blueprints(app)` – mounts auth, items, search, chat routes.
- `app = create_app()` – the app instance.
- `if __name__ == '__main__': app.run(debug=True, port=5000)` – run the dev server.

---

### `requirements.txt`
**What it does:** Lists Python packages needed to run the project.  
**Why it’s there:** So `pip install -r requirements.txt` installs the same versions everywhere.

**Contents:**
- **Flask** – web framework (routes, templates, request/response).
- **Flask-SQLAlchemy** – connects Flask and SQLAlchemy, provides `db`.
- **Flask-Login** – session-based login, `current_user`, `login_required`.
- **Werkzeug** – password hashing (`generate_password_hash`, `check_password_hash`) and WSGI.

---

## Routes (`routes/`)

### `routes/__init__.py`
**What it does:** Imports all blueprints and registers them on the app with their URL prefixes.  
**Why it’s there:** So `app.py` only does `from routes import register_blueprints` and one call; all route registration lives here.

**Code:**
- Imports `auth_bp`, `items_bp`, `search_bp`, `chat_bp`.
- `register_blueprints(app)` registers:
  - `auth_bp` at `/auth`
  - `items_bp` at `/items`
  - `search_bp` at `` (so `/` is the home page)
  - `chat_bp` at `/chat`

---

### `routes/auth_routes.py`
**What it does:** Handles **register**, **login**, and **logout**.  
**Why it’s there:** Central place for sign up, sign in, and sign out (US1).

**Code:**
- **`/auth/register` (GET/POST):**
  - If already logged in → redirect to home.
  - POST: read username, email, password, confirm; validate (non-empty, passwords match, length ≥ 6, username/email unique). Hash password with `generate_password_hash`, create `User`, save, flash “Account created”, redirect to login.
  - GET: show register form.
- **`/auth/login` (GET/POST):**
  - If already logged in → redirect to home.
  - POST: find user by email, `check_password_hash`; if wrong or inactive, flash error and re-show form. Else `login_user(user)`, redirect to `next` or home, flash success.
  - GET: show login form.
- **`/auth/logout` (GET):**
  - `@login_required` – must be logged in. `logout_user()`, flash, redirect to home.

---

### `routes/item_routes.py`
**What it does:** Handles **listing items** (add/edit), **viewing one item**, and **photo uploads**.  
**Why it’s there:** Implements “list my item” and “view item detail” (US2, part of US3).

**Code:**
- **`allowed_file(filename)`** – True if extension is png, jpg, jpeg, gif, webp.
- **`/items/new` (GET/POST):**
  - `@login_required`. POST: validate name, category, price, dates (start ≤ end); create `Item`, `db.session.flush()` to get `item.id`; for each uploaded file in `photos`, save to `UPLOAD_DIR` with a UUID filename, create `ItemPhoto`; commit, redirect to item detail. GET: show add form.
- **`/items/<item_id>` (GET):** Load item (or 404), render `item_detail.html`.
- **`/items/<item_id>/edit` (GET/POST):**
  - Only owner can edit. POST: same validation as add, update item fields and optionally add new photos; GET: show add form pre-filled with item (same template as add).

---

### `routes/search_routes.py`
**What it does:** **Home page** and **browse/filter** of items.  
**Why it’s there:** Implements “browse and search” (US3).

**Code:**
- **`/` (GET):**
  - Read query params: `category`, `location`, `view` (grid/list).
  - Start with `Item.query`; if category/location given, filter with `ilike`; order by `created_at` desc; get list of items.
  - Get distinct categories from DB for the UI.
  - Render `item_list.html` with items, selected filters, and view.

---

### `routes/chat_routes.py`
**What it does:** **Chat API**: list conversations for an item (owner), get messages, send message.  
**Why it’s there:** Supports the chat UI on the item detail page; messages are per item and per renter (US4).

**Code:**
- **`get_or_create_conversation(item_id)`** – If current user is not owner, find or create the single Conversation for this item and this user (renter).
- **`GET /chat/item/<item_id>/conversations`:**
  - Owner only. Returns JSON list of conversations (id, renter_username, last_message, last_at).
- **`GET /chat/item/<item_id>/messages`:**
  - Owner: requires `?conversation_id=...`, returns that conversation’s messages.
  - Renter: returns their conversation’s messages (or empty array if none).
  - Each message: id, sender_id, body, created_at, is_mine.
- **`POST /chat/item/<item_id>/send`:**
  - Body from form or JSON. Owner must send `conversation_id`; renter uses get-or-create conversation. Create `Message`, commit, return new message as JSON.

---

## Templates (`templates/`)

### `templates/base.html`
**What it does:** **Layout** for every page: nav bar, flash messages, and a block where child templates put their content.  
**Why it’s there:** Same header/footer and styles everywhere; other templates only fill `title` and `content`.

**Code:**
- HTML head: title block, link to `static/css/style.css`.
- Nav: “Rental Platform” (home), Browse, and either “List Item” + username + Log out or Log in + Register, using `current_user.is_authenticated` and `url_for`.
- Main: show `get_flashed_messages(with_categories=true)` as list (success/error); `{% block content %}` for page body.

---

### `templates/auth/login.html`
**What it does:** Login form (email + password).  
**Why it’s there:** Page shown when user must log in or chooses “Log in”.

**Code:** Extends `base.html`. Form POSTs to `auth.login` with email and password; link to register.

---

### `templates/auth/register.html`
**What it does:** Registration form (username, email, password, confirm password).  
**Why it’s there:** Sign-up page (US1).

**Code:** Extends `base.html`. Form POSTs to `auth.register` with all fields; link to login.

---

### `templates/items/add_item.html`
**What it does:** Form to **create** or **edit** an item (name, category, description, price, location, availability dates, photos).  
**Why it’s there:** Single form for both “List item” and “Edit item”; action and title change based on whether `item` is passed.

**Code:** Extends `base.html`. Form with `enctype="multipart/form-data"`; action is `items.edit_item` or `items.add_item`; inputs for all fields; file input for multiple photos; submit button text “Update item” or “List item”.

---

### `templates/items/item_list.html`
**What it does:** **Browse** page: filter by category/location, switch grid/list, list of item cards.  
**Why it’s there:** Implements the list/grid and filters (US3).

**Code:** Extends `base.html`. Filter form (GET) with category, location, hidden view; links to toggle grid/list. Loop over `items`: each card is a link to item detail, first photo or “No image”, name, category, location, price (₹), availability.

---

### `templates/items/item_detail.html`
**What it does:** **Single item** page: photos, info, price (₹), availability, “Edit” (owner) or “Book item” (others), and **chat** (owner sees conversations + reply; renter sees one thread + send).  
**Why it’s there:** Item detail with pricing/availability (US3), book button, and chat (US4).

**Code:**
- Extends `base.html`. Gallery (all photos or “No image”), name, category, location, price, availability, description, owner.
- If owner: “Edit item” link. If non-owner: “Book item” button and “Booking successful” text (hidden until click).
- If owner: “Messages about this item” – sidebar of conversations (filled by JS), message list, reply form (hidden until conversation selected).
- If non-owner: “Contact owner” – message list and send form.
- **Script:** Book button toggles to “Booking successful”. For owner: fetch conversations, on conversation click load messages and show reply form; on send, POST with `conversation_id`. For renter: load messages on load; on send, POST body only (conversation created if needed). Uses `fetch` to `/chat/item/<id>/messages` and `/chat/item/<id>/send`; renders messages with `renderMessage`, escapeHtml.

---

### `templates/chat/chat.html`
**What it does:** Simple info page: “Chat is on the item detail page.”  
**Why it’s there:** Explains where to chat (or a placeholder if you add a `/chat` route later).

**Code:** Extends `base.html`. Short text and link to “Browse items”.

---

## Static files

### `static/css/style.css`
**What it does:** All **styles** for the app (layout, nav, forms, cards, chat, buttons).  
**Why it’s there:** One place for look and feel; no styling in HTML.

**Code:** Selectors for body, container, navbar, nav links, flash messages, auth cards, form cards, filter form, item list (grid/list), item cards, item detail, gallery, price, book button, chat area, conversation list, message bubbles, etc. Uses flex/grid, colors, spacing, and responsive behavior.

---

## Other

### `database/.gitkeep`
**What it does:** Keeps the `database/` folder in git even when it’s empty (before first run, or if you delete `rental.db`).  
**Why it’s there:** Git doesn’t track empty folders; `.gitkeep` is a convention to keep the folder.

---

### `README.md` / `PROJECT_GUIDE.md`
**What they do:** README = how to run; PROJECT_GUIDE = this file-by-file explanation.  
**Why they’re there:** So you (and others) can run the app and understand every file.

---

## Summary

| File | Role |
|------|------|
| `config.py` | Settings (DB, secret, paths). |
| `extensions.py` | Shared `db` and `login_manager`. |
| `models.py` | User, Item, ItemPhoto, Conversation, Message tables and relations. |
| `app.py` | Create app, require login, create tables, register blueprints. |
| `requirements.txt` | Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug. |
| `routes/__init__.py` | Register all blueprints. |
| `routes/auth_routes.py` | Register, login, logout. |
| `routes/item_routes.py` | Add/edit item, item detail, photo upload. |
| `routes/search_routes.py` | Home, browse, filter. |
| `routes/chat_routes.py` | Conversations list, get messages, send message (API). |
| `templates/base.html` | Layout, nav, flash. |
| `templates/auth/*.html` | Login and register forms. |
| `templates/items/*.html` | Add item, list, detail (with book + chat). |
| `templates/chat/chat.html` | Chat info/placeholder. |
| `static/css/style.css` | All styles. |
| `database/.gitkeep` | Keep `database/` in git. |
