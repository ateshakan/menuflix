# The menu page: your first view, URL and template

Status: todo · Opened: 2026-11-30 · Milestone: M2 · Depends on: 004, 005

## Why

So far everything happened in the admin, and guests never see the admin. They scan the QR code
on the table and land on `/`, where the skeleton still shows a placeholder: "The menu arrives
with issue 006". This is that issue. The guest gets the restaurant's name at the top, each
category with its dishes, prices and photos, and the address, phone number and opening hours at
the bottom (SPEC.md §6).

It is also your first **view**, **URL pattern** and **template**, the three pieces behind every
Django page. Part 3 of the Django tutorial builds them in the same order for its poll app. The
dish page (007) and the table card (011) repeat the pattern, so take your time here.

## What you'll build

- `menu/views.py` with the `menu` view: one query for the dishes with their categories, one for
  the restaurant.
- `menu/urls.py`, plugged into the project's URLs with `include()`. The page lives at `/` and
  keeps the URL name `home`.
- The template `menu/templates/menu/menu.html`: the restaurant at the top, one heading per
  category, one card per dish, the restaurant's details at the bottom.
- The card layout in `static/css/site.css`, made for phones first.
- `tests/menu/test_menu_page.py`, with a test that counts the database queries.

Not in this issue: the dish page and the links to it (007), sold out (008), dietary badges and
the diet filter (009), allergens (010). The placeholder (`config/views.py` and
`templates/home.html`) goes away.

## Before you start

You have finished 004 and 005: dishes can have a photo, and the restaurant's details are in the
admin.

Read:
- SPEC.md §2 #5 (function-based views) and #6 (plain CSS); §6 (the menu page).
- CONTRIBUTING.md: Views and templates, CSS, Tests.
- `docs/learn/how-a-django-request-works.md`: what happens between typing a URL and seeing the
  page. This issue builds every station of that trip.
- `docs/learn/templates-and-static-files.md`: blocks, variables, tags, filters, autoescaping,
  and the CSS primer.
- `docs/learn/models-migrations-and-querysets.md`: "A QuerySet is a question you haven't asked
  yet" and "The N+1 problem".
