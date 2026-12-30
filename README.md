# APEX Motors — Car Showroom

A complete, responsive car showroom web application built with **Django**, **SQLite**, **Tailwind CSS (CDN)**, and a small amount of vanilla JavaScript. The UI uses a charcoal/slate dark theme with crimson accents, Manrope + Inter typography, and a fully responsive layout.

The repository is **already migrated, seeded with demo data, and ready to run**.

---

## Features

| Area | What's included |
| --- | --- |
| **Home (`/`)** | Full-bleed hero banner with CTAs, quick search bar (keyword + brand + max price), live showroom stats, featured cars, brand showcase, and a value-proposition CTA panel. |
| **Inventory (`/cars/`)** | Responsive card grid of available cars, server-side filtering by brand, fuel type, transmission, body type, and max price, keyword search (title, brand, colour, description), sorting (newest, price low→high, high→low), pagination (9 per page), and a mobile collapsible filter drawer. |
| **Car Detail (`/cars/<pk>/`)** | Image gallery with thumbnails, prev/next controls, counter, keyboard/swipe navigation and a full-screen lightbox. Spec sheet, availability badge, price panel, linked "Book a Test Drive / Inquire" form, and related cars. |
| **Contact (`/contact/`)** | Showroom location, directions link, phone, email, opening hours, and a general contact form saved to the database. |
| **Admin (`/admin/`)** | All four models registered with thumbnails, `list_display`, `list_filter`, `search_fields`, `list_editable`, date drill-downs, and a `CarImage` inline gallery uploader inside the Car page. |
| **UX** | Flash messages for successful submissions, inline success panels at the form anchor, client + server validation, sticky navbar, mobile menu, scroll-reveal animations with reduced-motion support, accessible labels/focus states. |

---

## Project structure

```
car showroom/
├── manage.py
├── requirements.txt
├── README.md
├── .gitignore
├── db.sqlite3                  # Pre-seeded local demo database
├── media/                      # Uploaded logos, car photos & gallery images
├── showroom_project/
│   ├── settings.py             # Apps, templates, static, media, showroom constants
│   ├── urls.py                 # /admin/, app routes, media serving in DEBUG
│   ├── asgi.py
│   └── wsgi.py
├── cars/
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py               # Brand, Car, CarImage, Inquiry
│   ├── urls.py
│   ├── views.py
│   ├── tests.py                # 28 automated tests
│   ├── migrations/0001_initial.py
│   ├── management/commands/seed_demo.py
│   └── static/cars/
│       ├── css/main.css
│       ├── js/main.js
│       ├── images/             # hero.jpg, showroom.jpg, fallback-car.jpg, favicon
│       └── seed/               # Demo car photography bundled for offline seeding
└── templates/cars/
    ├── base.html               # Navbar, mobile menu, flash messages, footer
    ├── home.html
    ├── car_list.html
    ├── car_detail.html
    ├── contact.html
    └── _car_card.html          # Reusable car card partial
```

---

## 1. Setup from scratch (step-by-step)

> Run these commands from the project root. Examples are shown for **Windows PowerShell**; macOS/Linux equivalents follow.

### Windows (PowerShell)

```powershell
# 1. Create and activate a virtual environment
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# If script execution is blocked, use:
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 2. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
# or: pip install "Django>=5.2,<6.1" Pillow

# 3. Create the database tables
python manage.py makemigrations cars
python manage.py migrate

# 4. Create your admin user
python manage.py createsuperuser

# 5. (Optional) Load the demo showroom
python manage.py seed_demo

# 6. Run the development server
python manage.py runserver
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations cars
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo        # optional demo data
python manage.py runserver
```

Open **http://127.0.0.1:8000/** for the site and **http://127.0.0.1:8000/admin/** for the admin panel.

### Pre-seeded demo

This copy already contains `.venv/`, `db.sqlite3`, and `media/`. A local demo superuser was created for convenience:

| Username | Password | URL |
| --- | --- | --- |
| `admin` | `admin123` | http://127.0.0.1:8000/admin/ |

> **Local demo only** — change this password (`python manage.py changepassword admin`) or create your own superuser before sharing or deploying anything.

Useful data commands:

```bash
python manage.py seed_demo             # idempotent: fills missing cars, logos, galleries
python manage.py seed_demo --fresh     # wipes showroom data + uploaded media, then reseeds
python manage.py test cars             # run the 28-test suite
```

> `seed_demo --fresh` clears `Brand`, `Car`, `CarImage`, `Inquiry` and the `media/cars` + `media/brands` folders. It does **not** delete user accounts.

---

## 2. Routes

