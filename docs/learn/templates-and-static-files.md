# Templates and static files

A **template** is an HTML file with gaps in it, which Django fills in for every request. **Static
files** are the files the browser downloads exactly as they are, like our stylesheet; **media
files** are the ones the staff upload, like dish photos. This note covers the template language
Menuflix uses, where each kind of file lives, and enough CSS to read `static/css/site.css`.

## Template inheritance: base.html and its blocks

Every page shares the same frame: the `<head>`, the stylesheet, a header. That frame is written
once, in `templates/base.html`, with **blocks**: named gaps a page may fill:

```django
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  {% block header %}
  <header class="site-header">
    <a class="site-name" href="{% url 'home' %}">Menuflix</a>
  </header>
  {% endblock %}
  <main id="main" class="container">
    {% block content %}{% endblock %}
  </main>
</body>
```

A page starts with `{% extends "base.html" %}` and fills the blocks it wants, like
`{% block title %}{{ dish.name }}{% endblock %}` in `dish_detail.html`. A block it leaves alone
keeps what `base.html` has in it.

- **Where templates live**: `templates/` at the top holds `base.html` (the `DIRS` setting), and
  each app's `templates/` folder holds its pages (`APP_DIRS`). The extra `menu/` inside
  `menu/templates/` keeps the names apart: `render()` asks for `"menu/menu.html"`.
- **Anything outside a block** in a child template is ignored. Put it inside one.
- **An empty block removes the default**: the table card writes `{% block header %}{% endblock %}`
  so the printed card has no header.

## Variables: {{ }}

`{{ dish.name }}` prints a value from the **context**, the dictionary the view passed to
`render()`. The dot looks up an attribute (`dish.name`), a dictionary key, or calls a method
that takes no arguments (`{{ dish.get_absolute_url }}`, `{{ dish.allergens.all }}`). No
brackets, ever.

A name that doesn't exist prints nothing, without an error. That is why the menu still works
before the restaurant exists: `restaurant` is `None`, and `{{ restaurant.name }}` is empty.
`{# ... #}` is a comment; it never reaches the browser.

## Tags: {% %}

Tags are the template's commands. Menuflix uses these:

```django
{% for allergen in dish.allergens.all %}
  <li>{{ allergen.name }}</li>
{% empty %}
  <li>None of the 14 EU allergens.</li>
{% endfor %}
```

- **`for` / `empty`**: a loop, and what to show when the list is empty.
- **`if` / `elif` / `else`**: as in Python, with `and`, `or`, `not` and `==`. See
  `menu/templates/menu/badges.html`.
- **`url`**: `{% url 'home' %}` gives `/`, and `{% url 'dish_detail' dish.pk %}` gives
  `/dishes/2/` for dish 2. Never type a path (CONTRIBUTING.md, Views and templates).
- **`include`**: `{% include "menu/badges.html" %}` pastes another template in, with the same
  variables. The badges are written once and used on both pages.
- **`static`**: `{% load static %}` once at the top, then `{% static 'css/site.css' %}`
  gives `/static/css/site.css`.
- **`regroup`**: turns one list of dishes into groups, one per category:

```django
{% regroup dishes by category as sections %}
{% for section in sections %}
  <section class="category" aria-labelledby="category-{{ section.grouper.pk }}">
    <h2 id="category-{{ section.grouper.pk }}">{{ section.grouper.name }}</h2>
```

`section.grouper` is the category, `section.list` its dishes. But `regroup` only groups dishes
that are **next to each other**. Fed `Dish.objects.all()` (ordered by position, then name),
Pizzas appears twice; fed the view's order, it is right:

```pycon
>>> from django.template import Context, Template
>>> from menu.models import Dish
>>> t = Template("{% regroup dishes by category as sections %}{% for s in sections %}{{ s.grouper }}: {{ s.list|join:', ' }} | {% endfor %}")
>>> t.render(Context({"dishes": Dish.objects.all()}))
'Starters: Bruschetta | Pizzas: Margherita | Desserts: Tiramisu | Pizzas: Diavola | '
>>> t.render(Context({"dishes": Dish.objects.order_by("category__position", "position")}))
'Starters: Bruschetta | Pizzas: Margherita, Diavola | Desserts: Tiramisu | '
```

## Filters: |

A **filter** changes a value before it is printed: `{{ value|filter }}`, or
`{{ value|filter:"argument" }}`. Several run left to right. The last column is what Django
printed when each one was tried in the shell:

| Filter | In Menuflix | Gives |
|---|---|---|
| `default` | `{{ restaurant.name\|default:"Our menu" }}` | `Our menu` when the name is empty or missing |
| `linebreaksbr` | `{{ restaurant.opening_hours\|linebreaksbr }}` | `Mon-Fri 12-15<br>Sat 12-23` |
| `join` | `{{ dish.allergens.all\|join:", "\|lower }}` | `eggs, milk` |
| `lower` | (above) | lower-case letters |

`linebreaksbr` turns each line break the staff typed into a `<br>`, after escaping the text
(next section), so it is safe.

## Autoescaping, and why |safe and mark_safe are dangerous

Django **escapes** every `{{ value }}`: it replaces the characters that mean something in HTML,
like `<`, `>` and quotes, with codes that only *show* them. So a dish name that is really a
script is shown as text, and never runs:

