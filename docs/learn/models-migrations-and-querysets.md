# Models, migrations and QuerySets

Django's **ORM** (object-relational mapper) lets you work with the database in Python instead of
SQL. Three ideas cover almost everything the issues ask: a **model** describes a table, a
**migration** changes the real tables to match your models, and a **QuerySet** is a question
to the database that you build step by step and run once.

## A model is a table

The class is a table, each field is a column, and each object you save is a row. The table's
name is the app's name, then the model's: `menu_category`, `menu_dish`. Django adds an `id`
column by itself (also called `pk`, the "primary key"). Drawn as a grid, with four dishes:

```text
menu_dish
 id | category_id | name       | price | position | is_available | is_vegan | ...
----+-------------+------------+-------+----------+--------------+----------+----
  1 |           1 | Bruschetta |  6.50 |        1 | 1            | 1        |
  2 |           2 | Margherita |  8.50 |        1 | 1            | 0        |
  3 |           2 | Diavola    | 10.00 |        2 | 1            | 0        |
  4 |           3 | Tiramisu   |  6.00 |        1 | 1            | 0        |
```

SQLite, our database, stores yes and no as 1 and 0; Django turns them back into `True` and
`False`. All the models live in `menu/models.py` (CONTRIBUTING.md, Models).

## Fields and options

Each field type becomes one kind of column. The ones in Menuflix:

| Field | Holds | In Menuflix |
|---|---|---|
| `CharField(max_length=100)` | a short text, with a maximum length | `Dish.name` |
| `TextField` | a long text | `Dish.description`, `Restaurant.opening_hours` |
| `DecimalField(max_digits=6, decimal_places=2)` | an exact number, like 12.50 | `Dish.price` |
| `PositiveSmallIntegerField` | a whole number, 0 or more | `position` |
| `BooleanField` | yes or no | `is_available`, `is_vegan` |
| `ImageField(upload_to="dishes/")` | the path of an uploaded photo | `Dish.photo` |
| `ForeignKey`, `ManyToManyField` | links to other rows | below |

The options after the type change how a field behaves:

| Option | Means |
|---|---|
| `default=0` | the value when nobody gives one |
| `unique=True` | the database refuses two rows with the same value |
| `blank=True` | the admin form may leave it empty; an empty text is stored as `""` |
| `help_text="..."` | the grey hint under the field in the admin |
| `validators=[MinValueValidator(Decimal("0.00"))]` | extra checks, run by `full_clean()` (the admin form calls it), **not** by `save()` |
| a text first: `BooleanField("vegan", ...)` | the label the admin shows instead of `is_vegan` |

Why `DecimalField` and never a `float` for money? Worked example
[02](../examples/02-money-is-not-a-float.md) shows `0.1 + 0.2` going wrong.

## ForeignKey and related_name

A dish belongs to one category; a category has many dishes. That is a **ForeignKey**:

```python
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="dishes"
    )
```

- In the table it is one column, `category_id`, holding the id of a row in `menu_category`.
- **`dish.category`** follows it and gives you the `Category`. **`category.dishes.all()`** goes
  the other way, thanks to `related_name`; without it, Django would call it `category.dish_set`.
- **`on_delete=models.PROTECT`**: deleting a category that still has dishes raises a
  `ProtectedError`. `CASCADE` would silently delete every dish in it. Worked example
  [01](../examples/01-the-menu-in-the-shell.md) tries it.

## ManyToMany and its hidden join table

A dish contains many allergens, and an allergen is in many dishes (issue 010):

```python
    allergens = models.ManyToManyField(Allergen, blank=True, related_name="dishes")
```

One column can't hold a list, so Django makes a third table you never write a model for,
`menu_dish_allergens`, with one row per "this dish contains this allergen":

```text
menu_dish_allergens
 id | dish_id | allergen_id
----+---------+------------
  1 |       2 |           2     Margherita contains Cereals containing gluten
  2 |       2 |           7     Margherita contains Milk
  3 |       4 |           4     Tiramisu contains Eggs
  4 |       4 |           7     Tiramisu contains Milk
```

You use it from both ends: `dish.allergens.add(milk)`, `dish.allergens.set([...])`, and
backwards through the `related_name`, `milk.dishes.all()`.

## Migrations: the history of your tables

Changing `models.py` changes nothing in the database by itself. Two commands do:

```sh
uv run python manage.py makemigrations    # compare models and migrations, write a new file
uv run python manage.py migrate           # run the files this database hasn't run yet
```

A migration is a small Python file in `menu/migrations/`. Each database remembers which ones it
has run, in a table called `django_migrations`. `showmigrations menu` lists them, with an `[X]`
for each one your database has run, and `sqlmigrate menu 0007` prints the SQL of one without
running it: there you find the `CREATE TABLE "menu_dish_allergens"`. Worked example
[03](../examples/03-a-migration-up-close.md) tries both, and forgets `makemigrations` on purpose.

- **Commit the migration together with the model change.** The tests, and anyone who clones
  your code (your reviewer, you on another laptop), build their tables from the migrations
  alone.
- **Never edit a migration that is merged into `main`.** A database that has run it, like your
  own `var/db.sqlite3`, won't run it again, so it would no longer match the file. Change the
  model and make a new one (CONTRIBUTING.md, Models).
