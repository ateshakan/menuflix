# Notes

Background notes and worked examples for the Menuflix issues. Each issue says which ones to read.

## Learn (background for beginners)

- [How a Django request works](learn/how-a-django-request-works.md): from the phone through
  `urls.py`, the view and the template, status codes, query strings, `runserver`, the admin
  login and its session cookie.
- [Models, migrations and QuerySets](learn/models-migrations-and-querysets.md): tables, fields,
  `ForeignKey` and many-to-many, migrations and data migrations, lazy queries and lookups, the
  N+1 problem.
- [The Django admin](learn/the-django-admin.md): what it gives for free, every `ModelAdmin`
  option this project uses, actions, staff and superusers, permissions and groups.
- [Templates and static files](learn/templates-and-static-files.md): `base.html` and blocks,
  tags and filters, autoescaping, static and media files, and a CSS primer for `site.css`.
- [Testing with pytest and pytest-django](learn/testing-with-pytest-django.md): the test
  database, `make_*` fixtures, the test client, counting queries, parametrize, reading a
  failure.

## Worked examples

Do each once and watch what happens; each issue says when.

- [01 The menu in the shell](examples/01-the-menu-in-the-shell.md) (003): create and query
  dishes by hand; the `ProtectedError`.
- [02 Money is not a float](examples/02-money-is-not-a-float.md) (003): `0.1 + 0.2`, and why
  prices are `Decimal`.
- [03 A migration up close](examples/03-a-migration-up-close.md) (002, 003, 008): `sqlmigrate`,
  `showmigrations`, and forgetting `makemigrations`.
- [04 A request step by step](examples/04-a-request-step-by-step.md) (006, 007, 009):
  `curl -i`, a 200, a 404 and query strings.
- [05 N+1 queries](examples/05-n-plus-one-queries.md) (006, 010): break the query-count test,
  then fix it.
- [06 Escaping and format_html](examples/06-escaping-and-format-html.md) (004, 011): a
  `<script>` dish name, an f-string against `format_html()`, and `mark_safe()`.
- [07 A data migration back and forth](examples/07-a-data-migration-back-and-forth.md) (010):
  migrate back to 0007 and forward again.

## Workflow

- [Working with git](workflow/git.md): your fork, one branch and one pull request per issue,
  small commits, review, merging, getting the teacher's changes, undoing.
