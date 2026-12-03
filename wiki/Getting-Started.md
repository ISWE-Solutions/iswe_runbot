<!-- Generated from previewer/manual by `python -m previewer.cli manual-wiki`; edit the manual, not this page. -->
# Getting started

_Your first day with the Previewer, as a short numbered path for each kind of user._

The Previewer turns every branch of a GitHub repository of custom Odoo modules into a running Odoo, each at its own address (`<project>-<branch>.previewer.iswe.co.zm`). ISWE Solutions built it so that developers, testers and admins can try any branch in a browser, without setting up Odoo on their own machine.

Everyone starts with [Your first sign-in](#gs-first-sign-in). Then follow the path for the work you do. Each path is a numbered checklist and ends with the Training manual module to take next.

| You are | Your path |
|---|---|
| Everyone | [Your first sign-in](#gs-first-sign-in) |
| A tester: you try branches and report problems | [Testers: try a branch and report what you find](#gs-tester) |
| A developer: you push branches of Odoo modules | [Developers: get your branch built and read the result](#gs-developer) |
| An admin who sets up projects, credentials and users | [Admins: set up a project](#gs-admin-projects) |
| An admin who looks after Odoo versions and the System page | [Admins: Odoo versions and system settings](#gs-admin-system) |
| The person who looks after the server | [Server: look after the Previewer's VM](#gs-server) |

There are no user roles in the Previewer. Every person who can sign in can do everything: build, delete, add projects and change the system settings. The paths are only a guide to what matters for your work. Many people follow two of them, for example a developer who also sets up projects.

Whenever you want the full detail of a screen, the **User manual** has a section for each one.

<a id="gs-first-sign-in"></a>

## Your first sign-in

Everyone does this first.

1. **Open the Previewer.** Go to `https://previewer.iswe.co.zm`. The sign-in page offers three ways in, from top to bottom:
   - **Sign in with Microsoft**: your ISWE Microsoft 365 account.
   - **Sign in with GitHub**: your GitHub account. You must be an active member of the ISWE-Solutions organisation on GitHub.
   - **Email or username** and **Password**, then **Sign in**: for an account an admin made for you on the **Users** page.

   The first time you sign in with Microsoft or GitHub, your account is created for you, matched by your email address. A greyed-out button means that way in is not set up yet; use another one. More in [Signing in](User-Manual#signing-in).
2. **Look at the Board.** You land on the **Board**, the home page. It has one row per branch that is being built, with its latest builds as small cards on the right. Coloured counters show how many builds are **Queued**, **Building**, **Running** and **Failed**. The Board refreshes itself, so you never need to reload it. See [The Board](User-Manual#the-board).
3. **Learn the sidebar.** On the left, on every page:
   - *Workspace*: **Board**, **Projects** (the repositories and their branches), **Combined previews**, **New combined preview** and **Try Odoo**.
   - *Administration*: **Git credentials**, **Odoo versions**, **Users** and **System**.
   - *Help*: **Manual**.
   - *Session*: **Sign out**.
4. **Find help for the page you are on.** Most pages have a **Help for this page** link at the top. It opens the part of the User manual that explains that page.
5. **Find your way around the manual.** **Manual** in the sidebar opens the library of three books:
   - **User manual**: one section per screen. Look things up here.
   - **Getting started**: this book, a first-day path for each kind of user.
   - **Training manual**: modules with exercises, a capstone and a trainer's guide.

   Each section carries a small label such as **Testers** or **Administrators**. It only tells you who the section is mainly for; nothing is hidden. Use **Search all the manuals** (the box above the books) to find a word in every book.
6. **Take care.** Because everyone can do everything, a click on the wrong page can affect the whole team: deleting a build stops a preview others may be using, and the **System** pages change how the whole server behaves. When in doubt, read first and ask.

Next: the Training manual, [Module 0: the Previewer in one picture](Training-Manual#training-module-0). Then follow your own path below.

<a id="gs-tester"></a>

## Testers: try a branch and report what you find

_For: Testers_

You open previews of branches, check that the feature works, and tell the developer clearly what you found.

1. **Find the branch.** On the **Board**, pick the project's tab at the top, or type in **Search branches** and press **Search**. Starred main branches (such as `18.0` or `main`) come first; **Work branches** shows only feature and fix branches.
2. **Check it is the right build.** On the branch's newest card, read the commit (seven characters, linked to GitHub), the Odoo version and the edition. Ask the developer which commit you should test if you are unsure. A green card means the preview is running.
3. **Open the preview.** Press the arrow-out-of-a-box icon on the card (tooltip **Open preview (login admin / admin)**), or click the branch name and press **Open** on the branch page. Two logins are involved:
   - **The preview pass.** A lock icon on the row means the preview needs a Previewer sign-in. If you are signed in, you go straight through; if not, you sign in and come straight back. The pass lasts 12 hours. A globe icon means a public demo that anyone with the link can open.
   - **The Odoo login.** Every preview is a fresh Odoo database. Log in to Odoo with **admin** / **admin**, as shown next to every **Open** link.
4. **Know what a sleeping preview does.** To save memory, previews nobody has visited for a few hours go to sleep, and only a few previews can run at once on the live server. Opening a sleeping preview shows **Waking up…**; the page reloads every 5 seconds and opens Odoo when it is ready, usually in under a minute. The database is kept while it sleeps, so anything you entered is still there. A branch stopped as "⏸ stale" asks you to **Sign in and wake it**.
5. **Check what matters.**
   - The feature or fix you were asked to test, step by step, as a real user would.
   - The Odoo version and edition the client will use.
   - The **Module tests** line on the branch page: a ✗ badge means some automated tests failed, even if the preview runs.
   - Whether demo data is loaded (sample customers, products) if your test depends on it.

   Name anything you create inside Odoo so it is clearly test data. It all disappears with the next build.
6. **Remember that a new build starts from scratch.** When the developer pushes again, the branch rebuilds and the new preview has a fresh database: your test records are gone. If you need the preview to stay as it is, ask the developer to press **Pause auto-rebuild** on the branch page while you test.
7. **If the build failed, look at why.** A red card shows a one-line reason. Press the gear icon to open the build page. On a failed build, **Why it failed** opens first: each problem it recognised, **Where:** in the code, and a **How to fix:** hint. The **Tests** tab lists failing module tests; **Log** shows the full build log; **Details** has the **Error summary**.
8. **Report it.** Send the developer (in the ticket, pull request or chat):
   - the link to the build page (`https://previewer.iswe.co.zm/builds/<number>`) or the branch's **Friendly link**;
   - the branch, the commit (the seven characters) and the Odoo version;
   - what you did, what you expected and what happened, with a screenshot;
   - for a failed build, the **Why it failed** headline, and the full log from **Download log** if they ask for it.

   With the commit in your report, the developer knows exactly which code you tested, even after newer pushes.

More detail: [Preview addresses](User-Manual#preview-addresses), [The build page](User-Manual#the-build-page) and [Sleep, wake, stop and delete](User-Manual#sleep-wake-stop-and-delete).

Next: the Training manual, [Module 1: testers](Training-Manual#training-tester).

<a id="gs-developer"></a>

## Developers: get your branch built and read the result

_For: Developers_

You push branches, and the Previewer builds each one on a clean Odoo database, runs your module tests and tells you why a build failed.

This diagram shows what happens after you push.

```mermaid
%% title: From a push to a running preview
flowchart TD
    push["You push a commit"] --> learn["The Previewer learns of it: webhook (under a minute) or poll (every few minutes)"]
    learn --> sel{"Branch selected for building?"}
    sel -- "no" --> listed["Listed as Not selected; nothing is built"]
    sel -- "yes" --> auto{"Auto-rebuild on?"}
    auto -- "no" --> rec["Commit recorded: new commit not built"]
    auto -- "yes" --> q["queued"]
    q --> b["building: fetch code, prepare the database, install modules, run tests"]
    b --> ok{"Installed and started?"}
    ok -- "yes" --> run(["running: the new build takes over the address"])
    ok -- "no" --> fail(["failed: Why it failed; the previous preview stays up"])
```

1. **Find your branch.** Open **Projects**, then your project. The **Branches** tab lists the branches on GitHub; switch the view to **All** to see the ones not selected yet. A new branch appears within a minute with a webhook, or within a few minutes by polling. **Sync branches now** lists them at once.
2. **Get it selected.** Only selected branches are built. A new branch whose name matches the project's **Auto-select new branches matching** pattern starts selected and builds at once. Any other branch waits as **Not selected**: click its switch, or press **Select and build** on its branch page. The Previewer first checks on GitHub that every dependency branch exists. If not, the row shows **Blocked:** with the reason; fix it, then press **Check again**.
3. **Watch the build.** The Board counters and the branch's card change as it goes from queued to building to running. Press the gear icon on the card for the build page; **Log** streams the log live, and **Follow output** keeps it scrolled to the end.
4. **Push again, and know which button to press.** With auto-rebuild on, every new commit rebuilds the branch by itself. To build by hand:
   - **Rebuild** builds the commit the Previewer already has on record. It does not ask GitHub.
   - **Pull latest & rebuild** asks GitHub for the newest commit first, then always builds. Use it right after a push, when you want to be sure you get your latest code.

   See [Rebuild vs Pull latest & rebuild](User-Manual#rebuild-vs-pull-latest-rebuild).
5. **Read a failure.** The build page opens on **Why it failed**: each problem has a label (XML, View, Python, Dependency, Memory and so on), the error message, **Where:** with the file and line linked on GitHub, a **How to fix:** hint and **Jump to this line in the log**. The previous preview of the branch stays up while you fix it. If the AI assistant is on, press **Explain this failure** at the bottom for a plain-words explanation and a suggested fix (see [Explain this failure](User-Manual#explain-this-failure)); check it against the log.
6. **Understand module tests.** Each build runs the tests of the project's own modules while installing them. The project's **When tests fail** setting decides what happens: **Keep the preview running and show a warning** (the card gets an amber border and testers can carry on) or **Fail the build**. The build's **Tests** tab shows each **FAIL** or **ERROR** with the file, line and **Traceback**. See [Module tests](User-Manual#module-tests).
7. **Declare the Python packages you need.** List them under `external_dependencies` → `python` in your module's `__manifest__.py`, or in a `requirements.txt`. The build installs them before Odoo starts and shows **Python packages to install:** near the start of the log. See [Python packages your modules need](User-Manual#python-packages-your-modules-need).
8. **Check the dependencies and their branches.** The branch page's **Dependencies** tab shows every other repository a build fetches and which branch it uses for your Odoo version. To build against a matching feature branch in another repository, open **Settings** on your branch, then **Dependency branches**. See [Dependencies](User-Manual#dependencies).
9. **Change the Odoo version for one branch.** Pick another version in the **Odoo** column of the **Branches** tab. It rebuilds on a fresh database and the Board marks it "· override".
10. **Hold a preview still for testers.** **Pause auto-rebuild** keeps the current preview while new commits arrive; the Board shows "new commit … not built". **Resume auto-rebuild** switches it back on.
11. **Test branches of several repositories together.** A combined preview installs a chosen branch of each repository in one Odoo. See [What a combined preview is](User-Manual#what-a-combined-preview-is).

Next: the Training manual, [Module 2: developers](Training-Manual#training-developer), then [Module 3: combined previews and Try Odoo](Training-Manual#training-combined).

<a id="gs-admin-projects"></a>

## Admins: set up a project

_For: Administrators_

You connect GitHub repositories to the Previewer, decide which branches build and what gets installed, and manage who can sign in.

1. **Add the first Git credential.** The Previewer reads repositories with a GitHub account and token. Open **Git credentials** and look for a working **default** one. If there is none, press **Add credential**, fill in **Name**, **GitHub username** and **Token**, and press **Save**. Use a fine-grained, read-only token: **Contents** and **Metadata** (read) on the repositories it must pull, plus **Commit statuses** (read and write) if a project posts build results to GitHub. Back on the list, type a repository in the box next to **Test** and press **Test**. The first credential becomes the default. See [Git credentials](User-Manual#git-credentials).
2. **Add the project.** Open **Projects** and press **Add project**. Fill in **Name**, **GitHub repository URL**, **Default Odoo version** and **Edition**, and **Module name** only when the repository root is itself a module. Press **Test connection**, then **Save and continue**. See [Adding a project](User-Manual#adding-a-project).
3. **Add the dependencies.** You land on the **Dependencies** tab. For each other repository the modules need, press **Add dependency**, enter the **GitHub repository URL**, press **Load branches**, choose the **Branch per Odoo version** and press **Save**. A warning such as "No branch named 18.0: pick one or builds on 18.0 will be blocked." tells you what to fix.
4. **Decide which branches build.** On the **Settings** tab:
   - **Auto-select new branches matching**: a pattern such as `^v18`. Matching new branches build at once; others wait as **Not selected**.
   - **Hide branches matching**: a pattern such as `^backup`. Matching branches are never listed.

   Then, on the **Branches** tab, switch to **All**, tick the branches to test and press **Build selected**. Remember the live server is small: only a few previews run at once, so select what people will really use.
5. **Decide what gets installed.** On the **Modules** tab, open **Available modules**; it lists every module of a branch and the top-level ones. Press **Create set from top-level modules**, then under **Module sets** choose it as the **Project default** and press **Set default**. See [Modules to install](User-Manual#modules-to-install).
6. **Choose login or public demo.** On the **Settings** tab, the **Preview access & GitHub** box has **Previews require a dashboard login** (on by default). Turn it off only for a client demo, so anyone with the link can open it (Odoo's own login still applies). Tick **Post build results to GitHub (commit status on pull requests)** if the team wants results on pull requests. Press **Save access**.
7. **Choose webhook or polling.** Without a webhook, the worker polls GitHub every few minutes, which is enough to start with. A webhook rebuilds within a minute: copy the **Payload URL** from the **GitHub webhook** box, press **Reveal** for the **Secret**, and add both on GitHub with the events push, create and delete. See [Access, webhook and commit statuses](User-Manual#access-webhook-and-commit-statuses).
8. **Manage users.** People who sign in with Microsoft or GitHub get an account by themselves. For anyone else, open **Users** and fill in **Email or username**, **Name** and **Password** under **Add a user**, then press **Add user**; no email is sent, so share the password securely. To lock someone out, untick **active** in their row and press **Save**. You cannot deactivate yourself. See [Users](User-Manual#users).

Next: the Training manual, [Module 4: setting up a project](Training-Manual#training-project-setup).

<a id="gs-admin-system"></a>

## Admins: Odoo versions and system settings

_For: Administrators_

You decide which Odoo versions people can build on, where Enterprise comes from, and how the server shares its memory and disk. Every signed-in user can change these pages, so agree changes with the team first.

1. **Check the Odoo versions.** Open **Odoo versions**. Each version has a **Docker image** (for example `odoo:19`), **Demo on** and **Demo off** flags and an **enabled** box. Only enabled versions appear in the version lists. Before the first build of a new version, press **Pull image**. To add one, fill in **Version** and **Docker image** at the bottom and press **Add version**.
2. **Check the Enterprise source of each version.** The second row of each version says which repository, branch and Git credential Enterprise projects use. Press **Check** to test it; the result shows under the row, for example "✓ owner/repository @ branch · credential". Without a working source, Enterprise builds on that version fail and **Try Odoo** offers only Community. See [Odoo versions](User-Manual#odoo-versions).
3. **Read the System page.** Open **System**. The four cards show the **Worker** (it must say **Running**), **Disk (data folder)**, **Server** memory, and **Previews**: how many run of how many are allowed. On the live server only about two previews fit in memory at once; when the limit is reached, the preview idle the longest goes to sleep. See [Status cards](User-Manual#status-cards).
4. **Know the settings that matter most.** On the **Settings** tab:
   - **Previews running at once** and **Memory per preview**: how many previews run together. The page refuses values that do not fit in the server's memory.
   - **Builds at the same time**: applies only after the worker restarts.
   - **Sleep previews idle for (hours)**: 3 by default.
   - **Poll GitHub every (minutes)**: the safety net for missed webhooks.
   - **Warn when the disk is this full (%)** and **Pause new builds below this much free disk (GB)**.

   Change a value and press **Save settings**. Most changes apply on the worker's next check. See [Settings](User-Manual#settings).
5. **Set up alerts.** On the **Alerts** tab, paste a channel's webhook URL (Slack, Microsoft Teams, Discord, Google Chat or any JSON webhook) and press **Save**; the card shows **On**. The **Email** card sends alerts to the addresses in **Send alerts to**. Alerts go out when a build fails, a failed branch is fixed, or module tests start failing or pass again. **Send test** posts a real message to that channel, so use it only right after setting a channel up, when its members expect it. See [Alerts](User-Manual#alerts).
6. **Set up mail.** Email alerts need the mail server on the **Mail** tab: **SMTP server**, **Port**, **Security**, **Username**, **Password** and **From address**, then **Save mail settings**. **Send test email** sends one real message with the saved settings. See [Mail](User-Manual#mail).
7. **Set up sign-in.** The **Sign-in** tab has a card for Microsoft and one for GitHub, each **Ready** or **Not set up** with "Still needed: …", and the exact address to register with the provider. Microsoft client secrets expire: when Microsoft sign-in stops working, a new secret is usually the fix. See [Sign-in](User-Manual#sign-in-sign-in-with-microsoft-and-github).
8. **Glance at the housekeeping.** **Scheduled tasks** shows a ✗ for any task whose last run failed, and **Recent jobs** shows failed jobs with their error. A failed `sync` job usually means a Git credential cannot read a repository.
9. **Switch on the AI assistant (optional).** On the **AI assistant** tab tick **Switch on the AI assistant**, **Save**, then **Download model** (about 1 GB) and **Try it**. Failed builds then offer **Explain this failure**. It takes no memory from previews: it borrows a build's memory between builds. See [AI assistant](User-Manual#ai-assistant).

Next: the Training manual, [Module 5: system administration](Training-Manual#training-system).

<a id="gs-server"></a>

## Server: look after the Previewer's VM

_For: Server admins_

You keep the machine healthy, install updates, and renew the certificate. You need SSH access to the server; ask the server admins for it. No passwords, tokens or keys are written in this manual: they live in the server's `.env` file and with the server admins. The dashboard's own admin login, made when the server was installed, is also kept by the server admin; everyone else signs in with their own account.

This diagram shows what the update script does.

```mermaid
%% title: What update.sh does
flowchart TD
    start["sudo update.sh (or update.sh <ref>)"] --> same{"Running commit = target?"}
    same -- "yes" --> up(["Already up to date."])
    same -- "no" --> busy{"A build is running?"}
    busy -- "yes" --> wait(["Stops: wait, or use --force"])
    busy -- "no" --> code["Download the commit, replace the code (keeps .env, data, logs)"]
    code --> rebuild["Rebuild images, restart; migrations run on start"]
    rebuild --> healthy{"App healthy?"}
    healthy -- "yes" --> done(["REVISION updated; prints Roll back with: ..."])
    healthy -- "no" --> bad(["REVISION unchanged; prints the log and rollback commands"])
```

1. **Know where things run.** The Previewer runs on VM 132 (`ubuntu-previewer`) on the Proxmox host pve01, reached by SSH on port 22105 of `pve01.iswe.co.zm`. The code is in `/opt/previewer` (the file `REVISION` holds the running commit), the settings and secrets in `/opt/previewer/.env` (never copy it anywhere), and the data in `/srv/previewer`. HTTPS ends at the proxy on pve01. See [Where it runs](User-Manual#where-it-runs).
2. **Use Compose the server's way.** Always work from `/opt/previewer` with only the main file, for example `sudo docker compose -f docker-compose.yml ps`. Never let `docker-compose.override.yml` exist on the server: it is the developers' local override.
3. **Check health.** `https://previewer.iswe.co.zm/health` answers without signing in: `db`, `queue` and `worker`. A 200 with the worker not ok means the dashboard works but nothing is being built. On the **System** page, the **Worker** card must say **Running**. See [Health check](User-Manual#health-check).
4. **Update.** Run `sudo /opt/previewer/scripts/update.sh`. It installs the newest commit of the `odoo` branch, says "Already up to date." when there is nothing new, and stops while a build is running. SSH to pve01 can stall, so start long updates in the background and follow `/opt/previewer/update.log`.
5. **Roll back if needed.** A successful update prints "Roll back with: …" and the previous commit. To roll back, run `update.sh` with that commit. Roll back soon: database migrations only move forward. See [Updating](User-Manual#updating).
6. **Renew the wildcard certificate by hand.** The certificate for `*.previewer.iswe.co.zm` (the previews) is not renewed automatically, because SiteGround's DNS needs a TXT record set by hand. It lasts 90 days: renew it every 60 or so, and put a reminder in your calendar now. If it lapses, the dashboard still works but every preview shows a certificate error. The steps are in [The front proxy and HTTPS](User-Manual#the-front-proxy-and-https).
7. **Watch the disk.** The **Disk (data folder)** card on **System** shows how full the data disk is and how much Docker uses for images, build cache and volumes. Above **Warn when the disk is this full (%)** a red banner shows on the Board, and below **Pause new builds below this much free disk (GB)** new builds wait in the queue. The scheduled tasks and `update.sh` prune old builds and images by themselves. See [Keeping disk and memory in check](User-Manual#keeping-disk-and-memory-in-check).
8. **Keep the backups safe.** The worker backs up the Previewer's own database every day to `/srv/previewer/backups/`. Backups on the same disk do not survive losing the VM, so copy them off the server regularly. See [Backups](User-Manual#backups).
9. **Know where to look when something breaks.** [When something breaks](User-Manual#when-something-breaks) lists the common symptoms and where to look. After any restart by hand, check `/health` and the **System** page before telling the team it is fixed.

Next: the Training manual, [Module 6: running the server](Training-Manual#training-server).
