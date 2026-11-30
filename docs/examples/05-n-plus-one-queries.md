# 05. N+1 queries: break the query-count test on purpose

The menu view loads every dish with its category in one query. Take `select_related("category")`
away and the page looks the same, but it runs one extra query **per dish**. You watch issue 006's
query-count test catch it, read the queries it prints, and fix it. After issue 010 you do the
same with the allergens and `prefetch_related`.

Do it after issue 006 (the query-count test passes). Part 2 needs issue 010. Takes 15 minutes.
Undo every change at the end.

## Setup

`tests/menu/test_menu_page.py` ends with issue 006's
`test_the_menu_runs_two_queries_however_many_dishes`:

```python
    make_restaurant()
    for _ in range(5):
        make_dish()

    # One query for the restaurant, one for the dishes with their categories.
    with django_assert_num_queries(2):
        response = client.get("/")
```

`uv run pytest tests/menu/test_menu_page.py -k queries` passes. The output below is from a real
run.

## Part 1: the categories (after issue 006)

### 1. Remove `select_related`

In the `menu` view in `menu/views.py`, change `Dish.objects.select_related("category").order_by(`
to `Dish.objects.order_by(`. Run `uv run pytest tests/menu/test_menu_page.py -k queries`:

```text
E               Failed: Expected to perform 2 queries but 7 were done (add -v option to show queries)
...
FAILED tests/menu/test_menu_page.py::test_the_menu_runs_two_queries_however_many_dishes
```

### 2. Read the queries

The message says how: add `-v`, `uv run pytest tests/menu/test_menu_page.py -k queries -v`.

```text
E               Failed: Expected to perform 2 queries but 7 were done
E
E               Queries:
E               ========
E
E               SELECT "menu_restaurant"."id", "menu_restaurant"."name", "menu_restaurant"."tagline", "menu_restaurant"."address", "menu_restaurant"."phone", "menu_restaurant"."opening_hours" FROM "menu_restaurant" ORDER BY "menu_restaurant"."id" ASC LIMIT 1
E
E               SELECT "menu_dish"."id", "menu_dish"."category_id", "menu_dish"."name", "menu_dish"."description", "menu_dish"."price", "menu_dish"."position", "menu_dish"."photo" FROM "menu_dish" INNER JOIN "menu_category" ON ("menu_dish"."category_id" = "menu_category"."id") ORDER BY "menu_category"."position" ASC, "menu_category"."name" ASC, "menu_dish"."position" ASC, "menu_dish"."name" ASC
E
E               SELECT "menu_category"."id", "menu_category"."name", "menu_category"."position" FROM "menu_category" WHERE "menu_category"."id" = 1 LIMIT 21
E
E               SELECT "menu_category"."id", "menu_category"."name", "menu_category"."position" FROM "menu_category" WHERE "menu_category"."id" = 2 LIMIT 21
...
E               SELECT "menu_category"."id", "menu_category"."name", "menu_category"."position" FROM "menu_category" WHERE "menu_category"."id" = 5 LIMIT 21
```

Read them in order: the restaurant, the dishes, and then **one category per dish**, fetched one
at a time while the template grouped the dishes (each `make_dish()` makes its own category).
The dish query has an `INNER JOIN` too, but only to sort by category: look at the `SELECT`
part, and no `menu_category` column is in it.

### 3. More dishes, more queries

Change `range(5)` to `range(10)`:

```text
E               Failed: Expected to perform 2 queries but 12 were done (add -v option to show queries)
```

That is the "N+1": 1 query for the dishes, plus N for their categories (plus the restaurant).
With 80 dishes, 82 queries. Put `range(5)` back.

### 4. The fix: one query with a JOIN

Put `select_related("category")` back, and the test says `1 passed, 7 deselected`. To see why,
print the SQL in `uv run python manage.py shell`:

```pycon
>>> from menu.models import Dish
>>> print(Dish.objects.select_related("category").query)
SELECT "menu_dish"."id", "menu_dish"."category_id", "menu_dish"."name", "menu_dish"."description", "menu_dish"."price", "menu_dish"."position", "menu_dish"."photo", "menu_category"."id", "menu_category"."name", "menu_category"."position" FROM "menu_dish" INNER JOIN "menu_category" ON ("menu_dish"."category_id" = "menu_category"."id") ORDER BY "menu_dish"."position" ASC, "menu_dish"."name" ASC
```

Now the category's columns are in the `SELECT`: every dish arrives with its category.

## Part 2: the allergens (after issue 010)

The `menu` view now starts like this:

```python
    dishes = (
        Dish.objects.select_related("category")
        .prefetch_related("allergens")
        .order_by("category__position", "category__name", "position", "name")
    )
```

