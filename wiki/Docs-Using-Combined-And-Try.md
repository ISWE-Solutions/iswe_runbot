<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Combined previews and Try Odoo

Most previews are one branch of one repository. There are two other kinds:
a **combined preview** installs chosen branches of several repositories
together in one Odoo, and **Try Odoo** runs a clean Odoo with no custom code.
Both show on the Board under **Combined & plain** (or **Combined previews** in
the sidebar) and on **Projects** under **Combined previews** and **Plain
Odoo**.

## What a combined preview is

A combined preview takes several repositories, each at a branch you choose
(each one is a **part**), puts them all on the addons path of one Odoo and
installs their modules together. It answers questions a single-branch preview
cannot:

- Does the new payroll feature branch still work with the bank module's
  feature branch, before either is merged?
- Do the HR, payroll and reporting modules all install together on Odoo 19?

It has one address, `<slug>.previewer.iswe.co.zm`, the usual Odoo login
`admin` / `admin`, and the friendly link `/<version>/<slug>`. It reuses the
registered projects' repositories but never changes those projects.

## Creating a combined preview

**New combined preview** (sidebar, Board or Projects). Settings at the top:

| Field | What to enter |
| --- | --- |
| **Name** | For example `HR suite` |
| **Slug** | The address, `<slug>.previewer.iswe.co.zm`. Blank makes it from the name |
| **Odoo version** | The version all parts build on |
| **Edition** | **Community** or **Enterprise**. Community is refused when a part needs Enterprise-only modules |
| **Modules to install** | Blank installs every module of every part |
| **Install demo data** | Load Odoo's demo data |

Then the parts:

1. Two empty parts are ready; **+ Add repository** adds more, **Remove** drops
   one. For each, pick the **Repository**: a registered project (reuses its
   repository URL, module name and Git credential) or **Other repository…**.
2. Press **Load branches**, then type in **Branch** to search the loaded
   branches, or type a branch name.
3. For **Other repository…**, also fill in **Repository URL**, **Module name**
   (only if the repository root is a module) and **Git credential**.
4. Press **Create and build**.

One part also works, for example to try a branch on another Odoo version or
edition than its project uses.

Before building, the Previewer checks on GitHub that every branch exists (and
that Enterprise is available, if chosen), resolves each part's newest commit
and builds. A combined preview's "commit" is one id computed from all its
parts' commits, so it changes whenever any part moves.

## The combined preview page

Tabs: **Preview**, **Builds**, **Install plan**, **Parts**, **Modules** and
**Settings**. The header has **Board** and **Refresh parts** (checks the
parts' branches for new commits).

- **Preview**: **Open**, the Odoo login, the **Friendly link**, the module
  tests line, and after a failure **Why it failed**. **Parts**: each part's
  module, repository, branch and the commit it was **Built at** ("not built"
  means added after the last build). **Actions**: **Rebuild**, **Pull latest &
  rebuild**, **Stop**, **Pause / Resume auto-rebuild**, **Wake** and **Check**.
- **Builds** and **Install plan** work like a branch's; **Modules** like a
  project's (module sets and available modules of all parts).

### Parts are pinned

Each part is pinned to the branch you chose; the combined preview follows only
those branches. When any pinned branch gets a new commit, the preview
rebuilds with **all** parts at their newest commits (unless auto-rebuild is
paused). To change parts or branches, edit them on **Parts** and press **Save
parts**: every branch is checked on GitHub, then the preview rebuilds.

For fast rebuilds, add the combined preview's webhook (its **Settings** tab,
**GitHub webhook**) to the repository of each part. Without it the worker
polls GitHub every few minutes.

**Rebuild** builds the parts at the commits already recorded; **Pull latest &
rebuild** first fetches the newest commit of every part with the saved
credentials, then always rebuilds.

### Blocked checks and Build anyway

If a check fails (a part's branch does not exist, a part needs Enterprise-only
modules on a Community preview, Enterprise is not set up for the version),
**Preview** shows **Blocked:** with the reasons and two buttons: **Check
again** after fixing the cause, or **Build anyway** to build without a
passing check.

### Settings and deleting

The creation fields, plus **Module set** (wins over the modules list).
Changing the version, edition, modules or demo data rebuilds on a fresh
database. The **Module tests** and **Preview access & GitHub** boxes work as
for a project. To delete, type the slug under **Delete combined preview** and
press **Delete**: the preview, builds, database, filestore and logs go; the
registered projects are untouched.

## Try Odoo

A clean Odoo with no custom code: to check how standard Odoo behaves, show a
client a stock feature, or compare against your modules.

1. **Try Odoo** in the sidebar.
2. Choose:
    - **Odoo version**: each says "Community or Enterprise", or "Community
      only" when no readable Enterprise source is set for it.
    - **Edition**: **Community**, or **Enterprise** (greyed out when the
      version has no Enterprise source).
    - **Demo data**: **Without** (empty database) or **With demo**.
    - **Apps to install**: CRM, Sales, Invoicing, Inventory, Purchase,
      Manufacturing, Project, Employees, Time Off, Expenses, Website, Point of
      Sale, and the Enterprise-only (EE) Accounting, Helpdesk, Knowledge,
      Field Service, Planning, Documents, Sign and Payroll. None ticked
      installs just the base.
    - **Other modules**: technical names, for example `l10n_zm, website_sale`.
    - **Name**: filled in from your choices, for example "Odoo 19 EE + demo".
    - **Slug**: the address; blank makes it from the name.
3. **Create and build**. A first build of a version takes a minute or two.
   Log in with `admin` / `admin`.

A Try Odoo preview has the same page as a combined preview, without the
**Parts** tab, module tests or GitHub options. Its **Settings** tab changes the
version, edition, demo data and apps (rebuilding on a fresh database), turns
**Previews require a dashboard login** off for a public demo, and deletes it
under **Delete plain Odoo preview**.
