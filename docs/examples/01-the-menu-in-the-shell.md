# 01. The menu in the shell: ask the database questions

You build a small menu by hand in Django's shell: three categories, five dishes. Then you ask it
the questions the menu page will ask later: the dishes of one category, the cheap ones, the
dearest first. You print the SQL that Django writes for you, and you meet the three errors you
will see most often: `DoesNotExist`, `MultipleObjectsReturned` and `ProtectedError`.

Do it after issue 003 (the `Dish` model exists and `migrate` ran). Takes 15 minutes. Undo every
change at the end.

## Setup

Start from an empty database, so your ids match the ones below. This deletes your superuser too;
make it again afterwards with `createsuperuser` (README.md, "Start over").

```sh
rm -rf var/
uv run python manage.py migrate
uv run python manage.py shell
```

The shell starts with `14 objects imported automatically (use -v 2 for details).`: your models
are already there, and the `import` lines below do no harm. Type the lines after `>>>`. The
output below is from a real run.

## Steps

### 1. Build a small menu

```pycon
>>> from decimal import Decimal
>>> from menu.models import Category, Dish
>>> starters = Category.objects.create(name="Starters", position=1)
>>> pizzas = Category.objects.create(name="Pizzas", position=2)
>>> desserts = Category.objects.create(name="Desserts", position=3)
>>> Dish.objects.create(category=starters, name="Bruschetta", price=Decimal("6.50"))
<Dish: Bruschetta>
>>> Dish.objects.create(category=pizzas, name="Margherita", price=Decimal("8.50"), position=1)
<Dish: Margherita>
>>> Dish.objects.create(category=pizzas, name="Diavola", price=Decimal("10.00"), position=2)
<Dish: Diavola>
>>> Dish.objects.create(category=pizzas, name="Quattro formaggi", price=Decimal("11.50"), position=3)
<Dish: Quattro formaggi>
>>> Dish.objects.create(category=desserts, name="Tiramisu", price=Decimal("5.50"))
<Dish: Tiramisu>
```

Prices are `Decimal("6.50")`, never `6.5`. Worked example 02 shows why.

### 2. Follow the foreign key both ways

```pycon
>>> pizzas.dishes.all()
<QuerySet [<Dish: Margherita>, <Dish: Diavola>, <Dish: Quattro formaggi>]>
>>> starters.dishes.all()
<QuerySet [<Dish: Bruschetta>]>
>>> margherita = Dish.objects.get(name="Margherita")
>>> margherita.category
<Category: Pizzas>
>>> margherita.category_id
2
>>> margherita.category.dishes.count()
3
```

`pizzas.dishes` exists because of `related_name="dishes"` on the `category` field.
`margherita.category_id` is what the table really stores: the id of a row in `menu_category`.

### 3. Filter, sort and count

```pycon
>>> Dish.objects.filter(price__lt=10)
<QuerySet [<Dish: Bruschetta>, <Dish: Tiramisu>, <Dish: Margherita>]>
>>> Dish.objects.filter(category__name="Pizzas")
<QuerySet [<Dish: Margherita>, <Dish: Diavola>, <Dish: Quattro formaggi>]>
>>> Dish.objects.order_by("-price")
<QuerySet [<Dish: Quattro formaggi>, <Dish: Diavola>, <Dish: Margherita>, <Dish: Bruschetta>, <Dish: Tiramisu>]>
>>> Dish.objects.filter(price__lt=10).order_by("-price")
<QuerySet [<Dish: Margherita>, <Dish: Bruschetta>, <Dish: Tiramisu>]>
>>> Dish.objects.count()
5
>>> pizzas.dishes.filter(price__lt=10).count()
1
```

Look at the first answer: Bruschetta, Tiramisu, Margherita. That is not the menu's order. Without
`order_by()`, `Meta.ordering` decides: position, then name. Bruschetta and Tiramisu both have
position 0, so they come first. That is why issue 006's view sorts by category first.

### 4. Read the SQL

```pycon
>>> print(Dish.objects.filter(price__lt=10).query)
SELECT "menu_dish"."id", "menu_dish"."category_id", "menu_dish"."name", "menu_dish"."description", "menu_dish"."price", "menu_dish"."position" FROM "menu_dish" WHERE "menu_dish"."price" < 10 ORDER BY "menu_dish"."position" ASC, "menu_dish"."name" ASC
>>> print(Dish.objects.filter(category__name="Pizzas").query)
SELECT "menu_dish"."id", "menu_dish"."category_id", "menu_dish"."name", "menu_dish"."description", "menu_dish"."price", "menu_dish"."position" FROM "menu_dish" INNER JOIN "menu_category" ON ("menu_dish"."category_id" = "menu_category"."id") WHERE "menu_category"."name" = Pizzas ORDER BY "menu_dish"."position" ASC, "menu_dish"."name" ASC
```

