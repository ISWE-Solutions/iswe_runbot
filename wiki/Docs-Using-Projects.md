<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Projects

A **project** is one GitHub repository of custom Odoo modules. This page
covers adding a project, choosing which of its branches to build, the other
repositories it depends on, which modules get installed, module tests, and
who can open its previews.

## The project list

**Projects** in the sidebar has three tabs:

- **Projects**: repositories you added. Each card shows the default Odoo
  version ("EE" for Enterprise), the repository URL and how many branches are
  running, building, queued, sleeping, failed, stopped or not built.
- **Combined previews**: several repositories in one Odoo. See
  [Combined previews and Try Odoo](Docs-Using-Combined-And-Try).
- **Plain Odoo**: clean Odoo previews made with **Try Odoo**.

**Search name or repo** filters the cards. **Try Odoo**, **New combined
preview** and **Add project** start something new.

## Adding a project

Before you start, check that a Git credential that can read the repository
exists ([Git credentials](Docs-Administration-Git-Credentials)). On the live
server the default credential is the shared "ISWE dev" account, which reads
ISWE's repositories.

Press **Add project**. This is step 1 of 3: the repository. Next come the
dependency repositories, then the branches to build.

| Field | What to enter |
| --- | --- |
| **Name** | A readable name, for example `Payroll`. |
| **Slug** | The short name in preview addresses (`<slug>-<branch>.previewer.iswe.co.zm`). Blank makes it from the name. Must be unique. |
| **GitHub repository URL** | For example `https://github.com/ISWE-Solutions/payroll_extension`. |
| **Git credential** | The account that pulls this repository, and dependency repositories set to "Same as project". The first choice is the default credential. |
| **Default Odoo version** | The version every branch builds on unless a branch overrides it. Only enabled versions are listed. |
| **Edition** | **Community**, or **Enterprise** to add the Odoo Enterprise addons from the version's Enterprise source. |
| **Module name** | Only when the repository root is itself a module (has `__manifest__.py` at the top): its technical name, for example `payroll_zm`. Blank uses the repository name. |
| **Modules to install** | Comma-separated technical names. Blank installs every module in the repository. Module sets on the **Modules** tab are the more flexible way. |
| **Auto-select new branches matching** | A regular expression, for example `^v18`. New branches whose name matches start selected and build at once. Blank: none do. |
| **Hide branches matching** | A regular expression, for example `^backup`. Matching branches are never listed. |
| **Install demo data** | Load Odoo's demo data (sample customers, products and so on) into each preview. |

Press **Test connection** first. It says whether the credential can read the
repository, for example "✓ Connected to … (private, default branch main, 12
branches)", or why not.

**Save and continue** saves the project, queues a `sync` job that lists the
repository's branches in the background, and opens the **Dependencies** tab.

> [!IMPORTANT]
> **Why the module name matters**
>
> `payroll_extension` is a repository whose root **is** the module
> `payroll_zm`. Odoo finds modules by folder name, so the Previewer exports
> such a repository into a folder named after the module. Set **Module
> name** to `payroll_zm`; otherwise the folder would be called
> `payroll_extension` and nothing that depends on `payroll_zm` would
> install. The same goes for `bank_extension`, whose module is `bank_zm`.

## The project page

The header shows the repository link, default Odoo version and edition, with:

- **Board**: the Board filtered to this project.
- **Sync branches now**: lists the branches on GitHub again and records new
  commits. The worker also does this on each webhook and every 5 minutes.

Four tabs: **Branches**, **Dependencies**, **Modules** and **Settings**.

## Branches tab

### Selecting branches

Only **selected** branches are built: building every branch of every
repository would fill the server.

- The switch at the top shows **Selected**, **Not selected** or **All**
  branches; "3 of 14 branches selected for building" says where you are.
- Click a branch's **Not selected** switch to select it. The Previewer checks
  on GitHub that every dependency branch it needs exists, then queues a build.
- Click **Selected** to unselect it. Its preview stops.
- To change many at once, tick the boxes (or the header box) and use **Build
  selected**, **Unselect**, **Pause auto-rebuild** or **Resume auto-rebuild**.

