# Categories in the admin: your first app and model

Status: todo · Opened: 2026-11-30 · Milestone: M1 · Depends on: — · Blocks: every other issue

## Why

A menu is split into parts: Starters, Pizzas, Desserts, Drinks. Before there can be a single
dish, the restaurant needs those **categories**, in the order guests read them (SPEC.md §5).

This is also your first real Django code. You will do, on a small scale, what every later issue
does again: create a model, turn it into a database table with a migration, manage it in the
Django admin, and prove it works with tests. Go slowly here; the next issues get faster.

## What you'll build

- A Django app called `menu`: the home of every model, view and template in this project.
- A `Category` model with a `name` and a `position`, ordered by position.
- A "Categories" page in the Django admin, where the staff add, rename and reorder categories.
- The first test file, `tests/menu/test_categories.py`, and a `make_category` fixture that later
  tests reuse.

Not in this issue: dishes (003), and the public menu page (006). Guests see nothing new yet.

## Before you start

You have done the setup in `README.md`: `uv sync`, `.env`, `migrate`, `createsuperuser`, and you
can open <http://127.0.0.1:8000/admin/> and log in.

Read:
- SPEC.md §1, §2, §5 (`Category`).
- CONTRIBUTING.md: Models, Admin, Tests.
- `docs/learn/models-migrations-and-querysets.md`: what a model, a migration and a QuerySet are.
- [Django tutorial, part 2](https://docs.djangoproject.com/en/6.1/intro/tutorial02/), from
  "Creating models" to the end. This issue follows the same steps with a different model; read
  it first and it will all look familiar.

Words you'll meet:
- **Project and app**: the *project* is the whole site (`config/` holds its settings). An *app*
  is one part of it, a folder with its own models, views and templates. We have one app,
  `menu`.
- **Model**: a Python class that describes one kind of thing we store. Django makes one
  database table per model, one column per field.
- **Migration**: a Python file that tells the database how to change: "create the table
  `menu_category`". Django writes it for you from your model.
- **Admin**: the staff website Django builds for you at `/admin/`, from your models.
- **Fixture** (in pytest): a helper a test asks for by naming it as an argument.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 002-categories-in-the-admin
```

## Steps

### 1. Create the `menu` app

In the project folder (where `manage.py` is):

```sh
uv run python manage.py startapp menu
```

Django creates a folder:

```text
menu/
    __init__.py
    admin.py
    apps.py
    migrations/
        __init__.py
    models.py
    tests.py
    views.py
```

Delete two of these files:

```sh
rm menu/tests.py menu/views.py
```

- **`menu/tests.py`**: our tests live in the `tests/` folder at the top of the project, next to
  the skeleton's tests (CONTRIBUTING.md, Tests).
- **`menu/views.py`**: it only holds an unused `import`, and ruff refuses unused imports. Issue
  006 writes the file again, with a real view in it.

- [ ] The `menu/` folder exists, without `tests.py` and `views.py`.

### 2. Tell the project about the app

A new app does nothing until the project lists it. Open `config/settings.py` and add `"menu"` to
`INSTALLED_APPS`, below the comment that is waiting for it:

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Our apps go below this line (issue 002 adds the first one).
    "menu",
]
```

Django now looks in `menu/` for models, admin pages, templates and migrations.

- [ ] `"menu"` is in `INSTALLED_APPS`.

### 3. The `Category` model

Replace everything in `menu/models.py` with:

```python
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
```

Why each piece is there:

- **`class Category(models.Model)`**: every model inherits from `models.Model`. That gives it
  `Category.objects` (to ask the database for categories), `save()`, `delete()` and much more.
- **`name = models.CharField(max_length=50, unique=True)`**: a short text, at most 50
  characters. `unique=True` means the database refuses two categories called "Pizzas".
- **`position`**: a whole number, 0 or more, used to put the categories in the right order.
  Starters 1, Pizzas 2, Desserts 3. `default=0` fills it in when nobody types a number.
  `help_text` appears under the field in the admin form.
- **`class Meta`** holds options about the model as a whole, not about one field:
  - `ordering = ["position", "name"]`: whenever you ask for categories, they come sorted by
    position, and by name when two have the same position. You never have to remember to sort.
  - `verbose_name_plural = "categories"`: Django would write "Categorys" in the admin.
- **`__str__`**: how a category shows itself as text, in the admin and in the shell. Without it
  you would see "Category object (1)". The `-> str` says it returns a string (a type hint,
  CONTRIBUTING.md).
- **Where is the `id`?** Django adds an `id` field to every model by itself: 1, 2, 3… It is also
  called `pk`, for "primary key".

- [ ] `menu/models.py` has the `Category` model.

### 4. Make the migration and run it

The model is only Python so far; the database doesn't have a table for it. Ask Django to write
a migration:

```sh
uv run python manage.py makemigrations menu
```

```text
Migrations for 'menu':
  menu/migrations/0001_initial.py
    + Create model Category
```

Open `menu/migrations/0001_initial.py` and read it. It describes the table: an `id`, a `name`
and a `position`, and the `Meta` options. You never edit this file by hand; it goes into git
with the model.

Your file probably writes strings in single quotes (`'menu'`), where the migrations shown in
these issues use double quotes (`"menu"`). Both mean the same in Python. Django only switches
to double quotes when a code formatter called *black* is installed on the computer, and you
don't need it: ruff leaves migration files alone.

Curious what Django will ask the database to do? This prints the SQL without running it:

```sh
uv run python manage.py sqlmigrate menu 0001
```

```text
BEGIN;
--
-- Create model Category
--
CREATE TABLE "menu_category" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(50) NOT NULL UNIQUE, "position" smallint unsigned NOT NULL CHECK ("position" >= 0));
COMMIT;
```

Now run it, so the table exists in your database (`var/db.sqlite3`):

```sh
uv run python manage.py migrate
```

```text
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, menu, sessions
Running migrations:
  Applying menu.0001_initial... OK
```

- **`makemigrations`** compares your models with the migrations that exist, and writes a new
  migration for the difference. **`migrate`** runs the migrations your database hasn't run yet.
  Two steps, every time you change a model.
- **The table is called `menu_category`**: the app name, then the model name.

- [ ] `menu/migrations/0001_initial.py` exists, and `migrate` applied it.

### 5. Play with it in the shell

Like "Playing with the API" in the Django tutorial: a Python prompt with Django loaded.

```sh
uv run python manage.py shell
```

The shell starts by saying how many objects it imported for you: Django 6 imports your models
by itself. The `import` line below does no harm, and it is what you would write in a normal
Python file. Type the lines after `>>>`; the other lines are what Python answers:

```pycon
>>> from menu.models import Category
>>> Category.objects.all()
<QuerySet []>
>>> Category.objects.create(name="Desserts", position=3)
<Category: Desserts>
>>> Category.objects.create(name="Starters", position=1)
<Category: Starters>
>>> Category.objects.create(name="Pizzas", position=2)
<Category: Pizzas>
>>> Category.objects.all()
<QuerySet [<Category: Starters>, <Category: Pizzas>, <Category: Desserts>]>
>>> pizzas = Category.objects.get(name="Pizzas")
>>> pizzas.id, pizzas.position
(3, 2)
>>> pizzas.position = 5
>>> pizzas.save()
>>> Category.objects.all()
<QuerySet [<Category: Starters>, <Category: Desserts>, <Category: Pizzas>]>
>>> Category.objects.create(name="Pizzas")
Traceback (most recent call last):
  ...
django.db.utils.IntegrityError: UNIQUE constraint failed: menu_category.name
```

- **They come back in order** although you created them in another one: that is
  `Meta.ordering`. Change a position, `save()`, and the order changes.
- **`<Category: Starters>`** is your `__str__` at work.
- **The `IntegrityError`** is the database refusing a second "Pizzas" (`unique=True`).

Leave the shell with `exit()` (or `Ctrl+D`). The categories you made stay in your database;
you'll see them in the admin in a minute.

- [ ] You created, listed and changed categories in the shell.

### 6. The categories in the admin

`menu/admin.py` decides which models the admin shows, and how. Replace everything in it with:

```python
from django.contrib import admin

from menu.models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "position"]
    list_editable = ["position"]
```

- **`@admin.register(Category)`** puts the model in the admin. Without it the admin doesn't
  know the model exists.
- **`list_display`**: the columns of the list page. Without it you would only see one column
  with the `__str__` of each category.
- **`list_editable = ["position"]`**: the position becomes a box you can type in, right on the
  list page, with one Save button for every row. Reordering the menu takes seconds.
- **Lists in square brackets**, as in the Django tutorial (CONTRIBUTING.md, Admin).

Start the server and look:

```sh
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000/admin/>. A "Menu" section has appeared with "Categories". Open it:
the three categories from the shell are there, in order. Try:

1. **Add** a category "Drinks" with position 4.
2. Change the positions in the list, press **Save**, and watch the order change.
3. Add another "Drinks". The admin refuses, with a message under the name field. That is
   `unique=True` again, this time checked by the form before it reaches the database.
4. Delete "Drinks": tick it, choose "Delete selected categories" in the action menu, press Run,
   confirm.

- [ ] The admin lists the categories, with an editable position.
- [ ] You added, reordered and deleted categories in the admin.

### 7. A fixture to make categories in tests

Tests need categories too, and later issues need them in almost every test. Instead of writing
`Category.objects.create(...)` again and again, we write one **factory fixture**.

Open `tests/conftest.py`, keep its docstring at the top, leave one empty line after it, and
add below it:

```python
from collections.abc import Callable
from typing import Any

import pytest

from menu.models import Category


@pytest.fixture
def make_category(db: None) -> Callable[..., Category]:
    """Make a category: `make_category()`, or `make_category(name="Pizzas")`."""

    def make(**fields: Any) -> Category:
        fields.setdefault("name", f"Category {Category.objects.count() + 1}")
        return Category.objects.create(**fields)

    return make
```

How it works:

- **A test asks for `make_category`** by naming it as an argument. pytest finds the fixture
  in `conftest.py` by itself and passes in the function `make`.
- **`make(**fields)`** takes any field you give it, by name: `make_category(name="Pizzas",
  position=2)`. `**fields` collects them into a dictionary, `{"name": "Pizzas", "position": 2}`.
- **`setdefault("name", ...)`** fills in a name when you don't give one: "Category 1",
  "Category 2"… They differ, so `unique=True` is never in the way.
- **`db: None`** asks pytest-django for the test database. Every test runs in a fresh, empty
  database that is thrown away afterwards; your `var/db.sqlite3` is never touched.
- **`Callable[..., Category]`** is the type hint for "a function that returns a `Category`".

- [ ] `tests/conftest.py` has `make_category`.

### 8. Tests

Create an empty file `tests/menu/__init__.py` (it tells Python that `tests/menu/` is a package,
like the other test folders), then `tests/menu/test_categories.py`:

```python
from collections.abc import Callable

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from menu.models import Category

pytestmark = pytest.mark.django_db


def test_a_category_shows_its_name(make_category: Callable[..., Category]) -> None:
    category = make_category(name="Pizzas")

    assert str(category) == "Pizzas"


def test_categories_come_by_position_then_name(
    make_category: Callable[..., Category],
) -> None:
    make_category(name="Desserts", position=3)
    make_category(name="Starters", position=1)
    make_category(name="Pizzas", position=2)
    make_category(name="Pasta", position=2)

    names = [category.name for category in Category.objects.all()]

    assert names == ["Starters", "Pasta", "Pizzas", "Desserts"]


def test_two_categories_cannot_have_the_same_name(
    make_category: Callable[..., Category],
) -> None:
    make_category(name="Pizzas")

    with pytest.raises(ValidationError):
        Category(name="Pizzas").full_clean()


def test_the_admin_lists_the_categories(
    admin_client: Client, make_category: Callable[..., Category]
) -> None:
    make_category(name="Pizzas")
    make_category(name="Desserts")

    response = admin_client.get("/admin/menu/category/")

    assert response.status_code == 200
    assert b"Pizzas" in response.content
    assert b"Desserts" in response.content


def test_the_admin_adds_a_category(admin_client: Client) -> None:
    response = admin_client.post(
        "/admin/menu/category/add/", {"name": "Drinks", "position": 4}
    )

    assert response.status_code == 302
    assert Category.objects.get().name == "Drinks"
```

Run them:

```sh
uv run pytest tests/menu/test_categories.py -v
```

```text
tests/menu/test_categories.py::test_a_category_shows_its_name PASSED
tests/menu/test_categories.py::test_categories_come_by_position_then_name PASSED
tests/menu/test_categories.py::test_two_categories_cannot_have_the_same_name PASSED
tests/menu/test_categories.py::test_the_admin_lists_the_categories PASSED
tests/menu/test_categories.py::test_the_admin_adds_a_category PASSED
```

What the tests do:

- **`pytestmark = pytest.mark.django_db`** lets every test in the file use the database.
- **Arrange, act, assert**: each test makes what it needs, does one thing, then checks the
  result, with a blank line between the three parts (CONTRIBUTING.md, Tests).
- **"Pasta" before "Pizzas"**: both have position 2, so the name decides. That is the second
  half of `ordering = ["position", "name"]`.
- **`full_clean()`** runs every check of the model (lengths, `unique`, validators) and raises
  `ValidationError` if one fails. It is what the admin form runs before it saves.
- **`admin_client`** is a pytest-django fixture: a browser that is already logged in as a
  superuser. `get` and `post` visit a page like you did by hand in step 6.
- **`status_code == 302`** is a redirect: after a successful save the admin sends you back to
  the list. A form with an error answers 200 and shows the form again.
- **The skeleton's tests grow too**: `tests/test_smoke.py` opens every list page in the admin,
  and now that includes Categories. `tests/test_migrations.py` fails if you change a model and
  forget `makemigrations`.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] The `menu` app exists and is in `INSTALLED_APPS`.
- [ ] `Category` has a unique name and a position, and categories come by position, then name
      (test).
- [ ] The admin lists, adds and reorders categories (test).
- [ ] `make_category` is in `tests/conftest.py`.
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 002-categories-in-the-admin    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add the menu app`
2. `Add the Category model and its migration`
3. `Show categories in the admin`
4. `Test categories`
5. `Close 002 in the issue`

Commit the migration file together with the model: one without the other breaks the project
for anyone who clones your fork, including you on another laptop. Open a pull request **in your
fork** (base: your fork's `main`, not the original repository) titled "Categories in the
admin", with a screenshot of the admin's category list. `docs/workflow/git.md` has every step.

## Watch out

- **Forgot `"menu"` in `INSTALLED_APPS`?** Then `makemigrations menu` says "No installed app
  with label 'menu'", and the admin shows no Menu section.
- **Changed the model, forgot `makemigrations`?** `tests/test_migrations.py` fails and tells
  you. Changed the model, forgot `migrate`? The admin says "no such table: menu_category".
- **Don't edit `0001_initial.py` by hand**, and don't delete it once it is merged into `main`:
  your database has already run it, and Django won't run it again to pick up your edit. To
  change the model later, change `models.py` and make a *new* migration (CONTRIBUTING.md,
  Models).
- **`ordering` lives in `Meta`**, not next to the fields. A field called `ordering` would be a
  new column in the table.
- **`list_display = ("name")` is not a list**: without a comma, the brackets do nothing and it
  is the string `"name"`. That is why we write lists with square brackets.
- **Your shell categories are in your database only.** Tests never see them (they use a fresh
  test database), and they are not in your fork on GitHub (`var/` is not in git).

## Worked example

- [01, the menu in the shell](../docs/examples/01-the-menu-in-the-shell.md): after issue 003,
  build a small menu by hand and ask the database questions about it. The shell part of step 5
  is its first half.
- [03, a migration up close](../docs/examples/03-a-migration-up-close.md): after step 4, forget
  `makemigrations` on purpose and watch who notices.

## Further reading

- [Django tutorial, part 1](https://docs.djangoproject.com/en/6.1/intro/tutorial01/): projects,
  apps and `runserver`, from scratch.
- [Django tutorial, part 2](https://docs.djangoproject.com/en/6.1/intro/tutorial02/): models,
  migrations, the shell and the admin: this issue's steps, on a small poll app.
- [Django: Models](https://docs.djangoproject.com/en/6.1/topics/db/models/): fields, `Meta`
  and methods, with examples.
- [Django: Model field reference](https://docs.djangoproject.com/en/6.1/ref/models/fields/)
  (`CharField`, `PositiveSmallIntegerField`, `unique`, `default`, `help_text`).
- [Django: Model `Meta` options](https://docs.djangoproject.com/en/6.1/ref/models/options/)
  (`ordering`, `verbose_name_plural`).
- [Django: Migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/): what
  `makemigrations` and `migrate` do, and why the migration file goes into git.
- [Django: The admin site](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/)
  (`ModelAdmin`, `list_display`, `list_editable`).
- [Django: Validating objects](https://docs.djangoproject.com/en/6.1/ref/models/instances/#validating-objects):
  what `full_clean()` checks, and why `save()` doesn't check it for you.
- [pytest: How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html): what a
  fixture is, and how a test asks for one.
- [pytest-django: helpers](https://pytest-django.readthedocs.io/en/latest/helpers.html)
  (`django_db`, `client`, `admin_client`).
