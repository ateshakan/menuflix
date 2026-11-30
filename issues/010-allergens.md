# Allergens: a many-to-many and a data migration

Status: todo · Opened: 2026-11-30 · Milestone: M2 · Depends on: 009

## Why

In the EU, Regulation (EU) No 1169/2011 says that a restaurant must be able to tell its guests
which of the 14 allergens listed in its Annex II are in each dish. For a guest with a nut or
milk allergy, this is the most important line on the menu.

It is also a new kind of relation. A category has many dishes, but a dish has one category: a
foreign key (003). Allergens go both ways: a dish can contain several allergens, and an allergen
(milk, say) is in many dishes. That is a **many-to-many** relation. And the 14 allergens are
fixed by law, so the staff never type them: a **data migration** puts the same 14 rows into
every database (SPEC.md §2 #10).

Last, this issue changes three tests you already have, on purpose. Watching them fail first,
and reading why, is the best way to learn what a query-count test is for.

## What you'll build

- An `Allergen` model, and the 14 EU allergens created by a data migration.
- `Dish.allergens`, a many-to-many. The staff pick a dish's allergens in the admin, in a
  two-box widget.
- "Contains: eggs, milk" under each dish on the menu, an "Allergens" list on the dish page, and
  "Allergies or intolerances? Please ask our staff." on both.
- `prefetch_related` in both views: the allergens of every dish on the page cost one query.
- The three earlier query-count tests updated, and `tests/menu/test_allergens.py`.

Not in this issue: "may contain traces of…", hiding the dishes that contain an allergen
(`?without=milk`), and an admin page for allergens (the staff pick from the 14; they don't add
new ones).

## Before you start

Read:
- SPEC.md §2 #10, §5 (`Dish.allergens`, `Allergen`), §6 (the dish page, and the fixed number of
  queries).
- CONTRIBUTING.md: Models (never edit a migration that is merged), Views and templates (a view
  loads everything its template shows; a test counts the queries).
