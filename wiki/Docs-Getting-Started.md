<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Getting started by job

A first-day checklist for each kind of work. Everyone starts with
[Your first sign-in](#your-first-sign-in); then follow the path for your job.
Many people follow two paths, for example a developer who also sets up
projects.

There are no user roles in the Previewer: every person who can sign in can do
everything, including deleting builds other people use and changing the
System settings for the whole server. The paths are a guide, not a
permission. When in doubt, read first and ask.

> [!WARNING]
> **The live server is shared and small**
>
> `https://previewer.iswe.co.zm` fits only a few running previews at once
> (the **Previews** card on **System** says how many). Everything you start
> takes memory from the team. Never press **Send test** (alerts) or **Send
> test email** (mail) on the live server just to see what happens: they send
> real messages. Don't start builds without a reason.

## Your first sign-in

1. Open `https://previewer.iswe.co.zm`. The sign-in page shows, from top to
   bottom: **Sign in with Microsoft**, **Sign in with GitHub**, a divider
   ("or sign in with email and password"), then **Email or username** and
   **Password**.
2. Use your ISWE Microsoft 365 account, or your GitHub account if you are an
   active member of the `ISWE-Solutions` organisation. Your account is created
   the first time, matched by email address. A greyed-out button means that
   way in is not set up yet.
3. You land on the **Board**: one row per branch being built, with its latest
   builds as cards. It refreshes itself.
4. Learn the sidebar: *Workspace* (**Board**, **Projects**, **Combined
   previews**, **New combined preview**, **Try Odoo**), *Administration*
   (**Git credentials**, **Odoo versions**, **Users**, **System**), *Help*
   (**Manual**) and **Sign out**.
5. Most pages have **Help for this page** at the top; it opens the matching
   part of the in-app manual.

Details: [Signing in, the Board and previews](Docs-Using-Signing-In-And-The-Board).

## Testers: try a branch and report what you find

1. **Find the branch** on the Board: the project's tab at the top, or
   **Search branches**. Starred main branches (`18.0`, `main`) come first;
   **Work branches** shows only feature and fix branches.
2. **Check it is the right build.** On the newest card, read the commit (7
   characters, linked to GitHub), the Odoo version and edition. Green means
   running.
3. **Open the preview** with the arrow-out-of-a-box icon (**Open preview
   (login admin / admin)**). A lock icon means you need a Previewer sign-in
   first (you go straight through if you are signed in); a globe icon means a
   public demo. Log in to Odoo with **admin** / **admin**.
4. **A sleeping preview** shows **Waking up…** and opens by itself, usually in
   under a minute. Anything you entered before is still there.
5. **Test** the feature as a real user would, on the version and edition the
   client uses. Look at the **Module tests** line on the branch page too.
   Name your test records so they are clearly test data.
6. **A new build starts from scratch.** When the developer pushes again, the
   new preview has a fresh database and your records are gone. For a long
   test, ask the developer to press **Pause auto-rebuild**.
7. **If the build failed**, open it (gear icon). **Why it failed** opens first.
8. **Report** with:
    - the build link (`https://previewer.iswe.co.zm/builds/<number>`) or the
      branch's **Friendly link**;
    - the branch, the 7-character commit and the Odoo version;
    - what you did, what you expected, what happened, and a screenshot;
    - for a failed build, the **Why it failed** headline.

    With the commit in the report, the developer knows exactly which code you
    tested, even after newer pushes.

## Developers: get your branch built and read the result

```text
 you push ──► Previewer learns of it ──► selected? ──no──► listed as "Not selected"
            (webhook < 1 min,                 │
             or poll every 5 min)            yes
                                              ▼
                                   auto-rebuild on? ──no──► "new commit … not built"
                                              │
                                             yes
                                              ▼
                     queued ──► building (fetch, database, install, tests)
                                              │
                         ┌────────── installed and started? ──────────┐
                        yes                                           no
                         ▼                                            ▼
           running: takes over the address          failed: "Why it failed";
                                                    previous preview stays up
```

1. **Find your branch**: **Projects** → your project → **Branches**, view
   **All**. **Sync branches now** lists new branches at once.
2. **Get it selected.** A branch matching the project's **Auto-select new
   branches matching** pattern builds by itself. Otherwise click its **Not
   selected** switch, or **Select and build** on the branch page. The
   Previewer first checks that every dependency branch exists; if not, the
   row shows **Blocked:** with the reason.
3. **Watch the build**: the gear icon on the card opens the build page; its
   **Log** streams live.
4. **After a push**, press **Pull latest & rebuild** if you don't want to wait
   for the webhook or the poll. **Rebuild** rebuilds the commit already on
   record and does not ask GitHub.
5. **Read a failure**: **Why it failed** labels each problem (XML, View,
   Python, Dependency, Memory…), links the file and line on GitHub, and gives
   a **How to fix:** hint. If the AI assistant is switched on, **Explain this
   failure** at the bottom of the tab gives a plain-words explanation and a
   suggested fix; check it against the log
   ([Ask the AI assistant](Docs-Using-Failures-And-Tests#ask-the-ai-assistant)).
6. **Module tests** run during every build. The project's **When tests fail**
   setting either keeps the preview running with a warning (amber card) or
   fails the build. The **Tests** tab shows each failure with its traceback.
7. **Python packages**: list them in `external_dependencies` → `python` in
   `__manifest__.py`, or in a `requirements.txt`. The build installs them.
8. **Dependencies**: the branch's **Dependencies** tab shows every other
   repository fetched and which branch. To build against a matching feature
   branch elsewhere, use **Settings → Dependency branches** on your branch.
9. **One branch on another Odoo version**: pick it in the **Odoo** column of
   the **Branches** tab (rebuilds on a fresh database).
10. **Several repositories together**: a [combined preview](Docs-Using-Combined-And-Try).

Walk through it once with the [worked example](Docs-Using-Worked-Example).

## Admins: set up a project

1. **Git credentials**: check there is a working **default** credential (on
   the live server it is the shared "ISWE dev" machine account). Press
   **Test** with a repository typed in to check it can read it.
2. **Projects → Add project**: name, repository URL, default Odoo version,
   edition, and **Module name** only when the repository root is itself a
   module. **Test connection**, then **Save and continue**.
3. **Dependencies** tab: add each other repository the modules need, with
   the branch to use per Odoo version.
4. **Settings** tab: **Auto-select new branches matching** (for example
   `^v18`) and **Hide branches matching** (for example `^backup`). Then on
   **Branches**, tick what people will really use and **Build selected**.
5. **Modules** tab: **Available modules** → **Create set from top-level
   modules**, then make it the **Project default**.
6. **Preview access & GitHub**: keep **Previews require a dashboard login** on
   unless it is a client demo; tick **Post build results to GitHub** if the
   team wants commit statuses on pull requests.
7. **Webhook** (optional): copy the payload URL and secret into the GitHub
   repository's webhook settings, events push, create and delete. Without it,
   the worker polls every 5 minutes.
8. **Users**: people who use Microsoft or GitHub need nothing. For others,
   **Invite a user**; to lock someone out, untick **active**.

Details: [Projects](Docs-Using-Projects) and [Administration](Docs-Administration-Git-Credentials).

## Admins: Odoo versions and system settings

1. **Odoo versions**: 18.0, 19.0 and 20.0, each with its Docker image, demo
   flags and Enterprise source. **Pull image** before the first build of a
   version; **Check** tests the Enterprise source.
2. **System**: the **Worker** card must say **Running**; the **Previews** card
   says how many previews fit.
3. **Settings** tab: limits, build time limits, sleep and cleanup. The page
   refuses limits that do not fit in the server's memory.
4. **Alerts**, **Mail** and **Sign-in** tabs: channels, the SMTP server and the
   Microsoft and GitHub apps.
5. **AI assistant** tab (optional): tick **Switch on the AI assistant**,
   **Save**, then **Download model** (about 1 GB) and **Try it**. It takes no
   memory from previews.

Details: [The System page and its settings](Docs-Administration-System).

## Server admins: look after the VM

1. Know the layout: VM 132 `ubuntu-previewer` on pve01; code in
   `/opt/previewer` (not a Git checkout; `REVISION` holds the commit); data in
   `/srv/previewer`; HTTPS at the nginx proxy on pve01.
2. Always run `sudo docker compose -f docker-compose.yml …` from
   `/opt/previewer`. The dev override must never exist on the server.
3. Health: `https://previewer.iswe.co.zm/health`.
4. Update with `/opt/previewer/scripts/update.sh` under `nohup`, and roll back
   with the commit it prints.
5. Renew the wildcard certificate for the previews **by hand** before it
   expires (2 March 2027 for the current one).
6. Copy the daily backups in `/srv/previewer/backups/` off the server.

Details: [Operations](Docs-Operations-Production).
