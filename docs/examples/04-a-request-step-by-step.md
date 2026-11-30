# 04. A request, step by step: curl, status codes and request.GET

You ask the server for pages with `curl -i`, which prints the answer exactly as the browser
receives it: a status line, the headers, then the HTML. You get a 200, a 404 and a 302. Then you
follow one request through `urls.py`, the view and the template, and watch `request.GET` appear
in the `runserver` console.

Do it after issue 007 (the menu and dish pages work); step 6 needs issue 009, and the table card
in step 3 issue 011. Takes 20 minutes. Undo every change at the end.

## Setup

- Two terminals in the project folder: `uv run python manage.py runserver` in the first, `curl`
  in the second (it comes with macOS, Linux and Git Bash).
- A small menu, made in the admin: the restaurant "Trattoria Da Marco"; a category "Starters"
  with Bruschetta (€6.50, dish 1); a category "Pizzas" with Margherita (€8.50, dish 2) and
  Diavola (€10.00, dish 3), each with a one-line description.

The output below is from a real run; your dates and sizes will differ.

## Steps

### 1. The menu: 200

`curl -i http://127.0.0.1:8000/` asks for the menu:

```text
HTTP/1.1 200 OK
Date: Mon, 30 Nov 2026 11:42:37 GMT
Server: WSGIServer/0.2 CPython/3.14.3
Content-Type: text/html; charset=utf-8
X-Frame-Options: DENY
Content-Length: 1723
X-Content-Type-Options: nosniff
Referrer-Policy: same-origin
Cross-Origin-Opener-Policy: same-origin

<!doctype html>
...
            <h3 class="dish-name"><a href="/dishes/1/">Bruschetta</a></h3>
```

The first line is the **status line**: the protocol, the code (200) and its name. Then come the
**headers**, an empty line, and the **body**: the HTML your template made. `X-Frame-Options`,
`X-Content-Type-Options`, `Referrer-Policy` and `Cross-Origin-Opener-Policy` are for safety, added
by the middleware in `config/settings.py`. The `runserver` terminal logged
`"GET / HTTP/1.1" 200 1723`: 1723 is the `Content-Length`.

### 2. A dish that doesn't exist: 404

`curl -i http://127.0.0.1:8000/dishes/2/` answers `200 OK` with `<h1>Margherita</h1>` inside.
Now `curl -i http://127.0.0.1:8000/dishes/999/`:

```text
HTTP/1.1 404 Not Found
...
    <h1>Page not found <small>(404)</small></h1>
    <pre class="exception_value">No Dish matches the given query.</pre>
...
        <th scope="row">Raised by:</th>
        <td>menu.views.dish_detail</td>
```

`/dishes/999/` matched the URL pattern, so the view ran; `get_object_or_404()` found no dish and
answered 404. `/dishes/abc/` is a 404 too, but its page says "The current path, `dishes/abc/`,
didn’t match any of these.": `<int:pk>` only takes digits, so no view ran at all. (This is
Django's debug page. With `DEBUG` off, guests get a plain "Not Found".)

### 3. The admin, not logged in: 302

`curl -i http://127.0.0.1:8000/admin/` answers `HTTP/1.1 302 Found`, `Content-Length: 0` and a
`Location` header. A browser follows the `Location` by itself; curl does when you add `-L`. Run
`curl -s -i -L http://127.0.0.1:8000/admin/ | grep -E "^HTTP|^Location|<title>"`:

```text
HTTP/1.1 302 Found
Location: /admin/login/?next=/admin/
HTTP/1.1 200 OK
<title>Log in | Menuflix admin</title>
```

After issue 011, `/table-card/` does the same: `302 Found` with
`Location: /admin/login/?next=/table-card/`, sent by `@staff_member_required` above its view.
After logging in, `?next=` brings you back to the card.

### 4. Follow one request through the code

Take `GET /dishes/2/`. Django reads `config/urls.py` first; its `path("", include("menu.urls"))`
matches the start of every path, so Django carries on in `menu/urls.py` with `dishes/2/`. There,
`path("dishes/<int:pk>/", views.dish_detail, name="dish_detail")` matches and turns `"2"` into
the number `2`. Django calls `views.dish_detail(request, pk=2)`:

```python
def dish_detail(request: HttpRequest, pk: int) -> HttpResponse:
    dish = get_object_or_404(Dish.objects.select_related("category"), pk=pk)
    return render(request, "menu/dish_detail.html", {"dish": dish})
```

