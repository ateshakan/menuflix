# Sold out: one box to untick when the kitchen runs out

Status: todo · Opened: 2026-11-30 · Milestone: M2 · Depends on: 007

## Why

Friday, nine in the evening: the kitchen runs out of lasagne. Today the staff have two bad
choices. They can delete the dish, and type it in again tomorrow, photo and all. Or they can
leave it on the menu and disappoint every guest who orders it. They need one box to untick, and
the menu needs to show it.

SPEC.md §2 #8 decides how: **sold-out dishes stay on the menu, greyed out.** Hiding them would
be easier to code (one `.filter()`), but worse for everyone:

- The guest still sees the dish exists. A friend recommended the lasagne? It's on the menu,
  it's just gone for tonight: come back for it.
- The menu doesn't change shape in the middle of the evening, while guests are reading it.
- The staff lose nothing. Tomorrow they tick the box again, and the dish is back as it was.

## What you'll build

- A yes/no field `is_available` on `Dish`, called "available" in the admin, yes by default, and
  its migration.
- In the admin's dish list: an "Available" column you can tick and untick right in the list, a
  "By available" filter, and two actions in the Action menu: "Mark the selected dishes as sold
  out" and "Mark the selected dishes as available". A category's page gets the box in its dish
  rows too.
- On the menu, a sold-out dish is faded, with "Sold out" under its price. On its own page:
  "Sold out today".
- `tests/menu/test_sold_out.py`.

Not in this issue: the dietary badges and the diet filter (009). No filter ever hides a
sold-out dish.

## Before you start

You have finished 007: dish names on the menu link to their pages.

Read:
- SPEC.md §2 #8; §5 (`is_available`); §6 (the menu page: "A sold-out dish is greyed out and
  says 'Sold out'").
- CONTRIBUTING.md: Models (what to do after changing a model), Admin.
- `docs/learn/the-django-admin.md`: "The list page", "Filters and search", and "Actions: one
  click for many rows".
- `docs/learn/models-migrations-and-querysets.md`: "Migrations: the history of your tables".
- [Django: Admin actions](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/actions/):
  "Writing actions", then "Actions as ModelAdmin methods", which is how ours are written.
- [Django: `BooleanField`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#booleanfield).

What you use from earlier issues: `Dish` and its migrations (003, 004); `DishInline`, and
`DishAdmin` with `list_display`, `list_editable` and `list_filter` (003); `thumbnail` and
`format_html` (004); `menu.html` with its dish cards (006) and `dish_detail.html` (007); the
`make_dish` fixture, `client` and `admin_client`.

Words you'll meet:
- **`BooleanField`**: a yes/no field. `True` or `False` in Python, a checkbox in the admin.
- **Verbose name**: a field's human name, the one the admin shows: "Available" instead of
  "Is available".
- **Admin action**: a command in the "Action" menu above an admin list. It runs on every row
  you ticked. You already know one: "Delete selected dishes".
- **`QuerySet.update()`**: changes a field on every row of a QuerySet with one SQL `UPDATE`,
  without loading the dishes into Python first.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 008-sold-out
```

## Steps

### 1. The field

Open `menu/models.py` and add `is_available` to `Dish`, below `photo`. The whole `Dish` class
becomes:

```python
class Dish(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="dishes"
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="In euros, for example 12.50.",
    )
    position = models.PositiveSmallIntegerField(
        default=0, help_text="Smaller numbers come first in the category."
    )
    photo = models.ImageField(upload_to="dishes/", blank=True)
    is_available = models.BooleanField(
        "available", default=True, help_text="Untick it when the kitchen runs out."
    )

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "dishes"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("dish_detail", args=[self.pk])
```

Why each piece is there:

- **`models.BooleanField`**: yes or no. In the database a column that holds 1 or 0; in Python
  `True` or `False`; in the admin a checkbox.
- **`"available"`**, the first argument, is the field's verbose name. Without it, Django makes
  one from the field's name, and the admin would say "Is available" everywhere. With it, the
  column says "Available" and the filter "By available".
- **`default=True`**: a new dish is available until someone says otherwise. The default also
  fills in the dishes already in your database when the migration runs (step 2).
- **`help_text`**: the hint under the checkbox in the admin form, as for `position` (002).
- **The name starts with `is_`**: a yes/no field reads like a question, so the code reads like
  English: `if dish.is_available`.

- [ ] `Dish` has `is_available`.

### 2. The migration

You changed a model, so (CONTRIBUTING.md, Models):

```sh
uv run python manage.py makemigrations
```

```text
Migrations for 'menu':
  menu/migrations/0005_dish_is_available.py
    + Add field is_available to dish
```

Open the file and read it:

```python
# Generated by Django 6.1.3 on 2026-11-30 11:44

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("menu", "0004_restaurant"),
    ]

    operations = [
        migrations.AddField(
            model_name="dish",
            name="is_available",
            field=models.BooleanField(
                default=True,
                help_text="Untick it when the kitchen runs out.",
                verbose_name="available",
            ),
        ),
    ]
