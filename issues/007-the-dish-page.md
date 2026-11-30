# The dish page: a URL for every dish, and a 404 for the rest

Status: todo · Opened: 2026-11-30 · Milestone: M2 · Depends on: 006

## Why

On the menu, each dish is a small card with an 80-pixel photo. A guest who wonders what is on
the Diavola wants to tap it and see the big photo and the whole description. So every dish
gets its own page, at its own URL: `/dishes/3/` (SPEC.md §6). A URL for a dish that doesn't
exist, because it was deleted or someone mistyped the number, must answer "Not Found" (404),
not crash.

This issue finishes what part 3 of the Django tutorial teaches: a URL with a part that changes
(`<int:pk>`), `get_object_or_404()`, and links built from names instead of typed paths. It adds
`get_absolute_url()`, which keeps a dish's address in one place and gives the admin a
"View on site" button for free.

## What you'll build

- `Dish.get_absolute_url()`: a dish's address, `/dishes/3/`, written once, in the model.
- The `dish_detail` view at `/dishes/<id>/`, URL name `dish_detail`, with a 404 for a dish that
  doesn't exist.
- The template `menu/templates/menu/dish_detail.html`: a link back to the menu, the big photo,
  the category, the name, the price and the description.
- A link from each dish's name on the menu to its page.
- A "View on site" button on each dish in the admin.
- CSS for the dish page, and `tests/menu/test_dish_page.py`.

Not in this issue: "Sold out today" on the dish page (008), dietary badges (009), allergens
(010).

## Before you start

You have finished 006: `/` shows the menu, and your database has the demo menu from its step 4.

Read:
- SPEC.md §6: the `/dishes/<id>/` row of the screens table.
- CONTRIBUTING.md: Models (where `get_absolute_url` goes in a class), Views and templates
  (links with `{% url %}`, never a typed path).
- `docs/learn/how-a-django-request-works.md`: "config/urls.py, then menu/urls.py: which view?"
  and "Status codes".