**Search branches** and the status list (all statuses, running, building,
queued, sleeping, failed, stopped, not built, deleted on GitHub) with
**Filter** narrow the list.

### Columns

| Column | Contents |
| --- | --- |
| **Build** | The selection switch; **auto-rebuild** or **⏸ paused** (click to switch); **⏸ stale** when stopped for inactivity |
| **Branch** | The name (★ for a main branch) and the dependencies a build would fetch, for example "+ bank_zm @ main"; warnings such as "deleted on GitHub" or a host clash |
| **Odoo** | The version this branch builds on. Pick another to override the project default for this branch; it rebuilds on a fresh database |
| **Status** | The latest build's status, the test badge, and for a failed build a one-line reason linking to it |
| **Last commit** | Commit, message, author and age |
| **Preview** | **Open** (lock or globe), the friendly link, the Odoo login `admin` / `admin`, and the last visit |
| **Actions** | **Check**, **Logs**, **Rebuild**, **Pull latest & rebuild**, **Stop**, **Wake**, **Settings** |

**Check** checks every dependency branch for this branch's Odoo version and
shows ✓ or ✗ per dependency; it changes nothing. The other actions are
explained in [Branches and builds](Docs-Using-Branches-And-Builds).

The table refreshes itself every few seconds while builds run, except while
boxes are ticked.

### Blocked branches

If the dependency check fails, the branch stays selected but is not built. It
shows **Blocked:** with the reason, for example "a dependency has no branch
for this Odoo version". Fix the cause (usually on **Dependencies**), then
press **Check again**. **Build anyway** builds without a passing check; the
build will probably fail if a dependency really is missing.

### What happens to new branches

| A new branch on GitHub… | Result |
| --- | --- |
| matches **Hide branches matching** | Never listed |
| matches **Auto-select new branches matching** | Listed, selected, built at once |
| matches neither | Listed as **Not selected** until someone selects it |

New long-lived branches (`18.0`, `v19`, `main`, `master`) also start starred.

## Dependencies

Many modules depend on modules in other repositories. Every build of the
project also fetches the repositories on the **Dependencies** tab and puts them
on the Odoo addons path.

### Which branch of a dependency is used

For each build, in this order:

1. the **branch override** in that branch's settings (for example a matching
   feature branch);
2. else the branch mapped to the Odoo version on this tab;
3. else the branch named after the version (for example `18.0`).