- **Two migrations with the same number?** It only happens when two branches each add one,
  for example if you start the next issue before merging the last. `makemigrations --merge`
  fixes it ([../workflow/git.md](../workflow/git.md)).
- **Forgot `makemigrations`?** `tests/test_migrations.py` fails and tells you.

## Data migrations

Most migrations change the *shape* of tables. A **data migration** changes the rows. Issue 010
creates the 14 EU allergens this way, so every database gets exactly the same ones (SPEC.md §2,
decision 10). From `menu/migrations/0008_eu_allergens.py`:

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

`migrations.RunPython(add_allergens, remove_allergens)` runs the first function on the way
forward, and the second when you migrate back. The test database runs it too, so the allergens
exist in every test. Worked example [07](../examples/07-a-data-migration-back-and-forth.md)
goes back to 0007 and forward again.

## A QuerySet is a question you haven't asked yet

`Dish.objects` is the door to the `menu_dish` table. Its methods return a **QuerySet**, and
building one runs no SQL. In `uv run python manage.py shell`, with `DJANGO_DEBUG=true`,
`connection.queries` lists every query Django has run:

```pycon
>>> from django.db import connection, reset_queries
>>> reset_queries()
>>> dishes = Dish.objects.filter(is_vegetarian=True)
>>> dishes = dishes.order_by("price")
>>> len(connection.queries)
0
>>> dishes
<QuerySet [<Dish: Tiramisu>, <Dish: Bruschetta>, <Dish: Margherita>]>
>>> len(connection.queries)
1
```

Each `filter()` returns a *new* QuerySet with one more condition. The database is asked only
when you need the rows: a loop (in Python or in a template), `list()`, `len()`, or printing it.
`.count()`, `.exists()` and `.first()` run small queries of their own. That is how the menu
view builds its QuerySet first and adds the diet filter afterwards.

## filter, get, order_by and lookups

Inside `filter()` you write `field=value`, or `field__lookup=value` with two underscores:

```pycon
>>> Dish.objects.filter(price__lt=9)
<QuerySet [<Dish: Bruschetta>, <Dish: Margherita>, <Dish: Tiramisu>]>
>>> Dish.objects.filter(category__name="Pizzas")
<QuerySet [<Dish: Margherita>, <Dish: Diavola>]>
>>> Category.objects.filter(dishes__is_vegan=True)
<QuerySet [<Category: Starters>]>
>>> Dish.objects.get(name="Lasagne")
Traceback (most recent call last):
  ...
menu.models.Dish.DoesNotExist: Dish matching query does not exist.
```

- **Lookups**: `__lt`, `__lte`, `__gt`, `__gte` (less or greater than), `__icontains` (contains,
  ignoring capitals), `__in=[...]` (one of these).
- **Across relations**, with double underscores: `category__name`, `category__position`, and
  backwards through a `related_name`: `dishes__is_vegan`. Each one is a SQL join.
- **`get()`** wants exactly one row: none raises `DoesNotExist`, two raise
  `MultipleObjectsReturned`. In a view, `get_object_or_404()` turns "none" into a 404.
- **`order_by()`** replaces `Meta.ordering`. The menu view orders by `category__position`
  first, so the dishes of one category come together.

## The N+1 problem

Look at what it costs to show each dish's category:

```pycon
>>> reset_queries()
>>> [dish.category.name for dish in Dish.objects.all()]
['Starters', 'Pizzas', 'Desserts', 'Pizzas']
>>> len(connection.queries)
5
>>> reset_queries()
>>> [dish.category.name for dish in Dish.objects.select_related("category")]
['Starters', 'Pizzas', 'Desserts', 'Pizzas']
>>> len(connection.queries)
1
```

One query for the dishes, then **one more per dish** to fetch its category: 1 + N. Fine with 4
dishes, slow with 80, and invisible unless you count. The fix is to tell the QuerySet what the
template will need:

| You loop over… | Load it with | What Django does |
|---|---|---|
| a `ForeignKey`, like `dish.category` | `select_related("category")` | a JOIN: the categories come in the same query |
| a many-to-many or a reverse relation, like `dish.allergens.all` | `prefetch_related("allergens")` | one extra query for the allergens of all the dishes |

The menu view does both, so the page runs three queries however many dishes there are, and a
test counts them (SPEC.md §6). Worked example [05](../examples/05-n-plus-one-queries.md) breaks
that test and fixes it.

## Further reading

- [Django tutorial, part 2](https://docs.djangoproject.com/en/6.1/intro/tutorial02/): models,
  migrations, the shell and the admin, from scratch.
- [Django: Models](https://docs.djangoproject.com/en/6.1/topics/db/models/) and the
  [model field reference](https://docs.djangoproject.com/en/6.1/ref/models/fields/)
  (`ForeignKey`, `ManyToManyField`, `on_delete`).
- [Django: Migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/), including
  [data migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/#data-migrations).
- [Django: Making queries](https://docs.djangoproject.com/en/6.1/topics/db/queries/), especially
  [lookups that span relationships](https://docs.djangoproject.com/en/6.1/topics/db/queries/#lookups-that-span-relationships),
  and the list of every [field lookup](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#field-lookups).
- [Django: Database access optimization](https://docs.djangoproject.com/en/6.1/topics/db/optimization/):
  when QuerySets run, and how to load related objects at once.
