---
title: The basics
covers: /login, /, /manual
---
This chapter explains what the Previewer is, how to sign in, how to read the Board and how to get your first branch running as a preview. Start here if you are new.

## What the Previewer is

The Previewer turns every branch of a GitHub repository of custom Odoo modules into a running Odoo, each at its own web address. You push a branch, the Previewer builds it, and anyone on the team can open it in a browser and try it. It works much like Odoo's own Runbot, but for ISWE Solutions' modules.

Why it helps:

- Testers can try a feature branch before it is merged, without setting up Odoo on their own machine.
- Developers see at once whether their modules install on a clean database, with the module tests run during the install.
- You can show a client a demo of a branch by sending a link.

Each preview runs in its own container with its own fresh database, so previews never affect each other. The live server is `https://previewer.iswe.co.zm`.

There are no user roles. Every person who can sign in can do everything: add projects, build, delete, and change the system settings. Please take care on the **System** pages.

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

## Friendly links

Instead of the preview address you can use a link on the dashboard address that includes the Odoo version:

- `https://previewer.iswe.co.zm/<version>/<project>/<branch>`, for example `/18.0/payroll/v18`
- `https://previewer.iswe.co.zm/<version>/<slug>` for a combined or Try Odoo preview

If the preview is running, the link takes you straight to it. If it is not running, you land on the branch page. If the branch now runs a different Odoo version than the link asks for, a short page tells you which version it runs, with a link to that preview. The friendly link of each branch is shown on its branch page and on the project's **Branches** tab.

## Your first preview in 5 steps

1. **Add a Git credential.** Open **Git credentials**, press **Add credential**, give it a name, your GitHub username and a read-only token, and **Save**. Press **Test** to check it. The first credential becomes the default. Skip this step if a working default credential is already listed. See [Administration](#part-administration).
2. **Add the project.** Open **Projects** and press **Add project**. Enter a name and the **GitHub repository URL**, press **Test connection**, pick the **Default Odoo version** and **Edition**, and press **Save and continue**. The Previewer starts listing the branches.
3. **Add dependencies (if any).** You land on the **Dependencies** tab. If your modules need modules from other repositories, press **Add dependency** for each one. See [Projects and branches](#dependencies).
4. **Pick branches.** Open the **Branches** tab and switch to **All**. Tick the branches you want and press **Build selected**, or click a branch's **Not selected** switch. The Previewer checks the dependencies on GitHub, then queues the build.
5. **Wait and open it.** Watch the Board or the build's live log. A first build of a version takes a few minutes. When the card turns green (running), press the open icon and log in to Odoo with **admin** / **admin**.

From then on, new commits on that branch rebuild the preview automatically.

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
