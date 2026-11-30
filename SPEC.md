# Menuflix — spec

Status: agreed 2026-11-30. This file is the plan for the whole project; the issues in
`issues/` build it one piece at a time and point back here (`SPEC.md §5`). When a decision
changes, update this file in the same pull request.

## 1. Goal

A guest sits down in a restaurant, scans the QR code on the table with their phone, and reads
the menu: dishes grouped by category, with prices, photos, dietary badges and allergens. They
never log in.

The restaurant's staff build and change that menu in the **Django admin**: categories, dishes,
prices, photos, what is sold out today. The admin also shows the QR code to print.

It is built by interns and Erasmus students who are new to Django, each in their own fork of
this repository, so the rule for every decision is: **the simplest thing that works**, written
by hand, one issue at a time.

## 2. Decisions

| # | Decision | Why |
|---|---|---|
| 1 | **One restaurant per project.** The restaurant's details are one row, edited in the admin. | A menu app for one place needs no restaurant in every URL. Not chosen: many restaurants (a slug in every URL, one QR each). |
| 2 | **The Django admin is the staff interface.** No staff pages of our own, except the printable table card (#9). | The admin gives lists, forms, search, filters and logins for free. Building our own would double the work. |
| 3 | **Guests never log in.** Every guest page is public. | Nobody signs up to read a menu. |
| 4 | **Django's built-in `User`.** Only staff have accounts, created with `createsuperuser` or in the admin. | Staff log in with a username at `/admin/`; we need nothing the built-in user lacks. |
| 5 | **Function-based views.** | One function, top to bottom: the easiest to read. The Django tutorial starts the same way. |
| 6 | **Plain CSS in `static/css/site.css`.** No CSS framework, no build step. | Students learn CSS itself; reloading the page shows a change. |
| 7 | **Prices are `DecimalField`s, in euros.** | A Python float can't hold 0.10 exactly; a `Decimal` can, and Django hands us every price as a `Decimal` with 2 decimals, so sums and comparisons in Python are exact (worked example 02). |
| 8 | **Sold-out dishes stay on the menu, greyed out.** | Guests see the dish exists and come back for it; the staff only untick a box. |
| 9 | **The QR code is static**: it holds the menu's URL, never changes, and is drawn by [segno](https://segno.readthedocs.io/) as SVG. The admin shows it and links a printable table card. | One code for every table, printed once. segno is pure Python, with no image files. |
| 10 | **The 14 EU allergens are fixed data**, created by a data migration, not typed by staff. | EU law (Regulation 1169/2011) names exactly these 14; every database gets the same rows. |
| 11 | **No deployment.** The app runs on a laptop; in issue 012 phones on the same Wi-Fi scan the QR code and open it. | Deploying is a course of its own. The laptop is enough to see the whole thing work. |
| 12 | **Tests with pytest and pytest-django**, given in every issue. `scripts/check.sh` must pass before each commit. | Tests prove a step works and stay as a safety net for the next issue. |
| 13 | **Each student works alone, in their own fork.** Pull requests stay inside the fork; fixes from the original arrive through `upstream` (README.md). | Everyone builds the whole app and keeps it. Not chosen: one shared repository (students would wait on each other's issues, and the issues build on each other). |

## 3. Stack

| Package | Version | Role |
|---|---|---|
| Python | 3.14 | |
| Django | 6.1 | the framework, the admin, the ORM, templates |
| Pillow | latest | `ImageField` needs it (issue 004) |
| segno | latest | QR codes as SVG (issue 011) |
| *dev:* ruff | 0.17 | lint and format |
| *dev:* pyrefly | 1.3 | type checker (default mode, not strict) |
| *dev:* django-stubs | 6.1 | type information about Django, for pyrefly |
| *dev:* pytest, pytest-django | 9, 4.14 | tests |

[uv](https://docs.astral.sh/uv/) installs Python and the packages: `uv sync`, then `uv run ...`.
No other dependency without a line in this table.

## 4. Repository layout

```
config/            settings, root URLs, the env helper
menu/              the only app: models, admin, views, urls, templates/menu/
  migrations/
templates/         base.html (project-wide)
static/css/        site.css
tests/             conftest.py, test_smoke.py, menu/test_*.py, config/
issues/            the work, one file per issue, and _kanban.md
docs/              learn/ (background), examples/ (worked examples), workflow/git.md
scripts/check.sh   the quality gate
var/               db.sqlite3 and media/ (uploaded photos); git-ignored
```

## 5. Data model

All models live in `menu/models.py`. Every model has a `__str__`.

**`Category`** (issue 002): Starters, Pizzas, Desserts, Drinks…
- `name`: text, max 50, unique.
- `position`: small positive number, default 0. Smaller comes first on the menu.
- Ordered by `position`, then `name`.

**`Dish`** (issues 003, 004, 008, 009, 010)
- `category`: foreign key to `Category`, `related_name="dishes"`, `on_delete=PROTECT` (a
  category with dishes can't be deleted).
- `name`: text, max 100.
- `description`: long text, optional.
- `price`: decimal, 6 digits with 2 decimals, not negative.
- `position`: like `Category.position`, inside the category.
- `photo`: image, optional, uploaded to `var/media/dishes/` (004).
- `is_available`: yes/no, default yes. No means sold out (008).
- `is_vegetarian`, `is_vegan`, `is_gluten_free`: yes/no, default no. A vegan dish must be
  vegetarian too (009).
- `allergens`: many-to-many to `Allergen`, optional (010).
- Ordered by `position`, then `name`.

**`Restaurant`** (issue 005): one row.
- `name`: text, max 100.
- `tagline`: text, max 150, optional ("Wood-fired pizza since 1987").
- `address`, `phone`: text, optional.
- `opening_hours`: long text, optional, shown line by line.

**`Allergen`** (issue 010): the 14 EU allergens, created by a data migration.
- `name`: text, max 50, unique. Ordered by `name`.

## 6. Screens

| URL | Name | Who | Page |
|---|---|---|---|
| `/` | `home` | everyone | The menu: the restaurant's name and details, then each category with its dishes (006). Diet filter links (009). |
| `/dishes/<id>/` | `dish_detail` | everyone | One dish: big photo, description, price, badges, allergens (007, 010). 404 if it doesn't exist. |
| `/table-card/` | `table_card` | staff | A printable card: the restaurant's name, the QR code, "Scan for the menu" (011). |
| `/admin/` | | staff | The Django admin. |

The menu page:
- Categories in order, each a heading; inside, dishes in order. A category with no dishes to
  show is left out.
- Each dish: name, price (`€12.50`), description, photo if any, dietary badges, allergens.
  A sold-out dish is greyed out and says "Sold out".
- `?diet=vegetarian`, `?diet=vegan`, `?diet=gluten-free` show only those dishes; anything else
  shows everything.
- The page runs a fixed number of database queries, however many dishes there are (tested).

## 7. Settings and configuration

Read from environment variables by `config/env.py`; on a laptop they come from `.env` (copy
`.env.example`).

| Variable | Default | Notes |
|---|---|---|
| `DJANGO_DEBUG` | `false` | `true` on your laptop. |
| `DJANGO_SECRET_KEY` | — | Required when `DJANGO_DEBUG` is false. |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Issue 012 adds the laptop's Wi-Fi address. |
| `DJANGO_TIME_ZONE` | `Europe/Rome` | |
| `DJANGO_SITE_URL` | `http://127.0.0.1:8000` | The start of the URL in the QR code, no trailing slash (011). |

Uploaded photos go to `var/media/` and are served by `runserver` while `DEBUG` is on (004).

## 8. Quality gate

`scripts/check.sh` runs, in order: `ruff check`, `ruff format --check`, `pyrefly check`,
`pytest`. The pre-commit hook in `.githooks/` runs it; a commit that fails it is refused.

Tests that must exist:
- Skeleton: the home page is public, the admin needs a login, every admin list page opens,
  models and migrations agree, the settings and env helper.
- Each issue adds the tests it lists in its "Tests" step.

## 9. Milestones

- **M1, the menu in the admin** (002–005): categories, dishes, photos, the restaurant.
- **M2, the menu for guests** (006–010): the menu page, the dish page, sold out, dietary
  badges and the filter, allergens.
- **M3, in the restaurant** (011–012): the QR code and the table card, then the menu on a real
  phone.

Do the issues in number order, one at a time: each one builds on the code of the one before,
and from 006 on they change the same view, template and stylesheet. Merge an issue's pull request
before you start the next branch. Each issue's "Depends on" line says what must be merged first.

## 10. Out of scope

Not planned: ordering and paying from the phone, several restaurants, several languages,
daily specials, opening-hours logic ("open now"), a public deploy, staff pages outside the
admin.
