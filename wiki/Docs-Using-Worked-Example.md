<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Worked example: a feature branch on Odoo 19

One branch followed from push to sign-off: branch `feature/x` of
`payroll_extension`, previewed on Odoo 19 Enterprise, with one failed build
and its fix. At each step: what the person does, what they see, and what the
Previewer does behind the screen.

The branch, the commits and the build numbers are made up. The screens,
messages, log lines, names and addresses follow the code.

| | |
| --- | --- |
| Repository | `ISWE-Solutions/payroll_extension`; its root **is** the module `payroll_zm` |
| Needs | `bank_zm` from `ISWE-Solutions/bank_extension` (branch `main` for Odoo 18, `v19` for Odoo 19), and the Enterprise modules `hr_payroll` and `hr_payroll_account` |
| Project in the Previewer | **Payroll**, slug `payroll`, default Odoo 18.0, edition Enterprise, module name `payroll_zm`, auto-select pattern `^v1[89]$` |
| Branch | `feature/x`, made from `v19` |

## 1. The project is already set up

An admin added the project once (see [Projects](Docs-Using-Projects)):

- **Settings**: repository URL, **Git credential** left at the default ("ISWE
  dev"), **Default Odoo version** 18.0, **Edition** Enterprise, **Module name**
  `payroll_zm`, **Auto-select new branches matching** `^v1[89]$`.
- **Dependencies**: `bank_extension`, module `bank_zm`, branch `main` for
  18.0 and `v19` for 19.0.
- **Settings → GitHub webhook** added to the repository on GitHub (push,
  create, delete).
- **Module tests**: on, **Keep the preview running and show a warning**.

On **Odoo versions**, the 19.0 row's Enterprise source is
`ISWE-Solutions/enterprise_addons`, branch `19.0` (blank = named after the
version), credential default.

## 2. The developer pushes the branch

```sh
git switch v19
git switch -c feature/x
# ... change payroll_zm ...
git push -u origin feature/x
```

GitHub sends a `create` and a `push` event to
`/api/webhooks/github/<project id>`. The Previewer checks the signature with
the project's secret, then queues a `sync` job. The worker lists the
repository's branches and records `feature/x` with its commit.

**What they see:** within a minute, `feature/x` is on the project's
**Branches** tab, under **Not selected**: it does not match `^v1[89]$`, so
nothing is built yet. It does not appear on the Board, which lists only
selected branches.

## 3. Choose Odoo 19 and select the branch

On the **Branches** tab, view **All**:

1. In the `feature/x` row, set the **Odoo** column to **19.0**. The row now
   says "override". The branch is not selected, so nothing builds yet.
2. Click its **Not selected** switch.

The Previewer resolves the dependencies for 19.0 (`bank_zm` → `v19`, from the
project mapping) and checks on GitHub that `bank_extension` has a branch `v19`
and that Enterprise for 19.0 is readable. The check passes, so it queues a
build: a `builds` row (status `queued`, commit `a1b2c3d`, Odoo 19.0) and a
`build` job.

**What they see:** "1 of 15 branches selected for building"; the row shows
**queued**; the Board gets a `feature/x` row with a grey card and the
**Queued** counter goes up.

> [!NOTE]
> **If the check had failed**
>
> Had `bank_extension` no `v19` branch, the row would show **Blocked:** with
> "… has no branch 'v19' …" and nothing would be queued. Fix the mapping on
> **Dependencies** (or push the branch), then **Check again**.

## 4. The build runs

A free build slot picks the job up. The build page's **Log** tab streams
this (Odoo's own output between the lines is shortened to `…`):

```text
=== [2026-12-02 09:14:03] Build 412: commit a1b2c3d on Odoo 19.0
=== [2026-12-02 09:14:03] Fetching ISWE-Solutions/payroll_extension with credential 'ISWE dev' (…)
=== [2026-12-02 09:14:05] Fetching dependency bank_zm: ISWE-Solutions/bank_extension @ v19 (project mapping for 19.0) with credential 'ISWE dev' (…)
bank_zm: ISWE-Solutions/bank_extension @ v19 (e4f5a6b) - project mapping for 19.0
=== [2026-12-02 09:14:06] Fetching Odoo Enterprise 19.0: ISWE-Solutions/enterprise_addons @ 19.0 with credential 'ISWE dev' (…) (first time is slow)
=== [2026-12-02 09:14:09] Install plan: asked for payroll_zm -> installs bank_zm, payroll_zm (+ hr_payroll, hr_payroll_account from Odoo Enterprise; 41 Odoo core modules)
=== [2026-12-02 09:14:10] Copied template 19.0 Enterprise (base, web_enterprise) in 3.1s; installing payroll_zm
=== [2026-12-02 09:14:10] Creating database payroll_feature_x_a1b2c3d_b412: odoo -d payroll_feature_x_a1b2c3d_b412 -i payroll_zm --stop-after-init --test-enable --test-tags /payroll_zm
=== [2026-12-02 09:14:10] Running tests: /payroll_zm
…
```

What happened so far:

1. **Code.** The project repository was fetched into its bare mirror and
   commit `a1b2c3d` exported into the build folder as `src/payroll_zm` (the
   root is a module, so it goes into a folder named after it). `bank_extension`
   at `v19` went to `extra/0/bank_zm`. Enterprise 19.0 comes from a shared,
   read-only checkout.
2. **Plan.** The manifests were read before Odoo ran: everything `payroll_zm`
   needs is available.
3. **Image.** No `requirements.txt` and no `external_dependencies`, so the
   plain `odoo:19` image is used.
4. **Database.** A ready-made 19.0 Enterprise base database was copied, owned
   by the build's own Postgres role `pv_b412`. Only `payroll_zm` (and
   `bank_zm`, `hr_payroll`, `hr_payroll_account` with it) is installed now, in
   a one-off container `pv-412-init` with a 2 GB memory limit and a 20-minute
   time limit, running the module tests on the way.

The install fails:

```text
…
=== [2026-12-02 09:16:41] FAILED: Module installation failed (exit code 1)
=== [2026-12-02 09:16:41] Why it failed: Invalid view payroll_zm.view_payslip_form_x (hr.payslip) in views/hr_payslip_views.xml:42 (ISWE-Solutions/payroll_extension @ feature/x): Field "x_bank_ref" does not exist in model "hr.payslip"
```

**What they see:** the card turns red with that reason. The **Failed** counter
goes up. Because this is the branch's first build there was no previous
preview to keep. The team's alert channels get:

```text
❌ Payroll / feature/x: build #412 failed on Odoo 19.0
Invalid view payroll_zm.view_payslip_form_x (hr.payslip) in views/hr_payslip_views.xml:42 (ISWE-Solutions/payroll_extension @ feature/x): Field "x_bank_ref" does not exist in model "hr.payslip"
https://previewer.iswe.co.zm/builds/412
```

The build page opens on **Why it failed**: label **View**, the message,
**Where:** `payroll_zm` · `views/hr_payslip_views.xml:42` linked to that line
on GitHub at commit `a1b2c3d`, and **How to fix:** "The view uses field
x_bank_ref, which model hr.payslip does not have: check the spelling, or add
the module that defines that field to 'depends'."

> [!NOTE]
> **If the AI assistant is switched on**
>
> At the bottom of **Why it failed** the developer presses **Explain this
> failure**. No other build is running, so the app sends the diagnosis
> above, the error summary and the end of the log of build 412 to the
> `ollama` container on the same server. Within about a minute the
> **AI suggestion** box shows **What went wrong**, **Where** and **How to
> fix it**. The developer checks it against the log; here it agrees with
> the diagnosis. The answer stays on build 412 for the tester to read too.
> What is sent and why the next build waits meanwhile:
> [Ask the AI assistant](Docs-Using-Failures-And-Tests#ask-the-ai-assistant) and
> [Architecture](Docs-How-It-Works-Architecture#the-ai-assistant-optional).

## 5. Fix and rebuild

The developer fixes the field name and pushes commit `b7c8d9e`. The webhook
arrives, sync records the new commit, and because the branch is selected with
auto-rebuild on, build 413 is queued by itself. (Without a webhook, **Pull
latest & rebuild** does the same at once. **Rebuild** would rebuild
`a1b2c3d`, the commit on record.)

Build 413 runs the same steps and ends:

```text
=== [2026-12-02 09:31:12] Tests: 12 test(s) passed
=== [2026-12-02 09:31:12] Starting preview pv-413 at payroll-feature-x.previewer.iswe.co.zm
=== [2026-12-02 09:31:40] Preview is healthy
=== [2026-12-02 09:31:40] Build 413 is live at payroll-feature-x.previewer.iswe.co.zm
```

The preview container `pv-413` runs `odoo:19` with 1.5 GB of memory and one
CPU, its own random database-manager password, and only its own database
visible. Traefik routes the host to it once it is healthy. Had another
`feature/x` preview been running, it would now be retired with its database.

**What they see:** a green card with "✓ 12", and the alert channels get
"Payroll / feature/x: fixed, build #413 is running on Odoo 19.0" with the
preview link (a "fixed" alert, because the previous build failed).

## 6. The tester opens it

The tester opens <https://previewer.iswe.co.zm/19.0/payroll/feature/x> (the
friendly link) or `https://payroll-feature-x.previewer.iswe.co.zm`:

1. The project requires a dashboard login (lock icon), so the first request
   is checked by the Previewer. The tester is signed in, so they get a preview
   pass for 12 hours and go straight on.
2. Odoo's login page: **admin** / **admin**.
3. They test the payslip change and report with the build link
   `https://previewer.iswe.co.zm/builds/413`, the commit `b7c8d9e` and Odoo
   19.0.

If nobody opens it for 3 hours, the preview sleeps; the next visit shows
**Waking up…** and opens it again in under a minute, with the tester's
records still there.

## 7. Afterwards

- While the tester needs it unchanged, the developer can press **Pause
  auto-rebuild**; new pushes are then recorded as "new commit … not built".
- Once `feature/x` is merged and deleted on GitHub, the next sync marks it
  "deleted on GitHub". Its preview stays up for 24 hours, then the branch, its
  builds, database and files are removed.

## The same branch in a combined preview

To check `feature/x` against a feature branch of the bank module before
either is merged, create a combined preview: **New combined preview**, name
`payroll bank x`, Odoo 19.0, Enterprise; part 1 the **Payroll** project at
`feature/x`, part 2 the bank project (or **Other repository…**
`ISWE-Solutions/bank_extension`, module `bank_zm`) at its feature branch;
**Create and build**. It runs at `payroll-bank-x.previewer.iswe.co.zm`, with
both parts' commits under **Built at**. A simpler alternative for one branch:
on `feature/x`, **Settings → Dependency branches**, set `bank_zm` to the bank
feature branch.
