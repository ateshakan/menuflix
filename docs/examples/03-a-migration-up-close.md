# 03. A migration up close: forget makemigrations on purpose

You print the SQL of a migration, add a field to `Dish`, "forget" `makemigrations` and see who
notices. Then you make the migration, read it, apply it, and take it back.

Do it after issue 003 (`menu` has migrations 0001 and 0002). Steps 1 and 2 also work after issue
002, step 4: use `sqlmigrate menu 0001` then. Takes 15 minutes. Undo every change at the end.

## Setup

You need one dish in your database, so you can see what happens to an existing row: a
"Margherita" in "Pizzas", made in the admin or in the shell as in example 01. The output below
is from a real run on an empty database (`rm -rf var/`, then `migrate`) with only that dish.

## Steps

### 1. Which migrations ran?

`uv run python manage.py showmigrations` lists every migration of every app:

```text
admin
 [X] 0001_initial
...
menu
 [X] 0001_initial
 [X] 0002_dish
sessions
 [X] 0001_initial
```

Django's own apps have migrations too. `[X]` means "applied to this database". Django keeps that
list in a table of its own, `django_migrations`.

### 2. The SQL of one migration

`uv run python manage.py sqlmigrate menu 0002` prints the SQL without running it:

```text
BEGIN;
--
-- Create model Dish
--
CREATE TABLE "menu_dish" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(100) NOT NULL, "description" text NOT NULL, "price" decimal NOT NULL, "position" smallint unsigned NOT NULL CHECK ("position" >= 0), "category_id" bigint NOT NULL REFERENCES "menu_category" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE INDEX "menu_dish_category_id_16b2903d" ON "menu_dish" ("category_id");
COMMIT;
```

Each field is a column. The foreign key is a column called `category_id`, with an index so that
"the dishes of category 2" is quick to find. `on_delete=PROTECT` is not in the SQL: Django checks
it in Python before it deletes.

### 3. Add a field, and forget `makemigrations`

In `menu/models.py`, in `Dish`, below the `position` field, add a throwaway field:

```python
    spicy = models.BooleanField(default=False)
```

Run `uv run pytest tests/test_migrations.py`:

```text
...
>       call_command("makemigrations", "--check", "--dry-run")
...
E               SystemExit: 1
...
----------------------------- Captured stdout call -----------------------------
Migrations for 'menu':
  menu/migrations/0003_dish_spicy.py
    + Add field spicy to dish
=========================== short test summary info ============================
FAILED tests/test_migrations.py::test_models_and_migrations_agree - SystemExi...
```

The test asks `makemigrations` "would you write a migration?" (`--check`), without writing it
(`--dry-run`). The answer is yes, so it stops with `SystemExit: 1`, and "Captured stdout" names
the migration you forgot. No `0003` file exists yet.

### 4. Who else notices?

`uv run python manage.py migrate` runs nothing, and says why:

```text
...
  No migrations to apply.
  Your models in app(s): 'menu' have changes that are not yet reflected in a migration, and so won't be applied.
  Run 'manage.py makemigrations' to make new migrations, and then re-run 'manage.py migrate' to apply them.
```

In the shell, `Dish.objects.all()` ends with `OperationalError: no such column: menu_dish.spicy`:
the model asks for a column that the table doesn't have.

### 5. Make the migration and read it

`uv run python manage.py makemigrations` prints the three lines from the test's "Captured
stdout", and this time it writes the file. Open `menu/migrations/0003_dish_spicy.py`. Inside
`class Migration`:

```python
    dependencies = [
        ('menu', '0002_dish'),
    ]

    operations = [
        migrations.AddField(
            model_name='dish',
            name='spicy',
            field=models.BooleanField(default=False),
        ),
    ]
```

It comes after 0002 (`dependencies`) and does one thing: add this field to `dish`.
`uv run python manage.py sqlmigrate menu 0003` shows how SQLite does that:

```text
...
CREATE TABLE "new__menu_dish" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "spicy" bool NOT NULL, ...);
INSERT INTO "new__menu_dish" ("id", "name", "description", "price", "position", "category_id", "spicy") SELECT "id", "name", "description", "price", "position", "category_id", 0 FROM "menu_dish";
DROP TABLE "menu_dish";
ALTER TABLE "new__menu_dish" RENAME TO "menu_dish";
...
```

SQLite builds a new table, copies every row across with `0` (False) for `spicy`, and swaps the
two. That `0` is your `default=False`.

### 6. Apply it, then go back

Run `uv run python manage.py migrate` (`Applying menu.0003_dish_spicy... OK`). In the shell,
`Dish.objects.values("name", "spicy")` now gives
`<QuerySet [{'name': 'Margherita', 'spicy': False}]>`: the old dish got the default. Now run
`uv run python manage.py migrate menu 0002`, then `uv run python manage.py showmigrations menu`:

```text
...
  Unapplying menu.0003_dish_spicy... OK
menu
 [X] 0001_initial
 [X] 0002_dish
 [ ] 0003_dish_spicy
```

### 7. Undo

Go back first (step 6), then remove the `spicy` line and delete `0003_dish_spicy.py`. The
migrations test passes again, and `showmigrations menu` lists 0001 and 0002 only.

## What just happened

- **`makemigrations` compares your models with your migration files**, never with the database.
  **`migrate` compares the files with the `django_migrations` table** and runs the missing ones.
- **The test caught it first**, before you pushed a branch without the migration to your fork.
- **`default=False` filled in the rows that already existed.** A new column needs a value for
  every row (Try this 1).
- **Going back runs the operation in reverse**: `AddField` becomes "drop the column", and what was
  in it is gone. Delete the file only after going back. Delete it first, and your database keeps
  the column, and its `django_migrations` table still says that 0003 ran.

## Try this

1. Write the field without a default, `spicy = models.BooleanField()`, and run `makemigrations`.
   It stops and asks what to do: "It is impossible to add a non-nullable field 'spicy' to dish
   without specifying a default. This is because the database needs something to populate
   existing rows." Type `2` ("Quit and manually define a default value in models.py").
2. While `0003_dish_spicy.py` exists, `uv run python manage.py sqlmigrate menu 0003 --backwards`
   prints the way back: `ALTER TABLE "menu_dish" DROP COLUMN "spicy";`.

## Belongs to

- Issues [002](../../issues/002-categories-in-the-admin.md) (step 4, the first migration),
  [003](../../issues/003-dishes.md) (`0002_dish`) and [008](../../issues/008-sold-out.md) (a
  new field on an existing model, like `spicy`).
- [Models, migrations and QuerySets](../learn/models-migrations-and-querysets.md), "Migrations:
  the history of your tables".
- [Django: Migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/),
  [`showmigrations`](https://docs.djangoproject.com/en/6.1/ref/django-admin/#showmigrations)
  and [`sqlmigrate`](https://docs.djangoproject.com/en/6.1/ref/django-admin/#sqlmigrate).
