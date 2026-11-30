# Working with git: your fork, one branch per issue

You build Menuflix alone, in your own copy of the repository on GitHub: your **fork**. This is how
you take an issue from the board to your fork's `main`. It is the "GitHub flow" that most teams
use: `main` always works, every change happens on its own branch, and a pull request is reviewed
before it is merged.

```text
the original repository  ──Fork──▶  your fork on GitHub  ──clone──▶  your laptop
  (the teacher's: upstream)            (origin: PRs here)               (branches, commits)
```

```text
main ──●───────────●───────────────●───────────────●──   (always works)
        \         / \             / \             /
         ●──●──●─●   ●──●──●──●──●   ●──●──●──●──●       one branch per issue:
         002-categories-in-the-admin, then 003-dishes, then 004-dish-photos
```

## Once: fork and set up

On GitHub, open the original repository and press **Fork** (top right). GitHub makes a copy
under your own account: `https://github.com/<your-username>/menuflix`. Then, on your laptop:

```sh
git config --global user.name "Your Name"
git config --global user.email "you@example.com"     # the email of your GitHub account
git config --global init.defaultBranch main
git config --global pull.rebase false                 # `git pull` merges; simplest to start

git clone https://github.com/<your-username>/menuflix.git
cd menuflix
git remote add upstream https://github.com/ateshakan/menuflix.git
```

A **remote** is a repository git knows by a short name. `origin` is your fork, where you push.
`upstream` is the original, which you only read from, to get the teacher's fixes. Check both:

```sh
git remote -v
```

```text
origin	https://github.com/<your-username>/menuflix.git (fetch)
origin	https://github.com/<your-username>/menuflix.git (push)
upstream	https://github.com/ateshakan/menuflix.git (fetch)
upstream	https://github.com/ateshakan/menuflix.git (push)
```

Then follow "2. Clone your fork and set it up" in `README.md` from `uv sync` on: you have cloned
already. One of its lines matters for git:

```sh
git config core.hooksPath .githooks                   # run scripts/check.sh before each commit
```

On Windows, type every command in Git Bash (it comes with
[Git for Windows](https://gitforwindows.org/)).

## The loop, for every issue

### 1. Pick the next issue and start from a fresh `main`

Take the first card in `# todo` in `issues/_kanban.md` whose "Depends on" issues are done. The
issues build on each other, so that is nearly always the next number (SPEC.md §9).

```sh
git switch main
git pull                                  # your fork's main, as GitHub has it
git switch -c 006-the-menu-page           # a new branch, named like the issue file
```

### 2. Work in small commits

Commit whenever one small step works: a model with its migration, a view with its test. A commit
is a save point you can go back to, and a message that explains the change to your reviewer.

```sh
git status                    # what changed?
git diff                      # the changes themselves
git add menu/views.py menu/urls.py
git commit -m "Add the menu view"
```

Good commit messages are short and say what the commit does, as an order: "Add …", "Fix …",
"Remove …", "Show …". Not "changes", "wip" or "fixed stuff". Each issue suggests its commits;
the last one ticks the issue's boxes and sets its `Status:` line to done.

The pre-commit hook runs `scripts/check.sh`. If it fails, the commit is refused: read the error,
fix it, `git add` again and commit again. Don't skip the hook (`--no-verify`): your reviewer
runs the same checks.

### 3. Push and open a pull request in your fork

```sh
git push -u origin 006-the-menu-page      # the first time; later just `git push`
```

GitHub prints a link: open it to create the pull request (PR).

**Watch out: change the base.** For a fork, GitHub picks the **original** repository as the
base of the pull request. Before you press **Create pull request**, open the **base
repository** menu and choose your own fork, `<your-username>/menuflix`. Then check the branches:
`base: main`, `compare: 006-the-menu-page`. Never open a pull request against the original.

- **Title:** the issue's title.
- **Description:** "Closes issue 006", what you did, anything the reviewer should look at
  closely, and screenshots for screen changes.

### 4. Review

The teacher (or a classmate you ask) reads the PR in your fork and leaves comments there.
Anyone can comment on a public fork, with no setup. To let someone approve or merge, add them
as a collaborator: your fork's **Settings → Collaborators**.

Fix what the review asks for with new commits on the same branch, and push again; the PR updates
itself.

### 5. Merge and clean up

When the PR is approved and `scripts/check.sh` passes, merge it in your fork with **Create a
merge commit**, titled `Merge 006: <summary>`. Then:

```sh
git switch main
git pull
git branch -d 006-the-menu-page           # delete your local branch
```

The board is your own progress. On `main`, move the issue's line from `# todo` to `# done` in
`issues/_kanban.md`, then `git commit -am "Move 006 to done"` and `git push`.

## When the original repository changes

Now and then the teacher fixes an issue's text or a test in the original repository. Your fork
doesn't get it by itself. Either press **Sync fork** on your fork's GitHub page, then `git pull`
on `main`, or do the same from the terminal:

```sh
git fetch upstream                        # download the original's changes
git switch main
git merge upstream/main
git push                                  # your fork on GitHub gets them too
```

Working on a branch at the time? Bring the new `main` into it: `git switch 006-the-menu-page`,
then `git merge main`.

If git says **CONFLICT**, you and the teacher changed the same lines. A typical case: you ticked
a box in an issue, and the teacher reworded that line. Open each file git names and look for the
markers:

```text
<<<<<<< HEAD
- [x] `menu/models.py` has the `Category` model.
=======
- [ ] `menu/models.py` has the `Category` model, with its `Meta`.
>>>>>>> upstream/main
```

The top half is yours, the bottom half is theirs. Keep what is right, which is often both: here
your tick and the teacher's new text, `- [x] ... with its Meta.` Delete the three marker lines,
then `git add` the file, `git commit`, and run `scripts/check.sh`.

Two migrations with the same number in one app are a special case. It only happens when two
of your branches each add a migration, which is why you merge each issue before you start the
next. If it does happen: `uv run python manage.py makemigrations --merge`.

## Undo, safely

| You want to… | Command |
|---|---|
| throw away changes to a file you haven't committed | `git restore <file>` |
| unstage a file you added by mistake | `git restore --staged <file>` |
| fix the message of your last commit (not pushed yet) | `git commit --amend` |
| undo a commit that is already pushed | `git revert <commit>` (a new commit that undoes it) |
| see what happened | `git log --oneline --graph --all` |

Never `git push --force` to `main`.

## Further reading

- [Pro Git](https://git-scm.com/book/en/v2), free online: chapters 2 (basics) and 3 (branching).
- [GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow): the workflow
  above, by GitHub.
- GitHub: [Fork a repository](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/fork-a-repo)
  and [Syncing a fork](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/syncing-a-fork).
- GitHub: [About pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests),
  [Creating a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request)
  and [Reviewing changes in pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests).
- GitHub: [Inviting collaborators to a personal repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository).
- [How to write a git commit message](https://cbea.ms/git-commit/), by Chris Beams.
- [Oh Shit, Git!?!](https://ohshitgit.com/): getting out of common messes.
- [Learn Git Branching](https://learngitbranching.js.org/): an interactive visual tutorial.
