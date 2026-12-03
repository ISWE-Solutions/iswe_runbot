---
title: Branches and builds
covers: /branches/{bid}, /branches/{bid}/settings, /builds/{build_id}
---
A build turns one commit of a branch into a running preview. This chapter explains the branch page, the branch settings, the build page with its live log and failure diagnosis, and what each build status means.

## The branch page

Click a branch name on the Board or the project's **Branches** tab. The header shows the branch name, the latest build's status, the Odoo version ("· override" when the branch has its own) and "⏸ auto-rebuild paused" when that is off. Notes under it tell you if the branch was deleted on GitHub, is not selected for building, has a host clash, or is **Blocked:** by a failed dependency check.

The page has four tabs.

### Overview

- **Preview**: **Open** the preview at its address, with the Odoo login `admin` / `admin`, and its **Friendly link**. The **Module tests** line shows the latest test result. If the last build failed, a short summary links to **Why it failed**.
- **Last commit**: the recorded commit, its message, author and age, with the action buttons: **Rebuild**, **Pull latest & rebuild** (or **Select and build** when the branch is not selected), **Stop**, **Pause auto-rebuild** or **Resume auto-rebuild**, **Settings** and **Wake**.

### Builds

Every build of the branch, newest first, with its commit, Odoo version, status and times. **Logs** opens a build; **Delete** removes one. Tick builds and press **Delete selected**, or press **Delete all failed builds** to tidy up. A build that is building cannot be deleted.

Deleting the build that serves the preview stops the preview. It does not come back by itself: it rebuilds on the next new commit (or when you press **Rebuild** if auto-rebuild is paused).

### Install plan

Shows where the module list comes from ("Modules: ...") and the plan the last build recorded: the modules asked for, those pulled in as dependencies, the Odoo core modules, and anything that cannot install. **Preview plan** works out the plan now from GitHub, without building.

### Dependencies