`price__lt=10` became `WHERE "menu_dish"."price" < 10`. `category__name` needed the other table,
so Django added an `INNER JOIN`. `= Pizzas` has no quotes: `.query` is for reading. Django sends
the value to the database separately from the SQL, so a name can never change the SQL itself.

### 5. `get()` wants exactly one

```pycon
>>> Dish.objects.get(name="Lasagne")
Traceback (most recent call last):
  ...
menu.models.Dish.DoesNotExist: Dish matching query does not exist.
>>> Dish.objects.get(category=pizzas)
Traceback (most recent call last):
  ...
menu.models.Dish.MultipleObjectsReturned: get() returned more than one Dish -- it returned 3!
```

### 6. Delete a category that still has dishes

```pycon
>>> desserts.delete()
Traceback (most recent call last):
  ...
django.db.models.deletion.ProtectedError: ("Cannot delete some instances of model 'Category' because they are referenced through protected foreign keys: 'Dish.category'.", {<Dish: Tiramisu>})
>>> Category.objects.count(), Dish.objects.count()
(3, 5)
>>> drinks = Category.objects.create(name="Drinks", position=4)
>>> drinks.delete()
(1, {'menu.Category': 1})
```

Desserts is still there, and so is Tiramisu. The error even names the dish in the way. An empty
category (Drinks) goes without a fuss.

### 7. Undo

Your code didn't change; only your database did. Leave the shell with `exit()`. Keep the menu for
the admin and the menu page (issue 006), or start over with the three commands in README.md,
"Start over with an empty database".

## What just happened

- **A QuerySet is a question.** `filter()` and `order_by()` only build it; the database answers
  when you look at the result: when the shell prints it, or you loop over it or call `count()`.
  `.query` shows the question in SQL.
- **`related_name` names the way back.** `dish.category` goes from a dish to its category;
  `category.dishes.all()` goes from a category to its dishes.
- **Double underscores** do two jobs: `price__lt` is a lookup ("less than"), and
  `category__name` follows the foreign key to another table, with a JOIN.
- **`get()`** is for one row you know exists, like a dish by its id. Zero rows or several rows
  are errors. In a view, `get_object_or_404()` turns `DoesNotExist` into a 404 page (issue 007).
- **`on_delete=PROTECT`** made Django check for dishes before deleting. With `CASCADE`,
  `desserts.delete()` would have deleted Tiramisu too, without asking.

## Try this

1. Make a dish through the category: `pizzas.dishes.create(name="Marinara", price=Decimal("7.00"))`
   answers `<Dish: Marinara>`. You didn't pass `category=`: the related manager filled it in.
2. Ask for plain values instead of objects:

   ```pycon
   >>> Dish.objects.values_list("name", "price")
   <QuerySet [('Bruschetta', Decimal('6.50')), ('Marinara', Decimal('7.00')), ('Tiramisu', Decimal('5.50')), ('Margherita', Decimal('8.50')), ('Diavola', Decimal('10.00')), ('Quattro formaggi', Decimal('11.50'))]>
   ```

3. Go the other way in a filter: `Category.objects.filter(dishes__price__lt=7)` gives
   `<QuerySet [<Category: Starters>, <Category: Desserts>]>`, the categories with a dish under
   €7. Marinara costs exactly 7.00, so Pizzas is not in the list.
4. `Dish.objects.exclude(category__name="Pizzas")` is the opposite of `filter()`:
   `<QuerySet [<Dish: Bruschetta>, <Dish: Tiramisu>]>`.

## Belongs to

- [Issue 002](../../issues/002-categories-in-the-admin.md) (step 5, the shell) and
  [issue 003](../../issues/003-dishes.md) (the `Dish` model, `related_name`, `PROTECT`).
- [Models, migrations and QuerySets](../learn/models-migrations-and-querysets.md), "ForeignKey and
  related_name" and "filter, get, order_by and lookups".
- [Django: Making queries](https://docs.djangoproject.com/en/6.1/topics/db/queries/) and the
  [field lookups](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#field-lookups)
  (`lt`, `gte`, `icontains`, …).
- [Django: `get()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#get) and
  [`PROTECT`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.PROTECT).
