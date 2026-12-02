<!-- Generated from previewer/manual by `python -m previewer.cli manual-wiki`; edit the manual, not this page. -->
# Training manual

_A course for testers, developers, admins and server admins, with exercises you can safely do on the live Previewer or on a practice install._

A course you can run with a trainer, or work through alone. Each module is for one kind of user: it says what you will learn, shows the flow in a diagram, and gives numbered exercises with the real screens and buttons. Start with [How to use this manual](#training-how-to-use) and [Module 0](#training-module-0), then take the modules for your work.

The live Previewer is shared by the whole team and is small. Read [How to practise safely](#training-how-to-use) before you press anything.

<a id="training-how-to-use"></a>

## How to use this manual

### Who it is for

- **Testers** who open previews of branches and report what they find.
- **Developers** who push branches of Odoo modules and need them built, tested and diagnosed.
- **Admins** who set up projects, Git credentials and users, and who look after Odoo versions and the System page.
- **Server admins** who look after the virtual machine the Previewer runs on.
- **Trainers** who run the course for a group. The [Trainer's guide](#training-trainers-guide) has a one-day agenda, how to prepare, and the mistakes people often make.

ISWE Solutions built the Previewer for its own Odoo developers, testers and admins. There are no user roles: everyone who can sign in can do everything. The modules follow the work people do, not permissions.

### Which modules to take

| You are | Take these modules | About |
|---|---|---|
| Tester | 0, 1, 3 (Try Odoo part), capstone as the tester | 3 hours |
| Developer | 0, 1, 2, 3, capstone as the developer | 5½ hours |
| Admin: project setup | 0, 1, 2 (exercises 1 to 3), 4, capstone as the admin | 5 hours |
| Admin: system | 0, 4, 5 | 3 hours |
| Server admin | 0, 5 (read the exercises), 6 | 2½ hours |
| Trainer | All modules, then the Trainer's guide | 1½ days to prepare |

### How long each module takes

| Module | Time |
|---|---|
| 0: the Previewer in one picture | 30 minutes |
| 1: testers | 45 minutes |
| 2: developers | 90 minutes |
| 3: combined previews and Try Odoo | 45 minutes |
| 4: setting up a project | 75 minutes |
| 5: system administration | 60 minutes |
| 6: running the server | 45 minutes |
| Capstone | 90 minutes |

### How to practise safely

The live server at `https://previewer.iswe.co.zm` is shared and small: it fits only about two running previews at once. Everything you start there takes memory from the team, and some changes affect everyone at once. So every exercise says **where** to do it:

- **Live, read only.** Reading pages, opening previews, downloading logs, **Check** and **Preview plan** change nothing. Do these on the live server.
- **Live, careful.** A few exercises create something on the live server. Anything you create must be named `training-<your initials>`, for example `training-tm` (a branch, a Try Odoo preview, a combined preview), and the exercise ends with deleting it. Before you create anything, open **System** and look at the **Previews** card: if it already shows as many running as allowed, use the practice install instead.
- **Practice install only.** Never change **System** settings, **Sign-in**, **Mail**, **Alerts**, **Users** or **Odoo versions** on the live server during training. Modules 4 and 5 run on a **local practice install**, or as a walkthrough with the trainer. Never press **Send test** or **Send test email** on the live server.
- **Server, read only.** Module 6 uses only commands that read, or that stop by themselves when there is nothing to do.

A build that fails on the live server sends a build alert to the team's alert channels. Do the "make it fail on purpose" exercises on the practice install, or warn the team first.

### The local practice install

A practice install is your own copy of the Previewer on your laptop, with Docker. It is empty and safe to break. Follow "Run it locally" in the project's README:

1. Copy `.env.example` to `.env` in the `iswe_runbot` folder and fill in the values the README lists (with `DOMAIN=preview.localhost`).
2. Start it with `docker compose up -d --build`.
3. Create your account with `docker compose exec app python -m previewer.cli create-user --email you@example.com` and choose a password when asked.
4. Open `http://preview.localhost` and sign in with **Email or username** and **Password**.

Previews of the practice install open at `<project>-<branch>.preview.localhost`. GitHub cannot reach your laptop, so there are no webhooks: the worker polls GitHub every few minutes, and **Pull latest & rebuild** always works.

For the project exercises you also need a GitHub token of your own (fine-grained, read-only, **Contents** and **Metadata**, with an expiry of a few days) and a small practice repository you can push to, with one or two simple Odoo modules. Delete the token on GitHub when you finish the course.

### How the modules work

Each module has **What you will learn**, **The flow** (a diagram with a sentence saying what it shows), and **Exercises**: numbered steps where words in **bold** are labels you see on the screen, followed by *You should see* so you can check yourself. Most modules end with **Check yourself** questions; the answers are in [Answers to the check-yourself questions](#training-answers).

<a id="training-module-0"></a>

## Module 0: the Previewer in one picture

### What you will learn

- What the Previewer does, and the words it uses: project, branch, build, preview.
- How a preview gets from GitHub to your browser.
- The main screens: the Board, Projects, a branch, a build, and System.
- Why previews sleep, and why "everyone can do everything" calls for care.

### The words

| Word | Meaning |
|---|---|
| **Project** | One GitHub repository of custom Odoo modules, for example a payroll repository. |
| **Branch** | A Git branch of that repository. Only **selected** branches are built. |
| **Build** | One attempt to turn one commit of a branch into a running Odoo. It has a status: queued, building, running, sleeping, failed, stopped or removed. |
| **Preview** | The running Odoo of a branch's latest good build, at `<project>-<branch>.previewer.iswe.co.zm`. Log in to Odoo with admin / admin. |
| **Dependency** | Another repository a project's modules need; every build fetches it too. |
| **Combined preview** | Branches of several repositories installed together in one Odoo. |
| **Try Odoo** | A clean Odoo with no custom code. |

### The flow

This diagram shows the parts of the system and how your browser reaches the dashboard and the previews.

```mermaid
%% title: How the Previewer fits together
flowchart LR
    gh["GitHub: your repositories"] -- "webhook or poll" --> app
    browser["Your browser"] --> proxy["HTTPS proxy on pve01"]
    proxy --> traefik["Traefik on the VM"]
    traefik -- "previewer.iswe.co.zm" --> app["Dashboard (app)"]
    traefik -- "project-branch.previewer.iswe.co.zm" --> pv["Preview containers: one Odoo per branch"]
    app -- "queues jobs" --> db[("Postgres: the app's database and one database per preview")]
    worker["Worker"] -- "claims jobs" --> db
    worker -- "fetches code" --> gh
    worker -- "builds, starts, sleeps, removes" --> pv
```

The dashboard never builds anything itself: it puts jobs in a queue, and the worker does the work. That is why **System** shows a **Worker** card: if the worker stops, nothing gets built.

### Exercises

Where: live, read only.

1. Sign in at `https://previewer.iswe.co.zm` with **Sign in with Microsoft**, **Sign in with GitHub** or your email and password. *You should see:* the **Board**, with the counters **Queued**, **Building**, **Running** and **Failed**.
2. On the Board, press **★ Main branches**, then **Work branches**, then **All**. *You should see:* the rows change: starred long-lived branches first, then feature and fix branches.
3. Hover over the icons on one row: the GitHub mark (**Branch on GitHub**), the two curved arrows (Rebuild) and the down arrow into a tray (Pull latest & rebuild). Do not press them. *You should see:* a tooltip on each that says what it does.
4. On a row, find the lock or globe icon. *You should see:* a lock (opening the preview needs a dashboard login) or a globe (public demo).
5. Open **Projects** in the sidebar. Look at the three tabs **Projects**, **Combined previews** and **Plain Odoo**. *You should see:* one card per project, with how many branches are running, sleeping, failed and so on.
6. Open **System** and read the four cards only. *You should see:* **Worker** **Running**, the **Disk (data folder)** use, the **Server** memory and **Previews**, for example "2 running of 2 allowed". This is why previews sleep: only a few fit at once.
7. Press **Help for this page** at the top of the System page, then open **Manual** in the sidebar. *You should see:* the User manual's System part, and the library with its three books.

### Check yourself

1. Who builds a preview: the dashboard or the worker?
2. What does a lock icon on a Board row mean?
3. Why does the live server put previews to sleep?

<a id="training-tester"></a>

## Module 1: testers

_For: Testers_

### What you will learn

- Open the right preview, with its two logins.
- What happens when a preview is sleeping, and when a new build replaces it.
- Read a build page: **Why it failed**, **Tests**, **Log** and **Details**.
- Report a problem so the developer can act on it at once.

### The flow

This diagram shows what happens when you open a preview's address.

```mermaid
%% title: Opening a preview
sequenceDiagram
    participant You
    participant Previewer as Previewer (dashboard)
    participant Preview as The preview (Odoo)
    You->>Previewer: Open project-branch.previewer.iswe.co.zm
    alt Login required and no preview pass yet
        Previewer-->>You: Sign-in page, then straight back with a 12-hour preview pass
    end
    alt Preview is running
        Previewer->>Preview: Let you through
        Preview-->>You: Odoo login page (admin / admin)
    else Preview is sleeping
        Previewer-->>You: Waking up… (reloads every 5 seconds)
        Previewer->>Preview: Start it (database and files were kept)
        Preview-->>You: Odoo opens, usually in under a minute
    end
```

### Exercises

Where: live. Exercises 1 to 5 are read only. Agree with your trainer which one or two previews the group opens, so the group does not wake every sleeping preview at once.

1. **Find a running preview.** On the **Board**, look for a card with a green header. Read its age, its commit (seven characters) and "Odoo 19.0 · Community" (or similar). *You should see:* the same commit as the branch's **Last commit** when you click the branch name.
2. **Open it.** Press the arrow-out-of-a-box icon (**Open preview (login admin / admin)**). Log in to Odoo with `admin` / `admin`. *You should see:* Odoo opens in a new tab. You were not asked to sign in to the Previewer again, because you hold a preview pass.
3. **Try the friendly link.** Back on the branch page (**Overview** tab), copy the **Friendly link**, for example `/19.0/payroll/v19`, and open it. *You should see:* the same preview. Friendly links include the Odoo version, so they are good for reports.
4. **Read the branch page.** Look at the **Overview** tab: **Preview**, the **Module tests** line, and **Last commit** with its buttons. Open the **Builds** tab. *You should see:* every build of the branch, newest first; older successful ones are marked removed (replaced by a newer build).
5. **Read a failed build.** On the Board, find a card with a red header (the **Failed** counter tells you how many branches have one) and press its gear icon. If there is no failed build on the live server, do this step on the practice install after Module 2. *You should see:* the build page opens on **Why it failed**, with a label such as XML or Python, the message, **Where:**, and **How to fix:**. Press **Jump to this line in the log**: the **Log** tab opens on that line.
6. **Download the log.** On the same build page, press **Download log**. *You should see:* a text file with the whole build log, ready to attach to a report.
7. **See a sleeping preview wake up.** Pick the one sleeping preview your trainer named (its card or the **Wake** icon shows on the row). Open it by its address. *You should see:* **Waking up…**, then Odoo within about a minute. Anything entered in that preview before it slept is still there.
8. **Write a report.** Using a preview you opened, write a practice report with: the build page link or **Friendly link**, the branch, the commit, the Odoo version, the steps, what you expected and what happened. Send it to your trainer, not to the developer. *You should see:* your trainer can open the exact build from your report without asking you anything.

### What a new build does to your test data

Every build starts from a fresh database. When the developer pushes again and the branch rebuilds, the new preview takes over the address and the old one, with its database, is removed. Your test records are gone. If you are in the middle of a long test, ask the developer to press **Pause auto-rebuild** on the branch page, and to press **Resume auto-rebuild** when you are done.

### Check yourself

1. You open a preview and see **Waking up…**. What happened, and is your earlier test data lost?
2. Name four things every problem report should contain.
3. The developer pushed a fix and your test records disappeared. Why?

<a id="training-developer"></a>

## Module 2: developers

_For: Developers_

### What you will learn

- Get a branch selected and built, and know which button builds which commit.
- Read a failed build and fix it fast.
- How module tests run, and the difference between warn and fail.
- Declare Python packages, and choose dependency branches per Odoo version.

### The flow

This diagram shows which commit each button and event builds.

```mermaid
%% title: What triggers a build, and which commit it builds
flowchart TD
    push["git push"] --> hook["Webhook (under a minute) or poll (every few minutes)"]
    hook --> recorded["The Previewer records the new commit"]
    recorded --> auto{"Selected and auto-rebuild on?"}
    auto -- "yes" --> build["Build the recorded commit"]
    auto -- "no" --> wait["Recorded only: new commit … not built"]
    rebuild["Rebuild button"] --> build
    pull["Pull latest & rebuild button"] --> ask["Ask GitHub for the newest commit now"]
    ask --> recorded2["Record it"] --> build
    build --> result{"Result"}
    result -- "installed, tests pass or warn" --> running(["running"])
    result -- "install error, or tests fail in fail mode" --> failed(["failed: Why it failed"])
```

### Before you start

You need a branch of your own to build. On the live server, push a branch named `training-<your initials>` to a project repository your team agrees on (or use your own work branch). Building it takes one of the few preview slots, so build it, do the exercises, and clean up the same day. Exercises 4, 5 and 6 make a build fail on purpose: do those on the practice install, where no alerts go out.

### Exercises

1. **Find your branch.** Open **Projects**, your project, the **Branches** tab, and switch to **All**. If your branch is not listed yet, press **Sync branches now** and wait a few seconds. *You should see:* your branch, marked **Not selected** unless its name matches the project's **Auto-select new branches matching** pattern.
2. **Select it.** Click the branch's **Not selected** switch. *You should see:* "training-xx selected; build queued." (with your branch name). If the row shows **Blocked:**, read the reason, for example a dependency with no branch for this Odoo version; press **Check** to see ✓ or ✗ per dependency.
3. **Follow the build.** Click the branch name, then **Builds**, then **Logs** on the newest build. On the **Log** tab, keep **Follow output** ticked. *You should see:* the log stream as the worker fetches the code, prepares the database and installs your modules. When it ends, the build is **running** and the branch page shows **Open** with the Odoo login.
4. **Push, then pick the right button.** Make a small visible change (for example a field label), commit and push. Immediately press **Rebuild** on the branch page. Then press **Pull latest & rebuild**. *You should see:* **Rebuild** builds the commit already on record, which may still be the old one; **Pull latest & rebuild** says "Rebuilding … from <commit> …" with your new commit.
5. **Break it on purpose.** On the practice install, put an error in one of your module's XML views (for example remove a closing tag), push, and press **Pull latest & rebuild**. *You should see:* a failed build. Its page opens on **Why it failed** with an **XML** or **View** label, **Where:** naming your module, the file and the line (linked to GitHub), and a **How to fix:** hint. The branch page still offers the previous preview.
6. **Fix it.** Undo the error, push, and press **Pull latest & rebuild**. *You should see:* the build runs and takes over the address. On the **Builds** tab, tick the failed build and press **Delete selected** (or **Delete all failed builds**).
7. **Make a test fail.** On the practice install, add a test to your module that fails (for example `self.assertEqual(1, 2)` in a `TransactionCase`), push, and press **Pull latest & rebuild**. *You should see:* with the default **Keep the preview running and show a warning**, the preview still runs, the Board card has an amber border and a ✗ badge, and the build's **Tests** tab shows **FAIL** with the test name, file, line and **Traceback**.
8. **Switch to fail mode.** On the project's **Settings** tab, in the **Module tests** box, choose **Fail the build** and press **Save module tests**. Press **Rebuild**. *You should see:* the build fails with the tests as the reason, and the previous preview stays up. Switch back to **Keep the preview running and show a warning**, save, and remove the failing test.
9. **Add a Python package.** In your module's `__manifest__.py`, add `'external_dependencies': {'python': ['httpx']}`, push and press **Pull latest & rebuild**. *You should see:* near the start of the log, **Python packages to install:** with `httpx` and the module it came from. The first build with a new list takes a minute or two longer; the next ones reuse the image.
10. **Look at the install plan and dependencies.** On the branch page, open **Install plan** and press **Preview plan**, then open the **Dependencies** tab. *You should see:* the modules asked for, those pulled in, the Odoo core modules, and anything missing; and each dependency with its branch and what chose it (project mapping, branch named after the version, or this branch's override).
11. **Pin a dependency branch.** If your project has a dependency, open **Settings** on the branch, then **Dependency branches**, press **Load branches** and pick a branch for this branch only. Press **Save**. *You should see:* "Builds now use …" with your choice, and the branch's **Dependencies** tab shows "this branch (override)". Set it back to **Project default** and save.
12. **Pause and resume.** Press **Pause auto-rebuild** on the branch page. Push a small commit and wait for the next poll (or press **Sync branches now** on the project). *You should see:* "⏸ auto-rebuild paused" and "New commit … is not built because auto-rebuild is paused." Press **Resume auto-rebuild**.
13. **Clean up.** On the live server: on the project's **Branches** tab, click your branch's **Selected** switch to unselect it and confirm; on the branch's **Builds** tab, tick every build and press **Delete selected**; then delete the `training-<your initials>` branch on GitHub. *You should see:* the branch's preview stops at once; after the grace period (24 hours by default) the Previewer removes the deleted branch completely.

### Check yourself

1. You pushed 30 seconds ago and the project has no webhook. Which button builds your new commit for sure?
2. Your module tests fail but testers must keep working. Which **When tests fail** choice do you want?
3. Your module imports `httpx`. Where do you declare it?
4. A build of your branch must use the `feature-x` branch of a dependency. Where do you set it, so that other branches are not affected?

<a id="training-combined"></a>

## Module 3: combined previews and Try Odoo

_For: Developers, Testers_

### What you will learn

- When to use a combined preview, and how its parts are pinned.
- Start a clean Odoo with **Try Odoo**.
- Delete what you made, so the server stays free.

### The flow

This diagram shows how a combined preview puts branches of several repositories in one Odoo.

```mermaid
%% title: A combined preview
flowchart LR
    a["Part 1: payroll repository @ feature-x"] --> path["One addons path"]
    b["Part 2: bank repository @ feature-y"] --> path
    ent["Odoo Enterprise (if chosen)"] --> path
    path --> odoo["One Odoo, one database: training-xx.previewer.iswe.co.zm"]
    push["New commit on any pinned branch"] -. "rebuilds with every part at its newest commit" .-> odoo
```

A combined preview follows only the branch you pinned for each part. It never changes the registered projects it borrows from.

### Exercises

Where: live, careful. Before you start, open **System** and check the **Previews** card has a free slot. In a group, the trainer creates one Try Odoo preview and one combined preview for everyone; trainees working alone create their own and delete them in the same session.

1. **Start a clean Odoo.** Press **Try Odoo** in the sidebar. Choose a version that says "Community or Enterprise" or "Community only", **Community**, **Without** demo data, and no apps. Change **Name** to `training-<your initials> Odoo` (for example `training-tm Odoo`) and leave **Slug** blank. Press **Create and build**. *You should see:* a message that it is being built and the address it opens at, such as `training-tm-odoo.previewer.iswe.co.zm`, then its page with the tabs **Preview**, **Builds**, **Install plan**, **Modules** and **Settings**.
2. **Open it.** When the **Preview** tab shows **Open …**, open it and log in with `admin` / `admin`. *You should see:* a plain Odoo with no custom modules. On the **Board**, it is listed under **Combined & plain** with a "plain" label.
3. **Look before you change.** Open its **Settings** tab and read the fields: version, edition, demo data, apps, and **Previews require a dashboard login**. Do not save. *You should see:* the same choices as on the Try Odoo form; changing any of them would rebuild on a fresh database.
4. **Plan a combined preview.** Press **New combined preview**. Fill in **Name** `training-<your initials> combined`, pick an **Odoo version**, **Community**, and leave **Modules to install** blank. In the first part, choose a registered project as the **Repository**, press **Load branches**, and type a branch in **Branch**. Do the same for a second part with another project. *You should see:* "✓ … branches loaded" under each part. If a branch name is wrong, it says "… not found".
5. **Build it, or stop here.** If the **Previews** card on **System** still has a free slot, press **Create and build**; otherwise press **Cancel** and do this step on the practice install. *You should see:* the combined preview's page; the **Preview** tab lists each part with its branch and the commit it was **Built at**. If a check fails, **Blocked:** explains why, with **Check again** and **Build anyway**.
6. **Read the parts.** Open the **Parts** tab. *You should see:* each part with its repository and pinned branch. **Save parts** would check every branch on GitHub and rebuild; do not save.
7. **Delete what you made.** On each of your previews, open **Settings**, scroll to **Delete combined preview** or **Delete plain Odoo preview**, type the slug shown and press **Delete**. *You should see:* it disappears from the Board and from **Projects** under **Combined previews** or **Plain Odoo**. The registered projects are untouched.

### Check yourself

1. Two branches in two repositories must be tested together before either is merged. What do you create?
2. A combined preview's part points at `feature-y`. Someone pushes to `main` of that repository. Does the combined preview rebuild?
3. What must you do at the end of every exercise that creates something on the live server?

<a id="training-project-setup"></a>

## Module 4: setting up a project

_For: Administrators_

### What you will learn

- Add a Git credential and test it.
- Add a project, its dependencies and its module sets.
- Choose which branches build, login or public demo, webhook or polling.
- Add and deactivate users.

### The flow

This diagram shows the order in which a project is set up.

```mermaid
%% title: Setting up a project
flowchart TD
    cred["Git credentials: Add credential, Test"] --> proj["Projects: Add project, Test connection, Save and continue"]
    proj --> deps["Dependencies tab: Add dependency, Load branches, branch per version"]
    deps --> branches["Branches tab: select branches, or set Auto-select new branches matching"]
    branches --> mods["Modules tab: Available modules, Create set from top-level modules, Set default"]
    mods --> settings["Settings tab: Module tests, Preview access & GitHub, GitHub webhook"]
    settings --> board(["Board: the previews build"])
```

### Exercises

Where: practice install only. On the live server, admins do this for real projects only, agreed with the team.

1. **Add a credential.** Open **Git credentials** and press **Add credential**. Fill in **Name** `training-<your initials>`, your **GitHub username** and your course **Token**, and press **Save**. In the box next to **Test**, type your practice repository (for example `your-name/practice-modules`) and press **Test**. *You should see:* "✓ authenticated as …" under **Last test**, and **default** next to the name, because the first credential becomes the default.
2. **Add the project.** Open **Projects**, press **Add project**. Fill in **Name** `training-<your initials>`, the **GitHub repository URL** of your practice repository, a **Default Odoo version** and **Community**. Set **Auto-select new branches matching** to `^training-` and **Hide branches matching** to `^backup`. Press **Test connection**. *You should see:* "✓ Connected to …" with the number of branches. Press **Save and continue**.
3. **Read the Dependencies tab.** You land on **Dependencies**. Press **Add dependency** and type any other repository you can read. Press **Load branches**. *You should see:* one branch list per Odoo version; a version with no matching branch says "No branch named 19.0: pick one or builds on 19.0 will be blocked." Press **Cancel** if your modules need no dependency, or pick the branches and **Save**.
4. **Select branches.** Open **Branches** and switch to **All**. Tick one branch and press **Build selected**. Push a new branch named `training-new` to the practice repository and press **Sync branches now**. *You should see:* the ticked branch builds, and `training-new` starts selected and builds by itself because it matches `^training-`.
5. **Make a module set.** Open **Modules**, then **Available modules**. *You should see:* every module with where it comes from, what it depends on and what needs it, and "Install these … top-level modules". Press **Create set from top-level modules**. Under **Module sets**, choose it as the **Project default** and press **Set default**.
6. **Choose login or public demo.** Open **Settings**. In **Preview access & GitHub**, untick **Previews require a dashboard login** and press **Save access**. *You should see:* the Board row shows a globe instead of a lock. Open the preview in a private browser window: it opens without a Previewer sign-in. Tick the box again and press **Save access**.
7. **Read the webhook box.** In **GitHub webhook**, read the **Payload URL**, press **Reveal** next to **Secret**, and read the events. *You should see:* on the practice install, a note that GitHub cannot reach `preview.localhost` and that the worker polls GitHub instead. On the live server, these are the values you paste into the repository's webhook on GitHub.
8. **Add and lock out a user.** Open **Users**. Under **Add a user**, enter `training@example.com` in **Email or username**, a **Name** and a **Password** of at least 8 characters, and press **Add user**. Then untick **active** on that row and press **Save**. Finally untick **active** on your own row and press **Save**. *You should see:* "… added. Share the password with them securely.", then the account saved as inactive, then "You cannot deactivate yourself."
9. **Clean up.** On the project's **Settings** tab, scroll to **Delete project**, type the slug and press **Delete project**. *You should see:* the project, its branches, builds and previews removed. Remember to delete the course token on GitHub at the end of the course.

### Check yourself

1. Which token permissions does a Git credential need to pull code? And to post commit statuses?
2. A new branch `hotfix-12` is pushed. The project's auto-select pattern is `^v18`. What happens?
3. A client must open a demo without a Previewer account. Which setting do you change, and what still protects Odoo?
4. Why can you never lock everyone out on the **Users** page?

<a id="training-system"></a>

## Module 5: system administration

_For: Administrators, Server admins_

### What you will learn

- Manage Odoo versions and their Enterprise source.
- Read the System cards, and know how the running limit and sleep work.
- Change settings safely, and set up alerts, mail and sign-in.

### The flow

This diagram shows what happens when a preview needs to start and memory is short.

```mermaid
%% title: The running limit and sleep
flowchart TD
    need["A preview must start: new build, wake, or a visit"] --> full{"Running previews at the limit?"}
    full -- "no" --> start(["Start it"])
    full -- "yes" --> sleep["Put the preview idle the longest to sleep (database kept)"]
    sleep --> start
    idle["No visit for Sleep previews idle for (hours)"] --> asleep(["sleeping"])
    asleep -- "someone opens its address" --> need
    limit["Limit = Previews running at once, capped to what fits in memory"] -.-> full
```

### Exercises

Where: practice install only. On the live server you may read the **System** page, but change nothing.

1. **Pull an image.** Open **Odoo versions**. On one version, press **Pull image**. *You should see:* "Pulling odoo:… in the background." and a `pull` job on **System** → **Build queue** while it runs.
2. **See the demo-flag guard.** On the 19.0 row (or any version 19 or later), clear **Demo on** and press **Save**. *You should see:* "Odoo 19.0 needs --with-demo under Demo on (it loads no demo data by default)." Nothing is saved. Reload the page.
3. **Check an Enterprise source.** On a version's Enterprise row, press **Check** without changing anything. *You should see:* "✓ owner/repository @ branch · credential", or the reason it cannot be read. Without access to Odoo Enterprise, the ✗ is expected: Enterprise builds on that version would fail and **Try Odoo** offers only Community.
4. **Read the cards.** Open **System**. *You should see:* **Worker** **Running**, **Disk (data folder)** with "GB free of … GB" and a **Docker** line, **Server** cores and memory, and **Previews** with "running of … allowed".
5. **Try an impossible limit.** On **Settings**, set **Previews running at once** to `500` and press **Save settings**. *You should see:* the page refuses it and explains how many previews fit in this server's memory. Put the old value back.
6. **Change a setting and undo it.** Set **Sleep previews idle for (hours)** to `1`, press **Save settings**, then set it back to `3` and save again. *You should see:* a message that the worker picks the settings up on its next check.
7. **Read the housekeeping.** Open **Scheduled tasks**, **Base databases** and **Recent jobs**. *You should see:* each task's last run with ✓ or ✗; the ready-made base databases per version, edition and demo choice; and the recent jobs, which you can filter by type and status.
8. **Set up and test an alert channel.** On **Alerts**, in **Other (JSON webhook)**, enter `http://localhost:9/hook` and press **Save**. *You should see:* **On** and "Saved (encrypted)". Press **Send test**: it answers "Could not reach the webhook (…)". This is how a broken channel looks; the other channels would still get their alerts. Tick **Turn off and remove the saved URL** and press **Save**.
9. **Set up mail and test it.** On **Mail**, enter **SMTP server** `smtp.example.invalid`, **Port** `587`, **Security** STARTTLS, a **Username**, a **Password** and a **From address**, and press **Save mail settings**. Under **Send a test email**, press **Send test email**. *You should see:* a plain explanation such as "Cannot reach smtp.example.invalid:587: …". Clear the fields, tick **Remove the saved password**, and save.
10. **Read the sign-in cards.** Open **Sign-in**. Do not save. *You should see:* the **Microsoft** and **GitHub** cards, **Ready** or **Not set up** with "Still needed: …", and the address to register with the provider, here starting with `http://preview.localhost`. On the live server it is `https://previewer.iswe.co.zm/auth/microsoft/callback` (and `/auth/github/callback`).

### Check yourself

1. You change **Builds at the same time**. When does it apply?
2. The **Previews** card says "Setting is 25; only 2 fit in this server's memory". What decides the real limit?
3. Microsoft sign-in worked for months and now fails for everyone. What is the most likely cause?

<a id="training-server"></a>

## Module 6: running the server

_For: Server admins_

### What you will learn

- Where the Previewer lives on its VM, and how to look at it without changing it.
- Check health, logs, disk and backups.
- Run an update safely, and roll back.
- Renew the wildcard certificate in time.

### The flow

This diagram shows a safe update, from checking first to rolling back if needed.

```mermaid
%% title: A safe update
flowchart TD
    a["Check: /health, System page, no build running"] --> b["Note the running commit: cat REVISION"]
    b --> c["sudo update.sh (in the background, follow update.log)"]
    c --> d{"Healthy at the end?"}
    d -- "yes" --> e["Check /health and the System page, tell the team"]
    d -- "no" --> f["Read the app logs; roll back: update.sh <previous commit>"]
    f --> e
```

### Exercises

Where: the live VM, read only. You need SSH access from the server admins; never copy `.env` or paste its contents anywhere. If you do not have access yet, follow the steps as a walkthrough with your trainer.

1. **Check health from your laptop.** Run `curl -s https://previewer.iswe.co.zm/health`. *You should see:* JSON with `db` ok, the `queue` counts per status, and `worker` with `ok`, its heartbeat age and whether Docker is reachable.
2. **Log in to the VM.** SSH to `pve01.iswe.co.zm` on port 22105 with your key, then `cd /opt/previewer`. Run `cat REVISION`. *You should see:* the commit that is running. Write it down: it is the one you would roll back to.
3. **List the services.** Run `sudo docker compose -f docker-compose.yml ps`. *You should see:* `traefik`, `app`, `worker`, `postgres` and `socket-proxy` up, and `app` healthy. Check that `docker-compose.override.yml` does not exist: `ls docker-compose*.yml`.
4. **Read the last update.** Run `tail -n 30 /opt/previewer/update.log`. *You should see:* the last run's "Running: … Target: …" line and either "Already up to date." or "Updated … Roll back with: …".
5. **Read the update script's help.** Run `/opt/previewer/scripts/update.sh --help`. *You should see:* the usage, with a ref to install another branch, tag or commit, and `--force`.
6. **Run an update that does nothing.** Compare `REVISION` with the newest commit on the `odoo` branch of `ISWE-Solutions/iswe_runbot` on GitHub. Only if they are the same, run `sudo /opt/previewer/scripts/update.sh`. *You should see:* "Running: … Target: …" and "Already up to date.", and nothing restarts. If they differ, stop: that would be a real update. Agree it with the team, and do it when no build is running.
7. **Follow the logs.** Run `sudo docker compose -f docker-compose.yml logs --tail 50 worker`. *You should see:* the worker's recent jobs and scheduled tasks. Leave with Ctrl+C if you added `-f`.
8. **Compare the disk.** Run `df -h /srv/previewer` and open **System** in the dashboard. *You should see:* the same percentage on the **Disk (data folder)** card. Run `ls -lh /srv/previewer/backups | tail -n 3`: the newest daily backups.
9. **Check the certificate date.** Run `ssh pve01 'sudo pct exec 100 -- certbot certificates --cert-name previewer-wildcard'` (only if you have access to the proxy). *You should see:* the expiry date of the wildcard certificate. If it is less than 30 days away, plan the renewal now, following [The front proxy and HTTPS](User-Manual#the-front-proxy-and-https).

### Check yourself

1. Why must `docker-compose.override.yml` never exist on the server?
2. `update.sh` says a build is running and stops. What do you do?
3. The dashboard works but every preview shows a certificate error. What happened?

<a id="training-capstone"></a>

## Capstone: a branch from push to sign-off

The capstone puts the modules together in one story. Run it on the practice install, alone or with two or three people at one machine taking the parts of the admin, the developer and the tester. A trainer may run it once on the live server for the whole group, with one `training-` branch, after warning the team that failure alerts will arrive.

You need your practice repository with a small module, and your course token.

### The story

A client wants a new field on a form. The developer builds it on a branch, the tester finds a problem, the developer fixes it, and the team checks it with a second repository before sign-off.

### Steps

1. **Admin: set up.** Add your credential (Module 4, exercise 1) and a project for the practice repository, with **Auto-select new branches matching** `^training-`. *You should see:* the project's branches listed.
2. **Developer: start the feature.** Push a branch `training-<your initials>-field` that adds a field to a form view, with a deliberate mistake: the view refers to a field name that does not exist. *You should see:* the branch starts selected and builds by itself, and the build fails.
3. **Developer: diagnose.** Open the failed build. *You should see:* **Why it failed** points at the view, with **Where:** naming the file and line, and a **How to fix:** hint.
4. **Developer: fix and add a package.** Fix the field name, add `'external_dependencies': {'python': ['httpx']}` to the manifest, push, and press **Pull latest & rebuild**. *You should see:* **Python packages to install:** in the log, then a running preview.
5. **Tester: test and report.** Open the preview, log in with `admin` / `admin`, find the new field and try it. Write a report with the **Friendly link**, branch, commit, Odoo version, steps, expected and actual results. *You should see:* the developer can open the exact build from your report.
6. **Developer: hold it still.** The tester needs another 20 minutes. Press **Pause auto-rebuild**, push a small extra commit, and show the tester the "new commit … not built" note. Then press **Resume auto-rebuild**.
7. **Developer: add a test.** Add a module test for the new field that fails at first. *You should see:* the preview keeps running, the card turns amber and the **Tests** tab shows **FAIL**. Fix the test; the next build shows the ✓ badge.
8. **Everyone: test with a second repository.** Create a combined preview named `training-<your initials> capstone` with your branch as one part and another repository you can read as the second part. *You should see:* both parts with their commits under **Built at** and one running Odoo.
9. **Admin: check the system.** Open **System**. *You should see:* your previews on the **Previews** tab with their memory, and nothing waiting on **Build queue**.
10. **Everyone: clean up.** Delete the combined preview, unselect the branch, delete its builds, delete the project, and delete the `training-` branches on GitHub. *You should see:* the Board shows none of your training work.

### Debrief

Talk through: which button you pressed after each push, and why; how long it took from the failed build to the fix; what the tester's report needed; and what you would do differently on the live server, where only about two previews fit.

<a id="training-trainers-guide"></a>

## Trainer's guide

### One-day agenda

| Time | Testers | Developers | Admins and server admins |
|---|---|---|---|
| 08:30–09:00 | Welcome, sign-in, the safety rules | ← | ← |
| 09:00–09:30 | Module 0 (everyone) | ← | ← |
| 09:30–10:15 | Module 1 | Module 1 | Module 1 |
| 10:30–12:00 | Module 3: Try Odoo part, with the trainer's preview | Module 2, exercises 1 to 6 | Module 4 on the practice install |
| 13:00–14:00 | Pair with a developer: report on their branch | Module 2, exercises 7 to 13 | Module 5 on the practice install |
| 14:00–14:45 | Module 3: combined preview part, trainer's preview | Module 3 | Module 6 (server admins); Module 2, exercises 1 to 3 (project admins) |
| 15:00–16:30 | Capstone in mixed teams: one admin, one developer, one tester | ← | ← |
| 16:30–17:00 | Check yourself in pairs, questions, the User manual | ← | ← |

### Preparing

1. **Warn the team.** The day before, tell everyone who uses the live Previewer that a course is running, that `training-` branches and previews will come and go, and that a few build alerts may arrive.
2. **Prepare the practice installs.** Each developer and admin needs Docker on their laptop and a working practice install before the day (see [How to use this manual](#training-how-to-use)). Pull the Odoo images in advance with **Odoo versions** → **Pull image**: they are large, and a slow network on the day stalls everyone.
3. **Prepare the practice repository.** One small GitHub repository with one or two simple Odoo modules, that trainees can push to. Ask each trainee to create a short-lived, read-only course token beforehand.
4. **Pick the live previews for the group.** Choose one or two previews the group may open and wake in Module 1, and plan one Try Odoo and one combined preview that you create and delete yourself in Module 3. Check the **Previews** card on **System** in the morning.
5. **Check SSH access.** Server admins need their SSH key on pve01 before Module 6. Without it, run Module 6 as a walkthrough on your screen.

### Common mistakes and how to explain them

| What the trainee says | What is happening | How to explain it |
|---|---|---|
| "I pressed Rebuild but my change is not there." | **Rebuild** builds the commit already on record; the push had not reached the Previewer yet. | Use **Pull latest & rebuild** right after a push. |
| "My branch is listed but never builds." | It is **Not selected**, or auto-rebuild is paused. | Click the switch, or press **Resume auto-rebuild**. |
| "It says Blocked." | A dependency has no branch for this Odoo version. | Fix the mapping on **Dependencies**, or the branch override, then **Check again**. |
| "My test data in Odoo disappeared." | A new build replaced the preview with a fresh database. | Ask for **Pause auto-rebuild** during long tests. |
| "The preview shows Waking up… for ever." | The server is busy or the start failed. | Wait a minute; then open **Open in the dashboard** and read the build. |
| "Somebody else's preview went to sleep when I started mine." | The running limit was reached; the longest-idle preview slept. | Expected on a small server; a visit wakes it. Use the practice install for heavy work. |
| "I cannot log in to Odoo with my own account." | Previews are fresh databases. | Log in to Odoo with admin / admin. |
| "The tests failed but the preview still runs." | The project keeps previews when tests fail (warn mode). | See the **Tests** tab; **Fail the build** is the stricter choice. |
| "Send test gives an error." | The channel's URL or the mail server is wrong, or not reachable. | Read the error; on the practice install that is the point of the exercise. |
| "I cannot delete the credential." | It is the default, or still used by a project. | Make another one the default, or switch the projects first. |
| "Saving the settings is refused." | The limits would not fit in the server's memory. | Read how many previews fit, and choose a value within it. |

<a id="training-quick-reference"></a>

## Quick reference

### Build statuses

| Status | Meaning |
|---|---|
| **queued** | Waiting for a free build slot, or for disk space. |
| **building** | Fetching code, preparing the database, installing modules, running tests. |
| **running** | The preview is up. Odoo login admin / admin. |
| **sleeping** | Stopped after a while without visits; database kept. Opening it wakes it. |
| **failed** | The build did not finish; the previous preview stays up. See **Why it failed**. |
| **stopped** | Stopped by hand, by unselecting, or as stale; database kept. **Wake** starts it. |
| **removed** | Replaced by a newer build ("replaced" on the Board). |

### Buttons

| Button | What it does |
|---|---|
| **Rebuild** | Builds the commit already on record, on a fresh database. |
| **Pull latest & rebuild** | Asks GitHub for the newest commit, records it, and always builds. |
| **Select and build** / the **Not selected** switch | Checks the dependencies, then builds the branch. |
| **Pause auto-rebuild** / **Resume auto-rebuild** | Stops or restarts building new commits by themselves. |
| **Stop** / **Wake** | Stops a preview (database kept) / starts it again. |
| **Check** | Checks every dependency branch on GitHub; changes nothing. |
| **Preview plan** | Works out what a build would install; changes nothing. |
| **Download log** | The full build log as a file. |
| **Sync branches now** | Lists the repository's branches again and records new commits. |

### Where things are

| You want to | Go to |
|---|---|
| See all previews | **Board** |
| Select branches, set dependencies, modules, tests, access, webhook | **Projects** → a project → **Branches**, **Dependencies**, **Modules**, **Settings** |
| See why a build failed | The gear icon on a card → **Why it failed** |
| Test branches of several repositories together | **New combined preview** |
| Run a clean Odoo | **Try Odoo** |
| Add a GitHub token | **Git credentials** |
| Add an Odoo version or set Enterprise | **Odoo versions** |
| Add or lock out a person | **Users** |
| See memory, disk, queue, tasks; change limits, alerts, mail, sign-in | **System** |
| Look up a screen | **Help for this page**, or the [User manual](User-Manual#part-getting-started) |

### Addresses

| What | Address |
|---|---|
| Dashboard | `https://previewer.iswe.co.zm` |
| A branch preview | `<project>-<branch>.previewer.iswe.co.zm` |
| A combined or Try Odoo preview | `<slug>.previewer.iswe.co.zm` |
| Friendly link | `https://previewer.iswe.co.zm/<version>/<project>/<branch>` |
| A build | `https://previewer.iswe.co.zm/builds/<number>` |
| Health | `https://previewer.iswe.co.zm/health` |
| Practice install | `http://preview.localhost` |

<a id="training-answers"></a>

## Answers to the check-yourself questions

### Module 0

1. The worker. The dashboard only queues jobs.
2. Opening the preview needs a Previewer sign-in (a preview pass).
3. Each running preview holds memory, and only about two fit at once on the live server.

### Module 1

1. The preview was asleep after being idle, and is starting again. Your data is kept: sleeping keeps the database.
2. Any four of: the build page link or friendly link, the branch, the commit, the Odoo version, the steps, the expected and actual results, a screenshot, the **Why it failed** headline or the log.
3. The push built a new preview on a fresh database, which replaced the old one.

### Module 2

1. **Pull latest & rebuild**. It asks GitHub for the newest commit, so it does not depend on the webhook or the poll.
2. **Keep the preview running and show a warning**.
3. In the module's `__manifest__.py`, under `external_dependencies` → `python` (or in a `requirements.txt`).
4. In the branch's **Settings** → **Dependency branches**. The project's mapping on the **Dependencies** tab would change every branch.

### Module 3

1. A combined preview with one part per repository, each pinned to its branch.
2. No. It follows only the pinned branch of each part.
3. Delete it, and say so to your trainer.

### Module 4

1. **Contents** and **Metadata** (read). For commit statuses, also **Commit statuses** (read and write); a classic token needs `repo:status`.
2. It is listed as **Not selected** and not built until someone selects it.
3. Untick **Previews require a dashboard login** and **Save access**. Odoo's own login still applies.
4. You cannot deactivate yourself, so at least one active account always remains.

### Module 5

1. After the worker restarts.
2. The setting, capped by what fits in the server's memory: memory per preview, builds at the same time, the memory kept for the system and **Memory overcommit**.
3. The Microsoft client secret has expired. Create a new one and save it on **Sign-in**.

### Module 6

1. Compose loads it automatically; it is the developers' local override and would change how the server runs.
2. Wait until the build finishes and run it again. `--force` would fail that build.
3. The wildcard certificate for the previews expired. Renew it by hand.
