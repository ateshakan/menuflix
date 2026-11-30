# Menuflix

**A learning project for interns and Erasmus students.** You build a digital restaurant menu
with Django, step by step, in your own copy of this repository.

The app: guests scan the QR code on their table and read the menu on their phone; the staff
build and change it in the Django admin (categories, dishes, prices, photos, sold out, diets,
allergens) and print the QR code.

## How this repository works

- **This repository is the starting point, not the finished app.** It holds the project
  skeleton (settings, a base page, tests, the quality checks) and the **issues**: one
  step-by-step guide per feature, in [issues/](issues/_kanban.md). The menu itself is yours to
  write.
- **You work in your own fork.** A fork is your personal copy of this repository on GitHub. You
  write all your code there; nobody else's work mixes with yours, and you keep the result.
- **Follow the issues in order**, from [002](issues/002-categories-in-the-admin.md) to
  [012](issues/012-on-your-phone.md). Each one says why the feature matters, gives you the code
  and the tests, explains every line, and links to background reading. **Type the code
  yourself** instead of copy-pasting it: you learn by typing it and by reading the errors you
  make along the way.
- **Your fork's [issues/_kanban.md](issues/_kanban.md) is your progress board**: move each
  issue from `# todo` to `# done`, and tick its checkboxes as you go.

More to read:
- What we are building, and why: [SPEC.md](SPEC.md)
- How we write code: [CONTRIBUTING.md](CONTRIBUTING.md)
- Branches, commits and pull requests: [docs/workflow/git.md](docs/workflow/git.md)
- Background notes and worked examples: [docs/index.md](docs/index.md)

## What you need

- **A GitHub account** (free): <https://github.com/signup>.
- **git**. On Windows, install [Git for Windows](https://gitforwindows.org/) and type every
  command below in **Git Bash**, not in PowerShell or cmd.
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)**, which installs Python
  3.14 and every package for you. You don't need to install Python yourself.
- A code editor. [VS Code](https://code.visualstudio.com/) with the Python extension is fine.

Check both work:

```sh
git --version
uv --version
```

## Start your own version, once

### 1. Fork

Open this repository's GitHub page, <https://github.com/ateshakan/menuflix>, press **Fork**
(top right), keep your account as the owner, and press **Create fork**. GitHub opens your copy:
`https://github.com/<your-username>/menuflix`.

### 2. Clone your fork and set it up

```sh
git clone https://github.com/<your-username>/menuflix.git
cd menuflix
git remote add upstream https://github.com/ateshakan/menuflix.git   # this repository
uv sync                                  # Python 3.14 + Django + the dev tools, into .venv/
git config core.hooksPath .githooks      # run scripts/check.sh before each commit
cp .env.example .env                     # your local settings (DJANGO_DEBUG=true)
uv run python manage.py migrate          # creates the database, var/db.sqlite3
uv run python manage.py createsuperuser  # your admin login: pick a username and password
```

`git remote -v` now shows two remotes:
- **`origin`**: your fork. You push your work here.
- **`upstream`**: this original repository. You only *pull* from it, to get fixes (below).

### 3. Check it works

```sh
scripts/check.sh                         # every check passes on the fresh skeleton
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000/>: a placeholder page says the menu arrives with issue 006. Then
open [issue 002](issues/002-categories-in-the-admin.md) and start.

## Working on an issue

Every issue ends with a **Git** section; [docs/workflow/git.md](docs/workflow/git.md) explains
each step. In short:

```sh
git switch main && git pull                       # start from your latest main
git switch -c 006-the-menu-page                   # one branch per issue
# ... work, commit small steps ...
git push -u origin 006-the-menu-page              # to your fork
```

Then open a **pull request inside your fork** and merge it there, after review.

> **Watch out:** when you open a pull request from a fork, GitHub picks *this original
> repository* as the target by default. Change **base repository** to
> `<your-username>/menuflix` before you press Create. Your work stays in your fork; never open
> pull requests against the original.

Want your teacher or a classmate to review? Send them the link to the pull request: anyone can
comment on a public fork.

## Getting updates from the original

Now and then the original repository changes: a clearer explanation in an issue, a fixed test.
To bring those changes into your fork:

```sh
git switch main
git fetch upstream
git merge upstream/main          # if git reports a conflict, see docs/workflow/git.md
git push                         # your fork on GitHub gets them too
```

(GitHub's **Sync fork** button on your fork's page does the same on GitHub; then `git pull`.)

## Every day

```sh
uv run python manage.py runserver        # the site on http://127.0.0.1:8000
```

- <http://127.0.0.1:8000/> is the menu guests see.
- <http://127.0.0.1:8000/admin/> is where the staff edit it. Log in with your superuser.

Stop the server with `Ctrl+C`. It reloads by itself when you save a Python file; reload the
browser to see a change.

**When must I restart the server myself?** (`Ctrl+C`, then `runserver` again)

| You changed… | Restart? |
|---|---|
| a Python file (`models.py`, `views.py`, `settings.py`…) | No: it restarts by itself. |
| a template (`.html`) or `site.css` | No: just reload the browser. |
| `.env` | **Yes**: it is read once, at start-up. |
| a new `templates/` folder (issue 006) | **Yes**: Django lists template folders at start-up. |
| a package added with `uv add` | **Yes.** |
| a model, then ran `migrate` | No. |

More commands you will use:

```sh
uv run python manage.py makemigrations   # after you change a model
uv run python manage.py migrate          # apply the new migrations to your database
uv run python manage.py shell            # a Python prompt with Django loaded
uv run pytest                            # run the tests
uv run pytest tests/menu/test_dishes.py  # run one test file
uv run pytest -k sold_out                # run the tests with "sold_out" in their name
```

`uv run` runs a command inside the project's virtual environment (`.venv/`), so you never
have to "activate" it.

## Checks

```sh
scripts/check.sh      # ruff, ruff format, pyrefly, pytest
uv run ruff format    # fix the layout of the code, if the format check fails
```

The pre-commit hook in `.githooks/` runs `scripts/check.sh`. If it fails, the commit is
refused: read the error, fix it, and commit again.

## Start over with an empty database

Everything you made on this laptop is in `var/`: the database and the uploaded photos.

```sh
rm -rf var/
uv run python manage.py migrate
uv run python manage.py createsuperuser
```

## Something doesn't work

| You see | Try |
|---|---|
| `uv: command not found` | Install uv (link above), then open a new terminal. |
| `no such table: menu_dish` | `uv run python manage.py migrate` |
| `You have unapplied migration(s)` when the server starts | the same: `migrate` |
| `That port is already in use` | Another `runserver` is still running: stop it, or use `runserver 8001`. |
| `DisallowedHost` | The address is missing from `DJANGO_ALLOWED_HOSTS` in `.env` (issue 012). |
