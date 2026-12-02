---
title: Combined previews and Try Odoo
covers: /combos/new, /combos/{pid}, /try
---
Most previews are one branch of one repository. This chapter covers the two other kinds: a combined preview, which installs branches of several repositories together in one Odoo, and Try Odoo, which runs a clean Odoo with no custom code at all.

## What a combined preview is

A combined preview takes several repositories, each at a branch you choose, puts them all on the addons path of one Odoo, and installs their modules together. Each repository is called a **part**.

Use it to answer questions a single-branch preview cannot:

- Does the new payroll feature branch still work with the bank module's feature branch, before either is merged?
- Do the HR, payroll and reporting modules all install together on Odoo 19?

A combined preview has one address, `<slug>.previewer.iswe.co.zm`, and the usual Odoo login `admin` / `admin`. Its friendly link is `/<version>/<slug>`. It uses the registered projects' repositories but never changes those projects.

Combined and Try Odoo previews show on the Board under the **Combined & plain** tab (or **Combined previews** in the sidebar), and on the **Projects** page under **Combined previews** and **Plain Odoo**.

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

## The combined preview page

The page has these tabs: **Preview**, **Builds**, **Install plan**, **Parts**, **Modules** and **Settings**. The header has **Board** and **Refresh parts** (checks the parts' branches for new commits).

### Preview

- **Preview**: **Open** the preview, the Odoo login, the **Friendly link**, the module tests line and, after a failure, a link to **Why it failed**.
- **Parts**: each part's module, repository, branch, and the commit it was **Built at**. "not built" means the part was added after the last build.
- **Actions**: **Rebuild**, **Pull latest & rebuild**, **Stop**, **Pause auto-rebuild** or **Resume auto-rebuild**, **Wake** and **Check** (checks every part's branch without changing anything).

The **Builds** and **Install plan** tabs work like a branch's (see [Branches and builds](/manual?tab=branches-and-builds#the-branch-page)). The **Modules** tab works like a project's: module sets and the available modules of all parts (see [Projects and branches](/manual?tab=projects#modules-to-install)).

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
