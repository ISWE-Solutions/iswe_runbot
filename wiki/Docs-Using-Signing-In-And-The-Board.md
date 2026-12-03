<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Signing in, the Board and previews

How to get in, how to read the Board (the home page), and how preview
addresses, friendly links and the two logins of a preview work.

## Signing in

Open <https://previewer.iswe.co.zm>. The sign-in page offers, from top to
bottom:

1. **Sign in with Microsoft**: anyone in ISWE's Microsoft 365 (Entra ID)
   tenant.
2. **Sign in with GitHub**: only **active members** of the GitHub organisation
   set on **System → Sign-in** (normally `ISWE-Solutions`). GitHub supplies
   your primary verified email address.
3. A divider, "or sign in with email and password".
4. **Email or username** and **Password**, then **Sign in**: for accounts
   created on the **Users** page.

The first time you sign in with Microsoft or GitHub, the Previewer creates
your account, matched by email address (case does not matter). If an account
with that email already exists, you get that account. Accounts created this
way have no password, so they can only use Microsoft or GitHub unless someone
sets a password on **Users**.

A greyed-out Microsoft or GitHub button (tooltip "Not set up yet") means that
provider is not configured; a line under the buttons says which. Use another
way in, or ask an admin to set it up on
[System → Sign-in](Docs-Administration-Sign-In).

| Message | Meaning |
| --- | --- |
| Wrong email, username or password. | Check your details. A deactivated account gets the same message. |
| Your account is disabled. | Someone unticked **active** for you on **Users** (Microsoft or GitHub sign-in). |
| … sign-in expired or was started in another window. | Start the Microsoft or GitHub sign-in again from this window. |
| … is not an active member of ISWE-Solutions. | GitHub sign-in: your GitHub account is not an active member of the organisation. |
| That Microsoft account belongs to another organisation. | Microsoft sign-in: the account is not in ISWE's tenant. |

**Sign out** is at the bottom of the sidebar. It also removes your preview
pass (see below).

> [!NOTE]
> **No roles**
>
> Every active user can do everything: add and delete projects, build,
> delete builds, and change every System setting. Users are only active or
> inactive.

## The sidebar

| Section | Link | Opens |
| --- | --- | --- |
| Workspace | **Board** | All previews at a glance (`/`) |
| Workspace | **Projects** | Repositories and their branches (`/projects`) |
| Workspace | **Combined previews** | The Board, showing only combined and plain previews |
| Workspace | **New combined preview** | Several repositories' branches in one Odoo (`/combos/new`) |
| Workspace | **Try Odoo** | A clean Odoo with no custom code (`/try`) |
| Administration | **Git credentials** | GitHub accounts used to pull code |
| Administration | **Odoo versions** | Versions you can build on, and their Enterprise sources |
| Administration | **Users** | Who can sign in |
| Administration | **System** | Server health, queue, settings, alerts, sign-in, mail |
| Help | **Manual** | The in-app manuals (`/manual`) |
| Session | **Sign out** | Ends your session |

## The Board

The Board (`/`) has one row per **selected** branch, with its most recent
builds as small cards.

**Tabs and filters.** Along the top: **All**, one tab per project, and
**Combined & plain** (only when such previews exist). Under them, **All**,
**★ Main branches** and **Work branches** filter the rows; **Search branches**
finds a branch by branch or project name; **New combined preview** and **Try
Odoo** are shortcuts.

**Counters.** **Queued** (builds waiting), **Building**, **Running** (previews
up) and **Failed** (branches whose latest build failed).

