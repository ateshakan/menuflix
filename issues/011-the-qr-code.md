# The QR code and the table card

Status: todo · Opened: 2026-11-30 · Milestone: M3 · Depends on: 010

## Why

The menu page works, but a guest still has to type its address. In a restaurant nobody does
that: they point their phone's camera at a small square on the table, and the menu opens. That
square is a **QR code**, and this issue makes it (SPEC.md §2 #9).

A QR code is nothing magic. It holds a short text, here the address of the menu,
`http://127.0.0.1:8000/`, written as a pattern of black and white squares. A phone camera reads
the squares back into the text, sees that the text is a web address, and offers to open it.
Nothing is stored on the internet, and nobody has to register the code anywhere.

Ours is a **static** QR code: the address is in the squares themselves. As long as the address
doesn't change, the code doesn't either: print it once, put it on every table, done. (Some
websites sell "dynamic" QR codes: the squares hold a short link to *their* server, which sends
the guest on. You can change the target later, but every scan depends on that company. We don't
need one.)

The staff find the code in the admin, on the restaurant's page, with a link to a **table card**:
a page made for the printer, with the restaurant's name, the code and "Scan for the menu".

## What you'll build

- segno, a small Python library that draws QR codes, installed with `uv add`.
- A `SITE_URL` setting, read from `DJANGO_SITE_URL`: the start of the address in the QR code.
- `menu/qr.py`, with two short functions: `menu_url()`, the full address of the menu, and
  `menu_qr_svg()`, its QR code as an SVG picture.
- The QR code on the restaurant's page in the admin, with the address and a "Print a table card"
  link.
- `/table-card/` (name `table_card`), for staff only: the card and a Print button, with a print
  stylesheet that leaves the button off the paper.
- `tests/menu/test_qr_code.py`, and two new tests in `tests/config/test_settings.py`.

Not in this issue: opening the menu on a real phone (012). Today the code holds
`http://127.0.0.1:8000/`, an address only your laptop can open; 012 changes it to your laptop's
Wi-Fi address.

## Before you start

Read:
- SPEC.md §2 #2, #9; §6 (`/table-card/`); §7 (`DJANGO_SITE_URL`).
- CONTRIBUTING.md: Admin (`format_html()`), Views and templates, CSS, Tests.
- `docs/learn/templates-and-static-files.md`: auto-escaping, the reason `{{ }}` turns `<` into
  `&lt;`.
- `docs/learn/the-django-admin.md`: read-only fields, and admin methods that show a computed
  value.
- [Django: `format_html()`](https://docs.djangoproject.com/en/6.1/ref/utils/#django.utils.html.format_html)
  and [`mark_safe()`](https://docs.djangoproject.com/en/6.1/ref/utils/#django.utils.safestring.mark_safe):
  short, and both have a warning box worth reading.
- [segno: Web development](https://segno.readthedocs.io/en/latest/web-development.html), the
  part "Embed SVG QR codes into HTML": what this issue does, in another framework.

What you use from earlier issues: `format_html()` in `DishAdmin.thumbnail` (004); the
`Restaurant` model, `RestaurantAdmin` and the `make_restaurant` fixture (005); the menu page and
its URL name `home` (006); `base.html` and its `header` block (001); `env_str()` in
`config/env.py` and the `settings_value()` helper in `tests/config/test_settings.py` (001).

Words you'll meet:
- **QR code**: a square of small black and white squares (*modules*) that stores a short text.
  "QR" stands for "Quick Response".
- **SVG**: a picture written as text, in tags like HTML (`<svg>`, `<path>`). The browser draws
  it, and it stays sharp at any size, on screen and on paper.
- **Escaping**: replacing `<`, `>`, `&`, `"` and `'` with `&lt;`, `&gt;`, `&amp;`… so the browser
  shows them as text instead of reading them as HTML. Django templates escape every `{{ value }}`.
- **`mark_safe()`**: tells Django "this string is HTML I trust; don't escape it".
- **`format_html()`**: builds a piece of HTML from a pattern, escaping every value you put in.
- **Read-only field** (admin): a line on an admin form that shows a value, with no box to type in.
- **Decorator**: the `@something` line above a function, which wraps the function in extra
  behaviour. You know `@admin.register` and `@pytest.fixture`; today you meet
  `@staff_member_required`.
- **Print stylesheet**: CSS rules inside `@media print { … }`, used only when the page is printed.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 011-the-qr-code
```

## Steps

### 1. Install segno

In the project folder:

```sh
uv add segno
```

```text
Resolved 20 packages in 691ms
Prepared 1 package in 123ms
Installed 1 package in 8ms
 + segno==1.6.6
```

`uv add` does three things: it installs segno into `.venv/`, adds it to `pyproject.toml`, and
writes the exact version into `uv.lock`. On another computer, `uv sync` installs that same
version from `uv.lock`. Open `pyproject.toml`; the list of dependencies now ends with segno:

```toml
dependencies = [
    "django>=6.1,<6.2",
    "pillow>=13.0.0",
    "segno>=1.6.6",
]
```

- **Why segno**: it is pure Python, needs no other package, and writes SVG directly, so there is
  no image file to save anywhere (SPEC.md §2 #9, §3).
- **Your numbers may differ**: the timings always do, and a newer segno may be out by now. Both
  are fine.

- [ ] `segno` is in `pyproject.toml` and `uv.lock`.

### 2. The menu's address: `SITE_URL`

The QR code must hold the *full* address of the menu: `http://`, the host, the port and the
path. Django knows the path (`/`, the URL named `home`), but not where the site runs: that
depends on the laptop and the network. So the start of the address becomes a setting, read from
the environment like the others (SPEC.md §7).

At the very end of `config/settings.py`, after `MEDIA_URL`, add a blank line and:

```python
# The start of the address in the QR code (issue 011), without a trailing slash.
# Issue 012 changes it to your laptop's Wi-Fi address, so a phone can open it.
SITE_URL = env_str("DJANGO_SITE_URL", "http://127.0.0.1:8000").rstrip("/")
```

At the end of `.env.example`, add a blank line and:

```sh
# The start of the menu's address in the QR code, without a trailing slash.
DJANGO_SITE_URL=http://127.0.0.1:8000
```

Copy the same two lines to the end of your own `.env`. `.env.example` goes into git: it is the
model you copy to make a `.env` on a new computer. `.env` holds this laptop's own values, and
git ignores it.

Why each piece is there:

- **`env_str("DJANGO_SITE_URL", "http://127.0.0.1:8000")`** reads the variable, or gives the
  default when it is missing or empty. The default is the address `runserver` uses. `env_str`
  is the helper from `config/env.py` that `TIME_ZONE` already uses, a few lines up.
- **`.rstrip("/")`** removes a `/` at the end, if someone typed one. The next step adds the path,
  which starts with `/`; without `rstrip`, `DJANGO_SITE_URL=http://127.0.0.1:8000/` would give
  `http://127.0.0.1:8000//`.
- **`SITE_URL` is our own setting**, not one of Django's. Any name in capitals in `settings.py`
  is a setting, and the rest of the code reads it with `from django.conf import settings`, then
  `settings.SITE_URL`.

**Why a setting, and not the address from the request?** A view could ask the request which
address the browser used (`request.build_absolute_uri()`). But that is the *staff's* address,
not the guests'. On your laptop it is `http://127.0.0.1:8000/`, which no phone can open, and it
would change with whoever opened the admin, and how. A printed card needs one fixed address,
chosen on purpose. In 012 you set it once, in `.env`. And a function that needs no request also
works in the shell and in tests, as you'll see.

- [ ] `SITE_URL` is in `config/settings.py`, and `DJANGO_SITE_URL` is in `.env.example` and
      `.env`.

### 3. `menu/qr.py`: the address and its QR code

Create `menu/qr.py`:

```python
import segno
from django.conf import settings
from django.urls import reverse
from django.utils.safestring import SafeString, mark_safe


def menu_url() -> str:
    """The full address of the menu: what the QR code holds."""
    return settings.SITE_URL + reverse("home")


def menu_qr_svg() -> SafeString:
    """The QR code of the menu's address, as an <svg> to put inside a page."""
    qr = segno.make_qr(menu_url())
    # Safe: segno draws the SVG from our own settings, with nothing a user typed.
    return mark_safe(qr.svg_inline(scale=8, border=2, light="white"))
```

Two small functions in a file of their own, because two places need them: the admin (step 8)
and the table card (step 5). They have nothing to do with the database, so they don't belong in
`models.py`.

Why each piece is there:

- **`reverse("home")`** gives the path of the URL named `home`: `/`. It is the Python twin of
  `{% url 'home' %}`, so the path is never typed twice (CONTRIBUTING.md).
- **`settings.SITE_URL + reverse("home")`** is `"http://127.0.0.1:8000" + "/"`.
- **`segno.make_qr(...)`** turns the text into a QR code: it works out which squares are black.
  `make_qr` always makes a normal QR code. segno's other function, `make`, may choose a smaller
  "Micro QR" code for a short text, and most phone cameras can't read those.
- **`svg_inline(...)`** writes the code as SVG text, ready to go inside an HTML page:
  - `scale=8`: each square is 8 pixels wide.
  - `border=2`: a light margin two squares wide around the code. A scanner needs a light margin
    to find the code's edges. segno's default is 4; 2 is plenty for a phone camera, and the
    white table card around the code adds more.
  - `light="white"`: paints the light squares white. By default they are transparent, and on the
    admin's dark theme the code would be black on dark grey: no camera could read it.
- **`-> SafeString`**: the return type tells the reader that the result is HTML, already safe
  to show.

**`mark_safe`, and why it is safe here.** Django escapes every value a template shows. That is
what protects the menu when a dish is called `<script>alert("hi")</script>`: guests see that
text, and no script runs (worked example 06). But our SVG *is* HTML. Escaped, the page would show
its text, `<svg width="232" height="232" …`, instead of the picture. `mark_safe()` returns the
same text as a `SafeString`: a string Django won't escape.

`mark_safe` switches the protection off, so use it only on text you know holds nothing a user
typed. Here we do: segno draws the SVG itself, from the address in our own settings. No name,
description or anything else from the database goes in. (The address isn't even in the SVG as
text; only the squares are.)

When a piece of HTML *does* hold something from the database or from a user, use
`format_html()` instead: it escapes each value you put in, then marks only the finished result
safe. The admin does that in step 8.

- [ ] `menu/qr.py` has `menu_url()` and `menu_qr_svg()`.

### 4. Try it in the shell

```sh
uv run python manage.py shell
```

```pycon
>>> from menu.qr import menu_url, menu_qr_svg
>>> menu_url()
'http://127.0.0.1:8000/'
>>> svg = menu_qr_svg()
>>> svg[:60]
'<svg width="232" height="232" class="segno"><g transform="sc'
>>> svg[-6:]
'</svg>'
>>> type(svg)
<class 'django.utils.safestring.SafeString'>
>>> import segno
>>> segno.make_qr(menu_url()).designator
'2-M'
```

- **The whole picture is text**: about 1,200 characters, from `<svg` to `</svg>`. No image file
  anywhere.
- **232 pixels**: the code is 25 squares across, plus a border of 2 on each side: 29 squares,
  times 8 pixels each (`scale=8`).
- **`'2-M'`** is the code's size and strength. Version 2 means 25 × 25 squares; a longer
  address needs a bigger version. M is the error correction level: a phone can still read the
  code with about 15% of it dirty or torn. segno picks the smallest version that fits the text,
  then the strongest level that fits in that version.

Leave the shell with `exit()`.

- [ ] In the shell, `menu_url()` gives `'http://127.0.0.1:8000/'`.

### 5. The table card view and its URL

Replace everything in `menu/views.py` with:

```python
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from menu.models import Dish, Restaurant
from menu.qr import menu_qr_svg, menu_url


def menu(request: HttpRequest) -> HttpResponse:
    dishes = (
        Dish.objects.select_related("category")
        .prefetch_related("allergens")
        .order_by("category__position", "category__name", "position", "name")
    )
    # ?diet=vegan in the URL shows only the vegan dishes. Anything else shows all.
    diet = request.GET.get("diet", "")
    if diet == "vegetarian":
        dishes = dishes.filter(is_vegetarian=True)
    elif diet == "vegan":
        dishes = dishes.filter(is_vegan=True)
    elif diet == "gluten-free":
        dishes = dishes.filter(is_gluten_free=True)
    else:
        diet = ""
    return render(
        request,
        "menu/menu.html",
        {"restaurant": Restaurant.objects.first(), "dishes": dishes, "diet": diet},
    )


def dish_detail(request: HttpRequest, pk: int) -> HttpResponse:
    dishes = Dish.objects.select_related("category").prefetch_related("allergens")
    dish = get_object_or_404(dishes, pk=pk)
    return render(request, "menu/dish_detail.html", {"dish": dish})


@staff_member_required
def table_card(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "menu/table_card.html",
        {
            "restaurant": Restaurant.objects.first(),
            "qr_svg": menu_qr_svg(),
            "menu_url": menu_url(),
        },
    )
```

`menu` and `dish_detail` are the views you wrote in 006 to 010, unchanged. What's new: the
first import line, the `menu.qr` import, and `table_card` at the bottom.

- **`@staff_member_required`** comes with the admin, and runs before the view. A visitor who
  isn't logged in as staff (the "Staff status" box on a user's admin page) is sent to the admin's
  login page, with `?next=/table-card/` in the address so they come back here after logging in.
  The table card is a staff page; guests have nothing to do there (SPEC.md §6).
- **`Restaurant.objects.first()`**: the one restaurant (005), or `None` if nobody has created
  it yet.
- **Three values for the template**: the restaurant, the SVG and the address. The view does the
  work; the template only shows the results.

Then replace everything in `menu/urls.py` with:

```python
from django.urls import path

from menu import views

urlpatterns = [
    path("", views.menu, name="home"),
    path("dishes/<int:pk>/", views.dish_detail, name="dish_detail"),
    path("table-card/", views.table_card, name="table_card"),
]
```

- **`table-card/`, named `table_card`**, as in SPEC.md §6. The admin links to it in step 8 by
  that name.

- [ ] `table_card` is in `menu/views.py`, with its URL in `menu/urls.py`.

### 6. The table card template

Create `menu/templates/menu/table_card.html`:

```django
{% extends "base.html" %}

{% block title %}Table card · {{ restaurant.name|default:"Menu" }}{% endblock %}

{% block header %}{% endblock %}

{% block content %}
<div class="table-card">
  <p class="table-card-name">{{ restaurant.name|default:"Our menu" }}</p>
  {{ qr_svg }}
  <p class="table-card-call">Scan for the menu</p>
  <p class="muted">{{ menu_url }}</p>
</div>
<p class="no-print"><button type="button" onclick="window.print()">Print</button></p>
{% endblock %}
```

- **`{% block header %}{% endblock %}`**: `base.html` puts the "Menuflix" bar inside a block
  called `header`. Writing the block here, empty, replaces the bar with nothing: the card is
  printed without it.
- **`{{ restaurant.name|default:"Our menu" }}`**: with no restaurant yet, `restaurant` is `None`.
  A template never crashes on a missing attribute: `None.name` quietly shows nothing, and
  `default` puts "Our menu" in its place.
- **`{{ qr_svg }}`**: the SVG from the view. Auto-escaping leaves it alone, because it is a
  `SafeString` (step 3).
- **`{{ menu_url }}`** under the code, in small grey letters (`.muted`): if a guest's camera
  can't read the code, they can still type the address.
- **`<button type="button" onclick="window.print()">`** is the first JavaScript in the project,
  and it is one line. `onclick` runs when someone clicks the button; `window.print()` opens the
  browser's print dialog, the same as the Print item in the browser's menu. `type="button"` says
  the button sends no form.
- **`class="no-print"`**: the print stylesheet (next step) hides it on paper. That's why it is
  outside the card's `<div>`.

- [ ] `menu/templates/menu/table_card.html` exists.

### 7. The card's CSS, on screen and on paper

In `static/css/site.css`, find the comment `/* Wider screens: a little more room. */` near the
bottom. Just above it, add this block, with a blank line before and after:

```css
/* The table card (issue 011): printed and put on every table. */

.table-card {
  max-width: 20rem;
  margin: 0 auto;
  padding: calc(var(--space) * 2);
  text-align: center;
  background: var(--card);
  border: 2px solid var(--ink);
  border-radius: var(--radius);
}

.table-card-name {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 700;
}

.table-card-call {
  margin: 0;
  font-size: 1.25rem;
}

.no-print {
  text-align: center;
}

/* On paper: no button, no background colour. */
@media print {
  .no-print,
  .skip-link {
    display: none;
  }

  :root {
    background: white;
  }
}
```

- **`.table-card`**: a white card with a dark border and round corners, at most 20rem wide
  (about 320 pixels), centred by `margin: 0 auto`. Colours and sizes come from the variables in
  `:root` (CONTRIBUTING.md, CSS).
- **`@media print { … }`**: the rules inside apply only when the page is printed, or saved as a
  PDF. On screen nothing changes. It is the same tool as the `@media (min-width: 48rem)` rule
  below it, for a different medium: paper instead of a wide screen.
- **`.no-print, .skip-link { display: none; }`**: on paper, hide the Print button (nobody can
  click paper) and the "Skip to content" link from `base.html`.
- **`:root { background: white; }`**: a white page on paper, instead of the cream colour
  (`--paper`) of the screen.
- **Above the "Wider screens" block**, so the `min-width` rules stay at the bottom of the file,
  where CONTRIBUTING.md wants them.

- [ ] The table card's CSS is in `static/css/site.css`.

### 8. The QR code in the admin

Replace everything in `menu/admin.py` with the following. What's new: two import lines
(`reverse`, and `menu.qr`), and the `readonly_fields` line and `qr_code` method in
`RestaurantAdmin`. The rest is what you wrote in 002 to 010, unchanged.

```python
from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.urls import reverse
from django.utils.html import format_html

from menu.models import Category, Dish, Restaurant
from menu.qr import menu_qr_svg, menu_url


class DishInline(admin.TabularInline):
    model = Dish
    fields = ["name", "price", "position", "is_available"]
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "position"]
    list_editable = ["position"]
    inlines = [DishInline]


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = [
        "thumbnail",
        "name",
        "category",
        "price",
        "position",
        "is_available",
    ]
    list_display_links = ["thumbnail", "name"]
    list_editable = ["price", "position", "is_available"]
    list_filter = [
        "is_available",
        "category",
        "is_vegetarian",
        "is_vegan",
        "is_gluten_free",
    ]
    search_fields = ["name", "description"]
    list_select_related = ["category"]
    readonly_fields = ["thumbnail"]
    filter_horizontal = ["allergens"]
    actions = ["mark_sold_out", "mark_available"]

    @admin.display(description="Preview")
    def thumbnail(self, dish: Dish) -> str:
        if not dish.photo:
            return "-"
        return format_html('<img src="{}" alt="" width="80">', dish.photo.url)

    @admin.action(description="Mark the selected dishes as sold out")
    def mark_sold_out(self, request: HttpRequest, queryset: QuerySet[Dish]) -> None:
        count = queryset.update(is_available=False)
        self.message_user(request, f"{count} dish(es) marked as sold out.")

    @admin.action(description="Mark the selected dishes as available")
    def mark_available(self, request: HttpRequest, queryset: QuerySet[Dish]) -> None:
        count = queryset.update(is_available=True)
        self.message_user(request, f"{count} dish(es) marked as available.")


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ["name", "address", "phone"]
    readonly_fields = ["qr_code"]

    @admin.display(description="QR code")
    def qr_code(self, restaurant: Restaurant) -> str:
        return format_html(
            '{}<p><a href="{}">{}</a></p><p><a href="{}">Print a table card</a></p>',
            menu_qr_svg(),
            menu_url(),
            menu_url(),
            reverse("table_card"),
        )

    def has_add_permission(self, request: HttpRequest) -> bool:
        # One restaurant only: the "Add" button disappears once it exists.
        return not Restaurant.objects.exists()

    def has_delete_permission(
        self, request: HttpRequest, obj: Restaurant | None = None
    ) -> bool:
        # The menu page needs it, so nobody may delete it.
        return False
```

Why each new piece is there:

- **`readonly_fields = ["qr_code"]`**: a line on the restaurant's form that shows a value, with
  no box to type in. `"qr_code"` is not a field of the model: it is the name of the method below,
  and the admin calls it to get what to show. Read-only lines come after the normal fields, so
  it appears at the bottom of the form. `DishAdmin.thumbnail` (004) works the same way.
- **`@admin.display(description="QR code")`**: the label in front of it. Without it the admin
  would write "Qr code".
- **`qr_code(self, restaurant)`**: the admin passes the restaurant on the page. We don't need it
  (there is only one menu address), but the admin always passes it.
- **`format_html(pattern, values…)`**: the first argument is the HTML, with a `{}` where each
  value goes; then the values, in order. It escapes each value, then marks the whole result safe.
  The four values here: the SVG (a `SafeString` already, so it goes in unchanged), the address
  twice (once as the link's `href`, once as the link's text), and the path of the table card.
- **`reverse("table_card")`**: `/table-card/`, from the URL's name, as in step 3.
- **Why not an f-string?** `f'<a href="{menu_url()}">'` gives a plain `str`. The admin escapes a
  plain `str`, so the page would show the HTML as text: `<svg width=…` and all. And an f-string
  escapes nothing you put in it, which is how a `<script>` in a dish name gets into a page
  (worked example 06). CONTRIBUTING.md: HTML from Python only through `format_html()`.

Start the server and look:

```sh
uv run python manage.py runserver
```

```text
Watching for file changes with StatReloader
Performing system checks...

System check identified no issues (0 silenced).
November 30, 2026 - 12:41:06
Django version 6.1.3, using settings 'config.settings'
Starting WSGI development server at http://127.0.0.1:8000/
Quit the server with CONTROL-C.

WARNING: This is a development server. Do not use it in a production setting. Use a production WSGI or ASGI server instead.
For more information on production servers see: https://docs.djangoproject.com/en/6.1/howto/deployment/
```

Open <http://127.0.0.1:8000/admin/>, then **Restaurants**, then your restaurant. Try:

1. At the bottom of the form, under "QR code": the code, the address `http://127.0.0.1:8000/` as
   a link, and "Print a table card".
2. Click the address: the menu opens.
3. **Scan the code on your screen with your phone's camera.** (On most phones the normal camera
   app does it; on some Android phones, use the camera's Google Lens button.) The phone shows the
   text it read: `127.0.0.1:8000`. Open it: it fails. That is expected. `127.0.0.1` means "this
   device", and on the phone that is the phone, where no Django runs. The code works; the address
   inside it is only right for your laptop. Issue 012 fixes the address.

- [ ] The restaurant's admin page shows the QR code, the address and the table card link.
- [ ] Your phone reads the code and shows the address `127.0.0.1:8000`.

### 9. Print the table card

On the restaurant's admin page, click **Print a table card**. `/table-card/` opens: the name,
the code, "Scan for the menu", the address in grey, and a Print button. No "Menuflix" bar at the
top.

1. Press **Print**. The browser's print dialog opens. Look at the preview: no button.
   That's `@media print`.
2. Choose **Save as PDF** as the printer (in Safari: the PDF menu at the bottom of the dialog,
   then Save as PDF). Save it as `table-card.pdf` and open it.
3. In the dialog's extra settings, untick **Headers and footers**, and save again. Otherwise the
   browser prints the date, the page title and the address in the corners of the page.
4. Log out of the admin (or open a private window) and open <http://127.0.0.1:8000/table-card/>.
   You land on the admin's login page. Log in, and you are sent back to the card.

Keep the PDF if you like, but you'll make a new one in 012: this one holds `127.0.0.1`.

- [ ] You saved the table card as a PDF, without the Print button on it.
- [ ] Logged out, `/table-card/` sends you to the admin's login page.

### 10. Tests

Create `tests/menu/test_qr_code.py`:

```python
from collections.abc import Callable

import pytest
from django.test import Client
from pytest_django import Settings

from menu.models import Restaurant
from menu.qr import menu_qr_svg, menu_url

pytestmark = pytest.mark.django_db


def test_the_qr_code_holds_the_menu_address(settings: Settings) -> None:
    settings.SITE_URL = "http://192.168.1.20:8000"

    assert menu_url() == "http://192.168.1.20:8000/"


def test_the_qr_code_is_an_svg() -> None:
    svg = menu_qr_svg()

    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")


def test_the_restaurant_page_shows_the_qr_code(
    admin_client: Client,
    make_restaurant: Callable[..., Restaurant],
    settings: Settings,
) -> None:
    # Fixed here, so the test passes whatever your .env says (issue 012 changes it).
    settings.SITE_URL = "http://192.168.1.20:8000"
    restaurant = make_restaurant()

    response = admin_client.get(f"/admin/menu/restaurant/{restaurant.pk}/change/")

    assert b"<svg" in response.content
    assert b'href="http://192.168.1.20:8000/"' in response.content
    assert b'href="/table-card/"' in response.content


def test_the_table_card_is_for_staff_only(client: Client) -> None:
    response = client.get("/table-card/")

    assert response.status_code == 302
    assert response["Location"].startswith("/admin/login/")


def test_the_table_card_shows_the_name_and_the_qr_code(
    admin_client: Client, make_restaurant: Callable[..., Restaurant]
) -> None:
    make_restaurant(name="Da Mario")

    response = admin_client.get("/table-card/")

    assert response.status_code == 200
    assert b"Da Mario" in response.content
    assert b"<svg" in response.content
    assert b"Scan for the menu" in response.content
```

Then add these two tests at the end of `tests/config/test_settings.py`, after
`test_allowed_hosts_come_from_the_environment`:

```python
def test_site_url_defaults_to_the_dev_server() -> None:
    result = settings_value("s.SITE_URL", DJANGO_DEBUG="true", DJANGO_SITE_URL="")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "http://127.0.0.1:8000"


def test_site_url_loses_its_trailing_slash() -> None:
    result = settings_value(
        "s.SITE_URL", DJANGO_DEBUG="true", DJANGO_SITE_URL="http://192.168.1.20:8000/"
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "http://192.168.1.20:8000"
```

Run them:

```sh
uv run pytest tests/menu/test_qr_code.py tests/config/test_settings.py -v
```

```text
tests/menu/test_qr_code.py::test_the_qr_code_holds_the_menu_address PASSED [  9%]
tests/menu/test_qr_code.py::test_the_qr_code_is_an_svg PASSED            [ 18%]
tests/menu/test_qr_code.py::test_the_restaurant_page_shows_the_qr_code PASSED [ 27%]
tests/menu/test_qr_code.py::test_the_table_card_is_for_staff_only PASSED [ 36%]
tests/menu/test_qr_code.py::test_the_table_card_shows_the_name_and_the_qr_code PASSED [ 45%]
tests/config/test_settings.py::test_settings_refuse_to_load_without_secret_key_when_not_debug[] PASSED [ 54%]
tests/config/test_settings.py::test_settings_refuse_to_load_without_secret_key_when_not_debug[   ] PASSED [ 63%]
tests/config/test_settings.py::test_debug_works_without_a_secret_key PASSED [ 72%]
tests/config/test_settings.py::test_allowed_hosts_come_from_the_environment PASSED [ 81%]
tests/config/test_settings.py::test_site_url_defaults_to_the_dev_server PASSED [ 90%]
tests/config/test_settings.py::test_site_url_loses_its_trailing_slash PASSED [100%]

============================== 11 passed in 0.91s ==============================
```

What the tests do:

- **`settings`** is a pytest-django fixture: a test changes a setting through it, and the old
  value comes back when the test ends, so no other test sees the change.
- **`test_the_qr_code_holds_the_menu_address`** sets an address like the one you'll have in
  012, and checks that `menu_url()` adds the path, `/`.
- **`test_the_qr_code_is_an_svg`**: from `<svg` to `</svg>`, a whole picture, ready to go inside
  a page.
- **`test_the_restaurant_page_shows_the_qr_code`** opens the restaurant's admin page, as you did
  by hand in step 8: the SVG is there, the link holds the address from the settings, and the
  table card link is there.
- **Why does that test fix `settings.SITE_URL` first?** Without that line, the test would use
  the value from your `.env`. Today that is `http://127.0.0.1:8000`, but in 012 you put your
  laptop's Wi-Fi address there, and the test would fail. Worse, its answer would change with
  every Wi-Fi you join, since each one gives the laptop another address. A test must give the
  same answer on any computer and any network, so it fixes the value it checks. The table card
  test below doesn't look at the address, so it needs no fix.
- **`test_the_table_card_is_for_staff_only`**: `client` is a browser that isn't logged in. It
  gets a redirect (302) to the admin's login page: that's `@staff_member_required`.
  `response["Location"]` is the address the redirect points to.
- **`test_the_table_card_shows_the_name_and_the_qr_code`**: `admin_client` is logged in as a
  superuser, who is staff, so the card opens.
- **The two settings tests** use `settings_value()`, the helper at the top of the file: it loads
  `config/settings.py` in a fresh Python with the environment variables you give it, and prints
  one value. `DJANGO_SITE_URL=""` sets the variable, empty. `load_dotenv()` never overwrites a
  variable that is already set, even an empty one, so your `.env` can't slip its own value in;
  and `env_str()` treats empty as missing, so the default is used. The second test checks
  `.rstrip("/")`.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] segno is installed, in `pyproject.toml` and `uv.lock`.
- [ ] `SITE_URL` comes from `DJANGO_SITE_URL`, defaults to `http://127.0.0.1:8000`, and loses a
      trailing slash (test).
- [ ] `menu_url()` is `SITE_URL` plus the menu's path, and `menu_qr_svg()` is its QR code as an
      SVG (test).
- [ ] The restaurant's admin page shows the QR code, the address and a link to the table card
      (test).
- [ ] `/table-card/` shows staff the restaurant's name, the code and "Scan for the menu" (test),
      and sends everybody else to the login page (test).
- [ ] The printed card (or its PDF) has no Print button.
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 011-the-qr-code    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add segno and the SITE_URL setting`
2. `Add menu_url and menu_qr_svg`
3. `Add the printable table card`
4. `Show the QR code in the restaurant admin`
5. `Test the QR code and the table card`
6. `Close 011 in the issue`

Commit `uv.lock` together with `pyproject.toml`: they describe the same packages, and with only
one of them, `uv sync` on another computer installs a different set. Open a pull request in your
fork (base: your fork's `main`, not the original repository) titled "The QR code and the table
card", with a screenshot of the restaurant's admin page showing the code, and a screenshot of
the table card's print preview. `docs/workflow/git.md` has every step.

## Watch out

- **`mark_safe` is not a way to make escaping go away.** Use it only on HTML your own code made
  from your own data, as in `menu_qr_svg()`. Anything a user typed (a dish name, a description)
  goes through `format_html()` or the template's escaping (worked example 06).
- **Seeing `<svg width="232" …` as text instead of the code?** The SVG was escaped: `mark_safe`
  is missing in `menu_qr_svg()`, or the admin's HTML was built with an f-string or `+` instead
  of `format_html()`.
- **`NoReverseMatch` on the restaurant's admin page?** `reverse("table_card")` can't find a URL
  with that name. Check the `name=` in `menu/urls.py` (step 5).
- **Changed `.env` and nothing happened?** Settings are read once, when the server starts.
  `runserver` restarts by itself when you save a Python file, not when you save `.env`. Stop it
  with `Ctrl+C` and start it again.
- **The code holds `127.0.0.1`, and phones can't open it.** That is right until 012. Wait for
  012 before you print cards to keep: the address in them changes there.
- **A test that reads a value from `.env` passes on your laptop and fails on another.** Fix the
  value inside the test with the `settings` fixture, as
  `test_the_restaurant_page_shows_the_qr_code` does.
- **Dates and addresses in the corners of the printed card?** Untick "Headers and footers" in the
  print dialog.

## Worked example

- [06, escaping and `format_html`](../docs/examples/06-escaping-and-format-html.md): after step 8,
  put `<script>` in a dish name and see what an f-string, `format_html()` and `mark_safe()` each
  do with it. It shows why `mark_safe` is fine in `menu_qr_svg()`, and wrong wherever a user's
  text goes in.

## Further reading

- [segno: Creating QR codes or Micro QR codes](https://segno.readthedocs.io/en/latest/make.html):
  `make` and `make_qr`, and why a phone wants a normal QR code.
- [segno: SVG options](https://segno.readthedocs.io/en/latest/svg-options.html): `scale`,
  `border`, `dark`, `light`, and more ways to style the code.
- [segno: Boost error correction level](https://segno.readthedocs.io/en/latest/boost-error-correction-level.html):
  where the M in `2-M` comes from.
- [Django: Automatic HTML escaping](https://docs.djangoproject.com/en/6.1/ref/templates/language/#automatic-html-escaping)
  and [Cross site scripting (XSS) protection](https://docs.djangoproject.com/en/6.1/topics/security/#cross-site-scripting-xss-protection):
  what escaping protects you from, and why `mark_safe` turns that off.
- [Django: `ModelAdmin.readonly_fields`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.readonly_fields)
  and [the `display` decorator](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.display):
  showing a computed value on an admin form.
- [Django: `staff_member_required`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.views.decorators.staff_member_required):
  what it checks, and where it sends everybody else.
- [Django: Creating your own settings](https://docs.djangoproject.com/en/6.1/topics/settings/#creating-your-own-settings):
  the rules `SITE_URL` follows (capitals, and read through `django.conf.settings`).
- [MDN: Printing](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Media_queries/Printing)
  and [`window.print()`](https://developer.mozilla.org/en-US/docs/Web/API/Window/print):
  `@media print`, and the one line of JavaScript behind the Print button.
- [Wikipedia: QR code](https://en.wikipedia.org/wiki/QR_code): how the squares are laid out, the
  versions and the error correction levels.
- [pytest-django: the `settings` fixture](https://pytest-django.readthedocs.io/en/latest/helpers.html#settings):
  changing a setting for one test only.