- [Django tutorial, part 3](https://docs.djangoproject.com/en/6.1/intro/tutorial03/), up to
  "Raising a 404 error". Same steps, on polls instead of dishes.
- [Django: the `regroup` tag](https://docs.djangoproject.com/en/6.1/ref/templates/builtins/#regroup):
  the one template tag here the tutorial doesn't show.

What you use from earlier issues: `templates/base.html` and `static/css/site.css` (001);
`Category` and its `position` (002); `Dish` with its `category`, `price` and `position` (003);
`Dish.photo` and the `/media/` URLs that `runserver` serves (004); `Restaurant`, a single row
(005); the fixtures `make_category`, `make_dish`, `make_photo` and `make_restaurant` in
`tests/conftest.py`.

Words you'll meet:
- **Request and response**: the browser sends a *request* ("give me `/`"). Django sends back a
  *response*: the HTML, with a **status code**: 200 "OK", 404 "Not Found", 500 "Server Error".
- **View**: a Python function that takes the request and returns the response. Ours reads the
  database and fills in a template.
- **URLconf**: a list of URL patterns, `urlpatterns`, in a `urls.py`. Django tries them in order
  and calls the view of the first one that matches.
- **Template**: an HTML file with gaps. `{{ variable }}` prints a value; `{% tag %}` does
  something, like a loop or an `if`. The view hands it a **context**: a dictionary of the
  values it may use.
- **Filter**: a small change to a value, after a `|`: `{{ restaurant.name|default:"Our menu" }}`.
- **JOIN**: SQL for "read two tables in one go, matching their rows": each dish with its
  category.
- **CSS grid**: a way to lay out the parts of a box in columns.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 006-the-menu-page
```

## Steps

### 1. The view

Create `menu/views.py` (002 deleted the empty one Django made; here it comes back):

```python
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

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
```

Why each piece is there:

- **`def menu(request: HttpRequest) -> HttpResponse:`**: a view is a plain function. Django calls
  it with the request (which URL, which browser, which cookies) and expects a response back.
  The type hints say exactly that (CONTRIBUTING.md, Type hints). SPEC.md §2 #5: functions, not
  classes.
- **`Dish.objects.select_related("category")`**: every dish, and each dish's category loaded
  in the *same* query, with a JOIN. Without it Django loads only the dishes; then, the first
  time the template reads `dish.category`, it runs one more query for that one category. One
  query for 40 dishes, then 40 more: that is the **N+1 problem**, and a test in step 7 guards
  against it.
- **`.order_by("category__position", "category__name", "position", "name")`**: the double
  underscore follows the foreign key. `category__position` means "the position of this dish's
  category". So the dishes come grouped by category, in menu order (Starters before Pizzas),
  and inside a category by their own position, then name. `order_by()` *replaces* the
  `Meta.ordering` of `Dish`, so `"position", "name"` are repeated at the end.
- **`Restaurant.objects.first()`**: the one restaurant (SPEC.md §2 #1), or `None` while nobody
  has filled it in. The template copes with `None` (step 3).
- **`render(request, "menu/menu.html", {...})`**: the shortcut from tutorial part 3. It loads
  the template, fills it in with the dictionary (the context), and returns an `HttpResponse`
  holding the HTML.
- **Nothing reaches the database on the `dishes = ...` line.** A QuerySet is lazy: it is a
  description of a query. The query runs when the template loops over it.

**Why ask for dishes, and not for categories?** The obvious menu loops over the categories and,
inside each one, over `category.dishes.all`. That has two problems:

- It runs one more query *per category*: N+1 again.
- A category without dishes (Drinks, before anyone adds a drink) would show an empty heading.
  SPEC.md §6 says to leave it out. And in 009, when a guest asks for vegan dishes only, every
  category without a vegan dish must disappear too.

So the view asks one question: "which dishes go on the menu, in which order?". The template
then cuts that sorted list into one group per category, with `{% regroup %}` (step 3). A
category only appears if at least one of its dishes is in the list. When 009 filters the menu,
it adds one `.filter()` to `dishes`, and the empty categories disappear by themselves.

- [ ] `menu/views.py` has the `menu` view.

### 2. The URLs

A view does nothing until a URL points to it. Each app keeps its own list of URLs, and the
project's list includes it. Create `menu/urls.py`:

```python
from django.urls import path

from menu import views

urlpatterns = [
    path("", views.menu, name="home"),
]
```

Then replace everything in `config/urls.py` with:

```python
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

# The titles of the admin pages. Set before `urlpatterns`, like everything that
# changes `admin.site`.
admin.site.site_header = "Menuflix admin"
admin.site.site_title = "Menuflix admin"
admin.site.index_title = "Manage the menu"

urlpatterns = [
    path("", include("menu.urls")),
    path("admin/", admin.site.urls),
]

# Serve the uploaded photos from MEDIA_ROOT. static() does it only while DEBUG is on:
# it is for your laptop, not for a real server.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

Three things changed: `include` joined `path` in the imports, `path("", views.home, ...)`
became `path("", include("menu.urls"))`, and the `from config import views` line is gone,
because the placeholder goes now. Delete it:

```sh
rm config/views.py templates/home.html
```

Why each piece is there:

- **`path("", views.menu, name="home")`**: the pattern `""` matches the site's root, `/`
  (Django drops the first `/` before it compares). `views.menu` has no brackets: you hand
  Django the function, and Django calls it for each request.
- **`name="home"`**: a name for the URL. Templates link with `{% url 'home' %}` instead of
  typing `/` (CONTRIBUTING.md). `base.html` already does: the placeholder had the same name, so
  every link to it keeps working.
- **`include("menu.urls")`**: "for the URLs that start with `""` (all of them), look in
  `menu/urls.py` as well". Django tries the menu's patterns first, then `admin/`. The project
  file stays short however many pages the app gets.
- **No `app_name`.** Tutorial part 3 adds `app_name = "polls"` and writes
  `{% url 'polls:detail' %}`. We have one app, so the names stay short.

Start the server and open <http://127.0.0.1:8000/>:

```sh
uv run python manage.py runserver
```

You get a yellow error page, **TemplateDoesNotExist at /**, and the terminal says:

```text
Internal Server Error: /
Traceback (most recent call last):
  ...
django.template.exceptions.TemplateDoesNotExist: menu/menu.html
[30/Nov/2026 12:41:02] "GET / HTTP/1.1" 500 77763
```

That is good news. The URL found the view, the view ran, and it asked for a template that
doesn't exist yet. Scroll down the yellow page to the "Template-loader postmortem": it lists
every place Django looked.

```text
Django tried loading these templates, in this order:

Using engine django:
    * django.template.loaders.filesystem.Loader: .../templates/menu/menu.html (Source does not exist)
    * django.template.loaders.app_directories.Loader: .../django/contrib/admin/templates/menu/menu.html (Source does not exist)
    * django.template.loaders.app_directories.Loader: .../django/contrib/auth/templates/menu/menu.html (Source does not exist)
```

It looks in the project's `templates/` folder (`DIRS` in `config/settings.py`), then in the
`templates/` folder of every app that has one (`APP_DIRS`). `menu/templates/` isn't in the list
because the folder doesn't exist yet. Step 3 creates it. 500 means "Server Error": the code
crashed.

- [ ] `menu/urls.py` exists and `config/urls.py` includes it.
- [ ] `config/views.py` and `templates/home.html` are deleted.
- [ ] `/` shows TemplateDoesNotExist for `menu/menu.html`.

### 3. The template

Create the folders `menu/templates/menu/`, and in them `menu.html`:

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
            <h3 class="dish-name">{{ dish.name }}</h3>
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

**Why `menu/templates/menu/`, with `menu` twice?** Django looks in every app's `templates/`
folder and takes the first `menu.html` it finds, whichever app it belongs to. The inner `menu/`
folder makes the name `menu/menu.html`, which can't clash with anything ("Template namespacing"
in tutorial part 3).

The page's frame, from `base.html`:

- **`{% extends "base.html" %}`** must be the first line. It says: this page is `base.html`,
  with some of its blocks replaced. `base.html` has three blocks: `title`, `header` and
  `content`. A block you don't write keeps what `base.html` has in it.
- **`{% block title %}`**: the text on the browser tab.
- **`{% block header %}`** replaces the skeleton's "Menuflix" header with the restaurant's name
  and tagline. The name is the page's `<h1>`, its main heading: one per page.
- **`{{ restaurant.name|default:"Our menu" }}`**: the dot reads an attribute. Before anyone
  fills in the restaurant, `restaurant` is `None` and `restaurant.name` is quietly empty: a
  template doesn't crash on a value that isn't there. The `default` filter then gives
  "Our menu". A test proves the page works without a restaurant.

The menu itself:

- **`{% regroup dishes by category as sections %}`** walks along the sorted dishes and starts a
  new group each time the category changes. Each group has a `grouper`, the category, and a
  `list`, its dishes. With the demo menu of step 4 you get three sections: Starters (Bruschetta,
  Olives), Pizzas (Margherita, Diavola) and Desserts (Tiramisu). It only compares neighbours,
  which is why the view sorts by category first. Step 6 shows what happens if it doesn't.
- **`{% for section in sections %} ... {% empty %} ... {% endfor %}`**: a loop, like Python's
  `for`. The `{% empty %}` part runs instead when there is nothing to loop over: an empty menu
  says "No dishes yet." rather than nothing at all.
- **`<section ... aria-labelledby="category-2">` and `<h2 id="category-2">`**: one section per
  category. The `id` gives the heading a unique name; `aria-labelledby` tells screen readers
  that the section is called by that heading, so they can list the sections and jump between
  them ([MDN: aria-labelledby](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-labelledby)).
  The `id` also gives each category an address, `/#category-2`; 007 links back to it.
- **`<ul class="dishes">` and `<li class="dish">`**: a menu is a list of dishes, so it is a
  `<ul>`. Class names say what a thing is (CONTRIBUTING.md, CSS).
- **`{% if dish.photo %}`**: an empty photo field counts as false. The `if` is required: for a
  dish without a photo, `dish.photo.url` raises an error (see Watch out).
- **`alt=""`**: the photo is decoration here; the dish's name is right next to it. An empty
  `alt` tells screen readers to skip it instead of reading the file name.
- **`width="80" height="80"`**: the browser keeps an 80 by 80 square free before the photo
  arrives, so the text doesn't jump when it does.
- **`loading="lazy"`**: the phone downloads a photo only when it is about to scroll into view.
  A long menu opens faster and uses less mobile data.
- **`€{{ dish.price }}`**: the price is a `Decimal` with two decimal places (003), so 8.5 prints
  as `8.50`. The euro sign is plain text in the template.

The restaurant's details:

- **`{% if restaurant %}`**: the footer only exists once the restaurant does, and each line only
  if the staff filled it in.
- **`<a href="tel:...">`**: a phone link. On a phone, tapping it opens the dialler with the
  number already typed. On a laptop it may offer to open a calling app.
- **`{{ restaurant.opening_hours|linebreaksbr }}`**: the staff type one line per day (005).
  HTML ignores line breaks in text, so the lines would run together; `linebreaksbr` turns each
  line break into a `<br>`.

And one thing you can't see in the template, because Django does it for you:

- **Autoescaping.** Every `{{ }}` is escaped: `<` becomes `&lt;`, `>` becomes `&gt;`, `&`
  becomes `&amp;`. A dish called `<b>Pizza</b>` shows those characters as text instead of bold
  text. This stops HTML or JavaScript typed into the admin, by mistake or on purpose, from
  running on the guests' phones. `linebreaksbr` escapes the text first and only then adds the
  `<br>`s, so it is safe too. Step 6 tries it, and worked example 06 shows it up close.

**Stop the server (`Ctrl+C`) and start it again** with `uv run python manage.py runserver`.
Django makes its list of template folders when the server starts, and `menu/templates/` didn't
exist then: a reload alone still shows TemplateDoesNotExist. (`runserver` restarts by itself
when you save a Python file, but not when a new folder appears.)

Then reload <http://127.0.0.1:8000/>. If your database has no dishes, you see "No dishes yet."
under the restaurant's name. If you made some dishes in 003 and 004, you see them already.

- [ ] `menu/templates/menu/menu.html` exists, and `/` shows the menu (or "No dishes yet.").

### 4. A menu to look at

Give the page something to show. In the admin (<http://127.0.0.1:8000/admin/>), make this demo
menu. Change or delete what you made in earlier issues if it gets in the way:

| Category (position) | Dish (position) | Price | Description | Photo |
|---|---|---|---|---|
| Starters (1) | Bruschetta (1) | 6.50 | Grilled bread, tomatoes, garlic, basil | yes |
| | Olives (2) | 4.00 | (empty) | no |
| Pizzas (2) | Margherita (1) | 8.50 | Tomato, mozzarella, basil | yes |
| | Diavola (2) | 10.00 | Tomato, mozzarella, spicy salami | yes |
| Desserts (3) | Tiramisu (1) | 6.00 | Mascarpone, coffee, cocoa | yes |
| Drinks (4) | (no dishes) | | | |

For the photos, any JPEG or PNG will do: a photo you take with your phone, or a free one you
download. In the Restaurant page (005), fill in every field. Type the opening hours on three
lines:

```text
Tue-Fri 12:00-15:00, 19:00-23:00
Sat-Sun 12:00-23:00
Closed on Mondays
```

Reload `/`. You should see:

- The restaurant's name and tagline at the top.
- Three headings: Starters, Pizzas and Desserts, with their dishes in order. No "Drinks": it
  has no dishes.
- Each dish as a bulleted list item: the photo, then the name, the description and the price,
  one under the other. It looks plain; step 5 turns it into cards.
- The address, the phone number as a link, and the opening hours on three lines.

Each photo is its own request. The terminal shows the page, then the stylesheet and the photos
the browser asked for after reading the HTML. Because of `loading="lazy"`, a photo further down
the page is only fetched when you scroll near it, so your list may hold fewer or more photos:

```text
[30/Nov/2026 12:41:36] "GET / HTTP/1.1" 200 2940
[30/Nov/2026 12:41:36] "GET /static/css/site.css HTTP/1.1" 200 1608
[30/Nov/2026 12:41:36] "GET /media/dishes/bruschetta.jpg HTTP/1.1" 200 2529
[30/Nov/2026 12:41:36] "GET /media/dishes/margherita.jpg HTTP/1.1" 200 2529
Not Found: /favicon.ico
[30/Nov/2026 12:41:36] "GET /favicon.ico HTTP/1.1" 404 2696
```

Now look at the HTML your template made: right-click the page and choose **View Page Source**
(or press `Ctrl+U`; on a Mac, `Cmd+Option+U`). The Starters section and the footer read:

```html
  <section class="category" aria-labelledby="category-1">
    <h2 id="category-1">Starters</h2>
    <ul class="dishes">
      
        <li class="dish">
          
            <img class="dish-photo" src="/media/dishes/bruschetta.jpg" alt="" width="80" height="80" loading="lazy">
          
          <div class="dish-text">
            <h3 class="dish-name">Bruschetta</h3>
            <p class="muted">Grilled bread, tomatoes, garlic, basil</p>
          </div>
          <p class="price">€6.50</p>
        </li>
      
        <li class="dish">
          
          <div class="dish-text">
            <h3 class="dish-name">Olives</h3>
            
          </div>
          <p class="price">€4.00</p>
        </li>
      
    </ul>
  </section>
```

```html
  <footer class="restaurant-info muted">
    <p>Via Roma 12, Bologna</p>
    <p><a href="tel:+39 051 123 4567">+39 051 123 4567</a></p>
    <p>Tue-Fri 12:00-15:00, 19:00-23:00<br>Sat-Sun 12:00-23:00<br>Closed on Mondays</p>
  </footer>
```

- **The blank lines** are where the `{% %}` tags were. Browsers ignore them.
- **Your numbers may differ.** `category-1` is the category's `pk`. If you made and deleted
  categories before, Starters may be `category-5`.
- **The photo's URL** is `/media/` plus the file name the admin saved (004).
- **The `<br>`s** in the opening hours come from `linebreaksbr`.

- [ ] The demo menu is in the admin, with photos and the restaurant's details.
- [ ] `/` shows three categories in order, without Drinks, and the restaurant at the bottom.

### 5. Cards: the CSS

Open `static/css/site.css` and add this **above the `/* Wider screens: a little more room. */`
comment**, below the `.muted` rule:

```css
/* The menu (issue 006) */

.category h2 {
  margin-top: calc(var(--space) * 2);
  padding-bottom: 0.25rem;
  border-bottom: 2px solid var(--accent);
}

/* A list without bullets: each dish is a card. */
.dishes {
  list-style: none;
  margin: 0;
  padding: 0;
}

/* Photo on the left, name and description in the middle, price on the right.
   A grid with three columns: "auto" fits its content, "1fr" takes the rest. */
.dish {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: var(--space);
  align-items: start;
  margin-bottom: var(--space);
  padding: var(--space);
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: var(--radius);
}

/* Without a photo, the text starts in the first column. */
.dish-text:first-child {
  grid-column: 1 / 3;
}

.dish-photo {
  width: 80px;
  height: 80px;
  object-fit: cover;
  border-radius: calc(var(--radius) / 2);
}

.dish-name {
  margin: 0;
  font-size: 1.05rem;
}

.dish-text p {
  margin: 0.25rem 0 0;
}

.price {
  margin: 0;
  font-weight: 700;
  white-space: nowrap;
}

.restaurant-info {
  margin-top: calc(var(--space) * 3);
  text-align: center;
}
```

How to read it. Each rule is a **selector**, which elements it is for, then `{ property: value;
}` pairs. `.dish` means "every element with `class="dish"`". `.category h2` means "every `<h2>`
inside an element with class `category`". `var(--space)` reads a variable from the `:root` rule
at the top of the file (1rem, the size of the page's text). `calc()` does arithmetic with it.
The `docs/learn/templates-and-static-files.md` CSS primer has more.

Rule by rule:

- **`.category h2`**: space above each category heading, and a line in the accent colour under
  it.
- **`.dishes`**: browsers draw bullets in front of list items and indent the list. Our list is
  a stack of cards, so `list-style: none` removes the bullets and `margin: 0; padding: 0` the
  indent.
- **`.dish` is the card**: white background (`--card`), a thin border, rounded corners
  (`border-radius`), space inside (`padding`) and space under it, before the next card
  (`margin-bottom`).
- **`display: grid` and `grid-template-columns: auto 1fr auto`**: the card's children are laid
  out in three columns, in the order they appear in the HTML: the photo, the text, the price.
  `auto` makes a column as wide as what is in it: 80px for the photo, the price's width for the
  price. `1fr` ("one fraction") gives the middle column all the space that is left. In a
  picture:

  ```text
  +--------+--------------------------------+---------+
  | photo  | name                           | €8.50   |
  | (auto) | description (1fr)              | (auto)  |
  +--------+--------------------------------+---------+
  ```

- **`gap`**: space between the columns. **`align-items: start`**: each part sits at the top of
  the card. Without it, grid stretches every part to the height of the tallest one.
- **`.dish-text:first-child { grid-column: 1 / 3; }`**: a dish without a photo has only two
  children, the text and the price. Grid would put the text in the narrow first column and the
  price in the wide middle one. `:first-child` matches the text only when nothing comes before
  it, that is, when there is no photo. Then `grid-column: 1 / 3` stretches it from grid line 1
  to grid line 3 (a three-column grid has four lines, counted from the left), over the first
  two columns, and the price lands in the third, on the right, as usual.
- **`.dish-photo`**: a fixed 80 by 80 square. Your photo is probably not square;
  `object-fit: cover` fills the square and crops what sticks out, instead of squashing the
  photo.
- **`.dish-name` and `.dish-text p`**: browsers give headings and paragraphs big margins; these
  rules tighten the name and the description together.
- **`.price`**: bold, and `white-space: nowrap` so "€10.00" never breaks over two lines on a
  narrow phone.
- **`.restaurant-info`**: the footer, centred, with space above it.

Reload the page. The dishes are now white cards: the photo on the left, the name and
description in the middle, the price on the right. Olives, without a photo, has its name at the
left edge and its price still on the right. If nothing changed, your browser kept the old
stylesheet: reload with `Ctrl+Shift+R` (`Cmd+Shift+R` on a Mac).

Now look at it the way a guest will, on a phone. Every browser can pretend to be one:

- **Chrome, Edge, Brave**: open the developer tools with `F12` or `Ctrl+Shift+I`
  (`Cmd+Option+I` on a Mac), then click the **Toggle device toolbar** button, the phone and
  tablet icon at the top left of the tools. Pick a phone, for example "iPhone SE", from the
  **Dimensions** list above the page
  ([Chrome: device mode](https://developer.chrome.com/docs/devtools/device-mode)).
- **Firefox**: press `Ctrl+Shift+M` (`Cmd+Option+M` on a Mac) for Responsive Design Mode
  ([Firefox: Responsive Design Mode](https://firefox-source-docs.mozilla.org/devtools-user/responsive_design_mode/)).

Try a narrow phone and a wide one. The cards fill the width, the descriptions wrap inside the
middle column, and the prices stay on one line. On your full laptop screen, the menu stays a
column in the middle of the page: `.container` from 001 has a `max-width`, because long lines
are hard to read.

- [ ] The dishes are cards: photo, text, price, in three columns.
- [ ] A dish without a photo still has its price on the right.
- [ ] You looked at the menu in your browser's phone view.

### 6. Under the hood

Three small experiments. Each one shows why a line of steps 1 and 3 is there. Undo each one
before the next.

**The query.** Open the shell (`uv run python manage.py shell`) and ask what the view asks:

```pycon
>>> from menu.models import Dish
>>> dishes = Dish.objects.select_related("category").order_by(
...     "category__position", "category__name", "position", "name"
... )
>>> for dish in dishes:
...     print(dish.category.name, "/", dish.name, "/", dish.price)
...
Starters / Bruschetta / 6.50
Starters / Olives / 4.00
Pizzas / Margherita / 8.50
Pizzas / Diavola / 10.00
Desserts / Tiramisu / 6.00
>>> print(dishes.query)
SELECT "menu_dish"."id", "menu_dish"."category_id", "menu_dish"."name", "menu_dish"."description", "menu_dish"."price", "menu_dish"."position", "menu_dish"."photo", "menu_category"."id", "menu_category"."name", "menu_category"."position" FROM "menu_dish" INNER JOIN "menu_category" ON ("menu_dish"."category_id" = "menu_category"."id") ORDER BY "menu_category"."position" ASC, "menu_category"."name" ASC, "menu_dish"."position" ASC, "menu_dish"."name" ASC
```

- **`INNER JOIN "menu_category"`** is `select_related("category")`: the category's columns come
  in the same rows as the dish's. Reading `dish.category.name` in the loop costs nothing more.
- **`ORDER BY "menu_category"."position"`** is `category__position`: you sort dishes by a
  column of another table.
- **The dishes of a category sit next to each other.** That is all `{% regroup %}` needs.

**The order.** In `menu/views.py`, delete the `.order_by(...)` part for a moment, so the line
reads `dishes = Dish.objects.select_related("category")`. Reload the page, or list its
headings in a second terminal:

```sh
curl -s http://127.0.0.1:8000/ | grep -E "<h2|<h3"
```

```text
    <h2 id="category-1">Starters</h2>
            <h3 class="dish-name">Bruschetta</h3>
    <h2 id="category-2">Pizzas</h2>
            <h3 class="dish-name">Margherita</h3>
    <h2 id="category-3">Desserts</h2>
            <h3 class="dish-name">Tiramisu</h3>
    <h2 id="category-2">Pizzas</h2>
            <h3 class="dish-name">Diavola</h3>
    <h2 id="category-1">Starters</h2>
            <h3 class="dish-name">Olives</h3>
```

Without the `order_by()`, the dishes come in their own `Meta.ordering`: by position, then name,
whatever their category. Every dish at position 1 first, then every dish at position 2.
`{% regroup %}` only compares neighbours, so Pizzas and Starters appear twice. Put the
`.order_by(...)` back and the headings come once each:

```text
    <h2 id="category-1">Starters</h2>
            <h3 class="dish-name">Bruschetta</h3>
            <h3 class="dish-name">Olives</h3>
    <h2 id="category-2">Pizzas</h2>
            <h3 class="dish-name">Margherita</h3>
            <h3 class="dish-name">Diavola</h3>
    <h2 id="category-3">Desserts</h2>
            <h3 class="dish-name">Tiramisu</h3>
```

**The escaping.** In the admin, rename Olives to `<b>Olives</b>` and reload the menu. The guest
sees the tags as text, not bold Olives. In the HTML:

```sh
curl -s http://127.0.0.1:8000/ | grep Olives
```

```text
            <h3 class="dish-name">&lt;b&gt;Olives&lt;/b&gt;</h3>
```

That is autoescaping at work. Rename it back to Olives.

- [ ] You printed the query in the shell and found the JOIN and the ORDER BY.
- [ ] You saw the categories repeat without `order_by()`, and put it back.
- [ ] You saw a dish name with HTML in it shown as text, and renamed it back.

### 7. Tests

Create `tests/menu/test_menu_page.py`:

```python
from collections.abc import Callable
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from menu.models import Category, Dish, Restaurant

pytestmark = pytest.mark.django_db


def test_the_menu_shows_the_restaurant(
    client: Client, make_restaurant: Callable[..., Restaurant]
) -> None:
    make_restaurant(
        name="Da Mario",
        tagline="Wood-fired pizza",
        opening_hours="Mon-Fri 12-15\nSat 12-23",
    )

    response = client.get("/")

    assert response.status_code == 200
    assert b"Da Mario" in response.content
    assert b"Wood-fired pizza" in response.content
    assert b"Mon-Fri 12-15<br>Sat 12-23" in response.content


def test_the_menu_works_before_the_restaurant_exists(client: Client) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert b"Our menu" in response.content


def test_categories_and_dishes_come_in_order(
    client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
) -> None:
    desserts = make_category(name="Desserts", position=2)
    starters = make_category(name="Starters", position=1)
    make_dish(category=desserts, name="Tiramisu")
    make_dish(category=starters, name="Olives", position=2)
    make_dish(category=starters, name="Bruschetta", position=1)

    content = client.get("/").content.decode()

    order = ["Starters", "Bruschetta", "Olives", "Desserts", "Tiramisu"]
    positions = [content.index(text) for text in order]
    assert positions == sorted(positions)


def test_a_category_without_dishes_is_left_out(
    client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
) -> None:
    make_category(name="Soups")
    make_dish(name="Margherita")

    response = client.get("/")

    assert b"Margherita" in response.content
    assert b"Soups" not in response.content


def test_prices_show_in_euros_with_cents(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Espresso", price=Decimal("1.5"))

    response = client.get("/")

    assert "€1.50".encode() in response.content


def test_a_dish_shows_its_photo(
    client: Client,
    make_dish: Callable[..., Dish],
    make_photo: Callable[..., SimpleUploadedFile],
) -> None:
    dish = make_dish(photo=make_photo("pizza.jpg"))

    response = client.get("/")

    assert f'src="{dish.photo.url}"'.encode() in response.content


def test_html_in_a_dish_name_is_shown_as_text(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="<b>Pizza</b>")

    response = client.get("/")

    assert b"&lt;b&gt;Pizza&lt;/b&gt;" in response.content
    assert b"<b>Pizza</b>" not in response.content


def test_the_menu_runs_two_queries_however_many_dishes(
    client: Client,
    make_restaurant: Callable[..., Restaurant],
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    make_restaurant()
    for _ in range(5):
        make_dish()

    # One query for the restaurant, one for the dishes with their categories.
    with django_assert_num_queries(2):
        response = client.get("/")

    assert response.content.count(b'class="dish"') == 5
```

Run them:

```sh
uv run pytest tests/menu/test_menu_page.py -v
```

```text
tests/menu/test_menu_page.py::test_the_menu_shows_the_restaurant PASSED  [ 12%]
tests/menu/test_menu_page.py::test_the_menu_works_before_the_restaurant_exists PASSED [ 25%]
tests/menu/test_menu_page.py::test_categories_and_dishes_come_in_order PASSED [ 37%]
tests/menu/test_menu_page.py::test_a_category_without_dishes_is_left_out PASSED [ 50%]
tests/menu/test_menu_page.py::test_prices_show_in_euros_with_cents PASSED [ 62%]
tests/menu/test_menu_page.py::test_a_dish_shows_its_photo PASSED         [ 75%]
tests/menu/test_menu_page.py::test_html_in_a_dish_name_is_shown_as_text PASSED [ 87%]
tests/menu/test_menu_page.py::test_the_menu_runs_two_queries_however_many_dishes PASSED [100%]

============================== 8 passed in 0.20s ===============================
```

What the tests prove:

- **`client`** is pytest-django's test browser, not logged in: a guest. `client.get("/")`
  makes the same trip through `config/urls.py`, `menu/urls.py`, the view and the template as
  your browser did, without a server.
- **`response.content`** is the HTML, as bytes. That is why the tests compare with `b"..."`.
- **The restaurant test** checks the name, the tagline, and that the line break in the opening
  hours became a `<br>` (`linebreaksbr`).
- **Before the restaurant exists**, the page still answers 200, with "Our menu": the `default`
  filter.
- **The order test** makes the categories and dishes in the wrong order on purpose, then finds
  where each name appears in the page (`content.index`). If the positions are already sorted,
  the page shows them in menu order.
- **A category without dishes is left out**: Soups has no dishes, so no heading (SPEC.md §6).
- **`Decimal("1.5")` shows as `€1.50`**: the database keeps two decimal places. The test writes
  `"€1.50".encode()` because a `b"..."` literal can only hold ASCII characters, and `€` isn't
  one.
- **The photo test** uses `make_photo` (004) and checks that the `<img>` points to the photo's
  URL.
- **The escaping test** is step 6's experiment, kept for good: `<b>` must arrive as `&lt;b&gt;`.
- **`django_assert_num_queries(2)`** counts the queries inside the `with` block and fails if
  there aren't exactly 2: one for the restaurant, one for the dishes with their categories.
  `make_dish()` gives each dish its own category, so without `select_related` every dish would
  cost one more query. Try it: remove `select_related("category")` and run the test.

  ```text
  E               Failed: Expected to perform 2 queries but 7 were done (add -v option to show queries)
  ```

  Put it back. The last line, counting `class="dish"`, makes sure the five dishes really were
  drawn: a page that showed nothing would also run few queries.
- **The skeleton's smoke test changes meaning**: `test_home_page_is_public` in
  `tests/test_smoke.py` now opens the real menu, as a guest.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] `/` shows the restaurant's name, tagline and details, or "Our menu" before the restaurant
      exists (test).
- [ ] Categories and dishes come in menu order; a category without dishes is left out (test).
- [ ] Each dish shows its name, description, price in euros with cents, and photo (test).
- [ ] HTML typed into a dish name is shown as text (test).
- [ ] The page runs 2 queries, however many dishes there are (test).
- [ ] The dishes are cards that work on a phone screen.
- [ ] `config/views.py` and `templates/home.html` are gone.
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 006-the-menu-page    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Show the menu at /: view, URL and template`
2. `Style the dishes as cards`
3. `Test the menu page`
4. `Close 006 in the issue`

The first commit holds steps 1 to 3 together: with the URL but without the template, `/`
crashes and the smoke test refuses the commit. Open a pull request **in your fork** (base: your
fork's `main`, not the original repository) titled "The menu page", with a screenshot of the
demo menu in your browser's phone view. `docs/workflow/git.md` has every step.

## Watch out

- **The template goes in `menu/templates/menu/menu.html`.** `TemplateDoesNotExist:
  menu/menu.html` after you made the file? First restart `runserver`: a `templates/` folder
  that is new since the server started is not on Django's list. Still there after a restart?
  Then the file is somewhere else or called something else: `menu/menu.html` without
  `templates/`, or `menu/templates/menu.html` without the inner `menu/`. The postmortem on the
  yellow page lists every place Django looked.
- **Deleted `config/views.py` but kept its import?** Django stops with `ImportError: cannot
  import name 'views' from 'config'`. The `config/urls.py` of step 2 has no
  `from config import views` line.
- **`{% regroup %}` only groups neighbours.** Sorting is the view's job. A category that shows
  up twice means the `order_by()` doesn't start with the category (step 6).
- **`{% if dish.photo %}` is not optional.** Without it, the first dish without a photo crashes
  the page with `ValueError: The 'photo' attribute has no file associated with it.`
- **Never add `|safe` to data typed into the admin.** It turns autoescaping off for that value,
  and a `<script>` in a dish name would run on every guest's phone. Worked example 06 shows
  the one safe way to build HTML in Python.
- **The CSS didn't change?** Reload with `Ctrl+Shift+R` (`Cmd+Shift+R`). Still nothing? Check
  that the terminal shows `"GET /static/css/site.css HTTP/1.1" 200`, and look for a missing `}`
  above your new rules: one missing brace breaks every rule after it.
- **`Not Found: /favicon.ico` in the terminal is harmless.** Browsers ask every site for a
  small icon for the tab, and we don't have one.
- **Dishes and categories appear in the wrong order?** Check their positions in the admin
  first: the page sorts by them, and two dishes with the same position fall back to their
  names.

## Worked example

- [04, a request step by step](../docs/examples/04-a-request-step-by-step.md): after step 4,
  follow one request for `/` with `curl -i`: the status line, the headers, the HTML, and then
  the extra requests for the stylesheet and the photos.
- [05, N+1 queries](../docs/examples/05-n-plus-one-queries.md): after step 7, remove
  `select_related("category")` and read the failing query-count test: 7 queries instead of 2,
  and the SQL of each one.

## Further reading

- [Django tutorial, part 3](https://docs.djangoproject.com/en/6.1/intro/tutorial03/): views,
  URLconfs, templates and `render()`: this issue's steps, on the poll app.
- [Django: URL dispatcher](https://docs.djangoproject.com/en/6.1/topics/http/urls/#including-other-urlconfs):
  how Django picks a view, and what `include()` does.
- [Django: The Django template language](https://docs.djangoproject.com/en/6.1/ref/templates/language/#template-inheritance):
  `{% extends %}` and blocks; read on for autoescaping.
- [Django: Built-in template tags and filters](https://docs.djangoproject.com/en/6.1/ref/templates/builtins/#regroup)
  (`regroup`, `for` ... `empty`, `default`, `linebreaksbr`), each with an example.
- [Django: `select_related()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-related):
  the JOIN, and when one query is better than many.
- [pytest-django: `django_assert_num_queries`](https://pytest-django.readthedocs.io/en/latest/helpers.html#django-assert-num-queries):
  the fixture behind the query-count test.
- [MDN: Basic concepts of grid layout](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Grid_layout/Basic_concepts):
  columns, `fr` units and grid lines, with pictures.
- [MDN: `object-fit`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/object-fit):
  `cover` and the other ways to fit a photo into a box.
- [MDN: `<img>`, the `loading` attribute](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/img#loading):
  what lazy loading saves on a phone.
- [MDN: `<a>`, linking to telephone numbers](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/a#linking_to_telephone_numbers):
  what a `tel:` link does on a phone and on a laptop.