- [Django tutorial, part 3](https://docs.djangoproject.com/en/6.1/intro/tutorial03/#raising-a-404-error),
  from "Raising a 404 error" to "Removing hardcoded URLs in templates". You can skip
  "Namespacing URL names": we have one app.
- [Django: `get_absolute_url()`](https://docs.djangoproject.com/en/6.1/ref/models/instances/#get-absolute-url).

What you use from earlier issues: `Dish` and its `category` (003) and `photo` (004); the `menu`
view, `menu/urls.py`, `menu.html` with its `id="category-<pk>"` headings, and the `.price` and
`.muted` CSS rules (006); `select_related` and `django_assert_num_queries` (006); the fixtures
`make_category`, `make_dish` and `make_photo`, and pytest-django's `admin_client` (002).

Words you'll meet:
- **Path converter**: the `<int:pk>` in a URL pattern. It marks a part of the URL that changes,
  here a whole number, and hands it to the view as the argument `pk`.
- **404 Not Found**: the status code for "there is nothing at this address".
- **`reverse()`**: the Python twin of `{% url %}`. It turns a URL name, and the values for its
  changing parts, into a path: `reverse("dish_detail", args=[3])` is `"/dishes/3/"`.
- **Fragment**: the part of a URL after `#`, as in `/#category-2`. The browser scrolls to the
  element with that `id`. The server never even sees it.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 007-the-dish-page
```

## Steps

### 1. Every dish gets an address

Open `menu/models.py`. Add `reverse` to the imports at the top, which become:

```python
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
```

Then add a `get_absolute_url` method to `Dish`, below `__str__`. The whole `Dish` class becomes:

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

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "dishes"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("dish_detail", args=[self.pk])
```

Why each piece is there:

- **`get_absolute_url`** is a name Django knows: "the address of the page that shows this
  object". Templates call it, and the admin looks for it to draw "View on site" (step 5). If
  the address ever changes, you change this one line.
- **`reverse("dish_detail", args=[self.pk])`** builds the path from the URL's *name*, like
  `{% url %}` does in a template. `args=[self.pk]` fills in the `<int:pk>` part. The URL called
  `dish_detail` doesn't exist yet; step 3 adds it.
- **Below `__str__`**: fields, `Meta`, `__str__`, then `get_absolute_url` (CONTRIBUTING.md,
  Models). ruff checks the order (rule DJ012).
- **No migration.** A method is not a column. Check:

```sh
uv run python manage.py makemigrations
```

```text
No changes detected
```

- [ ] `Dish.get_absolute_url` returns `reverse("dish_detail", args=[self.pk])`.

### 2. The view

Replace everything in `menu/views.py` with:

```python
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from menu.models import Dish, Restaurant


def menu(request: HttpRequest) -> HttpResponse:
    dishes = Dish.objects.select_related("category").order_by(
        "category__position", "category__name", "position", "name"
    )
    return render(
        request,
        "menu/menu.html",
        {"restaurant": Restaurant.objects.first(), "dishes": dishes},
    )


def dish_detail(request: HttpRequest, pk: int) -> HttpResponse:
    dish = get_object_or_404(Dish.objects.select_related("category"), pk=pk)
    return render(request, "menu/dish_detail.html", {"dish": dish})
```

The `menu` view is unchanged. New: `get_object_or_404` in the second import line, and the
`dish_detail` view.

- **`pk: int`**: the number from the URL arrives as an argument, with the same name as in the
  pattern (step 3). It is already an `int`: the path converter turned `"3"` into `3`.
- **`get_object_or_404(..., pk=pk)`**: "get the dish with this `pk`, or answer 404 Not Found".
  It is a shortcut for `Dish.objects.get(pk=pk)` inside a `try`, with
  `except Dish.DoesNotExist: raise Http404`, as tutorial part 3 shows. A plain `get()` on a
  missing dish raises `DoesNotExist`, and the guest gets a 500 Server Error: a crash, for
  something that is not a bug.
- **`Dish.objects.select_related("category")`**: `get_object_or_404` takes a model *or* a
  QuerySet. The page shows the category's name and links back to its section, so the category
  comes in the same query, as on the menu. One query for the whole page (a test counts it).
- **`{"dish": dish}`**: in the template, the dish is called `dish`.

- [ ] `menu/views.py` has `dish_detail`.

### 3. The URL

Replace everything in `menu/urls.py` with:

```python
from django.urls import path

from menu import views

urlpatterns = [
    path("", views.menu, name="home"),
    path("dishes/<int:pk>/", views.dish_detail, name="dish_detail"),
]
```

- **`"dishes/<int:pk>/"`** matches `/dishes/3/` and `/dishes/42/`, not `/dishes/pizza/`.
  `int` is the converter: only digits match, and the view gets them as a Python `int`. `pk` is
  the name of the argument the view receives.
- **The slash at the end**: Django's URLs end with `/`. A guest who types `/dishes/3` gets a
  redirect to `/dishes/3/` ("301 Moved Permanently"); Django's `APPEND_SLASH` setting does it.
- **`name="dish_detail"`**: the name that `get_absolute_url` reverses, and the one in SPEC.md
  §6.

Now `reverse()` has something to find. Try it in the shell (`uv run python manage.py shell`):

```pycon
>>> from django.urls import reverse
>>> from menu.models import Dish
>>> reverse("dish_detail", args=[3])
'/dishes/3/'
>>> reverse("home")
'/'
>>> dish = Dish.objects.get(name="Margherita")
>>> dish.pk
3
>>> dish.get_absolute_url()
'/dishes/3/'
```

Your Margherita may have another `pk`; its address follows.

- [ ] `menu/urls.py` has the `dish_detail` pattern.

### 4. The template

Create `menu/templates/menu/dish_detail.html`:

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
  {% if dish.description %}<p>{{ dish.description|linebreaksbr }}</p>{% endif %}
</article>
{% endblock %}
```

- **The header is a way back.** `{% url 'home' %}` gives `/`, and `#category-{{ ... }}` adds a
  fragment: `/#category-2`. The browser opens the menu and scrolls to the element with
  `id="category-2"`: the dish's category heading, from 006. The guest lands where they left,
  not at the top of a long menu.
- **`&larr;`** is an HTML *entity*, a name for a character: the left arrow, ←.
- **`{{ dish.category.name }}`** follows the foreign key. `select_related` already loaded the
  category, so this costs no query.
- **`<article>`** wraps a piece of content that makes sense on its own: one dish.
- **`alt="{{ dish.name }}"`**: here the photo is the reason the guest came, so it gets a text
  for screen readers. On the menu (006) it was decoration next to the name, so `alt=""` there.
  No `loading="lazy"`: it is the first thing on the page, wanted at once.
- **`{{ dish.description|linebreaksbr }}`**: on its own page, the description keeps the line
  breaks the staff typed, and it is escaped like every `{{ }}`.

Find the `pk` of a dish from your demo menu: open the dish in the admin, and read the number in
the address bar, `/admin/menu/dish/3/change/`. Then open <http://127.0.0.1:8000/dishes/3/>
(with your number). The page shows the back link, the photo at its own size, "Pizzas", the
name, the price and the description. Step 6 styles it.

Now three addresses that are wrong on purpose:

1. <http://127.0.0.1:8000/dishes/999/>, a number no dish has:

   ```text
   Page not found (404)
   No Dish matches the given query.

   Raised by: menu.views.dish_detail

   Using the URLconf defined in config.urls, Django tried these URL patterns, in this order:

       1. [name='home']
       2. dishes/<int:pk>/ [name='dish_detail']

   The current path, dishes/999/, matched the last one.
   ```

   The URL matched and the view ran ("Raised by"); `get_object_or_404` found no dish.

2. <http://127.0.0.1:8000/dishes/pizza/>, not a number:

   ```text
   Page not found (404)

   Using the URLconf defined in config.urls, Django tried these URL patterns, in this order:

       1. [name='home']
       2. dishes/<int:pk>/ [name='dish_detail']
       3. admin/ [namespace='admin']
       4. ^media/(?P<path>.*)$

   The current path, dishes/pizza/, didn’t match any of these.
   ```

   `<int:pk>` refused "pizza", no other pattern matched, and no view ran at all.

3. <http://127.0.0.1:8000/dishes/3>, without the last slash: the browser ends up on
   `/dishes/3/`.

The terminal tells the same story:

```text
[30/Nov/2026 12:44:13] "GET /dishes/3/ HTTP/1.1" 200 710
Not Found: /dishes/999/
[30/Nov/2026 12:44:13] "GET /dishes/999/ HTTP/1.1" 404 2804
Not Found: /dishes/pizza/
[30/Nov/2026 12:44:13] "GET /dishes/pizza/ HTTP/1.1" 404 2977
[30/Nov/2026 12:54:21] "GET /dishes/3 HTTP/1.1" 301 0
```

These yellow pages exist because `DJANGO_DEBUG=true` in your `.env`. With debug off, a guest
gets a short "Not Found" page with none of these details.

- [ ] `/dishes/<pk>/` shows a dish; `/dishes/999/` and `/dishes/pizza/` are 404s.

### 5. Links: from the menu, and from the admin

Guests don't type URLs; they tap. Replace everything in `menu/templates/menu/menu.html` with:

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
{% regroup dishes by category as sections %}
{% for section in sections %}
  <section class="category" aria-labelledby="category-{{ section.grouper.pk }}">
    <h2 id="category-{{ section.grouper.pk }}">{{ section.grouper.name }}</h2>
    <ul class="dishes">
      {% for dish in section.list %}
        <li class="dish">
          {% if dish.photo %}
            <img class="dish-photo" src="{{ dish.photo.url }}" alt="" width="80" height="80" loading="lazy">
          {% endif %}
          <div class="dish-text">
            <h3 class="dish-name"><a href="{{ dish.get_absolute_url }}">{{ dish.name }}</a></h3>
            {% if dish.description %}<p class="muted">{{ dish.description }}</p>{% endif %}
          </div>
          <p class="price">€{{ dish.price }}</p>
        </li>
      {% endfor %}
    </ul>
  </section>
{% empty %}
  <p>No dishes yet.</p>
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

One line changed: the dish's name is now a link,
`<h3 class="dish-name"><a href="{{ dish.get_absolute_url }}">{{ dish.name }}</a></h3>`.

- **`{{ dish.get_absolute_url }}` has no brackets.** In a template you call a method by writing
  its name; Django calls it for you. With brackets, the page fails with a
  `TemplateSyntaxError` (see Watch out).
- **Why not `{% url 'dish_detail' dish.pk %}`?** It gives the same path. `get_absolute_url`
  keeps the address in one place, the model, and the admin uses that same method.
- **The link costs no query.** The path is built from `dish.pk`, which the menu already has:
  006's query-count test still says 2.

Reload the menu: each dish name is a link, in the accent colour and underlined until step 6.
Tap one, then "Back to the menu": you land on that dish's category.

Now open any dish in the admin. At the top right, next to "History", there is a new
**View on site** button. Its link points to a small admin page, `/admin/r/.../3/`, that asks the
dish for `get_absolute_url()` and redirects you there. The admin draws the button for every
model that has a `get_absolute_url` method: open a category, and there is none.

- [ ] Each dish's name on the menu links to its page.
- [ ] The admin's dish page has a working "View on site" button.

### 6. The CSS

Open `static/css/site.css` and add this **below the `.price` rule, above the
`.restaurant-info` rule**:

```css
/* The dish name is a link, but looks like a heading until you hover it. */
.dish-name a {
  color: inherit;
  text-decoration: none;
}

.dish-name a:hover {
  text-decoration: underline;
}

/* The dish page (issue 007) */

.dish-detail-photo {
  width: 100%;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  border-radius: var(--radius);
}

.dish-detail h1 {
  margin: 0.25rem 0;
}

.dish-detail .price {
  font-size: 1.25rem;
}
```

- **`.dish-name a`**: links get the accent colour and an underline (from the `a` rule at the
  top of the file). Here `color: inherit` takes the heading's colour instead, and
  `text-decoration: none` removes the underline, so the menu still reads like a menu.
- **`.dish-name a:hover`**: `:hover` means "while the mouse is over it". The underline comes
  back, so a laptop user sees it is a link. On a phone there is no mouse; the name is simply
  tappable.
- **`.dish-detail-photo`**: as wide as the page's column (`width: 100%`), and
  `aspect-ratio: 4 / 3` makes the height follow the width: 3 high for every 4 wide.
  `object-fit: cover` crops instead of squashing, as on the menu.
- **`.dish-detail h1`** brings the name close to the category above it and the price below it.
- **`.dish-detail .price`**: the `.price` rule from 006 still applies (bold, on one line); this
  one makes the price bigger, but only inside the dish page.

Reload a dish page in your browser's phone view (006, step 5): the photo fills the width in a
4:3 frame with rounded corners, then the category in grey, the name, the price and the
description. On the menu, the dish names look like headings again, and are underlined while
your mouse is over them.

- [ ] The dish page has the big photo, and the menu's dish names don't look like plain links.

### 7. Tests

Create `tests/menu/test_dish_page.py`:

```python
from collections.abc import Callable
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from menu.models import Category, Dish

pytestmark = pytest.mark.django_db


def test_the_dish_page_shows_the_dish(
    client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
    make_photo: Callable[..., SimpleUploadedFile],
) -> None:
    dish = make_dish(
        category=make_category(name="Pizzas"),
        name="Margherita",
        description="Tomato, mozzarella, basil",
        price=Decimal("8.50"),
        photo=make_photo("margherita.jpg"),
    )

    response = client.get(f"/dishes/{dish.pk}/")

    assert response.status_code == 200
    for text in ["Pizzas", "Margherita", "Tomato, mozzarella, basil", "€8.50"]:
        assert text.encode() in response.content
    assert f'src="{dish.photo.url}"'.encode() in response.content


def test_a_dish_that_does_not_exist_is_a_404(client: Client) -> None:
    response = client.get("/dishes/999/")

    assert response.status_code == 404


def test_the_menu_links_to_each_dish(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()

    response = client.get("/")

    assert f'href="/dishes/{dish.pk}/"'.encode() in response.content


def test_the_dish_page_links_back_to_its_category(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()

    response = client.get(dish.get_absolute_url())

    assert f'href="/#category-{dish.category.pk}"'.encode() in response.content


def test_the_admin_has_a_view_on_site_link(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()

    response = admin_client.get(f"/admin/menu/dish/{dish.pk}/change/")

    assert b"View on site" in response.content


def test_the_dish_page_runs_one_query(
    client: Client,
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    dish = make_dish()

    # The dish and its category, together.
    with django_assert_num_queries(1):
        client.get(dish.get_absolute_url())
```

Run them:

```sh
uv run pytest tests/menu/test_dish_page.py -v
```

```text
tests/menu/test_dish_page.py::test_the_dish_page_shows_the_dish PASSED   [ 16%]
tests/menu/test_dish_page.py::test_a_dish_that_does_not_exist_is_a_404 PASSED [ 33%]
tests/menu/test_dish_page.py::test_the_menu_links_to_each_dish PASSED    [ 50%]
tests/menu/test_dish_page.py::test_the_dish_page_links_back_to_its_category PASSED [ 66%]
tests/menu/test_dish_page.py::test_the_admin_has_a_view_on_site_link PASSED [ 83%]
tests/menu/test_dish_page.py::test_the_dish_page_runs_one_query PASSED   [100%]

============================== 6 passed in 0.31s ===============================
```

What the tests prove:

- **The page shows the dish**: the category's name (through the foreign key), the name, the
  description, the price in euros and the photo. The `for` loop checks four texts with one
  `assert` line; `.encode()` turns each one into bytes, as `response.content` is bytes.
- **A missing dish is a 404**, not a 500: `get_object_or_404` at work. The test database is
  empty, so dish 999 can't exist.
- **The menu links to each dish** with the exact path, `href="/dishes/<pk>/"`. The f-string
  puts the real `pk` in.
- **The back link** points to `/#category-<pk>`, the `id` of the category's heading on the menu.
  This test visits `dish.get_absolute_url()` instead of typing the path, so it also proves the
  method and the URL pattern agree.
- **`admin_client`** is a test browser already logged in as a superuser (002). The admin draws
  "View on site" only because `Dish` has `get_absolute_url`.
- **One query** for the dish and its category. Remove `select_related("category")` from
  `dish_detail` and run the test:

  ```text
  E               Failed: Expected to perform 1 queries but 2 were done (add -v option to show queries)
  ```

  The second query is the template reading `dish.category`. Put it back.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] `Dish.get_absolute_url()` gives `/dishes/<pk>/`, and the admin has "View on site" (test).
- [ ] `/dishes/<pk>/` shows the dish: photo, category, name, price, description (test).
- [ ] A dish that doesn't exist is a 404 (test).
- [ ] The menu links each dish to its page, and the page links back to its category (test).
- [ ] The dish page runs 1 query (test).
- [ ] The dish page looks right in the browser's phone view.
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 007-the-dish-page    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add the dish page`
2. `Link the dishes on the menu to their pages`
3. `Style the dish page`
4. `Test the dish page`
5. `Close 007 in the issue`

The first commit holds steps 1 to 4: `get_absolute_url`, the view, the URL and the template are
one feature, and none of them shows anything alone. Open a pull request **in your fork** (base: your fork's `main`, not the original
repository) titled "The dish page", with a screenshot of a dish page in your browser's phone
view. `docs/workflow/git.md` has every step.

## Watch out

- **`{{ dish.get_absolute_url() }}` is an error.** Templates call methods without brackets:
  with them, the menu fails with `TemplateSyntaxError: ... Could not parse the remainder: '()'
  from 'dish.get_absolute_url()'`.
- **The names must match, letter for letter.** `reverse("dish_detail", ...)` looks for
  `name="dish_detail"` in `menu/urls.py`. With a typo, the menu fails with `NoReverseMatch:
  Reverse for 'dish_detail' not found. 'dish_detail' is not a valid view function or pattern
  name.`
- **The view's argument is called `pk`, like `<int:pk>`.** Write `def dish_detail(request,
  dish_id)` and every dish page fails with `TypeError: dish_detail() got an unexpected keyword
  argument 'pk'`.
- **`Dish.objects.get(pk=pk)` is not a 404.** For a missing dish it raises `DoesNotExist`, a
  500 Server Error. `get_object_or_404` turns it into the right answer.
- **The back link needs 006's `id`.** If the menu's headings lose `id="category-..."`, the
  link still opens the menu, but at the top: a fragment that matches nothing is silently
  ignored.
- **No "View on site" button?** The method must be called exactly `get_absolute_url`, and be
  inside the `Dish` class, indented like `__str__`.

## Worked example

- [04, a request step by step](../docs/examples/04-a-request-step-by-step.md): after step 4,
  ask for a dish that exists and one that doesn't with `curl -i`, compare the 200 and the 404
  status lines, and see that the `#category-2` part of a URL never reaches the server.

## Further reading

- [Django tutorial, part 3](https://docs.djangoproject.com/en/6.1/intro/tutorial03/#raising-a-404-error):
  `Http404`, `get_object_or_404()` and `{% url %}`, on the poll app.
- [Django tutorial, part 4](https://docs.djangoproject.com/en/6.1/intro/tutorial04/#use-generic-views-less-code-is-better):
  the same detail page written as a `DetailView`, a generic class-based view. We keep
  functions (SPEC.md §2 #5), but it is good to recognise one.
- [Django: Path converters](https://docs.djangoproject.com/en/6.1/topics/http/urls/#path-converters):
  `int`, `str`, `slug` and the others.
- [Django: `get_object_or_404()`](https://docs.djangoproject.com/en/6.1/topics/http/shortcuts/#get-object-or-404):
  with a model or a QuerySet, as in this view.
- [Django: `get_absolute_url()`](https://docs.djangoproject.com/en/6.1/ref/models/instances/#get-absolute-url):
  why it is better than building URLs in templates.
- [Django: `reverse()`](https://docs.djangoproject.com/en/6.1/ref/urlresolvers/#reverse): from a
  URL name back to a path, in Python code.
- [Django: `ModelAdmin.view_on_site`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.view_on_site):
  the "View on site" button, and how to turn it off.
- [MDN: URI fragment](https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Fragment):
  what the part after `#` does, and why the server never sees it.
- [MDN: `aspect-ratio`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/aspect-ratio):
  a box whose height follows its width.
- [MDN: 404 Not Found](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/404):
  the status code, from the browser's side.