```

- **`dependencies`**: this migration comes after `0004_restaurant` (005). Django runs them in
  that order on every database.
- **`AddField`**: one new column on the dish table, with everything you wrote in the model. The
  date on the first line is yours; it doesn't matter.

Curious what it asks the database? `sqlmigrate` prints the SQL without running it:

```sh
uv run python manage.py sqlmigrate menu 0005
```

```text
BEGIN;
--
-- Add field is_available to dish
--
CREATE TABLE "new__menu_dish" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "is_available" bool NOT NULL, "name" varchar(100) NOT NULL, "description" text NOT NULL, "price" decimal NOT NULL, "position" smallint unsigned NOT NULL CHECK ("position" >= 0), "category_id" bigint NOT NULL REFERENCES "menu_category" ("id") DEFERRABLE INITIALLY DEFERRED, "photo" varchar(100) NOT NULL);
INSERT INTO "new__menu_dish" ("id", "name", "description", "price", "position", "category_id", "photo", "is_available") SELECT "id", "name", "description", "price", "position", "category_id", "photo", 1 FROM "menu_dish";
DROP TABLE "menu_dish";
ALTER TABLE "new__menu_dish" RENAME TO "menu_dish";
CREATE INDEX "menu_dish_category_id_16b2903d" ON "menu_dish" ("category_id");
COMMIT;
```

On SQLite, Django adds this column by rebuilding the table: it creates a new table with the
extra column, copies every dish into it, drops the old table and renames the new one. Look at
the `1` at the end of the `SELECT`: that is `default=True`, given to every dish you already
have. Now run it:

```sh
uv run python manage.py migrate
```

```text
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, menu, sessions
Running migrations:
  Applying menu.0005_dish_is_available... OK
```

Open any dish in the admin: there is a ticked "Available" checkbox with its help text under
it. Every dish of your demo menu is available.

- [ ] `menu/migrations/0005_dish_is_available.py` exists, and `migrate` applied it.

### 3. The admin

The staff need to change the box quickly, in the middle of a busy evening. The change touches
the imports, `DishInline` and `DishAdmin`, so replace everything in `menu/admin.py` with:

```python
from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils.html import format_html

from menu.models import Category, Dish, Restaurant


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
    list_filter = ["is_available", "category"]
    search_fields = ["name", "description"]
    list_select_related = ["category"]
    readonly_fields = ["thumbnail"]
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

    def has_add_permission(self, request: HttpRequest) -> bool:
        # One restaurant only: the "Add" button disappears once it exists.
        return not Restaurant.objects.exists()

    def has_delete_permission(
        self, request: HttpRequest, obj: Restaurant | None = None
    ) -> bool:
        # The menu page needs it, so nobody may delete it.
        return False
