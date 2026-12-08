# Little Lemon booking system

A Django website for the fictional Mediterranean restaurant **Little Lemon**.
Guests book a table on `/book/` through a form built with Django templates and
plain JavaScript (`fetch` API). Bookings are stored in **MySQL** and exposed through
a small JSON API.

- Project: `littlelemon`, app: `restaurant`
- Back end: Django 5.2 (LTS), MySQL via `mysqlclient`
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
committed. `migrate` creates the tables in MySQL.

Optional extras:

```bash
python manage.py seed_menu        # sample menu items with placeholder images
python manage.py createsuperuser  # to manage bookings in /admin/
python manage.py test             # runs the test suite (needs rights to create test_reservations)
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

| Requirement                                          | Where                                                   |
| ---------------------------------------------------- | ------------------------------------------------------- |
| `restaurant` in `INSTALLED_APPS`                     | `littlelemon/settings.py`                               |
| MySQL configured                                     | `DATABASES` in `littlelemon/settings.py`                |
| Migrations                                           | `restaurant/migrations/`                                |
| Booking form with three fields                       | `restaurant/templates/book.html`                        |
| Date selector, defaults to today                     | `<input type="date">` and `todayLocal()` in `book.js`   |
| All bookings as JSON                                 | `/reservations/`                                        |
| Reload on date change, "No Booking" when empty       | `loadBookings()` and `renderBookings()` in `book.js`    |
| Duplicate bookings prevented                         | `updateSlotAvailability()` in `book.js`, `409` in `restaurant/views.py`, DB constraint |
| `fetch` API used for data                            | `restaurant/static/js/book.js`                          |

## Project structure

```
.
├── manage.py
├── Pipfile / Pipfile.lock
├── littlelemon/
│   ├── settings.py          # INSTALLED_APPS, MySQL from env vars, static & media
│   └── urls.py              # admin/ + include("restaurant.urls")
└── restaurant/
    ├── models.py            # Booking, Menu
    ├── views.py             # pages + bookings API
    ├── urls.py              # book, reservations, bookings, menu, ...
    ├── admin.py
    ├── tests.py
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
