# Dishes: a model with a ForeignKey

Status: todo · Opened: 2026-11-30 · Milestone: M1 · Depends on: 002

## Why

A menu is mostly dishes: a Margherita at €8.00, a Tiramisu at €6.50. Every dish belongs to one
category, and inside a category the guests read the dishes in the order the staff choose
(SPEC.md §5).

"Belongs to" is the most common link between two models, and Django writes it as a **foreign
key**. With it, a dish knows its category, and a category can list its dishes. On the way you
will answer two questions every real project meets: what happens to the dishes when someone
deletes their category, and how to store a price without losing a cent.

The staff get two places to edit dishes: a "Dishes" page with a filter and a search box, and a
small table of dishes inside each category's page.

## What you'll build

- A `Dish` model: its category, a name, an optional description, a price and a position, ordered
  by position, then name.
- Its migration, `menu/migrations/0002_dish.py`.
- A "Dishes" page in the admin: prices and positions you can change in the list, a filter by
  category, and a search box.
- The dishes of a category, shown and editable inside the category's admin page.
- A `make_dish` fixture, the test file `tests/menu/test_dishes.py`, and a small fix to one of
  002's tests.

Not in this issue: photos (004), sold out (008), dietary tags (009), allergens (010), and the
public menu page (006). Guests still see nothing new.

## Before you start

Read:
- SPEC.md §2 #7, §5 (`Dish`: the first five fields; later issues add the others).
- CONTRIBUTING.md: Models, Admin, Tests.
- `docs/learn/models-migrations-and-querysets.md`: foreign keys, and following a relation both
  ways.
- `docs/learn/the-django-admin.md`: list pages, filters, search and inlines.
- [Django tutorial, part 7](https://docs.djangoproject.com/en/6.1/intro/tutorial07/): "Adding
  related objects" and "Customize the admin change list". A question's choices there are a
  category's dishes here. (Part 2 already linked `Choice` to `Question` with a `ForeignKey`,
  exactly as `Dish` links to `Category`.)
- [Django: Many-to-one relationships](https://docs.djangoproject.com/en/6.1/topics/db/examples/many_to_one/):
  a short example with reporters and their articles.

What you use from earlier issues: the `Category` model, `CategoryAdmin` and the `make_category`
fixture (002), and 002's test `test_the_admin_adds_a_category`, which step 6 changes.

Words you'll meet:
- **Foreign key**: a field that points to one row of another table. Each dish points to one
  category; one category has many dishes. Django calls this a *many-to-one* relation.
- **`on_delete`**: what Django does with the dishes when someone deletes their category.
- **Related name**: the name of the way back, from a category to its dishes:
  `pizzas.dishes.all()`.
- **`Decimal`**: Python's exact decimal number, written `Decimal("8.50")`. Prices use it, never
  a `float`.
- **Validator**: a small function that checks one value and refuses a wrong one with a message,
  such as "Ensure this value is greater than or equal to 0.00."
- **Inline**: a table of related objects inside another object's admin page. Here: the dishes,
  inside their category's page.
- **Management form**: a few hidden fields that tell Django how many rows an inline holds.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 003-dishes
```

## Steps

### 1. The `Dish` model

Open `menu/models.py`. Add two imports at the top, and the `Dish` class below `Category`. The
whole file now reads:

```python
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)
    position = models.PositiveSmallIntegerField(
        default=0, help_text="Smaller numbers come first on the menu."
    )

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "categories"

    def __str__(self) -> str:
        return self.name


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

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "dishes"

    def __str__(self) -> str:
        return self.name
