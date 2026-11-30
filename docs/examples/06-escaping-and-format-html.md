# 06. Escaping and format_html: a dish called `<script>`

A dish called `<script>alert("hi")</script>`: a name, or a program that runs on every guest's
phone? In Menuflix it stays a name, because Django **escapes** it. You switch that off on
purpose (`mark_safe`, `|safe`), watch the script run, and put it right with `format_html`.

Do it after issue 004 (the admin shows a photo thumbnail); step 6 needs issue 006, step 7 issue
011. Only on your laptop, with your own database: the "attack" is a harmless box that says "hi".
Takes 20 minutes. Undo every change at the end.

## Setup

Start `uv run python manage.py runserver` and log in to the admin. Add a dish "Margherita" in a
category "Pizzas", with any photo. Then, in `uv run python manage.py shell`:

```pycon
>>> from menu.models import Category, Dish
>>> pizzas = Category.objects.get(name="Pizzas")
>>> Dish.objects.create(category=pizzas, name='<script>alert("hi")</script>', price="1.00", position=2)
<Dish: <script>alert("hi")</script>>
```

To read the HTML the browser received, use "View page source" (`Ctrl+U`, or `Cmd+Option+U` on a
Mac) and search it with `Ctrl+F`. The snippets below are from a real run.

## Steps

### 1. The admin escapes the name

Open Dishes in the admin: the name shows as plain text, and no box pops up. In the page source:

```text
...<td class="field-name"><a href="/admin/menu/dish/2/change/">&lt;script&gt;alert(&quot;hi&quot;)&lt;/script&gt;</a></td>...
```

`&lt;` and `&gt;` write `<` and `>` as text: the browser shows them and doesn't obey them.

### 2. The thumbnail without `format_html`

In `menu/admin.py`, import `mark_safe` from `django.utils.safestring` and make `thumbnail` end
with `return mark_safe(f'<img src="{dish.photo.url}" alt="" width="80">')`.

Now try to sneak HTML in through the file name: rename a photo to `pizza" onerror="alert(1).jpg`
and upload it as Margherita's photo. (Windows doesn't allow `"` in file names; just do the shell
part.) The page source shows `<img src="/media/dishes/pizza_onerroralert1.jpg" alt="" width="80">`.
In the shell:

```pycon
>>> from django.core.files.storage import default_storage
>>> default_storage.get_valid_name('pizza" onerror="alert(1).jpg')
'pizza_onerroralert1.jpg'
```

Saving a file keeps only letters, digits, `-`, `_` and `.` in its name, and `dish.photo.url`
would turn a quote into `%22` anyway. A file name can't carry HTML here, so the next steps use
the dish name, shown exactly as the staff typed it. Put the `format_html(...)` line back.

### 3. A column of your own, with an f-string

Add a temporary column to `DishAdmin`: `"bold_name"` in `list_display`, after `"name"`, and this
method at the end of the class:

```python
    @admin.display(description="Bold name")
    def bold_name(self, dish: Dish) -> str:
        return f"<b>{dish.name}</b>"
```

Reload the list. The column shows `<b>Margherita</b>`, tags and all:

```text
<td class="field-bold_name">&lt;b&gt;Margherita&lt;/b&gt;</td>
<td class="field-bold_name">&lt;b&gt;&lt;script&gt;alert(&quot;hi&quot;)&lt;/script&gt;&lt;/b&gt;</td>
```

The admin escapes whatever your method returns: safe, but not bold.

### 4. Make it bold with `mark_safe`

Change the last line to `return mark_safe(f"<b>{dish.name}</b>")` and reload. Margherita is
bold, and a box saying **hi** pops up:

```text
<td class="field-bold_name"><b>Margherita</b></td>
<td class="field-bold_name"><b><script>alert("hi")</script></b></td>
```

`mark_safe` told Django "this whole string is HTML, trust it", the dish name included.

### 5. Do it right with `format_html`

Change it to `return format_html("<b>{}</b>", dish.name)` and reload: bold, and no box.

```text
<td class="field-bold_name"><b>Margherita</b></td>
<td class="field-bold_name"><b>&lt;script&gt;alert(&quot;hi&quot;)&lt;/script&gt;</b></td>
```

In the shell you can see why:

