# 02. Money is not a float: Decimal, DecimalField and max_digits

Three bread rolls at €0.10 each. Ask Python's floats for the bill and they say
0.30000000000000004. You see why, fix it with `Decimal`, then follow a price into the database
and back: what Django keeps, what SQLite really stores, what `max_digits=6` allows, and what
happens to a price that skips the checks.

Do it after issue 003 (the `Dish` model has its `price`). Takes 15 minutes. Undo every change at
the end.

## Setup

Everything happens in `uv run python manage.py shell`, a normal Python prompt with Django loaded.
Type the lines after `>>>`. The output below is from a real run on an empty database
(`rm -rf var/`, then `migrate`). If yours holds other dishes, steps 4 and 6 list them too; the
steps only change the dishes they create.

## Steps

### 1. 0.1 + 0.2, with floats and with `Decimal`

```pycon
>>> 0.1 + 0.2
0.30000000000000004
>>> 0.1 + 0.2 == 0.3
False
>>> from decimal import Decimal
>>> Decimal("0.1") + Decimal("0.2")
Decimal('0.3')
>>> Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
True
>>> Decimal(0.1)
Decimal('0.1000000000000000055511151231257827021181583404541015625')
>>> Decimal("0.1")
Decimal('0.1')
```

A float is stored in binary. In binary, 0.1 has no exact form, just as 1/3 has none in decimal
(0.3333…). Python keeps the nearest binary number, and the small errors show when you add.
`Decimal(0.1)` gets that float first, error included, and copies it exactly: always write
`Decimal("0.1")`, with quotes.

### 2. The bill

```pycon
>>> 0.10 + 0.10 + 0.10
0.30000000000000004
>>> 0.10 + 0.10 + 0.10 == 0.30
False
>>> f"€{0.10 + 0.10 + 0.10:.2f}"
'€0.30'
>>> Decimal("0.10") + Decimal("0.10") + Decimal("0.10")
Decimal('0.30')
>>> Decimal("0.1") + 0.2
Traceback (most recent call last):
  File "<console>", line 1, in <module>
TypeError: unsupported operand type(s) for +: 'decimal.Decimal' and 'float'
```

Formatting with `:.2f` hides the error on the printed bill, but a check like "has the guest paid
€0.30?" says no. And Python refuses to mix a `Decimal` with a float: it won't guess for you.

### 3. A price goes into the database and comes back

```pycon
>>> from menu.models import Category, Dish
>>> bread = Category.objects.create(name="Bread")
>>> roll = Dish.objects.create(category=bread, name="Bread roll", price="0.10")
>>> roll.price
'0.10'
>>> roll.refresh_from_db()
>>> roll.price
Decimal('0.10')
>>> roll.price * 3
Decimal('0.30')
>>> focaccia = Dish.objects.create(category=bread, name="Focaccia", price=Decimal("4.5"))
>>> focaccia.refresh_from_db()
>>> focaccia.price
Decimal('4.50')
```

`create()` keeps the value you gave it, even a string. `refresh_from_db()` reads the row again,
and what comes back from the database is always a `Decimal` with exactly two decimals
(`decimal_places=2`): `4.5` became `4.50`.

### 4. What SQLite really stores

```pycon
>>> from django.db import connection
>>> connection.cursor().execute("SELECT name, price, typeof(price) FROM menu_dish").fetchall()
[('Bread roll', 0.1, 'real'), ('Focaccia', 4.5, 'real')]
```

A surprise: `real` is SQLite's name for a float. SQLite has no exact decimal type, so it turns
`'0.10'` into a float when it saves the row. Django rounds it back to two decimals when it reads
the row, and with at most 6 digits that always gives back the exact price you saved. Databases
on real servers, like PostgreSQL, store `numeric` exactly. Either way, your Python code only ever
sees `Decimal`.

### 5. What `max_digits=6` allows

