# Project skeleton: settings, base layout, stylesheet and the quality gate

Status: done · Opened: 2026-11-30 · Done: 2026-11-30 · Depends on: —

## Problem

Every later issue needs a Django project that starts, a base layout to extend, a stylesheet,
a test setup and a quality gate that runs before each commit. Students who are new to Django
should not have to set these up before they write their first model.

## Proposal

Start from the skeleton of the teacher's earlier student project (the same stack: uv, Django
6.1, ruff, pyrefly, pytest-django), without its Tailwind setup, email, user model and
deployment files. No app exists yet: `INSTALLED_APPS` holds Django's contrib apps only, and
`/` shows a placeholder until the menu page (006) replaces it.

## Tasks

- [x] `pyproject.toml` (SPEC §3) and `uv.lock`; `.python-version`
- [x] `manage.py`, `config/{env,settings,urls,views,wsgi,asgi}.py`, `.env.example`
- [x] `templates/base.html`, `templates/home.html` (placeholder at `/`, name `home`; the menu
      replaces it and keeps the name), `static/css/site.css`
- [x] `scripts/check.sh`, `.githooks/pre-commit`, `.gitattributes`, `.gitignore`
- [x] `README.md` (who it is for, forking, setup and every-day commands), `SPEC.md`,
      `CONTRIBUTING.md`, `docs/index.md`, `docs/workflow/git.md`, `issues/_kanban.md`
- [x] Tests: `tests/test_smoke.py`, `tests/test_migrations.py`, `tests/config/test_env.py`,
      `tests/config/test_settings.py`, `tests/conftest.py`
- [x] `scripts/check.sh` passes

## Decisions

- **No CSS framework** (SPEC §2 #6): one hand-written `static/css/site.css`, mobile first,
  with colours in CSS variables. Nothing to build or download.
- **Django's built-in `User`** (SPEC §2 #4): only staff log in, at `/admin/`. No login page of
  our own and no `LoginRequiredMiddleware`: every guest page is public.
- **pyrefly in its default mode, not strict** (SPEC §3): it catches wrong names and wrong
  arguments without asking for a type on every line.
- **ruff's RUF012 is off**: it wants `ClassVar` on `list_display = [...]`; we write admin
  options as lists, like the Django tutorial.
- **No deployment** (SPEC §2 #11): no Dockerfile or hosting files; issue 012 opens the menu on
  a phone on the same Wi-Fi.
- **Each student forks the repository** (SPEC §2 #13): the issues, the kanban and the
  checkboxes become their own progress; teacher fixes reach them through `upstream`.
- **`.gitattributes` forces LF line endings**, so `scripts/check.sh` and the hook also run in
  Git Bash on Windows.
- **Left to the feature issues** (SPEC §9): the `menu` app, Pillow and media files (004),
  segno (011), `DJANGO_SITE_URL` (011).

## References

- SPEC §2, §3, §7, §8.