```pycon
>>> from django.utils.html import format_html
>>> name = '<script>alert("hi")</script>'
>>> format_html("<b>{}</b>", name)
'<b>&lt;script&gt;alert(&quot;hi&quot;)&lt;/script&gt;</b>'
>>> type(format_html("<b>{}</b>", name))
<class 'django.utils.safestring.SafeString'>
```

### 6. After issue 006: the menu page

`curl -s http://127.0.0.1:8000/ | grep "alert("` picks the dish's line out of the menu page:

```text
            <h3 class="dish-name">&lt;script&gt;alert(&quot;hi&quot;)&lt;/script&gt;</h3>
```

(From issue 007 on, the name sits inside a link.) The template's `{{ dish.name }}` escaped it.
Change it to `{{ dish.name|safe }}` in `menu/templates/menu/menu.html` and run `curl` again:

```text
            <h3 class="dish-name"><script>alert("hi")</script></h3>
```

Every guest would get the box. `uv run pytest tests/menu/test_menu_page.py -k html` notices:
`FAILED tests/menu/test_menu_page.py::test_html_in_a_dish_name_is_shown_as_text`. Remove `|safe`.

### 7. After issue 011: the one `mark_safe` we keep

The end of `menu_qr_svg()` in `menu/qr.py`:

```python
    qr = segno.make_qr(menu_url())
    # Safe: segno draws the SVG from our own settings, with nothing a user typed.
    return mark_safe(qr.svg_inline(scale=8, border=2, light="white"))
```

segno builds the SVG from `DJANGO_SITE_URL` in `.env` and the `home` page's address: no user can
type a character into it. Without `mark_safe`, `/table-card/` shows text, not a QR code:

```text
  &lt;svg width=&quot;232&quot; height=&quot;232&quot; class=&quot;segno&quot;&gt;&lt;g transform=&q...
```

### 8. Undo

Remove the `bold_name` column and method and the `mark_safe` import from `menu/admin.py`, and
put `mark_safe` back in `menu/qr.py`: `git diff` shows nothing. Delete the `<script>` dish.

## What just happened

- **Autoescaping**: every `{{ value }}` in a template has `<`, `>`, `&` and quotes replaced by
  codes that only *show* them. The admin escapes your `list_display` methods the same way.
- **`mark_safe()` and `|safe` switch escaping off** for the whole string, including any part a
  user typed. Running a stranger's script in your page is called **XSS**, cross-site scripting.
- **`format_html()`** escapes each value in a `{}` and marks the result safe. A value that is
  already safe, like `menu_qr_svg()` in the restaurant's admin (011), passes through unchanged.
- **Use `mark_safe` only on HTML that no user can touch**, with a comment saying why, as
  `menu/qr.py` does. Everything else goes through `format_html()` (CONTRIBUTING.md, Admin).

## Try this

1. After issue 007: name a dish with a photo `Pizza" onmouseover="alert(1)` and open its dish
   page. The source shows `alt="Pizza&quot; onmouseover=&quot;alert(1)"`: the escaped quote can't
   end the `alt` attribute early and start an attribute of its own.
2. Read "Framework Security" in the [OWASP XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html#framework-security),
   on frameworks' "escape hatches". Django's are `mark_safe()` and `|safe`.

## Belongs to

- Issues [004](../../issues/004-dish-photos.md) (the thumbnail),
  [006](../../issues/006-the-menu-page.md) (the escaping test) and
  [011](../../issues/011-the-qr-code.md) (`menu/qr.py`).
- [Templates and static files](../learn/templates-and-static-files.md), "Autoescaping, and why
  |safe and mark_safe are dangerous"; [The Django admin](../learn/the-django-admin.md).
- [Django: Automatic HTML escaping](https://docs.djangoproject.com/en/6.1/ref/templates/language/#automatic-html-escaping),
  [`format_html()`](https://docs.djangoproject.com/en/6.1/ref/utils/#django.utils.html.format_html),
  [`mark_safe()`](https://docs.djangoproject.com/en/6.1/ref/utils/#django.utils.safestring.mark_safe)
  and [XSS protection](https://docs.djangoproject.com/en/6.1/topics/security/#cross-site-scripting-xss-protection).
- [MDN: Cross-site scripting (XSS)](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/XSS).
