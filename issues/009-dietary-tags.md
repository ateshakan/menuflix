# Dietary tags and the diet filter

Status: todo · Opened: 2026-11-30 · Milestone: M2 · Depends on: 008

## Why

A guest who is vegan, or who can't eat gluten, reads a menu with one question: "what can I eat
here?" Today they have to open every dish and guess from the description. This issue gives each
dish three tags (vegetarian, vegan, gluten-free), shows them as small badges, and puts filter
links at the top of the menu: tap "Vegan" and only the vegan dishes are left (SPEC.md §5, §6).

On the way you meet three ideas that come back in every Django project: a rule that involves two
fields (`clean()`), a piece of template used on two pages (`{% include %}`), and information
that travels in the URL itself, after the `?` (`request.GET`).

## What you'll build

- Three yes/no fields on `Dish`: vegetarian, vegan, gluten-free. The staff tick them in the
  admin.
- A rule in the model: a vegan dish is vegetarian too. The admin refuses a dish that breaks it,
  and says why next to the right checkbox.
- Three new filters in the sidebar of the admin's dish list.
- Badges ("Vegan", "Gluten-free") on the menu and on the dish page, from one small template,
  `menu/badges.html`.
- Filter links at the top of the menu: All, Vegetarian, Vegan, Gluten-free. `/?diet=vegan`
  shows only the vegan dishes.
- `tests/menu/test_dietary.py`.

Not in this issue: allergens (010). "Gluten-free" here is a promise about the whole dish; the
list of allergens a dish contains is a separate thing, and comes next.

## Before you start

Read:
- SPEC.md §5 (`Dish`: `is_vegetarian`, `is_vegan`, `is_gluten_free`) and §6 (the menu page:
  `?diet=`).
- CONTRIBUTING.md: Models (a rule about two fields goes into `clean()`), Views and templates
  (`{% include %}`, the query-count test), CSS.