The table shows each dependency's **Module**, **Repository**, one column per
Odoo version with the branch it uses (a grey version name means "no mapping,
uses the branch named after the version") and its **Git credential**. For
Enterprise projects an **Odoo Enterprise** row shows where Enterprise comes
from per version. Row actions: **Edit**, ↑ / ↓ (order on the addons path) and
**Delete**.

### Adding a dependency

| Field | What to enter |
| --- | --- |
| **GitHub repository URL** | For example `https://github.com/ISWE-Solutions/bank_extension`. |
| **Module name** | Only when the repository root is itself a module, for example `bank_zm`. |
| **Git credential** | **Same as project** (default), or another account. |
| **Branch per Odoo version** | The branch to use for each version. "(branch named 18.0)" means the branch named after the version. |

**Test connection** checks access; **Load branches** fills the branch lists
from GitHub. A warning such as "No branch named 18.0: pick one or builds on
18.0 will be blocked." tells you what to fix. Press **Save**.

Example: `payroll_extension` depends on `bank_extension`, whose branches are
`main` (Odoo 18) and `v19` (Odoo 19):

| Module | Repository | 18.0 | 19.0 | 20.0 |
| --- | --- | --- | --- | --- |
| `bank_zm` | `ISWE-Solutions/bank_extension` | `main` | `v19` | 20.0 (grey: branch named after the version) |

Two modules with the same name in two repositories stop the build ("Module X
is provided by both A and B"): Odoo would silently take the first one.

## Modules to install

The **Modules** tab decides what a build installs. A build uses the first of
these that is set:

1. the branch's **custom list** (branch settings);
2. the branch's **module set** (branch settings);
3. the project's **default module set** (this tab);
4. the project's **Modules to install** field (Settings tab);
5. every module in the repository (every folder with a `__manifest__.py`).

Odoo installs each module's dependencies by itself, so a set of the few
**top-level** modules (those nothing else depends on) installs everything.
Before Odoo runs, the Previewer works out the full install plan and names
anything missing, so a missing module fails fast with a clear message.

### Module sets

A module set is a named list of modules, for example "Full payroll". The
**Module sets** view shows the **Project default** (pick one and press **Set
default**, or "No set") and every set with its **Modules**, **Used by**, **Edit**
and **Delete**.

**Add module set**: **Name**, optional **Description**, **Read modules from
branch**, the **Modules** to tick (**Pick top-level only**, **Clear**),
**Other modules** (comma-separated names not in the list, for example from a
dependency or Odoo core), and **Make it the project default**. On the right,
**What a build will install** shows the plan as you tick: what you asked for,
what comes in as a dependency, how many Odoo core modules, and anything
missing.

### Available modules

Reads the manifests of a branch from GitHub and lists every module, where it
comes from, what it depends on and what needs it, marking each dependency as
in this build, Enterprise, Odoo core or missing. **Create set from top-level
modules** saves the top-level ones as a set.

## Module tests

The **Module tests** box on the **Settings** tab:

| Field | Default | What it does |
| --- | --- | --- |
| **Run module tests during the build** | On | Odoo runs the tests of the project's own modules while installing them (`--test-enable`). Odoo's own tests are not run. |
| **When tests fail** | **Keep the preview running and show a warning** | Or **Fail the build**: the previous preview stays up, like any failed build. |
| **Test tags** | Blank | Odoo `--test-tags` syntax, for example `/payroll_zm,-/payroll_zm:slow` or `/payroll_zm:TestPayslip`. Blank runs every test of this project's modules (`/<module>` for each). |

Press **Save module tests**. A branch can override the on/off choice in its
own settings. Results: [Why a build failed, and module tests](Docs-Using-Failures-And-Tests).

## Access, webhook and commit statuses

The **Preview access & GitHub** box on the **Settings** tab:

- **Previews require a dashboard login** (on by default): only people signed
  in to the Previewer can open the previews. Off: anyone with the link can
  (Odoo's own `admin` / `admin` login still applies).
- **Post build results to GitHub (commit status on pull requests)** (off by
  default): shows "preview building / ready / failed" with a link next to each
  commit and pull request, plus a second status for the module tests. The
  project's credential needs commit-status access: classic token
  `repo:status` (included in `repo`), or fine-grained **Commit statuses**
  read and write.

Press **Save access**. Changes apply within about 30 seconds (the
forward-auth check caches its answer briefly).

### Setting up the GitHub webhook

Without a webhook the worker still finds new commits by polling GitHub
(every 5 minutes by default). With a webhook, pushes rebuild within a minute.
Selected branches with auto-rebuild on are rebuilt; others only record the
new commit.

1. On GitHub: the repository → **Settings → Webhooks → Add webhook**.
2. **Payload URL**: from the **GitHub webhook** box,
   `https://previewer.iswe.co.zm/api/webhooks/github/<project id>`.
3. **Content type**: `application/json`.
4. **Secret**: press **Reveal** in the Previewer and copy it.
5. Events: "Let me select individual events", tick **push**, **create** and
   **delete** (ticking more does no harm: other events are ignored).
6. Save. GitHub sends a ping; a green tick on GitHub means it arrived and the
   signature matched.

**Regenerate** makes a new secret; paste it into GitHub too, or deliveries
are refused with HTTP 401. For combined previews, add the webhook of the
combined preview to each part's repository. The technical detail is in
[Notifications and webhooks](Docs-How-It-Works-Notifications).

## Changing or deleting a project

Change any field on **Settings** and press **Save**. Changing the **Slug**
changes the preview addresses, and running previews rebuild on their new
address.

To delete, scroll to **Delete project**, type the project's slug and press
**Delete project**. This removes every branch, build, preview, database,
filestore and log of the project and cannot be undone. A project cannot be
deleted while one of its branches is building.