```

Why each piece is there:

- **The imports**: `Decimal` comes with Python, `MinValueValidator` with Django. Python's own
  imports come first, then a blank line, then Django's; ruff checks the order.
- **`category = models.ForeignKey(Category, ...)`**: the first argument is the model a dish
  points to. In the database the column is called `category_id` and holds the category's `id`
  (step 2 shows it). In Python, `dish.category` gives you the whole `Category` object.
  `Category` is defined above `Dish` in the same file, so you can name it directly.
- **`on_delete=models.PROTECT`**: what happens to a category's dishes when somebody deletes the
  category. Django makes you choose; there is no default. The two you will meet most:
  - `models.CASCADE` deletes the dishes too. The admin lists them on its "Are you sure?" page,
    but one click on "Yes, I'm sure" and every pizza is gone, with its price and description.
  - `models.PROTECT` refuses: as long as a category has dishes, it can't be deleted. Python
    raises a `ProtectedError`, and the admin says "Cannot delete category". To delete it, the
    staff first move its dishes to another category, or delete them, on purpose.

  On a menu, losing dishes by accident is far worse than one extra step, so we protect them
  (SPEC.md §5). `CASCADE` is right when the children mean nothing without their parent, like
  the choices of a poll question in the Django tutorial.
- **`related_name="dishes"`**: the way back. From a category, `pizzas.dishes.all()` gives its
  dishes, in their order. Without `related_name`, Django would call it `pizzas.dish_set`.
- **`name`**: up to 100 characters. Not unique: two categories may each have a "House special".
- **`description = models.TextField(blank=True)`**: a long text, with no length limit.
  `blank=True` makes it optional: the admin form accepts it empty, and the database stores an
  empty text, `""`.
- **`price = models.DecimalField(max_digits=6, decimal_places=2, ...)`**: an exact decimal number
  with at most 6 digits, 2 of them after the point: from 0.00 to 9999.99. Why not a `float`?
  See below.
- **`validators=[MinValueValidator(Decimal("0.00"))]`**: refuses a negative price, and the admin
  shows the message next to the field (CONTRIBUTING.md, Models: a rule about the data goes into
  the model). The limit is a `Decimal` too, like the price it is compared with.
- **`help_text`**: the hint under the field in the admin form.
- **`position`**: as in `Category`, but inside the category: Margherita 1, Diavola 2.
- **`class Meta`**: dishes come by position, then name, wherever you ask for them. Django would
  write "Dishs", so we give it the plural.
- **`__str__`**: a dish shows its name, in the admin and in the shell.

Why a price is a `Decimal` and not a `float`: open a Python prompt (`uv run python`) and try:

```pycon
>>> 0.1 + 0.2
0.30000000000000004
>>> from decimal import Decimal
>>> Decimal("0.10") + Decimal("0.20")
Decimal('0.30')
```

A `float` stores a number in binary, and most decimal fractions, 0.10 among them, have no exact
binary form. Python keeps the nearest number it can, and the tiny errors add up: a bill can come
out a cent wrong. A `Decimal` keeps the digits you wrote, so cents stay cents (SPEC.md §2 #7).
A `DecimalField` gives you a `Decimal` back from the database, and the arithmetic stays exact.
Leave the prompt with `exit()`.

- [ ] `menu/models.py` has the `Dish` model.

### 2. Make the migration and run it

```sh
uv run python manage.py makemigrations menu
```

```text
Migrations for 'menu':
  menu/migrations/0002_dish.py
    + Create model Dish
```

Open `menu/migrations/0002_dish.py` and find your fields in it. Django writes full paths, such as
`on_delete=django.db.models.deletion.PROTECT` and `to="menu.category"`, but it is the same thing
you wrote. `dependencies = [("menu", "0001_initial")]` says this migration runs after the one that
made the categories' table.

Look at the SQL too:

```sh
uv run python manage.py sqlmigrate menu 0002
```

```text
BEGIN;
--
-- Create model Dish
--
CREATE TABLE "menu_dish" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(100) NOT NULL, "description" text NOT NULL, "price" decimal NOT NULL, "position" smallint unsigned NOT NULL CHECK ("position" >= 0), "category_id" bigint NOT NULL REFERENCES "menu_category" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE INDEX "menu_dish_category_id_16b2903d" ON "menu_dish" ("category_id");
COMMIT;
```

- **`"category_id" bigint NOT NULL REFERENCES "menu_category" ("id")`** is the foreign key: a
  number, the `id` of a row in `menu_category`. The database refuses an id that doesn't exist.
- **`CREATE INDEX`** on `category_id`: an index makes "the dishes of category 2" quick to find.
  Django adds one for every foreign key.
- **Nothing checks that the price is 0 or more.** The validator runs in Python, when a form or
  `full_clean()` checks the dish, not in the database. Watch out has more.

Now run it:

```sh
uv run python manage.py migrate
```

```text
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, menu, sessions
Running migrations:
  Applying menu.0002_dish... OK