What a build of this branch fetches besides the branch itself: each dependency, its branch, and what chose that branch (this branch's override, the project mapping, the branch named after the version, the **Odoo versions** page for Enterprise).

## Rebuild vs Pull latest & rebuild

Both buttons start a new build. The difference is which commit:

- **Rebuild** builds the commit the Previewer already has on record for the branch. It does not ask GitHub. Use it when the code is fine but something around it changed, for example a dependency branch got new commits, or a build failed because the server was busy.
- **Pull latest & rebuild** first asks GitHub for the newest commit of the branch, using the project's Git credential, records it, and then always builds, even if the commit did not change.

Why Rebuild may not pick up your latest push: the Previewer learns about new commits from the GitHub webhook or from polling GitHub every few minutes. If the project has no webhook, or you press Rebuild seconds after pushing, the recorded commit is still the old one. **Pull latest & rebuild** works without any webhook, so use it when you want to be sure.

A build always uses a fresh database. Nothing from the previous preview's database is kept.

## Auto-rebuild

With auto-rebuild on (the default), a new commit on a selected branch rebuilds it automatically.

Turn it off with **Pause auto-rebuild** when testers are in the middle of something and you do not want the preview replaced under them. New commits are still recorded, and the Board shows "new commit ... not built". **Rebuild** and **Pull latest & rebuild** still work whenever you press them. Press **Resume auto-rebuild** to switch it back on.

You can also pause or resume many branches at once from the project's **Branches** tab, or click "paused" on the Board.

## Version override

Each branch builds on the project's default Odoo version unless you give it its own. Change it from the **Odoo** list on the project's **Branches** tab, or in the branch settings. A version change always rebuilds on a fresh database. The Board marks such branches with "· override", and while the new build runs, "running 18.0" shows which version the current preview still uses.

## Branch settings

Open **Settings** on the branch page or the branch's row. The settings have up to three tabs.

### General

| Field | What it does |
| --- | --- |
| **Odoo version** | **Project default** or a specific enabled version for this branch only. |
| **Demo data** | **Project default**, **On** or **Off**. |
| **Module tests** | **Project default**, **Run** or **Don't run**. Results show on the build's **Tests** tab. |
| **Selected for building** | Same as the switch on the **Branches** tab. |
| **Rebuild automatically when new commits are pushed** | Auto-rebuild. Off keeps the current preview running on its build while new commits arrive. |

### Modules

**Modules to install** for this branch only:

- **Project default**: whatever the project uses (shown next to it).
- **A module set**: pick one of the project's sets. **Manage module sets** opens the project's **Modules** tab.
- **Custom list**: comma-separated technical names, for example `payroll_zm, payroll_reports`.

**Preview the current plan** shows what a build would install.

### Dependency branches

Only when the project has dependencies. For each dependency, pick a branch for this branch only, for example a matching feature branch in the other repository. **Project default** follows the mapping on the project's **Dependencies** tab. **Load branches** fills the list from GitHub. "Builds now use ..." shows the branch currently in effect.

### Saving

Press **Save**. For a selected branch, the Previewer checks the dependencies on GitHub and rebuilds only if something that affects the build changed. If the check fails, you stay on the settings page with "Not built: the dependency check failed." and the reasons; fix them and save again.

## The build page

Open a build from the gear icon on the Board, **Logs** on a branch, or the link in an alert. The header shows **Build #**, its status, the commit, the Odoo version and the database name, with **Download log** and **Delete build**.

### Why it failed

Only on failed builds, and opened first. The Previewer reads the build log and lists each problem it recognises, with:

- a label for the kind of problem (XML, View, Data file, Reference, Access rights, Python, Python import, Python package, Dependency, Model, Database, Memory, Timeout, Start-up, Setup and others);
- the error message, and **Jump to this line in the log**;
- **Where:** the module and the file and line, linked to that line on GitHub;
- a **How to fix:** hint.

If nothing specific was recognised, it says so; look at the **Log** and **Details** tabs.

### Tests

The module test results: a headline, how many passed, failed, had errors or were skipped, and the modules tested. Each failure shows **FAIL** or **ERROR**, the test name, the module, the file and line (linked to GitHub), the message and the **Traceback**. Skipped tests are listed with the reason, for example browser tests (tours) that need Chrome.

What happens when tests fail depends on the project's **When tests fail** setting:

- **Warn** (keep the preview running): the build still runs and the page says "The preview still runs". The Board card gets an amber border. Use this so testers are not blocked by a failing test.
- **Fail**: the build is marked failed, with the tests as the reason, and the previous preview stays up.

### Install plan

The modules this build planned to install, grouped by where they come from. If the build failed before planning, it says so.

### Log

The build log, streamed live while the build runs. **Follow output** keeps it scrolled to the end; untick it to read calmly. Very long logs show only their end: use **Download log** for the full text.

### Details

The branch, full commit, Odoo version and Docker image, database, container, preview address, when it was queued, started and finished (and how long it took), the last visit, the dependencies fetched with their commits, and the **Error summary** of a failed build.

## Explain this failure
<!-- for: developer, tester -->

When the AI assistant is switched on ([System > AI assistant](#ai-assistant)), the bottom of a failed build's **Why it failed** tab has an **AI suggestion** box with **Explain this failure**. Press it to have the AI model read this build's diagnosis and the end of its log and answer, in plain words, **What went wrong**, **Where** and **How to fix it**. It takes up to a minute; the button spins meanwhile.

The answer is kept with the build, so everyone who opens the build sees it; **Ask again** asks for a fresh one. Treat it as a suggestion from a small model: check it against the log before you change code. If the assistant is busy with another question, or a build is running (the assistant borrows a build's memory), you are asked to try again in a minute.

## Python packages your modules need

Some modules need Python packages that plain Odoo does not include, such as `httpx` or `numpy`. You do not have to install them yourself: every build installs them automatically before Odoo starts.

The build collects the packages from two places:

1. **The manifests of the modules being installed.** List them under `external_dependencies` in the module's `__manifest__.py`:

   ```python
   'external_dependencies': {
       'python': ['httpx', 'numpy'],
   },
   ```

2. **Every `requirements.txt`** in the project repo and its dependency repos, at the repo root or one folder down (inside a module). Use this to pin versions, for example `numpy==2.1.0`.

The log shows the list near the start, as **Python packages to install:** with where each one came from. The first build with a new list builds a copy of the Odoo image with those packages, which takes a minute or two. Later builds with the same list reuse that image straight away.

Things to know:

- Use the name you would give `pip install` (for example `python-dateutil`, not `dateutil`). Odoo 18 and later check packages by that name too.
- Only the modules being installed count. A module in the repo that this build does not install does not add its packages.
- Lines such as `-r other.txt` or `--index-url ...` in a `requirements.txt` are skipped; list the packages themselves instead.
- If a package cannot be installed (a typo, or it does not exist on PyPI), the build fails before Odoo starts with **Installing the Python packages failed** and pip's message in the log.
- System programs (`external_dependencies` → `bin`, such as `wkhtmltopdf`) are not installed this way.

## Build statuses

| Status | Meaning |
| --- | --- |
| **queued** | Waiting for a free build slot. Only a few builds run at once (**System > Settings**). New builds also wait while disk space is low. |
| **building** | The worker is fetching the code, preparing the database and installing the modules. A build has a time limit (20 minutes by default). |
| **running** | The preview is up. Open it and log in with admin / admin. |
| **sleeping** | Stopped after a while without visits, to free memory. Its database and files are kept. A visit wakes it. |
| **failed** | The build did not finish. The previous preview, if any, stays up. See **Why it failed**. |
| **stopped** | Stopped by hand (**Stop**), because the branch was unselected, or because it was stale. The database is kept; **Wake** starts it again. |
| **removed** | Replaced by a newer build of the same branch; shown as "replaced" on the Board. |

When a new build succeeds, it takes over the branch's address and the previous build is removed, with its database and files.

## Sleep, wake, stop and delete

### Why previews sleep

Each running preview holds memory on the server, and only a limited number can run at once (see [System](#status-cards)). So previews nobody has visited for a few hours (3 by default) are put to sleep. When too many previews want to run, the one idle the longest goes to sleep first.

### Waking a preview

Just open its address. Instead of Odoo you see **Waking up…**; the page reloads every 5 seconds and opens the preview when it is ready, usually in under a minute. You can also press **Wake** on the Board, the branch page or the **Branches** tab.

A branch with no new commits and no visits for a long time (30 days by default) is stopped as stale and marked "⏸ stale". Visiting a stale preview asks you to sign in to the dashboard first (**Sign in and wake it**); then it starts again. Starred main branches never go stale. A stale branch that stays untouched (60 days by default) has its builds deleted and is unselected.

### Stop and delete

- **Stop** stops the preview but keeps its database, so **Wake** can bring it back.
- Deleting a build (bin icon, **Delete**, **Delete build**) removes its container, database, files and log. If it was serving the preview, the preview is gone until the next build.

## When a branch is deleted on GitHub

When the worker notices a branch is gone from GitHub (by webhook or poll), it marks it "deleted on GitHub". Its preview keeps running for a grace period (24 hours by default, **Keep deleted branches for (hours)**) so nobody loses it mid-test, but it can no longer be rebuilt. After the grace period, the branch and all its builds, previews and databases are removed. If the branch comes back on GitHub before then, it is restored. Deleted branches are hidden from the Board; find them on the project's **Branches** tab with the status filter "deleted on GitHub".
