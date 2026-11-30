# How we write code here

The rules every issue follows. They are short on purpose: when in doubt, copy what the code
already does, and keep it simple.

## Before you call something done

- `scripts/check.sh` passes: ruff, ruff format, pyrefly and the tests.
- The issue's checkboxes are ticked, and its `Status:` line says `done`.

If `ruff format --check` fails, run `uv run ruff format` and look at what it changed. If
`ruff check` fails, many errors fix themselves with `uv run ruff check --fix`; read the rest.

## Models

- One app, `menu`. All models are in `menu/models.py`.
- Every model has a `__str__` (the admin and the shell show it). A model that is shown as a
  list has a `Meta.ordering`, so the list always comes in the same order.
- Order inside a model class: fields, then `class Meta`, then `__str__`, then
  `get_absolute_url`, then other methods. (ruff checks it: rule DJ012.)
- A rule about the data goes into the model: a validator on the field, or `clean()` when it
  involves two fields. Then the admin shows the error next to the field.
- Never edit a migration that is already merged into `main`. Make a new one.
- After changing a model: `uv run python manage.py makemigrations`, read the file it wrote,
  `uv run python manage.py migrate`, and commit the migration with the model.

## Admin

- One `@admin.register(Model)` class per model the staff edit, in `menu/admin.py`. Fixed data
  that nobody edits (the allergens, issue 010) needs no admin page.
- Lists, not tuples, for `list_display`, `fields` and friends, as in the Django tutorial:
  `list_display = ["name", "price"]`. A one-item tuple without its comma is a classic bug.
- HTML from Python only through `format_html()` (worked example 06), never an f-string.

## Views and templates

- Function-based views in `menu/views.py`, each with a URL name in `menu/urls.py`.
- Templates in `menu/templates/menu/`, each page extending `base.html`. A piece of HTML
  used on two pages goes into its own template, pulled in with `{% include %}`.
- Links with `{% url 'name' %}`, never a typed path. Static files with `{% static %}`.
- A view loads everything its template shows, in a fixed number of queries
  (`select_related`, `prefetch_related`). A test counts them.
- Semantic HTML: `<main>`, `<h1>`–`<h3>`, `<ul>`, `<a>` for links. Images have an `alt`.

## CSS

- One file, `static/css/site.css`. Mobile first: plain rules are for phones; wider screens
  get `@media (min-width: …)` rules at the bottom.
- Colours and sizes come from the variables in `:root`.
- Class names describe what a thing *is* (`.dish`, `.price`, `.badge`), not how it looks.

## Type hints

Simple ones, where they help a reader: arguments and return types of functions
(`def menu(request: HttpRequest) -> HttpResponse:`), and `-> None` on tests. pyrefly runs in
its default mode: it complains about real mistakes, not about missing hints.

## Tests

- In `tests/`, one file per topic: `tests/menu/test_dishes.py`.
- `pytestmark = pytest.mark.django_db` at the top of a file that uses the database.
- Make data with the `make_*` fixtures in `tests/conftest.py`, not by hand in every test.
- A test reads as three blocks: arrange, act, assert, separated by blank lines.
- Test names say what should happen: `test_sold_out_dishes_are_greyed_out`.

## Git

You work in your own fork (README.md). One branch and one pull request per issue, named like
the issue file: `006-the-menu-page`. The pull request goes to **your fork's** `main`, never to
the original repository. Small commits with messages in the imperative ("Add the Dish model").
The full loop is in [docs/workflow/git.md](docs/workflow/git.md).
