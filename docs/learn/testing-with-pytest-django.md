# Testing with pytest and pytest-django

Every issue ends with tests, and `scripts/check.sh` runs them all before each commit. A test is
a small program that sets up a situation, does one thing, and checks the result. **pytest** runs
them; **pytest-django** adds what Django projects need: a test database, a test browser, and a
way to count queries.

## Why tests

You could check each feature by clicking through the site. But from issue 006 on, every issue
changes the same view and template as the one before (SPEC.md §9), and nobody clicks through
the whole menu after every change. The tests do, in a few seconds, every time. When issue 009's
diet filter breaks issue 008's "Sold out" label, a test says so before your pull request does.

```python
def test_a_category_with_dishes_cannot_be_deleted(
    make_dish: Callable[..., Dish],
) -> None:
    dish = make_dish()

    with pytest.raises(ProtectedError):
        dish.category.delete()
```

- pytest finds the files named `test_*.py` in `tests/`, and runs each function named `test_*`.
- A plain `assert` is enough: when it fails, pytest shows the values on both sides.
- `pytest.raises(...)` passes only if the code inside raises that exception.
- The blank lines split the test into **arrange** (make the data), **act** (the one thing you
  test) and **assert** (check the result). The name says the rule in plain English
  (CONTRIBUTING.md, Tests).

## The test database

A test file that touches the database starts with `pytestmark = pytest.mark.django_db`. Without
it, pytest-django stops the test:

```text
E       RuntimeError: Database access not allowed, use the "django_db" mark, or the "db" or "transactional_db" fixtures to enable it.
```

- The tests get their **own, empty database**, built from your migrations. Your
  `var/db.sqlite3` is never touched, and the dishes you made by hand are not there.
- Because the migrations run, the data migration runs too: the 14 EU allergens exist in every
  test (issue 010).
- Each test runs inside a **transaction**, a group of database changes that is undone as a
  whole at the end. So no test sees another test's data, and their order doesn't matter.

## Fixtures and the make_* factories

A test's arguments are **fixtures**: pytest reads the name, builds the value, and passes it in.
pytest-django brings `db`, `client`, `admin_client`, `settings` and `django_assert_num_queries`.
Ours live in `tests/conftest.py`, which every test file sees without an import:

```python
@pytest.fixture
def make_dish(make_category: Callable[..., Category]) -> Callable[..., Dish]:
    """Make a dish: `make_dish()`, or `make_dish(name="Margherita", position=1)`.

    Without a `category`, each dish gets a new one of its own.
    """

    def make(**fields: Any) -> Dish:
        fields.setdefault("name", f"Dish {Dish.objects.count() + 1}")
        fields.setdefault("price", Decimal("10.00"))
        if "category" not in fields:
            fields["category"] = make_category()
        return Dish.objects.create(**fields)

    return make
```

- It is a **factory**: a fixture that returns a function, so a test can make as many dishes as
  it needs, and name only the fields it is about: `make_dish(name="Lasagne",
  is_available=False)`.
- `setdefault` fills in what the test didn't give: a name, a price, a fresh category.
- **Fixtures can ask for fixtures.** `make_dish` asks for `make_category`, which asks for `db`.
- `make_photo` builds a tiny orange JPEG in memory with Pillow, as if a browser uploaded it.

## Autouse fixtures and the settings fixture

Some fixtures should run for every test, without each test asking. `autouse=True` does that:

```python
@pytest.fixture(autouse=True)
def _media_root_in_tmp_path(settings: Settings, tmp_path: Path) -> None:
    # Photos uploaded by tests go to a temporary folder that pytest deletes,
    # never to your real var/media/.
    settings.MEDIA_ROOT = tmp_path / "media"
```

- **`tmp_path`** (from pytest) is a new, empty folder for each test.
- **`settings`** (from pytest-django) changes a Django setting for one test only, and puts the
  old value back afterwards. Issue 011 fixes the QR code's address this way, so the test passes
  whatever your `.env` says: `settings.SITE_URL = "http://192.168.1.20:8000"`.
- The `_` at the start of the name says "no test asks for this by name".

## client, admin_client and the response

**`client`** is a test browser that isn't logged in, like a guest. **`admin_client`** is the
same, already logged in as a superuser. Both send requests through `urls.py`, the view and the
template, without a server ([how-a-django-request-works.md](how-a-django-request-works.md)):

```python
def test_the_table_card_is_for_staff_only(client: Client) -> None:
    response = client.get("/table-card/")

    assert response.status_code == 302
    assert response["Location"].startswith("/admin/login/")
```

- `client.get("/", {"diet": "vegan"})` opens `/?diet=vegan`. `admin_client.post(url, {...})`
  sends a form, like pressing Save; `follow=True` then follows the redirect.
- **`response.status_code`**: 200, 302, 403, 404…
- **`response.content`** is the HTML as **bytes**, so you compare with `b"..."`:
  `b"Sold out" in response.content`. A `b"..."` can only hold plain ASCII characters, so a
  text with a `€` in it needs `"€1.50".encode()`. And remember escaping: `<b>` arrives as
  `&lt;b&gt;`.
