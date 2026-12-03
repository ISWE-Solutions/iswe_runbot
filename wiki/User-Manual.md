<!-- Generated from previewer/manual by `python -m previewer.cli manual-wiki`; edit the manual, not this page. -->
# User manual

_How every screen of the Previewer works, one section at a time._

<a id="part-getting-started"></a>

# The basics

This chapter explains what the Previewer is, how to sign in, how to read the Board and how to get your first branch running as a preview. Start here if you are new.

<a id="what-the-previewer-is"></a>

## What the Previewer is

The Previewer turns every branch of a GitHub repository of custom Odoo modules into a running Odoo, each at its own web address. You push a branch, the Previewer builds it, and anyone on the team can open it in a browser and try it. It works much like Odoo's own Runbot, but for ISWE Solutions' modules.

Why it helps:

- Testers can try a feature branch before it is merged, without setting up Odoo on their own machine.
- Developers see at once whether their modules install on a clean database, with the module tests run during the install.
- You can show a client a demo of a branch by sending a link.

Each preview runs in its own container with its own fresh database, so previews never affect each other. The live server is `https://previewer.iswe.co.zm`.

There are no user roles. Every person who can sign in can do everything: add projects, build, delete, and change the system settings. Please take care on the **System** pages.

<a id="signing-in"></a>

## Signing in

Open `https://previewer.iswe.co.zm`. The sign-in page offers three ways in, from top to bottom:

1. **Sign in with Microsoft**: use your ISWE Microsoft 365 account. Anyone in the company's Microsoft tenant can sign in.
2. **Sign in with GitHub**: use your GitHub account. Only active members of the GitHub organisation set by an admin (normally `ISWE-Solutions`) can sign in. GitHub uses your primary verified email address.
3. **Email or username** and **Password**, then **Sign in**: for accounts an admin created on the **Users** page.

The first time you sign in with Microsoft or GitHub, the Previewer creates your account automatically, matched by email address. If you already have an account with the same email, you get that account.

