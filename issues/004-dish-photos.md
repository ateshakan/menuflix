# Dish photos

Status: todo · Opened: 2026-11-30 · Milestone: M1 · Depends on: 003

## Why

Guests choose with their eyes. A photo of the Diavola sells it better than any description, so
each dish can have one (SPEC.md §5).

A photo is a new kind of data. It is not a number or a text in a table: it is a file, uploaded
by the staff while the site runs. It doesn't belong in git, and it isn't one of our static
files (`site.css`) either. Django calls these **media files**. This issue sets up where they go
on disk, how a browser can fetch them, and shows a small thumbnail of each photo in the admin.

## What you'll build

- Pillow, the image library Django needs to handle images.
- Two settings for uploads: files go to `var/media/`, and while you develop, `runserver` serves
  them under `/media/`.
- An optional `photo` on each dish, uploaded in the admin to `var/media/dishes/`, and its
  migration `menu/migrations/0003_dish_photo.py`.
- A thumbnail in the admin's dish list and on each dish's page.
- `tests/menu/test_photos.py`, and two new fixtures: one keeps the test photos out of
  `var/media/`, the other makes a small JPEG.

Not in this issue: photos on the menu page (006) and on the dish page (007), and making photos
smaller.

## Before you start

Read:
- SPEC.md §3 (Pillow), §4 (`var/`), §5 (`Dish.photo`), §7 (the last line).
- CONTRIBUTING.md: Admin (HTML from Python only through `format_html()`), Tests.
- `docs/learn/templates-and-static-files.md`: static files and media files, and why we keep them
  apart.
