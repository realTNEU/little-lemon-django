# Little Lemon booking system

A Django website for the fictional Mediterranean restaurant **Little Lemon**.
Guests book a table on `/book/` through a form built with Django templates and
plain JavaScript (`fetch` API). Bookings are stored in **MySQL** and exposed through
a small JSON API. A **Django REST Framework** API for the menu and bookings, with
user registration and token authentication by **Djoser**, can be tested in Insomnia.

- Project: `littlelemon`, app: `restaurant`
- Back end: Django 5.2 (LTS), MySQL via `mysqlclient`
- REST API: Django REST Framework, Djoser (token authentication)
- Front end: Django templates, CSS and plain JavaScript (`restaurant/static/js/book.js`)
- Environment and dependencies: `pipenv` (`Pipfile`, `Pipfile.lock`)

## Requirements

- Python 3.10 or newer
- pipenv (`pip install pipenv`)
- MySQL 8 running locally
- `mysqlclient` build prerequisites. Windows has ready-made wheels. On macOS,
  run `brew install mysql-client pkg-config`. On Debian/Ubuntu, run
  `sudo apt install python3-dev default-libmysqlclient-dev build-essential pkg-config`.

## 1. Create the MySQL database

```sql
CREATE DATABASE reservations CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

If you don't have MySQL installed, you can start one with Docker:

```bash
docker run -d --name littlelemon-mysql -p 3306:3306 \
  -e MYSQL_ALLOW_EMPTY_PASSWORD=yes -e MYSQL_ROOT_HOST=% \
  -e MYSQL_DATABASE=reservations mysql:8.4
```

## 2. Database settings (environment variables)

`littlelemon/settings.py` reads the connection details from environment
variables, so you can use your own MySQL account **without editing any code**.
No real credentials are stored in the repository.

| Variable         | Used for   | Default        |
| ---------------- | ---------- | -------------- |
| `MYSQL_DATABASE` | `NAME`     | `reservations` |
| `MYSQL_USER`     | `USER`     | `root`         |
| `MYSQL_PASSWORD` | `PASSWORD` | *(empty)*      |
| `MYSQL_HOST`     | `HOST`     | `localhost`    |
| `MYSQL_PORT`     | `PORT`     | `3306`         |

If your MySQL user is `root` with no password, nothing needs to be set.
Otherwise set the variables in the shell **before** running Django:

```bash
# macOS / Linux (bash, zsh)
export MYSQL_USER=root
export MYSQL_PASSWORD='your-password'

# Windows PowerShell
$env:MYSQL_USER = "root"
$env:MYSQL_PASSWORD = "your-password"

# Windows cmd
set MYSQL_USER=root
set MYSQL_PASSWORD=your-password
```

## 3. Review steps

From the project folder (the one containing `manage.py`):

```bash
pipenv shell
pipenv install
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

`makemigrations` should report `No changes detected`, because the migrations are
committed. `migrate` creates the tables in MySQL, including the `authtoken_token`
table used by the API.

Optional extras:

```bash
python manage.py seed_menu        # sample menu items with placeholder images
python manage.py createsuperuser  # to manage bookings in /admin/
python manage.py test             # runs all 59 tests (needs rights to create test_reservations)
```

## 4. Pages and API