```

What changed:

- **`from django.db.models import QuerySet`**: for the type hint of the actions.
- **`DishInline` gets `"is_available"`**: on a category's page, each dish row has the box. The
  pizza oven broke? Open Pizzas, untick every row, save once.
- **`list_display` gets `"is_available"`**: a new "Available" column. The list is now longer
  than ruff's 88 characters per line, so `uv run ruff format` writes it one item per line.
  Same list, different layout.
- **`list_editable` gets `"is_available"`**: the column is a checkbox you can change right in
  the list, then press Save at the bottom. A field must be in `list_display` before it can be
  in `list_editable`.
- **`list_filter = ["is_available", "category"]`**: a "By available" box in the sidebar, with
  All, Yes and No. "No" is the list of tonight's sold-out dishes. It comes first because it is
  the question the staff ask most during service.
- **`actions = ["mark_sold_out", "mark_available"]`**: the names of the two methods below. They
  join "Delete selected dishes" in the Action menu.
- **`@admin.action(description=...)`**: the text in the Action menu.
- **`def mark_sold_out(self, request, queryset)`**: when you tick some dishes, pick the action
  and press Go, the admin calls this method with the request and a QuerySet of the dishes you
  ticked.
- **`queryset.update(is_available=False)`**: one SQL `UPDATE` for all of them, however many.
  It returns how many rows it changed.
- **`self.message_user(request, ...)`**: the message at the top of the next page, so the staff
  know it worked. The f-string is fine here: the message is plain text, and the admin escapes
  it. CONTRIBUTING.md's "never an f-string" rule is about building HTML.

Try it at <http://127.0.0.1:8000/admin/menu/dish/>:

1. Tick Margherita and Diavola, choose **Mark the selected dishes as sold out** in the Action
   menu, and press **Go**. The page comes back with `2 dish(es) marked as sold out.` at the top,
   and their boxes unticked.
2. In the sidebar, under **By available**, click **No**: only the sold-out dishes are left. The
   address bar now ends with `?is_available__exact=0`. Click **All** again.
3. In the Available column, untick Tiramisu's box and press **Save** at the bottom of the
   list. One more sold-out dish.
4. Select Tiramisu with the checkbox at the start of its row, and run **Mark the selected
   dishes as available**. It is available again.
5. Open the Pizzas category: the dish rows at the bottom have an Available box each.

The action does what you can do in the shell. `update()` answers with the number of rows it
changed:

```pycon
>>> from menu.models import Dish
>>> Dish.objects.filter(category__name="Pizzas").update(is_available=False)
2
>>> Dish.objects.filter(is_available=False)
<QuerySet [<Dish: Margherita>, <Dish: Diavola>]>
>>> Dish.objects.get(name="Diavola").is_available
False
```

Leave Margherita and Diavola sold out for the next step.

- [ ] The dish list has an editable Available column, a "By available" filter and both
      actions.
- [ ] A category's page has the Available box in each dish row.

### 4. The menu and the dish page

Replace everything in `menu/templates/menu/menu.html` with:

```django
{% extends "base.html" %}

{% block title %}{{ restaurant.name|default:"Our menu" }}{% endblock %}

{% block header %}
<header class="site-header">
  <h1 class="site-name">{{ restaurant.name|default:"Our menu" }}</h1>
  {% if restaurant.tagline %}<p class="muted">{{ restaurant.tagline }}</p>{% endif %}
</header>
{% endblock %}

{% block content %}
{% regroup dishes by category as sections %}
{% for section in sections %}
  <section class="category" aria-labelledby="category-{{ section.grouper.pk }}">
    <h2 id="category-{{ section.grouper.pk }}">{{ section.grouper.name }}</h2>
    <ul class="dishes">
      {% for dish in section.list %}
        <li class="dish{% if not dish.is_available %} sold-out{% endif %}">
          {% if dish.photo %}
            <img class="dish-photo" src="{{ dish.photo.url }}" alt="" width="80" height="80" loading="lazy">
          {% endif %}
          <div class="dish-text">
            <h3 class="dish-name"><a href="{{ dish.get_absolute_url }}">{{ dish.name }}</a></h3>
            {% if dish.description %}<p class="muted">{{ dish.description }}</p>{% endif %}
          </div>
          <p class="price">
            €{{ dish.price }}
            {% if not dish.is_available %}<span class="sold-out-label">Sold out</span>{% endif %}
          </p>
        </li>
      {% endfor %}
    </ul>
  </section>
{% empty %}
  <p>No dishes yet.</p>
{% endfor %}

{% if restaurant %}
  <footer class="restaurant-info muted">
    {% if restaurant.address %}<p>{{ restaurant.address }}</p>{% endif %}
    {% if restaurant.phone %}<p><a href="tel:{{ restaurant.phone }}">{{ restaurant.phone }}</a></p>{% endif %}
    {% if restaurant.opening_hours %}<p>{{ restaurant.opening_hours|linebreaksbr }}</p>{% endif %}
  </footer>
{% endif %}
{% endblock %}
```

Two places changed: the `<li>`, and the price, which now takes four lines.

- **`class="dish{% if not dish.is_available %} sold-out{% endif %}"`**: an element can have
  several classes, separated by spaces. A sold-out dish gets `class="dish sold-out"`: still a
  card (`.dish`), and faded too (`.sold-out`, step 5). The space sits *inside* the `{% if %}`,
  before `sold-out`, so an available dish gets plain `class="dish"`.
- **`{% if not dish.is_available %}`**: `not` works as in Python.
- **The "Sold out" label goes next to the price**, where a guest's eyes go before they order.
- **No new query.** `is_available` is a column of the dish table, already in the menu's one
  query: 006's query-count test still says 2.

Then replace everything in `menu/templates/menu/dish_detail.html` with:

```django
{% extends "base.html" %}

