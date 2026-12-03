<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Scheduled work, sleep and cleanup

Besides building, the worker keeps the server tidy on its own: it checks
GitHub for new commits, puts idle previews to sleep, removes old branches and
builds, prunes images and copies, and backs up its own database. This page
covers how that loop runs, every scheduled task with its interval and
defaults, and the jobs people start by hand, such as **Pull latest &
rebuild**.

The code is `previewer/worker/main.py` (threads), `worker/scheduler.py` (the
loop), `worker/automation.py` (poll, visits, sleep, disk, stats),
`worker/maintenance.py` (cleanup, pruning, backup) and `worker/templates.py`
(base databases).

## The worker's threads

[Architecture](Docs-How-It-Works-Architecture#the-job-queue) lists the threads. Their
timings:

| Thread | Loop |
| --- | --- |
| `build-0` … `build-N` | Before each claim, checks free disk: below **Pause new builds below this much free disk (GB)** (5) it waits 30 s and checks again. With no job to claim it waits 2 s |
| `ops` | Claims `sync`, `stop`, `start`, `wake`, `delete` and `pull` jobs; waits 2 s when the queue is empty |
| `scheduler` | Every 15 s, runs each scheduled task that is due, one after another |
| `heartbeat` | Every 10 s writes `DATA_DIR/worker.heartbeat` (JSON). `/health` and the System page call the worker down when it is more than 60 s old |

### When the worker starts

1. Refuses to start with a missing or weak `SECRET_KEY`.
2. Creates `repos/`, `builds/`, `filestore/`, `logs/` and `checkouts/` under
   `DATA_DIR` if missing.
3. Brings older previews up to the current isolation
   ([Isolation](Docs-How-It-Works-Isolation-And-Capacity#bringing-older-previews-up-to-date)).
4. Recovers from the previous run: jobs left `running` become `failed`
   ("worker restarted"); builds left `building` become `failed` ("Worker
   restarted during the build") and are cleaned up; log followers restart for
   running previews.
5. Reads **Builds at the same time** and starts that many build threads, plus
   `ops`, `scheduler` and `heartbeat`.

On `SIGTERM` (a `docker compose restart worker` or stop) it stops claiming
work and exits. A build that was still running is not finished: step 4 marks
it failed at the next start.

## How the scheduler works

Each task module (`automation`, `maintenance`, `templates`) exports a list of
`Task(name, every, run)`. At every tick the scheduler goes through all tasks
in order and runs the ones that are due:

- **Due** means the task has never run, or its last run started at least
  `every` ago. Last runs are stored in the `scheduler_state` table, so a
  restart does not repeat a nightly backup or a daily cleanup.
- `every` is read again at each tick, so a change on System → Settings
  applies at the next tick without a restart.
- Tasks run **one at a time** on the scheduler thread, never in a build slot.
  A slow task (a backup, a large prune) delays the others, so intervals are
  minimums.
- Each run stores its result: ✓ with a short message, or ✗ with the error
  (`TypeError: …`). A failing task never stops the others, and it is tried
  again after its normal interval, not sooner.

The **Scheduled tasks** tab on System shows each task's last run and message.

## The tasks

| Task | Every | Setting (default) | Does |
| --- | --- | --- | --- |
| `poll` | **Poll GitHub every (minutes)** | 5 | Queues one `sync` job per project, unless one is already queued or running |
| `visits` | 30 s | none | Reads Traefik's access log; records the last visit of each preview |
| `disk_guard` | 30 s | **Pause new builds below…** (5 GB) | Holds queued builds while the disk is low |
| `sleep_idle` | 1 min | **Sleep previews idle for (hours)** (3) and **Previews running at once** (25) | Sleeps idle previews, then enforces the running limit |
| `stats` | 1 min | none | Memory and CPU of each running preview, Docker's disk use |
| `cleanup_deleted` | 1 h | **Keep deleted branches for (hours)** (24) | Removes branches deleted on GitHub |
| `cleanup_builds` | 1 h | **Keep failed build logs for (days)** (14) | Removes leftovers of replaced builds, and old failed and replaced build records |
| `cleanup_stale` | 1 day | **Stop branches with no commits for (days)** (30), **Delete stale branches after (days)** (60) | Stops stale branches, later deletes their builds |
| `cleanup_jobs` | 1 day | none (30 days) | Deletes finished jobs |
| `prune_enterprise` | 1 day | none | Removes unused Enterprise copies and orphaned files and containers |
| `prune_images` | **Prune unused build images every (days)** | 7 (at least 1) | Removes unused images the Previewer built |
| `prune_db_templates` | 6 h | none | Removes unused or old ready-made base databases |
| `backup` | 1 day | **Keep app database backups for (days)** (14) | `pg_dump` of the app database |

The minimum interval for `poll` is 1 minute (see
[Known issues](Docs-Known-Issues#poll-github-every-0-does-not-turn-polling-off)).

## Polling and sync

`poll` is the safety net for missed webhooks. It does not talk to GitHub
itself; it queues `sync {project_id}` jobs, which the `ops` thread runs. A
GitHub webhook queues the same job (see
[Notifications and webhooks](Docs-How-It-Works-Notifications#incoming-github-webhooks)).

A `sync` of a repository project (`worker/sync.py`):

1. Lists the repository's branches through the GitHub REST API with the
   project's Git credential, leaving out branches that match the project's
   exclude filter. A bad filter fails the job with a readable error before
   GitHub is called.
2. Fetches the commit message, author and date of branches that are new or
   moved.
3. For each branch:
    - a **new** branch is added. It starts **selected** only if it matches
      the project's auto-build filter, and **starred** if its name looks like a
      version or main branch (`18.0`, `v18`, `main`, `master`);
    - a moved branch gets its new commit recorded;
    - its preview address is worked out; on a clash the branch gets no
      address and is not built
      ([Address clashes](Docs-How-It-Works-Isolation-And-Capacity#address-clashes));
    - a build is queued when the branch is selected **and** either it is new,
      or auto-rebuild is on and its newest build is not of the recorded
      commit.
4. A branch no longer on GitHub is marked deleted (`deleted_at`), and
   `cleanup_deleted` removes it later. If it comes back first, the mark is
   cleared.

A sync of a **combined preview** reads the head of each part's branch instead
and records a combined commit id made from them. It builds when any part moved
(with auto-rebuild on).

The sync job's result, for example `{'branches': 14, 'new': 1,
'selected_new': 0, 'updated': 2, 'deleted': 0, 'queued': 1, 'conflicts': 0}`,
is in the worker log. A failed sync shows on System → **Jobs**; it usually
means a Git credential cannot read the repository, and the error names the
credential.

## Visits, sleep and the running limit

### Visits

Traefik writes a JSON access log to `DATA_DIR/logs/traefik/access.log`.
Every 30 s, `visits`:

1. reads the lines added since last time (it keeps the byte offset and the
   file's inode in `DATA_DIR/cache/access-offset`; on its very first run it
   reads only the last 5 MB);
2. takes the newest request time per host;
3. sets `last_accessed_at` on the live build of each visited branch, at most
   once a minute per build;
4. empties the log in place once it is over **50 MB**. Nothing else rotates
   it.

Every request to a preview's address counts as a visit, including ones
Traefik sends to the sign-in page.

### Sleep

Every minute, `sleep_idle` puts to sleep every running preview whose last
activity is older than **Sleep previews idle for (hours)** (3). Last activity
is the last visit, or, if never visited, when its build finished. `0` turns
sleeping off.

Sleeping stops the container and keeps its database, filestore and code. The
build becomes `sleeping` and its log gets `Preview asleep: no visits for 3
h`. Then it enforces the running limit: while more previews run than the
limit allows, the longest-idle one sleeps (`Preview asleep: more than 20
previews running; this one was idle longest`). How the limit is worked out:
[Memory: how many previews may run](Docs-How-It-Works-Isolation-And-Capacity#memory-how-many-previews-may-run).

### Wake

Opening a sleeping preview's address reaches the dashboard's catch-all route
(the container is stopped, so Traefik has no other route). It answers
"Waking up…" with `Retry-After: 5` and queues **one** `wake` job. The `ops`
thread then makes room under the running limit, starts the container, and
waits for it to be healthy within **Start-up check time limit** (120 s). A
woken preview counts as just visited, so it is not put straight back to sleep.
If it does not come up, it is stopped again (still `sleeping`) and the job
fails with "Preview did not become healthy: …".

**Wake** on the dashboard does the same for a sleeping build, and queues a
`start` job for a stopped one.

## Disk guard

Builds pull images and export Enterprise, which needs several GB. Two checks
keep builds from failing half-way on a full disk:

- **Before claiming** a build, each build thread checks free space on
  `DATA_DIR` and waits while it is under **Pause new builds below this much
  free disk (GB)** (5).
- **Every 30 s**, `disk_guard` pushes every queued build's start time 5
  minutes into the future while the disk is low, and writes "Waiting for disk
  space: 3.2 GB free, need 5 GB" into each one's log.

When the disk is fuller than **Warn when the disk is this full (%)** (80), a
red banner shows on System and the Board. Neither check frees space; that is
what the cleanup tasks below do.

## Stats

Every minute, `stats` reads Docker's CPU count and memory, Docker's disk use
(images, build cache, volumes; refreshed at most every 10 minutes) and, for
each running preview, its memory (without file cache) and CPU percentage. It
writes them to `DATA_DIR/cache/stats.json`; the heartbeat passes them to the
System page.

## Cleanup rules

### Branches deleted on GitHub (`cleanup_deleted`, hourly)

A branch marked deleted for longer than **Keep deleted branches for (hours)**
(24) is removed: its queued jobs are cancelled, a `delete` job is queued for
each of its builds (container, database, role, files and log), and the branch
row is deleted. A branch with a build still `building` waits for the next
run. Applies to repository projects only.

### Stale branches (`cleanup_stale`, daily)

A selected branch is **stale** when all of these hold:

- it is not starred;
- its last commit is older than **Stop branches with no commits for (days)**
  (30);
- its preview was not visited in that time (never visited counts from when
  the build finished).

Its running or sleeping preview is stopped (database kept) and the branch is
marked stale (`stale_since`). The mark is cleared when the branch gets a new
commit, is visited, is started again, or is starred.

A stale branch whose last commit is older than **Delete stale branches after
(days)** (60), and that nobody visited in that time, loses all its builds and
is unselected. Its row stays, so it is still listed and can be selected again.

### Old builds (`cleanup_builds`, hourly)

- **Leftovers of replaced builds**: a `removed` build that still has a
  folder, a container, or (within 7 days of finishing) a database is torn
  down again. The log is kept.
- **Old records**: `failed` and `removed` builds created more than **Keep
  failed build logs for (days)** (14) ago are deleted with their logs, except
  the most recent failed build of each branch, which is kept so its failure
  stays visible.

The running build of each branch is never touched: there is only ever one
live build per branch, because a successful build replaces the previous one
at once ([Swap](Docs-How-It-Works-Build-Pipeline#7-swap)).

### Old jobs (`cleanup_jobs`, daily)

Jobs that are `done`, `failed` or `cancelled` and finished more than 30 days
ago are deleted. The poll alone adds one `sync` job per project every 5
minutes, so without this the `jobs` table and the nightly backup keep
growing. The 30 days is fixed in code (`JOB_HISTORY`).

## Pruning

### Enterprise copies and orphans (`prune_enterprise`, daily)

Deletes:

- Enterprise exports under `checkouts/` that no container mounts, keeping the
  newest complete one per repository and branch, and never touching one
  changed in the last 6 hours (it may be in use by a build about to start);
- folders under `builds/` and `filestore/`, and logs under `logs/`, whose
  build no longer exists;
- preview containers whose build no longer exists.

The message says how much was freed: `deleted 3 item(s), freed 840 MB: …`.

### Images (`prune_images`, every 7 days by default)

Removes images the Previewer built that no container uses: those tagged
`previewer-odoo:*` or labelled `previewer.image=1`. It also prunes dangling
(untagged) images labelled `previewer.image=1` or `previewer.app=1`, which
are old copies of the Previewer's own image left behind by updates. Other
stacks' images, and the official `odoo:<version>` images, are never touched.
An image another image still depends on is kept and logged.

### Base databases (`prune_db_templates`, every 6 hours)

Drops a ready-made base database (with its maker role and its folder under
`templates/`) when:

- it is not ready (failed, or stuck building for more than 30 minutes);
- it has not been used for 7 days;
- it is older than 14 days (Enterprise databases expire about 30 days after
  they are created, so templates are remade well before that);
- it is beyond the 2 most recently used for the same version, edition and
  demo choice.

Template folders no row knows about are deleted too. A dropped template is
made again by the next build that needs it.

## Backup (`backup`, daily)

Runs `pg_dump -U <app user> --no-owner previewer` inside the Postgres
container and writes it gzipped to
`DATA_DIR/backups/previewer-YYYY-MM-DD.sql.gz` (through a `.tmp` file, so a
failed dump never replaces a good one). Backups older than **Keep app database
backups for (days)** (14) are deleted. Only the Previewer's own database is
backed up; preview databases are disposable. Restoring:
[Backup and restore](Docs-Operations-Backup-And-Restore).

## Jobs started by people

Not everything runs on a schedule. These are started from the dashboard:

| Action | Where | What runs |
| --- | --- | --- |
| **Sync branches** | Project page | Queues a `sync` job now, the same as the poll |
| **Rebuild** | Branch | Queues a build of the commit already recorded |
| **Pull latest & rebuild** | Branch | The **web app** reads the branch head from GitHub with the project's Git credential, records it if it moved, and queues a build even when the commit is unchanged. For a combined preview it queues `sync {rebuild: true}`, which reads each part's head and builds. No webhook or poll needed |
| **Pull image** | Odoo versions | Queues a `pull {version}` job: the `ops` thread pulls that version's Docker image |
| **Stop**, **Wake**, **Delete** | Branch, build | `stop`, `wake` or `start`, `delete` jobs |

There is **no scheduled image pull**. An `odoo:<version>` image is pulled the
first time a build needs it, and again only when someone presses **Pull
image**. After a pull, the image id changes, so the next build makes a new
base database for that version.

All job types and payloads: [Jobs and scheduled tasks](Docs-Reference-Jobs).

## A branch's life, by the clock

With the default settings:

```text
day 0   push ──► webhook (seconds) or poll (≤ 5 min) ──► sync ──► build ──► running
        nobody opens it for 3 h ──► sleep_idle: sleeping (database kept)
        someone opens the address ──► "Waking up…" ──► running again
day 30  no new commit, no visit for 30 days ──► cleanup_stale: stopped, "⏸ stale"
day 60  still no commit, no visit ──► cleanup_stale: builds deleted, branch unselected
        (failed builds of the branch: kept 14 days, the latest one until replaced)

branch deleted on GitHub ──► next sync marks it ──► 24 h later cleanup_deleted removes it
```
