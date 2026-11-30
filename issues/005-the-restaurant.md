# The restaurant's details

Status: todo · Opened: 2026-11-30 · Milestone: M1 · Depends on: 004

## Why

The menu page needs more than dishes. At the top, guests read the restaurant's name and its
tagline ("Wood-fired pizza since 1987"); at the bottom, its address, phone number and opening
hours (SPEC.md §6). These belong to the restaurant, not to a dish or a category, and the staff
must be able to change them: a new phone number shouldn't need a programmer.

Menuflix serves one restaurant (SPEC.md §2 #1), so its details are one row in one table, edited
in the admin. But the admin is made for lists: left alone, it happily adds a second restaurant,
or deletes the only one. This issue teaches it to allow exactly one.

## What you'll build

- A `Restaurant` model: name, tagline, address, phone and opening hours, and its migration.
- A "Restaurants" page in the admin that allows exactly one restaurant: no "Add" once it exists,
  and no "Delete", ever.
- A `make_restaurant` fixture and `tests/menu/test_restaurant.py`.

Not in this issue: showing the details on the menu page (006), and the QR code (011).

## Before you start

Read:
- SPEC.md §2 #1 and #2, §5 (`Restaurant`), §6 (what the menu page shows).
- CONTRIBUTING.md: Models (a `__str__` always, `Meta.ordering` for a model shown as a list),
  Admin, Tests.
- `docs/learn/the-django-admin.md`: permissions, and how a `ModelAdmin` can change them.
- `docs/learn/models-migrations-and-querysets.md`: `blank=True`, `first()` and `exists()`.
- [Django: `ModelAdmin.has_add_permission()`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.has_add_permission),
  and its neighbours on that page: `has_view_permission()`, `has_change_permission()` and
  `has_delete_permission()`.

What you use from earlier issues: the `menu` app, `menu/admin.py` and the `make_*` fixture
pattern in `tests/conftest.py` (002), which now also hold the dishes and photos of 003 and 004;
you only add to them.

Words you'll meet:
- **Permission**: in the admin, whether a user may view, add, change or delete the objects of a
  model. A superuser may do everything, unless the model's `ModelAdmin` says otherwise.
- **Override**: writing, in your class, a method the parent class (here `admin.ModelAdmin`)
  already has. Yours runs instead of the parent's.
- **`has_add_permission` and `has_delete_permission`**: the methods the admin calls to ask "may
  this user add one?" and "may this user delete this one?". Override them, and you give the
  answer.
- **403 Forbidden**: the HTTP status code for "I understood you, but you may not do this".

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 005-the-restaurant
```

## Steps

### 1. The `Restaurant` model

Add this class at the bottom of `menu/models.py`, below the last class in the file:

```python
class Restaurant(models.Model):
    name = models.CharField(max_length=100)
    tagline = models.CharField(
        max_length=150,
        blank=True,
        help_text="For example: Wood-fired pizza since 1987.",
    )
    address = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    opening_hours = models.TextField(
        blank=True, help_text="As guests should read it, one line per day."
    )

    def __str__(self) -> str:
        return self.name
```

Why each piece is there:

- **`name`**: up to 100 characters, and the only field the staff must fill in. The menu page
  uses it as its heading.
- **`tagline`**: one short line under the name. `blank=True` makes it optional, as it does for
  every field below.
- **`address`** and **`phone`**: short texts. A phone number is a `CharField`, not a number:
  "+39 051 123 4567" has a plus and spaces, and a number field would drop a leading 0.
- **`opening_hours = models.TextField(...)`**: a long text, because the staff write it on several
  lines, one per day, exactly as guests should read them. Issue 006 keeps the line breaks.
- **`help_text`**: an example under the field, so the staff know what to write.
- **`__str__`**: the restaurant shows its name.
- **No `class Meta`, so no `ordering`.** CONTRIBUTING.md asks for `Meta.ordering` on a model that
  is shown as a list, so that the list always comes in the same order. There is only one
  restaurant: nothing to put in order. When 006 needs it, it asks for
  `Restaurant.objects.first()`, and `first()` sorts by `id` by itself when the model has no
  ordering, so it always gives the same row. The plural Django makes up, "restaurants", is
  right too, so there is no `verbose_name_plural` either.

- [ ] `menu/models.py` has the `Restaurant` model.

### 2. Make the migration and run it

```sh
uv run python manage.py makemigrations menu
```

```text
Migrations for 'menu':
  menu/migrations/0004_restaurant.py
    + Create model Restaurant
```

It is number 0004 because 0001 to 0003 came before it (002, 003, 004). Open the file: one
`CreateModel` with your five fields, plus the `id` Django adds.

```sh
uv run python manage.py migrate
```

```text
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, menu, sessions
Running migrations:
  Applying menu.0004_restaurant... OK
```

- [ ] The restaurant's migration exists, and `migrate` applied it.

### 3. One restaurant in the admin

Open `menu/admin.py`. Add `from django.http import HttpRequest` to the imports, and `Restaurant`
to the `from menu.models import ...` line. After 004, the imports read:

```python
from django.contrib import admin
from django.http import HttpRequest
from django.utils.html import format_html

from menu.models import Category, Dish, Restaurant
```

Then add at the bottom of the file:

```python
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

- **`list_display`**: the name, address and phone on the list page.
- **`has_add_permission`**: the admin calls it before it shows an "Add" button, and again before
  it shows or saves the add form. `Restaurant.objects.exists()` asks the database "is there at
  least one row?" and gets `True` or `False` back, without loading any restaurant. So: no
  restaurant yet, the answer is `True` and you may add one; once one exists, it is `False`, the
  "Add" buttons disappear and the add page answers 403.
- **`has_delete_permission`**: always `False`. No red "Delete" button on the restaurant's page,
  no "Delete selected restaurants" action on the list, and the delete page answers 403. The
  menu page needs the restaurant, so nobody may delete it.
- **`obj`** is the restaurant the admin is asking about, or `None` when it asks in general (for
  the list page). We say no either way, but the method must still accept `obj`, because the
  admin passes it. `Restaurant | None` is the type hint for "a `Restaurant` or `None`".
- **`request`** is the request being answered: who is asking, for which page. We don't need it,
  but the admin always passes it, so the method must accept it.
- **These answers apply to everyone, superusers included.** Normally the admin answers these
  questions from the user's permissions, and a superuser has them all. Your methods replace
  that answer.
- **Changing stays allowed.** Fixing the phone number is exactly what the staff should do, so
  `has_change_permission` stays as Django made it.

- [ ] `RestaurantAdmin` is in `menu/admin.py`.

### 4. Try it in the admin

```sh
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000/admin/>. The Menu section has "Restaurants", with an "Add" link.

1. Click **Add** and fill in, for example:
   - Name: `Da Mario`
   - Tagline: `Wood-fired pizza since 1987`
   - Address: `Via Roma 12, Bologna`
   - Phone: `+39 051 123 4567`
   - Opening hours, on three lines:

     ```text
     Monday: closed
     Tuesday to Friday: 12:00-15:00, 19:00-23:00
     Saturday and Sunday: 12:00-23:00
     ```

   Press **Save**.
2. Back on the list, which says "1 restaurant", look for an "Add restaurant" button: there is
   none, and no "Add" next to "Restaurants" on the admin's home page or in the sidebar. There
   are no checkboxes and no action menu either: the only action, "Delete selected restaurants",
   is not allowed, so the admin leaves them out. Compare with the Dishes list.
3. Open "Da Mario", change the phone number and **Save**: changing works. There is no red
   **Delete** button at the bottom; a category's page has one.
4. Type <http://127.0.0.1:8000/admin/menu/restaurant/add/> into the address bar. The page says
   "403 Forbidden". Hiding the button is not the whole job: the page itself refuses too.

- [ ] You added the restaurant, and the admin offered no way to add a second one or delete it.
- [ ] The add page answers "403 Forbidden".

### 5. In the shell

```sh
uv run python manage.py shell
```

```pycon
>>> from menu.models import Restaurant
>>> restaurant = Restaurant.objects.first()
>>> restaurant
<Restaurant: Da Mario>
>>> restaurant.tagline
'Wood-fired pizza since 1987'
>>> print(restaurant.opening_hours)
Monday: closed
Tuesday to Friday: 12:00-15:00, 19:00-23:00
Saturday and Sunday: 12:00-23:00
>>> Restaurant.objects.count()
1
```

- **`Restaurant.objects.first()`** gives the first row, or `None` when the table is empty. This
  is exactly how the menu page (006) will find the restaurant.
- **`opening_hours` is one text with line breaks in it.** `print()` shows them; issue 006 shows
  them on the page, line by line.

- [ ] You found your restaurant with `first()`.

### 6. A fixture to make the restaurant

Open `tests/conftest.py`. Add `Restaurant` to the `from menu.models import ...` line; after 004
it reads:

```python
from menu.models import Category, Dish, Restaurant
```

Then add at the bottom of the file:

```python
@pytest.fixture
def make_restaurant(db: None) -> Callable[..., Restaurant]:
    """Make the restaurant: `make_restaurant(name="Da Mario")`."""

    def make(**fields: Any) -> Restaurant:
        fields.setdefault("name", "Trattoria Test")
        return Restaurant.objects.create(**fields)

    return make
```

- **The same pattern as `make_category`** (002): `db` for the test database, a default for the
  one required field, anything else passed in by name.
- **One fixed default name is enough**: a test only ever needs one restaurant.
- **It can make a second restaurant if you ask it twice.** The one-restaurant rule lives in the
  admin, not in the model (Watch out).

- [ ] `tests/conftest.py` has `make_restaurant`.

### 7. Tests

Create `tests/menu/test_restaurant.py`:

```python
from collections.abc import Callable

import pytest
from django.test import Client

from menu.models import Restaurant

pytestmark = pytest.mark.django_db


def test_the_restaurant_shows_its_name(
    make_restaurant: Callable[..., Restaurant],
) -> None:
    restaurant = make_restaurant(name="Da Mario")

    assert str(restaurant) == "Da Mario"


def test_the_admin_adds_the_first_restaurant(admin_client: Client) -> None:
    response = admin_client.post(
        "/admin/menu/restaurant/add/",
        {"name": "Da Mario", "opening_hours": "Mon-Fri 12:00-15:00"},
    )

    assert response.status_code == 302
    assert Restaurant.objects.get().name == "Da Mario"


def test_there_is_no_second_restaurant(
    admin_client: Client, make_restaurant: Callable[..., Restaurant]
) -> None:
    make_restaurant()

    list_page = admin_client.get("/admin/menu/restaurant/")
    add_page = admin_client.get("/admin/menu/restaurant/add/")

    assert b"/admin/menu/restaurant/add/" not in list_page.content
    assert add_page.status_code == 403


def test_the_restaurant_cannot_be_deleted(
    admin_client: Client, make_restaurant: Callable[..., Restaurant]
) -> None:
    restaurant = make_restaurant()

    response = admin_client.get(f"/admin/menu/restaurant/{restaurant.pk}/delete/")

    assert response.status_code == 403
    assert Restaurant.objects.exists()
```

Run them:

```sh
uv run pytest tests/menu/test_restaurant.py -v
```

```text
tests/menu/test_restaurant.py::test_the_restaurant_shows_its_name PASSED [ 25%]
tests/menu/test_restaurant.py::test_the_admin_adds_the_first_restaurant PASSED [ 50%]
tests/menu/test_restaurant.py::test_there_is_no_second_restaurant PASSED [ 75%]
tests/menu/test_restaurant.py::test_the_restaurant_cannot_be_deleted PASSED [100%]
```

What the tests prove:

- **`test_the_admin_adds_the_first_restaurant`**: in an empty database, `has_add_permission`
  says yes. The test sends only a name and opening hours: the other fields are optional
  (`blank=True`), so the form accepts them missing. This page has no inline, so there is no
  management form to send (compare 003, step 6).
- **`test_there_is_no_second_restaurant`**: with one restaurant, the list page holds no link to
  the add page anywhere, button or sidebar, *and* the add page itself answers 403. It checks
  both, because hiding a button doesn't stop someone who types the address.
- **`test_the_restaurant_cannot_be_deleted`**: the delete page answers 403, and the restaurant is
  still in the database afterwards.
- **The skeleton's smoke test grows by itself**: `tests/test_smoke.py` now opens the
  Restaurants list page too.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] `Restaurant` has a name, and an optional tagline, address, phone and opening hours; it
      shows its name (test).
- [ ] The admin adds the first restaurant (test) and refuses a second one: no "Add" link, and
      403 on the add page (test).
- [ ] Nobody can delete the restaurant in the admin (test), but the staff can change it.
- [ ] `make_restaurant` is in `tests/conftest.py`.
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 005-the-restaurant    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add the Restaurant model and its migration`
2. `Allow one restaurant in the admin`
3. `Test the restaurant`
4. `Close 005 in the issue`

Commit the migration together with the model, as in 002. Open a pull request in your fork
(base: your fork's `main`, not the original repository) titled "The restaurant's details", with
a screenshot of the Restaurants list page with no "Add restaurant" button. `docs/workflow/git.md`
has every step.

## Watch out

- **The one-restaurant rule lives in the admin only.** `Restaurant.objects.create(name="Second")`
  in the shell makes a second row, and nothing complains. The menu page will show `first()`, the
  one with the lowest `id`. Made one by mistake? Delete it in the shell:
  `Restaurant.objects.get(name="Second").delete()`.
- **You can't delete the restaurant in the admin either, even as a superuser.** That is what
  `return False` means. To start again, use the shell, or "Start over with an empty database" in
  `README.md`.
- **`has_delete_permission` must accept `obj`.** Leave it out, and the restaurant's page and
  its delete page crash with
  `TypeError: RestaurantAdmin.has_delete_permission() takes 2 positional arguments but 3 were
  given`.
- **An empty optional text is `""`, not `None`.** `blank=True` on a text field stores the empty
  text. Test it with `if restaurant.tagline:`, which is false for `""`; the menu page's template
  does the same in 006.

## Worked example

No worked example belongs to this issue. If you skipped
[03, a migration up close](../docs/examples/03-a-migration-up-close.md) in 003, try it after
step 2: `showmigrations menu` now ends with `[X] 0004_restaurant`, and
`sqlmigrate` shows the `menu_restaurant` table.

## Further reading

- [Django: `ModelAdmin.has_add_permission()`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.has_add_permission):
  when the admin asks, and what it does with the answer.
- [Django: `ModelAdmin.has_delete_permission()`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.has_delete_permission):
  the `obj` argument, and when it is `None`.
- [Django: Admin actions](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/actions/):
  where "Delete selected …" comes from, and how an action can require a permission, such as
  `"delete"`.
- [Django: Permissions and authorization](https://docs.djangoproject.com/en/6.1/topics/auth/default/#permissions-and-authorization):
  the view, add, change and delete permissions Django makes for every model.
- [Django: `QuerySet.first()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#first):
  "If the QuerySet has no ordering defined … ordered by the primary key."
- [Django: `QuerySet.exists()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#exists):
  the cheapest way to ask "is there any?".
- [Django: `Field.null`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#null) and
  [`Field.blank`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#blank): why optional
  text fields use `blank=True` and store `""`.
- [MDN: 403 Forbidden](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/403):
  the status code the add and delete pages answer with.