| URL                        | What it shows                                               |
| -------------------------- | ----------------------------------------------------------- |
| `/book/`                   | Booking form and the bookings for the selected date         |
| `/reservations/`           | All bookings as raw JSON                                    |
| `/bookings`                | JSON API (see below), URL name `bookings`                   |
| `/`, `/about/`, `/menu/`   | Home, about and menu pages                                  |
| `/menu_item/<id>/`         | Menu item detail                                            |
| `/admin/`                  | Django admin                                                |
| `/api/menu/`, `/api/bookings/` | REST API, see [API for Insomnia](#api-for-insomnia)     |
| `/auth/...`                | Registration and token login/logout (Djoser)                |

### `/bookings` API

| Request                               | Result                                                     |
| ------------------------------------- | ---------------------------------------------------------- |
| `GET /bookings`                       | `200`, JSON list of all bookings                           |
| `GET /bookings?date=2026-12-10`       | `200`, JSON list of that date's bookings (`[]` if none)    |
| `GET /bookings?date=bad`              | `400`, `{"error": ...}`                                    |
| `POST /bookings` with a JSON body     | `201`, the created booking                                 |
| `POST` for a date + slot already used | `409`, `{"error": "This slot is already booked ..."}`      |
| `POST` with missing or invalid fields | `400`, `{"error": ..., "errors": {field: message}}`        |

POST body:

```json
{"first_name": "Ana", "reservation_date": "2026-12-10", "reservation_slot": 12}
```

`reservation_slot` is the hour, from `10` (10:00 AM) to `20` (8:00 PM).

CSRF protection stays on. The booking page includes `{% csrf_token %}`, and
`book.js` sends the token in the `X-CSRFToken` header with every `fetch` POST.
A POST without the token is rejected with `403`.

## API for Insomnia

The REST API is built with Django REST Framework. It uses **token
authentication only**, so unlike `/bookings` it needs no CSRF token and works
from Insomnia, Postman or curl. Send the token in this header:

```
Authorization: Token <auth_token>
```

### Import the collection

1. Start the server with `python manage.py runserver`.
2. In Insomnia choose **Import**, then pick `docs/insomnia_collection.json`.
3. Open the **Base Environment**. `base_url` is `http://127.0.0.1:8000`. Change
   `username`, `email` and `password` if you like.
4. Run **1. Auth / Register user**, then **Token login**. Copy the
   `auth_token` from the response into the `token` environment variable.
5. Every protected request already has its **Auth** tab set to **Bearer Token**
   with prefix `Token` and token `{{ _.token }}`, so it sends
   `Authorization: Token <your token>`.
6. After **Create menu item** or **Create booking**, put the returned `id` in
   `menu_id` or `booking_id` to try get, update and delete.

### Auth (Djoser)

| Method | Endpoint              | Auth  | Result |
| ------ | --------------------- | ----- | ------ |
| POST   | `/auth/users/`        | none  | `201`, the new user (`400` for a weak password or a taken username) |
| POST   | `/auth/token/login/`  | none  | `200`, `{"auth_token": "..."}` |
| GET    | `/auth/users/me/`     | token | `200`, the logged-in user |
| POST   | `/auth/token/logout/` | token | `204`, the token is deleted |

Register:

```json
{"username": "lemon_reviewer", "email": "reviewer@example.com", "password": "Lemon-Review-2026!"}
```

Token login:

```json
{"username": "lemon_reviewer", "password": "Lemon-Review-2026!"}
```

### Menu API

`ListCreateAPIView` and `RetrieveUpdateDestroyAPIView` with
`IsAuthenticatedOrReadOnly`: anyone can read, writes need a token.

| Method | Endpoint           | Auth  | Result |
| ------ | ------------------ | ----- | ------ |
| GET    | `/api/menu/`       | none  | `200`, list of menu items |
| POST   | `/api/menu/`       | token | `201`, the created item (`401` without a token) |
| GET    | `/api/menu/<id>/`  | none  | `200`, one item (`404` if it doesn't exist) |
| PUT    | `/api/menu/<id>/`  | token | `200`, the item with every field replaced |
| PATCH  | `/api/menu/<id>/`  | token | `200`, the item with the sent fields changed |
| DELETE | `/api/menu/<id>/`  | token | `204` |

```json
{"name": "Greek Salad", "price": "12.50", "description": "Crispy lettuce, peppers, olives and feta."}
```

`image` is optional and is returned as a URL or `null`. `price` can't be negative.

### Booking API

A `ModelViewSet` registered with a `DefaultRouter`. Every request needs a token
(`IsAuthenticated`); without one the API returns `401`.

| Method | Endpoint               | Auth  | Result |
| ------ | ---------------------- | ----- | ------ |
| GET    | `/api/bookings/`       | token | `200`, list of bookings |
| POST   | `/api/bookings/`       | token | `201`, the created booking |
| GET    | `/api/bookings/<id>/`  | token | `200`, one booking |
| PUT    | `/api/bookings/<id>/`  | token | `200`, the booking with every field replaced |
| PATCH  | `/api/bookings/<id>/`  | token | `200`, the booking with the sent fields changed |
| DELETE | `/api/bookings/<id>/`  | token | `204` |

```json
{"first_name": "Ana", "reservation_date": "2030-06-15", "reservation_slot": 19}
```

`reservation_slot` is the hour, from `10` to `20`. Booking a date and slot that
are already taken returns `400`:

```json
{"non_field_errors": ["This slot is already booked for the selected date. Please choose another time."]}
```

Bookings made through the API and through the `/book/` form are the same rows,
so each one shows up in the other.

## 5. How the booking form works

- **Fields:** First name, Reservation date (`<input type="date">`, so a date
  picker opens on click) and Reservation slot (a `<select>` showing 10:00 AM to
  8:00 PM).
- **Default date:** the date field is set to **today** in JavaScript using the
  browser's local date. `toISOString()` isn't used because it converts to UTC
  and can be off by one day.
- **Loading bookings:** when the page loads and whenever the date changes,
  `fetch('/bookings?date=...')` loads that day's bookings and lists them under
  the form. If there are none, the list shows **"No Booking"**.
- **No double booking:** slots already taken on the chosen date are greyed out,
  marked "(booked)" and disabled in the `<select>`. The server checks again and
  returns `409`, and the database has a unique constraint on
  `(reservation_date, reservation_slot)`, so duplicates are impossible even if
  two people submit at the same moment.
- **Submitting:** the form is sent with `fetch` (no page reload). The result or
  the server's error message is shown under the button, and the list and slots
  are refreshed.

All data loading and saving uses `fetch`. There is no jQuery and no `XMLHttpRequest`.

## 6. Data model

```python
class Booking(models.Model):
    first_name = models.CharField(max_length=200)
    reservation_date = models.DateField()
    reservation_slot = models.SmallIntegerField(default=10)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["reservation_date", "reservation_slot"],
                name="unique_booking_date_slot",
            )
        ]
```

The app also has a `Menu` model (name, price, description, image) used by the
menu pages. Migrations for both are in `restaurant/migrations/`.

## 7. Grading checklist

| # | Rubric item | Evidence |
| - | ----------- | -------- |
| 1 | Static HTML content served by Django | `restaurant/templates/` (home, about, menu, book, ...) and `restaurant/static/`. Open `/` and `/menu/` after `python manage.py runserver` |
| 2 | Committed to Git | This GitHub repository. Run `git log --oneline` to see one commit per feature |
| 3 | Connects to MySQL | `DATABASES` in `littlelemon/settings.py` (env vars in section 2). Run `python manage.py migrate` |
| 4 | Menu and table booking APIs | `restaurant/serializers.py`; `MenuItemsView`, `SingleMenuItemView` and `BookingViewSet` in `restaurant/views.py`; routes in `restaurant/urls.py`. Endpoints `/api/menu/` and `/api/bookings/` |
| 5 | User registration and authentication | Djoser routes in `littlelemon/urls.py`, `REST_FRAMEWORK` in `littlelemon/settings.py`. `POST /auth/users/` and `POST /auth/token/login/` |
| 6 | Unit tests | `restaurant/tests/` (`test_menu_api.py`, `test_booking_api.py`, `test_auth.py`, `test_site.py`). Run `python manage.py test` (59 tests) |
| 7 | API testable with Insomnia | `docs/insomnia_collection.json` and the [API for Insomnia](#api-for-insomnia) section |

The booking form features from the earlier assignment are still here:

| Requirement                                          | Where                                                   |
| ---------------------------------------------------- | ------------------------------------------------------- |
| Booking form with three fields                       | `restaurant/templates/book.html`                        |
| Date selector, defaults to today                     | `<input type="date">` and `todayLocal()` in `book.js`   |
| All bookings as JSON                                 | `/reservations/`                                        |
| Reload on date change, "No Booking" when empty       | `loadBookings()` and `renderBookings()` in `book.js`    |
| Duplicate bookings prevented                         | `updateSlotAvailability()` in `book.js`, `409` in `restaurant/views.py`, DB constraint, `400` in the Booking API |
| `fetch` API used for data                            | `restaurant/static/js/book.js`                          |

## Project structure

```
.
├── manage.py
├── Pipfile / Pipfile.lock
├── docs/insomnia_collection.json
├── littlelemon/
│   ├── settings.py          # INSTALLED_APPS, MySQL from env vars, REST_FRAMEWORK
│   └── urls.py              # admin/, restaurant.urls, Djoser auth/
└── restaurant/
    ├── models.py            # Booking, Menu
    ├── serializers.py       # MenuSerializer, BookingSerializer
    ├── views.py             # pages, /bookings JSON view, DRF API views
    ├── urls.py              # pages, bookings, api/menu/, api/bookings/ (router)
    ├── admin.py
    ├── tests/               # test_site, test_menu_api, test_booking_api, test_auth
    ├── migrations/
    ├── management/commands/seed_menu.py
    ├── static/
    │   ├── css/styles.css
    │   ├── js/book.js       # booking form logic (fetch)
    │   └── img/
    └── templates/
        ├── base.html, partials/_footer.html
        ├── book.html, reservations.html
        └── index.html, about.html, menu.html, menu_item.html
```

## Menu flow: model → view → URL → template

1. **Model:** `Menu` in `restaurant/models.py` is the `restaurant_menu` table.
2. **Views:** `menu(request)` passes `Menu.objects.all()` to `menu.html` as
   `menu`. `display_menu_item(request, pk)` uses `get_object_or_404(Menu, pk=pk)`
   and renders `menu_item.html`.
3. **URLs:** `path("menu/", views.menu, name="menu")` and
   `path("menu_item/<int:pk>/", views.display_menu_item, name="menu_item")`.
   The `<int:pk>` part of the URL is passed to the view as `pk`.
4. **Templates:** `menu.html` loops with `{% for item in menu %}` and links each
   item with `{% url 'menu_item' item.pk %}`. `menu_item.html` shows the
   details, shows the image only `{% if menu_item.image %}`, and links back with
   `{% url 'menu' %}`.