```

- [ ] `menu/migrations/0002_dish.py` exists, and `migrate` applied it.

### 3. Play with it in the shell

Your categories from 002 are still in your database. If you have no "Pizzas" any more, make it
first: `Category.objects.create(name="Pizzas", position=2)`.

```sh
uv run python manage.py shell
```

```pycon
>>> from decimal import Decimal
>>> from menu.models import Category, Dish
>>> pizzas = Category.objects.get(name="Pizzas")
>>> Dish.objects.create(category=pizzas, name="Diavola", price=Decimal("9.50"), position=2)
<Dish: Diavola>
>>> Dish.objects.create(category=pizzas, name="Margherita", price=Decimal("8.00"), position=1)
<Dish: Margherita>
>>> pizzas.dishes.all()
<QuerySet [<Dish: Margherita>, <Dish: Diavola>]>
>>> pizzas.dishes.count()
2
>>> diavola = Dish.objects.get(name="Diavola")
>>> diavola.category
<Category: Pizzas>
>>> diavola.price
Decimal('9.50')
>>> diavola.price * 2
Decimal('19.00')
>>> Dish(category=pizzas, name="Free money", price=Decimal("-1.00")).full_clean()
Traceback (most recent call last):
  ...
django.core.exceptions.ValidationError: {'price': ['Ensure this value is greater than or equal to 0.00.']}
>>> pizzas.delete()
Traceback (most recent call last):
  ...
django.db.models.deletion.ProtectedError: ("Cannot delete some instances of model 'Category' because they are referenced through protected foreign keys: 'Dish.category'.", {<Dish: Diavola>, <Dish: Margherita>})
```

- **`create(category=pizzas, ...)`**: you give the category object; Django stores its id in
  `category_id`.
- **`pizzas.dishes.all()`** is the related name at work. Margherita comes first although you
  created it second: that is `Meta.ordering`.
- **`diavola.category`** goes the other way: from a dish to its one category.
- **`Decimal('9.50')`**: the database gave back exactly what you stored, and `* 2` is exact too.
- **`full_clean()`** runs the validator, and refuses the negative price with the message the
  admin will show. `Dish(...)` without `.objects.create` only builds the dish in Python; nothing
  was saved.
- **`ProtectedError`** is `on_delete=PROTECT` refusing to delete a category that has dishes. It
  even names the dishes in the way. Your categories and dishes are all still there.

Leave the shell with `exit()`.

- [ ] You made dishes, listed a category's dishes, and met the `ProtectedError`.

### 4. The dishes in the admin

Replace everything in `menu/admin.py` with:

```python
from django.contrib import admin

from menu.models import Category, Dish


class DishInline(admin.TabularInline):
    model = Dish
    fields = ["name", "price", "position"]
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "position"]
    list_editable = ["position"]
    inlines = [DishInline]


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "price", "position"]
    list_editable = ["price", "position"]
    list_filter = ["category"]
    search_fields = ["name", "description"]
    list_select_related = ["category"]
```

`CategoryAdmin` gets one new line, `inlines`; everything else is new.

- **`class DishInline(admin.TabularInline)`**: an inline that shows dishes as a table, one row per
  dish. (`admin.StackedInline` would put each dish's fields one under the other instead.)
  - `model = Dish`: which objects to show. Django finds the foreign key from `Dish` to
    `Category` by itself.
  - `fields = ["name", "price", "position"]`: the columns. The description is long; it stays on
    the dish's own page.
  - `extra = 0`: no empty rows. Without it, every category page would end with three blank
    dishes. An "Add another Dish" link adds a row when you want one.
- **`inlines = [DishInline]`** puts that table on each category's page.
- **`DishAdmin`**, the "Dishes" page:
  - `list_display`: the columns. `"category"` shows the category's `__str__`, its name.
  - `list_editable = ["price", "position"]`: change prices right in the list, then one Save.
    `name`, the first column, stays the link to the dish's own page.
  - `list_filter = ["category"]`: a "By category" filter on the right of the list.
  - `search_fields = ["name", "description"]`: a search box that looks for your words in the
    names and the descriptions.
  - `list_select_related = ["category"]`: each row shows its category's name. Without this,
    Django asks the database for the dishes, then once more *per dish* for its category: 51
    queries for 50 dishes. With it, one query fetches dishes and categories together. This is
    called the "N+1 queries" problem, and worked example 05 is about it.

- [ ] `menu/admin.py` has `DishInline`, the new line in `CategoryAdmin`, and `DishAdmin`.

### 5. Try it in the admin

```sh
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000/admin/>. The Menu section now has "Dishes" too. Try:

