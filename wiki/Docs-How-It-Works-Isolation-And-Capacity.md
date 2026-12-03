<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Isolation, memory and naming

Every preview runs branch code that anyone with push access can change. This
page covers how the Previewer keeps that code away from the rest of the
system and from other previews, how it decides how many previews may run at
once, and how it names containers, databases and web addresses.

The code is `previewer/worker/docker_ops.py` (containers),
`previewer/worker/pg.py` (database roles), `previewer/worker/hardening.py`
(upgrading older previews), `previewer/capacity.py` (memory),
`previewer/ai.py` (the AI assistant's use of build memory) and
`previewer/naming.py` (names).

## Network isolation

The stack has two Docker networks. [Architecture](Docs-How-It-Works-Architecture#networks)
lists which services are on each. Here is what that means for code running
inside a preview or a build container (`pv-<id>` and `pv-<id>-init`):

| From a preview, can it reach… | Answer | Why |
| --- | --- | --- |
| The Docker socket proxy | **No** | Only on the control network `previewer_net`. The proxy shows every container's environment, which includes the secrets from `.env` |
| The dashboard (`app`) | **No** (not directly) | Only on the control network. Requests from a browser still reach it through Traefik |
| The AI model server (`ollama`) | **No** | Only on the control network, with no published port. Branch code can never send it prompts or read its answers |
| Postgres | Yes, port 5432 | Odoo needs it. The preview logs in with its own role, which can open only its own database (see below) |
| Traefik | Yes, port 80 | Traefik is on both networks so it can route to previews |
| The worker | Nothing to reach | The worker is on the previews network to check start-up, but listens on no port |
| Other previews | **Yes**, port 8069 | All previews share `previewer_previews`. See [Known issues](Docs-Known-Issues#previews-can-reach-each-other) |
| The internet | **Yes** | The previews network is a normal bridge network, not `internal` |

Preview and build containers are created on `previewer_previews` only. The
worker checks that this network exists every time it starts
(`docker_ops.check_preview_network`) and stops with "Docker network
previewer_previews is missing" if it does not. It never falls back to the
control network.

Two short helper containers run with **no network at all**
(`network_disabled=True`): the one that lists the core modules of an Odoo
image (512 MB limit) and the one that asks an image which user owns Odoo's
files (128 MB limit).

## Container settings

| | Preview `pv-<id>` | Install `pv-<id>-init` |
| --- | --- | --- |
| Image | `odoo:<version>` or `previewer-odoo:<version>-<hash>` | the same |
| Network | `previewer_previews` | `previewer_previews` |
| Memory limit | **Memory per preview** (default `1536m`) | **Memory per build** (default `2g`) |
| CPU limit | **CPU cores per preview** (default 1) | none |
| Time limit | none | **Build time limit** (default 20 minutes), then killed |
| Restart policy | `unless-stopped` | none; removed when it ends |
| Docker log | JSON, 10 MB × 3 files | the same |
| Health check | Docker probe on `/web/health` every 5 s (6 s timeout, 3 retries, start period = the larger of 30 s and **Start-up check time limit**) | none |
| Labels | Traefik router for its host, `previewer.build_id`, `previewer.branch_id` | `previewer.build_id`, `previewer.role=init` |

Besides Docker's probe, the worker polls `http://pv-<id>:8069/web/login`
itself and only calls the preview healthy when both agree (see
[A build, step by step](Docs-How-It-Works-Build-Pipeline#6-health-check)). Traefik routes
only to containers Docker reports as healthy.

**Mounts.** The code is mounted **read-only**: the project at `/mnt/src`,
each dependency at `/mnt/extra/<n>`, Enterprise at `/mnt/enterprise` and the
generated `odoo.conf` at `/etc/odoo/odoo.conf`. The only writable mount is the
build's own Odoo data folder, `filestore/<id>/`, at `/var/lib/odoo`. Images
the Previewer builds for extra Python packages switch back to the `odoo` user
after installing them; code is never baked into an image.

**Inside Odoo.** Each preview starts with `--database <db> --db-filter ^<db>$
--no-database-list`, and its `odoo.conf` has `list_db = False` and a random
master password (`admin_passwd`) that nobody is told. So the database manager
cannot be used, and a preview shows only its own database.

## Database isolation

All previews share one Postgres 16 server, but each build connects as **its
own role**:

| Role | Name | Rights |
| --- | --- | --- |
| Build role | `pv_b<build id>` | `LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION`, random password, connection limit = `ODOO_DB_MAXCONN` + 4 (16 by default). Owns only its build's database |
| Template maker | `pvt_<key hash>` | The same rights. Logs in only while it makes a ready-made base database, then loses its login |
| App superuser | `POSTGRES_USER` | The worker's and the app's own login. Owns the app database and the templates |

How it holds together:

- The worker creates the role and the database **before** Odoo runs, so the
  role never needs `CREATEDB`. An empty database is created from `template0`;
  a copy of a ready-made base database is created with `CREATE DATABASE …
  TEMPLATE`, then everything in it is handed to the build role
  (`pg.hand_over`, `REASSIGN OWNED`).
- `CONNECT` and `TEMPORARY` are revoked from `PUBLIC` on every preview
  database and on the app database, so a role can open only the database it
  owns.
- A copied database gets a new `database.uuid` and `database.secret`, its
  `database.create_date` set to now and its Enterprise
  `database.expiration_date` set to 30 days from now
  (`pg.reset_database_identity`). Two previews never share Odoo's secret.
- `teardown` drops the database **and** the role when a build is replaced,
  fails or is deleted.

## Bringing older previews up to date

Previews made by older versions of the Previewer used one shared database role
and sat on the control network. At **every worker start**,
`hardening.secure_legacy()` checks and, where needed:

1. revokes `PUBLIC` access to the app database;
2. checks the previews network exists (stops the worker if not);
3. drops ready-made base databases still owned by the old shared role (they
   are made again on next use);
4. moves each live build's database, and every table in it, to the build's
   own role, and writes the new login into its `odoo.conf`;
5. recreates any preview container still on the control network on the
   previews network, with the same image, mounts and limits, started only if
   it was running;
6. takes `CREATEDB` from the old shared role (`ODOO_DB_USER`), and its login
   once no database depends on it.

It logs one line, for example `isolation: secured 2 preview(s), 0 failed,
dropped 1 old template(s)` or `isolation: nothing to secure`. A preview that
cannot be secured is logged and skipped; it never stops the worker.

## Memory: how many previews may run

Docker memory limits are **caps, not reservations**. If the limits of all
containers add up to more than the host has and the previews get busy, the
kernel kills containers at random, Postgres included. So the Previewer caps
the number of running previews to what fits (`capacity.fit`):

```text
room for previews = host memory × overcommit
                    − RESERVED_MEMORY                         (2g: Postgres, Traefik, app, worker)
                    − Builds at the same time × Memory per build

previews that fit = room for previews ÷ Memory per preview    (at least 1)
```

It also caps by Postgres connections. Every preview and every running build is
one Odoo with a pool of `ODOO_DB_MAXCONN` (12) connections, Postgres allows
`max_connections=300`, and 20 are kept for the app and the worker:

```text
previews by connections = (300 − 20) ÷ 12 − Builds at the same time   (at least 1)
```

With the default 3 builds at once that is **20**, whatever the memory.

The limit actually enforced is the smallest of **Previews running at once**
(default 25), the memory cap and the connection cap
(`capacity.effective_limit`, called by `automation.running_limit`).

| Setting or variable | Default | Where |
| --- | --- | --- |
| Previews running at once | 25 | System → Settings |
| Builds at the same time | 3 | System → Settings (worker restart needed) |
| Memory per preview | `1536m` | System → Settings |
| Memory per build | `2g` | System → Settings |
| Memory overcommit | 1 (allowed 1 to 4) | System → Settings |
| `RESERVED_MEMORY` | `2g` | `.env` |
| `ODOO_DB_MAXCONN` | 12 | `.env` |
| Postgres `max_connections` | 300 | `docker-compose.yml` |

Memory sizes are written like `1536m`, `2g`, `1.5g` or a number of bytes, and
must be at least `256m`. `m` and `g` are binary units (1 g = 1024 MB).

### Worked examples

With the defaults (25 previews, 3 builds of 2 GB, previews of 1.5 GB, 2 GB
reserved):

| Docker host memory | Overcommit 1 | Overcommit 2 |
| --- | --- | --- |
| 8 GB | 1 preview | 4 previews |
| 16 GB | 5 previews | 16 previews |
| 32 GB | 16 previews | 20 previews (the connection cap) |

On a 32 GB host: 32 − 2 − 3 × 2 = 24 GB of room, and 24 ÷ 1.5 = 16 previews.
With overcommit 2 the host counts as 64 GB, so 37 would fit by memory, but the
connection cap of 20 wins. Overcommit is a bet that previews stay well below
their caps; a busy host may then kill containers.

### Where the limit is enforced

| When | What happens | Code |
| --- | --- | --- |
| Saving System → Settings | Refused if the limits would not fit in memory: "Only N fit: the Docker host has …". This check uses memory only | `system_view.capacity_problem` |
| The **Previews** card on System | Shows the enforced limit, for example "Setting is 25; only 12 fit in this server's memory" | `system_view.running_cap` |
| Before a preview starts (build, start or wake) | The longest-idle running previews are put to sleep to make room for one more. Other builds of the same branch are spared, so the live preview stays up during a swap | `automation.make_room` |
| Every minute | `sleep_idle` puts previews over the limit to sleep, longest idle first | `automation.enforce_running_limit` |

The count includes every running preview container, also ones still starting,
not just builds marked running. A preview container that runs although its
build is not live (for example after a wake that failed) is stopped.

**Host memory** is the `MemTotal` Docker reports, read at most every 10
minutes. The Postgres `max_connections` value is cached the same way. Until
the worker has read the host memory (right after a start), the setting
applies unchanged.

**Changes apply to new containers.** Memory and CPU limits are set when a
container is created. A preview that is already running keeps its old limits
until the branch is rebuilt.

### The AI assistant borrows a build slot

In plain words: the optional AI assistant needs memory while it answers, but
it takes none from previews. It uses the memory set aside for builds, and
only while no build is running. Switching it on does not change how many
previews may run.

The memory for builds (**Builds at the same time** × **Memory per build**,
6 GB with the defaults) is counted in the formula above whether builds run
or not. The assistant only answers after a build has failed, and a failed
build has given its memory back. So the assistant borrows that memory for
about a minute, under three rules:

| Rule | How | Code |
| --- | --- | --- |
| **It answers only between builds** | Before every question (**Explain this failure** and **Try it**), the app counts builds with status `building`. If there is one, it answers "A build is running and needs the memory the assistant uses. Ask again when it has finished (the build page shows its progress)." and does not call Ollama | `ai.check_build_slot` |
| **The model is unloaded right after each answer** | Every request carries `"keep_alive": 0`, and the service runs with `OLLAMA_KEEP_ALIVE=0` and one loaded model at most. The model is loaded for an answer and freed as soon as it is done | `ai.ask`, `docker-compose.yml` |
| **New builds wait for an answer in progress** | Before a build thread claims a build, it asks Ollama (`GET /api/ps`) whether a model is in memory. If one is, the thread waits 10 seconds and asks again. Only build threads wait: stop, start, wake, sync, delete and pull jobs carry on | `Worker._ai_answering` in `worker/main.py` |

![Explain this failure: the app checks that no build runs, Ollama loads and unloads the model, the worker holds new builds meanwhile](images/ai-borrows-build-slot.svg)

What it means for capacity:

- **The running limit is the same with the assistant on or off.**
  `capacity.fit` and `automation.running_limit` do not know about it, and the
  test `test_off_by_default_and_takes_no_memory_from_previews` checks that
  the limit does not change when it is switched on.
- **The worker's check does nothing while the assistant is off.** It never
  holds builds then, even if Ollama has a model loaded.
- **A build can wait for an answer.** An answer usually takes about a minute;
  the app gives up after 240 seconds. A build queued meanwhile starts when
  the model is unloaded.
- **The model must fit in the build memory.** The `ollama` container is
  capped at `AI_MEMORY_LIMIT` (`3g` by default). Nothing checks that this cap
  fits inside **Builds at the same time** × **Memory per build**. The System
  tab advises **Memory per build** of at least `3g` for the larger
  `qwen2.5-coder:3b` model.

The first version of the assistant (`f092a51`) did reserve its own memory: a
"Memory to keep free" setting was taken away from the room for previews.
That cut the server to one preview, so `09dcd06` replaced it with the rules
above and removed the setting.

## Names

`previewer/naming.py` makes every name from the project slug, the branch slug,
the commit and the build id.

### Slugs

- **Project slug**: typed on the project form (or made from the name),
  lowercased, anything outside `a-z0-9` replaced by `-`, at most 40
  characters. Unique; editable. Changing it moves running previews to a new
  address (they rebuild).
- **Branch slug**: made from the Git branch name the same way when the branch
  is first seen, for example `feature/Tax_Fix` → `feature-tax-fix`. A name
  with no letters or digits becomes `branch`. Not editable.
- Letters outside `a-z` are dropped: `Feature/Ünïcode` → `feature-n-code`.

### Every name at a glance

| Thing | Pattern | Example |
| --- | --- | --- |
| Preview address | `<project>-<branch>.<DOMAIN>` | `payroll-feature-tax-fix.previewer.iswe.co.zm` |
| Combined or plain preview address | `<slug>.<DOMAIN>` | `demo-bundle.previewer.iswe.co.zm` |
| Friendly link | `https://<DOMAIN>/<version>/<project>/<branch>` | `https://previewer.iswe.co.zm/18.0/payroll/v18` |
| Database | `<project>_<branch>_<sha7>_b<build id>` | `payroll_feature_tax_fix_a1b2c3d_b412` |
| Preview container | `pv-<build id>` | `pv-412` |
| Install container | `pv-<build id>-init` | `pv-412-init` |
| Traefik router and service | `pv-<build id>` | `pv-412` |
| Build role | `pv_b<build id>` | `pv_b412` |
| Base database (template) | `tpl_<key hash>` | `tpl_3f9c…` (12 hex) |
| Template maker role | `pvt_<key hash>` | `pvt_3f9c…` |
| Image with Python packages | `previewer-odoo:<version>-<hash>` | `previewer-odoo:19.0-8a1c…` (12 hex) |
| Project mirror | `repos/project-<project id>.git` | `repos/project-7.git` |
| Dependency mirror | `repos/extra-<URL hash>.git` | 12 hex characters |
| Enterprise mirror | `repos/enterprise-<URL hash>.git` | 12 hex characters |
| Enterprise export | `checkouts/enterprise-<URL hash>-<branch>-<sha12>` | 8 hex characters of URL hash |
| Build code, data, log | `builds/<id>/`, `filestore/<id>/`, `logs/<id>.log` | `logs/412.log` |

In the database name, `-` becomes `_`. The build id at the end keeps a
rebuild of the same commit from clashing with the database still serving the
live preview.

### Long names

A DNS label and a Postgres name may each be at most **63 characters**. When a
host label or database name would be longer, it is cut and a 6-character hash
of the full value is added, so two long names that differ only at the end
still differ:

```text
project  payroll-extension-zambia
branch   feature-very-long-branch-name-very-long-branch-name-very-long-branch-name

host     payroll-extension-zambia-feature-very-long-branch-name-v-4e3056      (63)
database payroll_extension_zambia_feature_very_long_branch_n_a21aa6_b412     (63)
```

### Address clashes

Two branches can end up with the same address: `feature/x` and `feature-x` in
one project, or project `pay` branch `roll-x` and project `pay-roll` branch
`x`. The branch seen first keeps it. The other gets no address and the message
"Preview address … is already used by branch '…' of project '…'", and is not
built until the clash is gone (`worker/sync.py`).

## Limits at a glance

| Limit | Value | Set in |
| --- | --- | --- |
| Previews running at once | 25, capped by memory and connections | System → Settings |
| Builds at the same time | 3 | System → Settings |
| Memory per preview / per build | `1536m` / `2g`, at least `256m` | System → Settings |
| CPU per preview | 1 core; builds have no CPU limit | System → Settings |
| Build time limit | 20 minutes | System → Settings |
| Start-up check time limit | 120 s, then one more wait if Odoo is still starting | System → Settings |
| Odoo connection pool per preview | 12 (role limit 16) | `ODOO_DB_MAXCONN` |
| Postgres connections, locks | 300, 1024 per transaction | `docker-compose.yml` |
| Memory kept for the system | `2g` | `RESERVED_MEMORY` |
| Memory cap of the AI model server | `3g`, borrowed from the builds, not from previews | `AI_MEMORY_LIMIT` |
| Project slug | 40 characters | code |
| Host label, database name | 63 characters | code |
| Docker log per container | 10 MB × 3 | code and `docker-compose.yml` |

Settings: [Runtime settings](Docs-Reference-Settings). Variables:
[Environment variables](Docs-Reference-Environment).
