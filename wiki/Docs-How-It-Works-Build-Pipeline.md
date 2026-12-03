<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# A build, step by step

A build turns one commit into a running preview. The previous preview of the
branch stays up until the new one is healthy. The code is
`previewer/worker/pipeline.py`; the step numbers below match its comments.

## What starts a build

| Trigger | How |
| --- | --- |
| A push (webhook) | `/api/webhooks/github/<project id>` verifies the signature and queues a `sync`; sync records the new commit and queues a build for selected branches with auto-rebuild on |
| Polling | The `poll` task queues a `sync` per project every **Poll GitHub every (minutes)** (5) |
| Selecting a branch | After the dependency check passes |
| **Rebuild** | Queues a build of the recorded commit |
| **Pull latest & rebuild** | Reads the head from GitHub, records it, queues a build even when unchanged |
| A settings change | Version, demo data, modules, tests or dependency branches of a selected branch |
| A new slug | Running previews rebuild at their new address |

Every path goes through `jobs.queue_build`, which creates a `builds` row with
the branch's recorded commit, its effective Odoo version and host, and a
`build` job. A build of the same branch still waiting in the queue is
cancelled first.

## Before the steps: the snapshot

When a build thread claims the job, it marks the build `building` and reads
everything it needs **once** into a `BuildSpec`: commit, version, Docker image
and demo flags, the project's credential (decrypted), each dependency and the
branch it resolves to, the Enterprise source, the module list, memory and
time limits, and the test settings. No database session stays open during a
20-minute build, and edits made while it runs apply to the next build.

It also fixes the names:

| Thing | Name | Example |
| --- | --- | --- |
| Database | `<project>_<branch>_<sha7>_b<build id>`, at most 63 characters | `payroll_feature_x_a1b2c3d_b412` |
| Postgres role | `pv_b<build id>` | `pv_b412` |
| Install container | `pv-<build id>-init` | `pv-412-init` |
| Preview container | `pv-<build id>` | `pv-412` |
| Log | `DATA_DIR/logs/<build id>.log` | `/srv/previewer/logs/412.log` |

The build id in the database name keeps a rebuild of the same commit from
clashing with the database still serving the live preview.

## 1. Fetch the code

- **Project repository**: fetch the project's bare mirror with the project's
  credential, check the commit exists, export it to `builds/<id>/repo`. If
  the root has a `__manifest__.py`, it becomes `builds/<id>/src/<module
  name>`; otherwise `builds/<id>/src` holds the module folders.
- **Dependencies**, in their order: fetch each mirror with its credential,
  resolve the branch (branch override, else the project's mapping for the
  version, else the branch named after the version), export it to
  `builds/<id>/extra/<n>`. The commit of each is saved on the build
  (`dependency_refs`) and shown on **Details**.
- **Enterprise** (Enterprise projects): the version's source from **Odoo
  versions** (blank repository = `ENTERPRISE_REPO_URL`, blank branch = the
  version, no credential = the default), exported once per commit into
  `checkouts/` and shared read-only.
- **Combined previews** have no repository of their own: their parts are
  fetched as dependencies. **Plain previews** fetch nothing.

Two modules of the same name in two places stop the build here.

## 2. Plan the install

The worker reads every `__manifest__.py` it exported (project, dependencies,
Enterprise) and the list of core modules in the Odoo image, then works out the
plan before Odoo runs:

- the modules asked for: branch custom list > branch module set > project
  module set > project **Modules to install** > every module of the project
  repository (for combined previews, of every part);
- everything they pull in, and from where;
- anything missing. A missing module fails the build at once, with a sentence
  per module, for example "payroll_zm cannot install: it depends on
  hr_payroll (an Odoo Enterprise module: set the edition to Enterprise)".

The plan is saved on the build (`install_plan`) for the **Install plan** tab.
The project's **own** modules in the plan are the ones whose tests run.

## 3. Prepare the image

The worker collects the Python packages the build needs: every
`requirements.txt` in the repositories (root and one level down) and
`external_dependencies['python']` from the manifests of the modules being
installed. With none, the plain `odoo:<version>` image is used (pulled if
missing). Otherwise it builds, once, an image tagged
`previewer-odoo:<version>-<hash of the package list>`, `FROM odoo:<version>`
with the packages installed by pip; later builds with the same list reuse it.
pip skips packages the image already has (`requirements_filter.py`). If pip
cannot replace a package the operating system installed (for example Ubuntu's
`typing_extensions` when a newer one is needed), the build retries with
`--ignore-installed` and installs the new version alongside it (`dee1fdd`).
Code is never baked into an image: it is mounted read-only.

Then it creates the build's Postgres role `pv_b<id>` (login, no superuser, no
CREATEDB, no CREATEROLE, random password) and writes `builds/<id>/odoo.conf`:

```ini
[options]
admin_passwd = <random>
db_host = postgres
db_port = 5432
db_user = pv_b412
db_password = <random>
db_name = payroll_feature_x_a1b2c3d_b412
db_maxconn = 12
dbfilter = ^payroll_feature_x_a1b2c3d_b412$
list_db = False
addons_path = /mnt/enterprise,/mnt/extra/0,/mnt/src
data_dir = /var/lib/odoo
proxy_mode = True
workers = 0
http_interface = 0.0.0.0
```

Inside containers the paths are fixed (`/mnt/src`, `/mnt/extra/<n>`,
`/mnt/enterprise`, `/etc/odoo/odoo.conf`, `/var/lib/odoo`) because the host
data folder may contain spaces. `http_interface` is set because Odoo 20 listens
only on `127.0.0.1` by default.

## 4. Create the database and install

The database is created **before** Odoo runs, owned by the build's role, so the
role never needs CREATEDB:

- **From a template** (when **Use ready-made base databases** is on, the
  default): a ready database with `base` (plus `web_enterprise` for
  Enterprise) for this version, edition, demo choice, image and Enterprise
  commit is copied with `CREATE DATABASE … TEMPLATE`, with its filestore, and
  handed over to the build's role. The first build of a flavour makes the
  template ("Making database template … later builds reuse it"); a build that
  needs one being made waits for it. A template that cannot be made never
  fails a build: it falls back to a full install.
- **Empty**: otherwise.

Then the one-off container `pv-<id>-init` runs, on the previews network, with
**Memory per build** (2 GB) as its limit:

```text
odoo -d <db> -i <modules> --stop-after-init <demo flag> [--test-enable --test-tags <tags>]
```

The demo flag comes from **Odoo versions**: Odoo 18 uses `--without-demo=all`
to turn demo data off; Odoo 19 and 20 use `--with-demo` to turn it on. Its
output streams into the build log. After **Build time limit** (20 minutes) the
container is killed and the build is diagnosed as a timeout; an exit code 137
or Docker's OOM flag means it ran out of memory.

The worker then reads the test results from the log, and decides:

| Odoo exit | Tests | Result |
| --- | --- | --- |
| 0 | passed, none, or off | Continue |
| non-zero, every planned module installed | failed | Test failure: continue with a warning (**warn**), or fail the build (**fail**) |
| non-zero | any | Install failure: fail the build |

Finally it checks in the new database that every planned module is really
`installed`; anything else fails the build with Odoo's own reason
("… was not installed: Odoo could not find its dependencies …").

## 5. Start the preview

Before starting, the worker makes room: if the running limit is reached, the
longest-idle preview is put to sleep (other builds of the same branch are
spared, so the live preview stays up). Then it starts `pv-<id>`:

```text
odoo --database <db> --db-filter ^<db>$ --no-database-list --workers 0 --proxy-mode
```

with **Memory per preview** (1536m) and **CPU cores per preview** (1), restart
policy `unless-stopped`, Docker logs capped at 10 MB × 3, the Traefik labels
for its host, and a Docker health check on `/web/health`. With `--workers 0`
Odoo serves the websocket on the same port, 8069.

## 6. Health check

The worker polls `http://pv-<id>:8069/web/login` until it answers 200 **and**
Docker reports the container healthy, within **Start-up check time limit**
(120 s). If Odoo is still starting at the limit, it waits once more for the
same time rather than throw away a fully installed database. A container that
crashes fails at once.

## 7. Swap

The build becomes `running`. Every other running, sleeping or stopped build
of the branch is retired: container and its anonymous volumes removed,
database and role dropped, build and filestore folders deleted, log kept. Its
status becomes `removed` ("replaced" on the Board).

## When anything fails

Any error in steps 1 to 6:

1. the log gets `=== FAILED: <message>`;
2. the diagnosis runs over the log ([Why a build failed](Docs-Using-Failures-And-Tests))
   and is saved on the build, its headline first in the error summary;
3. the build's container, database, role, code and filestore are removed;
   the log is kept;
4. the build becomes `failed`; the branch's live preview is untouched;
5. the "failed" notification goes out.

## Notifications during a build

The pipeline calls `notify.build_event(build, "building" | "running" |
"failed")`. That posts GitHub commit statuses (if the project has them on)
and sends alerts for failures, fixes and test changes. Notifications never
raise and give up after a few seconds, so a slow service never holds a build
slot. See [Notifications and webhooks](Docs-How-It-Works-Notifications).

## How long it takes

A build that copies a template and installs a few modules takes a minute or
two. The first build of a new version, edition or demo choice is slower (it
makes the template and may pull the image); the first Enterprise fetch of a
version is the slowest step of all ("first time is slow").