The test above says `django_assert_num_queries(3)`, and `tests/menu/test_allergens.py` has
`test_allergens_add_one_query_however_many_dishes`: four dishes, each containing milk.

### 5. Remove `prefetch_related`

Delete the `.prefetch_related("allergens")` line, and run
`uv run pytest tests/menu/test_allergens.py -k one_query -v`:

```text
E               Failed: Expected to perform 3 queries but 10 were done
...
E               SELECT "menu_allergen"."id", "menu_allergen"."name" FROM "menu_allergen" INNER JOIN "menu_dish_allergens" ON ("menu_allergen"."id" = "menu_dish_allergens"."allergen_id") WHERE "menu_dish_allergens"."dish_id" = 1 ORDER BY "menu_allergen"."name" ASC
E
E               SELECT "menu_allergen"."id", "menu_allergen"."name" FROM "menu_allergen" INNER JOIN "menu_dish_allergens" ON ("menu_allergen"."id" = "menu_dish_allergens"."allergen_id") WHERE "menu_dish_allergens"."dish_id" = 1 ORDER BY "menu_allergen"."name" ASC
E
E               SELECT "menu_allergen"."id", "menu_allergen"."name" FROM "menu_allergen" INNER JOIN "menu_dish_allergens" ON ("menu_allergen"."id" = "menu_dish_allergens"."allergen_id") WHERE "menu_dish_allergens"."dish_id" = 2 ORDER BY "menu_allergen"."name" ASC
...
```

**Two** queries per dish: the same question, asked twice. The template says
`{% if dish.allergens.all %}` and then `{{ dish.allergens.all|join:", "|lower }}`: without a
prefetch, each `.all` asks the database again. Change `range(4)` to `range(8)` (and the `== 4`
at the end to 8): `Expected to perform 3 queries but 18 were done`, 2 + 2 × 8. In
`test_menu_page.py`, where the dishes have no allergens, it is 7: the `{% if %}` is false, so
the `join` never runs.

### 6. The fix, and the one extra query

Put `.prefetch_related("allergens")` back and the test passes. To see the third query, ask for a
wrong number on purpose: change the test's `3` to `2` and run it with `-v` again:

```text
E               Failed: Expected to perform 2 queries but 3 were done
...
E               SELECT ("menu_dish_allergens"."dish_id") AS "_prefetch_related_val_dish_id", "menu_allergen"."id", "menu_allergen"."name" FROM "menu_allergen" INNER JOIN "menu_dish_allergens" ON ("menu_allergen"."id" = "menu_dish_allergens"."allergen_id") WHERE "menu_dish_allergens"."dish_id" IN (1, 2, 3, 4) ORDER BY "menu_allergen"."name" ASC
```

One query for the allergens of **all** the dishes: `IN (1, 2, 3, 4)`. Django then hands each dish
its own allergens in Python.

### 7. Undo

Put back everything you changed: `select_related`, `prefetch_related`, `range(...)` and the
numbers in the tests. `git diff` shows nothing, and `uv run pytest tests/menu/` passes.

## What just happened

- **Templates run queries.** A dish arrives with `category_id` only. The first time the template
  asks for `dish.category`, Django fetches it, one dish at a time. Nothing on the page shows it.
- **`select_related`** is for a foreign key (one category per dish): a JOIN, so the categories
  come in the same query.
- **`prefetch_related`** is for many-to-many (many allergens per dish): one more query, with
  `IN (...)`, however many dishes there are.
- **The test counts, it doesn't time.** With a few dishes on your laptop you won't notice the
  extra queries; the number is what grows. Pinning it means a new line in the template that
  forgets its data fails at once, with the list of queries as the clue.

## Try this

1. Put all five dishes in **one** category: add `make_category` to the test's arguments, and
   make the dishes with `pizzas = make_category(name="Pizzas")` and `make_dish(category=pizzas)`.
   Without `select_related` it is still 7 queries, five of them
   `... WHERE "menu_category"."id" = 1 LIMIT 21`. Django doesn't remember a category between
   dishes: every dish fetches its own copy.
2. After issue 010, remove both `select_related` and `prefetch_related` and guess the numbers
   before you run the two tests. (The menu page test does 12, the allergen test 14.)

## Belongs to

- [Issue 006](../../issues/006-the-menu-page.md) (the menu view and its query-count test) and
  [issue 010](../../issues/010-allergens.md) (the allergens and `prefetch_related`).
- [Models, migrations and QuerySets](../learn/models-migrations-and-querysets.md), "The N+1
  problem", and [Testing with pytest and pytest-django](../learn/testing-with-pytest-django.md),
  "Counting queries: django_assert_num_queries".
- [Django: `select_related()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-related),
  [`prefetch_related()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#prefetch-related)
  and [Database access optimisation](https://docs.djangoproject.com/en/6.1/topics/db/optimization/).