1. Open **Dishes**: Diavola and Margherita from the shell, with their category and price.
   Change Diavola's price to 10.00 in the list and press **Save**.
2. **Add dish**: "Tiramisu" in Desserts, price 6.50, description "Coffee and mascarpone".
3. On the right, under **Filter**, "By category": click "Pizzas". Only the pizzas are left, and
   the address bar ends in `?category__id__exact=` and the id of Pizzas. (The filter only
   appears when there are at least two categories to choose from.)
4. Type `mascarpone` in the search box: the Tiramisu, found by its description. The address bar
   ends in `?q=mascarpone`.
5. Open **Categories**, then "Pizzas". At the bottom there is a "Dishes" table with name, price
   and position. Click "Add another Dish", type "Marinara" and 7.00, and **Save**.
6. Open a dish, type the price `-1` and save: "Ensure this value is greater than or equal to
   0.00." Try `12345`: "Ensure that there are no more than 4 digits before the decimal point."
7. Open "Pizzas" again and press the red **Delete** button. The admin refuses:

   ```text
   Cannot delete category

   Deleting the category “Pizzas” would require deleting the following protected related objects:

   • Dish: Diavola
   • Dish: Margherita
   • Dish: Marinara
   ```

   That is `PROTECT` again, this time in the admin.

- [ ] You edited, added, filtered and searched dishes, and added one from its category's page.
- [ ] The admin refused a negative price and refused to delete a category with dishes.

### 6. A test from 002 breaks

Run every test, not only the new ones:

```sh
uv run pytest
```

```text
tests/menu/test_categories.py ....F                                      [ 11%]
tests/test_migrations.py .                                               [ 14%]
tests/test_smoke.py ........                                             [ 33%]
tests/config/test_env.py ........................                        [ 90%]
tests/config/test_settings.py ....                                       [100%]

=================================== FAILURES ===================================
________________________ test_the_admin_adds_a_category ________________________

admin_client = <django.test.client.Client object at 0x10a445040>

    def test_the_admin_adds_a_category(admin_client: Client) -> None:
        response = admin_client.post(
            "/admin/menu/category/add/", {"name": "Drinks", "position": 4}
        )

>       assert response.status_code == 302
E       assert 200 == 302
E        +  where 200 = <TemplateResponse status_code=200, "text/html; charset=utf-8">.status_code

tests/menu/test_categories.py:58: AssertionError
=========================== short test summary info ============================
FAILED tests/menu/test_categories.py::test_the_admin_adds_a_category - assert...
========================= 1 failed, 41 passed in 1.54s =========================
```

You didn't touch that test, and adding a category in the browser still works. So what changed?

**A 200 after a POST means the admin showed the form again, with an error.** To read the error,
add one temporary line to the test, below the `post(...)`:

```python
    print(response.context["errors"].as_text())
```

and run only that test (`-k adds` picks the tests with "adds" in their name):

```sh
uv run pytest tests/menu/test_categories.py -k adds
```

pytest shows what a failing test printed, under "Captured stdout call":

```text
----------------------------- Captured stdout call -----------------------------
* ManagementForm data is missing or has been tampered with. Missing fields: dishes-TOTAL_FORMS, dishes-INITIAL_FORMS. You may need to file a bug report if the issue persists.
```

Remove the `print` line again. Here is what happened:

- **The category page now holds two forms**: the category's own fields, and the dishes inline.
  An inline can have any number of rows, so the page also carries hidden fields that say how
  many. Open <http://127.0.0.1:8000/admin/menu/category/add/>, right-click, "View Page Source",
  and search for `TOTAL_FORMS`:

  ```html
  <input type="hidden" name="dishes-TOTAL_FORMS" value="0" id="id_dishes-TOTAL_FORMS">
  <input type="hidden" name="dishes-INITIAL_FORMS" value="0" id="id_dishes-INITIAL_FORMS">
  <input type="hidden" name="dishes-MIN_NUM_FORMS" value="0" id="id_dishes-MIN_NUM_FORMS">
  <input type="hidden" name="dishes-MAX_NUM_FORMS" value="1000" id="id_dishes-MAX_NUM_FORMS">
  ```

  These four fields are the **management form**. `TOTAL_FORMS` is the number of dish rows sent;
  `INITIAL_FORMS` is how many of them already existed in the database.