```pycon
>>> loaf = Dish(category=bread, name="Golden loaf", price=Decimal("123456.78"))
>>> loaf.full_clean()
Traceback (most recent call last):
  ...
django.core.exceptions.ValidationError: {'price': ['Ensure that there are no more than 6 digits in total.']}
>>> loaf.price = Decimal("9999.99")
>>> loaf.full_clean()
>>> loaf.price = Decimal("0.105")
>>> loaf.full_clean()
Traceback (most recent call last):
  ...
django.core.exceptions.ValidationError: {'price': ['Ensure that there are no more than 2 decimal places.']}
```

Six digits in total, two of them after the point: the dearest dish can cost €9999.99. The admin
form runs `full_clean()`, so the staff see these messages under the price field.

### 6. Skip the check

`save()` doesn't call `full_clean()`. Save the expensive loaf anyway:

```pycon
>>> loaf.price = Decimal("123456.78")
>>> loaf.save()
>>> Dish.objects.all()
Traceback (most recent call last):
  ...
decimal.InvalidOperation: [<class 'decimal.InvalidOperation'>]
>>> Dish.objects.filter(name="Golden loaf").delete()
(1, {'menu.Dish': 1})
>>> Dish.objects.all()
<QuerySet [<Dish: Bread roll>, <Dish: Focaccia>]>
```

SQLite stored 123456.78 without a word. Reading it back, Django rounds it to two decimals within
six digits, which is impossible, so **every** query that loads that row fails.

### 7. Undo

`Dish.objects.filter(category=bread).delete()` answers `(2, {'menu.Dish': 2})`, then
`bread.delete()` answers `(1, {'menu.Category': 1})`. Your code didn't change.

## What just happened

- **Floats are binary fractions.** They are fast and fine for measurements, but they can't hold
  0.10 exactly, and money needs exact numbers (SPEC.md §2, decision 7).
- **`Decimal` counts in base ten**, like a till does. Make it from a string, never from a float.
- **`DecimalField` hands you a `Decimal`** with `decimal_places` decimals, whatever you put in.
  Only an object you just made still holds your original value; `refresh_from_db()` shows the
  truth.
- **`max_digits` and `decimal_places` are checked by `full_clean()`**, not by `save()`. The admin
  calls `full_clean()` for you; code in the shell or in a script must call it itself.

## Try this

1. Save the Golden loaf again as in step 6, start `uv run python manage.py runserver` and open
   Dishes in the admin: an error page, `InvalidOperation`. Delete the loaf in the shell and
   reload: the list is back.
2. Ten rolls: `total = 0.0`, then add `0.10` to it ten times in a `for` loop. `total` is
   `0.9999999999999999`. Yet `sum([0.10] * 10)` answers `1.0`: since Python 3.12, `sum()` adds
   floats more carefully. That hides the problem; it doesn't remove it.
3. Rounding: `round(2.675, 2)` gives `2.67`, because the float is really a little under 2.675.
   `Decimal("2.675").quantize(Decimal("0.01"))` gives `Decimal('2.68')`.

## Belongs to

- [Issue 003](../../issues/003-dishes.md): the `price` field, its `MinValueValidator`, and the
  tests that call `full_clean()`.
- [Models, migrations and QuerySets](../learn/models-migrations-and-querysets.md), "Fields and
  options".
- [Python: Floating-point arithmetic, issues and limitations](https://docs.python.org/3/tutorial/floatingpoint.html)
  and [the `decimal` module](https://docs.python.org/3/library/decimal.html).
- [Django: `DecimalField`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#decimalfield),
  [validating objects](https://docs.djangoproject.com/en/6.1/ref/models/instances/#validating-objects)
  and [`refresh_from_db()`](https://docs.djangoproject.com/en/6.1/ref/models/instances/#refreshing-objects-from-database).
- [Django: SQLite notes](https://docs.djangoproject.com/en/6.1/ref/databases/#sqlite-notes).