- `docs/learn/how-a-django-request-works.md`: what arrives in the view as `request`.
- `docs/learn/templates-and-static-files.md`: how a template uses another one.
- [Django: Validating objects](https://docs.djangoproject.com/en/6.1/ref/models/instances/#validating-objects):
  `full_clean()` and `clean()`. Read up to "Saving objects".
- [Django: `HttpRequest.GET`](https://docs.djangoproject.com/en/6.1/ref/request-response/#django.http.HttpRequest.GET)
  and [`QueryDict.get()`](https://docs.djangoproject.com/en/6.1/ref/request-response/#django.http.QueryDict.get).

What you use from earlier issues: `Dish` and the `make_dish` fixture (003); `full_clean()` (002);
a `BooleanField` with a name for humans, and `list_filter` (008); the `menu` view, its
`{% regroup %}` and `{% empty %}`, and its query-count test (006); the dish page (007).

Words you'll meet:
- **Query string**: the end of a URL, after the `?`. In `/?diet=vegan` it is `diet=vegan`: a
  name, `=`, a value. Several pairs are joined with `&`: `?diet=vegan&page=2`.
- **`request.GET`**: the query string, read by Django into something that works like a
  dictionary (a `QueryDict`). For `/?diet=vegan`, `request.GET.get("diet")` is `"vegan"`.
- **Validation**: checking data before it is saved. A check that fails raises a
  `ValidationError`.
- **`clean()`**: the method of a model where you write your own checks, the ones that no single
  field can do alone.
- **Include**: a template that pulls another template into itself:
  `{% include "menu/badges.html" %}`.
- **Badge**: a small label next to a dish, here "Vegan" or "Gluten-free".
- **`aria-current`**: an HTML attribute that tells screen readers "this is the link you are on".
- **Parametrize** (in pytest): run the same test several times, each time with other values.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 009-dietary-tags
```

## Steps

### 1. Three yes/no fields on `Dish`

Open `menu/models.py` and add three fields to `Dish`, below `is_available`. The whole class now
reads:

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

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "dishes"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("dish_detail", args=[self.pk])
```

Why each piece is there:

- **`models.BooleanField`**: yes or no, `True` or `False`. The admin shows it as a checkbox.
- **`"vegetarian"`, the first argument**: the field's *verbose name*, the name humans read. As
  with `is_available` in 008, the admin labels the box "Vegetarian" instead of "Is vegetarian",
  and the admin filter of step 4 says "By vegetarian".
- **`default=False`**: a new dish has no tags until the staff tick them. When you migrate, the
  default also fills the new column for the dishes already in your database: none of them is
  vegan until somebody says so. For a guest with a diet, "not tagged" is the safe mistake.
- **`is_` at the start**: the name reads as a yes/no question: `if dish.is_vegan:`.
- **Three fields, not one "diet" field with a choice**: a dish can be vegan *and* gluten-free
  at the same time.

- [ ] `Dish` has `is_vegetarian`, `is_vegan` and `is_gluten_free`.

### 2. A migration with a name

Before you make the migration, ask Django what it *would* do. `--dry-run` prints and writes
nothing:

```sh
uv run python manage.py makemigrations menu --dry-run
```

```text
Migrations for 'menu':
  menu/migrations/0006_dish_is_gluten_free_dish_is_vegan_dish_is_vegetarian.py
    + Add field is_gluten_free to dish
    + Add field is_vegan to dish
    + Add field is_vegetarian to dish
```

Django makes the name up from the changes, and for three fields it gets long. Give it a better
one with `--name`:

```sh
uv run python manage.py makemigrations menu --name dietary_tags
```

```text
Migrations for 'menu':
  menu/migrations/0006_dietary_tags.py
    + Add field is_gluten_free to dish
    + Add field is_vegan to dish
    + Add field is_vegetarian to dish
```

- **`--name dietary_tags`** chooses the part of the file name after the number. A good name
  says what the migration is *for*, so `ls menu/migrations/` reads like a short history of the
  project.
- **The number, `0006`, is still Django's.** It keeps the migrations in order.

Open `menu/migrations/0006_dietary_tags.py`. It should read like this (the date in the first
line will be yours):

```python
# Generated by Django 6.1.3 on 2026-11-30 11:30

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("menu", "0005_dish_is_available"),
    ]

    operations = [
        migrations.AddField(
            model_name="dish",
            name="is_gluten_free",
            field=models.BooleanField(default=False, verbose_name="gluten-free"),
        ),
        migrations.AddField(
            model_name="dish",
            name="is_vegan",
            field=models.BooleanField(default=False, verbose_name="vegan"),
        ),
        migrations.AddField(
            model_name="dish",
            name="is_vegetarian",
            field=models.BooleanField(default=False, verbose_name="vegetarian"),
        ),
    ]
```

- **One `AddField` per field.** Django lists them in alphabetical order, not in the order of
  `models.py`. That is fine: the result is the same three columns.
- **`dependencies`**: this migration runs after `0005_dish_is_available`, the one from 008.

Now run it:

```sh
uv run python manage.py migrate
```

```text
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, menu, sessions
Running migrations:
  Applying menu.0006_dietary_tags... OK
```

- [ ] `menu/migrations/0006_dietary_tags.py` exists, and `migrate` applied it.

### 3. The vegan rule: `clean()`

Vegan means no animal products at all: no meat, no fish, no milk, no eggs. So a vegan dish is
always vegetarian too. A dish with "vegan" ticked and "vegetarian" not ticked is a mistake, and
a visible one: a vegetarian guest who taps the Vegetarian filter would not see that dish.

At the top of `menu/models.py`, add the `ValidationError` import. The imports now read:

```python
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
```

Then add this method at the end of `Dish`, below `get_absolute_url`:

```python
    def clean(self) -> None:
        if self.is_vegan and not self.is_vegetarian:
            raise ValidationError(
                {"is_vegetarian": "A vegan dish is vegetarian too: tick both."}
            )
```

Why each piece is there:

- **`clean()`** is a method every model has, and it does nothing until you write it. Django
  calls it when it validates an object, after checking each field on its own (the length of
  the name, the digits of the price…). It is the place for a rule about two fields
  (CONTRIBUTING.md, Models). It returns nothing, `-> None`: either it raises an error, or the
  dish is fine.
- **`raise ValidationError(...)`** means "this data is wrong, and here is why".
- **A dictionary, `{"is_vegetarian": "..."}`**: the key is a field name. It tells Django which
  field the message belongs to, so the admin shows it next to the Vegetarian checkbox, where
  the fix is. With a plain string, `ValidationError("...")`, the message would belong to no
  field and show at the top of the form.
- **Below `get_absolute_url`**: the order CONTRIBUTING.md asks for in a model: fields, `Meta`,
  `__str__`, `get_absolute_url`, then other methods.

Who calls `clean()`? Not `save()`. Django keeps two jobs apart:

- **`full_clean()` validates.** It checks every field, then calls your `clean()`, then checks
  `unique`, and raises one `ValidationError` with every problem it found. The admin's form
  calls it for you, before it saves.
- **`save()` only writes** to the database. It never calls `full_clean()` or `clean()`.

See the difference in the shell (`uv run python manage.py shell`). Pick one of your dishes;
here it is "Olives":

```pycon
>>> from menu.models import Dish
>>> olives = Dish.objects.get(name="Olives")
>>> olives.is_vegan = True
>>> olives.full_clean()
Traceback (most recent call last):
  ...
django.core.exceptions.ValidationError: {'is_vegetarian': ['A vegan dish is vegetarian too: tick both.']}
>>> olives.save()
>>> Dish.objects.get(name="Olives").is_vegan
True
>>> olives.is_vegetarian = True
>>> olives.full_clean()
>>> olives.save()
>>> Dish.objects.filter(is_vegetarian=True)
<QuerySet [<Dish: Olives>]>
```

- **`full_clean()` refused** the vegan-but-not-vegetarian olives. The error is a dictionary: the
  field, and its list of messages.
- **`save()` didn't care**: it wrote the wrong dish to the database anyway. Code that calls
  `save()` or `objects.create()` itself (the shell, a script, the `make_dish` fixture) skips
  your rule. The admin never does, because its form always runs `full_clean()` first. That is
  why the tests in step 9 call `full_clean()`.
- **With both ticked, `full_clean()` says nothing**: no error means the dish is valid.

- [ ] `Dish.clean()` refuses a vegan dish that isn't vegetarian.
- [ ] In the shell, `full_clean()` raised the error and `save()` didn't.

### 4. The diet filters in the admin

In `menu/admin.py`, in `DishAdmin`, replace the line `list_filter = ["is_available", "category"]`
with:

```python
    list_filter = [
        "is_available",
        "category",
        "is_vegetarian",
        "is_vegan",
        "is_gluten_free",
    ]
```

- **One filter per field.** The sidebar of the dish list gets "By vegetarian", "By vegan" and
  "By gluten-free", each with All, Yes and No. The titles come from the verbose names of step 1.
- **One item per line**: the list is too long for one line, and this is how `ruff format`
  writes it, with a comma after the last item too.

Start the server (`uv run python manage.py runserver`), open the admin, and go to Dishes:

1. Open a dish, tick **Vegan** only, and press **Save**. The admin says "Please correct the
   error below." and shows your message next to the **Vegetarian** box. Nothing was saved.
2. Tick **Vegetarian** too and save. This time it works.
3. On the list, click **Yes** under "By vegan" and look at the address bar: it ends in
   `?is_vegan__exact=1`. The admin's filters are plain links with a query string. You will
   build the same thing for guests in steps 6 and 7.

- [ ] The admin's dish list has the three new filters.
- [ ] The admin refused a vegan dish without "vegetarian", with the message next to the box.

### 5. Badges: one small template for two pages

The menu and the dish page both show the badges. Instead of writing the same `{% if %}`s twice,
put them in a template of their own and include it in both pages (CONTRIBUTING.md, Views and
templates).

Create `menu/templates/menu/badges.html`:

```django
{# The diet badges of one dish, on the menu and on the dish page. #}
{% if dish.is_vegan %}
  <span class="badge">Vegan</span>
{% elif dish.is_vegetarian %}
  <span class="badge">Vegetarian</span>
{% endif %}
{% if dish.is_gluten_free %}
  <span class="badge">Gluten-free</span>
{% endif %}
```

- **`{# ... #}`** is a template comment. Django drops it; the browser never sees it.
- **`{% elif %}`** ("else if"): a vegan dish shows "Vegan" only. "Vegan Vegetarian" would say
  the same thing twice, since a vegan dish is always vegetarian (step 3).
- **Gluten-free has its own `{% if %}`**: it goes with either. A dish can show "Vegan" and
  "Gluten-free".
- **Where does `dish` come from?** Not from this file. `{% include %}` gives the included
  template every variable the page has at that point (its *context*). In the menu's loop
  `{% for dish in section.list %}`, `dish` is the current dish; on the dish page, `dish` is the
  page's dish. Both pages call it `dish`, so one file works for both.
- **`<span>`, not `<p>`**: badges sit next to each other on one line, like words.

Now include it. In `menu/templates/menu/dish_detail.html`, add the `{% include %}` line below
the price. The whole file:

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
</article>
{% endblock %}
```

In `menu/templates/menu/menu.html`, add the same line inside `<div class="dish-text">`, below
the description:

```django
          <div class="dish-text">
            <h3 class="dish-name"><a href="{{ dish.get_absolute_url }}">{{ dish.name }}</a></h3>
            {% if dish.description %}<p class="muted">{{ dish.description }}</p>{% endif %}
            {% include "menu/badges.html" %}
          </div>
```

Step 7 shows the whole of `menu.html`, with this line in it.

- **`"menu/badges.html"`** is the path from a `templates/` folder, as in
  `render(request, "menu/menu.html", ...)`. Not just `"badges.html"`.

Reload the menu and a dish page: the dishes you tagged show their badges. They look like plain
words for now; step 8 styles them.

- [ ] `menu/badges.html` exists, and both pages include it.

### 6. The filter in the view: `?diet=`

Look at this address:

```text
http://127.0.0.1:8000/?diet=vegan
```

Everything before the `?` says *which page*: `/`, the menu. Everything after it is the
**query string**, `diet=vegan`: extra information for that page. Django matches the patterns
in `urls.py` against the path only, so `/` and `/?diet=vegan` both reach the `menu` view
(`path("", views.menu, name="home")`, from 006). The view finds the query string in
`request.GET`.

`request.GET` is a `QueryDict`, a kind of dictionary that Django builds from the query string.
You can build one yourself in the shell and try it:

```pycon
>>> from django.http import QueryDict
>>> query = QueryDict("diet=vegan")
>>> query
<QueryDict: {'diet': ['vegan']}>
>>> query.get("diet", "")
'vegan'
>>> query["diet"]
'vegan'
>>> empty = QueryDict("")
>>> empty.get("diet", "")
''
>>> empty["diet"]
Traceback (most recent call last):
  ...
django.utils.datastructures.MultiValueDictKeyError: 'diet'
>>> QueryDict("diet=chocolate").get("diet", "")
'chocolate'
```

- **`.get("diet", "")`** gives the value, or `""` when the URL has no `diet` at all. That is the
  plain `/`, the address the QR code will open.
- **`["diet"]`** with square brackets raises an error when `diet` is missing. In a view, that
  error is a crash, for every guest who opens the menu without a filter. Use `.get()` with a
  default.
- **Anybody can type anything after the `?`.** `?diet=chocolate` reaches the view just like
  that. The view has to decide what to do with values it doesn't know.

**Why links, and not a form that sends a POST?** A browser asks the server for something in
one of two main ways. A **GET** request *reads*: following a link is a GET, and everything it
asks for is in the URL. A **POST** request *changes something* on the server: saving a dish in
the admin is a POST, with the data inside the request, out of sight. Filtering the menu changes
nothing; it is another way of reading it. So it is a GET, and the URL tells the whole story: a
guest can bookmark `/?diet=vegan`, send it to a friend, reload it, or come back to it with the
Back button. After a POST, reloading asks "resend the form?", and the URL doesn't say what you
picked. (A form with `method="get"` would build the same URL; four fixed choices are simpler as
four links.)

Now the view. In `menu/views.py`, replace the `menu` function with this one (leave
`dish_detail` as it is):

```python
def menu(request: HttpRequest) -> HttpResponse:
    dishes = Dish.objects.select_related("category").order_by(
        "category__position", "category__name", "position", "name"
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
```

Why each piece is there:

- **`dishes` first, the filter after.** A QuerySet is a recipe that hasn't run yet (006).
  `dishes.filter(is_vegan=True)` makes a new recipe with one more condition (a `WHERE` in SQL).
  The database runs it once, when the template loops over it: one query for the dishes, with a
  filter or without.
- **An explicit `if`/`elif` chain.** Three values we know, each written out with its own field.
  It is easy to read, and easy to extend with a fourth diet later. Notice the spelling: the URL
  says `gluten-free`, with a hyphen, as people write it; the field is `is_gluten_free`, with
  underscores, as Python needs.
- **`else: diet = ""`.** Anything else (`?diet=chocolate`, `?diet=Vegan` with a capital, no
  `diet` at all) shows every dish, as SPEC.md §6 asks, and is then forgotten. The template only
  ever sees one of four values: `""`, `"vegetarian"`, `"vegan"`, `"gluten-free"`. Whatever a
  guest types after the `?`, it never comes back onto the page.
- **`"diet": diet` in the context.** The template needs it to mark the chosen link and to
  write "No vegan dishes yet." (step 7).
- **The comment** says what the URL may contain, for the next person who reads the view.

Try it: open <http://127.0.0.1:8000/?diet=vegan>. Only the dishes with a "Vegan" badge are
left. <http://127.0.0.1:8000/?diet=chocolate> shows everything.

- [ ] `/?diet=vegan` shows only vegan dishes; `/?diet=chocolate` shows all of them.

### 7. The filter links on the menu

Guests won't type `?diet=vegan` themselves: they need links. Replace everything in
`menu/templates/menu/menu.html` with:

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

{% if restaurant %}
  <footer class="restaurant-info muted">
    {% if restaurant.address %}<p>{{ restaurant.address }}</p>{% endif %}
    {% if restaurant.phone %}<p><a href="tel:{{ restaurant.phone }}">{{ restaurant.phone }}</a></p>{% endif %}
    {% if restaurant.opening_hours %}<p>{{ restaurant.opening_hours|linebreaksbr }}</p>{% endif %}
  </footer>
{% endif %}
{% endblock %}
```

Three things changed since 008: the `<nav>` at the top, the `{% include %}` from step 5, and
the message in `{% empty %}`.

- **`<nav class="diet-filter" aria-label="Filter by diet">`**: `<nav>` is the HTML element for
  a group of links. `aria-label` gives the group a name that screen readers announce.
- **`href="{% url 'home' %}?diet=vegan"`**: `{% url 'home' %}` gives the path, `/`, and the
  query string is written after it by hand. `{% url %}` only fills in the parts of the path
  that `urls.py` defines; it can't add a query string.
- **`aria-current="page"`** goes on the link of the filter that is on now, and on no other.
  Screen readers say "current page" for it, and step 8 uses the same attribute to colour it.
  `{% if not diet %}` marks "All": `diet` is `""` when there is no filter, and also for an
  unknown one, thanks to the `else` in the view.
- **`{% regroup %}` groups the filtered dishes.** A category with no vegan dishes gets no group,
  so its heading disappears too (SPEC.md §6: a category with no dishes to show is left out).
- **`{% empty %}`** runs when there are no groups at all. Before, that only happened on an empty
  menu; now it also happens when no dish matches the filter. `{% if diet %}` picks the message:
  "No vegan dishes yet." with a filter, "No dishes yet." without. `{{ diet }}` can only be one of
  the three values the view let through (step 6).

With the server running, open the menu and click each link. Watch the address bar, and the
terminal where `runserver` runs: each click is one GET request, query string included.

```text
[30/Nov/2026 12:40:48] "GET / HTTP/1.1" 200 2758
[30/Nov/2026 12:40:48] "GET /?diet=vegan HTTP/1.1" 200 1513
[30/Nov/2026 12:40:48] "GET /?diet=chocolate HTTP/1.1" 200 2758
```

`200` means "OK", and the last number is the size of the page in bytes. The vegan page is
smaller: fewer dishes. `/?diet=chocolate` is exactly as big as `/`: an unknown filter shows
everything. View the source of the vegan page (`Ctrl+U`, or `Cmd+Option+U` on a Mac):

```html
<nav class="diet-filter" aria-label="Filter by diet">
  <a href="/">All</a>
  <a href="/?diet=vegetarian">Vegetarian</a>
  <a href="/?diet=vegan" aria-current="page">Vegan</a>
  <a href="/?diet=gluten-free">Gluten-free</a>
</nav>
```

- [ ] The menu has the four filter links, and only the chosen one has `aria-current="page"`.
- [ ] A filter that matches no dish says so ("No vegan dishes yet.").

### 8. The CSS

Open `static/css/site.css`. First, two new colours. At the top, in the `:root` block, add two
lines below `--accent: #b4441b;`:

```css
  --accent: #b4441b;
  --diet: #2f5d1e;
  --diet-soft: #e6f2dc;
```

Every colour of the site lives in `:root` (CONTRIBUTING.md, CSS): to change the badge green
later, you change one line, and every rule that says `var(--diet)` follows.

Then add this block after the sold-out rules (they end with `.sold-out-label`), before
`/* The dish page (issue 007) */`:

```css
/* Diet badges and the filter (issue 009) */

.badge {
  display: inline-block;
  margin: 0.25rem 0.25rem 0 0;
  padding: 0.1rem 0.5rem;
  font-size: 0.75rem;
  color: var(--diet);
  background: var(--diet-soft);
  border-radius: 999px;
}

.diet-filter {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.diet-filter a {
  padding: 0.25rem 0.75rem;
  color: var(--ink);
  text-decoration: none;
  border: 1px solid var(--line);
  border-radius: 999px;
}

/* The filter that is on now. aria-current tells screen readers too. */
.diet-filter a[aria-current="page"] {
  color: var(--card);
  background: var(--accent);
  border-color: var(--accent);
}
```

- **`.badge`**: `display: inline-block` keeps the badges in the line, like words, but lets them
  have padding on every side. Dark green text (`--diet`) on light green (`--diet-soft`): small,
  but easy to read.
- **`border-radius: 999px`**: any radius bigger than half the height gives fully round ends.
  That is the "pill" shape, for the badges and for the filter links.
- **`.diet-filter`**: `display: flex` puts the links in a row; `flex-wrap: wrap` lets them go
  on to a second line on a narrow phone; `gap` is the space between them.
- **`.diet-filter a`**: each link becomes a pill with a thin border, without the underline.
- **`.diet-filter a[aria-current="page"]`**: an *attribute selector*. It matches only the `<a>`
  that has `aria-current="page"`. The link that looks chosen is exactly the one screen readers
  announce as current: one attribute does both jobs, so the two can never disagree.
  `var(--card)` is white and `var(--accent)` is the menu's red-brown, from `:root`.

Reload the menu: the badges are small green pills, and the chosen filter is filled in.

- [ ] The badges and the filter links are styled; the chosen filter stands out.

### 9. Tests

Create `tests/menu/test_dietary.py`:

```python
from collections.abc import Callable

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from menu.models import Category, Dish

pytestmark = pytest.mark.django_db


def test_a_vegan_dish_must_be_vegetarian_too(
    make_category: Callable[..., Category],
) -> None:
    dish = Dish(category=make_category(), name="Salad", price=7, is_vegan=True)

    with pytest.raises(ValidationError) as error:
        dish.full_clean()

    assert "is_vegetarian" in error.value.message_dict


def test_a_vegan_and_vegetarian_dish_is_fine(
    make_category: Callable[..., Category],
) -> None:
    dish = Dish(
        category=make_category(),
        name="Salad",
        price=7,
        is_vegan=True,
        is_vegetarian=True,
    )

    dish.full_clean()


def test_the_admin_explains_the_vegan_rule(
    admin_client: Client, make_category: Callable[..., Category]
) -> None:
    response = admin_client.post(
        "/admin/menu/dish/add/",
        {
            "category": make_category().pk,
            "name": "Salad",
            "price": "7.00",
            "position": 0,
            "is_available": "on",
            "is_vegan": "on",
        },
    )

    assert response.status_code == 200
    assert b"A vegan dish is vegetarian too" in response.content
    assert not Dish.objects.exists()


def test_the_menu_shows_the_badges(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Salad", is_vegetarian=True, is_vegan=True, is_gluten_free=True)
    make_dish(name="Margherita", is_vegetarian=True)

    content = client.get("/").content

    assert content.count(b'<span class="badge">Vegan</span>') == 1
    assert content.count(b'<span class="badge">Vegetarian</span>') == 1
    assert content.count(b'<span class="badge">Gluten-free</span>') == 1


@pytest.mark.parametrize(
    ("diet", "shown"),
    [
        ("vegetarian", {"Salad", "Margherita"}),
        ("vegan", {"Salad"}),
        ("gluten-free", {"Salad", "Steak"}),
        ("", {"Salad", "Margherita", "Steak"}),
        ("chocolate", {"Salad", "Margherita", "Steak"}),
    ],
)
def test_the_diet_filter(
    client: Client, make_dish: Callable[..., Dish], diet: str, shown: set[str]
) -> None:
    make_dish(name="Salad", is_vegetarian=True, is_vegan=True, is_gluten_free=True)
    make_dish(name="Margherita", is_vegetarian=True)
    make_dish(name="Steak", is_gluten_free=True)

    response = client.get("/", {"diet": diet})

    dishes = {dish.name for dish in response.context["dishes"]}
    assert dishes == shown


def test_the_chosen_filter_is_marked(client: Client) -> None:
    response = client.get("/", {"diet": "vegan"})

    assert b'href="/?diet=vegan" aria-current="page"' in response.content
    assert response.content.count(b'aria-current="page"') == 1


def test_the_filter_runs_no_extra_query(
    client: Client,
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    for _ in range(3):
        make_dish(is_vegetarian=True)

    with django_assert_num_queries(2):
        client.get("/", {"diet": "vegetarian"})
```

Run them:

```sh
uv run pytest tests/menu/test_dietary.py -v
```

```text
tests/menu/test_dietary.py::test_a_vegan_dish_must_be_vegetarian_too PASSED [  9%]
tests/menu/test_dietary.py::test_a_vegan_and_vegetarian_dish_is_fine PASSED [ 18%]
tests/menu/test_dietary.py::test_the_admin_explains_the_vegan_rule PASSED [ 27%]
tests/menu/test_dietary.py::test_the_menu_shows_the_badges PASSED        [ 36%]
tests/menu/test_dietary.py::test_the_diet_filter[vegetarian-shown0] PASSED [ 45%]
tests/menu/test_dietary.py::test_the_diet_filter[vegan-shown1] PASSED    [ 54%]
tests/menu/test_dietary.py::test_the_diet_filter[gluten-free-shown2] PASSED [ 63%]
tests/menu/test_dietary.py::test_the_diet_filter[-shown3] PASSED         [ 72%]
tests/menu/test_dietary.py::test_the_diet_filter[chocolate-shown4] PASSED [ 81%]
tests/menu/test_dietary.py::test_the_chosen_filter_is_marked PASSED      [ 90%]
tests/menu/test_dietary.py::test_the_filter_runs_no_extra_query PASSED   [100%]

============================== 11 passed in 0.39s ==============================
```

Seven test functions, eleven tests: `test_the_diet_filter` ran five times. That is
`parametrize`, explained below.

What the tests do:

- **`test_a_vegan_dish_must_be_vegetarian_too`**: `Dish(...)` makes a dish in memory only; it is
  never saved. `full_clean()` checks it, as the admin would. `pytest.raises(...) as error`
  catches the error so the test can look inside it: `error.value.message_dict` is the
  dictionary you saw in the shell in step 3. Finding `"is_vegetarian"` in it proves the message
  belongs to the right field.
- **`test_a_vegan_and_vegetarian_dish_is_fine`** has no `assert`. It passes when `full_clean()`
  raises nothing, and fails if it does. It makes sure the rule doesn't refuse good dishes too.
- **`test_the_admin_explains_the_vegan_rule`** sends the admin's "Add dish" form, as a browser
  would. A browser sends a ticked checkbox as `"on"` and leaves an unticked one out completely;
  that is why `is_vegetarian` is simply missing. `200` means the form came back with an error
  (a successful save is a `302` redirect, 002), the message is on the page, and no dish exists.
- **`test_the_menu_shows_the_badges`**: the salad is vegan and vegetarian, but shows only
  "Vegan" (the `{% elif %}`); the margherita shows "Vegetarian". One of each, exactly.
- **`@pytest.mark.parametrize`** runs `test_the_diet_filter` once per tuple in the list.
  `("diet", "shown")` names the two values in each tuple; pytest passes them to the test as
  arguments, like fixtures. One test function covers the three filters, no filter (`""`) and
  an unknown filter (`"chocolate"`), which must show everything. In the `-v` output each run
  has its own line, with a name in square brackets made from its values: `vegetarian-shown0`.
  A set has no short name, so pytest writes the argument's name and the run's number instead;
  the empty `diet` gives `[-shown3]`. When one case fails, you see which one.
  - **`client.get("/", {"diet": diet})`**: the test client builds the query string for you,
    `/?diet=vegan`.
  - **`response.context["dishes"]`** is the QuerySet the view gave the template, after the
    filter. The test compares *sets* of names: which dishes, not in what order.
- **`test_the_chosen_filter_is_marked`**: the exact HTML of the Vegan link, and `aria-current`
  only once on the page, so no other link is marked by mistake.
- **`test_the_filter_runs_no_extra_query`**: 2 queries with a filter (the restaurant, then the
  dishes), the same as 006's test without one. The filter is part of the dishes query, not a
  query of its own.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] `Dish` has `is_vegetarian`, `is_vegan` and `is_gluten_free`, all off by default, with the
      migration `0006_dietary_tags.py`.
- [ ] A vegan dish that isn't vegetarian is refused, with the message next to the Vegetarian
      box in the admin (test).
- [ ] The admin's dish list filters by each diet.
- [ ] The menu and the dish page show the badges, both from `menu/badges.html` (test).
- [ ] `/?diet=vegetarian`, `/?diet=vegan` and `/?diet=gluten-free` show only those dishes;
      anything else shows them all (test).
- [ ] Only the chosen filter link has `aria-current="page"` (test).
- [ ] The filter adds no query: the menu still runs 2 (test).
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 009-dietary-tags    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add dietary tags and the vegan rule to Dish`
2. `Filter dishes by diet in the admin`
3. `Show diet badges on the menu and the dish page`
4. `Filter the menu by diet`
5. `Test the dietary tags and the diet filter`
6. `Close 009 in the issue`

Commit the migration together with the model. Open a pull request in your fork (base: your
fork's `main`, not the original repository) titled "Dietary tags and the diet filter", with a
screenshot of the menu at `/?diet=vegan`: the Vegan link filled in, and the badges under the
dishes. `docs/workflow/git.md` has every step.

## Watch out

- **`save()` doesn't run `clean()`.** Only `full_clean()` does, and the admin calls it for you.
  A dish made in the shell or in a test with `objects.create()` can break the vegan rule
  without a word. To check a dish yourself, call `full_clean()`.
- **The key in `ValidationError({...})` must be a real field name.** With a typo,
  `{"is_vegeterian": ...}`, the admin crashes when the rule fails, with
  `ValueError: 'DishForm' has no field named 'is_vegeterian'.` The first test in step 9 fails
  too: it looks for `"is_vegetarian"`.
- **`{% url 'home' diet='vegan' %}` is an error.** `{% url %}` only fills in the path:
  `NoReverseMatch: Reverse for 'home' with keyword arguments '{'diet': 'vegan'}' not found.`
  Write `{% url 'home' %}?diet=vegan`.
- **`?diet=Vegan` shows every dish.** The view compares exactly, capitals included. The links
  always send lowercase, so only a hand-typed URL meets this, and it gets the whole menu.
- **The badges vanish, without an error?** `badges.html` reads a variable called `dish`. If the
  page calls it something else, `dish.is_vegan` is simply empty: a template prints nothing
  for a variable it doesn't know, it doesn't complain.
- **`{% include "badges.html" %}` fails** with `TemplateDoesNotExist: badges.html`. The name
  starts at a `templates/` folder: `"menu/badges.html"`.
- **Forgot `--name`?** If you haven't run `migrate` yet, delete the file Django wrote and run
  `makemigrations` again with `--name`. If you have, keep the long name: your database has
  already recorded the migration under it, and the name is only a label.

## Worked example

- [04, a request step by step](../docs/examples/04-a-request-step-by-step.md): after step 7,
  follow `/?diet=vegan` with `curl -i`: the request with its query string, the `200` status,
  and the filtered page that comes back.

## Further reading

- [Django: Validating objects](https://docs.djangoproject.com/en/6.1/ref/models/instances/#validating-objects):
  what `full_clean()` runs, in what order, and why `save()` doesn't.
- [Django: `Model.clean()`](https://docs.djangoproject.com/en/6.1/ref/models/instances/#django.db.models.Model.clean):
  raising an error for one field with a dictionary, as in step 3.
- [Django: `HttpRequest.GET`](https://docs.djangoproject.com/en/6.1/ref/request-response/#django.http.HttpRequest.GET):
  what the view reads in step 6, and the `QueryDict` methods below it.
- [Django: the `include` tag](https://docs.djangoproject.com/en/6.1/ref/templates/builtins/#include):
  how the included template gets the page's variables.
- [Django: the `regroup` tag](https://docs.djangoproject.com/en/6.1/ref/templates/builtins/#regroup):
  why the dishes must come sorted by category, filtered or not.
- [Django: `ModelAdmin.list_filter`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.list_filter):
  the admin's sidebar filters from step 4.
- [MDN: What is a URL?](https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics/What_is_a_URL#parameters):
  the parts of an address, and the parameters after the `?`.
- [MDN: Sending form data, the GET method](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Forms/Sending_and_retrieving_form_data#the_get_method):
  GET and POST side by side, and when to use which.
- [MDN: `aria-current`](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-current):
  the attribute behind the chosen filter, and its other values.
- [pytest: How to parametrize tests](https://docs.pytest.org/en/stable/how-to/parametrize.html):
  `@pytest.mark.parametrize`, and how pytest names each run.
