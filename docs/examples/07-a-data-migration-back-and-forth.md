# 07. A data migration, back and forth: the 14 allergens

Issue 010's migration `0008_eu_allergens` adds 14 rows. You take it back and run it again, and
watch the rows and a dish that used one. Then, in a scratch copy, you see Django refuse to go back
without a backwards function, and find out why the migration asks `apps.get_model()` for its model.

Do it after issue 010 is done and committed. Steps 4 and 5 happen in a scratch copy: your real
project is never touched. Takes 20 minutes. Undo every change at the end.

## Setup

Start from an empty database: `rm -rf var/`, then `uv run python manage.py migrate` (this
deletes your superuser too; README.md, "Start over"). Among its last lines:
`Applying menu.0008_eu_allergens... OK`. Below its list of 14 names, `EU_ALLERGENS`, the file
`menu/migrations/0008_eu_allergens.py` has:

```python
def add_allergens(apps, schema_editor):
    # The model as it was at this migration, not the one in models.py today.
    Allergen = apps.get_model("menu", "Allergen")
    for name in EU_ALLERGENS:
        Allergen.objects.create(name=name)


def remove_allergens(apps, schema_editor):
    Allergen = apps.get_model("menu", "Allergen")
    Allergen.objects.filter(name__in=EU_ALLERGENS).delete()
```

Its `operations` list holds one step: `migrations.RunPython(add_allergens, remove_allergens)`.
The output below is from a real run.

## Steps

### 1. The 14 rows, and a dish that uses one

In `uv run python manage.py shell`:

```pycon
>>> from menu.models import Allergen, Category, Dish
>>> Allergen.objects.count()
14
>>> Allergen.objects.all()[:3]
<QuerySet [<Allergen: Celery>, <Allergen: Cereals containing gluten>, <Allergen: Crustaceans>]>
>>> milk = Allergen.objects.get(name="Milk")
>>> milk.id
7
>>> pizzas = Category.objects.create(name="Pizzas")
>>> margherita = Dish.objects.create(category=pizzas, name="Margherita", price="8.50")
>>> margherita.allergens.add(milk)
>>> margherita.allergens.all()
<QuerySet [<Allergen: Milk>]>
```

### 2. Back to 0007

Leave the shell (`exit()`) and run `uv run python manage.py migrate menu 0007`:

```text
Operations to perform:
  Target specific migration: 0007_allergens, from menu
Running migrations:
  Rendering model states... DONE
  Unapplying menu.0008_eu_allergens... OK
```

"Unapplying" ran `remove_allergens`; `showmigrations menu` ends with `[ ] 0008_eu_allergens`. Shell:

```pycon
>>> from menu.models import Allergen, Dish
>>> Allergen.objects.count()
0
>>> Dish.objects.get(name="Margherita").allergens.all()
<QuerySet []>
```

The table still exists (0007 made it), but it is empty, and Margherita lost its milk.

### 3. Forward again

Run `uv run python manage.py migrate menu` (`Applying menu.0008_eu_allergens... OK`), and look:

```pycon
>>> from menu.models import Allergen, Dish
>>> Allergen.objects.count()
14
>>> Allergen.objects.get(name="Milk").id
21
>>> Dish.objects.get(name="Margherita").allergens.all()
<QuerySet []>
```

Fourteen allergens, but **new** rows: Milk is 21 now, not 7, and nothing links the Margherita to
it. Fine for trying out a migration on your laptop; on a real restaurant's database it loses data.

### 4. In a scratch copy: no way back

```sh
cd ..
git clone menuflix menuflix-scratch       # use your project folder's name
cd menuflix-scratch
cp ../menuflix/.env .
uv run python manage.py migrate
```

In the copy's `menu/migrations/0008_eu_allergens.py`, give `RunPython` only the forward
function, `migrations.RunPython(add_allergens),`, and run
`uv run python manage.py migrate menu 0007`:

