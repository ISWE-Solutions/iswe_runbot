<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# What is the Previewer?

The **Previewer** turns branches of ISWE's GitHub repositories of custom Odoo
modules into running Odoo instances, each at its own web address. A developer
pushes a branch; the Previewer installs that branch's modules on a fresh Odoo
database, runs their tests and starts Odoo. Anyone on the team can then open
the branch in a browser, log in and try it, before it is merged.

- Live: <https://previewer.iswe.co.zm>
- A preview: `https://payroll-v18.previewer.iswe.co.zm` (`<project>-<branch>.previewer.iswe.co.zm`)
- Source: [`ISWE-Solutions/iswe_runbot`](https://github.com/ISWE-Solutions/iswe_runbot/tree/odoo),
  branch **`odoo`**

The first part of this page is for anyone. The second part is a short
technical overview. Everything in this site was checked against the code on
branch `odoo` at commit `1059200` (3 December 2026).

> [!TIP]
> **Finding things**
>
> - **Search**, in the Backstage sidebar, searches the full text of every
>   documentation site. Inside this site, the search box at the top of the
>   page searches this site only.
> - The Previewer itself has the same user-facing content built in: **Manual**
>   in its sidebar, and a **Help for this page** link on most pages.

## In plain words

### The problem it solves

ISWE builds Odoo modules (payroll, banking, fiscal and others) in many
repositories, for Odoo 18, 19 and 20, Community and Enterprise. Before the
Previewer, trying a feature branch meant setting up Odoo on your own machine
with the right version, the right Enterprise addons and the right branches of
the other repositories the modules need. Testers often could not do that at
all.

The Previewer does it once, on a server, for every branch the team selects:

- **Testers** open a link and try the branch, with no setup.
- **Developers** see at once whether their modules install on a clean
  database, whether their module tests pass, and, if not, why, with the file
  and line linked on GitHub. An optional AI assistant, running on the same
  server, can explain a failed build in plain words.
- **Anyone** can send a client a link to a demo of a branch.

Each preview runs in its own container with its own fresh database, so
previews never affect each other. When the developer pushes again, the
preview is rebuilt; the old one stays up until the new one works.

### Who uses it

Everyone who can sign in can do everything. There are **no roles**: users are
only active or inactive. The manuals still group things by the work people do:

| Who | What they do in the Previewer |
| --- | --- |
| Testers | Open previews, try features, report problems with the build link |
| Developers | Push branches, read build logs, test results and "Why it failed" |
| Admins | Add projects, Git credentials, users, Odoo versions; tune the System page |
| Server admins | Look after the VM: updates, the certificate, disk, backups |

See [Getting started by job](Docs-Getting-Started) for a first-day checklist for
each.

### The words it uses

| Word | Meaning |
| --- | --- |
| **Project** | One GitHub repository of custom Odoo modules, for example `payroll_extension`. |
| **Branch** | A Git branch of that repository. Only **selected** branches are built. |
| **Build** | One attempt to turn one commit of a branch into a running Odoo. Its status is queued, building, running, sleeping, failed, stopped or removed. |
| **Preview** | The running Odoo of a branch's latest good build, at its own address. Log in to Odoo with `admin` / `admin`. |
| **Dependency** | Another repository a project's modules need (for example `bank_extension` for `payroll_extension`). Every build fetches it too, at a branch chosen per Odoo version. |
| **Combined preview** | Chosen branches of several repositories installed together in one Odoo. Each repository is a **part**. |
| **Try Odoo** (a "plain" preview) | A clean Odoo with no custom code, with the apps you tick. |
| **Modules** | The Odoo modules a build installs: a list, a named **module set**, or every module of the repository. |
| **Module tests** | The tests of the project's own modules, run by Odoo while installing them (`--test-enable`). |
| **Rebuild** / **Pull latest & rebuild** | Build the commit already on record / ask GitHub for the newest commit first. |
| **Sleep** | A preview nobody has visited for a while is stopped to free memory, with its database kept. Opening it wakes it. |
| **Git credential** | A GitHub account and token the Previewer pulls code with. |

### What it is not

Three different things are called "runbot" at ISWE. They are not the same:

| | **Previewer** (this site) | **Odoo's runbot** | **Runbot tab in Backstage** |
| --- | --- | --- | --- |
| What it gives you | A running Odoo per branch, to click through, plus module test results | Odoo SA's build-and-test service for Odoo's own branches (runbot.odoo.com), with instances to try | CI results (`ok`, `warn`, `ko`) for each commit of ISWE's Odoo repositories |
| Whose code | ISWE's custom modules | Odoo's own code | ISWE's custom modules |
| Runs on | VM 132 `ubuntu-previewer` on pve01, with Docker | Odoo SA's servers | The builder VM 249 |
| Code | [`iswe_runbot`](https://github.com/ISWE-Solutions/iswe_runbot/tree/odoo), branch `odoo` | Odoo SA | `backstage-plugins`, the `odoo-*runbot*` packages |
| Docs | This site | Odoo | [Develop and publish a plugin](https://backstage.iswe.co.zm/docs/default/component/developers/backstage/plugins/) |

The Previewer works like Odoo's runbot (push, and the branch's instance is
rebuilt), but for ISWE's modules, and it is a separate service, not a
Backstage plugin.

**Names.** On screen it is called **Previewer**. The repository name
`iswe_runbot` is historical: until 30 October 2026 that repository held an
older Proxmox and Ansible demo app, which the Previewer replaced on branch
`odoo`. Earlier working names were "Preview Portal" and "Odoo Previewer".

## Technical overview

```text
browser ─► nginx on pve01 (HTTPS) ─► Traefik on VM 132 ─┬─► app  (FastAPI + HTMX dashboard)
                                                       │      │ enqueues jobs, reads DB and logs
                                                       │      ▼
                                                       │   Postgres 16 ◄── app DB + one DB per preview
                                                       │      ▲
                                                       │      │ claims jobs (FOR UPDATE SKIP LOCKED)
                                                       │   worker ──► Docker SDK: build and run containers
                                                       └─► pv-<build id>  (one odoo:<version> container per preview)
```

- **app**: a FastAPI web app with server-rendered Jinja templates, HTMX and
  Tailwind. It never touches Docker; it only writes jobs to a queue and reads
  the database and log files.
- **worker**: the same code base run as `python -m previewer.worker`. It
  claims jobs from a `jobs` table in Postgres, fetches code into bare Git
  mirrors, builds databases and starts and stops Odoo containers with the
  Docker SDK, and runs scheduled housekeeping.
- **Traefik v3** routes `previewer.iswe.co.zm` to the app and each preview
  host to its container by Docker labels. Every preview request first asks the
  app whether the visitor may see it (forward-auth).
- **Postgres 16** holds the Previewer's own database and one database per
  preview, each owned by its own login role.
- **Ollama** (optional, off until switched on) runs a small AI model on the
  same server that explains failed builds. It is on the control network
  only, so previews cannot reach it.
- Odoo **18.0, 19.0 and 20.0**, Community or Enterprise. Enterprise addons come
  from `ISWE-Solutions/enterprise_addons`, branch named after the version.

Read on: [Architecture](Docs-How-It-Works-Architecture) and
[A build, step by step](Docs-How-It-Works-Build-Pipeline).

## Where things are

| You want to | Go to |
| --- | --- |
| Use it day to day | [Using it](Docs-Using-Signing-In-And-The-Board), then the [worked example](Docs-Using-Worked-Example) |
| Understand a failed build | [Why a build failed, and module tests](Docs-Using-Failures-And-Tests) |
| Set up projects, credentials, versions, users, alerts | [Administration](Docs-Administration-Git-Credentials) |
| Update or repair the server | [Operations](Docs-Operations-Production) |
| Change the code | [Development](Docs-Development-Local) |
| Look up a variable, setting, route or table | [Reference](Docs-Reference-Environment) |
| Know the limits | [Known issues and limits](Docs-Known-Issues) |