| URL | View | Name |
| --- | --- | --- |
| `/` | `home` | `cars:home` |
| `/cars/` | `car_list` | `cars:car_list` |
| `/cars/<int:pk>/` | `car_detail` | `cars:car_detail` |
| `/contact/` | `contact` | `cars:contact` |
| `/admin/` | Django admin | — |
| `/media/<path>` | Uploaded files (served automatically while `DEBUG=True`) | — |

### Inventory query parameters

`q`, `brand` (brand PK), `fuel_type` (`petrol|diesel|electric|hybrid`), `transmission` (`automatic|manual`), `body_type` (`sedan|suv|hatchback|coupe|convertible`), `max_price`, `sort` (`newest|price_asc|price_desc`), `page`.

Invalid filter values are ignored safely, and pagination links preserve all active filters.

---

## 3. Data model

- **Brand** — `name` (unique), `logo` (`ImageField`, optional).
- **Car** — `title`, `brand` (FK, `PROTECT`), `price` (`DecimalField`), `year`, `mileage` (km), `fuel_type`, `transmission`, `body_type`, `engine_cc` (nullable for EVs), `color`, `description`, `is_featured`, `is_available`, `main_image`, `created_at`. Indexed on `(is_available, -created_at)` and `(brand, is_available)`.
- **CarImage** — `car` (FK, `related_name="gallery"`, cascade), `image`. Uploaded inline from the Car admin page or from the standalone gallery admin.
- **Inquiry** — covers both general inquiries and test-drive bookings: `car` (nullable FK, `SET_NULL`), `name`, `email`, `phone`, `inquiry_type` (`general|test_drive`), `preferred_date` (nullable), `message`, `created_at`.

### Form rules (`cars/forms.py`)

- Test-drive requests require `preferred_date`, and the date cannot be in the past.
- Choosing "General Inquiry" automatically clears any preferred date before saving.
- Contact page submissions are always stored as `General Inquiry` with `car=None`, even if the POST body is modified.
- Messages are optional; name, email, phone and inquiry type are required.

---

## 4. Settings relevant to media, templates and static files

From `showroom_project/settings.py`:

```python
INSTALLED_APPS = [
    # ... Django apps ...
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "cars.apps.CarsConfig",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
```

`showroom_project/urls.py` appends the media route while `DEBUG=True`:

```python
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

Environment variables supported: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (`True`/`False`), `DJANGO_ALLOWED_HOSTS` (comma-separated, used when `DEBUG=False`).

---

## 5. Demo data

`seed_demo` creates 10 brands, 13 cars (12 available + 1 reserved demo car), 29 gallery photos, and 2 sample inquiries:

- **Brands:** BMW, Mercedes-AMG, Porsche, Tesla, Ford, Chevrolet, Land Rover, Hyundai, Fiat, Ferrari.
- **Featured (6):** Ferrari LaFerrari, Ford Mustang Shelby GT500, Tesla Model 3 Long Range, Porsche 911 Carrera S, Mercedes-AMG GT 63, BMW M4 Competition.
- **Reserved example:** Porsche Panamera Turbo S — open `/cars/13/` directly to see the unavailable state.
- Brand emblems are generated locally with Pillow (initials in a metallic roundel), so they can be replaced with real logo uploads via the admin at any time.
- Demo car photography is bundled in `cars/static/cars/seed/` (sourced from Unsplash) and copied into `MEDIA_ROOT` during seeding, so seeding works offline. Gallery photos for each car are real additional photos where bundled plus locally generated detail crops.

---

## 6. Tests

```bash
python manage.py test cars
```

The suite covers page rendering, only-available inventory, all filters, invalid filter handling, search, sorting, pagination/querystring preservation, gallery data, EV engine labels, test-drive validation (missing/past date), contact-form forcing, general-inquiry date clearing, model strings and admin pages including the gallery inline.

Current result: **28 tests passing**.

---

## 7. Production notes

This is a development-ready project; before deploying:

1. Set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, and explicit `DJANGO_ALLOWED_HOSTS`.
2. Move from SQLite to PostgreSQL/MySQL if you expect concurrent traffic.
3. Replace the Tailwind Play CDN with a compiled Tailwind build (the CDN is ideal for prototypes, not production) and self-host fonts/icons if required.
4. Run `python manage.py collectstatic` and serve `STATIC_ROOT` + `MEDIA_ROOT` via Nginx/WhiteNoise/S3.
5. Put HTTPS in front of the app, enable secure cookies/HSTS, and change the demo admin password.
6. Prices are displayed in USD (`$`) as a showroom-wide convention; update the templates/settings if you need multi-currency support.
