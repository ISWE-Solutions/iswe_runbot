---
title: Projects and branches
covers: /projects, /projects/new, /projects/{pid}, /projects/{pid}/edit, /projects/{pid}/deps/new, /projects/{pid}/deps/{did}/edit, /projects/{pid}/module-sets/new, /projects/{pid}/module-sets/{sid}/edit, /projects/{pid}/webhook-secret
---
A project is one GitHub repository of custom Odoo modules. This chapter covers adding a project, choosing which of its branches to build, the repositories it depends on, which modules get installed, module tests, and who can open its previews.

## The project list

**Projects** in the sidebar lists everything you can preview, in three tabs:

- **Projects**: repositories you added. Each card shows the default Odoo version ("EE" for Enterprise), the repository URL and how many branches are running, building, queued, sleeping, failed, stopped or not built.
- **Combined previews**: several repositories in one Odoo. See [Combined previews and Try Odoo](/manual?tab=combined-and-try).
- **Plain Odoo**: clean Odoo previews made with **Try Odoo**.

Use **Search name or repo** to filter. The buttons **Try Odoo**, **New combined preview** and **Add project** start something new. Click a card to open the project.

## Adding a project

Press **Add project**. This is step 1 of 3: the repository. Next you add any dependency repositories, then choose which branches to build.