- `docs/learn/models-migrations-and-querysets.md`: relations between models, and migrations.
- `docs/learn/testing-with-pytest-django.md`: the query-count tests.
- [Django: Many-to-many relationships](https://docs.djangoproject.com/en/6.1/topics/db/examples/many_to_many/):
  a short example with articles and publications. This issue does the same with dishes and
  allergens.
- [Django: Data migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/#data-migrations):
  the pattern step 4 follows.
- [Django: `prefetch_related()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#prefetch-related):
  the first few paragraphs.

What you use from earlier issues: a foreign key with `related_name` (003); `select_related`, the
query-count test of the menu, and `{% for %}…{% empty %}` (006); the dish page and its
query-count test (007); `makemigrations --name`, and the diet filter with its query-count test
(009).

Words you'll meet:
- **Many-to-many**: a relation where both sides can have many of the other. A dish has many
  allergens; an allergen is in many dishes.
- **Join table**: the extra table that stores a many-to-many, one row per link ("this dish
  contains this allergen"). Django makes it for you: `menu_dish_allergens`.
- **Schema migration and data migration**: a schema migration changes the *shape* of the
  database (tables, columns). A data migration changes the *rows* in it.
- **`RunPython`**: a migration step that runs a Python function you wrote.
- **Historical model**: a model as it was at one point in the migration history.
  `apps.get_model()` gives you one.
- **Prefetch**: loading the related objects of many rows in one extra query
  (`prefetch_related`), instead of one query per row.
- **N+1 queries**: the classic slow page: 1 query for the list, then 1 more for each of its N
  items.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 010-allergens
```

## Steps

### 1. The `Allergen` model, above `Dish`

In `menu/models.py`, add this class between `Category` and `Dish`:

```python
class Allergen(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
```

- **Like `Category`, but smaller**: a unique name, in alphabetical order (SPEC.md §5). The
  longest of the 14 names, "Sulphur dioxide and sulphites", has 29 characters; 50 is enough.
- **No `verbose_name_plural`**: Django adds an "s", and "allergens" is right this time.
- **Above `Dish`**: step 2 explains why the place matters.
- **No `@admin.register(Allergen)`**: the 14 come from the law, through the data migration of
  step 4, not from the staff (SPEC.md §2 #10). The staff pick from them on the dish form.

- [ ] `Allergen` is in `menu/models.py`, between `Category` and `Dish`.

### 2. `Dish.allergens`: a many-to-many

Add one line to `Dish`, below `is_gluten_free`. The whole class now reads:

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
    is_vegetarian = models.BooleanField("vegetarian", default=False)
    is_vegan = models.BooleanField("vegan", default=False)
    is_gluten_free = models.BooleanField("gluten-free", default=False)
    allergens = models.ManyToManyField(Allergen, blank=True, related_name="dishes")

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "dishes"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("dish_detail", args=[self.pk])

    def clean(self) -> None:
        if self.is_vegan and not self.is_vegetarian:
            raise ValidationError(
                {"is_vegetarian": "A vegan dish is vegetarian too: tick both."}
            )
```

Why each piece is there:

- **`models.ManyToManyField(Allergen, ...)`**: each dish can be linked to any number of
  allergens, and each allergen to any number of dishes.
- **`blank=True`**: a dish may have no allergens at all (olives, a fruit salad). Without it, the
  admin form would refuse to save a dish until you picked at least one.
- **`related_name="dishes"`**: the name of the way back, as for `Category.dishes` in 003.
  `milk.dishes.all()` gives every dish that contains milk.
- **No `on_delete`**: deleting a dish or an allergen only deletes the links between them, never
  the thing on the other side. There is nothing to choose.
- **The field is on one side only.** It sits on `Dish` because the staff pick the allergens on
  the dish form. The other side gets its name from `related_name`.

**Why `Allergen` must come first.** Python runs `models.py` from top to bottom. When it reaches
`class Dish`, it runs every line of the class body, and `models.ManyToManyField(Allergen, ...)`
needs the name `Allergen` right then. If the `Allergen` class came further down, that name
wouldn't exist yet, and every `manage.py` command would stop with:

```text
Traceback (most recent call last):
  ...
  File ".../menu/models.py", line 45, in Dish
    allergens = models.ManyToManyField(Allergen, blank=True, related_name="dishes")
                                       ^^^^^^^^
NameError: name 'Allergen' is not defined
```

It is the same reason `Category` comes before `Dish`: the foreign key needs it.

**How does the database store a many-to-many?** A column in `menu_dish` holds one value, and a
dish has several allergens. A column in `menu_allergen` can't hold several dishes either. So
Django adds a third table, the join table, with one row per link:

```text
   dish  <-->  menu_dish_allergens  <-->  allergen

 menu_dish           menu_dish_allergens            menu_allergen
 id  name            id  dish_id  allergen_id       id  name
 --  ----------      --  -------  -----------       --  -------------------------
  3  Margherita       1        3            2        2  Cereals containing gluten
  5  Tiramisu         2        3            7        4  Eggs
                      3        5            4        7  Milk
                      4        5            7
```

Read the middle table one row at a time. Row 1 says "dish 3 (Margherita) contains allergen 2
(cereals containing gluten)". Margherita has two rows: two allergens. Milk (7) has two rows too:
two dishes. Many on both sides. These are the rows you will make in the shell in step 5 (your
ids may differ).

- [ ] `Dish` has `allergens`, a `ManyToManyField` to `Allergen`.

### 3. The schema migration

```sh
uv run python manage.py makemigrations menu --name allergens
```

```text
Migrations for 'menu':
  menu/migrations/0007_allergens.py
    + Create model Allergen
    + Add field allergens to dish
```

Read the file it wrote. To see what it will ask the database to do, print its SQL:

```sh
uv run python manage.py sqlmigrate menu 0007
```

```text
BEGIN;
--
-- Create model Allergen
--
CREATE TABLE "menu_allergen" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(50) NOT NULL UNIQUE);
--
-- Add field allergens to dish
--
CREATE TABLE "menu_dish_allergens" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "dish_id" bigint NOT NULL REFERENCES "menu_dish" ("id") DEFERRABLE INITIALLY DEFERRED, "allergen_id" bigint NOT NULL REFERENCES "menu_allergen" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE UNIQUE INDEX "menu_dish_allergens_dish_id_allergen_id_329a3414_uniq" ON "menu_dish_allergens" ("dish_id", "allergen_id");
CREATE INDEX "menu_dish_allergens_dish_id_044536a2" ON "menu_dish_allergens" ("dish_id");
CREATE INDEX "menu_dish_allergens_allergen_id_d823d285" ON "menu_dish_allergens" ("allergen_id");
COMMIT;
```

- **Two new tables**: `menu_allergen`, and the join table `menu_dish_allergens` with its
  `dish_id` and `allergen_id`, exactly the drawing of step 2.
- **"Add field allergens to dish" doesn't touch `menu_dish`.** The field lives in its own table.
- **The `UNIQUE INDEX` on `("dish_id", "allergen_id")`**: the same allergen can't be linked to
  the same dish twice.

Don't run `migrate` yet. The next step writes a second migration, and you will run both
together.

- [ ] `menu/migrations/0007_allergens.py` exists.

### 4. The data migration: the 14 EU allergens

`makemigrations` writes a migration by comparing `models.py` with the migrations you have. The
14 allergens are not in `models.py`: they are rows, data. Django can't write that migration
for you, so you ask for an empty one and fill it in yourself:

```sh
uv run python manage.py makemigrations menu --empty --name eu_allergens
```

```text
Migrations for 'menu':
  menu/migrations/0008_eu_allergens.py
```

Django wrote a skeleton:

```python
# Generated by Django 6.1.3 on 2026-11-30 11:41

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("menu", "0007_allergens"),
    ]

    operations = []
```

Replace everything in `menu/migrations/0008_eu_allergens.py` with this (keep your own date in
the first line):

```python
# Generated by Django 6.1.3 on 2026-11-30 11:30

from django.db import migrations

# The 14 allergens a menu must declare in the EU (Regulation 1169/2011, Annex II).
EU_ALLERGENS = [
    "Celery",
    "Cereals containing gluten",
    "Crustaceans",
    "Eggs",
    "Fish",
    "Lupin",
    "Milk",
    "Molluscs",
    "Mustard",
    "Peanuts",
    "Sesame",
    "Soybeans",
    "Sulphur dioxide and sulphites",
    "Tree nuts",
]


def add_allergens(apps, schema_editor):
    # The model as it was at this migration, not the one in models.py today.
    Allergen = apps.get_model("menu", "Allergen")
    for name in EU_ALLERGENS:
        Allergen.objects.create(name=name)


def remove_allergens(apps, schema_editor):
    Allergen = apps.get_model("menu", "Allergen")
    Allergen.objects.filter(name__in=EU_ALLERGENS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("menu", "0007_allergens"),
    ]

    operations = [
        migrations.RunPython(add_allergens, remove_allergens),
    ]
```

Why each piece is there:

- **`EU_ALLERGENS`**: the 14 names from Annex II, in English, in alphabetical order. A
  constant (a name in capitals, by Python custom), used by both functions.
- **`migrations.RunPython(add_allergens, remove_allergens)`**: the migration's only step, "run
  this Python function". The first function runs when you migrate *forwards* (`migrate`). The
  second runs when you migrate *backwards* (`migrate menu 0007`, worked example 07), and undoes
  the first. Note: you pass the functions themselves, without `()`. Django calls them later.
- **`apps.get_model("menu", "Allergen")`, not `from menu.models import Allergen`.** A
  migration runs today, on your database, and also later: on an empty database, for anyone who
  clones your fork (you too, on another laptop), and for the test database pytest makes on
  every run. By then `models.py` may have changed. Say a later issue adds a field to
  `Allergen`: today's model would try to fill a column that doesn't exist yet at migration
  0008, and the migration would crash. `apps` holds every model *as it was at this point of the
  migration history* (the historical model), built from migrations 0001 to 0007. With it, 0008
  keeps working, whatever `models.py` becomes.
- **`schema_editor`**: Django passes it to every `RunPython` function. It is for changing
  tables by hand, and you don't need it here; the argument must still be there.
- **`filter(name__in=EU_ALLERGENS)`**: `__in` means "is one of these". Going backwards deletes
  the 14 and nothing else. Deleting an allergen also deletes its rows in `menu_dish_allergens`;
  the dishes stay.
- **No type hints**: `pyproject.toml` leaves the `migrations/` folders out of ruff and pyrefly,
  because Django writes most of the files in them. Write the two functions as shown.
- **`dependencies`**: 0008 runs after 0007. The table must exist before you put rows in it.

Now run both migrations:

```sh
uv run python manage.py migrate
```

```text
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, menu, sessions
Running migrations:
  Applying menu.0007_allergens... OK
  Applying menu.0008_eu_allergens... OK
```

And look at the list of migrations for `menu`:

```sh
uv run python manage.py showmigrations menu
```

```text
menu
 [X] 0001_initial
 [X] 0002_dish
 [X] 0003_dish_photo
 [X] 0004_restaurant
 [X] 0005_dish_is_available
 [X] 0006_dietary_tags
 [X] 0007_allergens
 [X] 0008_eu_allergens
```

`[X]` means "applied to this database". Every database that runs these migrations gets the same
14 rows: yours, the one of anyone who clones your fork, and the test database (the first test
in step 11 counts them).

- [ ] `menu/migrations/0008_eu_allergens.py` adds the 14 allergens and removes them going back.
- [ ] `migrate` applied 0007 and 0008.

### 5. Play with it in the shell

```sh
uv run python manage.py shell
```

Use two of your dishes; here they are "Margherita" and "Tiramisu":

```pycon
>>> from menu.models import Allergen, Dish
>>> Allergen.objects.count()
14
>>> Allergen.objects.all()[:3]
<QuerySet [<Allergen: Celery>, <Allergen: Cereals containing gluten>, <Allergen: Crustaceans>]>
>>> margherita = Dish.objects.get(name="Margherita")
>>> margherita.allergens.all()
<QuerySet []>
>>> milk = Allergen.objects.get(name="Milk")
>>> gluten = Allergen.objects.get(name="Cereals containing gluten")
>>> margherita.allergens.add(milk, gluten)
>>> margherita.allergens.all()
<QuerySet [<Allergen: Cereals containing gluten>, <Allergen: Milk>]>
>>> tiramisu = Dish.objects.get(name="Tiramisu")
>>> tiramisu.allergens.add(milk, Allergen.objects.get(name="Eggs"))
>>> milk.dishes.all()
<QuerySet [<Dish: Margherita>, <Dish: Tiramisu>]>
>>> Dish.objects.filter(allergens__name="Eggs")
<QuerySet [<Dish: Tiramisu>]>
>>> Dish.allergens.through.objects.values()
<QuerySet [{'id': 1, 'dish_id': 3, 'allergen_id': 2}, {'id': 2, 'dish_id': 3, 'allergen_id': 7}, {'id': 3, 'dish_id': 5, 'allergen_id': 4}, {'id': 4, 'dish_id': 5, 'allergen_id': 7}]>
```

- **14 allergens are there already**: the data migration made them.
- **`margherita.allergens.add(milk, gluten)`** writes two rows into the join table, at once.
  No `save()` needed. The dish itself must be saved already: a link needs the dish's `id`.
- **They come back alphabetically**, whatever order you added them in: `Allergen`'s
  `Meta.ordering`.
- **`milk.dishes.all()`** goes the other way, thanks to `related_name="dishes"`.
- **`filter(allergens__name="Eggs")`**: the double underscore follows the relation, like
  `category__position` in the menu view (006).
- **`Dish.allergens.through`** is the model Django made for the join table. Its four rows are
  the drawing of step 2.
- **Other methods** you can try: `margherita.allergens.remove(milk)` removes one link,
  `.set([...])` replaces all of them with a new list, `.clear()` removes them all.

Leave the shell with `exit()`. The links you made stay in your database; you will see them on
the menu in step 8.

- [ ] You linked allergens to dishes in the shell, and read them from both sides.

### 6. Allergens in the admin: `filter_horizontal`

In `menu/admin.py`, add one line to `DishAdmin`, below `readonly_fields`. The whole class now
reads:

```python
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
    list_filter = [
        "is_available",
        "category",
        "is_vegetarian",
        "is_vegan",
        "is_gluten_free",
    ]
    search_fields = ["name", "description"]
    list_select_related = ["category"]
    readonly_fields = ["thumbnail"]
    filter_horizontal = ["allergens"]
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
```

- **Without `filter_horizontal`**, the admin shows a many-to-many as one plain list box. To pick
  several allergens you hold `Ctrl` (or `Cmd` on a Mac) while you click, and one click without
  it quietly unselects everything else. Too easy to get wrong, on the one field where a mistake
  can hurt a guest.
- **With it**, the form shows two boxes side by side: "Available allergens" on the left,
  "Chosen allergens" on the right. You move an allergen from one to the other with the arrows
  (or a double click), and the filter box above each list finds an allergen as you type.

Open a dish in the admin (the server must run), move "Eggs" and "Milk" to "Chosen allergens",
and save. Open it again: they are still chosen.

- [ ] The dish form has the two allergen boxes, and saving keeps the chosen allergens.

### 7. Load the allergens with the dishes: `prefetch_related`

The menu will show each dish's allergens. Asked naively, that is one more query per dish: the
N+1 problem from 006, back again. Replace everything in `menu/views.py` with:

```python
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from menu.models import Dish, Restaurant


def menu(request: HttpRequest) -> HttpResponse:
    dishes = (
        Dish.objects.select_related("category")
        .prefetch_related("allergens")
        .order_by("category__position", "category__name", "position", "name")
    )
    # ?diet=vegan in the URL shows only the vegan dishes. Anything else shows all.
    diet = request.GET.get("diet", "")
    if diet == "vegetarian":
        dishes = dishes.filter(is_vegetarian=True)
    elif diet == "vegan":
        dishes = dishes.filter(is_vegan=True)
    elif diet == "gluten-free":
        dishes = dishes.filter(is_gluten_free=True)
    else:
        diet = ""
    return render(
        request,
        "menu/menu.html",
        {"restaurant": Restaurant.objects.first(), "dishes": dishes, "diet": diet},
    )


def dish_detail(request: HttpRequest, pk: int) -> HttpResponse:
    dishes = Dish.objects.select_related("category").prefetch_related("allergens")
    dish = get_object_or_404(dishes, pk=pk)
    return render(request, "menu/dish_detail.html", {"dish": dish})
```

Why each piece is there:

- **`.prefetch_related("allergens")`** means "when you load these dishes, also load the
  allergens of all of them, in one more query". Django runs the dishes query, collects the
  dishes' ids, then runs one query for their allergens (`... WHERE dish_id IN (1, 2, 3, ...)`)
  and gives each dish its own list. From then on, `dish.allergens.all()` in the template reads
  that list and asks the database nothing. Step 9 shows the real query.
- **Why not `select_related`, as for the category?** `select_related` follows a foreign key with
  a SQL JOIN: each dish has one category, so each dish row just gets a few more columns. A dish
  with three allergens would need three rows, and a dish with none would need special care. A
  JOIN can't do that cleanly, so Django refuses (see Watch out). `prefetch_related` uses a
  second query instead.
- **The brackets around the chain**: `(` and `)` let one long expression go over several
  lines, one method per line. This is how `ruff format` lays it out.
- **The filter still works.** `dishes.filter(...)` keeps the `select_related` and the
  `prefetch_related`; they are part of the recipe.
- **`dish_detail`**: `get_object_or_404` takes a QuerySet as well as a model (007). Build the
  QuerySet with both helpers first, then fetch the one dish from it. On a single dish this
  saves no query: one for the dish, one for its allergens, with or without the prefetch. It is
  there so the view, not the template, decides what is loaded (CONTRIBUTING.md, Views and
  templates), as on the menu.

- [ ] Both views use `prefetch_related("allergens")`.

### 8. Show the allergens: templates and CSS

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
<nav class="diet-filter" aria-label="Filter by diet">
  <a href="{% url 'home' %}"{% if not diet %} aria-current="page"{% endif %}>All</a>
  <a href="{% url 'home' %}?diet=vegetarian"{% if diet == "vegetarian" %} aria-current="page"{% endif %}>Vegetarian</a>
  <a href="{% url 'home' %}?diet=vegan"{% if diet == "vegan" %} aria-current="page"{% endif %}>Vegan</a>
  <a href="{% url 'home' %}?diet=gluten-free"{% if diet == "gluten-free" %} aria-current="page"{% endif %}>Gluten-free</a>
</nav>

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
            {% include "menu/badges.html" %}
            {% if dish.allergens.all %}
              <p class="allergens">Contains: {{ dish.allergens.all|join:", "|lower }}</p>
            {% endif %}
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
  {% if diet %}<p>No {{ diet }} dishes yet.</p>{% else %}<p>No dishes yet.</p>{% endif %}
{% endfor %}

<footer class="restaurant-info muted">
  <p>Allergies or intolerances? Please ask our staff.</p>
  {% if restaurant.address %}<p>{{ restaurant.address }}</p>{% endif %}
  {% if restaurant.phone %}<p><a href="tel:{{ restaurant.phone }}">{{ restaurant.phone }}</a></p>{% endif %}
  {% if restaurant.opening_hours %}<p>{{ restaurant.opening_hours|linebreaksbr }}</p>{% endif %}
</footer>
{% endblock %}
```

Two things changed since 009: the "Contains:" paragraph under the badges, and the footer, which
has a new first line and no `{% if restaurant %}` around it any more.

- **`{% if dish.allergens.all %}`**: an empty list counts as false, so a dish without allergens
  gets no "Contains:" line at all.
- **`{{ dish.allergens.all|join:", "|lower }}`**: filters run from left to right. `join:", "`
  turns the list into one string, each allergen written as its `__str__` (its name), with a
  comma and a space in between: "Cereals containing gluten, Milk". Then `lower` makes all of it
  lowercase, so it reads as a sentence: "Contains: cereals containing gluten, milk".
- **`dish.allergens.all` appears twice**, in the `{% if %}` and in the paragraph. Thanks to the
  prefetch, both read the list already loaded in step 7: no query.
- **"Allergies or intolerances? Please ask our staff."** The list says what goes into the
  recipe. Only the staff can answer the rest: traces from the same kitchen, a change to a dish,
  a question the menu doesn't cover. On the menu, the line opens the footer with the
  restaurant's details.
- **The footer has no `{% if restaurant %}` any more.** The allergy line must show even before
  anyone has filled in the restaurant's details. The other lines are safe without it: when there
  is no restaurant, `restaurant.address` is empty, so `{% if restaurant.address %}` is false and
  the line is left out. Django templates never crash on a missing value; they print nothing.

Replace everything in `menu/templates/menu/dish_detail.html` with:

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
  {% include "menu/badges.html" %}
  {% if not dish.is_available %}
    <p class="sold-out-label">Sold out today</p>
  {% endif %}
  {% if dish.description %}<p>{{ dish.description|linebreaksbr }}</p>{% endif %}

  <h2>Allergens</h2>
  <ul class="allergen-list">
    {% for allergen in dish.allergens.all %}
      <li>{{ allergen.name }}</li>
    {% empty %}
      <li>None of the 14 EU allergens.</li>
    {% endfor %}
  </ul>
  <p class="muted">Allergies or intolerances? Please ask our staff.</p>
</article>
{% endblock %}
```

- **`<h2>Allergens</h2>`**: a heading of its own, so a guest who looks for it (or a screen
  reader that jumps from heading to heading) finds it at once.
- **A list, `<ul>` with one `<li>` per allergen**: on the dish page there is room to show them
  one per line, with their names as written in the law.
- **`{% for %}…{% empty %}`**: `{% empty %}` runs when the list has nothing in it. Instead of an
  empty list, the page says it in words: "None of the 14 EU allergens."
- **`class="allergen-list"`** names what the list is (CONTRIBUTING.md, CSS). It needs no rule
  of its own yet: a normal bulleted list is right here.
- **The "ask our staff" line** is on the dish page too: a guest may open a dish straight from a
  link and never scroll to the menu's footer.

Last, the CSS. In `static/css/site.css`, add this block after the diet filter rules (the ones
that end with `.diet-filter a[aria-current="page"]`), before `/* The dish page (issue 007) */`:

```css
/* Allergens (issue 010) */

.allergens {
  font-size: 0.85rem;
}
```

Slightly smaller than the description: there, but not louder than the dish's name.

Reload the menu: the margherita says "Contains: cereals containing gluten, milk". Open its
page and view the source; the list reads:

```html
  <h2>Allergens</h2>
  <ul class="allergen-list">
    
      <li>Cereals containing gluten</li>
    
      <li>Milk</li>
    
  </ul>
  <p class="muted">Allergies or intolerances? Please ask our staff.</p>
```

The empty lines are where the `{% for %}` and `{% endfor %}` tags were. The browser ignores
them.

- [ ] The menu shows "Contains: …" under dishes with allergens, and nothing under the others.
- [ ] The dish page lists the allergens, or says "None of the 14 EU allergens.".
- [ ] Both pages say "Allergies or intolerances? Please ask our staff."

### 9. Run the old tests first

Before you touch a single test, run the ones you already have:

```sh
uv run pytest tests/menu --tb=line
```

`--tb=line` prints one line per failure instead of the whole traceback. Three tests fail:

```text
tests/menu/test_categories.py .....                                      [  9%]
tests/menu/test_dietary.py ..........F                                   [ 30%]
tests/menu/test_dish_page.py .....F                                      [ 42%]
tests/menu/test_dishes.py ........                                       [ 57%]
tests/menu/test_menu_page.py .......F                                    [ 73%]
tests/menu/test_photos.py ....                                           [ 80%]
tests/menu/test_restaurant.py ....                                       [ 88%]
tests/menu/test_sold_out.py ......                                       [100%]

=================================== FAILURES ===================================
E   Failed: Expected to perform 2 queries but 3 were done (add -v option to show queries)
...
E   Failed: Expected to perform 1 queries but 2 were done (add -v option to show queries)
...
E   Failed: Expected to perform 2 queries but 3 were done (add -v option to show queries)
...
=========================== short test summary info ============================
FAILED tests/menu/test_dietary.py::test_the_filter_runs_no_extra_query - Fail...
FAILED tests/menu/test_dish_page.py::test_the_dish_page_runs_one_query - Fail...
FAILED tests/menu/test_menu_page.py::test_the_menu_runs_two_queries_however_many_dishes
========================= 3 failed, 49 passed in 2.99s =========================
```

Look at *which* tests failed. Every test that checks what a page shows still passes. The three
that fail are the query-count tests from 006, 007 and 009: they pin the number of queries each
page runs, and that number changed. They did exactly their job: the moment a page starts
running more queries, they stop you and ask "did you mean that?"

To answer, look at the queries. The failure message says how: add `-v`. Run only the menu's
query test (`-k queries` keeps the tests with "queries" in their name; `--tb=short` keeps the
traceback short):

```sh
uv run pytest tests/menu/test_menu_page.py -v --tb=short -k queries
```

```text
tests/menu/test_menu_page.py::test_the_menu_runs_two_queries_however_many_dishes FAILED [100%]

=================================== FAILURES ===================================
______________ test_the_menu_runs_two_queries_however_many_dishes ______________
tests/menu/test_menu_page.py:114: in test_the_menu_runs_two_queries_however_many_dishes
    with django_assert_num_queries(2):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
...
E   Failed: Expected to perform 2 queries but 3 were done
E
E   Queries:
E   ========
E
E   SELECT "menu_restaurant"."id", "menu_restaurant"."name", "menu_restaurant"."tagline", "menu_restaurant"."address", "menu_restaurant"."phone", "menu_restaurant"."opening_hours" FROM "menu_restaurant" ORDER BY "menu_restaurant"."id" ASC LIMIT 1
E
E   SELECT "menu_dish"."id", "menu_dish"."category_id", "menu_dish"."name", "menu_dish"."description", "menu_dish"."price", "menu_dish"."position", "menu_dish"."photo", "menu_dish"."is_available", "menu_dish"."is_vegetarian", "menu_dish"."is_vegan", "menu_dish"."is_gluten_free", "menu_category"."id", "menu_category"."name", "menu_category"."position" FROM "menu_dish" INNER JOIN "menu_category" ON ("menu_dish"."category_id" = "menu_category"."id") ORDER BY "menu_category"."position" ASC, "menu_category"."name" ASC, "menu_dish"."position" ASC, "menu_dish"."name" ASC
E
E   SELECT ("menu_dish_allergens"."dish_id") AS "_prefetch_related_val_dish_id", "menu_allergen"."id", "menu_allergen"."name" FROM "menu_allergen" INNER JOIN "menu_dish_allergens" ON ("menu_allergen"."id" = "menu_dish_allergens"."allergen_id") WHERE "menu_dish_allergens"."dish_id" IN (1, 2, 3, 4, 5) ORDER BY "menu_allergen"."name" ASC
...
FAILED tests/menu/test_menu_page.py::test_the_menu_runs_two_queries_however_many_dishes
```

Read the three queries:

1. **The restaurant**: `LIMIT 1` is `Restaurant.objects.first()`.
2. **The dishes, with their categories** joined in (`INNER JOIN "menu_category"`), in menu
   order. Your `select_related` from 006.
3. **New: the allergens of all five dishes at once**, through the join table:
   `WHERE "menu_dish_allergens"."dish_id" IN (1, 2, 3, 4, 5)`. Your `prefetch_related`.

**Is 3 the right number?** The question a query-count test really asks is: "does the number
grow with the number of dishes?" Five dishes: 3 queries. Fifty dishes: still 3, the list inside
`IN (...)` just gets longer. The page still runs a fixed number of queries, as SPEC.md §6
demands; it is one more because the page now shows one more kind of thing. Without
`prefetch_related` it would be another story: one or two extra queries *per dish* (the new
query test in step 11 would say "Expected to perform 3 queries but 10 were done", and worked
example 05 shows it). That would be the N+1 bug these tests exist to catch, and the fix would
then go into the view, not into the test.

**The dish page went from 1 to 2.** Run its test the same way and you'll see: the dish with its
category in one query, then its allergens, `WHERE "menu_dish_allergens"."dish_id" IN (1)`. A
many-to-many can't be joined into the dish's row, so for a dish page that shows allergens, 2 is
the least possible.

**The diet filter's test went from 2 to 3**, for the same reason as the menu: it is the same
view.

So here, and only after reading the queries, the right fix is to update the three tests. That
is the habit to keep: a failing query-count test is a question. Answer it by reading the
queries, never by bumping the number until the test goes green.

- [ ] You ran the old tests against the new code, and saw the three query-count tests fail.
- [ ] You read the queries with `-v`, and can say what each one loads.

### 10. Update the three query-count tests

In `tests/menu/test_menu_page.py`, the last test gets a new name, a new comment and a new
number:

```python
def test_the_menu_runs_three_queries_however_many_dishes(
    client: Client,
    make_restaurant: Callable[..., Restaurant],
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    make_restaurant()
    for _ in range(5):
        make_dish()

    # The restaurant; the dishes with their categories; the allergens of all the
    # dishes at once (issue 010).
    with django_assert_num_queries(3):
        response = client.get("/")

    assert response.content.count(b'class="dish"') == 5
```

In `tests/menu/test_dietary.py`, change the last test to (only the number changes):

```python
def test_the_filter_runs_no_extra_query(
    client: Client,
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    for _ in range(3):
        make_dish(is_vegetarian=True)

    with django_assert_num_queries(3):
        client.get("/", {"diet": "vegetarian"})
```

In `tests/menu/test_dish_page.py`, the last test gets a new name, a new comment and a new
number:

```python
def test_the_dish_page_runs_two_queries(
    client: Client,
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    dish = make_dish()

    # The dish and its category, together; then its allergens (issue 010).
    with django_assert_num_queries(2):
        client.get(dish.get_absolute_url())
```

- **The comment changes with the number.** It says what the number counts. The next time this
  test fails, the comment is the first thing you read.
- **Two tests get a new name.** `test_the_menu_runs_two_queries_however_many_dishes` becomes
  `test_the_menu_runs_three_queries_however_many_dishes`, and `test_the_dish_page_runs_one_query`
  becomes `test_the_dish_page_runs_two_queries`. A test name says what should happen
  (CONTRIBUTING.md, Tests); a name that says "two" over a test that expects 3 would mislead the
  next reader.
- **"No extra query" is still true for the filter**: with or without `?diet=`, the menu runs the
  same 3 queries.

Run the three:

```sh
uv run pytest tests/menu/test_menu_page.py tests/menu/test_dietary.py tests/menu/test_dish_page.py -v -k "queries or extra_query"
```

```text
tests/menu/test_menu_page.py::test_the_menu_runs_three_queries_however_many_dishes PASSED [ 33%]
tests/menu/test_dietary.py::test_the_filter_runs_no_extra_query PASSED   [ 66%]
tests/menu/test_dish_page.py::test_the_dish_page_runs_two_queries PASSED [100%]

======================= 3 passed, 22 deselected in 0.16s =======================
```

- [ ] The three query-count tests say 3, 3 and 2, with their comments, and pass.

### 11. Tests

Create `tests/menu/test_allergens.py`:

```python
from collections.abc import Callable

import pytest
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from menu.models import Allergen, Category, Dish

pytestmark = pytest.mark.django_db


def test_the_14_eu_allergens_are_in_the_database() -> None:
    # The data migration created them, in the test database too.
    names = [allergen.name for allergen in Allergen.objects.all()]

    assert len(names) == 14
    assert names[:3] == ["Celery", "Cereals containing gluten", "Crustaceans"]


def test_a_dish_has_allergens(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish()

    dish.allergens.add(Allergen.objects.get(name="Eggs"))
    dish.allergens.add(Allergen.objects.get(name="Milk"))

    assert [allergen.name for allergen in dish.allergens.all()] == ["Eggs", "Milk"]
    assert list(Allergen.objects.get(name="Milk").dishes.all()) == [dish]


def test_the_menu_shows_what_a_dish_contains(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    carbonara = make_dish(name="Carbonara")
    carbonara.allergens.set(Allergen.objects.filter(name__in=["Eggs", "Milk"]))
    make_dish(name="Olives")

    response = client.get("/")

    assert b"Contains: eggs, milk" in response.content
    assert response.content.count(b"Contains:") == 1


def test_the_menu_always_says_to_ask_the_staff(client: Client) -> None:
    # Even before anyone has filled in the restaurant's details.
    response = client.get("/")

    assert b"Please ask our staff." in response.content


def test_the_dish_page_lists_the_allergens(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()
    dish.allergens.set(Allergen.objects.filter(name__in=["Fish", "Celery"]))

    response = client.get(dish.get_absolute_url())

    assert b"<li>Celery</li>" in response.content
    assert b"<li>Fish</li>" in response.content


def test_the_dish_page_says_when_there_are_none(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()

    response = client.get(dish.get_absolute_url())

    assert b"None of the 14 EU allergens." in response.content


def test_the_admin_saves_the_allergens(
    admin_client: Client, make_category: Callable[..., Category]
) -> None:
    eggs = Allergen.objects.get(name="Eggs")
    milk = Allergen.objects.get(name="Milk")

    response = admin_client.post(
        "/admin/menu/dish/add/",
        {
            "category": make_category().pk,
            "name": "Carbonara",
            "price": "12.00",
            "position": 0,
            "is_available": "on",
            "allergens": [eggs.pk, milk.pk],
        },
    )

    assert response.status_code == 302
    assert set(Dish.objects.get().allergens.all()) == {eggs, milk}


def test_allergens_add_one_query_however_many_dishes(
    client: Client,
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    milk = Allergen.objects.get(name="Milk")
    for _ in range(4):
        make_dish().allergens.add(milk)

    # The restaurant, the dishes, and one query for every dish's allergens.
    with django_assert_num_queries(3):
        response = client.get("/")

    assert response.content.count(b"Contains: milk") == 4
```

Run them:

```sh
uv run pytest tests/menu/test_allergens.py -v
```

```text
tests/menu/test_allergens.py::test_the_14_eu_allergens_are_in_the_database PASSED [ 12%]
tests/menu/test_allergens.py::test_a_dish_has_allergens PASSED           [ 25%]
tests/menu/test_allergens.py::test_the_menu_shows_what_a_dish_contains PASSED [ 37%]
tests/menu/test_allergens.py::test_the_menu_always_says_to_ask_the_staff PASSED [ 50%]
tests/menu/test_allergens.py::test_the_dish_page_lists_the_allergens PASSED [ 62%]
tests/menu/test_allergens.py::test_the_dish_page_says_when_there_are_none PASSED [ 75%]
tests/menu/test_allergens.py::test_the_admin_saves_the_allergens PASSED  [ 87%]
tests/menu/test_allergens.py::test_allergens_add_one_query_however_many_dishes PASSED [100%]

============================== 8 passed in 0.33s ===============================
```

What the tests do:

- **`test_the_14_eu_allergens_are_in_the_database`** makes no allergens, yet finds 14. pytest
  builds the test database by running every migration, your data migration included. Each test
  then runs inside a transaction that is undone at the end, so the 14 rows are there for every
  test in the project. The first three names prove the alphabetical order.
- **`test_a_dish_has_allergens`**: `.add()` from the dish's side, then a read from both sides:
  `dish.allergens` and, through `related_name`, `milk.dishes`.
- **`test_the_menu_shows_what_a_dish_contains`**: `.set(...)` gives the carbonara exactly these
  allergens. The text proves `join` and `lower` ("eggs, milk"), and counting "Contains:" proves
  the olives, which have none, get no line.
- **`test_the_menu_always_says_to_ask_the_staff`** makes nothing at all: no restaurant, no
  dish. The allergy line must still be there, which is why the footer lost its
  `{% if restaurant %}`. Put it back, and this test fails.
- **`test_the_dish_page_lists_the_allergens`** and
  **`test_the_dish_page_says_when_there_are_none`**: one `<li>` per allergen, and the
  `{% empty %}` sentence when there are none.
- **`test_the_admin_saves_the_allergens`**: the admin form sends a many-to-many as a list of
  ids, the same field name once per chosen allergen, which is what the two-box widget sends
  from a browser. `302` means it saved; the set comparison means both links were made, in any
  order.
- **`test_allergens_add_one_query_however_many_dishes`**: four dishes, every one with an
  allergen, still 3 queries. This is the test that fails with "Expected to perform 3 queries but
  10 were done" if someone removes `prefetch_related("allergens")` from the menu view. Unlike
  the older query tests, its dishes really have allergens, so the template has something to
  show.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] `Allergen` is defined above `Dish`, ordered by name, and `Dish.allergens` is a
      many-to-many to it (test).
- [ ] A data migration creates the 14 EU allergens, and removes them when you migrate backwards
      (test for the 14).
- [ ] The dish form in the admin picks allergens with two boxes, and saves them (test).
- [ ] The menu shows "Contains: …" under each dish with allergens, and nothing under the others
      (test).
- [ ] The dish page lists the allergens, or says "None of the 14 EU allergens." (test).
- [ ] Both pages say "Allergies or intolerances? Please ask our staff.", the menu even before
      the restaurant exists (test).
- [ ] The menu runs 3 queries however many dishes, and the dish page 2; the three earlier
      query-count tests say so, with updated comments (test).
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 010-allergens    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add the Allergen model and Dish.allergens`
2. `Add the 14 EU allergens in a data migration`
3. `Pick a dish's allergens in the admin`
4. `Show allergens on the menu and the dish page`
5. `Test allergens`
6. `Close 010 in the issue`

Commit 4 holds the views, the templates, the CSS *and* the three updated query-count tests.
Without the tests, that commit fails `scripts/check.sh` and the pre-commit hook refuses it: the
new numbers belong with the change that explains them. Open a pull request in your fork (base:
your fork's `main`, not the original repository) titled "Allergens: a many-to-many and a data
migration", with two screenshots: a dish page with its allergens, and the dish form in the admin
with the two allergen boxes. `docs/workflow/git.md` has every step.

## Watch out

- **`Allergen` goes above `Dish`.** Below it, every command stops with
  `NameError: name 'Allergen' is not defined` (step 2).
- **Never import from `menu.models` in a migration.** Use `apps.get_model("menu", "Allergen")`.
  Today's model works today, and breaks the migration as soon as `models.py` moves on.
- **Write the backwards function.** With `RunPython(add_allergens)` alone, going back fails:
  `IrreversibleError: Operation <RunPython <function add_allergens at 0x109949a60>> in
  menu.0008_eu_allergens is not reversible` (the number after `at` will differ).
- **Don't edit `0008_eu_allergens.py` once it is merged.** The database that has already run it
  won't run it again, so your change would never reach it; anyone who clones your fork,
  including you on another laptop, would end up with different rows. If the list ever changes,
  write a new data migration (CONTRIBUTING.md, Models).
- **`select_related("allergens")` is an error.** `select_related` only follows foreign keys:
  `FieldError: Invalid field name(s) given in select_related: 'allergens'. Choices are:
  category`. A many-to-many needs `prefetch_related`.
- **`{{ dish.allergens }}` prints `menu.Allergen.None`.** `dish.allergens` is not a list but a
  *manager*, like `Dish.objects`. In a template, write `dish.allergens.all`.
- **A failing query-count test is a question, not a nuisance.** Read the queries with `-v`
  before you change the number. If it grew by one per dish, the fix goes in the view.
- **"None of the 14 EU allergens." is also what a dish says when nobody ticked its
  allergens.** The page can't tell "none" from "forgotten". Fill in the allergens of every dish
  when you add it.

## Worked example

- [07, a data migration back and forth](../docs/examples/07-a-data-migration-back-and-forth.md):
  after step 4, go back with `migrate menu 0007`, watch the 14 allergens disappear, migrate
  forwards again, and read `showmigrations` at each stage.
- [05, N+1 queries](../docs/examples/05-n-plus-one-queries.md): after step 11, remove
  `prefetch_related("allergens")` from the menu view and read the failing query-count test:
  one or two extra queries for every dish.

## Further reading

- [Django: Many-to-many relationships](https://docs.djangoproject.com/en/6.1/topics/db/examples/many_to_many/):
  `add`, `remove`, `set`, `clear`, and queries from both sides, on a small example.
- [Django: `ManyToManyField`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.ManyToManyField):
  every option, and how Django names the join table.
- [Django: Data migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/#data-migrations):
  `RunPython` with `apps.get_model`, the pattern of step 4.
- [Django: Historical models](https://docs.djangoproject.com/en/6.1/topics/migrations/#historical-models):
  why a migration must not import your models.
- [Django: `RunPython`](https://docs.djangoproject.com/en/6.1/ref/migration-operations/#runpython):
  the forwards and backwards functions, and what `schema_editor` is for.
- [Django: `prefetch_related()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#prefetch-related):
  how it differs from `select_related`, with a pizza-and-toppings example.
- [Django: `ModelAdmin.filter_horizontal`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.filter_horizontal):
  the two-box widget of step 6.
- [Django: the `join` filter](https://docs.djangoproject.com/en/6.1/ref/templates/builtins/#join):
  turning a list into one string, as in "Contains: eggs, milk".
- [pytest-django: `django_assert_num_queries`](https://pytest-django.readthedocs.io/en/latest/helpers.html#django-assert-num-queries):
  the helper behind every query-count test, and its `-v` output.
- [European Commission: Food information to consumers](https://food.ec.europa.eu/food-safety/labelling-and-nutrition/food-information-consumers-legislation_en):
  the rules behind the 14 allergens, with a link to Regulation (EU) No 1169/2011.