```text
...
  Unapplying menu.0008_eu_allergens...Traceback (most recent call last):
  ...
django.db.migrations.exceptions.IrreversibleError: Operation <RunPython <function add_allergens at 0x1095fada0>> in menu.0008_eu_allergens is not reversible
```

Django can't guess how to undo Python code, so it stops before changing anything:
`showmigrations menu` still says `[X] 0008_eu_allergens`. Put the line back with
`git restore menu/migrations/0008_eu_allergens.py`.

### 5. In the scratch copy: why `apps.get_model()`?

In `add_allergens`, replace the comment and the `apps.get_model(...)` line with an import of
today's model, `from menu.models import Allergen`. Then play a later issue: in `menu/models.py`,
give `Allergen` a new field below `name`, `icon = models.CharField(max_length=10, blank=True)`,
and run `makemigrations` (it writes `menu/migrations/0009_allergen_icon.py`). Now build a
database from zero, as anyone who clones your fork would (you too, on another laptop):
`rm -rf var/`, then `uv run python manage.py migrate`.

```text
...
  Applying menu.0007_allergens... OK
  Applying menu.0008_eu_allergens...Traceback (most recent call last):
...
sqlite3.OperationalError: table menu_allergen has no column named icon
...
django.db.transaction.TransactionManagementError: An error occurred in the current transaction. You can't execute queries until the end of the 'atomic' block.
```

Read the first error; the last one is only a consequence. At 0008 the table has no `icon` column
(0009 adds it later), but today's `Allergen` has one, so `create()` tries to fill it. The test
database is built from zero too, so `uv run pytest -q` breaks as well: `28 passed, 70 errors`.
Put the `apps.get_model()` version back with `git restore`, keep `icon`, and build the database
again: `Applying menu.0008_eu_allergens... OK`, then `Applying menu.0009_allergen_icon... OK`.

### 6. Undo

Delete the scratch copy: `cd ..`, then `rm -rf menuflix-scratch`. Your real project's code never
changed, and its database is back at 0008 with 14 allergens; only the Margherita lost its milk.

## What just happened

- **A data migration changes rows, not tables.** `RunPython(forwards, backwards)` runs the first
  function on `migrate`, and the second when you migrate back past it.
- **Back and forth is not a round trip.** The rows came back as new rows with new ids, and the
  links from dishes to the old rows were deleted with them.
- **No backwards function, no way back**: `IrreversibleError`, before anything changes. If there
  is really nothing to undo, say so with `migrations.RunPython.noop` (Try this 1).
- **`apps.get_model()` gives the model as it was at that migration**, with only the fields that
  existed then. `from menu.models import Allergen` gives today's model: it works on your
  database today, and breaks every new database later.

## Try this

1. In the scratch copy, use `migrations.RunPython(add_allergens, migrations.RunPython.noop)`.
   `migrate menu 0007` now works (`Unapplying menu.0008_eu_allergens... OK`), and the shell
   still counts 14 allergens. Then `migrate menu` fails; in its traceback, look for
   `django.db.utils.IntegrityError: UNIQUE constraint failed: menu_allergen.name`. Why?
2. `uv run python manage.py sqlmigrate menu 0007` shows a table you never wrote a model for:
   `CREATE TABLE "menu_dish_allergens"`, with a `dish_id` and an `allergen_id`. That is where
   "Margherita contains milk" lives, and why step 2 emptied it.

## Belongs to

- [Issue 010](../../issues/010-allergens.md): the `Allergen` model and the data migration.
- [Models, migrations and QuerySets](../learn/models-migrations-and-querysets.md), "Data
  migrations" and "ManyToMany and its hidden join table".
- [Django: Data migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/#data-migrations)
  and [reversing migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/#reversing-migrations).
- [Django: `RunPython`](https://docs.djangoproject.com/en/6.1/ref/migration-operations/#runpython).