{% block title %}{{ dish.name }}{% endblock %}

{% block header %}
<header class="site-header">
  <a href="{% url 'home' %}#category-{{ dish.category.pk }}">&larr; Back to the menu</a>
</header>
{% endblock %}

{% block content %}
<article class="dish-detail">
  {% if dish.photo %}
    <img class="dish-detail-photo" src="{{ dish.photo.url }}" alt="{{ dish.name }}">
  {% endif %}
  <p class="muted">{{ dish.category.name }}</p>
  <h1>{{ dish.name }}</h1>
  <p class="price">€{{ dish.price }}</p>
  {% if not dish.is_available %}
    <p class="sold-out-label">Sold out today</p>
  {% endif %}
  {% if dish.description %}<p>{{ dish.description|linebreaksbr }}</p>{% endif %}
</article>
{% endblock %}
```

The new lines are the `{% if not dish.is_available %}` block under the price. The dish page is
not faded: a guest who opened it wants to read about the dish, so it says so in words instead.

Reload the menu and view its source. The Pizzas section now reads:

```html
        <li class="dish sold-out">
          
            <img class="dish-photo" src="/media/dishes/margherita.jpg" alt="" width="80" height="80" loading="lazy">
          
          <div class="dish-text">
            <h3 class="dish-name"><a href="/dishes/3/">Margherita</a></h3>
            <p class="muted">Tomato, mozzarella, basil</p>
          </div>
          <p class="price">
            €8.50
            <span class="sold-out-label">Sold out</span>
          </p>
        </li>
```

On the page itself the label sits right after the price, in the same colour: step 5 styles it.

- [ ] Sold-out dishes have the `sold-out` class and a "Sold out" label on the menu.
- [ ] A sold-out dish's page says "Sold out today".

### 5. The CSS

Open `static/css/site.css` and add this **below the `.dish-name a:hover` rule, above the
`/* The dish page (issue 007) */` comment**:

```css
/* Sold out (issue 008): the dish stays on the menu, faded. The price and the
   "Sold out" label stay sharp, so everyone can still read them. */
.sold-out .dish-photo,
.sold-out .dish-text {
  opacity: 0.55;
}

.sold-out-label {
  display: block;
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--accent);
  text-transform: uppercase;
}
```

- **`.sold-out .dish-photo, .sold-out .dish-text`**: two selectors with a comma, one rule for
  both. A space between two classes means "inside": `.sold-out .dish-photo` is the photo
  *inside* a sold-out dish. Photos of available dishes don't match.
- **`opacity: 0.55`**: the photo, the name and the description are drawn 55% visible, so the
  card's white shows through and they look greyed out. `1` is fully visible, `0` invisible.
  The dish is still there, still readable, still a link.
- **Why not fade the whole card with `.sold-out { opacity: 0.55; }`?** Opacity fades
  everything inside, the "Sold out" label too. A faded orange label on white is too pale for
  many people to read (it fails the WCAG contrast check, see Further reading). The price and the
  label are what a guest needs, so they stay sharp.
- **`.sold-out-label` with `display: block`**: a `<span>` normally sits on the same line as
  the text around it. `display: block` puts the label on its own line, under the price.
- **Small, bold, in the accent colour**: easy to spot next to the faded photo and name.
- **`text-transform: uppercase`** shows "SOLD OUT" in capitals, but only on screen. The HTML
  still says "Sold out": that is what screen readers read and what the tests look for.
- **One class, two pages**: the dish page's "Sold out today" uses `.sold-out-label` too. It is
  already a `<p>`, a block, so there `display: block` changes nothing.

Reload the menu, in the browser's phone view too (006, step 5). The photos and names of
Margherita and Diavola are faded; their prices are not, with "SOLD OUT" in small capitals, in the
accent colour, under them. The other
dishes look as before. Open Diavola: "SOLD OUT TODAY" under the price. Then make both available
again in the admin, and reload: they are back to normal.

- [ ] Sold-out dishes have a faded photo and text on the menu, with the label under the price.
- [ ] You looked at the sold-out dishes in the browser's phone view.

### 6. Tests

Create `tests/menu/test_sold_out.py`:

```python
from collections.abc import Callable

