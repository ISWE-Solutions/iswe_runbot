<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Branches and builds

A **build** turns one commit of a branch into a running preview. This page
covers the branch page, the two rebuild buttons, auto-rebuild, branch
settings, the build page, Python packages, the build statuses, and what
sleeping, stopping and deleting do.

## The branch page

Click a branch name on the Board or the **Branches** tab. The header shows
the branch, the latest build's status, the Odoo version ("· override" when
the branch has its own) and "⏸ auto-rebuild paused" when that is off. Notes
under it say if the branch was deleted on GitHub, is not selected, has a host
clash, or is **Blocked:** by a failed dependency check.

| Tab | Shows |
| --- | --- |
| **Overview** | **Preview**: **Open**, the Odoo login `admin` / `admin`, the **Friendly link**, the **Module tests** line and, after a failure, a link to **Why it failed**. **Last commit**: commit, message, author, age, and the buttons **Rebuild**, **Pull latest & rebuild** (or **Select and build** when not selected), **Stop**, **Pause / Resume auto-rebuild**, **Settings** and **Wake**. |
| **Builds** | Every build, newest first, with commit, version, status and times. **Logs** opens one; **Delete**, **Delete selected** and **Delete all failed builds** tidy up. A build that is building cannot be deleted. |
| **Install plan** | Where the module list comes from, and the plan the last build recorded: modules asked for, pulled in as dependencies, Odoo core modules, and anything that cannot install. **Preview plan** works it out now from GitHub without building. |
| **Dependencies** | Each dependency, its branch, and what chose that branch (this branch's override, the project mapping, the branch named after the version, or the **Odoo versions** page for Enterprise). |

## Rebuild vs Pull latest & rebuild

Both start a new build on a fresh database. The difference is which commit:

| Button | Builds | Asks GitHub? |
| --- | --- | --- |
| **Rebuild** | The commit the Previewer already has on record for the branch | No |
| **Pull latest & rebuild** | The newest commit on GitHub. It reads the branch head with the project's Git credential, records it, and always builds, even when nothing changed or auto-rebuild is paused | Yes |

The Previewer learns about new commits from the GitHub webhook (within a
minute) or by polling GitHub (every 5 minutes by default). If you press
**Rebuild** seconds after pushing, or the project has no webhook, the recorded
commit is still the old one. **Pull latest & rebuild** needs no webhook, so use
it right after a push.

Use **Rebuild** when the code is fine but something around it changed: a
dependency branch got new commits, Enterprise moved, or a build failed because
the server was busy.

On a combined preview, **Pull latest & rebuild** fetches the newest commit of
every part, then rebuilds. Try Odoo previews have only **Rebuild**.

## Auto-rebuild

With auto-rebuild on (the default), a new commit on a selected branch
rebuilds it automatically.

**Pause auto-rebuild** keeps the current preview while testers are in the
middle of something. New commits are still recorded and the Board shows "new
commit … not built"; **Rebuild** and **Pull latest & rebuild** still work.
**Resume auto-rebuild** switches it back on; the waiting commit is built on the
next sync. Many branches at once: the **Branches** tab's bulk buttons, or
click "paused" on the Board.

## Version override

Each branch builds on the project's default Odoo version unless you give it
its own, from the **Odoo** column of the **Branches** tab or in branch
settings. A version change always rebuilds on a fresh database; the Previewer
never upgrades a preview database between versions. While the new build runs,
"running 18.0" shows which version the current preview still uses.

## Branch settings

**Settings** on the branch page or row. Up to three tabs:

**General**

| Field | Choices |
| --- | --- |
| **Odoo version** | **Project default**, or an enabled version for this branch only |
| **Demo data** | **Project default**, **On**, **Off** |
| **Module tests** | **Project default**, **Run**, **Don't run** |
| **Selected for building** | Same as the switch on the **Branches** tab |
| **Rebuild automatically when new commits are pushed** | Auto-rebuild |

**Modules**: **Project default**, **A module set** (one of the project's
sets), or **Custom list** (comma-separated names, for example
`payroll_zm, payroll_reports`). **Preview the current plan** shows what a
build would install.

**Dependency branches** (only when the project has dependencies): per
dependency, a branch for this branch only, for example the matching feature
branch in the other repository. **Project default** follows the project's
mapping; **Load branches** fills the list; "Builds now use …" shows the branch
in effect.

**Save**: for a selected branch, the Previewer checks the dependencies on
GitHub and rebuilds only if something that affects the build changed. If the
check fails you stay on the page with "Not built: the dependency check
failed." and the reasons.

## The build page

Open it from the gear icon on a card, **Logs** on a branch, or the link in an
alert: `https://previewer.iswe.co.zm/builds/<number>`. The header shows
**Build #**, status, commit, Odoo version and database name, with **Download
log** and **Delete build**.

| Tab | Contents |
| --- | --- |
| **Why it failed** | Failed builds only, and opened first. When the AI assistant is switched on, the bottom of this tab has an **AI suggestion** box with **Explain this failure**. See [Why a build failed](Docs-Using-Failures-And-Tests) and [Ask the AI assistant](Docs-Using-Failures-And-Tests#ask-the-ai-assistant). |
| **Tests** | Module test results. See [Module tests](Docs-Using-Failures-And-Tests#module-test-results). |
| **Install plan** | The modules this build planned to install, grouped by where they come from |
| **Log** | The build log, streamed live while the build runs. **Follow output** keeps it scrolled to the end. Long logs show their last 256 KB; **Download log** gives the whole file. |
| **Details** | Branch, full commit, Odoo version and Docker image, database, container, preview address, queued/started/finished times and duration, last visit, the dependencies fetched with their commits, and the **Error summary** of a failed build |

The log is one file per build, `logs/<build id>.log` in the data folder. Lines
the Previewer writes itself start with `===` and a UTC time; the rest is
Odoo's own output. See the [worked example](Docs-Using-Worked-Example) for a real
sequence.

## Python packages your modules need

Every build installs the Python packages your modules need before Odoo
starts. It collects them from:

1. `external_dependencies` → `python` in the `__manifest__.py` of each module
   **being installed** (Enterprise modules included):

    ```python
    'external_dependencies': {
        'python': ['httpx', 'numpy'],
    },
    ```

2. every `requirements.txt` in the project repository and its dependency
   repositories, at the root or one folder down. Use this to pin versions, for
   example `numpy==2.1.0`.

The log shows **Python packages to install:** with where each came from. The
first build with a new package list builds an image
`previewer-odoo:<version>-<hash>` from the Odoo image with those packages (a
minute or two); later builds with the same list reuse it.

- Use the name you would give `pip install` (`python-dateutil`, not
  `dateutil`).
- A module in the repository that this build does not install adds nothing.
- Option lines in `requirements.txt` (`-r other.txt`, `--index-url …`) are
  skipped; list the packages themselves.
- A package that cannot be installed fails the build before Odoo starts, with
  **Installing the Python packages failed** and pip's message.
- System programs (`external_dependencies` → `bin`, such as `wkhtmltopdf`)
  are not installed this way.

## Build statuses

| Status | Colour | Meaning |
| --- | --- | --- |
| **queued** | grey | Waiting for a free build slot (3 at once by default), or for disk space |
| **building** | blue | Fetching code, preparing the database, installing modules, running tests. Time limit 20 minutes by default |
| **running** | green | The preview is up. Odoo login `admin` / `admin` |
| **sleeping** | purple | Stopped after a while without visits; database and files kept. A visit wakes it |
| **failed** | red | The build did not finish. The previous preview, if any, stays up |
| **stopped** | dark grey | Stopped by **Stop**, by unselecting the branch, or as stale. Database kept; **Wake** starts it |
| **removed** | | Replaced by a newer build of the same branch ("replaced" on the Board), or a queued build superseded by a newer commit |

When a new build succeeds, it takes over the branch's address and the
previous build is removed with its database and files (its log is kept).

## Sleep, wake, stop and delete

**Why previews sleep.** Each running preview holds memory, and only a limited
number fit at once (see [Isolation, memory and naming](Docs-How-It-Works-Isolation-And-Capacity)).
Previews nobody visited for 3 hours (default) are put to sleep; when too many
want to run, the one idle the longest sleeps first.

**Waking.** Just open the address: **Waking up…** reloads every 5 seconds and
opens the preview when ready, usually in under a minute. Or press **Wake**.

**Stale.** A branch with no new commits and no visits for 30 days (default)
is stopped and marked "⏸ stale". Visiting it asks you to **Sign in and wake
it**. After 60 days (default) without commits or visits, its builds are
deleted and it is unselected. Starred main branches never go stale.

**Stop** stops the preview and keeps its database, so **Wake** brings it back.

**Delete** (bin icon, **Delete**, **Delete build**) removes the build's
container, database, files and log. If it was serving the preview, the
preview is gone and does **not** come back by itself: the branch rebuilds on
its next new commit, or when you press **Rebuild**.

## When a branch is deleted on GitHub

When the worker notices a branch is gone (webhook or poll), it marks it
"deleted on GitHub". The preview keeps running for a grace period (24 hours
by default, **Keep deleted branches for (hours)**) but can no longer be
rebuilt. After that, the branch and all its builds, previews and databases
are removed. If the branch comes back on GitHub before then, it is restored.
Deleted branches are hidden from the Board; find them on the **Branches** tab
with the status filter "deleted on GitHub".