Before you start, make sure a Git credential that can read the repository exists (see [Administration](/manual?tab=administration#git-credentials)).

| Field | What to enter |
| --- | --- |
| **Name** | A readable name, for example `Payroll`. |
| **Slug** | The short name used in preview addresses (`<slug>-<branch>.previewer.iswe.co.zm`). Leave it blank to make it from the name. |
| **GitHub repository URL** | For example `https://github.com/ISWE-Solutions/payroll_extension`. |
| **Git credential** | The account used to pull this repository, and dependency repositories set to "Same as project". The first choice is the default credential. **Manage Git credentials** opens that page. |
| **Default Odoo version** | The version every branch builds on unless a branch overrides it. Only enabled versions are listed. |
| **Edition** | **Community**, or **Enterprise** to add the Odoo Enterprise addons from each version's Enterprise source (set on the **Odoo versions** page). |
| **Module name** | Only when the repository root is itself a module (it has `__manifest__.py` at the top). Its technical name, for example `payroll_zm`. Blank uses the repository name. |
| **Modules to install** | Comma-separated technical names. Blank installs every module in the repository. Module sets on the **Modules** tab are the more flexible way. |
| **Auto-select new branches matching** | A regular expression, for example `^v18`. New branches whose name matches start selected and build at once. Blank means none: other new branches are listed but only built once you select them. |
| **Hide branches matching** | A regular expression, for example `^backup`. Matching branches are not listed at all. |
| **Install demo data** | Load Odoo's demo data (sample customers, products and so on) into each preview. |

Press **Test connection** before saving. It tells you whether the credential can read the repository ("✓ Connected to ... (private, default branch main, 12 branches)") or why not.

Press **Save and continue**. The Previewer starts listing the repository's branches in the background and takes you to the **Dependencies** tab.

## The project page

The header shows the repository link, default Odoo version and edition, with two buttons:

- **Board**: the Board filtered to this project.
- **Sync branches now**: lists the branches on GitHub again and records new commits. The worker also does this by itself (by webhook and every few minutes), so you rarely need it.

The page has four tabs: **Branches**, **Dependencies**, **Modules** and **Settings**.

## Branches tab

This is where you choose which branches become previews.

### Selecting branches

Only **selected** branches are built. Building every branch of every repository would fill the server, so you pick the ones you want to test.

- The switch at the top shows **Selected**, **Not selected** or **All** branches. "3 of 14 branches selected for building" tells you where you are.
- Click a branch's **Not selected** switch to select it. The Previewer first checks on GitHub that every dependency branch it needs exists, then queues a build.
- Click **Selected** to unselect a branch. Its preview stops.
- To change many at once, tick the boxes on the left (or the box in the header to tick all) and use **Build selected**, **Unselect**, **Pause auto-rebuild** or **Resume auto-rebuild**.

Use **Search branches** and the status list (**All statuses**, running, building, queued, sleeping, failed, stopped, not built, deleted on GitHub) with **Filter** to find branches.

### What the columns show

| Column | Contents |
| --- | --- |
| **Build** | The selection switch; **auto-rebuild** or **⏸ paused** (click to switch); **⏸ stale** when stopped for having no new commits. |
| **Branch** | The name (★ for a starred main branch) and the dependencies a build would fetch, for example "+ bank_zm @ main". Warnings such as "deleted on GitHub" or a host clash also show here. |
| **Odoo** | The version this branch builds on. Pick another version from the list to override the project default for this branch; it rebuilds on a fresh database. "override" marks a branch with its own version. |
| **Status** | The latest build's status, the test badge, and for a failed build a one-line reason linking to the build. |
| **Last commit** | The recorded commit, message, author and age. |
| **Preview** | **Open** (with a lock or globe icon), the friendly link, the Odoo login `admin` / `admin`, and when it was last visited. |
| **Actions** | See below. |

The buttons in **Actions**:

- **Check**: checks that every dependency branch exists for this branch's Odoo version, and shows ✓ or ✗ per dependency. It changes nothing.
- **Logs**: the latest build's page.
- **Rebuild**: builds the commit already recorded.
- **Pull latest & rebuild**: fetches the newest commit from GitHub with the project's Git credential, then builds it.
- **Stop**: stops the running preview.
- **Wake**: starts a sleeping or stopped preview again.
- **Settings**: the branch's own settings. See [Branches and builds](/manual?tab=branches-and-builds).

The table refreshes itself every few seconds while builds are running, except while you have boxes ticked.

### Blocked branches

If the dependency check fails, the branch stays selected but is not built. It shows **Blocked:** with the reason, for example a dependency has no branch for this Odoo version. Fix the cause (usually on the **Dependencies** tab), then press **Check again**. **Build anyway** builds without a passing check; the build will probably fail if a dependency really is missing.

### Auto-build and exclude patterns

Two project settings decide what happens to new branches:

- **Auto-select new branches matching**: a new branch whose name matches starts selected and builds straight away.
- **Hide branches matching**: matching branches are never listed.

Branches that match neither are listed as **Not selected** until someone selects them. New long-lived branches such as `18.0`, `v19` or `main` start starred.

## Dependencies

Many modules depend on modules in other repositories. Each build of the project's branches also fetches the repositories listed on the **Dependencies** tab and puts them on the Odoo addons path.

### Which branch of a dependency is used

For each build, the branch of a dependency is chosen in this order:

1. The **branch override** set in that branch's settings (for example a matching feature branch).
2. Else the branch mapped to the Odoo version on this tab.
3. Else the branch named after the version (for example `18.0`).

The table shows each dependency's **Module**, **Repository**, one column per Odoo version with the branch it uses (a grey version name means "no mapping, uses the branch named after the version"), and its **Git credential**. For Enterprise projects, an **Odoo Enterprise** row shows where Enterprise comes from for each version (set on the **Odoo versions** page).

The actions per row: **Edit**, ↑ and ↓ to change the order, and **Delete** (builds after that no longer fetch it).

### Adding or editing a dependency

Press **Add dependency** (or **Edit**):

| Field | What to enter |
| --- | --- |
| **GitHub repository URL** | For example `https://github.com/ISWE-Solutions/bank_extension`. |
| **Module name** | Only when the repository root is itself a module: its technical name, for example `bank_zm`. Blank for a repository holding several module folders. |
| **Git credential** | **Same as project** (the default), or another account when the project's account cannot read this repository. |
| **Branch per Odoo version** | For each version, the branch to use. "(branch named 18.0)" means the branch named after the version. |

Press **Test connection** to check access, and **Load branches** to fill the branch lists from GitHub. If the repository has no branch named after a version, you see "No branch named 18.0: pick one or builds on 18.0 will be blocked." Press **Save**.

## Modules to install

The **Modules** tab decides which modules a build installs. A build uses the first of these that is set:

1. The branch's **custom list** (branch settings).
2. The branch's **module set** (branch settings).
3. The project's **default module set** (this tab).
4. The project's **Modules to install** field (Settings tab).
5. Every module in the repository.

Odoo installs each module's dependencies by itself, so a set of the few **top-level** modules (those nothing else depends on) installs everything they need. Before Odoo runs, the Previewer checks every dependency and names anything missing, so a missing module fails fast with a clear message.

### Module sets

A module set is a named list of modules, for example "Full payroll". The **Module sets** view shows:

- **Project default**: the set every branch uses unless it chooses its own. Pick one and press **Set default**, or choose "No set" to fall back to the modules list or every module.
- The list of sets with their **Modules**, which branches use them (**Used by**), and **Edit** and **Delete**. Search with **Search module sets**.

Press **Add module set** to create one:

| Field | What to enter |
| --- | --- |
| **Name** | For example `Full payroll`. |
| **Description** | Optional. |
| **Read modules from branch** | Which branch's modules to list (when there are several). |
| **Modules** | Tick modules. **Pick top-level only** ticks just the top-level ones; **Clear** unticks all. |
| **Other modules** | Comma-separated names not in the list, for example from a dependency or Odoo core. |
| **Make it the project default** | Only when adding. |

On the right, **What a build will install** shows the plan as you tick: what you asked for, what is pulled in as a dependency, how many Odoo core modules come along, and anything missing.

### Available modules

The **Available modules** view reads the manifests of a branch from GitHub and lists every module with where it comes from, what it depends on and what needs it. Each dependency is marked as in this build, Enterprise, Odoo core or missing. It also tells you the top-level modules; press **Create set from top-level modules** to save them as a set.

## Module tests

On the **Settings** tab, the **Module tests** box controls the tests run during each build. Odoo runs the tests of the project's own modules while installing them (`--test-enable`). Odoo's own tests are not run.

- **Run module tests during the build**: on by default.
- **When tests fail**: **Keep the preview running and show a warning** (testers can keep using it while the tests are fixed), or **Fail the build** (the previous preview stays up, like any failed build).
- **Test tags**: optional, in Odoo's `--test-tags` syntax, comma-separated, for example `/payroll_zm,-/payroll_zm:slow` or `/payroll_zm:TestPayslip`. Blank runs all tests of this project's modules.

Press **Save module tests**. Results show on each build's **Tests** tab and as a badge on the Board. Browser tests (tours) need Chrome in the Odoo image and are skipped for now. A single branch can turn tests on or off in its own settings.

## Access, webhook and commit statuses

The **Preview access & GitHub** box on the **Settings** tab:

- **Previews require a dashboard login**: on by default. Only people signed in to the Previewer can open the previews. Turn it off for client demos: anyone with the link can open the preview (Odoo's own login still applies).
- **Post build results to GitHub (commit status on pull requests)**: shows "preview building / ready / failed" with a link next to each commit and pull request on GitHub, plus a second status for the module tests. The project's Git credential needs commit-status access: classic token `repo:status`, or fine-grained "Commit statuses" read and write.

Press **Save access**.

### Setting up the GitHub webhook

Without a webhook, the worker still notices new commits by polling GitHub every few minutes (**Poll GitHub every (minutes)** on **System > Settings**). With a webhook, pushes rebuild within a minute. Selected branches with auto-rebuild on are rebuilt; others only record the new commit.

1. On GitHub, open the repository, then **Settings > Webhooks > Add webhook**.
2. **Payload URL**: copy it from the **GitHub webhook** box, `https://previewer.iswe.co.zm/api/webhooks/github/<project id>`.
3. **Content type**: `application/json`.
4. **Secret**: press **Reveal** in the Previewer and copy the value.
5. Under events, choose "Let me select individual events" and tick **push**, **create** and **delete**.
6. Save the webhook. GitHub sends a test ping; a green tick on GitHub means it arrived.

**Regenerate** makes a new secret. After that you must paste the new secret into the webhook on GitHub, or GitHub's deliveries are refused.

## Changing or deleting a project

Change any field on the **Settings** tab and press **Save**. If you change the **Slug**, preview addresses change too and running previews rebuild on their new address.

To delete a project, scroll to **Delete project**, type the project's slug to confirm and press **Delete project**. This removes all its branches, builds, previews, databases, filestores and logs, and cannot be undone. You cannot delete a project while one of its branches is building; wait for the build to finish.
