# How a Django request works

Every page in Menuflix is one round trip: the phone or browser sends a **request** ("give me
`/`"), Django sends back a **response** (a status code and some HTML), and the browser shows it.
Knowing the steps in between tells you where to look when a page is missing, or when you get a
302 or a 404 where you expected a 200.

```text
phone ── GET /?diet=vegan ──▶ runserver ──▶ config/urls.py ──▶ menu/urls.py ──▶ views.menu
                                                                                    │
phone ◀── 200 + the HTML ──── runserver ◀── HttpResponse ◀── menu/menu.html ◀───────┘
```

## runserver: a web server on your laptop

A **server** is a program that waits for requests and answers them. `runserver` is the small
server that comes with Django, for development only:

```sh
uv run python manage.py runserver
```

```text
Watching for file changes with StatReloader
Performing system checks...

System check identified no issues (0 silenced).
November 30, 2026 - 12:40:48
Django version 6.1.3, using settings 'config.settings'
Starting WSGI development server at http://127.0.0.1:8000/
Quit the server with CONTROL-C.

WARNING: This is a development server. Do not use it in a production setting. Use a production WSGI or ASGI server instead.
For more information on production servers see: https://docs.djangoproject.com/en/6.1/howto/deployment/
```

- **`127.0.0.1`** is the address every computer uses for itself, and **`8000`** is the *port*,
  a numbered door on that address. Only your laptop can open it. Issue 012 starts the server
  on your Wi-Fi address instead, so phones in the room can reach it too.
- **"Watching for file changes"**: save a Python file and the server restarts by itself.
- **The warning is right**, but we never deploy (SPEC.md §2, decision 11). Keep the terminal
  visible while you work: it prints one line per request.

## The request

A request is a few lines of text. This is what `curl -v` (a browser for the terminal) sends for
the vegan menu. In your browser, the developer tools (F12), tab **Network**, show the same:

```text
> GET /?diet=vegan HTTP/1.1
> Host: 127.0.0.1:8000
> User-Agent: curl/8.7.1
> Accept: */*
```

- **The method**, `GET`, only reads. Forms that change something, like the admin's Save
  button, send a `POST` instead.
- **The path** is `/`, and the **query string** is everything after the `?`: `diet=vegan`.
- **Headers** add information, one per line. A logged-in browser also sends a `Cookie` (below).

## config/urls.py, then menu/urls.py: which view?

Django looks up the path in `config/urls.py`, the project's list of URLs:

```python
urlpatterns = [
    path("", include("menu.urls")),
    path("admin/", admin.site.urls),
]
```

`include("menu.urls")` hands the path to the `menu` app's own list, in `menu/urls.py`. If
nothing there matches, Django goes on to `admin/`:

```python
urlpatterns = [
    path("", views.menu, name="home"),
    path("dishes/<int:pk>/", views.dish_detail, name="dish_detail"),
    path("table-card/", views.table_card, name="table_card"),
]
```

- Django tries the patterns **from the top** and calls the view of the first one that matches.
  If none matches, the answer is **404 Not Found**.
- **`<int:pk>`** matches digits only and hands them to the view: `/dishes/2/` calls
  `dish_detail(request, pk=2)`. `/dishes/abc/` matches nothing, so it is a 404 too.
- **`name="home"`** lets the code build the URL without typing it: `{% url 'home' %}` in a
  template, `reverse("dish_detail", args=[self.pk])` in Python.

## The view: a function from request to response

A **view** is a Python function that takes the request and returns a response. The menu page,
from `menu/views.py`:

```python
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
```

- **`request.GET`** holds the query string, like a dictionary: with `?diet=vegan`,
  `request.GET.get("diet", "")` is `"vegan"`. Without it, the default `""`.
- **Never trust it**: a guest can type `?diet=chocolate` by hand. The `else` treats anything
  unknown as "show everything".
- **`render()`** fills the template with the **context**, the dictionary of names the template
  may use, and wraps the HTML in an `HttpResponse` with status 200. The other ways out are in
  the status codes table below.

## The template, and the requests after it

`render()` finds `menu/menu.html` in `menu/templates/`, and that template extends
`templates/base.html` ([templates-and-static-files.md](templates-and-static-files.md)). The
browser then reads the HTML and finds more to fetch: the stylesheet, each dish photo. Each is a
request of its own, and the `runserver` console shows them all:

```text
[30/Nov/2026 12:40:37] "GET /?diet=vegan HTTP/1.1" 200 1394
[30/Nov/2026 12:40:37] "GET /dishes/2/ HTTP/1.1" 200 876
Not Found: /dishes/999/
[30/Nov/2026 12:40:37] "GET /dishes/999/ HTTP/1.1" 404 2803
[30/Nov/2026 12:40:37] "GET /admin/ HTTP/1.1" 302 0
[30/Nov/2026 12:40:38] "GET /static/css/site.css HTTP/1.1" 200 4713
```

Each line reads: the time, the method and path, the **status code**, and the size of the answer
in bytes. Problems get an extra line, like `Not Found: /dishes/999/`.

## Status codes

The status code is a three-digit number at the start of every response. The first digit says
how it went: 2 is fine, 3 is "go elsewhere", 4 is "your request was wrong", 5 is "the server
broke".

| Code | Name | In Menuflix | Made by |
|---|---|---|---|
| 200 | OK | the menu, the dish page; an admin form shown again with its errors | `render()` |
| 302 | Found (a redirect) | `/admin/` or `/table-card/` without logging in; after Save in the admin | the admin, `@staff_member_required` |
| 403 | Forbidden | a second restaurant (issue 005), a staff user without the permission, a form without its CSRF token | `raise PermissionDenied` |
| 404 | Not Found | no pattern in `urls.py` matches; `/dishes/999/` | `get_object_or_404()`, `raise Http404` |
| 500 | Server Error | an exception in your code. With `DEBUG` on, the page shows the traceback | a bug |

The **CSRF token** is a hidden secret value inside every Django form. It proves the form came
from this site, so another website can't send the admin a form in your name.

A redirect has no page of its own. It carries a `Location` header, like
`Location: /admin/login/?next=/admin/`, and the browser asks for that address straight away.
`?next=/admin/` is a query string too: after you log in, the login page sends you on there.
Worked example [04](../examples/04-a-request-step-by-step.md) looks at all of these with
`curl -i`.

## The admin login and the session cookie

HTTP forgets everything between two requests. So how does the admin know it is you on the next
page? When you log in, Django checks your password, stores "this is user 1" in a **session** (a
row in the `django_session` table), and sends back a **cookie**: a small value the browser
keeps and sends with every later request to the same site.

```text
Set-Cookie: sessionid=ki8imsv3t3v7h9v64t1nmxcvamdfchm7; expires=Mon, 14 Dec 2026 11:40:55 GMT; HttpOnly; Max-Age=1209600; Path=/; SameSite=Lax
```

- The cookie holds a random key, never your password. `HttpOnly` hides it from JavaScript;
  `Max-Age=1209600` seconds is two weeks.
- On each request, two **middleware** layers (code that runs before every view, listed in
  `MIDDLEWARE` in `config/settings.py`) read the cookie, load the session, and set
  `request.user` to you. **Whoever has the cookie is logged in as you**: log out on a borrowed
  computer.
- Guests never log in (SPEC.md §2, decision 3). For them `request.user` is an "anonymous user",
  and the menu doesn't care.

## The test client makes the same trip

In a test, `client.get("/", {"diet": "vegan"})` goes through `config/urls.py`, the view and the
template exactly like the phone did, only without a server or a network. `admin_client` is the
same, already logged in as a superuser. From the skeleton's `tests/test_smoke.py`:

```python
def test_admin_needs_a_login(client: Client) -> None:
    response = client.get("/admin/")

    assert response.status_code == 302
    assert response["Location"] == "/admin/login/?next=/admin/"
```

More in [testing-with-pytest-django.md](testing-with-pytest-django.md).

## Further reading

- [MDN: How the web works](https://developer.mozilla.org/en-US/docs/Learn_web_development/Getting_started/Web_standards/How_the_web_works):
  what happens between typing an address and seeing the page.
- [MDN: An overview of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview):
  requests, responses and headers, with real examples.
- [MDN: HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status),
  and Julia Evans' one-page comic on [status codes](https://wizardzines.com/comics/status-codes/).
- [MDN: What is a URL?](https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics/What_is_a_URL):
  the path, the query string and the `#` part.
- [Django tutorial, part 3](https://docs.djangoproject.com/en/6.1/intro/tutorial03/): views,
  URLs, templates and 404s, built step by step.
- Django: [URL dispatcher](https://docs.djangoproject.com/en/6.1/topics/http/urls/),
  [Request and response objects](https://docs.djangoproject.com/en/6.1/ref/request-response/),
  [`runserver`](https://docs.djangoproject.com/en/6.1/ref/django-admin/#runserver).
- [MDN: Using HTTP cookies](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies) and
  [Django: How to use sessions](https://docs.djangoproject.com/en/6.1/topics/http/sessions/).