`render()` fills `menu/dish_detail.html` with the dish (`<h1>{{ dish.name }}</h1>` becomes
`<h1>Margherita</h1>`) and wraps the HTML in a response with status 200.

### 5. Watch `request.GET`

In `menu/views.py`, add `print(request.GET)` as the first line inside the `menu` view, for now.
Save: `runserver` says `.../menuflix/menu/views.py changed, reloading.` Then run these three
(`-o /dev/null` throws the HTML away; the quotes keep the shell's hands off the `&`):

```sh
curl -s -o /dev/null http://127.0.0.1:8000/
curl -s -o /dev/null "http://127.0.0.1:8000/?diet=vegan"
curl -s -o /dev/null "http://127.0.0.1:8000/?diet=vegan&diet=spicy&page=2"
```

The `runserver` terminal shows:

```text
<QueryDict: {}>
[30/Nov/2026 12:43:28] "GET / HTTP/1.1" 200 1723
<QueryDict: {'diet': ['vegan']}>
[30/Nov/2026 12:43:28] "GET /?diet=vegan HTTP/1.1" 200 1723
<QueryDict: {'diet': ['vegan', 'spicy'], 'page': ['2']}>
[30/Nov/2026 12:43:28] "GET /?diet=vegan&diet=spicy&page=2 HTTP/1.1" 200 1723
```

The part after `?` is the **query string**. Django turns it into `request.GET`, a `QueryDict`: a
dictionary whose values are lists, because a key may come more than once. The page is 1723 bytes
every time: before issue 009 the view ignores `diet`.

### 6. After issue 009: the query string changes the page

The view now reads `diet = request.GET.get("diet", "")`. In the admin, tick "vegetarian" and
"vegan" for Bruschetta, then `curl -i "http://127.0.0.1:8000/?diet=vegan"`:

```text
HTTP/1.1 200 OK
...
Content-Length: 1343
...
  <a href="/?diet=vegan" aria-current="page">Vegan</a>
...
            <h3 class="dish-name"><a href="/dishes/1/">Bruschetta</a></h3>
```

Same pattern, same view, same template: only the query string changed, and with it the dishes.

### 7. Undo

Remove the `print(request.GET)` line, and stop the server with `Ctrl+C`.

## What just happened

- **HTTP is text.** The browser sends a method and a path (`GET /dishes/2/`); the server answers
  with a status line, headers and a body. `curl -i` shows all three.
- **The status code is the verdict**: 200 found, 404 not found, 302 "go to `Location`".
- **URL patterns are tried in order**, first `config/urls.py`, then the `include()`d
  `menu/urls.py`. `<int:pk>` checks and converts: the view gets a number, never `"abc"`.
- **`request.GET` holds the query string.** `.get("diet")` gives one value, or your default when
  the key is missing. With `diet` twice it gives the last one, `'spicy'`; `.getlist("diet")`
  gives `['vegan', 'spicy']`.

## Try this

1. Leave out the last slash: `curl -i http://127.0.0.1:8000/dishes/2` answers
   `HTTP/1.1 301 Moved Permanently` with `Location: /dishes/2/`. Django's `CommonMiddleware`
   adds the slash for you.
2. `curl -i -X POST http://127.0.0.1:8000/` answers `HTTP/1.1 403 Forbidden`, "CSRF verification
   failed. Request aborted.", and `runserver` logs `Forbidden (CSRF cookie not set.): /`. A POST
   needs a CSRF token; the admin's forms send one.

## Belongs to

- Issues [006](../../issues/006-the-menu-page.md) (the menu view and `urls.py`),
  [007](../../issues/007-the-dish-page.md) (`<int:pk>`, `get_object_or_404()`),
  [009](../../issues/009-dietary-tags.md) (`request.GET`), [011](../../issues/011-the-qr-code.md)
  (`@staff_member_required`).
- [How a Django request works](../learn/how-a-django-request-works.md), "Status codes".
- [Django: How Django processes a request](https://docs.djangoproject.com/en/6.1/topics/http/urls/#how-django-processes-a-request)
  and [`QueryDict`](https://docs.djangoproject.com/en/6.1/ref/request-response/#querydict-objects).
- [MDN: An overview of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview),
  [status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status) and
  [headers](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers).
