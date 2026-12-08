# Little Lemon

A small Django website for the fictional Mediterranean restaurant **Little Lemon**.
It has a homepage, about page, booking page, a menu backed by the database, a
detail page for each menu item, and a shared footer on every page.

## Tech stack

- Python 3
- Django
- SQLite (default Django database)
- Pillow (for `ImageField` and generated placeholder images)

## Setup

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd <repo-folder>

# 2. Create and activate a virtual environment
python -m venv venv
# Windows (PowerShell / cmd)
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create the database tables
python manage.py migrate

# 5. Load the sample menu (Doner, Tiramisu, Falafel wrap, Greek salad)
python manage.py seed_menu
```

`seed_menu` is safe to run more than once: it updates existing items instead of
duplicating them, and generates placeholder images into `media/menu/`.
Pass `--no-images` to skip image generation.

Optionally create an admin user to manage menu items and bookings:

```bash
python manage.py createsuperuser
```

## Run

```bash
python manage.py runserver
```

Then open:

| URL                                   | Page                 |
| ------------------------------------- | -------------------- |
| http://127.0.0.1:8000/                | Home                 |
| http://127.0.0.1:8000/about/          | About                |
| http://127.0.0.1:8000/menu/           | Menu list            |
| http://127.0.0.1:8000/menu_item/1/    | Menu item detail     |
| http://127.0.0.1:8000/book/           | Book a table         |
| http://127.0.0.1:8000/admin/          | Django admin         |

## Tests

```bash
python manage.py test
```

The tests check that the menu page returns 200 and lists every item, that the
detail page returns 200 for a valid id and 404 for an invalid one, that the
footer appears on the home and menu pages, and that `seed_menu` creates the
four sample items without duplicates.

## Project structure

```
.
├── manage.py
├── requirements.txt
├── littlelemon/                  # Project package
│   ├── settings.py               # INSTALLED_APPS, templates, static & media settings
│   └── urls.py                   # admin/ + include("restaurant.urls"), media in DEBUG
└── restaurant/                   # The app
    ├── models.py                 # Menu, Booking
    ├── views.py                  # home, about, book, menu, display_menu_item
    ├── urls.py                   # Named routes: home, about, book, menu, menu_item
    ├── admin.py                  # Menu and Booking registered in the admin
    ├── tests.py
    ├── migrations/
    ├── management/commands/
    │   └── seed_menu.py          # Creates the sample menu items
    ├── static/
    │   ├── css/styles.css
    │   └── img/                  # logo.png, hero.png (generated with Pillow)
    └── templates/
        ├── base.html             # Layout: nav + {% block content %} + footer include
        ├── partials/_footer.html # Address, opening hours, copyright
        ├── index.html
        ├── about.html
        ├── book.html
        ├── menu.html
        └── menu_item.html
```

Uploaded images are stored in `media/` (ignored by git) and served by Django
only when `DEBUG = True`.

## How the menu flow connects: model → view → URL → template

**1. Model.** `restaurant/models.py` defines `Menu`, which becomes the
`restaurant_menu` table:

```python
class Menu(models.Model):
    name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    description = models.TextField()
    image = models.ImageField(upload_to="menu/", blank=True)
```

**2. Views.** `restaurant/views.py` queries the model and passes the result to a
template through the context dictionary:

```python
def menu(request):
    menu_data = Menu.objects.all()
    return render(request, "menu.html", {"menu": menu_data})

def display_menu_item(request, pk):
    menu_item = get_object_or_404(Menu, pk=pk)   # 404 if the id doesn't exist
    return render(request, "menu_item.html", {"menu_item": menu_item})
```

**3. URLs.** `littlelemon/urls.py` includes `restaurant.urls`, which maps paths
to the views and gives each route a name:

```python
path("menu/", views.menu, name="menu"),
path("menu_item/<int:pk>/", views.display_menu_item, name="menu_item"),
```

The `<int:pk>` converter captures the id from the URL and passes it to
`display_menu_item` as the `pk` argument.

**4. Templates.** `menu.html` loops over the `menu` context variable and builds
each link from the route name with `{% url %}`, so no paths are hard-coded:

```django
{% for item in menu %}
    <a href="{% url 'menu_item' item.pk %}">{{ item.name }}</a> ${{ item.price }}
{% endfor %}
```

`menu_item.html` displays the single `menu_item` object, shows the image only
when one exists (`{% if menu_item.image %}`), and links back with
`{% url 'menu' %}`. Both templates extend `base.html`, so they get the
navigation and the shared footer automatically.

Putting it together, a request for `/menu_item/3/` goes through the `menu_item`
URL pattern to `display_menu_item(request, pk=3)`, which loads `Menu` row 3 and
renders `menu_item.html` with it.