```pycon
>>> from django.template import Context, Template
>>> name = "<script>alert('hi')</script>"
>>> Template("<h3>{{ name }}</h3>").render(Context({"name": name}))
'<h3>&lt;script&gt;alert(&#x27;hi&#x27;)&lt;/script&gt;</h3>'
>>> Template("<h3>{{ name|safe }}</h3>").render(Context({"name": name}))
"<h3><script>alert('hi')</script></h3>"
```

Without escaping, anyone who can type a dish name could run their JavaScript on every guest's
phone. That attack is called **XSS** (cross-site scripting). `|safe` in a template and
`mark_safe()` in Python both mean "trust me, this is HTML": they switch the protection off.

- Use them only on HTML **you built from nothing a user typed**. Menuflix has one such place:
  the QR code's SVG in `menu/qr.py`, with a comment saying why it is safe.
- To build HTML in Python with values in it, use `format_html()`: it escapes each value. The
  admin's thumbnail does (CONTRIBUTING.md, Admin).
- A menu-page test from issue 006 pins it: `test_html_in_a_dish_name_is_shown_as_text`.
  Worked example [06](../examples/06-escaping-and-format-html.md) tries the attack.

## Static files and media files

Both are files the browser downloads by URL, but they are opposites:

| | Static files | Media files |
|---|---|---|
| What | CSS (and images or JavaScript, if we had any) | dish photos (issue 004) |
| Made by | you, in the editor; they go into git | the staff, in the admin; data, not in git |
| Folder | `static/`, listed in `STATICFILES_DIRS` | `var/media/`, the `MEDIA_ROOT` |
| URL | `/static/...` (`STATIC_URL`) | `/media/...` (`MEDIA_URL`) |
| In a template | `{% static 'css/site.css' %}` | `{{ dish.photo.url }}` |
| Served on your laptop by | `runserver` itself, while `DEBUG` is on | the `static()` line in `config/urls.py` |

```python
# Serve the uploaded photos from MEDIA_ROOT. static() does it only while DEBUG is on:
# it is for your laptop, not for a real server.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

With `DJANGO_DEBUG=false`, `static()` adds nothing, and the photos and the stylesheet stop
loading. On a real server, a proper web server sends these files, faster and more safely than
Django can. We never deploy (SPEC.md §2, decision 11), so `DEBUG` stays on.

## A CSS primer for site.css

CSS is a list of **rules**: a **selector** says which elements, and the **declarations** in
braces say how they look. `.dish` selects every element with `class="dish"`. Our stylesheet
uses five ideas you should recognise.

**CSS variables.** Colours and sizes are named once, in `:root` (the whole page), and used with
`var()`. Change `--accent` and every link, the line under each category and the chosen diet
filter follow:

```css
:root {
  --ink: #1f1b16;
  --muted: #6b6259;
  --paper: #fbf8f3;
  --card: #ffffff;
  --line: #e7e0d6;
  --accent: #b4441b;
  --radius: 0.75rem;
  --space: 1rem;
```

**`rem`** is a size relative to the page's font size, usually 16 pixels: `1rem` is 16px,
`48rem` is 768px.

**Grid.** A dish is a row of three columns: photo, text, price. `auto` is as wide as its
content, `1fr` takes the rest of the space:

```css
.dish {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: var(--space);
```

**Mobile first, and media queries.** Guests read the menu on phones, so the plain rules are for
a narrow screen. A **media query** adds rules only when a condition holds. At the bottom of the
file, wider screens get more room, and the printed table card loses its button:

```css
/* Wider screens: a little more room. */
@media (min-width: 48rem) {
  .container {
    padding: calc(var(--space) * 2);
  }
}
```

**The viewport meta tag.** Without this line in `base.html`, a phone pretends to be a desktop
screen about 980 pixels wide and shrinks the page to fit, so every text is tiny:

```html
  <meta name="viewport" content="width=device-width, initial-scale=1">
```

To check your work, open the developer tools (F12) and switch on the device toolbar (the phone
icon) to see the page at a phone's width. If a change to `site.css` doesn't show, the browser
kept the old file: reload with Ctrl+Shift+R (Cmd+Shift+R on a Mac).

## Further reading

- [Django: The Django template language](https://docs.djangoproject.com/en/6.1/ref/templates/language/):
  variables, tags, [template inheritance](https://docs.djangoproject.com/en/6.1/ref/templates/language/#template-inheritance)
  and [automatic HTML escaping](https://docs.djangoproject.com/en/6.1/ref/templates/language/#automatic-html-escaping).
- [Django: Built-in template tags and filters](https://docs.djangoproject.com/en/6.1/ref/templates/builtins/):
  every tag and filter above, with examples.
- [Django: How to manage static files](https://docs.djangoproject.com/en/6.1/howto/static-files/)
  and [Managing files](https://docs.djangoproject.com/en/6.1/topics/files/) (uploads, `.url`).
- [Django: `format_html()`](https://docs.djangoproject.com/en/6.1/ref/utils/#django.utils.html.format_html),
  and [MDN: Cross-site scripting (XSS)](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/XSS).
- [MDN: CSS styling basics](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics):
  selectors, the box model, values and units.
- MDN: [Using CSS custom properties](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Cascading_variables/Using_custom_properties),
  [Grids](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Grids),
  [Media queries](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Media_queries)
  and [Responsive design](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Responsive_Design).
- [MDN: The viewport meta tag](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/name/viewport).