- **The browser always sends them**, because they are in the page. The test client sends only
  the dictionary you give it. Without the counts, Django can't read the inline, so it refuses
  the whole form, shows it again, and answers 200 instead of redirecting with 302.
- **`dishes-` is your `related_name`.** Django names the inline's fields after the way from a
  category to its dishes.

The test was right to fail: it no longer sends what a browser sends. In
`tests/menu/test_categories.py`, replace the whole `test_the_admin_adds_a_category` function
with:

```python
def test_the_admin_adds_a_category(admin_client: Client) -> None:
    response = admin_client.post(
        "/admin/menu/category/add/",
        {
            "name": "Drinks",
            "position": 4,
            # The dishes inline (issue 003) sends how many dish rows the form has.
            "dishes-TOTAL_FORMS": 0,
            "dishes-INITIAL_FORMS": 0,
        },
    )

    assert response.status_code == 302
    assert Category.objects.get().name == "Drinks"
```

Zero rows in total, zero of them already in the database: a new category without dishes. The
other two hidden fields, `MIN_NUM_FORMS` and `MAX_NUM_FORMS`, are optional, so the test leaves
them out.

```sh
uv run pytest tests/menu/test_categories.py -v
```

```text
tests/menu/test_categories.py::test_a_category_shows_its_name PASSED     [ 20%]
tests/menu/test_categories.py::test_categories_come_by_position_then_name PASSED [ 40%]
tests/menu/test_categories.py::test_two_categories_cannot_have_the_same_name PASSED [ 60%]
tests/menu/test_categories.py::test_the_admin_lists_the_categories PASSED [ 80%]
tests/menu/test_categories.py::test_the_admin_adds_a_category PASSED     [100%]
```

This is why you run the whole test suite, not only the file you are working on: a change in one
place (`CategoryAdmin`) broke a test in another.

- [ ] `test_the_admin_adds_a_category` sends the management form, and every test passes again.

### 7. A fixture to make dishes

Open `tests/conftest.py`. Replace the imports below the docstring with:

```python
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest

from menu.models import Category, Dish
```

and add this fixture at the bottom of the file, below `make_category`:

```python
@pytest.fixture
def make_dish(make_category: Callable[..., Category]) -> Callable[..., Dish]:
    """Make a dish: `make_dish()`, or `make_dish(name="Margherita", position=1)`.

    Without a `category`, each dish gets a new one of its own.
    """

    def make(**fields: Any) -> Dish:
        fields.setdefault("name", f"Dish {Dish.objects.count() + 1}")
        fields.setdefault("price", Decimal("10.00"))
        if "category" not in fields:
            fields["category"] = make_category()
        return Dish.objects.create(**fields)

    return make
```

How it works:

- **A fixture can ask for another fixture.** `make_dish` asks for `make_category`, which already
  asks for `db`. So `make_dish` gets the test database too, without asking for it.
- **A dish needs a category and a price**, so the fixture fills them in when the test doesn't:
  a price of `Decimal("10.00")`, and a brand-new category from `make_category()`.
- **Two dishes made with `make_dish()` get two different categories.** When a test needs dishes
  in the *same* category, it makes the category and passes it in:
  `make_dish(category=pizzas, name="Margherita")`.

- [ ] `tests/conftest.py` has `make_dish`.

### 8. Tests

Create `tests/menu/test_dishes.py`:

```python
from collections.abc import Callable
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import Client

from menu.models import Category, Dish

pytestmark = pytest.mark.django_db


def test_a_dish_shows_its_name(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish(name="Margherita")

    assert str(dish) == "Margherita"


def test_dishes_come_by_position_then_name(
    make_category: Callable[..., Category], make_dish: Callable[..., Dish]
) -> None:
    pizzas = make_category(name="Pizzas")
    make_dish(category=pizzas, name="Marinara", position=2)
    make_dish(category=pizzas, name="Margherita", position=1)
    make_dish(category=pizzas, name="Diavola", position=2)

    names = [dish.name for dish in pizzas.dishes.all()]

    assert names == ["Margherita", "Diavola", "Marinara"]


def test_the_price_keeps_its_cents_exactly(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish(price=Decimal("0.10") + Decimal("0.20"))

    dish.refresh_from_db()

    assert dish.price == Decimal("0.30")


def test_a_price_cannot_be_negative(make_category: Callable[..., Category]) -> None:
    dish = Dish(category=make_category(), name="Free money", price=Decimal("-1.00"))

    with pytest.raises(ValidationError) as error:
        dish.full_clean()

    assert "price" in error.value.message_dict


def test_a_category_with_dishes_cannot_be_deleted(
    make_dish: Callable[..., Dish],
) -> None:
    dish = make_dish()

    with pytest.raises(ProtectedError):
        dish.category.delete()


def test_the_admin_filters_dishes_by_category(
    admin_client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
) -> None:
    pizzas = make_category(name="Pizzas")
    make_dish(category=pizzas, name="Margherita")
    make_dish(name="Tiramisu")

    response = admin_client.get("/admin/menu/dish/", {"category__id__exact": pizzas.pk})

    assert b"Margherita" in response.content
    assert b"Tiramisu" not in response.content


def test_the_admin_searches_dishes(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Margherita", description="Tomato, mozzarella, basil")
    make_dish(name="Tiramisu", description="Coffee and mascarpone")

    response = admin_client.get("/admin/menu/dish/", {"q": "basil"})

    assert b"Margherita" in response.content
    assert b"Tiramisu" not in response.content


def test_the_category_page_shows_its_dishes(
    admin_client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
) -> None:
    pizzas = make_category(name="Pizzas")
    make_dish(category=pizzas, name="Margherita")

    response = admin_client.get(f"/admin/menu/category/{pizzas.pk}/change/")

    assert b"Margherita" in response.content
```

Run them:

```sh
uv run pytest tests/menu/test_dishes.py -v
```

```text
tests/menu/test_dishes.py::test_a_dish_shows_its_name PASSED             [ 12%]
tests/menu/test_dishes.py::test_dishes_come_by_position_then_name PASSED [ 25%]
tests/menu/test_dishes.py::test_the_price_keeps_its_cents_exactly PASSED [ 37%]
tests/menu/test_dishes.py::test_a_price_cannot_be_negative PASSED        [ 50%]
tests/menu/test_dishes.py::test_a_category_with_dishes_cannot_be_deleted PASSED [ 62%]
tests/menu/test_dishes.py::test_the_admin_filters_dishes_by_category PASSED [ 75%]
tests/menu/test_dishes.py::test_the_admin_searches_dishes PASSED         [ 87%]
tests/menu/test_dishes.py::test_the_category_page_shows_its_dishes PASSED [100%]
```

What the tests prove:

- **`test_dishes_come_by_position_then_name`** reads `pizzas.dishes.all()`: the related name and
  the ordering in one go. Diavola and Marinara share position 2, so the name decides.
- **`test_the_price_keeps_its_cents_exactly`** saves 0.10 + 0.20, then `refresh_from_db()`
  reads the dish back from the database. It is still exactly 0.30: no cent lost on the way.
- **`test_a_price_cannot_be_negative`** builds a dish without saving it and runs `full_clean()`.
  `error.value.message_dict` is the dictionary you saw in the shell, `{'price': [...]}`: the
  test checks that the *price* is the field that was refused.
- **`test_a_category_with_dishes_cannot_be_deleted`**: `PROTECT` at work. `dish.category` is the
  category `make_dish` made for it.
- **The filter and search tests** open the same addresses you saw in the browser in step 5:
  `?category__id__exact=...` and `?q=basil`. `admin_client.get(url, {...})` adds the dictionary
  to the address as `?key=value`. "Tiramisu" is in another category and has no "basil", so it
  must not appear.
- **`test_the_category_page_shows_its_dishes`** opens the category's page and finds the dish in
  the inline.
- **The skeleton's smoke test grows by itself**: `tests/test_smoke.py` now opens the Dishes list
  page too.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] A `Dish` belongs to a category and has a name, an optional description, a price and a
      position; dishes come by position, then name (test).
- [ ] A price keeps its cents exactly (test) and can't be negative (test).
- [ ] A category with dishes can't be deleted (test).
- [ ] The admin filters and searches dishes (test), and a category's page shows its dishes
      (test).