**Rows.** Starred main branches come first, then work branches, most recent
commit first, ten per page (**Previous** / **Next**). If a project has
branches nobody has selected, a note under the list links to them ("choose
branches").

On the left of a row:

| Mark | Meaning |
| --- | --- |
| ☆ / ★ | Click to star or unstar a branch as a main branch. New branches named like `18.0`, `v19`, `main` or `master` start starred. |
| Branch name | Opens the branch page (or the combined preview's page) |
| **Odoo 18.0** · override | The version the branch builds on; "override" means it differs from the project default |
| Lock / globe | Opening the preview needs a Previewer sign-in / public demo, anyone with the link |
| ⏸ stale | Stopped because the branch had no new commits or visits for a long time |
| paused | Auto-rebuild is off: new commits are not built. Click to resume |
| new commit … not built | A newer commit is waiting because auto-rebuild is paused |
| ⚠ host clash | Another branch already uses this preview address |

Row buttons (hover for the tooltip):

| Icon | Tooltip | Does |
| --- | --- | --- |
| GitHub mark | Branch on GitHub | Opens the branch on GitHub |
| Two curved arrows | Rebuild | Builds the commit already on record again |
| Down arrow into a tray | Pull latest & rebuild | Asks GitHub for the newest commit, records it, builds it |
| Power | Wake | Starts a sleeping or stopped preview |

**Build cards.** Up to four per row, newest first (two on small screens):
status icon, age, commit (linked to GitHub), Odoo version and edition, and a
test badge such as "✓ 12" or "✗ 2" when module tests ran. A failed card shows
a one-line reason; an amber border means the tests failed but the preview
runs; "replaced" marks an older build a newer one took over from. Card
buttons: **Open preview (login admin / admin)** (running or sleeping builds
only), the gear (build page) and the bin (delete the build; deleting a
running build stops the preview).

The Board refreshes itself every 5 seconds while something is queued or
building, and every 30 seconds otherwise. When the data disk is fuller than
the warning level, a red banner shows here too.

## Preview addresses

| Kind | Address | Example |
| --- | --- | --- |
| A branch of a project | `<project slug>-<branch slug>.previewer.iswe.co.zm` | `payroll-feature-x.previewer.iswe.co.zm` |
| A combined or Try Odoo preview | `<slug>.previewer.iswe.co.zm` | `hr-suite.previewer.iswe.co.zm` |

Slugs are lowercase; every run of characters outside `a-z0-9` becomes one
`-`. An address label longer than 63 characters (the DNS limit) is cut and
ends with a 6-character code, so it stays unique. Two branches whose
addresses would be the same get a **host clash** warning instead of a
preview; rename one.

## Logging in to a preview

Two different logins are involved:

1. **The preview pass.** If the project has **Previews require a dashboard
   login** on (the default; lock icon), the first request to a preview checks
   that you are signed in to the Previewer. If you are not, you go to the
   sign-in page and straight back. You then hold a *preview pass* cookie for
   12 hours. If your account is deactivated, the pass stops working within
   about 30 seconds. Projects with the setting off are public demos (globe
   icon): anyone with the link can open them.
2. **The Odoo login.** Every preview is a fresh Odoo database. Log in to Odoo
   with **admin** / **admin**, as shown next to every **Open** link.

The preview pass is separate from your dashboard session on purpose: code
running inside a preview never sees the dashboard's session cookie, so it can
never act on the dashboard as you.

> [!WARNING]
> **Public demos**
>
> With **Previews require a dashboard login** off, the only protection left
> is Odoo's own login, which is `admin` / `admin` on every preview. Turn it
> off only for a client demo, and back on afterwards.

## Friendly links

A friendly link is on the dashboard address and includes the Odoo version:

- `https://previewer.iswe.co.zm/<version>/<project slug>/<branch>`, for
  example `/18.0/payroll/v18` (the branch can be its name or its slug)
- `https://previewer.iswe.co.zm/<version>/<slug>` for a combined or Try Odoo
  preview

You need to be signed in. If the preview is running, the link redirects to
it. If it is not running, you land on the branch page. If the branch now runs
another Odoo version than the link asks for, a short page says which version
it runs, with the right link. Each branch page and the **Branches** tab show
the branch's friendly link.

## What other addresses show

A preview address that has no running container reaches the dashboard
instead of Odoo:

| You see | Why |
| --- | --- |
| **Waking up…** (reloads every 5 s) | The preview is sleeping; a `wake` job was queued. Usually under a minute. |
| **Sign in and wake it** | The preview was stopped as stale; sign in to the dashboard first. |
| A status page for the branch | No running build: building, failed or stopped. It links to the dashboard. |
| "No preview at …" (404) | No branch uses that address: renamed or deleted. |
