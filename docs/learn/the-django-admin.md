# The Django admin

The admin is a whole staff website that Django builds from your models: a login, a list page
and a form for each model, search, filters and permissions. In Menuflix it is the only screen
the staff use (SPEC.md §2, decision 2), so most of the staff features in the issues are a few
lines in `menu/admin.py`. This note explains what you get for free, every `ModelAdmin` option
the project uses, and how staff accounts and permissions work.

## What you get for free

One line puts a model in the admin, and one class says how to show it:

```python
@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
```

From that, the admin builds four pages for every model:

| Page | URL | What it does |
|---|---|---|
| the list ("changelist") | `/admin/menu/dish/` | every dish, a page at a time, with an action menu |
| add | `/admin/menu/dish/add/` | an empty form, one input per field |
| change | `/admin/menu/dish/2/change/` | the same form, filled in, with a History button |
| delete | `/admin/menu/dish/2/delete/` | a confirmation page that lists what else would go |

The forms check every rule your model has: `max_length`, `unique`, the `validators` on a field
and the model's `clean()` (issue 009's vegan rule). An error appears next to the field and
nothing is saved. A model with a `get_absolute_url()` also gets a **View on site** button
(issue 007). The login, the logout and "Change password" come with it. The admin's title,
"Menuflix admin", is set in `config/urls.py` with `admin.site.site_header`.

`ModelAdmin` is a class with many **options**: class attributes that change one part of those
pages. The rest of this note goes through the ones Menuflix uses.

## The list page: list_display, list_display_links, list_editable

```python
    list_display = [
        "thumbnail",
        "name",
        "category",
        "price",
        "position",
        "is_available",
    ]
    list_display_links = ["thumbnail", "name"]
    list_editable = ["price", "position", "is_available"]
```

- **`list_display`**: the columns. A name can be a field, or a method of the `ModelAdmin`,
  like `thumbnail` below. Without it, the list has one column: each dish's `__str__`.
- **`list_display_links`**: which columns link to the change page. By default only the first.
- **`list_editable`**: these columns become inputs right on the list, with one Save button for
  every row. A column can't be a link and editable at once.
- **Lists, not tuples** (CONTRIBUTING.md, Admin): `("name")` without a comma is just a string.

A method as a column returns what each cell shows. `@admin.display` gives it a header:

```python
    @admin.display(description="Preview")
    def thumbnail(self, dish: Dish) -> str:
        if not dish.photo:
            return "-"
        return format_html('<img src="{}" alt="" width="80">', dish.photo.url)
```

`format_html()` builds HTML safely: it escapes each value it puts into the `{}`. Why that
matters is in worked example [06](../examples/06-escaping-and-format-html.md).

## Filters and search: list_filter, search_fields

```python
    list_filter = [
        "is_available",
        "category",
        "is_vegetarian",
        "is_vegan",
        "is_gluten_free",
    ]
    search_fields = ["name", "description"]
```

- **`list_filter`** adds a sidebar of links: "By available" with All, Yes and No, "By
  category" with one link per category, and so on. A click adds a query string to the URL,
  like `?is_available__exact=0`, and the list shows only those rows. Issue 008's test opens
  exactly that URL.
- **`search_fields`** adds a search box. Typing "basil" opens `?q=basil`, and the admin keeps
  each dish whose name or description contains "basil", ignoring capitals.

## list_select_related: the admin has N+1 too

The list shows each dish's category, so each row would fetch its category with a query of its
own (the N+1 problem in [models-migrations-and-querysets.md](models-migrations-and-querysets.md)).
One line makes the list load them in the same query, with a JOIN:

```python
    list_select_related = ["category"]
```

## The form: readonly_fields, filter_horizontal, inlines

```python
    readonly_fields = ["thumbnail"]
    filter_horizontal = ["allergens"]
```

- **`readonly_fields`**: shown on the change form, but not editable. Here it is the
  `thumbnail` method again, so staff see the current photo above the upload button.
- **`filter_horizontal`**: a many-to-many field normally gets a plain list where you
  Ctrl-click (Cmd-click on a Mac) to choose several. This turns it into two boxes, "available"
  and "chosen", with a filter and arrows between them. Much easier with 14 allergens.

An **inline** shows related rows inside another model's form. On a category's page, issue 003
lists its dishes, editable in a small table:

```python
class DishInline(admin.TabularInline):
    model = Dish
    fields = ["name", "price", "position", "is_available"]
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "position"]
    list_editable = ["position"]
    inlines = [DishInline]
```

`extra = 0` means no empty rows for new dishes; there is an "Add another Dish" link instead.

## Actions: one click for many rows

The list's "Action" menu already has "Delete selected dishes". Issue 008 adds two of its own,
listed in `actions = ["mark_sold_out", "mark_available"]`. Each is a method:

```python
    @admin.action(description="Mark the selected dishes as sold out")
    def mark_sold_out(self, request: HttpRequest, queryset: QuerySet[Dish]) -> None:
        count = queryset.update(is_available=False)
        self.message_user(request, f"{count} dish(es) marked as sold out.")
```

- The admin calls it with the **ticked rows** as a QuerySet.
- **`queryset.update()`** changes all of them in one SQL `UPDATE` and returns how many. It
  skips `save()` and `full_clean()`, which is fine for a yes/no field.
- **`message_user()`** shows the green message at the top of the next page.

## Permissions in code: has_add_permission

There is one restaurant (SPEC.md §2, decision 1). Issue 005 makes the admin enforce it:

```python
    def has_add_permission(self, request: HttpRequest) -> bool:
        # One restaurant only: the "Add" button disappears once it exists.
        return not Restaurant.objects.exists()
```

When it returns `False`, the Add button is gone, and typing `/admin/menu/restaurant/add/` by
hand gets a **403 Forbidden**. `has_delete_permission` returns `False` always, so nobody can
delete the restaurant. These methods apply to everyone, superusers included.

## Users: staff and superuser

Every login is a row in Django's built-in `User` table (SPEC.md §2, decision 4). Three yes/no
fields decide what that user may do:

| Field | In the admin form | Means |
|---|---|---|
| `is_active` | Active | may log in at all. Untick it instead of deleting a user |
| `is_staff` | Staff status | may log in to `/admin/` |
| `is_superuser` | Superuser status | has every permission, without being given any |

`createsuperuser` sets all three: that is your account. A staff user with no permissions can log
in, and sees "You don’t have permission to view or edit anything."

## A waiter's account, with limited permissions

This is background: no issue asks for it. But a real restaurant would not give every waiter a
superuser. When `migrate` creates a model's table, Django also creates four **permissions** for
it:

```pycon
>>> from django.contrib.auth.models import Permission
>>> Permission.objects.filter(content_type__model="dish")
<QuerySet [<Permission: Menu | dish | Can add dish>, <Permission: Menu | dish | Can change dish>, <Permission: Menu | dish | Can delete dish>, <Permission: Menu | dish | Can view dish>]>
```

A **group** is a named set of permissions, so you set them once for every waiter. In the admin:

1. **Groups → Add group**: name it "Waiters" and choose "Menu | dish | Can change dish".
2. **Users → Add user**: a username, say "luca", and a password. On the next page, tick
   **Staff status**, add the user to "Waiters", and save.

Luca logs in and sees one link, "Dishes". He can open the list and change a dish (200), but
the add and delete pages, the categories and the users all answer **403**. In code,
`luca.has_perm("menu.change_dish")` is `True` and `luca.has_perm("menu.delete_dish")` is
`False`. Note that permissions are per model, not per field: a waiter who may change a dish may
change its price too, not only tick "available".

## Further reading

- [Django tutorial, part 2](https://docs.djangoproject.com/en/6.1/intro/tutorial02/) from
  "Introducing the Django Admin", and
  [part 7](https://docs.djangoproject.com/en/6.1/intro/tutorial07/): customising the admin
  with `list_display`, `list_filter`, `search_fields` and inlines.
- [Django: The admin site](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/), in
  particular the [`ModelAdmin` options](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/#modeladmin-options).
- [Django: Admin actions](https://docs.djangoproject.com/en/6.1/ref/contrib/admin/actions/):
  writing your own, like "Mark as sold out".
- [Django: Using the authentication system](https://docs.djangoproject.com/en/6.1/topics/auth/default/),
  especially [permissions and authorization](https://docs.djangoproject.com/en/6.1/topics/auth/default/#permissions-and-authorization):
  users, groups and `has_perm()`.
- [Django: `django.contrib.auth` reference](https://docs.djangoproject.com/en/6.1/ref/contrib/auth/):
  every field of `User`, `Group` and `Permission`.