- [ ] `test_the_admin_adds_a_category` sends the inline's management form, and passes (test).
- [ ] `make_dish` is in `tests/conftest.py`.
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 003-dishes    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add the Dish model and its migration`
2. `Show dishes in the admin` (with step 6's fix to the category test: without it, this commit
   fails the check)
3. `Test dishes`
4. `Close 003 in the issue`

Commit `0002_dish.py` together with the model: anyone who clones your fork, including you on
another laptop, needs both, or `migrate` and the model disagree. Open a pull request in your
fork (base: your fork's `main`, not the original repository) titled "Dishes", with a screenshot
of the "Pizzas" category page showing its dishes. `docs/workflow/git.md` has every step.

## Watch out

- **"Cannot delete category" is not a bug.** It is `PROTECT` doing its job. To delete a
  category, first give its dishes another category (or delete them), then delete it.
- **Never a `float` for money, and always quotes in `Decimal("0.10")`.** `Decimal(0.1)`, without
  quotes, first makes the float and then copies its error:
  `Decimal('0.1000000000000000055511151231257827021181583404541015625')`.
- **A validator is not a database rule.** `Dish.objects.create(..., price=Decimal("-1.00"))` in
  the shell saves a negative price without complaint: only forms and `full_clean()` run
  validators. That is fine here, because the staff edit the menu in the admin, which always
  checks.
- **An admin test that posts to a page with an inline must send the management form.** Every
  inline adds its own `<related_name>-TOTAL_FORMS` and `<related_name>-INITIAL_FORMS`. When an
  admin POST test answers 200 instead of 302, print `response.context["errors"]` as in step 6.
- **The first column of `list_display` can't be in `list_editable`.** It is the link to the
  object's page. Put `"name"` in `list_editable` and Django refuses to start: `(admin.E124) The
  value of 'list_editable[0]' refers to the first field in 'list_display' ('name'), which cannot
  be used unless 'list_display_links' is set.`
- **No "By category" filter on the right?** It only appears when there are at least two
  categories in the database.
- **`related_name` replaces `dish_set`.** With `related_name="dishes"`, `pizzas.dish_set` no
  longer exists: Python says `AttributeError`.

## Worked example

- [01, the menu in the shell](../docs/examples/01-the-menu-in-the-shell.md): after step 3, build
  a small menu by hand, follow `related_name` both ways, and meet `ProtectedError` again.
- [02, money is not a float](../docs/examples/02-money-is-not-a-float.md): after step 1, see
  0.1 + 0.2 go wrong with floats, and how `Decimal` and `DecimalField` keep every cent.
- [03, a migration up close](../docs/examples/03-a-migration-up-close.md): after step 2, read
  `0002_dish.py` with `sqlmigrate` and `showmigrations`, and see what `test_migrations` says when
  you forget `makemigrations`.

## Further reading

- [Django tutorial, part 7](https://docs.djangoproject.com/en/6.1/intro/tutorial07/): inlines,
  `list_filter` and `search_fields`, on the poll app: this issue's admin, step by step.
- [Django: Many-to-one relationships](https://docs.djangoproject.com/en/6.1/topics/db/examples/many_to_one/):
  every common query on a foreign key, with its output.
- [Django: `ForeignKey`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#foreignkey):
  every `on_delete` choice (`CASCADE`, `PROTECT`, `SET_NULL`…) and `related_name`.
- [Django: `DecimalField`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#decimalfield)
  (`max_digits`, `decimal_places`).
- [Django: Validators](https://docs.djangoproject.com/en/6.1/ref/validators/): what
  `MinValueValidator` and its friends check, and when they run.
- [Django: Related objects](https://docs.djangoproject.com/en/6.1/topics/db/queries/#related-objects):
  `dish.category` one way, `category.dishes` the other.
- [Django: `InlineModelAdmin` objects](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#inlinemodeladmin-objects)
  (`TabularInline`, `fields`, `extra`).
- [Django: Understanding the ManagementForm](https://docs.djangoproject.com/en/6.1/topics/forms/formsets/#understanding-the-managementform):
  the hidden fields step 6 is about, and why Django refuses a form without them.
- [Django: `list_select_related`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.list_select_related):
  one query for the whole list instead of one per row.
- [Python: Floating-point arithmetic, issues and limitations](https://docs.python.org/3/tutorial/floatingpoint.html):
  why 0.1 + 0.2 isn't 0.3, in plain words.