- **`response.context`** is the dictionary the view passed to `render()`. It checks what the
  view *chose*, not how the HTML looks: `{dish.name for dish in response.context["dishes"]}`.

## Counting queries: django_assert_num_queries

The menu page must run a fixed number of queries, however many dishes there are (SPEC.md §6).
This fixture fails the test when the code inside the `with` runs a different number:

```python
    milk = Allergen.objects.get(name="Milk")
    for _ in range(4):
        make_dish().allergens.add(milk)

    # The restaurant, the dishes, and one query for every dish's allergens.
    with django_assert_num_queries(3):
        response = client.get("/")
```

Make **several** dishes: with only one, a query per dish looks like a fixed number. When it
fails, it prints every query it counted. Worked example
[05](../examples/05-n-plus-one-queries.md) breaks this test on purpose.

## One test, many inputs: parametrize

`@pytest.mark.parametrize` runs the same test once per line of inputs. Issue 009 checks every
diet filter, and an unknown one, with one test:

```python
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
```

Each line becomes a test of its own, with an ID in square brackets made from its inputs:
`test_the_diet_filter[vegan-shown1]` is the second line (pytest counts `shown` from 0).
`uv run pytest -v` lists all five.

## Reading a failing test's output

Here the vegan filter in `menu/views.py` was broken on purpose, to filter on `is_vegetarian`.
`uv run pytest -k diet_filter` prints, after its header:

```text
tests/menu/test_dietary.py .F...                                         [100%]

=================================== FAILURES ===================================
______________________ test_the_diet_filter[vegan-shown1] ______________________

client = <django.test.client.Client object at 0x108884640>
make_dish = <function make_dish.<locals>.make at 0x1088dd2d0>, diet = 'vegan'
shown = {'Salad'}

    @pytest.mark.parametrize(
    ...
        response = client.get("/", {"diet": diet})
    
        dishes = {dish.name for dish in response.context["dishes"]}
>       assert dishes == shown
E       AssertionError: assert {'Margherita', 'Salad'} == {'Salad'}
E         
E         Extra items in the left set:
E         'Margherita'
E         Use -v to get more diff

tests/menu/test_dietary.py:91: AssertionError
=========================== short test summary info ============================
FAILED tests/menu/test_dietary.py::test_the_diet_filter[vegan-shown1] - Asser...
================= 1 failed, 4 passed, 100 deselected in 0.19s ==================
```

1. **`.F...`**: one dot per passing test, an `F` per failure. Four of five passed.
2. **The title**, `test_the_diet_filter[vegan-shown1]`: which test, with which inputs.
3. **The arguments**: `diet = 'vegan'`, `shown = {'Salad'}`.
4. **`>`** marks the line that failed, and the **`E`** lines say why: the page showed
   `Margherita` too, which is vegetarian but not vegan. So look at the view's vegan branch.

If a new test passes at once, break the code on purpose and check that it fails. A test that
can't fail proves nothing.

## Running some of the tests

```sh
uv run pytest                                 # everything
uv run pytest tests/menu/test_sold_out.py     # one file
uv run pytest -k sold_out                     # tests with "sold_out" in their name
uv run pytest -k the_dish_page_says_sold_out  # one test, by a piece of its name
uv run pytest -x --lf                         # only the last failures; stop at the first
```

`-k` keeps the tests whose name contains the text and **deselects** the rest; add `-v` to list
each one. The end of `uv run pytest -k sold_out` (your numbers depend on how far you are):

```text
tests/menu/test_sold_out.py ......                                       [100%]

======================= 6 passed, 99 deselected in 0.69s =======================
```

## Further reading

- [pytest: Get started](https://docs.pytest.org/en/stable/getting-started.html): a first test,
  `assert` and `pytest.raises`.
- [pytest: How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html), in
  particular [factories as fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html#factories-as-fixtures)
  and [autouse fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html#autouse-fixtures-fixtures-you-don-t-have-to-request).
- [pytest: How to parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html) and
  [which tests to run](https://docs.pytest.org/en/stable/how-to/usage.html#specifying-which-tests-to-run)
  (`-k`, a file, one test).
- [pytest-django: Database access](https://pytest-django.readthedocs.io/en/latest/database.html):
  the `django_db` mark and the test database.
- [pytest-django: Helpers](https://pytest-django.readthedocs.io/en/latest/helpers.html):
  `client`, `admin_client`, [`settings`](https://pytest-django.readthedocs.io/en/latest/helpers.html#settings)
  and [`django_assert_num_queries`](https://pytest-django.readthedocs.io/en/latest/helpers.html#django-assert-num-queries).
- [Django: The test client](https://docs.djangoproject.com/en/6.1/topics/testing/tools/#the-test-client):
  `get`, `post`, `follow`, and what a response holds.