A greyed-out Microsoft or GitHub button with the tooltip "Not set up yet" means an admin has not configured that sign-in method. A line under the buttons such as "Microsoft and GitHub sign-in are not set up yet." says which. Use email and password instead, or ask an admin to set it up on **System > Sign-in** (see [System](#sign-in-sign-in-with-microsoft-and-github)).

Messages you may see:

| Message | What it means |
| --- | --- |
| Wrong email, username or password. | Check your details. A deactivated account also gets this message. |
| Your account is disabled. | An admin deactivated your account on the **Users** page. |
| ... sign-in expired or was started in another window. | Start the Microsoft or GitHub sign-in again from this window. |

To sign out, use **Sign out** at the bottom of the sidebar.

<a id="the-sidebar"></a>

## The sidebar

The sidebar on the left is on every page:

| Section | Link | What it opens |
| --- | --- | --- |
| Workspace | **Board** | All previews at a glance (this chapter). |
| Workspace | **Projects** | Your repositories and their branches. See [Projects and branches](#part-projects). |
| Workspace | **Combined previews** | The Board, showing only combined and plain Odoo previews. |
| Workspace | **New combined preview** | Several repositories' branches in one Odoo. See [Combined previews and Try Odoo](#part-combined-and-try). |
| Workspace | **Try Odoo** | A clean Odoo with no custom code. |
| Administration | **Git credentials** | The GitHub accounts used to pull code. See [Administration](#part-administration). |
| Administration | **Odoo versions** | Which Odoo versions you can build on. |
| Administration | **Users** | Who can sign in. |
| Administration | **System** | Server health, the build queue, settings, alerts, sign-in and mail. See [System](#part-system). |
| Help | **Manual** | This manual. |
| Session | **Sign out** | Ends your session. |

<a id="the-board"></a>

## The Board

The Board (`/`) is the home page. It shows one row per selected branch, with its most recent builds as small cards.

### Tabs and filters

Along the top are tabs: **All**, one tab per project, and **Combined & plain** (only when combined or plain previews exist). Under them:

- **All**, **★ Main branches** and **Work branches** filter the rows. Main branches are the starred, long-lived ones (such as `18.0`, `v19` or `main`); work branches are everything else (features, fixes).
- **Search branches** finds branches by branch or project name.
- **New combined preview** and **Try Odoo** are shortcuts.

### Counters

The coloured counters on the right show **Queued** (builds waiting), **Building** (builds in progress), **Running** (previews up) and **Failed** (branches whose latest build failed).

### Rows

Starred main branches come first, then work branches with the most recent commit first. Ten rows show per page; use **Previous** and **Next** at the bottom. If a project has branches nobody has selected yet, a note under the list links to them ("choose branches").

On the left of each row:

- The star: click it to star or unstar a branch as a main branch.
- The branch name: opens the branch page (or, for a combined preview, its page).
- **Odoo 18.0** (for example) is the version the branch builds on; "· override" means the branch has its own version instead of the project default.
- A lock icon means opening the preview needs a dashboard login. A globe icon means it is a public demo: anyone with the link can open it.
- "⏸ stale" means the preview was stopped because the branch had no new commits for a while.
- "paused" means auto-rebuild is off: new commits are not built. Click it to resume.
- "new commit ... not built" means a newer commit is waiting because auto-rebuild is paused.
- "⚠ host clash" means another branch already uses this preview address.

The small icon buttons on a row:

| Icon | Name (tooltip) | What it does |
| --- | --- | --- |
| GitHub mark | Branch on GitHub | Opens the branch on GitHub. |
| Two curved arrows | Rebuild | Builds the commit the Previewer already has on record again. |
| Down arrow into a tray | Pull latest & rebuild | Asks GitHub for the newest commit of the branch, records it, then builds it. |
| Power | Wake | Starts a sleeping or stopped preview again. |

**Rebuild** does not fetch anything from GitHub. If a push has not reached the Previewer yet (no webhook, or the next poll has not run), Rebuild builds the old commit again. Use **Pull latest & rebuild** when you want to be sure you get the newest commit. More in [Branches and builds](#rebuild-vs-pull-latest-rebuild).

### Build cards

On the right of each row are up to four build cards, newest first (two on small screens). Each card shows the status icon, how long ago it happened, the commit (linked to GitHub), the Odoo version and edition, and a test badge such as "✓ 12" or "✗ 2" when module tests ran. A failed card shows a one-line reason. A "replaced" card is an older build that a newer one has taken over from.

The card buttons:

- Arrow out of a box: **Open preview** (login admin / admin). Only on running or sleeping builds.
- Gear: the build page with its logs and details.
- Bin: delete this build. Deleting a running build stops the preview.

### Live updates

You do not need to reload the Board. It refreshes itself every 5 seconds while something is queued or building, and every 30 seconds otherwise.

<a id="preview-addresses"></a>

## Preview addresses

Every preview has its own address:

- A branch of a project: `<project>-<branch>.previewer.iswe.co.zm`, for example `payroll-v18.previewer.iswe.co.zm`.
- A combined preview or a Try Odoo preview: `<slug>.previewer.iswe.co.zm`.

Long names are shortened, with a short code at the end, to fit the 63-character limit of a web address.

### Logging in to a preview

Two different logins are involved:

1. **The preview pass.** If the project has **Previews require a dashboard login** turned on (the default, shown by the lock icon), opening a preview first checks that you are signed in to the Previewer. If you are not, you are sent to the sign-in page and then straight back. You then hold a preview pass for 12 hours. Projects with the setting turned off are public demos (globe icon): anyone with the link can open them.
2. **The Odoo login.** Every preview is a fresh Odoo database. Log in to Odoo with **admin** / **admin**, as shown next to each **Open** link.

The preview pass is separate from your dashboard session on purpose: code running inside a preview can never act on the dashboard as you.

<a id="friendly-links"></a>

## Friendly links

Instead of the preview address you can use a link on the dashboard address that includes the Odoo version:

- `https://previewer.iswe.co.zm/<version>/<project>/<branch>`, for example `/18.0/payroll/v18`
- `https://previewer.iswe.co.zm/<version>/<slug>` for a combined or Try Odoo preview

If the preview is running, the link takes you straight to it. If it is not running, you land on the branch page. If the branch now runs a different Odoo version than the link asks for, a short page tells you which version it runs, with a link to that preview. The friendly link of each branch is shown on its branch page and on the project's **Branches** tab.

<a id="your-first-preview-in-5-steps"></a>

## Your first preview in 5 steps

1. **Add a Git credential.** Open **Git credentials**, press **Add credential**, give it a name, your GitHub username and a read-only token, and **Save**. Press **Test** to check it. The first credential becomes the default. Skip this step if a working default credential is already listed. See [Administration](#part-administration).
2. **Add the project.** Open **Projects** and press **Add project**. Enter a name and the **GitHub repository URL**, press **Test connection**, pick the **Default Odoo version** and **Edition**, and press **Save and continue**. The Previewer starts listing the branches.
3. **Add dependencies (if any).** You land on the **Dependencies** tab. If your modules need modules from other repositories, press **Add dependency** for each one. See [Projects and branches](#dependencies).
4. **Pick branches.** Open the **Branches** tab and switch to **All**. Tick the branches you want and press **Build selected**, or click a branch's **Not selected** switch. The Previewer checks the dependencies on GitHub, then queues the build.
5. **Wait and open it.** Watch the Board or the build's live log. A first build of a version takes a few minutes. When the card turns green (running), press the open icon and log in to Odoo with **admin** / **admin**.

From then on, new commits on that branch rebuild the preview automatically.

<a id="using-this-manual"></a>

## Using this manual

Open **Manual** in the sidebar (under **Help**). The Manuals page is a small library of three books, one tab each:

| Book | What it is for |
| --- | --- |
| **User manual** (this book) | How every screen works, one section per screen or task. Look things up here. |
| **Getting started** | Your first day, as a short checklist for what you do: testing, developing, setting up projects, administering, or running the server. |
| **Training manual** | A course: modules with exercises and the result you should see, a final exercise, a trainer's guide and a quick reference. |

Each book has a **Contents** list on the left; the User manual groups its sections by area. A small label under each section's title says who it is mainly for (**Testers**, **Developers**, **Administrators**, **Server admins** or **Everyone**). Nothing is hidden: everyone can read everything, because the Previewer has no roles.

**Search all the manuals** looks through all three books at once. The results show each matching section in full, with the words you searched for marked and an **Open in** link to read it in its book.

Most pages of the Previewer have a **Help for this page** link at the top. It opens the part of the User manual that explains that page (on the System page, the section for the tab you are on).

The same books are published as wiki pages (`wiki/User-Manual.md`, `wiki/Getting-Started.md`, `wiki/Training-Manual.md` in the repository), generated from the manual so the two never drift apart.

<a id="part-projects"></a>

# Projects and branches

A project is one GitHub repository of custom Odoo modules. This chapter covers adding a project, choosing which of its branches to build, the repositories it depends on, which modules get installed, module tests, and who can open its previews.

<a id="the-project-list"></a>

## The project list

**Projects** in the sidebar lists everything you can preview, in three tabs:

- **Projects**: repositories you added. Each card shows the default Odoo version ("EE" for Enterprise), the repository URL and how many branches are running, building, queued, sleeping, failed, stopped or not built.
- **Combined previews**: several repositories in one Odoo. See [Combined previews and Try Odoo](#part-combined-and-try).
- **Plain Odoo**: clean Odoo previews made with **Try Odoo**.

Use **Search name or repo** to filter. The buttons **Try Odoo**, **New combined preview** and **Add project** start something new. Click a card to open the project.

<a id="adding-a-project"></a>

## Adding a project

Press **Add project**. This is step 1 of 3: the repository. Next you add any dependency repositories, then choose which branches to build.

Before you start, make sure a Git credential that can read the repository exists (see [Administration](#git-credentials)).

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

<a id="the-project-page"></a>

## The project page

The header shows the repository link, default Odoo version and edition, with two buttons:

- **Board**: the Board filtered to this project.
- **Sync branches now**: lists the branches on GitHub again and records new commits. The worker also does this by itself (by webhook and every few minutes), so you rarely need it.

The page has four tabs: **Branches**, **Dependencies**, **Modules** and **Settings**.

<a id="branches-tab"></a>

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
- **Settings**: the branch's own settings. See [Branches and builds](#part-branches-and-builds).

The table refreshes itself every few seconds while builds are running, except while you have boxes ticked.

### Blocked branches

If the dependency check fails, the branch stays selected but is not built. It shows **Blocked:** with the reason, for example a dependency has no branch for this Odoo version. Fix the cause (usually on the **Dependencies** tab), then press **Check again**. **Build anyway** builds without a passing check; the build will probably fail if a dependency really is missing.

### Auto-build and exclude patterns

Two project settings decide what happens to new branches:

- **Auto-select new branches matching**: a new branch whose name matches starts selected and builds straight away.
- **Hide branches matching**: matching branches are never listed.

Branches that match neither are listed as **Not selected** until someone selects them. New long-lived branches such as `18.0`, `v19` or `main` start starred.

<a id="dependencies"></a>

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

<a id="modules-to-install"></a>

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

<a id="module-tests"></a>

## Module tests

On the **Settings** tab, the **Module tests** box controls the tests run during each build. Odoo runs the tests of the project's own modules while installing them (`--test-enable`). Odoo's own tests are not run.

- **Run module tests during the build**: on by default.
- **When tests fail**: **Keep the preview running and show a warning** (testers can keep using it while the tests are fixed), or **Fail the build** (the previous preview stays up, like any failed build).
- **Test tags**: optional, in Odoo's `--test-tags` syntax, comma-separated, for example `/payroll_zm,-/payroll_zm:slow` or `/payroll_zm:TestPayslip`. Blank runs all tests of this project's modules.

Press **Save module tests**. Results show on each build's **Tests** tab and as a badge on the Board. Browser tests (tours) need Chrome in the Odoo image and are skipped for now. A single branch can turn tests on or off in its own settings.

<a id="access-webhook-and-commit-statuses"></a>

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

<a id="changing-or-deleting-a-project"></a>

## Changing or deleting a project

Change any field on the **Settings** tab and press **Save**. If you change the **Slug**, preview addresses change too and running previews rebuild on their new address.

To delete a project, scroll to **Delete project**, type the project's slug to confirm and press **Delete project**. This removes all its branches, builds, previews, databases, filestores and logs, and cannot be undone. You cannot delete a project while one of its branches is building; wait for the build to finish.

<a id="part-branches-and-builds"></a>

# Branches and builds

A build turns one commit of a branch into a running preview. This chapter explains the branch page, the branch settings, the build page with its live log and failure diagnosis, and what each build status means.

<a id="the-branch-page"></a>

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

<a id="rebuild-vs-pull-latest-rebuild"></a>

## Rebuild vs Pull latest & rebuild

Both buttons start a new build. The difference is which commit:

- **Rebuild** builds the commit the Previewer already has on record for the branch. It does not ask GitHub. Use it when the code is fine but something around it changed, for example a dependency branch got new commits, or a build failed because the server was busy.
- **Pull latest & rebuild** first asks GitHub for the newest commit of the branch, using the project's Git credential, records it, and then always builds, even if the commit did not change.

Why Rebuild may not pick up your latest push: the Previewer learns about new commits from the GitHub webhook or from polling GitHub every few minutes. If the project has no webhook, or you press Rebuild seconds after pushing, the recorded commit is still the old one. **Pull latest & rebuild** works without any webhook, so use it when you want to be sure.

A build always uses a fresh database. Nothing from the previous preview's database is kept.

<a id="auto-rebuild"></a>

## Auto-rebuild

With auto-rebuild on (the default), a new commit on a selected branch rebuilds it automatically.

Turn it off with **Pause auto-rebuild** when testers are in the middle of something and you do not want the preview replaced under them. New commits are still recorded, and the Board shows "new commit ... not built". **Rebuild** and **Pull latest & rebuild** still work whenever you press them. Press **Resume auto-rebuild** to switch it back on.

You can also pause or resume many branches at once from the project's **Branches** tab, or click "paused" on the Board.

<a id="version-override"></a>

## Version override

Each branch builds on the project's default Odoo version unless you give it its own. Change it from the **Odoo** list on the project's **Branches** tab, or in the branch settings. A version change always rebuilds on a fresh database. The Board marks such branches with "· override", and while the new build runs, "running 18.0" shows which version the current preview still uses.

<a id="branch-settings"></a>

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

<a id="the-build-page"></a>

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

<a id="explain-this-failure"></a>

## Explain this failure

_For: Developers, Testers_

When the AI assistant is switched on ([System > AI assistant](#ai-assistant)), the bottom of a failed build's **Why it failed** tab has an **AI suggestion** box with **Explain this failure**. Press it to have the AI model read this build's diagnosis and the end of its log and answer, in plain words, **What went wrong**, **Where** and **How to fix it**. It takes up to a minute; the button spins meanwhile.

The answer is kept with the build, so everyone who opens the build sees it; **Ask again** asks for a fresh one. Treat it as a suggestion from a small model: check it against the log before you change code. If the assistant is busy with another question, you are asked to try again in a minute.

<a id="python-packages-your-modules-need"></a>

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

<a id="build-statuses"></a>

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

<a id="sleep-wake-stop-and-delete"></a>

## Sleep, wake, stop and delete

### Why previews sleep

Each running preview holds memory on the server, and only a limited number can run at once (see [System](#status-cards)). So previews nobody has visited for a few hours (3 by default) are put to sleep. When too many previews want to run, the one idle the longest goes to sleep first.

### Waking a preview

Just open its address. Instead of Odoo you see **Waking up…**; the page reloads every 5 seconds and opens the preview when it is ready, usually in under a minute. You can also press **Wake** on the Board, the branch page or the **Branches** tab.

A branch with no new commits and no visits for a long time (30 days by default) is stopped as stale and marked "⏸ stale". Visiting a stale preview asks you to sign in to the dashboard first (**Sign in and wake it**); then it starts again. Starred main branches never go stale. A stale branch that stays untouched (60 days by default) has its builds deleted and is unselected.

### Stop and delete

- **Stop** stops the preview but keeps its database, so **Wake** can bring it back.
- Deleting a build (bin icon, **Delete**, **Delete build**) removes its container, database, files and log. If it was serving the preview, the preview is gone until the next build.

<a id="when-a-branch-is-deleted-on-github"></a>

## When a branch is deleted on GitHub

When the worker notices a branch is gone from GitHub (by webhook or poll), it marks it "deleted on GitHub". Its preview keeps running for a grace period (24 hours by default, **Keep deleted branches for (hours)**) so nobody loses it mid-test, but it can no longer be rebuilt. After the grace period, the branch and all its builds, previews and databases are removed. If the branch comes back on GitHub before then, it is restored. Deleted branches are hidden from the Board; find them on the project's **Branches** tab with the status filter "deleted on GitHub".

<a id="part-combined-and-try"></a>

# Combined previews and Try Odoo

Most previews are one branch of one repository. This chapter covers the two other kinds: a combined preview, which installs branches of several repositories together in one Odoo, and Try Odoo, which runs a clean Odoo with no custom code at all.

<a id="what-a-combined-preview-is"></a>

## What a combined preview is

A combined preview takes several repositories, each at a branch you choose, puts them all on the addons path of one Odoo, and installs their modules together. Each repository is called a **part**.

Use it to answer questions a single-branch preview cannot:

- Does the new payroll feature branch still work with the bank module's feature branch, before either is merged?
- Do the HR, payroll and reporting modules all install together on Odoo 19?

A combined preview has one address, `<slug>.previewer.iswe.co.zm`, and the usual Odoo login `admin` / `admin`. Its friendly link is `/<version>/<slug>`. It uses the registered projects' repositories but never changes those projects.

Combined and Try Odoo previews show on the Board under the **Combined & plain** tab (or **Combined previews** in the sidebar), and on the **Projects** page under **Combined previews** and **Plain Odoo**.

<a id="creating-a-combined-preview"></a>

## Creating a combined preview

Press **New combined preview** in the sidebar, on the Board or on the Projects page. The form has the settings at the top and the parts below them.

The settings:

| Field | What to enter |
| --- | --- |
| **Name** | For example `HR suite`. |
| **Slug** | The preview address, `<slug>.previewer.iswe.co.zm`. Blank makes it from the name. |
| **Odoo version** | The version all parts build on. |
| **Edition** | **Community** or **Enterprise**. Community is blocked when a part needs Enterprise-only modules. |
| **Modules to install** | Blank installs every module of every part. |
| **Install demo data** | Load Odoo's demo data. |

Then the steps:

1. Fill in the settings above.
2. Add the parts. Two empty parts are ready; **+ Add repository** adds more and **Remove** drops one. For each part, pick the **Repository**: a registered project (this reuses its repository URL, module name and Git credential) or **Other repository…**.
3. For each part, press **Load branches**, then type in **Branch** to search the loaded branches, or type a branch name.
4. For an **Other repository…** part, also fill in **Repository URL**, **Module name** (only if the repository root is a module) and **Git credential**.
5. Press **Create and build**.

Usually you add two or more parts. One part also works, for example to try a branch on a different Odoo version or edition than its project uses.

Before building, the Previewer checks on GitHub that every branch exists (and that Odoo Enterprise is available, if you chose it). Then it resolves each part's newest commit and builds.

<a id="the-combined-preview-page"></a>

## The combined preview page

The page has these tabs: **Preview**, **Builds**, **Install plan**, **Parts**, **Modules** and **Settings**. The header has **Board** and **Refresh parts** (checks the parts' branches for new commits).

### Preview

- **Preview**: **Open** the preview, the Odoo login, the **Friendly link**, the module tests line and, after a failure, a link to **Why it failed**.
- **Parts**: each part's module, repository, branch, and the commit it was **Built at**. "not built" means the part was added after the last build.
- **Actions**: **Rebuild**, **Pull latest & rebuild**, **Stop**, **Pause auto-rebuild** or **Resume auto-rebuild**, **Wake** and **Check** (checks every part's branch without changing anything).

The **Builds** and **Install plan** tabs work like a branch's (see [Branches and builds](#the-branch-page)). The **Modules** tab works like a project's: module sets and the available modules of all parts (see [Projects and branches](#modules-to-install)).

### Parts and pinned branches

Each part is pinned to the branch you chose. A combined preview does not follow every branch of a repository: it follows only the pinned branch of each part. When any pinned branch gets a new commit, the preview rebuilds with all parts at their newest commits (unless auto-rebuild is paused).

To change parts or branches, open the **Parts** tab, edit them and press **Save parts**. Saving checks every branch on GitHub, then rebuilds the preview (or waits for you to press **Rebuild** if auto-rebuild is paused).

To get new commits quickly, add the project webhook on the repository of each part (**Settings** tab, **GitHub webhook**). Without it the worker polls GitHub every few minutes.

### Pull latest & rebuild for combined previews

**Rebuild** builds the parts at the commits already recorded. **Pull latest & rebuild** first fetches the newest commit of every part from GitHub with the saved Git credentials, then always rebuilds, even if nothing moved. Use it when you have just pushed to one of the parts.

### Blocked checks and Build anyway

If a check fails, for example a part's branch does not exist, a part needs Enterprise-only modules on a Community preview, or Enterprise is not set up for the version, the **Preview** tab shows **Blocked:** with the reasons and two buttons:

- **Check again**: runs the check again after you fixed the cause (for example pushed the missing branch or changed the part).
- **Build anyway**: builds without a passing check. Useful when you know better than the check, but the build will likely fail if something really is missing.

### Settings

The same fields as when creating, plus **Module set** (wins over the modules list). Changing the version, edition, modules or demo data rebuilds on a fresh database. The **Module tests** and **Preview access & GitHub** boxes work as for a project. To delete, type the slug under **Delete combined preview** and press **Delete**: this removes its preview, builds, database, filestore and logs, and leaves the registered projects alone.

<a id="try-odoo"></a>

## Try Odoo

**Try Odoo** gives you a clean Odoo with no custom code, for example to check how standard Odoo behaves, show a client a stock feature, or compare against your modules.

1. Press **Try Odoo** in the sidebar.
2. Choose:
    - **Odoo version**: each version says "Community or Enterprise" or "Community only" (when no Enterprise source is set up for it).
    - **Edition**: **Community** (open-source core) or **Enterprise** (+ Enterprise addons). Enterprise is greyed out when the version has no Enterprise source.
    - **Demo data**: **Without** (empty database) or **With demo** (sample customers, products and so on).
    - **Apps to install**: tick apps such as CRM, Sales, Inventory or Accounting. Apps marked EE need Enterprise. None ticked installs just the base; you can install apps inside Odoo later.
    - **Other modules**: technical names, comma-separated, for example `l10n_zm, website_sale`.
    - **Name**: filled in from your choices (for example "Odoo 19 EE + demo"); change it if you like.
    - **Slug**: the address, `<slug>.previewer.iswe.co.zm`. Blank makes it from the name.
3. Press **Create and build**.

A first build of a version takes a minute or two; demo data adds a little. Log in with **admin** / **admin**.

A Try Odoo preview has the same page as a combined preview, without the **Parts** tab, module tests or GitHub options. Its **Settings** tab lets you change the version, edition, demo data and apps (which rebuilds on a fresh database), turn **Previews require a dashboard login** off for a public demo, and delete it under **Delete plain Odoo preview**.

<a id="part-administration"></a>

# Administration

This chapter covers the three setup pages under **Administration** besides System: the Git credentials the Previewer pulls code with, the Odoo versions you can build on, and the people who can sign in. Every signed-in user can change these, so agree changes with the team.

<a id="git-credentials"></a>

## Git credentials

A Git credential is a GitHub account plus an access token. The Previewer uses it to read repositories: to list branches, fetch code for builds, read module manifests and, if you turn it on, post commit statuses. Open it from **Git credentials** in the sidebar.

Tokens are stored encrypted and are never shown again after you save them.

### Which credential pulls what

| What is pulled | Credential used |
| --- | --- |
| A project's repository | The project's **Git credential**, or the default one. |
| A dependency repository | The dependency's **Git credential**, or "Same as project": the project's credential. |
| Odoo Enterprise for a version | The credential set for that version on **Odoo versions**, or the default one. |
| A part of a combined preview | The credential chosen for that part, or the default one. |

So most projects need nothing set: they use the default. Pick another credential only for a repository the default account cannot read, or for the Enterprise repository (for example `odoo/enterprise`, which needs an Odoo partner account).

### The list

Each credential shows its name, "default" if it is the default, the GitHub username, the **Last test** result ("✓ authenticated as ..." or the error) and what it is **Used by** (projects, dependencies, Enterprise sources). The actions:

- **Test**: checks the token with GitHub. It shows which account the token belongs to, how many API requests are left this hour and, for a classic token, its scopes. Type a repository in the box next to it (for example `odoo/enterprise`) to also check the token can read that repository.
- **Edit**: change the name, username or token.
- **Make default**: projects, dependencies and Enterprise sources set to Default use it from the next build.
- **Delete**: not offered for the default credential. A credential still chosen by a project, dependency or Enterprise source cannot be deleted; switch those first.

If there are no credentials, only public repositories can be pulled. The first credential you add becomes the default.

### Adding a credential

Press **Add credential**:

| Field | What to enter |
| --- | --- |
| **Name** | For example `Odoo partner account`. Must be unique. |
| **GitHub username** | Shown in the dashboard and compared with the token's owner when you press **Test**. |
| **Token** | A GitHub personal access token (`github_pat_…` or `ghp_…`). When editing, leave it blank to keep the stored one. |

Press **Save**, then **Test**.

### Token scopes

Give the token read-only access to just the repositories it must pull:

- **Fine-grained token** (recommended): repository access to the repositories needed, with permissions **Contents** (read) and **Metadata** (read). Add **Commit statuses** (read and write) if a project uses **Post build results to GitHub**.
- **Classic token**: the `repo` scope for private repositories (it includes `repo:status` for commit statuses).

A fine-grained token can only reach repositories of the owner it was made for. For repositories of the `ISWE-Solutions` organisation, create it with that organisation as the resource owner (an organisation owner may need to approve it).

When a build or sync fails with an access error, the message names the credential it used ("using ...; check it on the Git credentials page"). Press **Test** on that credential with the repository filled in to see why.

<a id="odoo-versions"></a>

## Odoo versions

**Odoo versions** lists the Odoo versions you can build on. Each version has two rows.

### Version, image and demo flags

| Field | What it does |
| --- | --- |
| **Docker image** | The Odoo image builds use, for example `odoo:19`. |
| **Demo on** / **Demo off** | The flags passed to `odoo -i` to load or skip demo data. Odoo 19 and later need `--with-demo` under Demo on; Odoo 18 and older need `--without-demo=all` under Demo off. The page refuses the wrong style, because it would silently break the demo choice of every build. |
| **enabled** | Only enabled versions appear in the version lists. |

Press **Save** on the row. **Pull image** downloads the Docker image in the background; do this once before the first build of a new version. **Delete** removes a version, but only when no project and no branch uses it; earlier builds stay in the history.

To add a version, fill in **Version** (for example `20.0`), **Docker image** (for example `odoo:20`), optionally **Demo on** and **Demo off** (blank picks the right style for the version), and press **Add version**. Then press **Pull image**.

### Enterprise source

The second row of each version says where Enterprise projects get the Odoo Enterprise addons for that version, and which Git credential pulls them:

- **Repository**: blank uses the server's default Enterprise repository (shown on the page).
- **Branch**: blank uses the branch named after the version (for example `19.0`).
- **Credential**: the default one, or another; **+ Add credential** opens the form.

So, for example, 19.0 can come from one repository with one account while 18.0 comes from another. Press **Save**; the page then checks the source and tells you whether it is readable. **Check** tests what is typed in the row without saving. The result shows under the row: "✓ owner/repository @ branch · credential", or the reason it failed. Disabled versions are not checked.

If a version has no working Enterprise source, Enterprise projects on that version fail, and **Try Odoo** offers only Community for it.

<a id="users"></a>

## Users

**Users** lists everyone who can sign in, with **Search email or name**. There are no roles: every active user can do everything.

### Adding a user

Under **Add a user**, enter an **Email or username**, an optional **Name** and a **Password** (at least 8 characters), then press **Add user**. A username (3 or more lowercase letters, digits, `.`, `_` or `-`) suits a shared or service login that has no mailbox. No email is sent: share the password with the person securely. They can then sign in with that email or username and the password.

You do not need to add people who sign in with Microsoft or GitHub. Their account is created the first time they sign in, matched by email address. Such accounts have no password, so they can only sign in with Microsoft or GitHub unless you set one.

### Resetting a password

Type a new password (at least 8 characters) in the user's row and press **Save**.

### Deactivating a user

Untick **active** in the user's row and press **Save**. The person can no longer sign in by any method, and their preview pass stops working. Tick **active** again to restore access. Accounts are deactivated, not deleted, so history stays intact.

You cannot deactivate yourself, so there is always at least one person who can sign in.

<a id="part-system"></a>

# System

The **System** page shows the health of the server and lets you tune how the Previewer behaves: limits, sleep and cleanup, alerts, sign-in and mail. Every signed-in user can change these settings, and most changes apply at once, so check with the team before changing limits.

<a id="status-cards"></a>

## Status cards

Four cards at the top give a quick view of the server.

| Card | What it shows |
| --- | --- |
| **Worker** | **Running** with the age of its last heartbeat and whether Docker is reachable, or **Not responding**. The worker is the background process that builds, starts, stops and cleans up. If it is not responding, nothing gets built: see [Running the server](#when-something-breaks). |
| **Disk (data folder)** | How full the disk holding the previews' data is, and how many GB are free. Below it, a **Docker** line shows the GB used by images (and how much of that no container uses), build cache and volumes, refreshed every 10 minutes. |
| **Server** | The CPU cores and memory Docker can use, and how much memory the previews use right now. |
| **Previews** | How many previews are running of how many are allowed, and how many are sleeping, stopped, and how many failed builds are kept. |

### The running limit

Only a limited number of previews can run at once, because each one holds memory. The limit is the **Previews running at once** setting, but capped to what really fits in the server's memory (memory per preview, builds at the same time, the memory kept for the system, and the overcommit setting). When the cap is lower than the setting, the **Previews** card says so, for example "Setting is 25; only 12 fit in this server's memory".

When a preview needs to start and the limit is reached, the preview idle the longest is put to sleep. A visit wakes it again.

### Disk warning

When the disk is fuller than **Warn when the disk is this full (%)**, a red banner shows here and on the Board. Below **Pause new builds below this much free disk (GB)**, new builds wait in the queue instead of failing half-way. Free space by deleting old previews or failed builds, or ask whoever looks after the server for a bigger disk.

<a id="previews"></a>

## Previews

Each running preview with its build number (linked to the build page), its name, and the memory and CPU it uses right now. The worker reports these figures every minute; an empty list right after a restart just means it has not reported yet. Use it to spot a preview that uses far more memory than the others.

<a id="build-queue"></a>

## Build queue

The jobs waiting for the worker: builds, but also syncs (listing branches), starts, stops, wakes, deletes and image pulls. Each shows its number, type (linked to the build where there is one), status and how long it has waited. "Nothing waiting." is the normal state.

If jobs wait for a long time, check the **Worker** card, the disk warning, and **Builds at the same time**.

<a id="scheduled-tasks"></a>

## Scheduled tasks

The worker runs housekeeping on its own. Each task shows when it last ran and its result (✓ or ✗ with a message). A ✗ puts a count on the tab.

| Task | How often | What it does |
| --- | --- | --- |
| `poll` | Every **Poll GitHub every (minutes)** | Lists every project's branches on GitHub and records new commits: the safety net for missed webhooks. |
| `visits` | 30 seconds | Records when each preview was last visited. |
| `sleep_idle` | 1 minute | Puts idle previews to sleep and keeps the running limit. |
| `disk_guard` | 30 seconds | Holds new builds while free disk is low. |
| `stats` | 1 minute | Measures memory and CPU per preview. |
| `cleanup_deleted` | Hourly | Removes branches deleted on GitHub after the grace period. |
| `cleanup_stale` | Daily | Stops stale branches and later deletes their builds. Starred branches are never stale. |
| `cleanup_builds` | Hourly | Removes leftovers of replaced builds and old failed builds with their logs. |
| `cleanup_jobs` | Daily | Deletes finished jobs older than 30 days. Polling GitHub adds hundreds of small jobs a day, so without this the jobs list and the nightly backup keep growing. |
| `prune_enterprise` | Daily | Removes unused Enterprise copies and leftover files. |
| `prune_images` | Every **Prune unused build images every (days)** | Removes Docker images this system built that nothing uses, including the old untagged copies of the Previewer's own image that each update leaves behind. |
| `prune_db_templates` | Every 6 hours | Removes base databases not used for a while. |
| `backup` | Daily | Saves a backup of the Previewer's own database. |

<a id="base-databases"></a>

## Base databases

Installing Odoo and Enterprise from scratch takes minutes. So the first build of each Odoo version, edition and demo choice prepares a ready-made base database, and later builds copy it and install only the project's modules. That makes builds much faster.

The table lists each base database: **Odoo** version, **Edition**, **Demo**, **Status** (building, ready or failed; hover a failed one for the error), **Last used** and its key. "None yet" means no build has needed one. They are rebuilt when they get old and pruned when unused. You can turn the feature off with **Use ready-made base databases** under Settings, for example to rule it out while chasing a strange build failure.

<a id="settings"></a>

## Settings

Change the values and press **Save settings**. They apply on the worker's next check; **Builds at the same time** applies after the worker restarts. Every field is required. If the limits would not fit in the server's memory, the page refuses them and explains how many previews fit.

### Limits

| Setting | What it does |
| --- | --- |
| **Previews running at once** | The most previews that run together. When exceeded, the longest-idle preview is put to sleep. Capped to what fits in the Docker host's memory. Default 25. |
| **Builds at the same time** | How many builds run in parallel. More is faster when many branches change, but each build needs memory. Applies after the worker restarts. Default 3. |
| **Memory per preview** | The memory limit of each preview, for example `1536m` or `2g`. Default `1536m`. |
| **CPU cores per preview** | The CPU share of each preview, for example `1` or `0.5`. Default 1. |
| **Memory per build** | The memory limit while installing. Installing Enterprise with demo data needs more. Default `2g`. |
| **Memory overcommit** | Between 1 and 4. 1 means previews and builds may never use more than the host has. 2 bets they stay at half their limit: more previews fit, but a busy host may kill containers. Default 1. |

### Builds

| Setting | What it does |
| --- | --- |
| **Build time limit (minutes)** | A build that takes longer is stopped and marked failed (diagnosed as a timeout). Default 20. |
| **Start-up check time limit (seconds)** | How long a new preview may take to answer before the build fails. Default 120. |
| **Poll GitHub every (minutes)** | How often the worker checks GitHub for new commits, as a fallback for webhooks. 0 turns polling off. Default 5. |
| **Use ready-made base databases** | Builds copy a prepared database instead of installing Odoo from scratch (see Base databases). On by default. |

### Sleep & cleanup

| Setting | What it does |
| --- | --- |
| **Sleep previews idle for (hours)** | A running preview with no visits for this long goes to sleep. 0 turns sleeping off. Default 3. |
| **Stop branches with no commits for (days)** | A branch with no new commits and no visits for this long is stopped as stale. Default 30. |
| **Delete stale branches after (days)** | A stale branch still untouched after this long has its builds deleted and is unselected. Default 60. |
| **Keep deleted branches for (hours)** | How long the preview of a branch deleted on GitHub is kept before everything is removed. Default 24. |
| **Keep failed build logs for (days)** | Failed builds and their logs older than this are removed. Default 14. |
| **Prune unused build images every (days)** | How often unused Docker images built by the Previewer are removed. Default 7. |
| **Keep app database backups for (days)** | How many days of daily backups are kept. Default 14. |
| **Warn when the disk is this full (%)** | Shows the disk warning banner above this level (1 to 100). Default 80. |
| **Pause new builds below this much free disk (GB)** | New builds wait while free disk is below this. Default 5. |

<a id="alerts"></a>

## Alerts

Alerts tell the team about builds without anyone watching the Board. Every channel you set up gets every alert. A save applies at once, with no restart.

### Which events send an alert

- A build fails.
- A failed branch is fixed: its next build runs again.
- Module tests start failing on a branch.
- Module tests pass again after failing.

Each alert names the project, branch and build, with a link to it. A successful build of a branch that was already fine sends nothing, so alerts stay rare and worth reading.

### Channels

Each channel has a card. Paste the URL and press **Save**; the card then shows **On** and "Saved (encrypted)". URLs are stored encrypted and never shown again; leave the field blank to keep the saved URL. To stop a channel, tick **Turn off and remove the saved URL** and press **Save**.

| Channel | Where to get the URL |
| --- | --- |
| **Slack** | Slack → Apps → Incoming Webhooks → Add to a channel; copy the Webhook URL (`https://hooks.slack.com/…`). |
| **Microsoft Teams** | In the channel: ⋯ → Workflows → "Post to a channel when a webhook request is received"; copy the URL it shows at the end. |
| **Discord** | Channel settings → Integrations → Webhooks → New Webhook → Copy Webhook URL (`https://discord.com/api/webhooks/…`). |
| **Google Chat** | In the space: Apps & integrations → Webhooks → Add webhook; copy its URL (`https://chat.googleapis.com/…`). |
| **Other (JSON webhook)** | Any service that accepts a JSON POST, such as Mattermost, Rocket.Chat, n8n, Zapier or your own. It receives the fields event, title, detail, url, project, branch and build_id. |

### Email

The **Email** card sends alerts by email. Enter the addresses in **Send alerts to**, separated by commas, and press **Save**. Blank turns email alerts off. Email needs the mail server set up on the **Mail** tab; until then the card says what is missing, with a link.

### Send test

Once a channel is saved, **Send test** sends a test alert to that channel only and shows whether it arrived or the error (for example "The webhook answered 404"). A broken channel never stops the others from getting their alerts.

<a id="sign-in-sign-in-with-microsoft-and-github"></a>

## Sign-in (sign in with Microsoft and GitHub)

The **Sign-in** tab lets people sign in with their Microsoft or GitHub account instead of a password. Each provider has a card showing **Ready** or **Not set up** (with "Still needed: ..."), the address to register with the provider, and the fields. A save applies at once, with no restart.

A blank field uses the value from the server's `.env` file, marked "· from server .env" (or "· default"). Client secrets are stored encrypted and never shown again; leave the secret blank to keep the current one, or tick **Remove the saved secret** to clear it.

### Microsoft

Anyone in the company's Microsoft Entra tenant can sign in.

1. In the Entra admin center, go to App registrations → New registration.
2. Supported account types: this organisational directory only (single tenant).
3. Redirect URI: platform Web, the **Redirect URI** shown on the card. On the live server it is `https://previewer.iswe.co.zm/auth/microsoft/callback`. Copy it exactly; Microsoft refuses any other address.
4. Certificates & secrets → New client secret. Copy its Value (not its ID).
5. On the card, fill in **Tenant ID** (the Directory (tenant) ID, a GUID, not a domain), **Client ID** (the Application (client) ID, a GUID) and **Client secret** (the secret's Value). Both IDs are on the app registration's Overview page.
6. Press **Save Microsoft**.

The default delegated permissions (`openid`, `email`, `profile`) are enough. Client secrets expire; when sign-in stops working, create a new secret and save it here.

### GitHub

Only active members of the organisation on the card can sign in, with their primary verified email address.

1. On GitHub, open the organisation → Settings → Developer settings → OAuth Apps → New OAuth App.
2. Homepage URL: `https://previewer.iswe.co.zm`. Authorization callback URL: the **Authorization callback URL** shown on the card, `https://previewer.iswe.co.zm/auth/github/callback` on the live server.
3. Register the app, then Generate a new client secret.
4. On the card, fill in **Client ID**, **Client secret** and **Organisation** (blank uses the server value, by default `ISWE-Solutions`).
5. Press **Save GitHub**.

This OAuth app is only for signing in. It has nothing to do with the Git credentials used to pull code.

<a id="mail"></a>

## Mail

The **Mail** tab sets the mail server (SMTP) the Previewer sends email alerts through. The card shows **Set up** or **Not set up** with "Still needed: ...". A save applies at once, with no restart.

| Field | What to enter |
| --- | --- |
| **SMTP server** | The host name only, for example `smtp.office365.com` (Microsoft 365) or `smtp.gmail.com` (Gmail / Google Workspace). No `https://`, no port. |
| **Port** | 587 with STARTTLS, 465 with SSL/TLS, 25 for an internal relay. |
| **Security** | **STARTTLS (usually port 587)**, **SSL/TLS (usually port 465)** or **None (internal relay, usually port 25)**. |
| **Username** | Usually the full mailbox address. Blank for a relay that needs no login. |
| **Password** | The mailbox password, or an app password when the mailbox uses multi-factor sign-in. Stored encrypted and never shown again; blank keeps the saved one. Tick **Remove the saved password** to clear it. |
| **From address** | Who alerts come from, for example `Previewer <previewer@iswe.co.zm>`. The account above must be allowed to send as it. |

Press **Save mail settings**.

### Microsoft 365 notes

1. Server `smtp.office365.com`, port 587, STARTTLS.
2. Username and From: the mailbox address, for example `previewer@iswe.co.zm`.
3. In the Microsoft 365 admin center → Users → the mailbox → Mail → Manage email apps, tick **Authenticated SMTP**.
4. If sign-in is refused because security defaults are on, ask the Microsoft 365 admin for an app password or an SMTP relay.

### Send test email

Under **Send a test email**, enter an address in **Send to** and press **Send test email**. It sends one message with the saved settings, so save first. The result shows below: success, or a plain explanation of what went wrong (wrong password, server unreachable and so on).

<a id="ai-assistant"></a>

## AI assistant

The **AI assistant** tab switches on a small AI model that runs on the Previewer's own server and explains failed builds. Nothing leaves the server: the model reads the build's diagnosis and the end of its log, and answers on the build page.

1. Tick **Switch on the AI assistant** and press **Save**. Failed builds now show **Explain this failure** at the bottom of their **Why it failed** tab ([Explain this failure](#explain-this-failure)).
2. Under **Status**, **Ollama** should say **Reachable** (Ollama is the program that runs the model). If the model is **not downloaded**, press **Download model**: about 1 GB, a few minutes. A progress bar shows how far it is, and you can leave the page.
3. Press **Try it**: the model answers a one-line question. The first answer after a while takes longer, because the model has to load.

| Field | What it does |
| --- | --- |
| **Model** | Which model to use. `qwen2.5-coder:1.5b` (about 1 GB) suits this server. `qwen2.5-coder:3b` (about 2 GB) gives better answers but needs more memory and is slower. After changing it, press **Download model** again. |
| **Memory to keep free for the model** | While the assistant is on, this much memory is set aside when the Previewer works out how many previews can run at once, so loading the model never squeezes previews. The tab shows how many previews fit with the assistant off and on. Use 1536m for a 1.5b model, 2560m for a 3b one. |
| **Ollama address** | Where the model server listens: `http://ollama:11434`, the `ollama` service next to the Previewer. Change it only to use another Ollama server. |

How it behaves:

- The model is loaded when someone asks a question and freed after five idle minutes; **In memory now** shows whether it is loaded.
- One question at a time. A second person asking at the same moment is told to try again in a minute.
- An answer takes about 30–60 seconds on this server.
- Answers are suggestions from a small model and can be wrong. The build page says so under each answer.

To switch the assistant off, untick **Switch on the AI assistant** and **Save**: the button disappears and the memory goes back to previews. The downloaded model stays on disk for next time.

<a id="recent-jobs"></a>

## Recent jobs

Every job the worker has run recently, newest first: its number, type (build, start, stop, wake, delete, sync or pull), status (queued, running, done, failed or cancelled), when it was created and any error. Filter by type and status with the two lists. A failed `sync` job usually means a Git credential cannot read a repository; the error says which.

<a id="part-server"></a>

# Running the server

This chapter is for whoever looks after the Previewer server: where it runs, how to update it, how HTTPS works, backups, and where to look when something breaks. You need SSH access to the server for most of it. No passwords, tokens or keys are written here; they live in the server's `.env` file and with the server admins.

<a id="where-it-runs"></a>

## Where it runs

| What | Where |
| --- | --- |
| Server | VM 132 (`ubuntu-previewer`) on the Proxmox host pve01. SSH on port 22105 of `pve01.iswe.co.zm`, with your SSH key and sudo. |
| Code | `/opt/previewer`. It is not a git checkout: the file `REVISION` holds the commit that is running. |
| Settings and secrets | `/opt/previewer/.env`. Never copy it anywhere or paste it into chats. |
| Data | `/srv/previewer`: Git mirrors, exported build code, Odoo filestores, logs and backups. |
| Databases | Postgres in Docker. The Previewer's own database and one database per preview. |
| HTTPS | Ends at a proxy on pve01, which forwards plain HTTP to the VM (see below). |

The stack is Docker Compose with these services: `traefik` (routes the dashboard and every preview address), `app` (the dashboard), `worker` (builds and runs previews), `postgres` and `socket-proxy` (gives the worker limited access to Docker). Each preview is its own container next to them.

On the server, always run Compose from `/opt/previewer` with only the main file:

```bash
cd /opt/previewer
sudo docker compose -f docker-compose.yml ps
```

Never let `docker-compose.override.yml` exist on the server: it is the developers' local override and Compose would load it automatically. The update script deletes it every time.

<a id="updating"></a>

## Updating

Updates come from the `odoo` branch of the `ISWE-Solutions/iswe_runbot` repository on GitHub. Developers push there; you run the update script on the server.

```bash
sudo /opt/previewer/scripts/update.sh
```

What it does:

1. Reads the target commit from GitHub and prints the running and target commits.
2. Stops with "Already up to date." if they are the same.
3. Stops if a build is running, because restarting the worker would fail that build. Wait and run it again.
4. Downloads the commit and replaces the code, keeping `.env`, `REVISION`, the logs and the data folder.
5. Rebuilds the images and restarts the stack. The database migrations run when the app starts.
6. Waits until the app reports healthy, writes the new commit to `REVISION`, and prints the command to roll back.

### Options

| Command | Effect |
| --- | --- |
| `update.sh` | The latest commit of the `odoo` branch. |
| `update.sh <ref>` | Another branch, a tag or a commit. This is also how you roll back. |
| `update.sh --force` | Runs even when already up to date or while a build is running (that build fails). Combine with a ref if needed. |
| `update.sh --help` | Shows the usage. |

If the repository is private, the script needs `GITHUB_TOKEN` (read access) in `.env`.

### Logs and long runs

Every run is appended to `/opt/previewer/update.log`. SSH to pve01 sometimes stalls for minutes, so start updates in the background and watch the log:

```bash
sudo nohup /opt/previewer/scripts/update.sh > /dev/null 2>&1 &
tail -f /opt/previewer/update.log
```

### Rolling back

At the end of a successful update the script prints "Roll back with: ..." with the previous commit. If the app does not become healthy, the script stops, leaves `REVISION` unchanged, and prints both the command for the app's logs and the rollback command. To roll back, run the script with the previous commit:

```bash
sudo /opt/previewer/scripts/update.sh <previous commit>
```

Roll back soon after a bad update. Migrations only move the database forward, so older code may not work with a database a newer version has changed; if in doubt, ask the developers.

<a id="the-front-proxy-and-https"></a>

## The front proxy and HTTPS

HTTPS for the Previewer ends at nginx in the proxy container on pve01 (CT 100, 192.168.11.101). It forwards plain HTTP to the VM's port 80, keeping the `Host` header, where Traefik sends each address to the dashboard or the right preview. Reach the proxy with `ssh pve01`, then `sudo pct exec 100 -- <command>`.

| Address | nginx site on CT 100 | Certificate |
| --- | --- | --- |
| `previewer.iswe.co.zm` (dashboard) | `previewer.iswe.co.zm` | `previewer.iswe.co.zm`, renews by itself |
| `*.previewer.iswe.co.zm` (previews) | `previewer-wildcard.iswe.co.zm` | `previewer-wildcard`, a wildcard certificate, **renewed by hand** |

DNS is at SiteGround: the `previewer` and `*.previewer` A records point to pve01's public address.

Because the proxy handles HTTPS, the VM's `.env` has `TLS_ENABLED=false` and `PUBLIC_HTTPS=true` (so links, sign-in callbacks and cookies use `https://`), and `TRUSTED_PROXY_IPS=192.168.11.101/32`. That last one lets Traefik trust the proxy's "this was HTTPS" header and pass it on to the previews. Without it, Odoo previews build `http://` links and some pages break.

### Renewing the wildcard certificate

A wildcard certificate can only be proven through DNS, and SiteGround has no API, so each renewal needs a new TXT record set by hand. The certificate lasts 90 days; renew it every 60 or so. Check the expiry date with step 4.

1. Start the renewal. It waits up to an hour for the DNS record and prints the value to set:

```bash
ssh pve01 'sudo pct exec 100 -- sh -c "PREVIEWER_ACME_WAIT=3600 setsid nohup certbot renew --cert-name previewer-wildcard --force-renewal > /root/previewer-wildcard-certbot.log 2>&1 < /dev/null & sleep 20; cat /root/previewer-wildcard-txt.txt"'
```

2. At SiteGround, set the TXT record `_acme-challenge.previewer` to the printed value, replacing the old value.
3. Within a few minutes certbot finishes and reloads nginx.
4. Check the new expiry date:

```bash
ssh pve01 'sudo pct exec 100 -- certbot certificates --cert-name previewer-wildcard'
```

The proxy's automatic renewal also tries this certificate, but gives up after 60 seconds so it never holds up the other sites. So the by-hand renewal is always needed. If it lapses, the dashboard keeps working but every preview shows a certificate error.

<a id="keeping-disk-and-memory-in-check"></a>

## Keeping disk and memory in check

Docker keeps everything until something removes it, so the Previewer and the server clean up after themselves:

| What would grow | What keeps it in check |
| --- | --- |
| Old builds, logs, Enterprise checkouts, base databases | The scheduled tasks on **System > Scheduled tasks** |
| Images the Previewer builds (Odoo with Python packages) | `prune_images`, every **Prune unused build images every (days)** |
| The old copy of the Previewer's own image after each update, unused build cache | `update.sh` prunes untagged images and build cache unused for 7 days after a healthy update (never volumes, never images in use) |
| Docker's own log of each container | At most 10 MB × 3 files per container (set on the containers and in `/etc/docker/daemon.json`) |
| Traefik's access log | Emptied once it passes 50 MB, right after the visits are read |
| Finished jobs | `cleanup_jobs` deletes them after 30 days |
| The system journal | Capped at 500 MB (`/etc/systemd/journald.conf.d/size.conf`) |

The VM also has a 2 GB swap file (`/swapfile`, used only under real memory pressure), so a memory spike slows the server down instead of killing a process. Docker runs with `live-restore`, so restarting Docker does not restart the containers.

The **Disk** card on **System** shows how full the disk is, with a **Docker** line for images, build cache and volumes. New builds pause by themselves when free space drops below **Pause new builds below this much free disk (GB)**.

<a id="backups"></a>

## Backups

The worker backs up the Previewer's own database every day to `/srv/previewer/backups/previewer-YYYY-MM-DD.sql.gz`, and keeps them for the days set in **Keep app database backups for (days)** on **System > Settings** (14 by default). The **Scheduled tasks** tab shows whether the last `backup` run worked.

That database holds everything you set up: projects, branches, credentials (encrypted), settings and users. Preview databases are not backed up: they are disposable and any preview can be rebuilt.

Backups on the same disk do not survive losing the VM, so copy them off the server regularly. The encrypted values in a backup can only be read with the `ENCRYPTION_KEY` from `.env`, so keep a safe copy of `.env` with the server admins too.

To take a backup by hand, for example before a risky update:

```bash
cd /opt/previewer
sudo docker compose -f docker-compose.yml exec -T postgres pg_dump -U previewer previewer | gzip > /srv/previewer/backups/manual-$(date +%F).sql.gz
```

<a id="health-check"></a>

## Health check

`https://previewer.iswe.co.zm/health` answers without signing in. It returns JSON with:

- `db`: whether the app can reach its database;
- `queue`: the number of jobs per status;
- `worker`: whether the worker's heartbeat is fresh (under 60 seconds old), whether Docker is reachable, and how many jobs are running.

It answers 200 when the database is fine and 503 when not. A 200 with `"worker": {"ok": false}` means the dashboard works but nothing is being built. Use it for uptime monitoring. On the VM itself:

```bash
curl -s -H 'Host: previewer.iswe.co.zm' http://localhost/health
```

<a id="logs"></a>

## Logs

| What | Where |
| --- | --- |
| Dashboard | `sudo docker compose -f docker-compose.yml logs -f app` |
| Worker (builds, scheduled tasks, alerts) | `sudo docker compose -f docker-compose.yml logs -f worker` |
| Traefik (routing) | `sudo docker compose -f docker-compose.yml logs -f traefik` |
| One build's log (also on its build page) | `/srv/previewer/logs/<build id>.log` |
| Preview visits | `/srv/previewer/logs/traefik/` |
| Updates | `/opt/previewer/update.log` |

Run the `docker compose` commands from `/opt/previewer`. Add `--tail 200` to see only the last lines.

<a id="when-something-breaks"></a>

## When something breaks

| Symptom | Where to look |
| --- | --- |
| The dashboard does not load | `/health`; `docker compose ps` (is `app` healthy?); the app logs. If only HTTPS fails, the proxy on pve01. |
| Nothing builds; jobs pile up in **Build queue** | The **Worker** card on System. If it is not responding: `sudo docker compose -f docker-compose.yml restart worker`, then the worker logs. Also check the disk warning. |
| Builds stay queued with a disk warning | Free disk is below the pause level. Delete old previews and failed builds; scheduled pruning also frees space. |
| Every build of a project fails at the start | The project's Git credential: **Recent jobs** (failed `sync`) and **Test** on **Git credentials**. |
| Enterprise builds fail | The Enterprise source and its credential on **Odoo versions**: press **Check**. |
| Previews show a certificate error | The wildcard certificate expired: renew it as above. |
| Previews open on `http://` links or redirect loops | `TRUSTED_PROXY_IPS` and `PUBLIC_HTTPS` in `.env`. Previews started before a fix keep their old settings until rebuilt. |
| A preview address shows "No preview at ..." | No branch uses that address; it was renamed or deleted. |
| Microsoft or GitHub sign-in fails | **System > Sign-in**: the status, the callback URL registered with the provider, and whether the client secret has expired. |
| No alert emails | **System > Mail** and **Send test email**; **System > Alerts** and **Send test**. The worker logs say why a channel was not sent. |
| Builds get killed or fail with memory errors | The **Previews** tab and the **Server** card; lower **Previews running at once** or **Memory overcommit**, or raise **Memory per build**. |

After the stack has been restarted by hand, check `/health` and the **System** page before telling the team it is fixed.