- `docs/learn/the-django-admin.md`: list columns that are methods.
- [Django: Managing files](https://docs.djangoproject.com/en/6.1/topics/files/), the part "Using
  files in models": what `photo.name` and `photo.url` are.
- [Django: Serving files uploaded by a user during development](https://docs.djangoproject.com/en/6.1/howto/static-files/#serving-files-uploaded-by-a-user-during-development):
  the code step 3 adds to `config/urls.py`.

What you use from earlier issues: `Dish`, `DishAdmin` and `make_dish` (003); `make_category`
(002); and the `var/` folder, which git ignores (001).

Words you'll meet:
- **Media files**: files people upload while the site runs, like the dish photos. Static files
  (`site.css`) are part of the code and live in git. Media files are data, like the rows in the
  database, and stay on the computer that received them.
- **Pillow**: the Python library for images. Django uses it to check that an upload really is
  an image.
- **`MEDIA_ROOT` and `MEDIA_URL`**: the folder on disk where uploads go, and the start of their
  web address.
- **Escaping**: turning the characters that mean something in HTML, like `<` and `"`, into
  harmless text (`&lt;`, `&quot;`), so a value can't break the page or add code to it.
- **`format_html()`**: Django's safe way to build a small piece of HTML in Python. It escapes
  every value you put in.
- **Autouse fixture**: a fixture every test gets without asking for it.

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 004-dish-photos
```

## Steps

### 1. Install Pillow

`ImageField` needs Pillow. Add it to the project:

```sh
uv add pillow
```

```text
Resolved 19 packages in 36ms
Installed 1 package in 8ms
 + pillow==13.0.0
```

(Your times will differ, and the first time uv also downloads the package.) `uv add` does three
things:

- **It installs Pillow** into `.venv/`.
- **It adds Pillow to `pyproject.toml`**, which now lists:

  ```toml
  dependencies = [
      "django>=6.1,<6.2",
      "pillow>=13.0.0",
  ]
  ```

- **It writes the exact version into `uv.lock`**, so every `uv sync` installs the same one.

Commit both files: anyone who clones your fork, including you on another laptop, gets Pillow
with `uv sync`. SPEC.md §3 already lists Pillow, so the table needs no new line. Check it worked:

```sh
uv run python -c "import PIL; print(PIL.__version__)"
```

```text
13.0.0
```

(`PIL` is Pillow's name inside Python, for historical reasons.)

- [ ] Pillow is in `pyproject.toml` and `uv.lock`.

### 2. Where the uploads go

Open `config/settings.py` and add at the bottom, below `STATICFILES_DIRS`:

```python
# Uploaded files (the dish photos, issue 004). They are data, not code: they live in
# var/media/ (git-ignored), and runserver serves them under /media/ while DEBUG is on.
MEDIA_ROOT = BASE_DIR / "var" / "media"
MEDIA_URL = "media/"
```

- **`MEDIA_ROOT`** is the folder for uploaded files. `BASE_DIR` is the project folder (where
  `manage.py` is), so this is `var/media/`, next to your database. Django creates the folder
  when the first file arrives.
- **`var/` is git-ignored** (see `.gitignore`). Photos are data, like the database rows that
  point to them, and each copy of the project has its own.
- **`MEDIA_URL`** is the start of a photo's web address: the file
  `var/media/dishes/margherita.jpg` is at `/media/dishes/margherita.jpg`. Django adds the `/` in
  front by itself, as it does for `STATIC_URL`.
- **Two folders, on purpose**: `static/` holds what we write (the CSS, in git), `var/media/`
  holds what the staff upload. Kept apart, an upload can never overwrite `site.css`.

- [ ] `MEDIA_ROOT` and `MEDIA_URL` are at the bottom of `config/settings.py`.

### 3. Serve the photos while you develop

Saving a file in `var/media/` is not enough: a browser can only fetch what has a URL. Replace
everything in `config/urls.py` with:

```python
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

from config import views

# The titles of the admin pages. Set before `urlpatterns`, like everything that
# changes `admin.site`.
admin.site.site_header = "Menuflix admin"
admin.site.site_title = "Menuflix admin"
admin.site.index_title = "Manage the menu"

urlpatterns = [
    path("", views.home, name="home"),
    path("admin/", admin.site.urls),
]

# Serve the uploaded photos from MEDIA_ROOT. static() does it only while DEBUG is on:
# it is for your laptop, not for a real server.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

The new lines are the first two imports and the last three lines; the rest is the skeleton's.

- **`static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)`** makes one URL pattern:
  "an address that starts with `/media/` is a file in `MEDIA_ROOT`; send it". The helper is
  called `static()`, but it serves any folder you give it.
- **Only while `DEBUG` is on.** With `DJANGO_DEBUG=false`, `static()` gives back an empty list
  and adds nothing. Django is not built to serve files on a real server; there, a web server
  such as nginx does it. We never deploy (SPEC.md §2 #11), so `runserver` is all we need.
- **`urlpatterns +=`** adds that pattern at the end of the list.
- **`from django.conf import settings`** gives you the settings of the running project, with
  Django's defaults filled in. Always import settings this way, not from `config`.

- [ ] `config/urls.py` serves `MEDIA_URL` from `MEDIA_ROOT`.

### 4. The `photo` field

In `menu/models.py`, add one field to `Dish`, below `position`. The class now reads:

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
```

- **`models.ImageField`**: a file field that only takes images. Django opens every upload with
  Pillow, and refuses a file that isn't an image.
- **`upload_to="dishes/"`**: the folder inside `MEDIA_ROOT`. Photos land in
  `var/media/dishes/`.
- **`blank=True`**: the photo is optional. A dish without one is fine (SPEC.md §5).
- **The database doesn't hold the picture.** The column holds the file's name only, a text such
  as `dishes/margherita.jpg`. The picture itself is a file in `var/media/`.

Make the migration and run it:

```sh
uv run python manage.py makemigrations menu
```

```text
Migrations for 'menu':
  menu/migrations/0003_dish_photo.py
    + Add field photo to dish
```

```sh
uv run python manage.py migrate
```

```text
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, menu, sessions
Running migrations:
  Applying menu.0003_dish_photo... OK
```

If you run `sqlmigrate menu 0003` (the number of your file), the SQL is long, because SQLite
rebuilds the whole table to add a column. Two parts of it matter: the new column is `"photo" varchar(100) NOT NULL`, a text
of at most 100 characters (the file's name, not the image), and the dishes you already have get
`''`, the empty text, which means "no photo".

- [ ] `Dish` has a `photo`, and `0003_dish_photo.py` is applied.

### 5. A thumbnail in the admin

Replace everything in `menu/admin.py` with:

```python
from django.contrib import admin
from django.utils.html import format_html

from menu.models import Category, Dish


class DishInline(admin.TabularInline):
    model = Dish
    fields = ["name", "price", "position"]
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "position"]
    list_editable = ["position"]
    inlines = [DishInline]


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ["thumbnail", "name", "category", "price", "position"]
    list_display_links = ["thumbnail", "name"]
    list_editable = ["price", "position"]
    list_filter = ["category"]
    search_fields = ["name", "description"]
    list_select_related = ["category"]
    readonly_fields = ["thumbnail"]

    @admin.display(description="Preview")
    def thumbnail(self, dish: Dish) -> str:
        if not dish.photo:
            return "-"
        return format_html('<img src="{}" alt="" width="80">', dish.photo.url)
```

What changed: the `format_html` import, and in `DishAdmin` the `"thumbnail"` column at the front,
`list_display_links`, `readonly_fields` and the `thumbnail` method. `DishInline` and
`CategoryAdmin` are as before.

- **`def thumbnail(self, dish: Dish) -> str`**: a column doesn't have to be a field. Put the name
  of a method of the `ModelAdmin` in `list_display`, and the admin calls it for every row, with
  that row's dish, and shows what it returns.
- **`@admin.display(description="Preview")`**: the column's heading. Without it, the heading
  would be "Thumbnail". Not "Photo": the upload field on the dish's page is already called
  "Photo", and two things with the same label on one form are confusing.
- **`if not dish.photo: return "-"`**: a dish without a photo has an empty `photo`, which counts
  as `False`. Asking an empty photo for its `.url` is an error (you'll see it in step 6), so the
  method checks first.
- **`format_html('<img src="{}" alt="" width="80">', dish.photo.url)`** works like
  `str.format()`: the `{}` is replaced by the URL. It does two things an f-string can't:
  - **It escapes the URL.** If a file name held a `"` or a `<`, it becomes `&quot;` or `&lt;`,
    so it can't end the `src` and add HTML of its own.
  - **It marks the result as safe.** The admin escapes everything a method returns, unless it is
    marked safe. With an f-string you would see the text `<img src="...">` in the list, not the
    picture.

  That is the rule in CONTRIBUTING.md (Admin): HTML from Python only through `format_html()`.
  Worked example 06 shows both cases.
- **`alt=""`**: the dish's name is right next to the photo, so the picture adds nothing for
  someone using a screen reader. An empty `alt` says "decorative, skip it".
- **`width="80"`**: shows the photo 80 pixels wide. The browser still downloads the whole file
  (Watch out).
- **`list_display_links = ["thumbnail", "name"]`**: only the first column links to the dish's
  page, unless you say otherwise. The first column is now the photo; this keeps the name a link
  as well.
- **`readonly_fields = ["thumbnail"]`**: the dish's own page shows the thumbnail too, below the
  upload field. A method only appears on the form when it is listed here, and it is read-only:
  nobody types a thumbnail.

- [ ] The dish list has a Preview column, and the name is still a link.

### 6. Try it in the admin

Start `runserver` and open **Dishes**: there is a Preview column, with `-` for every dish.

1. Open Margherita. Next to "Photo", choose a photo from your laptop (a JPEG or PNG; the file
   picker only offers images), and **Save**. Back on the list, the thumbnail is there.
2. In a second terminal (leave `runserver` running), look in the folder:

   ```sh
   ls var/media/dishes/
   ```

   ```text
   margherita.jpg
   ```

   Your file keeps the name it had on your laptop. Open
   <http://127.0.0.1:8000/media/dishes/margherita.jpg> (with your file's name): that is the
   photo, served by `runserver` thanks to step 3.
3. Open Margherita again. Under "Photo" you now see "Currently: dishes/margherita.jpg", a
   "Clear" box and "Change:" with a file button, and below, the thumbnail, labelled "Preview"
   (from `@admin.display`).
4. Choose the *same* file again and **Save**. Look in the folder:

   ```text
   margherita_7g90TjG.jpg
   margherita.jpg
   ```

   Django never overwrites a file: when the name is taken, it adds `_` and 7 random characters.
   The dish now uses the new file. The old one stays where it is (Watch out).
5. Copy any text file, rename the copy `notes.jpg`, and upload it. The admin refuses: "Upload a
   valid image. The file you uploaded was either not an image or a corrupted image." That is
   Pillow failing to open it.

Then look at a photo from the shell (`uv run python manage.py shell`). Your file names may differ;
this is right after the first upload in point 1:

```pycon
>>> from menu.models import Dish
>>> margherita = Dish.objects.get(name="Margherita")
>>> margherita.photo
<ImageFieldFile: dishes/margherita.jpg>
>>> margherita.photo.name
'dishes/margherita.jpg'
>>> margherita.photo.url
'/media/dishes/margherita.jpg'
>>> diavola = Dish.objects.get(name="Diavola")
>>> bool(diavola.photo)
False
>>> diavola.photo.url
Traceback (most recent call last):
  ...
ValueError: The 'photo' attribute has no file associated with it.
```

- **`photo.name`** is what the database stores: the path inside `MEDIA_ROOT`.
- **`photo.url`** is `MEDIA_URL` plus that name: the address the `<img>` uses.
- **An empty photo is `False`**, and has no URL. That `ValueError` is why `thumbnail` checks
  `if not dish.photo` first.

- [ ] You uploaded a photo, found it in `var/media/dishes/`, and opened it at `/media/...`.
- [ ] The admin refused a file that is not an image.

### 7. Keep the test photos out of `var/media/`

Tests upload photos too. The test database is thrown away after each test, but files on disk
are not: without help, every test run would add files to your real `var/media/dishes/`.

Open `tests/conftest.py`. Replace the imports below the docstring with:

```python
import io
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from pytest_django import Settings

from menu.models import Category, Dish
```

Add this fixture right below the imports, above `make_category`:

```python
@pytest.fixture(autouse=True)
def _media_root_in_tmp_path(settings: Settings, tmp_path: Path) -> None:
    # Photos uploaded by tests go to a temporary folder that pytest deletes,
    # never to your real var/media/.
    settings.MEDIA_ROOT = tmp_path / "media"
```

And this one at the bottom of the file, below `make_dish`:

```python
@pytest.fixture
def make_photo() -> Callable[..., SimpleUploadedFile]:
    """Make a small JPEG, as if a browser uploaded it: `make_photo("pizza.jpg")`."""

    def make(name: str = "photo.jpg") -> SimpleUploadedFile:
        buffer = io.BytesIO()
        Image.new("RGB", (40, 30), "orange").save(buffer, "JPEG")
        return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")

    return make
```

How they work:

- **`autouse=True`**: every test gets `_media_root_in_tmp_path` without naming it. The `_` at
  the start of its name says no test is meant to ask for it.
- **`settings`** is a pytest-django fixture: a change to a setting through it lasts for one test,
  and is undone afterwards.
- **`tmp_path`** is a pytest fixture: a new, empty folder for each test, in your computer's
  temporary folder. pytest removes old ones by itself.
- **`make_photo`** makes a real JPEG without any file on disk. `Image.new("RGB", (40, 30),
  "orange")` is Pillow drawing a 40 by 30 pixel orange picture. `.save(buffer, "JPEG")` writes it
  into `io.BytesIO()`, a file that only lives in memory. `SimpleUploadedFile` wraps those bytes
  the way Django wraps a browser's upload: with a file name and a content type.
- **Why a real image?** `ImageField` opens every upload with Pillow. A few random bytes would be
  refused, and one of the tests below relies on exactly that.
- **`make_photo` doesn't ask for `db`**: it makes a file, not a database row.

- [ ] `tests/conftest.py` has `_media_root_in_tmp_path` and `make_photo`.

### 8. Tests

Create `tests/menu/test_photos.py`:

```python
from collections.abc import Callable
from pathlib import Path

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from menu.models import Category, Dish

pytestmark = pytest.mark.django_db


def test_the_admin_uploads_a_photo(
    admin_client: Client,
    make_category: Callable[..., Category],
    make_photo: Callable[..., SimpleUploadedFile],
) -> None:
    response = admin_client.post(
        "/admin/menu/dish/add/",
        {
            "category": make_category().pk,
            "name": "Margherita",
            "price": "8.50",
            "position": 0,
            "photo": make_photo("margherita.jpg"),
        },
    )

    assert response.status_code == 302
    dish = Dish.objects.get()
    assert dish.photo.name.startswith("dishes/margherita")
    assert (Path(settings.MEDIA_ROOT) / dish.photo.name).is_file()


def test_a_file_that_is_not_an_image_is_refused(
    admin_client: Client, make_category: Callable[..., Category]
) -> None:
    not_a_photo = SimpleUploadedFile("notes.jpg", b"just some text")

    response = admin_client.post(
        "/admin/menu/dish/add/",
        {
            "category": make_category().pk,
            "name": "Margherita",
            "price": "8.50",
            "position": 0,
            "photo": not_a_photo,
        },
    )

    assert response.status_code == 200
    assert b"Upload a valid image" in response.content
    assert not Dish.objects.exists()


def test_a_photo_is_optional(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish()

    dish.full_clean()

    assert not dish.photo


def test_the_admin_list_shows_a_thumbnail(
    admin_client: Client,
    make_dish: Callable[..., Dish],
    make_photo: Callable[..., SimpleUploadedFile],
) -> None:
    dish = make_dish(photo=make_photo("pizza.jpg"))

    response = admin_client.get("/admin/menu/dish/")

    assert f'<img src="{dish.photo.url}"'.encode() in response.content
```

Run them:

```sh
uv run pytest tests/menu/test_photos.py -v
```

```text
tests/menu/test_photos.py::test_the_admin_uploads_a_photo PASSED         [ 25%]
tests/menu/test_photos.py::test_a_file_that_is_not_an_image_is_refused PASSED [ 50%]
tests/menu/test_photos.py::test_a_photo_is_optional PASSED               [ 75%]
tests/menu/test_photos.py::test_the_admin_list_shows_a_thumbnail PASSED  [100%]
```

What the tests prove:

- **`test_the_admin_uploads_a_photo`** posts the "Add dish" form as a browser would, with a file
  in it. (The dish page has no inline, so there is no management form to send.) It checks the
  name with `startswith`, not `==`, because Django may add random characters to it. Then it
  checks that the file really is on disk: `Path(settings.MEDIA_ROOT) / dish.photo.name` joins
  the folder and the name, and `MEDIA_ROOT` is the temporary folder from step 7.
- **`test_a_file_that_is_not_an_image_is_refused`**: some text, with a `.jpg` name. Pillow can't
  open it, so the admin shows the form again (200) with the message, and saves no dish.
- **`test_a_photo_is_optional`**: `full_clean()` accepts a dish without a photo (`blank=True`).
- **`test_the_admin_list_shows_a_thumbnail`**: `make_dish(photo=make_photo(...))` saves the
  dish *and* stores its file. The test then looks for the `<img src="...">` that `format_html`
  built. With an f-string in `thumbnail`, the admin would escape it and this test would fail.

Then the whole quality gate:

```sh
scripts/check.sh
```

- [ ] The tests above pass.
- [ ] `scripts/check.sh` passes.

## Done when

- [ ] Pillow is a dependency, in `pyproject.toml` and `uv.lock`.
- [ ] Uploads go to `var/media/`, and `runserver` serves them under `/media/` while `DEBUG` is
      on.
- [ ] A dish has an optional photo (test); the admin uploads it to `var/media/dishes/` (test)
      and refuses a file that isn't an image (test).
- [ ] The dish list shows a thumbnail (test), and so does the dish's page.
- [ ] Test photos go to a temporary folder, never to `var/media/`.
- [ ] `make_photo` is in `tests/conftest.py`.
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

```sh
git switch main && git pull
git switch -c 004-dish-photos    # already done before step 1
```

Suggested commits, one per step that works (each one passes `scripts/check.sh`):
1. `Add Pillow`
2. `Store uploads in var/media and serve them in development`
3. `Add a photo to dishes, with a thumbnail in the admin`
4. `Test dish photos`
5. `Close 004 in the issue`

Your photos are not in git (`var/` is ignored), only the code that handles them. Open a pull
request in your fork (base: your fork's `main`, not the original repository) titled "Dish
photos", with a screenshot of the admin's dish list showing a thumbnail. `docs/workflow/git.md`
has every step.

## Watch out

- **Phone photos are large.** A photo straight from a phone is often several MB and about 4000
  pixels wide. `width="80"` only changes how big it *looks*: the browser still downloads every
  byte. From issue 006 on, every guest downloads every photo on the menu, and the page will be
  slow on a phone network. Make each photo smaller before you upload it: about 1200 pixels wide
  is plenty, a few hundred KB. Your phone's or laptop's photo editor can export a smaller copy.
- **An iPhone photo in `.heic` is refused**: "Upload a valid image. The file you uploaded was
  either not an image or a corrupted image." Pillow can't read HEIC, so to Django it is not an
  image. Export the photo as JPEG first.
- **Added the field before installing Pillow?** `makemigrations` (and `runserver`) stop with
  `menu.Dish.photo: (fields.E210) Cannot use ImageField because Pillow is not installed.` Run
  `uv add pillow`, or `uv sync` if Pillow is already in `pyproject.toml`.
- **A broken image instead of the thumbnail?** The file is in `var/media/` but its URL answers
  404. Step 3 is missing, or `DJANGO_DEBUG` is not `true` in your `.env`.
- **Old photos stay on disk.** When you change or clear a photo, or delete a dish, Django never
  deletes the file. On your laptop that does no harm; delete old files by hand if they bother
  you.
- **Forgot `autouse=True`?** The tests still pass, but every run leaves files such as `pizza.jpg`
  and `margherita_ruTXtcz.jpg` in your real `var/media/dishes/`.
- **An f-string instead of `format_html()`** shows `<img src="...">` as text in the list, because
  the admin escapes it. Never "fix" that with `mark_safe(f"...")`: that switches escaping off for
  everything inside, file names included (worked example 06).

## Worked example

- [06, escaping and format_html](../docs/examples/06-escaping-and-format-html.md): after step 5,
  put `<script>` in a dish's name, then compare an f-string with `format_html()` and see why
  `mark_safe` is dangerous.

## Further reading

- [Django: Managing files](https://docs.djangoproject.com/en/6.1/topics/files/): `photo.name`,
  `photo.url` and where Django stores a file.
- [Django: `ImageField`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#imagefield) and
  [`upload_to`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.FileField.upload_to).
- [Django: `MEDIA_ROOT`](https://docs.djangoproject.com/en/6.1/ref/settings/#media-root) and
  [`MEDIA_URL`](https://docs.djangoproject.com/en/6.1/ref/settings/#media-url): what each one is
  for, and why they must differ from the static ones.
- [Django: Serving files uploaded by a user during development](https://docs.djangoproject.com/en/6.1/howto/static-files/#serving-files-uploaded-by-a-user-during-development):
  `static()` in `urls.py`, and why it is for development only.
- [Django: File uploads](https://docs.djangoproject.com/en/6.1/topics/http/file-uploads/): how a
  browser sends a file, and what Django receives.
- [Django: `format_html()`](https://docs.djangoproject.com/en/6.1/ref/utils/#django.utils.html.format_html):
  why it is safer than building HTML with `%`, `.format()` or an f-string.
- [Django: The `display` decorator](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.display)
  and [`readonly_fields`](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#django.contrib.admin.ModelAdmin.readonly_fields):
  methods as columns and on the form.
- [Pillow: `Image.new`](https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new):
  how `make_photo` draws its little orange picture.
- [pytest: Autouse fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html#autouse-fixtures-fixtures-you-don-t-have-to-request)
  and [`tmp_path`](https://docs.pytest.org/en/stable/how-to/tmp_path.html): the two pytest
  features behind `_media_root_in_tmp_path`.
- [MDN: `<img>`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/img):
  `src`, `alt` (and when it should be empty) and `width`.