import pytest
from django.test import Client

from menu.models import Dish

pytestmark = pytest.mark.django_db


def test_a_new_dish_is_available(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish()

    assert dish.is_available


def test_a_sold_out_dish_stays_on_the_menu_greyed_out(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Lasagne", is_available=False)
    make_dish(name="Margherita")

    response = client.get("/")

    assert b"Lasagne" in response.content
    assert response.content.count(b'class="dish sold-out"') == 1
    assert response.content.count(b"Sold out") == 1


def test_the_dish_page_says_sold_out(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish(is_available=False)

    response = client.get(dish.get_absolute_url())

    assert b"Sold out today" in response.content


def test_the_admin_marks_dishes_as_sold_out(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    lasagne = make_dish(name="Lasagne")
    carbonara = make_dish(name="Carbonara")
    margherita = make_dish(name="Margherita")

    response = admin_client.post(
        "/admin/menu/dish/",
        {"action": "mark_sold_out", "_selected_action": [lasagne.pk, carbonara.pk]},
        follow=True,
    )

    assert b"2 dish(es) marked as sold out." in response.content
    sold_out = Dish.objects.filter(is_available=False)
    assert set(sold_out) == {lasagne, carbonara}
    margherita.refresh_from_db()
    assert margherita.is_available


def test_the_admin_marks_dishes_as_available_again(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    lasagne = make_dish(is_available=False)

    admin_client.post(
        "/admin/menu/dish/",
        {"action": "mark_available", "_selected_action": [lasagne.pk]},
    )

    lasagne.refresh_from_db()
    assert lasagne.is_available


def test_the_admin_filters_sold_out_dishes(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Lasagne", is_available=False)
    make_dish(name="Margherita")

    response = admin_client.get("/admin/menu/dish/", {"is_available__exact": "0"})

    assert b"Lasagne" in response.content
    assert b"Margherita" not in response.content
```

Run them:

```sh
uv run pytest tests/menu/test_sold_out.py -v
```

```text
tests/menu/test_sold_out.py::test_a_new_dish_is_available PASSED         [ 16%]
tests/menu/test_sold_out.py::test_a_sold_out_dish_stays_on_the_menu_greyed_out PASSED [ 33%]
tests/menu/test_sold_out.py::test_the_dish_page_says_sold_out PASSED     [ 50%]
tests/menu/test_sold_out.py::test_the_admin_marks_dishes_as_sold_out PASSED [ 66%]
tests/menu/test_sold_out.py::test_the_admin_marks_dishes_as_available_again PASSED [ 83%]
tests/menu/test_sold_out.py::test_the_admin_filters_sold_out_dishes PASSED [100%]

============================== 6 passed in 0.62s ===============================
```

What the tests prove:

- **A new dish is available**: `default=True`. `make_dish()` doesn't mention `is_available`.
- **A sold-out dish stays on the menu**: Lasagne is in the page (SPEC.md §2 #8), exactly one
  card has `class="dish sold-out"`, and "Sold out" appears exactly once: on the Lasagne, not
  on the Margherita. If someone "helpfully" hides sold-out dishes in the view, this test fails.
- **The dish page says "Sold out today"**.
- **The action test posts what the admin's list form posts** when you tick rows and press Go:
  `action` is the method's name, `_selected_action` the `pk`s of the ticked rows. The admin
  answers with a redirect to the list; `follow=True` follows it, so `response` is the list page,
  with the message on it.
- **`set(sold_out) == {lasagne, carbonara}`**: exactly those two, in any order. Margherita,
  not ticked, must stay available.
- **`refresh_from_db()`** reloads a dish from the database. `margherita` and `lasagne` are
  Python objects made before the action ran; `update()` changed the database, not them.
  Without the reload, the test would read the old value.
- **The filter test** asks for the list with `?is_available__exact=0`, the address the "No"
  link of the filter opens.

Then the whole quality gate:

```sh
scripts/check.sh
```

`tests/test_migrations.py` passes because you made the migration, and `tests/test_smoke.py`
still opens the dish list in the admin, now with the new column and filter.

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] `Dish.is_available` exists, is called "available", is yes by default (test), and has its
      migration.
- [ ] The staff can mark dishes sold out and available again with the actions (test), in the
      list's Available column, and on a category's page.
- [ ] The admin filters the dish list by "available" (test).
- [ ] A sold-out dish stays on the menu, faded, with "Sold out" (test).
- [ ] A sold-out dish's page says "Sold out today" (test).
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 008-sold-out    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add Dish.is_available and its migration`
2. `Mark dishes as sold out in the admin`
3. `Grey out sold-out dishes on the menu and the dish page`
4. `Test sold-out dishes`
5. `Close 008 in the issue`

Commit the migration file together with the model: one without the other breaks the project
for anyone who clones your fork, including you on another laptop. Open a pull request **in your
fork** (base: your fork's `main`, not the original repository) titled "Sold out", with a
screenshot of the menu in your browser's phone view with at least one sold-out dish.
`docs/workflow/git.md` has every step.

## Watch out

- **Changed the model, forgot `migrate`?** Every page that reads dishes fails with
  `OperationalError: no such column: menu_dish.is_available`. Forgot `makemigrations` too?
  Then `tests/test_migrations.py` fails and tells you.
- **A field in `list_editable` must be in `list_display` too.** Otherwise Django refuses to
  start: `(admin.E122) The value of 'list_editable[2]' refers to 'is_available', which is not
  contained in 'list_display'.`
- **Don't hide sold-out dishes.** A `.filter(is_available=True)` in the `menu` view looks
  tidy, and breaks SPEC.md §2 #8. The test of step 6 catches it.
- **Two classes, one space.** `class="dish sold-out"` is two classes. Without the space,
  `class="dishsold-out"` is one class that no CSS rule knows, and the sold-out cards lose
  their style completely. The space goes inside the `{% if %}`, before `sold-out`.
- **`update()` changes the database, not the objects you hold.** A dish you loaded before
  keeps its old `is_available` until you load it again (`refresh_from_db()`, as in the
  tests). `update()` also skips each dish's `save()`; nothing in this project depends on it.
- **Your migration's first line is different from the one above**: it has the date you ran
  `makemigrations`. That's fine. What matters is the name, `0005_dish_is_available`, and the
  operations. Once it is merged into your `main`, never edit it; make a new one.

## Worked example

- [03, a migration up close](../docs/examples/03-a-migration-up-close.md): after step 2, list
  the migrations with `showmigrations`, read `0005` with `sqlmigrate`, undo it with
  `migrate menu 0004` and redo it, then forget `makemigrations` on purpose and watch who
  notices.

## Further reading

- [Django: `BooleanField`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#booleanfield):
  the field, and how it looks in a form.
- [Django: Verbose field names](https://docs.djangoproject.com/en/6.1/topics/db/models/#verbose-field-names):
  the first argument of a field, and what Django makes up without it.
- [Django: Admin actions](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/actions/#actions-as-modeladmin-methods):
  actions as `ModelAdmin` methods, and the `@admin.action` decorator.
- [Django: `ModelAdmin.list_editable`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.list_editable):
  editing in the list, and its rules.
- [Django: `ModelAdmin.list_filter`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.list_filter):
  the sidebar filters, for yes/no fields, foreign keys and more.
- [Django: `ModelAdmin.message_user()`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.message_user):
  the message after an action, and its levels.
- [Django: `QuerySet.update()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#update):
  one query for many rows, its return value, and why it skips `save()`.
- [Django: Migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/): adding a
  field to a table that already has rows, and what the default is for.
- [MDN: `opacity`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/opacity):
  how a whole element fades, children included.
- [MDN: Color contrast](https://developer.mozilla.org/en-US/docs/Web/Accessibility/Guides/Understanding_WCAG/Perceivable/Color_contrast)
  and [WebAIM's contrast checker](https://webaim.org/resources/contrastchecker/): why the
  "Sold out" label is not faded. Try `#b4441b` on white, then the same colour at 55%.
- [MDN: `text-transform`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/text-transform):
  capitals on screen, the original text in the HTML.
